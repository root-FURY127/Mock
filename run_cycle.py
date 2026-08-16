"""
ASCEND-PG testbed/run_cycle.py

Attack-agnostic cycle runner for the mock submission (see mock master
file S2, S6). Drives a sequence of steps (recon, then one or more
attacks) against the live testbed, logs each step's start/end, then
correlates against Suricata's real eve.json alerts to produce a
"detected: yes/no" verdict per step -- exactly the pass/fail output
required by S2 item 5, without needing the full Defense Visibility
Score formula from the full project.

Design: STEPS is a plain list of dicts. Adding a new attack (DoS,
MITM, Replay -- S2c's priority-if-time-allows list) means adding one
dict entry here; nothing else in this file needs to change. That's
what "attack-agnostic" means in practice.

Run this ON THE ATTACKER HOST inside the Mininet topology, from the
same directory as diagram.html (testbed root), e.g.:
    mininet> attacker python3 run_cycle.py

Requires: the testbed up, the OVS mirror configured (setup_mirror.sh),
Suricata running and bound to scada-eth0, plc1 up on 10.0.0.1 -- same
preconditions as every manual test so far this session.
"""

import argparse
import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

STEPS = [
    {
        "name": "recon",
        "techniques": ["T0846", "T0888"],
        "script": "recon_step.py",
        "args": ["--subnet", "10.0.0.0/24", "--log", "log_store.json"],
        "detect_sids": [9000004],
    },
    {
        "name": "fdi_attack",
        "techniques": ["T0836"],
        "script": "modbus_fdi_attack.py",
        "args": ["--target", "10.0.0.1", "-a", "0", "-v", "9999"],
        "detect_sids": [9000001],
    },
    {
        "name": "dos_quiet",
        "techniques": ["T0814"],
        "script": "modbus_dos_attack.py",
        "args": ["--target", "10.0.0.1", "--count", "100", "--delay", "0.05"],
        "detect_sids": [9000002],
    },
    {
        "name": "dos_loud",
        "techniques": ["T0814"],
        "script": "modbus_dos_attack.py",
        "args": ["--target", "10.0.0.1", "--count", "600", "--delay", "0"],
        "detect_sids": [9000002],
    },
]

DETECTION_SEARCH_BUFFER_SEC = 3

# Suricata's modbus.flooded fires on flow timeout, not immediately.
# Re-scan for undetected steps after this many seconds to catch those.
FLOW_TIMEOUT_SEC = 660  # 11 minutes — covers Suricata's default TCP flow timeout

ATTACKER_LOG_STORE = Path("log_store.json")
SURICATA_EVE_LOG = Path("/var/log/suricata/eve.json")


def log_event(event: dict):
    event["timestamp"] = datetime.now(timezone.utc).isoformat()
    events = []
    if ATTACKER_LOG_STORE.exists():
        try:
            events = json.loads(ATTACKER_LOG_STORE.read_text())
        except json.JSONDecodeError:
            events = []
    events.append(event)
    ATTACKER_LOG_STORE.parent.mkdir(parents=True, exist_ok=True)
    ATTACKER_LOG_STORE.write_text(json.dumps(events, indent=2))


def run_step(step: dict) -> dict:
    print(f"\n=== Running step: {step['name']} ({', '.join(step['techniques'])}) ===")
    start = datetime.now(timezone.utc)
    log_event({
        "stage": step["name"], "technique": "+".join(step["techniques"]),
        "action": "step_start",
    })

    result = subprocess.run(
        ["python3", step["script"], *step["args"]],
        capture_output=True, text=True, timeout=150,
    )
    if result.stdout:
        print(result.stdout.strip())
    if result.returncode != 0:
        print(f"[run_cycle] WARNING: {step['script']} exited {result.returncode}")
        if result.stderr:
            print(result.stderr.strip())

    end = datetime.now(timezone.utc)
    log_event({
        "stage": step["name"], "technique": "+".join(step["techniques"]),
        "action": "step_end", "returncode": result.returncode,
    })
    return {"name": step["name"], "start": start, "end": end,
            "detect_sids": step["detect_sids"], "techniques": step["techniques"]}


