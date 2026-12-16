"""
T98E / HHD G-Lock — LIVE device logic (status, location, alarms).

Inputs
  POST /iot/real/elock      status from the Bluetooth bridge (ble_live.py): battery V, status byte, laptop location
  POST /iot/real/location   location set by hand / from the browser (Device Capture page)  {"source":"auto"} resets
  (SMS GPS replies come in through sms.py -> set_real_loc())
Outputs
  state.latest[vehicle]["elock"]  -> Fleet Command E-Lock panel (get_elock_status), Device Dashboard
  state.elock_events               -> Event History (open / close / seal / unseal with time + location)
  REAL_ALARMS / GET /iot/real/alarms -> pop-ups + sound + Windows notifications (frontend LiveAlarms.vue)
  local DB (store/db.py)           -> elock_live_events, elock_alarms, elock_locations, alerts

Status byte in the Bluetooth broadcast (found by testing, 01-Dec-2026; bits set in config.py):
  bit0 = shackle closed   bit1 = sealed   bit4 = charging   any other bit -> "tamper" alarm
"""
import json
import os
from collections import deque

from fastapi import APIRouter, Request

import config
from store import db, state

router = APIRouter()


def _lipo_pct(v):
    pts = [(3.30, 0), (3.50, 8), (3.60, 20), (3.70, 40), (3.80, 58), (3.90, 72), (4.00, 85), (4.10, 94), (4.20, 100)]
    if v is None: return None
    if v <= pts[0][0]: return 0
    for (v1, p1), (v2, p2) in zip(pts, pts[1:]):
        if v <= v2: return round(p1 + (p2 - p1) * (v - v1) / (v2 - v1))
    return 100


REAL_LOCK_ASSET = f"ELOCK-{config.REAL_ELOCK_ID}"
REAL_ALARMS = deque(maxlen=200)      # app-wide pop-up alarms (AppLayout polls /iot/real/alarms)
_alarm_seq = [0]
REAL_LOC = {}                         # last live location of the real lock (from the BLE gateway laptop)
KNOWN_BITS = lambda: {b for b in (config.REAL_ELOCK_LOCK_BIT, config.REAL_ELOCK_SEAL_BIT, config.REAL_ELOCK_CHARGE_BIT, 2) if b >= 0}


def _real_alarm(vn, kind, title, severity, lat=None, lng=None):
    _alarm_seq[0] += 1
    ts = state.now_ist()
    REAL_ALARMS.appendleft({"id": _alarm_seq[0], "kind": kind, "title": title, "severity": severity, "vehicle": vn,
                            "lock_id": config.REAL_ELOCK_ID, "time": ts.strftime("%Y-%m-%d %H:%M:%S"),
                            "address": REAL_LOC.get("address") or (state.reverse_geocode(lat, lng) if lat else "")})
    state.add_alert(vn, "elock_" + kind, title, severity, ts, lat=lat, lng=lng, debounce_sec=0, extra={"device_type": "elock", "lock_id": config.REAL_ELOCK_ID})
    db.insert("elock_alarms", REAL_ALARMS[0], vehicle=vn, device_id=config.REAL_ELOCK_ID, source="live")


def push_alarm(vn, kind, title, severity="info", device_label="", lat=None, lng=None, device_type="gps", device_id=None):
    """Pop-up + sound + Windows notification for ANY real device (GPS tracker ignition, sensors ...)."""
    _alarm_seq[0] += 1
    ts = state.now_ist()
    lv = state.real_latest.get(vn) or {}
    lat = lat if lat is not None else lv.get("latitude")
    lng = lng if lng is not None else lv.get("longitude")
    a = {"id": _alarm_seq[0], "kind": kind, "title": title, "severity": severity, "vehicle": vn, "device_label": device_label,
         "time": ts.strftime("%Y-%m-%d %H:%M:%S"), "address": state.reverse_geocode(lat, lng) if lat else ""}
    REAL_ALARMS.appendleft(a)
    state.add_alert(vn, kind, f"{vn}: {title}", severity, ts, lat=lat, lng=lng, debounce_sec=0,
                    extra={"device_type": device_type, "device_id": device_id})
    db.insert(device_type + "_alarms", a, vehicle=vn, device_id=device_id, source="live")
    return a


