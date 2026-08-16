# Day 1 Setup — Suricata + OVS Mirror Port (ASCEND-PG mock)

Run these on the same WSL2/Ubuntu machine as your Mininet testbed. Do steps 1–4
BEFORE touching Mininet — validate Suricata's config standalone first, don't
debug Suricata and Mininet/OVS integration at the same time.

## 1. Install Suricata

    sudo apt update
    sudo apt install -y suricata

Verify:

    suricata --build-info | head -20

## 2. Enable Modbus detection in suricata.yaml

Open `/etc/suricata/suricata.yaml`, find the `app-layer: protocols:` block,
and add/edit the `modbus` section under it:

    modbus:
      enabled: yes
      detection-ports:
        dp: 502
      stream-depth: 0

If a `modbus:` section already exists but is commented out or `enabled: no`,
just flip it — don't duplicate the block. Without `enabled: yes` + the
`detection-ports`, Suricata will still start but Modbus rules silently won't
match anything — this is the single most likely "why isn't it detecting
anything" trap, so double check it.

## 3. Point Suricata at the custom rules

In the same `suricata.yaml`, find `rule-files:` and add:

    rule-files:
      - modbus_rules.rules   # this project's custom rules (in this kit)
      - modbus-events.rules  # ships with Suricata — flood/invalid-value events, reused for DoS

Copy `modbus_rules.rules` (from this kit) into Suricata's rules directory
(usually `/etc/suricata/rules/` — check `default-rule-path:` near the top of
suricata.yaml) or point `rule-files:` at its absolute path directly.

## 4. Validate config before touching Mininet

    sudo suricata -T -c /etc/suricata/suricata.yaml -v

Fix anything it complains about here first.

## 5. Set up the OVS mirror port (do this AFTER your Mininet topology is up)

In a separate terminal, with `mininet_topology.py` already running:

    # Find your bridge name (usually s1 for a single-switch topology)
    sudo ovs-vsctl show

    # Mirror ALL traffic on the bridge to a chosen monitor port.
    # Replace <bridge> with your actual switch name, and <monitor-port>
    # with the OVS port your monitor host is attached to (the SCADA host is
    # fine to double as the monitor for the mock — no need for a 7th host).
    sudo ovs-vsctl -- set Bridge <bridge> mirrors=@m \
      -- --id=@p get Port <monitor-port> \
      -- --id=@m create Mirror name=ascendpg-mirror select-all=true output-port=@p

Verify it's attached:

    sudo ovs-vsctl list Mirror

## 6. Run Suricata against the monitor interface

    sudo suricata -c /etc/suricata/suricata.yaml -i <monitor-host-interface> -v

Watch `/var/log/suricata/eve.json` for alerts as you generate test traffic.
Before running the real recon/attack scripts, do one manual sanity check:
from any host, do a plain pymodbus read/write against a PLC and confirm
Suricata logs *something* — proves the pipeline is alive before you add
recon/attack complexity on top.

## Known risk (already flagged in the mock master file)

If `select-all=true` mirroring doesn't behave cleanly under WSL2's OVS (WSL2
+ OVS compatibility has already bitten this project once, during the
original Mininet install), the fallback is running Suricata directly on the
target PLC host's own interface instead of a proper mirror port. Less
architecturally clean, but still real detection, and much faster to stand
up if the mirror port fights you — this is exactly the 4th item in the
mock file's cut-order list.
