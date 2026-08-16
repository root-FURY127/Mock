"""
ASCEND-PG testbed/scada_client.py

Real Modbus TCP SCADA polling client, built directly on pymodbus
(3.14.x API). Polls one or more PLC hosts' holding registers on a
fixed interval and prints/logs the readings.

Now also writes each successful poll to log_store.json as a
"normal_traffic" event, so build_diagram.py's live view can render
ongoing legitimate SCADA<->PLC traffic distinctly from attack/recon
events -- steady blue links vs. the red/green attack-highlight edge.

Run this on the Mininet-emulated SCADA host, e.g.:
    scada.cmd('python3 scada_client.py --targets 10.0.0.1 10.0.0.2 &')
"""

import argparse
import json
import time
import logging
from datetime import datetime, timezone
from pathlib import Path

from pymodbus.client import ModbusTcpClient

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("scada_client")

LOG_STORE = Path("log_store.json")


def log_event(event: dict):
    event["timestamp"] = datetime.now(timezone.utc).isoformat()
    events = []
    if LOG_STORE.exists():
        try:
            events = json.loads(LOG_STORE.read_text())
        except json.JSONDecodeError:
            events = []
    events.append(event)
    LOG_STORE.write_text(json.dumps(events, indent=2))


def poll_plc(ip, port, count, device_id=1):
    client = ModbusTcpClient(ip, port=port, timeout=3)
    if not client.connect():
        log.warning("Could not connect to PLC at %s:%d", ip, port)
        return None
    try:
        result = client.read_holding_registers(
            address=0, count=count, device_id=device_id
        )
        if result.isError():
            log.warning("Modbus error reading %s:%d -> %s", ip, port, result)
            return None
        return result.registers
    finally:
        client.close()


def main():
    parser = argparse.ArgumentParser(description="ASCEND-PG SCADA polling client")
    parser.add_argument("--targets", nargs="+", required=True)
    parser.add_argument("-p", "--port", type=int, default=502)
    parser.add_argument("-n", "--num-registers", type=int, default=10)
    parser.add_argument("--interval", type=float, default=1.0)
    parser.add_argument("--log", default="log_store.json")
    args = parser.parse_args()

    global LOG_STORE
    LOG_STORE = Path(args.log)

    log.info("SCADA polling started -- targets: %s", args.targets)

    try:
        while True:
            for ip in args.targets:
                registers = poll_plc(ip, args.port, args.num_registers)
                if registers is not None:
                    log.info("%s -> %s", ip, registers)
                    log_event({
                        "stage": "normal_traffic", "technique": "N/A",
                        "action": f"poll_{ip}", "target": ip,
                    })
            time.sleep(args.interval)
    except KeyboardInterrupt:
        log.info("SCADA polling stopped")


if __name__ == "__main__":
    main()