def set_real_loc(lat, lng, source, label=None, accuracy=None, extra=None):
    """Single place that changes the live lock location: exact address + saved to disk (survives restart)."""
    from store.geo import reverse_geocode_exact
    REAL_LOC.clear()
    REAL_LOC.update({"latitude": round(float(lat), 6), "longitude": round(float(lng), 6), "accuracy_m": accuracy,
                     "loc_source": source, "loc_label": label or source, "loc_time": state.fmt(state.now_ist()), **(extra or {})})
    REAL_LOC["address"] = reverse_geocode_exact(REAL_LOC["latitude"], REAL_LOC["longitude"])
    db.insert("elock_locations", REAL_LOC, vehicle=config.REAL_ELOCK_VEHICLE, device_id=config.REAL_ELOCK_ID, source=source)
    try:
        os.makedirs(os.path.dirname(LOC_FILE), exist_ok=True)
        json.dump(REAL_LOC, open(LOC_FILE, "w"))
    except OSError:
        pass
    return REAL_LOC


LOC_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "real_elock_location.json")
try:
    REAL_LOC.update(json.load(open(LOC_FILE)))
except (OSError, ValueError):
    pass


def _refresh_real_address():
    """If the saved address is only the offline 'x km from town' guess, look it up online once at start."""
    from store.geo import reverse_geocode_exact
    if REAL_LOC.get("latitude") and (not REAL_LOC.get("address") or " km from " in REAL_LOC.get("address", "")):
        addr = reverse_geocode_exact(REAL_LOC["latitude"], REAL_LOC["longitude"])
        if addr and " km from " not in addr:
            REAL_LOC["address"] = addr
            try: json.dump(REAL_LOC, open(LOC_FILE, "w"))
            except OSError: pass


def _restore_from_db():
    """After a restart: bring back the live lock's event history and alerts from the local DB."""
    vn = config.REAL_ELOCK_VEHICLE
    if not vn:
        return
    for ev in reversed(db.query("elock_live_events", vehicle=vn, limit=50)):
        state.elock_events[vn].appendleft({k: v for k, v in ev.items() if k not in ("ts", "device_id", "source")})
    for al in reversed([a for a in db.query("alerts", vehicle=vn, limit=200) if str(a.get("event_type", "")).startswith("elock_")][:50]):
        feed = {k: v for k, v in al.items() if k not in ("ts", "device_id", "source")}
        state.events.appendleft(feed)
    # last known lock status, so the E-Lock panel is not empty until the Bluetooth bridge posts again
    try:
        last = db.query("elock_events", vehicle=vn, limit=1)
        el = ((last[0].get("data") or {}).get("elock") if last else None)
        if el and not state.latest[vn].get("elock"):
            state.latest[vn]["elock"] = {**el, "ble_connected": False, "restored_from": last[0].get("ts")}
    except Exception as e:
        print(f"[elock] restore status: {e}")


_restore_from_db()


import threading as _th  # noqa: E402
_th.Thread(target=_refresh_real_address, daemon=True).start()


@router.get("/iot/real/location")
def real_location_get():
    return REAL_LOC


@router.post("/iot/real/location")
async def real_location_set(request: Request):
    """Set the live lock's location by hand / from the browser. source 'auto' = go back to the laptop's Windows location."""
    b = await request.json()
    if b.get("source") == "auto":
        REAL_LOC.clear()
        try: os.remove(LOC_FILE)
        except OSError: pass
        return {"ok": True, "location": REAL_LOC}
    src = b.get("source", "manual")
    set_real_loc(b["latitude"], b["longitude"], src, "set by hand" if src == "manual" else "browser location", b.get("accuracy_m"))
    vn = config.REAL_ELOCK_VEHICLE
    el = dict(state.latest.get(vn, {}).get("elock") or {})
    if el:
        el.update({"latitude": REAL_LOC["latitude"], "longitude": REAL_LOC["longitude"], "location_source": REAL_LOC["loc_label"],
                   "address": REAL_LOC["address"]})
        state.ingest(vn, "elock", {"elock": el}, source="live-ble")
    return {"ok": True, "location": REAL_LOC, "address": REAL_LOC["address"]}


