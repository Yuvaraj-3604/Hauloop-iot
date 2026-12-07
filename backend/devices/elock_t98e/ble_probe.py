"""
Find the T98E command format over Bluetooth (Nordic UART) — READ-ONLY query commands only.

    python -m devices.elock_t98e.ble_probe                  # uses REAL_ELOCK_MAC from config
    python -m devices.elock_t98e.ble_probe E4:3F:D4:1A:83:00

It connects, sends each query below (as text, then text+CRLF), waits for a reply and prints it.
Nothing here changes settings, resets or unlocks the lock. Results are saved to backend/data/elock_probe.log
Goal: find a command that answers with GPS / server IP / APN — then we can point the lock's 4G (SIM) to our server.
"""
import asyncio
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))   # backend folder
try:
    from bleak import BleakClient, BleakScanner
except ImportError:
    sys.exit("bleak missing — run:  .venv\\Scripts\\pip install bleak")
import config

NUS_RX = "6e400002-b5a3-f393-e0a9-e50e24dcca9e"
NUS_TX = "6e400003-b5a3-f393-e0a9-e50e24dcca9e"
MAC = (sys.argv[1] if len(sys.argv) > 1 else config.REAL_ELOCK_MAC).upper()

# Query-only commands used by common Chinese GPS trackers / e-locks. No SET / RESET / FACTORY / UNLOCK commands.
QUERIES = [
    "STATUS#", "PARAM#", "WHERE#", "GPS#", "SERVER#", "APN#", "VERSION#", "IMEI#", "URL#", "POSITION#",
    "000000,STATUS#", "123456,STATUS#", "000000,PARAM#", "123456,PARAM#",
    "AT", "AT+GMR", "AT+CGSN", "AT+GPS?", "AT+SERVER?", "AT+IP?", "AT+APN?", "AT+STATUS?", "AT+LOC?",
    "HELP", "?", "*STATUS#", "*HQ,STATUS#", "(P10)", "(P00)",
]
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "elock_probe.log")


async def main():
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    log = open(LOG, "a", encoding="utf-8")

    def out(line):
        print(line); log.write(line + "\n"); log.flush()

    out(f"\n==== probe {datetime.now():%Y-%m-%d %H:%M:%S}  lock {MAC} ====")
    print("Disconnect nRF Connect and close elock-live first (only one connection allowed).")
    dev = await BleakScanner.find_device_by_address(MAC, timeout=20)
    if not dev:
        sys.exit(f"Lock {MAC} not found — is it nearby and not connected to the phone?")
    replies = []
    async with BleakClient(dev, timeout=20) as client:
        out("connected.")
        got = []
        await client.start_notify(NUS_TX, lambda _, d: got.append(bytes(d)))
        await asyncio.sleep(2)
        if got:
            out(f"  (unsolicited) {b''.join(got).hex(' ').upper()}  |{b''.join(got).decode(errors='replace')}|"); got.clear()
        for q in QUERIES:
            for suffix in ("", "\r\n"):
                if not client.is_connected:
                    out("lock disconnected — run the probe again to continue."); break
                got.clear()
                data = (q + suffix).encode()
                await client.write_gatt_char(NUS_RX, data, response=False)
                await asyncio.sleep(2.5)
                label = q + ("\\r\\n" if suffix else "")
                if got:
                    r = b"".join(got)
                    out(f"  >> {label:<22} REPLY: {r.hex(' ').upper()}  |{r.decode(errors='replace').strip()}|")
                    replies.append(label)
                else:
                    out(f"  >> {label:<22} (no reply)")
    out(f"done. Commands with a reply: {', '.join(replies) or 'none'}   (saved to {LOG})")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nStopped.")
