# Day 1 Checklist (10 hrs) — ASCEND-PG mock

Follow `mock/suricata_setup.md` for the detailed commands. This is the
order-of-operations, matching the mock master file's §5b schedule and cut
order.

- [ ] **1. Install Suricata standalone** (setup.md §1) — don't touch Mininet yet
- [ ] **2. Enable Modbus app-layer detection in suricata.yaml** (setup.md §2) —
      the `enabled: yes` + `detection-ports.dp: 502` trap is the #1 "why is
      nothing detecting" cause, double check it
- [ ] **3. Add `modbus_rules.rules` + `modbus-events.rules` to `rule-files:`**
      (setup.md §3)
- [ ] **4. Validate config** with `suricata -T` (setup.md §4) — fix everything
      here before moving to Mininet
- [ ] **5. Start your existing, already-working testbed** (`mininet_topology.py`)
- [ ] **6. Set up the OVS mirror port** (setup.md §5) — if this fights you,
      fall back immediately to running Suricata on the target PLC's own
      interface rather than burning hours here (cut-order item #4)
- [ ] **7. Run Suricata against the monitor interface** (setup.md §6), confirm
      it logs *something* from a manual pymodbus read/write before moving on
- [ ] **8. Drop `recon_step.py` and `run_cycle.py` into your project's `mock/`
      folder**, update the `ATTACK_STEPS` registry in `run_cycle.py` to point
      at your real `fdi_attack.py` module/function path
- [ ] **9. Run `python3 mock/run_cycle.py`** (fdi-only by default) from the
      attacker host, confirm: recon traffic appears in `eve.json`, FDI attack
      traffic appears in `eve.json`, and `mock/log_store.json` has a full,
      sensible event sequence
- [ ] **10. If time remains**, re-run with `--steps fdi dos` then
      `--steps fdi dos mitm`, adding one Suricata rule verification at a time
      — don't add all three at once, that's how a passing FDI run turns into
      an undebuggable evening

If you're still on step 6 or 7 by hour 8, that's the signal to invoke the
cut order (mock master file §5b) rather than pushing further into Day 1's
buffer — Days 2–4 need Day 1's pipeline working, even in fallback form, more
than they need it working the "proper" way.