_BOOT = str(int(__import__("time").time()))


@router.get("/iot/real/alarms")
def real_alarms(after: int = 0):
    # boot: changes when the backend restarts, so the browser restarts its counter instead of skipping alarms
    return {"last_id": _alarm_seq[0], "boot": _BOOT, "alarms": [a for a in REAL_ALARMS if a["id"] > after][:20]}


@router.get("/iot/real/elock")
def get_real_elock():
    vn = config.REAL_ELOCK_VEHICLE
    el = (state.latest.get(vn, {}).get("elock") or {}) if vn else {}
    evs = list(state.elock_events.get(vn, [])) if vn else []
    return {"vehicle": vn, "device_id": config.REAL_ELOCK_ID, "elock": el, "events": evs}


@router.post("/iot/real/elock")
async def real_elock(request: Request):
    """Live status of the real T98E lock, posted by devices/elock_t98e/ble_live.py (Bluetooth)."""
    b = await request.json()
    vn = config.REAL_ELOCK_VEHICLE
    if not vn:
        return {"ok": False, "error": "REAL_ELOCK_VEHICLE not set"}
    lv = state.latest.get(vn, {})
    st = b.get("status_byte")
    acc = b.get("accuracy_m")
    if (b.get("latitude") is not None and b.get("longitude") is not None
            and REAL_LOC.get("loc_source") not in ("manual", "browser", "lock-sms")
            and acc is not None and acc <= 300                       # Windows IP-based guesses (km off) are ignored
            and (REAL_LOC.get("latitude"), REAL_LOC.get("longitude")) != (round(float(b["latitude"]), 6), round(float(b["longitude"]), 6))):
        set_real_loc(b["latitude"], b["longitude"], "gateway", f"laptop location ±{round(acc)} m", acc)
    lat = REAL_LOC.get("latitude", lv.get("latitude")); lng = REAL_LOC.get("longitude", lv.get("longitude"))
    locked = None
    if st is not None and config.REAL_ELOCK_LOCK_BIT >= 0:
        locked = 1 if (st >> config.REAL_ELOCK_LOCK_BIT) & 1 else 0
    prev = (lv.get("elock") or {})
    sealed = None
    if st is not None and config.REAL_ELOCK_SEAL_BIT >= 0:
        sealed = 1 if (st >> config.REAL_ELOCK_SEAL_BIT) & 1 else 0
    el = {"imei": config.REAL_ELOCK_ID, "mac": b.get("mac"), "model": "T98E", "source": "live-ble",
          "battery_voltage": b.get("battery_v"), "battery_level": _lipo_pct(b.get("battery_v")),
          "status_raw": None if st is None else f"0x{st:02X} ({st:08b})",
          "charging": None if st is None or config.REAL_ELOCK_CHARGE_BIT < 0 else bool((st >> config.REAL_ELOCK_CHARGE_BIT) & 1), "rssi": b.get("rssi"), "ble_connected": b.get("connected", False),
          "locked": prev.get("locked") if locked is None else locked,
          "lock_state": ("Locked" if locked else "Unlocked") if locked is not None else (f"Status 0x{st:02X}" if st is not None else prev.get("lock_state")),
          "seal": prev.get("seal", 0) if sealed is None else sealed, "shackle_close": prev.get("shackle_close", 1) if locked is None else locked, "alarm_type": None,
          "latitude": lat, "longitude": lng, "address": REAL_LOC.get("address") or (state.reverse_geocode(lat, lng) if lat else lv.get("area", "")),
          "location_source": REAL_LOC.get("loc_label") or REAL_LOC.get("loc_source", "vehicle GPS"), "location_accuracy_m": REAL_LOC.get("accuracy_m")}
    el = {k: (prev.get(k) if v is None and k in ("battery_voltage", "battery_level") else v) for k, v in el.items()}
    if prev.get("locked") is not None and el["locked"] is not None and prev.get("locked") != el["locked"]:
        ts = state.now_ist()
        state.elock_events[vn].appendleft({"name": f"EL-LIVE-{int(ts.timestamp())}", "vehicle": vn, "imei": config.REAL_ELOCK_ID,
            "history_date": ts.strftime("%Y-%m-%d"), "history_time": ts.strftime("%H:%M:%S"), "seal": False, "unseal": False,
            "shackle_close": bool(el["locked"]), "shackle_open": not el["locked"], "event_name": "Shackle closed (locked)" if el["locked"] else "Shackle opened (unlocked)",
            "latitude": lat, "longitude": lng, "address": REAL_LOC.get("address") or (state.reverse_geocode(lat, lng) if lat else ""),
            "location_source": REAL_LOC.get("loc_label"), "event_time": ts.strftime("%d %b %Y, %H:%M:%S")})
        db.insert("elock_live_events", state.elock_events[vn][0], vehicle=vn, device_id=config.REAL_ELOCK_ID, source="live")
    if prev.get("seal") is not None and sealed is not None and prev.get("seal") != sealed and prev.get("source") == "live-ble":
        ts = state.now_ist()
        state.elock_events[vn].appendleft({"name": f"EL-SEAL-{int(ts.timestamp())}", "vehicle": vn, "imei": config.REAL_ELOCK_ID,
            "history_date": ts.strftime("%Y-%m-%d"), "history_time": ts.strftime("%H:%M:%S"), "seal": bool(sealed), "unseal": not sealed,
            "shackle_close": bool(el["shackle_close"]), "shackle_open": not el["shackle_close"], "event_name": "Sealed" if sealed else "Unsealed",
            "latitude": lat, "longitude": lng, "address": REAL_LOC.get("address") or (state.reverse_geocode(lat, lng) if lat else ""),
            "location_source": REAL_LOC.get("loc_label"), "event_time": ts.strftime("%d %b %Y, %H:%M:%S")})
        db.insert("elock_live_events", state.elock_events[vn][0], vehicle=vn, device_id=config.REAL_ELOCK_ID, source="live")
    live_before = prev.get("source") == "live-ble"
    if live_before and prev.get("shackle_close") is not None and locked is not None and prev.get("shackle_close") != locked:
        if locked:
            _real_alarm(vn, "closed", "E-LOCK CLOSED", "info", lat, lng)
        elif prev.get("seal"):
            _real_alarm(vn, "opened", "E-LOCK OPENED (was sealed)", "critical", lat, lng)
        else:
            _real_alarm(vn, "opened", "E-LOCK OPENED", "critical", lat, lng)
    if live_before and prev.get("seal") is not None and sealed is not None and prev.get("seal") != sealed:
        _real_alarm(vn, "sealed" if sealed else "unsealed", "E-LOCK SEALED" if sealed else "E-LOCK UNSEALED", "info" if sealed else "warning", lat, lng)
    # tamper: any status bit we have not mapped to a normal state, or an event code the lock sends instead of battery
    if st is not None:
        odd = [i for i in range(8) if (st >> i) & 1 and i not in KNOWN_BITS()]
        was = prev.get("tamper_bits") or []
        el["tamper_bits"] = odd
        if odd and odd != was:
            el["alarm_type"] = "Tamper"
            _real_alarm(vn, "tamper", f"E-LOCK TAMPER ALERT (status bit {', '.join(map(str, odd))})", "critical", lat, lng)
            state.elock_alarms[vn].appendleft({"name": f"ELA-LIVE-{_alarm_seq[0]}", "vehicle": vn, "imei": config.REAL_ELOCK_ID,
                "history_date": state.now_ist().strftime("%Y-%m-%d"), "history_time": state.now_ist().strftime("%H:%M:%S"),
                "event_name": "Tamper", "latitude": lat, "longitude": lng})
    if b.get("event_code") is not None:
        el["last_event_code"] = b["event_code"]
        _real_alarm(vn, "event", f"E-LOCK EVENT CODE {b['event_code']}", "warning", lat, lng)
    state.ingest(vn, "elock", {"elock": el}, source="live-ble")
    return {"ok": True, "vehicle": vn, "elock": el}
