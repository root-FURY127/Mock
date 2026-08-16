# ASCEND-PG — Mock Submission Master File
Scoped-down companion to `ASCENDPG_PROJECT_MASTER.md` (the full project master file). This file governs **only the mock submission** — it does not replace the full master file, and decisions here don't change the full project's architecture in §9's Progress Tracker of that file unless explicitly copied over.

## ⚠️ INSTRUCTIONS — READ FIRST

**Relationship to the full master file:** The full `ASCENDPG_PROJECT_MASTER.md` describes the complete v2.1 architecture (17+ MITRE techniques, multi-stage RL chaining, GAN parameter mutation, plateau stop condition, full XAI). **None of that is required for the mock submission.** This file exists so a mock-scoped session doesn't accidentally pull in full-project complexity, and so the full master file doesn't get cluttered with mock-only scaffolding that will be thrown away or heavily rebuilt later.

**If you are an AI model being handed this file:** Read this whole file before responding. The scope boundary in §2 is load-bearing — if a request would pull in something listed under "Out of scope for the mock," flag that before building it, don't just build it because it's in the full master file.

**Attribution requirement — same rule as the full master file:** every Progress Tracker entry here must name which user (Abinraj, Andikumar, or Karthik) did the work. Ask if it's not stated.

**When the mock is done:** fold anything worth keeping back into the full master file's Progress Tracker (with proper session numbering) rather than maintaining two permanent histories — this file is meant to be short-lived.

## 1. Purpose of the Mock Submission

A checkpoint/interim submission that demonstrates the **core attack → defense → log loop works end-to-end**, without needing the full project's breadth. This proves the concept and the testbed foundation are real before investing further time in scaling out to the full 17-technique, multi-stage, GAN/RL-adaptive version.

## 2. Scope

