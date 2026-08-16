# ASCEND-PG Mock Submission — Quick Start

This folder contains the complete, self-contained mock submission. It demonstrates an end-to-end attack → detection → logging cycle against a real Mininet/MiniCPS testbed with Suricata IDS.

## Directory Structure
```
mock/
├── mininet_topology.py     # 5 PLCs + 1 SCADA + 1 attacker (Mininet)
├── plc_server.py           # Modbus TCP server (pymodbus) on each PLC
├── scada_client.py         # SCADA polling client
├── setup_mirror.sh         # OVS mirror port → SCADA host (Suricata tap)
├── modbus_rules.rules      # Custom Suricata rules (FDI, DoS, Recon)
├── mock/
│   ├── recon_step.py       # T0846 nmap sweep + T0888 Modbus Device ID query
│   ├── modbus_fdi_attack.py  # T0836 Holding Register Write (guaranteed attack)
│   ├── modbus_dos_attack.py  # T0814 Modbus flood (raw TCP/MBAP, fire-and-forget)
│   ├── run_cycle.py        # Attack-agnostic runner: recon → FDI → DoS quiet → DoS loud
│   ├── build_diagram.py    # Generates diagram.html (vis-network.js, live edge colors)
│   ├── diagram.html        # Live topology diagram (auto-refresh 5s)
│   └── log_store.json      # Merged attacker + Suricata event log (runtime)
├── ASCENDPG_MOCK_SUBMISSION_MASTER.md  # Full design doc + progress tracker
├── DAY1_CHECKLIST.md       # Day 1 runbook
└── suricata_setup.md       # Suricata install + config steps
```

## Prerequisites (WSL2 Ubuntu)
- Mininet + MiniCPS installed
- Suricata 8+ installed (`sudo apt install suricata`)
- OVS (`openvswitch-switch`)
- Python: `pymodbus==3.14.x`, `scapy`, `python-nmap`

## Suricata Setup (one-time)
1. Edit `/etc/suricata/suricata.yaml`:
   ```yaml
   app-layer:
     protocols:
       modbus:
         enabled: yes
         detection-ports:
           dp: 502
   rule-files:
     - modbus_rules.rules
   ```
2. Copy rules: `sudo cp modbus_rules.rules /var/lib/suricata/rules/`
3. Validate: `sudo suricata -T -c /etc/suricata/suricata.yaml -v`

## Running the Mock Cycle

### 1. Start the testbed (needs sudo)
```bash
# Terminal 1: launch Mininet topology
cd ~/ascend-pg-webapp/testbed   # or wherever you deploy
sudo python3 mininet_topology.py
# Mininet CLI appears — keep this open

# Terminal 2 (new): configure OVS mirror
sudo bash ~/setup_mirror.sh     # mirrors s1-eth1..5,7 → s1-eth6 (scada)

# Terminal 3 (new): start plc1 server inside its namespace
mininet> plc1 python3 plc_server.py -i 10.0.0.1 -p 502 &
# Verify: mininet> plc1 ss -tlnp | grep 502

# Terminal 4 (new): start Suricata on scada-eth0 (daemon)
mininet> scada sudo suricata -c /etc/suricata/suricata.yaml -i scada-eth0 -D
```

### 2. Run the full cycle (from attacker host inside Mininet)
```bash
mininet> attacker python3 mock/run_cycle.py
```
Expected output (recent verified run, 2026-08-12):
```
[recon]       → DETECTED  (4 alerts, sid:9000004)
[fdi_attack]  → DETECTED  (4 alerts, sid:9000001)
[dos_quiet]   → NOT DETECTED (0 alerts, sid:9000002)
[dos_loud]    → DETECTED  (1 alert,  sid:9000002 — flow-timeout fix works)
```

The runner writes `mock/cycle_report.json` with merged log + per-step verdicts.

### 3. View the live diagram
Open `mock/diagram.html` in a browser. It auto-refreshes every 5s and shows:
- Attacker PC, 5 PLCs, SCADA, IDS as distinct typed icons
- Edge attacker→target colored: green=detected, red=not detected
- Dashed line from IDS to switch (passive mirror tap)

## Key Implementation Notes
- **Recon rule (sid:9000004)**: matches `modbus: function 43` (Read Device ID). The `subfunction` clause was dropped — Suricata only decodes subfunction for FC8, not FC43.
- **FDI rule (sid:9000001)**: `modbus: access write holding` — unconditional, catches any holding-register write.
- **DoS rule (sid:9000002)**: reuses Suricata's built-in `modbus.flooded` (threshold ~500 unreplied requests). `run_cycle.py` matches on `flow.start` (not alert timestamp) + does a 660s post-cycle re-scan for flow-timeout alerts.
- **modbus_dos_attack.py**: raw TCP/MBAP fire-and-forget; pymodbus synchronous client can't generate unreplied requests. Quiet=100@0.05s, Loud=600@0s.

## Cut Order (if time runs short)
1. Animation smoothness → periodic refresh (already done)
2. DoS/MITM/Replay beyond FDI
3. Recon step
4. OVS mirror → run Suricata on target PLC interface directly

---
*Generated from `ASCENDPG_MOCK_SUBMISSION_MASTER.md` progress tracker. Last verified cycle: 2026-08-12 12:36–12:47 UTC.*