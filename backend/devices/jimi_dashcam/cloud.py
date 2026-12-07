"""
Jimi dashcam through the Tracksolid Pro open API (vendor cloud) - READ ONLY.

The camera keeps reporting to Tracksolid exactly as today (production untouched). We only READ:
  jimi.oauth.token.get              login -> access token (refreshed automatically)
  jimi.user.device.list             cameras on the account
  jimi.user.device.location.list    live position / ACC / speed of every camera
  jimi.device.alarm.list            alarms (DSM / ADAS / overspeed ...)
No command is ever sent to a camera from here.

Every raw API response is stored (table jimi_raw), decoded values go to state.ingest(vehicle, "dashcam", ...)
for cameras that are on Device Onboarding (type dashcam, IMEI) and assigned to a vehicle.

Credentials: env JIMI_APP_KEY / JIMI_APP_SECRET / JIMI_USER_ID / JIMI_USER_PWD_MD5 / JIMI_BASE_URL
(on the server: deploy/secrets.env, loaded by start.sh).
"""
import hashlib
import json
import os
import threading
import time
import urllib.parse
import urllib.request
from collections import deque
from datetime import datetime, timedelta, timezone

from devices.teltonika_gps import odometer
from store import db, state

CFG = {k: os.getenv(k, "") for k in ("JIMI_APP_KEY", "JIMI_APP_SECRET", "JIMI_USER_ID", "JIMI_USER_PWD_MD5", "JIMI_BASE_URL")}
POLL_SEC = int(os.getenv("JIMI_POLL_SEC", "30"))
ALARM_POLL_SEC = int(os.getenv("JIMI_ALARM_POLL_SEC", "5"))
DEVICE_LIST_SEC = 600
_last_devlist = [0.0]
WATCH_POLL_SEC = 8           # while a live player is open, check the camera online/offline status this often
_watch_until = [0.0]
_alarm_t = {}
_alarm_t_first = set()
STATUS = {"configured": all(CFG.values()), "token": False, "last_ok": None, "last_error": None, "calls": 0, "devices": 0}
LOG = deque(maxlen=100)
DEVICES = {}       # imei -> device record from Tracksolid
LOCATIONS = {}     # imei -> last location record from Tracksolid
_tok = {"access": None, "refresh": None, "exp": 0}
_APP_ID = "".join(__import__("random").choices("ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789", k=15))
_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
IST = timezone(timedelta(hours=5, minutes=30))


def _utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _sign(params):
    s = CFG["JIMI_APP_SECRET"] + "".join(f"{k}{params[k]}" for k in sorted(params) if params[k] is not None) + CFG["JIMI_APP_SECRET"]
    return hashlib.md5(s.encode("utf-8")).hexdigest().upper()