**In scope — the cycle that must work:**
1. Testbed running (Mininet + MiniCPS — **confirmed already built and working locally**, Module 3 of the full project; nothing new needed here for the mock)
2. **A recon step, then a sequence of attack technique(s)** — decided: `run_cycle.py` is built **attack-agnostic** (accepts a list of attack steps and loops through them), but only **FDI (T0836 – Modify Parameter)** is committed as the guaranteed, fully-verified attack given the time budget (§7). DoS, MITM, and Replay are attempted in that priority order only if time allows — the framework costs nothing extra to build this way since all 4 scripts already exist, but each additional attack needs its own Suricata rule + verification pass (~1–1.5 hr each), which the 19-hour budget (§7) has no slack for guaranteeing.
3. A detection component (IDS — see §2a below) evaluates **both** steps, not just the final attack
4. Every action logged — each recon probe, the attack attempt, each detection result, timestamped — shown as a **log table**, the same requirement as the full project's §5 Reporting/UI Layer, just for one attack path instead of 17
5. Some form of pass/fail or score output for the cycle (doesn't need to be the full Defense Visibility Score formula — a simple "detected: yes/no + confidence" per step is enough for the mock)

**Out of scope for the mock (explicitly deferred to the full project):**
- The remaining techniques beyond this one recon+attack pair, and the executor registry/dynamic catalog fetch
- RL agent multi-stage *chosen* chaining — the mock's two-step sequence is hardcoded, not AI-selected
- GAN parameter mutation — run the attack with its default/fixed parameters
- Plateau-based stop condition — irrelevant when there's only one pass through the cycle
- Full SHAP/LIME + attack-decision XAI report — a plain-language note on why detection did/didn't fire is enough
- Multi-page Streamlit app — a single page or even a script with console/log-table output is enough to demonstrate the cycle
- Direct terminal/host access as part of the attacker's method — the attacker (recon and attack scripts alike) only ever touches the testbed **over the network** (Modbus port, ARP, ICMP/TCP floods), the same way a real external attacker would. Full host-shell access via Mininet's API is fine for the *orchestration* script that sets up/tears down the testbed, but that's test-harness plumbing, not part of the simulated attack — keeps the IDS's view of events honest, since everything the attacker does is actually on the wire.

## 2a. Detection component — RESOLVED: real IDS (Suricata), not rule-based or trained-model

Settled on a third option beyond the original (a)/(b)/(c) baseline-vs-trained tradeoff, after discussing Mininet's capabilities: **Suricata running in IDS mode on a mirrored port**, with custom rules against Modbus TCP function codes/register writes.

- Mininet hosts are real Linux network namespaces, so real security tools run on them unmodified — nothing simulated about this.
- Add an Open vSwitch mirror port (`ovs-vsctl`) so a monitor host (can double as the SCADA host) receives a copy of all segment traffic, like a SPAN port.
- Suricata has a built-in Modbus protocol parser — rules can match on function codes, specific register writes, unauthorized device probes, etc., directly against real traffic from the recon + attack steps.
- Suricata logs alerts to `eve.json` in near real-time, which feeds the mock's log table directly (no custom detection-logging glue needed).
- **Why this beats both original options:** it's a genuine, published, open-source ICS-security tool (same category of legitimacy as Mininet/MiniCPS itself) rather than the "not good enough" v1 rule-based detector — but it doesn't require labeled training data or a training pipeline that isn't ready yet either. Safe to present to the panel as real without overclaiming it's a trained AI model (that's still the full project's LSTM/Autoencoder layer, built later).

## 2b. Live visual GUI — RESOLVED: required, not optional

Confirmed: the mock needs to visually show, live, in one view:
- **The attacker PC** — a distinct node on the diagram
- **The network/testbed topology** — the 5 PLC hosts, the SCADA host, and how they connect (mirrors `mininet_topology.py`'s actual layout, not a generic placeholder diagram)
- **The IDS** — shown as its own node, sitting on the mirrored port, visually distinct from the PLCs/SCADA it's watching
- **The attack process itself, live** — as recon runs, then the attack runs, the diagram should reflect it happening (e.g. an animated/highlighted line from attacker → target following the real traffic direction of that step, changing color or state per step: recon vs. attack vs. detected)
- **The log table**, visible alongside the diagram, updating as each event occurs — not a separate page you have to navigate to

**Implementation approach:** Streamlit + pyvis for the topology diagram (same library already planned for the full project's network visualization, so no new dependency), with node/edge state driven by polling the merged event log (§3) on a short interval (e.g. `st.rerun()` every 1–2 seconds, or a placeholder container updated in a loop) so the diagram and the log table reflect the cycle as it happens rather than only after it's finished. A single Streamlit page is enough — this doesn't need the full project's multi-page structure.

## 2c. Attack script(s) — RESOLVED: FDI guaranteed, others attempted by priority if time allows

All 4 scripts (FDI, DoS, Replay, MITM) already exist from earlier work — nothing new to write, only re-verification + a Suricata rule per attack. Decision:

- **FDI (T0836 – Modify Parameter) is the guaranteed, must-demo attack.** Clearest panel story ("attacker falsifies a sensor reading"), easiest clean Suricata signature (register write outside normal range), cleanest single attacker→PLC edge on the diagram.
- **Priority order for the rest, attempted only if the schedule (§7) allows, cut from the bottom first if behind:**
  1. FDI *(guaranteed)*
  2. DoS (hping3) — second-easiest Suricata rule (volume/rate-based)
  3. MITM (arpspoof) — ARP-anomaly rules are usually available off-the-shelf
  4. Replay (Scapy) — cut first if short on time; replay traffic looks like valid Modbus traffic to a naive signature rule, hardest of the four to get reliably flagged
- `run_cycle.py` is built **attack-agnostic** (accepts a list of attack steps and loops through them) from the start — this costs nothing extra to design in, and means whichever subset ends up demoed doesn't require reworking the runner.

## 3. Minimal Architecture for the Mock

- **Testbed:** unchanged from full project — Mininet + MiniCPS, 5 PLC hosts + 1 SCADA + 1 attacker — **confirmed already built and working locally**, nothing new to do here
- **Recon step (new):** a discovery script run from the attacker host — nmap sweep of the segment + Modbus Read Device Identification (FC 0x2B) query against the target PLC — real network probes, not simulated
- **Attack step:** one executor from the existing 4 scripts (`attacks/` in the full directory structure), run immediately after recon completes, against whichever PLC recon identified
- **Detection:** Suricata IDS on a mirrored OVS port, with custom Modbus rules — evaluates both the recon traffic and the attack traffic (§2a)
- **Logging:** Suricata's `eve.json` alert stream, correlated with a simple attacker-side log of what was sent and when — merged into one event log store (CSV/JSON is enough, no database needed)
- **Live visual GUI — RESOLVED, required (see §2b):** a network diagram showing the attacker PC, the network/testbed topology, and the IDS as distinct visible nodes, with the attack's traffic flow animated/highlighted live as each step (recon, then attack) happens — not just a static topology picture
- **Log table display:** a Streamlit page reading and rendering the merged log (`st.dataframe`) alongside the diagram, updating live as new events come in — same page, not a separate view
- **Score/output:** simple detected/missed + confidence value per step (recon and attack scored separately), no full DVS weighting needed yet

## 4. Directory (subset of the full project structure — nothing new needed for the testbed itself)

```
ascend-pg-webapp/
├── testbed/
│   ├── mininet_topology.py     # existing, confirmed working — add OVS mirror port config here
│   ├── plc_server.py           # existing, unchanged
│   └── scada_client.py         # existing, unchanged
├── attacks/
│   └── (whichever one of the 4 existing scripts is chosen for the impact step)
├── mock/
│   ├── recon_step.py            # NEW — nmap sweep + Modbus device ID query
│   ├── run_cycle.py             # NEW — runs recon_step then the chosen attack, in order
│   ├── suricata/
│   │   └── modbus_rules.rules   # NEW — custom Suricata rules for the recon + attack traffic
│   └── log_store.(csv|json)     # NEW — merged event log (Suricata eve.json + attacker-side log)
└── app/
    └── mock_live_view.py        # NEW, required — single Streamlit page: pyvis diagram (attacker/network/IDS + live attack flow) + live log table
```

## 5. Definition of Done (mock submission)

- [ ] Testbed starts cleanly (already true — confirmed working locally)
- [ ] OVS mirror port configured so Suricata sees full segment traffic
- [ ] Suricata running with custom Modbus rules, producing `eve.json` alerts
- [ ] Recon step executes successfully (nmap sweep + device ID query) and is visible in Suricata's log
- [ ] Chosen attack technique executes successfully immediately after, against the recon-identified target
- [ ] Detection component produces a result (detected/missed + confidence) for **each** step, not just the attack
- [ ] Every step of the cycle is logged with a timestamp, merged into one table
- [ ] Live diagram shows the attacker PC, network topology, and IDS as distinct nodes, with the attack's flow visibly reflected step-by-step as it happens
- [ ] Log table is visible alongside the diagram on the same view, updating live
- [ ] You can walk a panel through, live: "here's the testbed, watch the attacker scan it like a real intruder, watch the actual attack happen, watch the IDS catch (or miss) each stage on the diagram, here's the log proving it all happened"

## 5b. Schedule — RESOLVED: 4 days, 19 hours total

Locked in given the actual time available (Day 1 has the most hours, front-loaded deliberately onto the least-proven tools):

| Day | Hours | Goal |
|---|---|---|
| Day 1 | 10 | Install Suricata + verify basic alerting; get OVS mirror port working in the real topology; adapt an existing Modbus ruleset (not writing from scratch) for FDI and confirm Suricata sees real PLC traffic; build `recon_step.py` + attack-agnostic `run_cycle.py` sequencing |
| Day 2 | 3 | Merged log store (Suricata `eve.json` + attacker-side log combined) + basic/static log table view |
| Day 3 | 3 | pyvis diagram — attacker/network/IDS as distinct nodes, wired to poll the log and update state (periodic refresh, not smooth animation) |
| Day 4 | 3 | Full end-to-end integration, debug whatever breaks when everything runs together for the first time, rehearsal |

**Honest risk flag, unchanged from the estimate discussion:** 19 hours is roughly half the ~38-hour realistic estimate for the full scope (recon + FDI + diagram + log, all polished). This schedule is workable specifically *because* of the cut order below — treat it as the plan, not a guarantee.

**Cut order if behind schedule, cheapest/least-visible first:**
1. Animation smoothness (already descoped to periodic refresh)
2. Attempting DoS/MITM/Replay beyond the guaranteed FDI (§2c)
3. The recon step — if genuinely at risk, fall back to attack + detection + log only, without the "real attacker flow" framing
4. Proper OVS mirroring — fall back to running Suricata directly on the target PLC host's interface instead of a mirror port

## 6. Progress Tracker (mock submission only)

Same format/attribution rule as the full master file.

### Session 1 (mock) — Scope defined, IDS + recon-step design decided — *Abinraj*
- Confirmed the Mininet/MiniCPS testbed already exists and works locally — no rebuild needed for the mock
- Decided detection component: Suricata IDS on an OVS-mirrored port with custom Modbus rules, instead of the original rule-based-baseline-vs-trained-model tradeoff — real tool, no training data dependency (§2a)
- Decided the mock's attack flow should mirror real attacker behavior: a hardcoded recon step (nmap sweep + Modbus device ID query) runs before the impact attack, rather than a bare single attack — both steps are real network traffic and both get logged/detected
- Clarified and confirmed a scope boundary: the attacker's recon and attack scripts only ever touch the testbed over the network (no direct host/terminal access as part of the attack method); full Mininet host-shell access remains fine for the orchestration/test-harness script only
- **Resolved: live visual GUI is required, not optional.** Must show attacker PC, network topology, and IDS as distinct nodes on one diagram, with the attack's live flow reflected step-by-step, alongside a live-updating log table on the same view (§2b)
- **Resolved: attack script decision.** FDI (T0836) is the guaranteed, must-demo attack; DoS, MITM, then Replay attempted in that priority order only if time allows, cut from the bottom if behind schedule (§2c). `run_cycle.py` built attack-agnostic from the start so this doesn't need rework later.
- **Resolved: 4-day/19-hour schedule locked in** (§5b) — Day 1 (10 hrs) front-loaded onto Suricata + OVS mirroring + FDI rule + recon/runner scripting, since those are the least-proven pieces; Days 2–4 (3 hrs each) for logging, diagram, and integration/rehearsal. Flagged as roughly half the realistic ~38-hour estimate for full scope — workable only with the cut order in §5b actually being used if the schedule slips.

### Day 1 execution — Suricata install + Modbus config confirmed working — *Abinraj*
- Installed Suricata 8.0.3 (via `apt`) on the Ryzen 5 + Vega 11 machine — same machine as the testbed, confirming §7's last open question
- Enabled Modbus app-layer detection in `suricata.yaml` (`enabled: yes`, `detection-ports.dp: 502`) — validated clean with `suricata -T`
- Copied `modbus_rules.rules` into `/var/lib/suricata/rules/` (via WSL2's `/mnt/c/...` path to the Windows Downloads folder) and wired it into `rule-files:`
- **Bug found and fixed:** the MITM rule (`alert arp any any -> ...`) failed to parse — Suricata does not support `arp` as an alertable protocol at all (confirmed against Suricata's own rules documentation: only tcp/udp/icmp/http/tls/smb/dns/modbus/dnp3/etc. are valid protocol keywords, arp isn't among them). Removed the rule from `modbus_rules.rules`. Per §2c, MITM is priority #3 (attempted only if time allows) — when/if reached, real ARP-spoofing detection will need a separate tool (arpwatch), not a Suricata signature; noted as a design correction for later, not a blocker now.
- Also removed an unused leftover `suricata.rules` line from `rule-files:` (was producing a harmless but noisy warning)
- **Status: `suricata -T` now validates clean — 3 rules loaded (FDI, DoS, recon bonus), 0 failed, 0 skipped.** Suricata install + Modbus rule config is done. Next: start the testbed, set up the OVS mirror port, and confirm Suricata sees real PLC traffic.

### Day 1 execution (cont'd) — OVS mirror + Suricata live-traffic validation, recon-step Modbus test in progress — *Abinraj*
- OVS mirror port configured on `s1`: source ports `s1-eth1–5,7` (all PLCs + attacker), output to `s1-eth6` (scada/monitor host) — confirmed with `ovs-vsctl list Mirror`
- Suricata running on `scada-eth0` inside the `scada` Mininet host's namespace (not the root/system-wide instance — that one was found running via `systemctl` from initial `apt` install and has since been stopped + disabled to avoid interface/PID collisions)
- **Confirmed: OVS mirror delivers real traffic to Suricata.** Verified via `ping` (ICMP) and `nmap -sT -p 502` (plain TCP connect) — both showed up in Suricata's packet counters and `eve.json` flow logs on `scada-eth0`, proving the mirror pipeline works end-to-end
- **Confirmed: plain TCP/ICMP traffic correctly does NOT trigger the FDI/DoS/recon rules** — this is expected, not a bug: `modbus_rules.rules`' recon rule (`sid:9000004`) matches specifically on Modbus function 43/subfunction 14 (Read Device Identification), so bare port scans and pings have nothing to match against
- Started integrating `recon_step.py` (downloaded from earlier work, copied into `mock/`) — nmap sweep step works cleanly (found plc1's open port 502 correctly). Device-ID query against plc1 via pymodbus also appears to succeed at the network level, but:
  - **Bug found, not yet fixed:** `recon_step.py`'s `log_event()` crashes on `json.dumps()` because pymodbus's `read_device_information()` returns `bytes` values in the info dict, which aren't JSON-serializable as-is. Fix identified (decode bytes to str before logging) but not yet applied to the script.
  - **Still unconfirmed: whether the recon rule (sid:9000004) actually fires on the real device-ID query.** `eve.json`/`fast.log` checks after a full recon run showed no alert despite `app_layer.tx.modbus: 1` (Suricata did parse *a* Modbus transaction) — inconclusive on why the rule didn't match. Was mid-way through a `tcpdump -A` capture on `scada-eth0` to inspect the raw function/subfunction bytes pymodbus actually sends, to compare against the rule's expected `function 43, subfunction 14`, when a Mininet session restart (stale OVS controller on port 6653 from a crashed prior session) interrupted the test. Testbed, mirror, and Suricata have since been fully rebuilt and re-verified; `scada-eth0` confirmed UP after a brief interface flap during tcpdump. **Next: retry the tcpdump capture during a fresh recon run to inspect the actual Modbus PDU bytes and confirm/deny why the recon rule isn't matching.**

### Day 1 execution (cont'd 2) — recon_step.py bugs fixed, recon step now fully working end-to-end — *Abinraj*
- **Fixed the bytes-serialization crash.** Added a `_json_safe()` fallback encoder (decodes `bytes` to `str`, falling back to `.hex()` if not valid UTF-8) passed via `default=` to the `json.dumps()` call in `log_event()`. Fixes the root cause generally rather than patching just the device-ID call site, so any future script reusing `log_store.json` won't hit the same bug.
- **Fixed the hang risk.** `ModbusTcpClient(ip, port=MODBUS_PORT)` in `read_device_identification()` had no `timeout=`, unlike `plc_server.py`/`scada_client.py` (both use `timeout=3`) — this was the root cause of the very first recon run (09:29) hanging indefinitely after `device_id_query_start` with no result/error ever logged. Added `timeout=3` to match.
- **Confirmed via `nc -zv 10.0.0.1 502`** that the many `hosts_found: []` sweeps logged earlier were because the Mininet testbed/plc1 wasn't actually running during those attempts — not a script bug. Restarting `plc1`'s server before recon resolved it immediately.
- **Verified: `recon_step.py` now runs start-to-finish with no errors**, both before and after the timeout fix — real nmap sweep finds `10.0.0.1`, real Modbus Read Device Identification pulls back `{0: b'ASCEND-PG', 1: b'PLC', 2: b'1.0'}`, script exits cleanly with `[recon] done.`
- Recon step (T0846 + T0888) is now fully functional. Suricata rule-matching investigation (§7, sid:9000004) is unblocked and next.

### Day 1 execution (cont'd 3) — Root cause of sid:9000004 found and fixed: OVS mirror was wiped on every rebuild, Suricata was dead/stale, and the rule's subfunction clause was structurally broken — *Abinraj*
- **Root cause #1 (why the mirror wasn't delivering traffic): the OVS mirror config lives outside `mininet_topology.py`** — it was set up manually via `ovs-vsctl` in an earlier session and gets wiped every time the topology is torn down (`sudo mn -c`) and rebuilt, which happened repeatedly during today's debugging (MiniEdit exploration, cleanup runs). Fixed by writing a reusable `~/setup_mirror.sh` script (mirrors `s1-eth1–5,7` → `s1-eth6`) to re-run after every fresh topology launch. Confirmed working via a full raw packet capture on `scada-eth0` showing the complete Modbus TCP conversation, byte-for-byte (handshake + function 0x2b/MEI 0x0e request + PLC response with real device info).
- **Root cause #2 (why Suricata wasn't logging anything): the Suricata process had silently died and left a stale PID file** (`/var/run/suricata.pid`), which then blocked every restart attempt with "Aborting! pid file exists" while `pgrep` showed no process actually running. Fixed by removing the stale PID file before restarting: `sudo rm -f /var/run/suricata.pid`.
- **Root cause #3 (the actual rule bug, confirmed definitively): `sid:9000004`'s `subfunction 14` clause can never match for function 43.** Suricata's `modbus: function <x>, subfunction <y>` keyword syntax is documented and built around function 8's (Diagnostics) sub-function field — for function 43 (Encapsulated Interface Transport / Read Device ID), Suricata instead decodes the equivalent byte into a separate internal field (visible in `eve.json` as `mei.raw`/`mei.code`), which the `subfunction` keyword never checks. Confirmed via a temporary `function 43`-only test rule (`sid:9000099`), which fired cleanly and logged `"mei":{"raw":14,"code":"RdDevId"}` in the alert JSON — proving Suricata parses the MEI value correctly, just not into the field the original rule was checking.
- **Fix applied:** `sid:9000004` rewritten to `modbus: function 43;` (subfunction clause dropped, bumped to `rev:2`). This is still a meaningful recon signal on its own — function 43/MEI traffic is rare in normal PLC/SCADA polling, so matching on the function code alone reliably flags device-ID queries without false-positive risk from normal read/write register traffic.
- General debugging lesson worth keeping: **any manual `ovs-vsctl`/Suricata setup done outside `mininet_topology.py` does not survive a topology rebuild** and must be reapplied every fresh run — worth eventually folding the mirror setup and Suricata launch into the topology script itself (or a wrapper script) so this class of bug can't resurface once the mock is stable.

## 7. Adaptive Attacker Design

Following from a request to make the attack sequence less deterministic — currently the attacker always targets plc1 with FDI and is always caught, which demonstrates detection works but shows no attacker agency or variation.

**Why FDI is caught 100% of the time — confirmed, not a guess:** the rule (`sid:9000001`) is `modbus: access write holding;` with no other condition — it fires on *any* write to *any* holding register from *any* source. Since an FDI attack's entire purpose is writing a falsified value into a holding register, there's no way to perform the attack without triggering exactly what the rule watches for. This is a deliberate property of the rule (broad, zero false-negative risk) — not a weakness in the attacker script, and not something an adaptive attacker could route around while still doing FDI.

**Where genuine variation actually exists — confirmed via the DoS rule's real text:**
```
alert modbus any any -> any any (msg:"ASCEND-PG DoS - Modbus Request Flood (T0814)";
  flow:to_server; app-layer-event:modbus.flooded; classtype:attempted-dos; sid:9000002; rev:1;)
```
This reuses Suricata's built-in `modbus.flooded` app-layer event, which only fires once **unreplied requests exceed a threshold (500 by default)**. Unlike FDI, this is genuinely evadable: a request volume that stays under 500 unreplied requests will not trigger it at all. This gives a real two-stage attack: a "quiet" flood (e.g. 300 requests) goes undetected, an escalated "loud" flood (600+) crosses the threshold and gets caught — driven by Suricata's actual counting logic, not scripted.

**Recon's detection profile (was TBD in the original design, now resolved):** per the Day 1 investigation (§6), `sid:9000004` matches `function 43` alone (any Modbus Read Device ID request) — also effectively unconditional like FDI, not a quiet/evadable technique.

**Technique catalog — current, accurate detection profiles:**
| Technique | Rule | Detection profile |
|---|---|---|
| Recon (T0846/T0888) | sid:9000004 | Unconditional — any function-43 request is caught |
| FDI (T0836) | sid:9000001 | Unconditional — any holding-register write is caught |
| DoS (T0814) | sid:9000002 | **Threshold-based** — evadable below ~500 unreplied requests, catchable above |

**Detection-feedback loop design (to build):**
1. **Recon** (existing `recon_step.py`) runs first, unchanged — establishes the target.
2. **Attempt a technique** against the recon-identified target.
3. **Poll for detection feedback**: shortly after the attempt, query Suricata's `eve.json` for a new alert matching the attacker's source IP and a timestamp after the attempt started — reusing `run_cycle.py`'s existing `find_alerts_for_window()`. A short poll window (1-2s, a couple retries) is enough since Suricata writes alerts near-real-time.
4. **Branch on the result:**
   - **Detected** → log it, then either stop and report "caught," or switch to a *different* technique/target and retry, capped at 2-3 attempts total so a live demo doesn't run indefinitely.
   - **Not detected** → the "gets further into the network" case — escalate (e.g. bigger DoS burst) or proceed to the next stage rather than stopping.
5. Every attempt, detection check, and branch decision gets logged to the shared JSON store with the same event pattern `recon_step.py` already uses, so the diagram/log table can show *why* the attacker's path changed, not just that it did.

**Concrete near-term branch, given the real (not assumed) detection profiles above:** recon (always caught, so it's a declared/logged step but not a stealth move) → FDI attempt (always caught) → on catch, fall back to a slow/low-rate DoS instead (may or may not be caught depending on rate vs. the 500-request threshold) → if that DoS goes undetected, escalate its rate on the next burst until it crosses the threshold and gets caught for real.

**Concrete next build (design resolved this session, not yet built — see Day 3/4 (cont'd) entry in §6):** `modbus_dos_attack.py` with a tunable request count/rate, built as **raw TCP/MBAP fire-and-forget** (pymodbus's synchronous client structurally can't produce the unreplied requests `modbus.flooded` needs; one wire-level caveat to verify empirically — whether burst rate or deliberately unanswered requests is the lever against a healthy responding PLC), plus a `run_cycle.py` extension that runs DoS "quiet" first (expected NOT DETECTED, demonstrating the attacker proceeding further undetected) then "loud" (expected DETECTED) — giving the demo genuine detected/not-detected variation instead of 100% detection every step.

**Open implementation questions:**
- Poll timing/buffer for checking `eve.json` after a DoS burst (flood detection may have different latency characteristics than the FDI single-write case already tuned via `DETECTION_SEARCH_BUFFER_SEC`)
- Whether "switch technique" on detection should also switch *target* (e.g. retry FDI against plc2 instead of plc1) rather than keeping the target fixed and only varying technique — switching target is likely more visually interesting on the live diagram (shows the attacker probing further into the network, not just retrying in place), but adds complexity to the branch logic
- Whether to cap retries/escalation steps to keep the mock's runtime bounded for a live demo

## 8. Open Questions Carried Forward

- All previously open questions in this section are now resolved — see Day 1 execution (cont'd 3) log above for the full root-cause chain and fix. No open questions remain for the recon-detection path as of this session.

### Day 1 execution (cont'd 4) — FDI attack detection confirmed working, first try — *Abinraj*
- Ran `modbus_fdi_attack.py --target 10.0.0.1 -a 0 -v 9999` against the live testbed (same working Suricata/mirror setup from the recon fix, still up)
- **`sid:9000001` (FDI - Holding Register Write, T0836) fired correctly, no debugging needed** — alert JSON shows `function_code:"WrSingleReg"`, `write:{"address":0,"data":9999}`, exactly matching the attack script's actual write. The `access write holding` rule syntax doesn't share the function/subfunction bug found in the recon rule.
- **Minor non-blocking observation:** three near-identical alerts fired for the single write (same data, 3 different `flow_id`s, all within ~1ms of each other) — likely a multi-threaded AF_PACKET capture artifact (multiple Suricata worker threads each flagging the same flow), not the attack script actually sending 3 writes. Needs deduplication in Day 2's log-merging logic, but doesn't affect detection correctness.
- **Both core detection paths (recon T0846/T0888 and FDI T0836) are now confirmed working end-to-end** against the live testbed. §2 items 1–3 (testbed, recon+attack sequence, IDS evaluating both) are done. Next: §2 item 4 (merged log table) and item 5 (pass/fail per step) — Day 2 scope.

### Day 2 — run_cycle.py built and confirmed working on first run — *Abinraj*
- Built `mock/run_cycle.py`: attack-agnostic runner driven by a `STEPS` list of dicts (script, args, MITRE techniques, Suricata `sid`s to watch for) — adding DoS/MITM/Replay later (§2c, if time allows) means adding one dict entry, no other code changes needed
- Runs each step as a subprocess, timestamps start/end, then scans Suricata's `eve.json` for matching alerts within that step's time window (+3s buffer for alert-write lag) to produce a DETECTED/NOT DETECTED verdict per step
- Merges the attacker-side `log_store.json` events with the correlated Suricata alerts into one timestamp-sorted log, written to `mock/cycle_report.json` — satisfies §2 items 4 (log table) and 5 (pass/fail per step) without needing the full Defense Visibility Score
- **Confirmed working on the very first run**, no debugging needed: recon step → `DETECTED` (1 alert, sid:9000004), FDI attack step → `DETECTED` (3 alerts, sid:9000001)
- **Observation carried over from earlier manual FDI test, now confirmed systematic**: FDI step consistently produces 3 near-duplicate alerts for one logical write (same signature, microsecond-apart timestamps) — confirmed to be a Suricata multi-worker/AF_PACKET artifact, not `modbus_fdi_attack.py` sending multiple writes. **Not yet fixed** — needs deduplication (by `flow_id` or a small time-epsilon collapse) before this feeds the Day 3 live diagram/log table, so the UI doesn't visually show the FDI attack "firing 3 times."
- Day 1 and Day 2's core logic are both effectively complete. Remaining per §5b: Day 3 (pyvis diagram wired to `cycle_report.json`) and Day 4 (integration + rehearsal).

### Day 3 — build_diagram.py built, log table renders, network diagram currently blank — *Abinraj*
- Built `mock/build_diagram.py`: generates a self-contained `mock/diagram.html` using vis-network.js directly (not pyvis's wrapper, not Streamlit — chosen for full control over node appearance per explicit requirement: distinct typed icons per device like GNS3/MiniEdit, no emoji, not plain labeled circles)
- Hand-drawn SVG icons (base64 data URIs, no external image files) for each node type: PLC = server rack silhouette, SCADA = monitor, attacker = laptop (red-toned accent), IDS = shield with checkmark, switch = port-strip icon
- Reads `mock/log_store.json` + `mock/cycle_report.json` to determine the most recent step's stage/detection result and colors the attacker→plc1 edge accordingly (green = detected, red = not detected); IDS node linked with a dashed line (passive mirror tap, not live traffic)
- Auto-refresh via `<meta http-equiv="refresh" content="5">` — periodic reload per §5b's cut-down scope, not smooth animation
- **First run: log table renders correctly with real merged data (attacker + Suricata events, correct timestamps/stages/techniques). Network diagram area is blank — currently debugging via browser console (F12) to find the actual JS error before guessing further; leading suspects are the vis-network CDN version (9.1.2) possibly not resolving, or a malformed embedded JSON/JS syntax issue in the generated `<script>` block.**
- **Blank-diagram bug found and fixed:** browser console showed `Uncaught ReferenceError: vis is not defined`. Root cause: the CDN script tag pointed at `.../vis-network/9.1.2/vis-network.min.js`, which doesn't export a standalone `vis` global — the correct bundle lives under a `standalone/umd/` subpath. Fixed to `https://cdnjs.cloudflare.com/ajax/libs/vis-network/10.1.0/standalone/umd/vis-network.min.js` (confirmed real via cdnjs + official vis-network docs). **Diagram now renders correctly** with the custom typed icons and live-state edge coloring, confirmed visually.

### Day 3/4 — Adaptive attacker design decided (S7), build deferred to next session — *Abinraj*
- Raised that the mock's current attack flow is deterministic and uninteresting: attacker always targets plc1 with FDI and is caught 100% of the time, with no attacker agency or possibility of evading detection
- **Confirmed why FDI is always caught, precisely:** `sid:9000001`'s rule (`modbus: access write holding;`) is unconditional — any holding-register write from any source triggers it, and FDI's entire purpose is writing to a holding register, so there is no way to perform the attack without matching the rule. This is a deliberate property of the rule (broad, no false-negative risk), not a script limitation.
- **Found genuine evadable detection surface in the DoS rule** (`sid:9000002`), which reuses Suricata's built-in `modbus.flooded` app-layer event — only fires past a threshold (500 unreplied requests by default). A request volume kept under that threshold would not be detected at all, unlike FDI/recon which are both unconditional.
- Added new §7 (Adaptive Attacker Design) to this file covering: the FDI/recon-are-unconditional finding, the DoS threshold as the real evasion opportunity, a technique-detection-profile table, the detection-feedback loop design (poll `eve.json`, branch on caught/not-caught), and open implementation questions (poll timing, escalation behavior, retry cap). Old §7 (Open Questions) renumbered to §8.
- **Decided next build (not yet started):** `modbus_dos_attack.py` with a tunable request count, plus extending `run_cycle.py` to run a "quiet" DoS burst first (expected NOT DETECTED — demonstrates the attacker proceeding further before being caught) followed by an escalated "loud" burst (expected DETECTED) — giving the demo real detected/not-detected variation instead of every step being caught. Deferred to the next session.

### Day 3/4 (cont'd) — Next build locked in: `modbus_dos_attack.py` design resolved — raw TCP/MBAP fire-and-forget — *Abinraj*
- **Starting point for this session confirmed: build `modbus_dos_attack.py`**, the concrete next build deferred at the end of the last session (§7). Nothing blocks it — recon detection (sid:9000004) and FDI detection (sid:9000001) are confirmed working, `run_cycle.py` runs the full recon→attack→verdict cycle, and the diagram renders. DoS is the first technique that gives the demo genuine detected/not-detected variation, since `modbus.flooded` is threshold-based (~500 unreplied requests) rather than unconditional like FDI/recon.
- **Resolved the mechanism question: raw TCP/MBAP, not pymodbus.** `ModbusTcpClient` is synchronous — send, then block for the reply — so a vanilla client loop keeps every request answered and the outstanding-request count can never accumulate. `modbus.flooded` needs a pile of genuinely *unreplied* requests, which pymodbus structurally cannot produce. So the script talks a raw socket directly: hand-builds a minimal Modbus read-holding-registers PDU (MBAP header + FC 0x03, unit ID, start address, quantity), fires it at the target, and moves straight to the next request without reading the response. `--count` and `--delay` are tunable so we can test under (quiet, ~300) and over (loud, ~600) the 500-request threshold on demand.
- **Honest flag — verify empirically before trusting the threshold logic:** "unreplied" must hold on the wire that *Suricata* sees, not just in the attacker's socket. If plc1 answers read-holding-registers requests normally, those responses travel the mirror too, Suricata pairs request→response, and the outstanding count collapses — so fire-and-forget alone may not accumulate past 500 against a healthy PLC. The real control variables are burst **rate** (outpacing the PLC's reply throughput so requests stay in flight) or **deliberately unanswered requests** (e.g. a unit ID / address range the server won't answer). Plan: first confirm on the live testbed which mechanism actually makes `modbus.flooded` fire, then fix `--count`/`--delay` around that.
- Following step (unchanged from §7, next after the script): extend `run_cycle.py` to run DoS "quiet" first (expected NOT DETECTED, attacker proceeds further undetected) then "loud" (expected DETECTED) — giving the demo real detected/not-detected variation.

### Day 3/4 (cont'd 2) — modbus_dos_attack.py built, deployed to testbed, rules re-validated clean — *Abinraj*
- Built `modbus_dos_attack.py` per the resolved design (§6 Day 3/4 cont'd): raw TCP/MBAP fire-and-forget flood. `build_mbap_frame()` hand-packs the Modbus/TCP read-holding-registers request (MBAP header + FC 0x03, unit ID, start addr, quantity); verified byte-exact (`000100000006010300000001` = txid 1, proto 0, length 6, unit 1, FC 0x03, addr 0, qty 1).
- `run_attack(target_ip, count, delay, unit_id, port)` usable standalone and via the runner; standalone `main()` (`--target/--count/--delay/--unit/--port/--log`) supports under/over-threshold experiments, logging `dos_start`/`dos_result`/`dos_error` to the shared store. Defaults are quiet (count=300, delay=0.01) so a bare run won't nuke a demo.
- **Deployed to testbed:** copied to `~/ascend-pg-webapp/testbed/mock/modbus_dos_attack.py`. **Rules re-validated:** `suricata -T -c /etc/suricata/suricata.yaml -l /tmp/<dir>` — a writable `-l` override sidesteps the `/var/log/suricata` permission error, so validation needs no sudo → "Configuration provided was successfully loaded" — all rules parse clean, including the rev:2 recon rule and the DoS rule (sid:9000002).
- **Confirmed: the deployed rules already had the rev:2 fix** — `/var/lib/suricata/rules/modbus_rules.rules` carries `modbus: function 43;` sid:9000004 rev:2. The local `Project_files` copy was stale; now synced to match (the fix needed no testbed-side action).
- **Discrepancy discovered: the testbed's `run_cycle.py` is NOT the `Project_files` copy.** The deployed runner drives a `STEPS` list of dicts (script/args/techniques/detect_sids) via `subprocess` + `find_alerts_for_window()`/`cycle_report.json` — matching the master file's Day 2 description exactly. The `Project_files` `run_cycle.py` (ATTACK_STEPS/importlib registry) is an older alternate draft that was never deployed. **Correct integration point for DoS is a new `STEPS` entry in the testbed runner** (one dict: script `modbus_dos_attack.py`, args, `detect_sids:[9000002]`); quiet and loud become two entries, which fits the §7 quiet→loud design with zero runner rework.
- **Design refinement from reading `plc_server.py`: the "unanswered requests" lever is off the table for this testbed.** `build_context()` returns `ModbusServerContext(devices=device, single=True)` — pymodbus's `single=True` serves the single device context for *any* requested unit ID, and an out-of-range register address yields an exception response (0x83), which Suricata still pairs as a reply. Either way the PLC answers, so genuinely unreplied requests can't be manufactured via `--unit` or bad addresses. **The operative lever against this PLC is burst RATE** (requests outpacing the single-threaded pymodbus server's reply throughput, amplified by our non-reading socket → TCP back-pressure stalls responses). The empirical test should therefore focus on `delay=0` (loud) vs. `delay ≥ ~0.05` (quiet), not unit-ID tricks — still to be confirmed on the wire.
- **Status: script built, frame-verified, deployed, rules validated clean. Step 2 — the empirical threshold test (does a delay=0 burst actually fire `modbus.flooded` against plc1) — still needs the live testbed up (Mininet + `setup_mirror.sh` + Suricata on scada-eth0).**

### Day 3/4 (cont'd 3) — Empirical threshold test DONE on live testbed: burst rate fires `modbus.flooded`; quiet/loud demo pair confirmed — *Abinraj*
- **Brought the live testbed fully up (this session's debugging path, worth keeping for Day 5+):** the root cause of every earlier PLC bind failure was the Mininet topology never actually running — a stale `ovs-controller` (PID 707) held port 6653 and killed `mininet_topology.py` at "Adding controller". Killed it, relaunched clean (`sudo mn -c` first — this wipes OVS, so `setup_mirror.sh` had to be re-run and was, restoring `modbus-mirror`), started plc1's server (`plc1 python3 plc_server.py -i10.0.0.1 ...`), confirmed `Server listening.` + `10.0.0.1:502` via `ss`.
- **Suricata runtime gotchas (testbed, not rules):** `pgrep` on this WSL2 box can't see root-owned processes — `ps aux | grep -i suricata` is the reliable check (a backgrounded suricata from 17:10 was alive the whole time; earlier "not running" reads were pgrep lies). Launching via `scada sudo suricata ... &` from the mininet CLI gets killed when the CLI command returns; use daemon mode `scada sudo suricata -c /etc/suricata/suricata.yaml -i scada-eth0 -D`. Two overlapping instances fought over af-packet `cluster-id 1` (fanout error) — cleaned down to one `-D` instance (8 workers, clean start). Modbus app-layer decoding confirmed working: 6,527 `modbus` events in `eve.json`, mirror carried 152,400 bytes / 1,917 packets to scada-eth0.
- **THE RESULT — burst rate DOES fire `modbus.flooded`, confirmed empirically:**
  - `--count 600 --delay 0` (loud) → **DETECTED**: `sid:9000002` fired 17:57:50Z, src 10.0.0.66 → dst 10.0.0.1, one alert per burst.
  - `--count 300 --delay 0.05` (quiet) → **BORDERLINE**: fired once (17:46:47Z) on the first test, did NOT fire on an identical re-run. Timing-dependent — the PLC's replies sometimes keep pace, sometimes don't.
  - `--count 100 --delay 0.05` (safe quiet) → **NOT DETECTED** across runs.
  - Confirms the (cont'd 2) hypothesis: against this `single=True` PLC the operative lever is burst **rate** (outpacing the single-threaded pymodbus server's reply throughput so the outstanding count spikes past ~500 then drains), not unit-ID/address tricks.
- **Demo pair locked in for §7's quiet→loud sequence:** `dos_quiet` = `--count 100 --delay 0.05` (undetected → attacker proceeds further) and `dos_loud` = `--count 600 --delay 0` (detected). Margin on both sides; the borderline 300 value stays out of the demo.
- **Next step (unchanged from cont'd 2):** wire both DoS steps into the testbed runner's `STEPS` (two dicts: script `modbus_dos_attack.py`, quiet then loud, `detect_sids:[9000002]`), then run the full `run_cycle.py` recon → quiet DoS → loud DoS → verdict pass.

### Day 3/4 (cont'd 4) — dos_quiet + dos_loud wired into runner, full cycle run, dos_loud NOT DETECTED bug diagnosed and fixed — *Abinraj*
- **Wired dos_quiet + dos_loud into testbed `run_cycle.py`** via two new `STEPS` entries (script `modbus_dos_attack.py`, quiet: 100@0.05, loud: 600@0, both `detect_sids:[9000002]`). Full step order: recon → fdi_attack → dos_quiet → dos_loud.
- **First full cycle run result:** recon=DETECTED(4), fdi_attack=DETECTED(4, though pymodbus threw `ModbusIOError: No response received after 3 retries` — the FDI write likely still hit the wire before the timeout), dos_quiet=NOT DETECTED(0) ✓ expected, **dos_loud=NOT DETECTED(0) ✗ UNEXPECTED** — manual testing confirmed 600@0 fires sid:9000002.
- **Root cause diagnosed:** Suricata's `modbus.flooded` alert fires on **flow timeout**, not immediately when the threshold is exceeded. Evidence from `eve.json`: the alert's `timestamp` is `19:07:38` (10 minutes after the flood) but `flow.start` is `18:57:35.998` (right when dos_loud began). The `pkt_src` field confirms: `"stream (flow timeout)"`. The original `find_alerts_for_window()` matched on `entry["timestamp"]` (the alert timestamp), which was 10 minutes outside the 3-second detection window. Meanwhile, the `flow.start` field — which IS within the step's time window — was never checked.
- **Fix applied (two patches to `run_cycle.py`):**
  1. `find_alerts_for_window()` now matches on `entry["flow"]["start"]` instead of `entry["timestamp"]`, with a fallback to alert timestamp for rules that don't produce flow data (e.g. packet-level rules like sid:9000001/9000004).
  2. Added **post-cycle re-scan**: after all steps complete, if any steps were NOT DETECTED, the runner waits `FLOW_TIMEOUT_SEC` (660s, covers Suricata's default TCP flow timeout) then re-scans eve.json for those steps. This handles the case where the flow-timeout alert hasn't been generated yet when the per-step search runs.
- Both patches validated: `ast.parse()` confirms SYNTAX_OK, deployed to testbed.
- **Next:** re-run the full cycle with the fixed runner. The re-scan will add ~11 minutes to the cycle runtime (only for undetected steps), which is acceptable for the demo — can be explained as "Suricata's flow-based detection engine processes the flood retrospectively."

### Day 5 — Live testbed debugging session: PLC server instability, FDI write failures, detection pipeline gaps — *Abinraj*
- **Problem 1: PLC server (pymodbus `StartTcpServer` with `single=True`) is single-threaded and unreliable under load.** After handling some requests, it stops responding to Modbus application-layer writes (FDI) while still accepting TCP connections. Symptoms:
  - `Modbus Error: [Input/Output] No response received after 3 retries` from attacker/client
  - `Cancel send, because not connected!` from pymodbus client
  - `ss -tlnp | grep 502` shows LISTEN but no response to writes
  - DoS attack (raw TCP fire-and-forget) works because it doesn't wait for responses
  - Root cause: single-threaded server context drops/closes connections after sustained traffic
- **Problem 2: Full detection pipeline was NOT running during attack cycles** — all steps showed `NOT DETECTED` because 4 components must run simultaneously:
  1. All 5 PLC servers (`plc1`–`plc5`) listening on their IPs:502
  2. OVS mirror port (`setup_mirror.sh` on host: `s1-eth1–5,7` → `s1-eth6`)
  3. Suricata daemon on `scada-eth0` inside Mininet (`sudo suricata -c /etc/suricata/suricata.yaml -i scada-eth0 -D`)
  4. SCADA client polling all 5 PLCs (`python3 scada_client.py --targets 10.0.0.1 10.0.0.2 10.0.0.3 10.0.0.4 10.0.0.5 --interval 1.0 --log log_store.json &`)
  - Previous runs had only attacker + 1 PLC running; Suricata/mirror/SCADA were missing
- **Problem 3: PLC server restart procedure unstable in Mininet CLI.** Argument parsing fails without `bash -c "..."` wrapper; processes hang; `ss -tlnp` blocks. Fix: use `mininet> plcX bash -c "python3 plc_server.py -i10.0.0.X -p502 &"` and verify with `mininet> plcX bash -c "ss -tlnp | grep 502"`.
- **Fix applied to diagram: `updateNormalTraffic()` already implemented in `build_diagram.py` (lines 103-120)** — reads `log_store.json` for `normal_traffic` stage events and renders steady blue SCADA→PLC links. Verified working after adding test events via `add_test_traffic.py` and regenerating diagram.
- **Current status:** Need clean Mininet restart → start all 5 PLCs → start OVS mirror → start Suricata → start SCADA client → run `run_cycle.py` with fixed flow-timeout detection logic.
- **Open:** Consider patching `modbus_fdi_attack.py` to use raw socket fire-and-forget (like DoS) since pymodbus synchronous client can't reliably write to the unstable single-threaded server.