def find_alerts_for_window(sids, start, end):
    if not SURICATA_EVE_LOG.exists():
        return []

    window_end = end.timestamp() + DETECTION_SEARCH_BUFFER_SEC
    matches = []
    with open(SURICATA_EVE_LOG) as f:
        for line in f:
            line = line.strip()
            if not line or '"event_type":"alert"' not in line:
                continue
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            alert = entry.get("alert", {})
            if alert.get("signature_id") not in sids:
                continue
            # Match on flow start time, not alert timestamp.
            # Suricata's modbus.flooded fires on flow timeout — the alert
            # timestamp can be minutes after the flood. The flow.start
            # field always falls within the step that generated the traffic.
            flow = entry.get("flow", {})
            flow_start_str = flow.get("start")
            if flow_start_str:
                ts = datetime.fromisoformat(flow_start_str.replace("Z", "+00:00"))
            else:
                # Fallback for alerts without flow data (e.g. packet-level rules)
                ts = datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00"))
            if start.timestamp() <= ts.timestamp() <= window_end:
                matches.append(entry)
    return matches


def build_merged_log(step_results):
    merged = []

    attacker_events = []
    if ATTACKER_LOG_STORE.exists():
        try:
            attacker_events = json.loads(ATTACKER_LOG_STORE.read_text())
        except json.JSONDecodeError:
            pass
    for ev in attacker_events:
        merged.append({
            "timestamp": ev.get("timestamp"),
            "source": "attacker",
            "stage": ev.get("stage"),
            "technique": ev.get("technique"),
            "detail": ev.get("action"),
        })

    for step in step_results:
        for alert_entry in step["alerts"]:
            alert = alert_entry.get("alert", {})
            merged.append({
                "timestamp": alert_entry.get("timestamp"),
                "source": "suricata",
                "stage": step["name"],
                "technique": "+".join(step["techniques"]),
                "detail": alert.get("signature"),
            })

    merged.sort(key=lambda e: e["timestamp"] or "")
    return merged


def print_report(step_results):
    print("\n" + "=" * 70)
    print("ASCEND-PG MOCK CYCLE REPORT")
    print("=" * 70)
    for step in step_results:
        detected = len(step["alerts"]) > 0
        status = "DETECTED" if detected else "NOT DETECTED"
        print(f"\n[{step['name']}] techniques={'+'.join(step['techniques'])}")
        print(f"  window: {step['start'].isoformat()} -> {step['end'].isoformat()}")
        print(f"  result: {status} ({len(step['alerts'])} matching alert(s))")
        for a in step["alerts"]:
            sig = a.get("alert", {}).get("signature")
            print(f"    - {a.get('timestamp')}: {sig}")
    print("\n" + "=" * 70)


def main():
    parser = argparse.ArgumentParser(description="ASCEND-PG mock cycle runner")
    parser.add_argument("--report", default="cycle_report.json",
                         help="path to write the merged log + verdicts JSON")
    args = parser.parse_args()

    step_results = []
    for step in STEPS:
        timing = run_step(step)
        time.sleep(DETECTION_SEARCH_BUFFER_SEC)
        alerts = find_alerts_for_window(timing["detect_sids"], timing["start"], timing["end"])
        timing["alerts"] = alerts
        step_results.append(timing)

    # --- Post-cycle re-scan for flow-timeout alerts ---
    undetected = [s for s in step_results if not s["alerts"]]
    if undetected:
        names = ", ".join(s["name"] for s in undetected)
        print(f"\n[run_cycle] {names} not yet detected — waiting {FLOW_TIMEOUT_SEC}s "
              "for Suricata flow-timeout alerts (modbus.flooded) ...")
        time.sleep(FLOW_TIMEOUT_SEC)
        for timing in undetected:
            alerts = find_alerts_for_window(
                timing["detect_sids"], timing["start"], timing["end"])
            timing["alerts"] = alerts
            if alerts:
                print(f"  [re-scan] {timing['name']}: DETECTED "
                      f"({len(alerts)} flow-timeout alert(s))")

    print_report(step_results)

    merged_log = build_merged_log(step_results)
    report_path = Path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps({
        "steps": [
            {
                "name": s["name"], "techniques": s["techniques"],
                "start": s["start"].isoformat(), "end": s["end"].isoformat(),
                "detected": len(s["alerts"]) > 0,
                "alert_count": len(s["alerts"]),
            }
            for s in step_results
        ],
        "merged_log": merged_log,
    }, indent=2, default=str))
    print(f"\n[run_cycle] merged report written to {report_path}")


if __name__ == "__main__":
    main()