def call(method, _timeout=20, **params):
    p = {"method": method, "timestamp": _utc_now(), "app_key": CFG["JIMI_APP_KEY"], "sign_method": "md5", "v": "1.0", "format": "json"}
    p.update({k: str(v) for k, v in params.items() if v is not None})
    p["sign"] = _sign(p)
    req = urllib.request.Request(CFG["JIMI_BASE_URL"], data=urllib.parse.urlencode(p).encode(),
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    STATUS["calls"] += 1
    with _opener.open(req, timeout=_timeout) as r:
        body = json.loads(r.read().decode("utf-8", "replace"))
    db.insert("jimi_raw", {"method": method, "code": body.get("code"), "message": body.get("message"),
                           "result": body.get("result")}, source="jimi-cloud")
    if str(body.get("code")) != "0":
        raise RuntimeError(f"{method}: code {body.get('code')} {body.get('message')}")
    return body.get("result")


def token():
    if _tok["access"] and time.time() < _tok["exp"] - 120:
        return _tok["access"]
    r = call("jimi.oauth.token.get", user_id=CFG["JIMI_USER_ID"], user_pwd_md5=CFG["JIMI_USER_PWD_MD5"], expires_in=7200)
    _tok.update(access=r.get("accessToken"), refresh=r.get("refreshToken"), exp=time.time() + int(r.get("expiresIn") or 7200))
    STATUS["token"] = True
    return _tok["access"]


def _ist(t):
    """Tracksolid times are UTC -> IST string."""
    try:
        return (datetime.strptime(t, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).astimezone(IST)).strftime("%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return t


def live_url(imei):
    """Tracksolid H5 live-video page for this camera (the camera streams only while the page is open)."""
    r = call("jimi.device.live.page.url", access_token=token(), imei=imei) or {}
    return r.get("UrlCamera") or r.get("url")


def live_stream(imei, channel):
    """Direct live stream address for one channel (JC261: 0 = front road camera, 1 = inward driver camera)."""
    # docs: appId = 15 letters/digits, the SAME within a session (a new one per call makes Tracksolid slow / HTTP 500)
    return call("jimi.device.media.live.stream", _timeout=45, access_token=token(), imei=imei, channel=channel, appId=_APP_ID)


def _f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def _onboarded():
    """imei -> vehicle for cameras on Device Onboarding (type dashcam/cam) with a vehicle."""
    try:
        from api import fleeta
        return {str(d.get("imei")): d.get("vehicle") for d in fleeta.DEVICES.values()
                if d.get("vehicle") and d.get("imei") and d.get("device_type_key") in ("cam", "dashcam")}
    except Exception:
        return {}


def poll_once():
    t = token()
    if time.time() - _last_devlist[0] > DEVICE_LIST_SEC or not DEVICES:      # camera list rarely changes
        devs = call("jimi.user.device.list", access_token=t, target=CFG["JIMI_USER_ID"]) or []
        for d in devs:
            DEVICES[str(d.get("imei"))] = d
        STATUS["devices"] = len(DEVICES)
        _last_devlist[0] = time.time()
    locs = call("jimi.user.device.location.list", access_token=t, target=CFG["JIMI_USER_ID"]) or []
    mapped = _onboarded()
    for loc in locs:
        imei = str(loc.get("imei"))
        LOCATIONS[imei] = loc
        vn = mapped.get(imei)
        if not vn:
            continue
        _mark_real(vn, imei, loc)
        lat, lng = _f(loc.get("lat")), _f(loc.get("lng"))
        mil_km = _f(loc.get("currentMileage"))
        mileage = None
        if mil_km is not None:            # camera mileage starts at 0 in our app (Tracksolid value kept as total)
            if not odometer.baseline(imei):
                odometer.reset(imei, mil_km * 1000)
            mileage = round(max(0.0, mil_km - odometer.baseline(imei)["base_m"] / 1000), 1)
        ts = _ist(loc.get("gpsTime") or loc.get("hbTime"))
        cam = {"cam_gps": {"latitude": lat, "longitude": lng, "speed": _f(loc.get("speed")) or 0,
                           "heading": _f(loc.get("direction")), "cam_ignition": "1" if str(loc.get("accStatus")) == "1" else "0",
                           "cam_gps_timestamp": ts, "online": str(loc.get("status")) == "1",
                           "cam_gps_address": state.reverse_geocode(lat, lng) if lat else "", "imei": imei,
                           "source": "Tracksolid Pro API", "satellites": loc.get("gpsNum"), "gps_signal": loc.get("gpsSignal"),
                           "heartbeat": _ist(loc.get("hbTime")), "mileage": mileage, "mileage_total": round(mil_km, 1) if mil_km is not None else None,
                           "mileage_since": (odometer.baseline(imei) or {}).get("at"), "model": loc.get("mcType")}}
        state.ingest(vn, "dashcam", cam, source="device")
        if str(loc.get("status")) != "1":          # Tracksolid says the camera is offline: keep last data, show offline
            with state._lock:
                state.device_seen[vn]["dashcam"] = 0

    STATUS["last_ok"] = state.fmt(state.now_ist()); STATUS["last_error"] = None


def _mark_real(vn, imei, loc):
    """Vehicle panel shows the real camera (not the mock JC400)."""
    try:
        import fleet
        v = fleet.get_vehicle(vn)
        if v is not None:
            v["dashcam"] = {"model": f"{loc.get('mcType') or 'Jimi'} (live · Tracksolid)", "imei": imei, "real": True,
                            "phone": (v.get("dashcam") or {}).get("phone")}
    except Exception:
        pass


_seen_alarms = set()

# Tracksolid alarm type codes -> (kind for the pop-up colour, severity, label)
ALARM_KINDS = {
    "140": ("cam_eyes", "critical", "Driver eyes closed"),
    "71": ("cam_fatigue", "critical", "Fatigue driving"), "208": ("cam_fatigue", "critical", "DMS fatigue warning"),
    "160": ("cam_fatigue", "warning", "Driver yawning"),
    "154": ("cam_smoking", "warning", "Smoking detected"),
    "151": ("cam_phone", "warning", "Phone call while driving"),
    "143": ("cam_distraction", "warning", "Driver distracted"),
    "148": ("cam_distraction", "warning", "Driver not visible (no face)"),
    "212": ("cam_face", "info", "Driver face recognised"), "213": ("cam_face", "warning", "Driver face recognition failed"),
    "6": ("cam_overspeed", "warning", "Overspeed"), "202": ("cam_overspeed", "warning", "Overspeed"), "overSpeed": ("cam_overspeed", "warning", "Overspeed"),
    "41": ("cam_accel", "warning", "Sudden acceleration"), "144": ("cam_accel", "warning", "Sudden acceleration"), "ubiAcce": ("cam_accel", "warning", "Sudden acceleration"),
    "48": ("cam_brake", "warning", "Sudden braking"), "145": ("cam_brake", "warning", "Sudden braking"), "ubiDece": ("cam_brake", "warning", "Sudden braking"),
    "42": ("cam_turn", "info", "Sharp turn"), "43": ("cam_turn", "info", "Sharp turn"), "76": ("cam_turn", "info", "Sharp turn"), "146": ("cam_turn", "info", "Sharp turn"),
    "44": ("cam_collision", "critical", "Collision"), "55": ("cam_collision", "critical", "Collision"), "147": ("cam_collision", "critical", "Collision"), "ubiColl": ("cam_collision", "critical", "Collision"),
    "204": ("cam_adas", "warning", "Forward collision warning"), "205": ("cam_adas", "warning", "Lane departure"),
    "206": ("cam_adas", "warning", "Vehicle too close"), "207": ("cam_adas", "warning", "Pedestrian collision warning"),
}


def _poll_alarms(vn, imei):
    try:
        rows = alarms(imei, hours=0.25)
    except Exception as e:
        LOG.appendleft({"time": state.fmt(state.now_ist()), "error": f"alarms: {e}"})
        if "1006" in str(e):
            time.sleep(30)                       # Tracksolid: too many requests -> back off
        return
    if isinstance(rows, dict):
        rows = rows.get("rows") or rows.get("list") or rows.get("data") or rows.get("result") or []
    first = imei not in _alarm_t_first
    _alarm_t_first.add(imei)
    for a in rows if isinstance(rows, list) else []:
        key = (imei, a.get("alertTime") or a.get("alarmTime"), a.get("alertTypeId") or a.get("alarmType") or a.get("alertTypeName"))
        if key in _seen_alarms:
            continue
        _seen_alarms.add(key)
        code = str(a.get("alertTypeId") or a.get("alarmType") or a.get("alarmTypeId") or "")
        vendor_name = a.get("alertTypeName") or a.get("alarmTypeName") or a.get("alarmName") or ""
        kind, sev, label = ALARM_KINDS.get(code, ("camera", "warning", vendor_name or f"Camera alarm {code}"))
        speed = _f(a.get("speed"))
        title = label + (f" · {speed:.0f} km/h" if speed and kind in ("cam_overspeed", "cam_accel", "cam_brake") else "")
        when = _ist(a.get("alertTime") or a.get("alarmTime"))
        rec = {"name": f"CAM-{abs(hash(key)) % 10**8:08d}", "vehicle": vn, "imei": imei, "cam_alert_type": label,
               "cam_alert_code": code, "cam_alert_kind": kind, "severity": sev, "cam_alert_timestamp": when,
               "msg_time": when, "lat": _f(a.get("lat")), "lng": _f(a.get("lng")), "speed": speed,
               "pos_text": state.reverse_geocode(_f(a.get("lat")), _f(a.get("lng"))) if _f(a.get("lat")) else "", "raw": a}
        state.cam_alerts[vn].appendleft(rec)
        db.insert("dashcam_alarms", rec, vehicle=vn, device_id=imei, source="jimi-cloud")
        age = _age_sec(a.get("alertTime") or a.get("alarmTime"))
        if age < 600 and (not first or age < 180):   # pop only fresh alarms (on start: last 3 min), never an old backlog
            try:
                from devices.elock_t98e.live import push_alarm
                push_alarm(vn, kind, title, sev, device_label=f"Dashcam · {when[11:] if when else ''}",
                           lat=rec["lat"], lng=rec["lng"], device_type="dashcam", device_id=imei)
            except Exception as e:
                print(f"[jimi] alarm popup: {e}")


_alarm_variant = {"i": 0}


def alarms(imei, hours=24):
    end = datetime.now(timezone.utc)
    b, e = (end - timedelta(hours=hours)).strftime("%Y-%m-%d %H:%M:%S"), end.strftime("%Y-%m-%d %H:%M:%S")
    variants = [dict(imei=imei, begin_time=b, end_time=e),
                dict(imeis=imei, begin_time=b, end_time=e, page_no=1, page_size=50),
                dict(imei=imei, imeis=imei, begin_time=b, end_time=e, page_no=0, page_size=50)]
    last = None
    for k in range(len(variants)):                      # keep the parameter style the API accepts
        i = (_alarm_variant["i"] + k) % len(variants)
        try:
            r = call("jimi.device.alarm.list", access_token=token(), **variants[i]) or []
            _alarm_variant["i"] = i
            return r
        except Exception as ex:
            last = ex
    raise last


def _age_sec(t):
    try:
        return (datetime.now(timezone.utc) - datetime.strptime(t, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)).total_seconds()
    except (TypeError, ValueError):
        return 1e9


def _run_alarms():
    """Fast loop: camera alarms every ALARM_POLL_SEC for cameras that are on Device Onboarding."""
    while True:
        try:
            if _tok["access"]:
                for imei, vn in _onboarded().items():
                    if imei in LOCATIONS:            # a real Tracksolid camera (mock IMEIs are skipped)
                        _poll_alarms(vn, imei)
        except Exception as e:
            LOG.appendleft({"time": state.fmt(state.now_ist()), "error": f"alarms loop: {e}"})
            if "1006" in str(e):
                time.sleep(30)                       # Tracksolid says too many requests: back off
        time.sleep(ALARM_POLL_SEC)


def _run():
    while True:
        try:
            poll_once()
        except Exception as e:
            STATUS["last_error"] = str(e)
            LOG.appendleft({"time": state.fmt(state.now_ist()), "error": str(e)})
            print(f"[jimi] {e}")
            _tok["access"] = None if "token" in str(e).lower() or "1004" in str(e) else _tok["access"]
        end = time.time() + POLL_SEC
        while time.time() < end:                 # wake early while someone is watching the live feed
            time.sleep(1)
            if _watch_until[0] > time.time() and time.time() >= end - POLL_SEC + WATCH_POLL_SEC:
                break


def watching():
    """Called by the live player's status check: poll Tracksolid faster for the next 30 s."""
    _watch_until[0] = time.time() + 30


def cam_status(imei):
    loc = LOCATIONS.get(str(imei)) or {}
    if not loc:
        return {"known": False, "connected": False, "text": "Camera not found in Tracksolid"}
    on = str(loc.get("status")) == "1"
    hb = _ist(loc.get("hbTime"))
    return {"known": True, "connected": on, "acc": str(loc.get("accStatus")) == "1", "last_seen": hb,
            "checked_at": STATUS.get("last_ok"), "text": "Connected" if on else f"Disconnected (last seen {hb})"}


def start():
    if not STATUS["configured"]:
        print("[jimi] Tracksolid API not configured (JIMI_* env) - dashcam cloud polling off")
        return
    threading.Thread(target=_run, name="jimi-cloud", daemon=True).start()
    threading.Thread(target=_run_alarms, name="jimi-alarms", daemon=True).start()
    print(f"[jimi] Tracksolid Pro API polling every {POLL_SEC}s ({CFG['JIMI_BASE_URL']})")
