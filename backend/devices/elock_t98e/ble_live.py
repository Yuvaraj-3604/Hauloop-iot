"""
T98E e-lock LIVE over Bluetooth  →  Hauloop application.   (no wires, no vendor tools)

    python -m devices.elock_t98e.ble_live                       # uses REAL_ELOCK_MAC from config (E4:3F:D4:1A:83:00)
    python -m devices.elock_t98e.ble_live E4:3F:D4:1A:83:00
    python -m devices.elock_t98e.ble_live --connect             # also connect to the Nordic UART (stops the broadcast while connected)

What it does, forever (auto-reconnect):
  1. Finds the lock by MAC and reads its broadcast (manufacturer data, company 0x0059):
       type 01 -> battery (0x0174 = 3.72 V)   type 03 -> status byte   type 04 -> MAC
  2. Connects to the Nordic UART service and listens to TX notifications (anything the lock sends).
  3. Prints RAW hex + decoded values on screen.
  4. Sends raw packets to Device Capture (/iot/capture/ble) and the decoded status to the app
     (/iot/real/elock) -> Device Dashboard / Fleet Command show the lock live on vehicle REAL_ELOCK_VEHICLE.
  Type a line + Enter while connected to send it to the lock (prefix with "hex:" to send bytes, e.g. hex:AA55).

Do NOT touch the "Buttonless DFU" service (firmware update — can brick the lock).
"""
import asyncio
import json
import os
import sys
import time
import urllib.request
from datetime import datetime

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))   # backend folder
try:
    from bleak import BleakClient, BleakScanner
except ImportError:
    sys.exit("bleak missing — run:  .venv\\Scripts\\pip install bleak")
import config

NUS_RX = "6e400002-b5a3-f393-e0a9-e50e24dcca9e"
NUS_TX = "6e400003-b5a3-f393-e0a9-e50e24dcca9e"
COMPANY = 0x0059
def _active_backend():
    """Same switch as the frontend: frontend/server.config.json -> active server URL."""
    try:
        cfg = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "frontend", "server.config.json")))
        return cfg["servers"][cfg["active"]] or "http://127.0.0.1:8000"
    except Exception:
        return "http://127.0.0.1:8000"


API = os.getenv("HAULOOP_API") or _active_backend()

pos = [a for a in sys.argv[1:] if not a.startswith("--")]
MAC = (pos[0] if pos else config.REAL_ELOCK_MAC).upper()
# Default: broadcast only. While a phone/laptop is CONNECTED the lock stops broadcasting, so status changes are missed.
NO_CONNECT = "--connect" not in sys.argv
# Talk to the local backend directly — never through a Windows/corporate proxy (that caused URLError).
_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

st = {"battery_v": None, "status_byte": None, "rssi": None, "name": None, "connected": False, "last_adv": None, "last_post": 0}


def ts():
    return datetime.now().strftime("%H:%M:%S")


