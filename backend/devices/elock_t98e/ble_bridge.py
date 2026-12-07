"""
BLE bridge for the T98E e-lock (Nordic UART Service over Bluetooth) — no wires.

  python -m devices.elock_t98e.ble_bridge                      -> scan and list nearby BLE devices
  python -m devices.elock_t98e.ble_bridge E4:3F:D4:1A:83:00 --adv  -> NO connection: watch the lock's broadcast (battery / status) and log every change
  python -m devices.elock_t98e.ble_bridge E4:3F:D4:1A:83:00    -> connect, show everything the lock sends, forward it to the app
                                                    (Device Capture page). Type a line + Enter to send it to the lock.
Options:  --hex       send typed lines as hex bytes (e.g. 7E0200...)  instead of text
          --crlf      add \\r\\n after each typed line (some firmwares need it)
          --api URL   backend URL (default http://127.0.0.1:8000)

Nordic UART Service:  service 6e400001-…  RX (we write) 6e400002-…  TX (lock notifies) 6e400003-…
Do NOT touch the "Buttonless DFU" service — that is firmware update and can brick the lock.
"""
import asyncio
import json
import sys
import urllib.request
from datetime import datetime

try:
    from bleak import BleakClient, BleakScanner
except ImportError:
    sys.exit("bleak missing — run:  .venv\\Scripts\\pip install bleak")

NUS_RX = "6e400002-b5a3-f393-e0a9-e50e24dcca9e"   # write to lock
NUS_TX = "6e400003-b5a3-f393-e0a9-e50e24dcca9e"   # notifications from lock

args = [a for a in sys.argv[1:] if not a.startswith("--")]
HEX_MODE = "--hex" in sys.argv
CRLF = "--crlf" in sys.argv
API = sys.argv[sys.argv.index("--api") + 1] if "--api" in sys.argv else "http://127.0.0.1:8000"
if "--api" in sys.argv and API in args:
    args.remove(API)


def post(payload):
    try:
        req = urllib.request.Request(API + "/iot/capture/ble", data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=3).read()
    except Exception as e:  # backend not running — still show on screen
        print(f"   (could not forward to app: {e})")


def show(direction, data: bytes):
    asc = "".join(chr(c) if 32 <= c < 127 else "." for c in data)
    print(f"{datetime.now():%H:%M:%S} {'<<' if direction == 'in' else '>>'} {data.hex(' ').upper()}   |{asc}|")


def decode_adv(mfg: bytes):
    """T98E manufacturer data (company 0x0059) looks like length-type-value items:
       03 01 <2 bytes>  -> type 01 (battery mV/10 ?)   02 03 <1 byte> -> type 03 (status ?)   07 04 <MAC>"""
    items, i = {}, 0
    while i < len(mfg) and mfg[i]:
        ln = mfg[i]; t = mfg[i + 1] if i + 1 < len(mfg) else None
        items[t] = mfg[i + 2:i + 1 + ln]; i += 1 + ln
    d = {"items": {f"type{t:02X}": v.hex().upper() for t, v in items.items() if t is not None}}
    if 1 in items and len(items[1]) == 2:
        d["battery_v?"] = int.from_bytes(items[1], "big") / 100
    if 3 in items and items[3]:
        d["status?"] = f"0x{items[3][0]:02X} ({items[3][0]:08b})"
    return d


async def adv_watch(addr):
    print(f"Watching broadcasts from {addr} (no connection). Lock / unlock / press keys and watch what changes. Ctrl+C to stop.\n")
    last = {"v": None}

    def cb(dev, adv):
        if dev.address.upper() != addr.upper():
            return
        mfg = adv.manufacturer_data.get(0x0059)
        if mfg is None:
            return
        mfg = bytes(mfg).rstrip(b"\x00")
        if mfg == last["v"]:
            return
        last["v"] = mfg
        d = decode_adv(mfg)
        print(f"{datetime.now():%H:%M:%S}  rssi {adv.rssi:>4}  raw {mfg.hex(' ').upper()}  ->  {d}")
        post({"mac": addr, "name": adv.local_name, "dir": "in", "hex": mfg.hex(), "connected": False})

    async with BleakScanner(cb):
        while True:
            await asyncio.sleep(1)


async def scan():
    print("Scanning 8 seconds… (keep the lock awake: press a keypad button)")
    devs = await BleakScanner.discover(timeout=8, return_adv=True)
    for addr, (d, adv) in sorted(devs.items(), key=lambda x: -(x[1][1].rssi or -999)):
        print(f"  {addr}  rssi {adv.rssi:>4}  {d.name or adv.local_name or ''}")
    print("\nRun again with the lock's address, e.g.:  python -m devices.elock_t98e.ble_bridge E4:3F:D4:1A:83:00")


async def run(addr):
    print(f"Connecting to {addr} …")
    async with BleakClient(addr, timeout=20) as client:
        name = None
        try:
            name = (await client.read_gatt_char("00002a00-0000-1000-8000-00805f9b34fb")).decode(errors="replace")
        except Exception:
            pass
        print(f"Connected. Device name: {name}")
        print("Services:")
        for s in client.services:
            print(f"  {s.uuid}  {s.description}")
            for c in s.characteristics:
                print(f"     └ {c.uuid}  [{', '.join(c.properties)}]  {c.description}")

        def on_data(_, data: bytearray):
            show("in", bytes(data))
            post({"mac": addr, "name": name, "dir": "in", "hex": bytes(data).hex()})

        await client.start_notify(NUS_TX, on_data)
        post({"mac": addr, "name": name, "dir": "in", "hex": "", "connected": True})
        print("\nListening… lock/unlock the lock, press keys, and watch for data.")
        print("Type a command + Enter to send it to the lock" + (" (hex mode)" if HEX_MODE else "") + ". Ctrl+C to stop.\n")

        loop = asyncio.get_running_loop()
        while client.is_connected:
            line = await loop.run_in_executor(None, sys.stdin.readline)
            if not line:
                await asyncio.sleep(1); continue
            line = line.rstrip("\r\n")
            if not line:
                continue
            try:
                data = bytes.fromhex(line.replace(" ", "")) if HEX_MODE else (line + ("\r\n" if CRLF else "")).encode()
            except ValueError:
                print("   invalid hex"); continue
            await client.write_gatt_char(NUS_RX, data, response=False)
            show("out", data)
            post({"mac": addr, "name": name, "dir": "out", "hex": data.hex()})
        print("Disconnected.")


if __name__ == "__main__":
    try:
        asyncio.run((adv_watch(args[0]) if "--adv" in sys.argv else run(args[0])) if args else scan())
    except KeyboardInterrupt:
        print("\nStopped.")