def post(path, payload):
    try:
        req = urllib.request.Request(API + path, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
        _opener.open(req, timeout=3).read()
        return True
    except Exception as e:
        print(f"   ! app not reachable: {e} — is the backend running at {API}?")
        return False


# ---------------------------------------------------------------- location
# The lock's own GPS is not in its Bluetooth broadcast, so the lock is placed at this laptop's location
# (Bluetooth range ~10 m). Windows Location must be ON (Settings > Privacy > Location, allow desktop apps).
# Or fix it by hand:  set ELOCK_LAT=11.0168  and  set ELOCK_LNG=76.9558  before running.
PS_LOC = r"""Add-Type -AssemblyName System.Device; $w=New-Object System.Device.Location.GeoCoordinateWatcher('High'); $w.Start();
$t=0; while(($w.Status -ne 'Ready') -and ($t -lt 100)){Start-Sleep -Milliseconds 100; $t++};
$c=$w.Position.Location; if(-not $c.IsUnknown){ Write-Output ("{0},{1},{2}" -f $c.Latitude,$c.Longitude,$c.HorizontalAccuracy) }"""


async def get_location():
    if os.getenv("ELOCK_LAT") and os.getenv("ELOCK_LNG"):
        return float(os.getenv("ELOCK_LAT")), float(os.getenv("ELOCK_LNG")), 5, "manual"
    try:  # WinRT (installed together with bleak on Windows)
        from winrt.windows.devices.geolocation import Geolocator
        pos = await Geolocator().get_geoposition_async()
        c = pos.coordinate
        return c.point.position.latitude, c.point.position.longitude, c.accuracy, "windows"
    except Exception:
        pass
    try:  # PowerShell fallback
        proc = await asyncio.create_subprocess_exec("powershell", "-NoProfile", "-Command", PS_LOC,
                                                    stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
        out, _ = await asyncio.wait_for(proc.communicate(), timeout=20)
        lat, lng, acc = [float(x) for x in out.decode().strip().split(",")]
        return lat, lng, acc, "windows"
    except Exception:
        return None


async def location_loop():
    warned = False
    while True:
        loc = await get_location()
        if loc:
            changed = (st.get("lat"), st.get("lng")) != (round(loc[0], 5), round(loc[1], 5))
            st.update({"lat": round(loc[0], 5), "lng": round(loc[1], 5), "acc": round(loc[2] or 0), "loc_src": loc[3]})
            if changed:
                print(f"{ts()} [LOC] {st['lat']}, {st['lng']}  ±{st['acc']} m  ({loc[3]})  https://maps.google.com/?q={st['lat']},{st['lng']}")
                push_status(force=True)
        elif not warned:
            warned = True
            print(f"{ts()} [LOC] location not available — turn on Windows Location (Settings > Privacy > Location) "
                  "or set ELOCK_LAT / ELOCK_LNG. Map uses the vehicle position meanwhile.")
        await asyncio.sleep(60)


def decode_adv(mfg: bytes):
    items, i = {}, 0
    while i + 1 < len(mfg) and mfg[i]:
        ln, t = mfg[i], mfg[i + 1]
        items[t] = mfg[i + 2:i + 1 + ln]
        i += 1 + ln
    out = {}
    if len(items.get(1, b"")) == 2:
        v = int.from_bytes(items[1], "big")
        if 250 <= v <= 450:          # 3.72 V is sent as 0x0174 (=372); other values (e.g. 0x0E10) are not battery
            out["battery_v"] = v / 100
        else:
            out["other_01"] = v
    if items.get(3):
        out["status_byte"] = items[3][0]
    return out, items


def push_status(force=False):
    if not force and time.time() - st["last_post"] < 15:
        return
    st["last_post"] = time.time()
    body = {"mac": MAC, "battery_v": st["battery_v"], "status_byte": st["status_byte"], "rssi": st["rssi"], "connected": st["connected"]}
    if st.get("lat") is not None:
        body.update({"latitude": st["lat"], "longitude": st["lng"], "accuracy_m": st.get("acc"), "loc_source": st.get("loc_src")})
    if st.pop("event_code", None) is not None:
        body["event_code"] = st["last_event_code"]
    post("/iot/real/elock", body)


def on_adv(dev, adv):
    if dev.address.upper() != MAC:
        return
    st["rssi"], st["name"] = adv.rssi, adv.local_name or st["name"]
    mfg = adv.manufacturer_data.get(COMPANY)
    if mfg is None:
        return
    mfg = bytes(mfg)
    mfg = mfg[:mfg.find(b"\x07\x04") + 8] if b"\x07\x04" in mfg else mfg.rstrip(b"\x00")
    if mfg != st["last_adv"]:
        st["last_adv"] = mfg
        d, items = decode_adv(mfg)
        changed = d.get("status_byte") != st["status_byte"]
        if "other_01" in d:
            st["event_code"] = st["last_event_code"] = d.pop("other_01")
            print(f"{ts()} [EVT] lock sent code {st['last_event_code']} (0x{st['last_event_code']:04X}) instead of battery")
        st.update(d)
        sb = st["status_byte"]
        lock_txt = ("CLOSED" if sb & (1 << config.REAL_ELOCK_LOCK_BIT) else "OPEN") if config.REAL_ELOCK_LOCK_BIT >= 0 else "?"
        seal_txt = (" SEALED" if sb & (1 << config.REAL_ELOCK_SEAL_BIT) else " unsealed") if getattr(config, "REAL_ELOCK_SEAL_BIT", -1) >= 0 else ""
        chg = " charging" if config.REAL_ELOCK_CHARGE_BIT >= 0 and sb & (1 << config.REAL_ELOCK_CHARGE_BIT) else ""
        print(f"{ts()} [ADV] raw {mfg.hex(' ').upper()}  ->  shackle {lock_txt}{seal_txt}{chg} | battery {st['battery_v']} V  status 0x{sb:02X} ({sb:08b})  rssi {adv.rssi}"
              + (f"  other {d['other_01']}" if 'other_01' in d else "")
              + ("   <== STATUS CHANGED" if changed else ""))
        post("/iot/capture/ble", {"mac": MAC, "name": st["name"], "dir": "in", "hex": mfg.hex(), "connected": st["connected"]})
        push_status(force=True)
    else:
        push_status()


async def stdin_sender(client):
    loop = asyncio.get_running_loop()
    while client.is_connected:
        line = (await loop.run_in_executor(None, sys.stdin.readline)).strip()
        if not line or not client.is_connected:
            continue
        try:
            data = bytes.fromhex(line[4:].replace(" ", "")) if line.lower().startswith("hex:") else (line + "\r\n").encode()
        except ValueError:
            print("   invalid hex"); continue
        await client.write_gatt_char(NUS_RX, data, response=False)
        print(f"{ts()} [OUT] {data.hex(' ').upper()}  |{data.decode(errors='replace').strip()}|")
        post("/iot/capture/ble", {"mac": MAC, "name": st["name"], "dir": "out", "hex": data.hex()})


async def connect_once():
    dev = await BleakScanner.find_device_by_address(MAC, timeout=15)
    if not dev:
        print(f"{ts()} lock {MAC} not found nearby — retrying…"); return
    print(f"{ts()} connecting to {MAC} …")
    async with BleakClient(dev, timeout=20) as client:
        st["connected"] = True
        print(f"{ts()} CONNECTED. Listening to the lock (lock / unlock / press keys). Type to send, hex:AA55 for bytes.")
        push_status(force=True)

        def on_notify(_, data: bytearray):
            data = bytes(data)
            asc = "".join(chr(c) if 32 <= c < 127 else "." for c in data)
            print(f"{ts()} [RX ] {data.hex(' ').upper()}  |{asc}|")
            post("/iot/capture/ble", {"mac": MAC, "name": st["name"], "dir": "in", "hex": data.hex(), "connected": True})

        await client.start_notify(NUS_TX, on_notify)
        sender = asyncio.create_task(stdin_sender(client))
        while client.is_connected:
            await asyncio.sleep(2)
            push_status()
        sender.cancel()
    st["connected"] = False
    print(f"{ts()} disconnected.")
    push_status(force=True)


async def main():
    print(f"T98E live bridge — lock {MAC} → {API}  (vehicle {config.REAL_ELOCK_VEHICLE})   Ctrl+C to stop\n")
    print("Mode: " + ("broadcast only (live status). Lock / unlock now and watch for STATUS CHANGED." if NO_CONNECT else "broadcast + UART connect") + "\n")
    ok = post("/iot/capture/ble", {"mac": MAC, "dir": "in", "hex": "", "connected": False})
    print("App connection: " + ("OK" if ok else "NOT reachable") + "\n")
    scanner = BleakScanner(on_adv)
    asyncio.create_task(location_loop())
    if NO_CONNECT:
        await scanner.start()
        n = 0
        while True:
            await asyncio.sleep(5)
            n += 1
            if st["last_adv"] is None and n % 6 == 0:
                print(f"{ts()} no broadcast from {MAC} yet — is the phone still connected to the lock? (disconnect nRF Connect)")
            push_status()
    while True:
        if not st["connected"]:
            await scanner.start()
            await asyncio.sleep(8)          # read the broadcast for a few seconds
            await scanner.stop()
        try:
            await connect_once()
        except Exception as e:
            st["connected"] = False
            print(f"{ts()} connection error: {e.__class__.__name__}: {e} — retrying in 5 s")
            await asyncio.sleep(5)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nStopped.")
