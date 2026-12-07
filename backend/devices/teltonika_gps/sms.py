"""
Teltonika (FMC920 / FMC125 / FMC650) location over SMS — fully local, no server, no extra app.

Send to the tracker's SIM (two spaces first = empty SMS login/password):   "  getgps"
Teltonika replies like:
  GPS:1 Sat:9 Lat:10.823878 Long:78.686487 Alt:85 Speed:0 Dir:90 Date: 2026/12/2 Time: 5:30:12
(Date/Time are UTC. GPS:0 / Sat:0 = no satellite fix — then the position is the last known one.)

POST /iot/teltonika/sms  {"text": "<reply>", "imei": "<optional, which tracker>"}
  -> decodes and feeds state.ingest(vehicle, "gps", ...) for the vehicle the tracker is assigned to on Device Onboarding.
GET  /iot/teltonika/real-devices  -> trackers added on Device Onboarding (not mock) with their vehicle.
GET  /iot/teltonika/live?imei=     -> latest decoded data of a real tracker: every IO (id, name, raw, value, unit), raw packets
POST /iot/teltonika/json           -> {"imei", "payload"}: a 'Codec JSON' payload (as seen on MQTT) -> decoded like TCP
GET  /iot/teltonika/commands       -> command presets + is the tracker online over TCP
POST /iot/teltonika/command        -> {"imei", "command"}: online -> sent over TCP (Codec 12) and the reply returned;
                                      offline -> the exact SMS text to send from a phone (reply is pasted in POST /sms)
No Teltonika software or cloud is used anywhere: decoding, commands and settings are all our own code.
"""
import asyncio
import re
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Request

import config
import fleet
from devices.teltonika_gps import protocol as t
from devices.teltonika_gps import odometer, fuel, tpms_ble
from store import db, state

router = APIRouter(prefix="/iot/teltonika")
IST = timezone(timedelta(hours=5, minutes=30))


def parse_getgps(text: str):
    t = (text or "").strip()
    lat = re.search(r"Lat:\s*(-?\d+(?:\.\d+)?)", t, re.I)
    lng = re.search(r"Lo?ng:\s*(-?\d+(?:\.\d+)?)", t, re.I)
    if not (lat and lng):
        m = re.search(r"q=(-?\d+(?:\.\d+)?),\s*(-?\d+(?:\.\d+)?)", t)   # some firmwares send a maps link
        if not m:
            return None
        lat, lng = m.group(1), m.group(2)
    else:
        lat, lng = lat.group(1), lng.group(1)

    def num(key):
        m = re.search(key + r":\s*(-?\d+(?:\.\d+)?)", t, re.I)
        return float(m.group(1)) if m else None

    d = {"latitude": float(lat), "longitude": float(lng), "gps_flag": num("GPS"), "satellites": num("Sat"),
         "altitude": num("Alt"), "speed": num("Speed") or 0.0, "heading": num("Dir"), "raw": t}
    d["gps_valid"] = bool(d["gps_flag"]) and (d["satellites"] or 0) > 0 and (d["latitude"], d["longitude"]) != (0.0, 0.0)
    dt = re.search(r"Date:\s*(\d{2,4})[/-](\d{1,2})[/-](\d{1,4})\s+Time:\s*(\d{1,2}):(\d{1,2}):(\d{1,2})", t, re.I)
    if dt:
        a, b, c, hh, mm, ss = [int(x) for x in dt.groups()]
        y, mo, da = (a, b, c) if a > 31 else (c if c > 31 else 2000 + c, b, a)
        try:
            d["ts"] = datetime(y, mo, da, hh, mm, ss, tzinfo=timezone.utc).astimezone(IST)
        except ValueError:
            pass
    return d


def real_trackers():
    from api import fleeta
    mock = fleet.lookup()
    return [{"name": d["name"], "imei": d["imei"], "vehicle": d.get("vehicle"), "model": d.get("vendor_model") or d.get("device_model")}
            for d in fleeta.DEVICES.values()
            if d.get("device_type_key") == "gps" and str(d.get("imei")) not in mock and d.get("vehicle")]


@router.get("/real-devices")
def real_devices():
    return real_trackers()


@router.post("/sms")
async def teltonika_sms(request: Request):
    b = await request.json()
    return apply_text(b.get("text", ""), b.get("imei"))


def find_tracker(imei=None):
    trackers = real_trackers()
    return next((x for x in trackers if x["imei"] == str(imei)), trackers[0] if trackers else None)


def apply_text(text, imei=None, via="sms"):
    """Any SMS text from the tracker (getgps / getio / readio ... reply, or an event SMS) -> live data.
    Used by the paste box AND the automatic GSM modem (devices/gsm_modem)."""
    tr = find_tracker(imei)
    if not tr:
        return {"ok": False, "error": "Add the tracker on Device Onboarding and assign it to a vehicle first"}
    d = parse_getgps(text)
    if not d:                                   # getio / readio / getparam / getinfo ... reply
        return apply_reply(tr, text, via=via)
    if (d["latitude"], d["longitude"]) == (0.0, 0.0):
        return {"ok": False, "parsed": {k: v for k, v in d.items() if k != "ts"}, "error": "No GPS fix yet (0,0). Put the device near a window and ask again."}
    vn = tr["vehicle"]
    data = {"latitude": d["latitude"], "longitude": d["longitude"], "speed": d["speed"], "altitude": d["altitude"],
            "heading": d["heading"], "satellites": d["satellites"], "gps_valid": d["gps_valid"], "imei": tr["imei"],
            "location_source": "Teltonika SMS getgps"}
    state.ingest(vn, "gps", data, d.get("ts"), source="sms")
    db.insert("teltonika_sms", {**data, "raw": d["raw"], "vehicle": vn}, vehicle=vn, device_id=tr["imei"], source="sms")
    out = {k: v for k, v in d.items() if k != "ts"}
    out["time_ist"] = d["ts"].strftime("%d %b %Y %H:%M:%S") if d.get("ts") else None
    return {"ok": True, "vehicle": vn, "imei": tr["imei"], "parsed": out}


@router.get("/live")
def live(imei: str = ""):
    trackers = real_trackers()
    tr = next((x for x in trackers if x["imei"] == imei), trackers[0] if trackers else None)
    if not tr:
        return {"ok": False, "error": "No real tracker on Device Onboarding"}
    vn = tr["vehicle"]
    lv = dict(state.real_latest.get(vn) or _restore(vn))
    io_raw = lv.get("io_raw") or {}
    raws = [r for r in db.query("raw_packets", vehicle=vn, limit=20) if r.get("device_type") == "gps"][:10]
    sms = db.query("teltonika_sms", vehicle=vn, limit=5)
    seen = state.device_seen.get(vn, {}).get("gps")
    from ingest.server import TELTONIKA_CONN
    conn = TELTONIKA_CONN.get(tr["imei"])
    return {"ok": True, "tracker": tr, "vehicle": vn, "last_seen": seen, "has_data": bool(lv),
            "online": {"peer": conn["peer"], "since": conn["since"]} if conn else None,
            "commands": db.query("teltonika_commands", vehicle=vn, limit=8),
            "summary": {k: lv.get(k) for k in ("latitude", "longitude", "speed", "satellites", "ignition", "ignition_text",
                                               "movement_text", "gnss_status_text", "external_voltage", "battery_voltage",
                                               "battery_level", "gsm_signal", "gsm_operator", "odometer", "odometer_total", "odometer_since", "fuel_raw", "fuel_level_percent", "fuel_level_liters", "fuel_temp", "fuel_sensor_battery", "fuel_status", "fuel_source", "area", "last_updated",
                                               "codec", "location_source", "source", "event_io", "movement", "digital_input_1")},
            "io": t.io_table(io_raw), "raw_packets": [{"received_at": r.get("received_at"), "remote": r.get("remote"),
                                                        "raw_hex": r.get("raw_hex")} for r in raws],
            "sms": [{"ts": r.get("ts"), "raw": r.get("raw")} for r in sms]}


@router.post("/json")
async def json_payload(request: Request):
    b = await request.json()
    payload = b.get("payload")
    if isinstance(payload, str):
        import json as _j
        payload = _j.loads(payload)
    trackers = real_trackers()
    tr = next((x for x in trackers if x["imei"] == str(b.get("imei"))), trackers[0] if trackers else None)
    if not tr or not payload:
        return {"ok": False, "error": "Need a real tracker on Device Onboarding and a payload"}
    r = t.decode_json_payload(payload)
    n = t.normalize(r)
    n["status"] = "moving" if n["speed"] > 2 else ("idle" if n["ignition"] else "stopped")
    n["imei"] = tr["imei"]; n["location_source"] = "Teltonika Codec JSON (pasted)"
    odometer.adjust(n)
    fuel.apply(n)
    state.ingest(tr["vehicle"], "gps", n, r["ts"], source="pasted")
    return {"ok": True, "vehicle": tr["vehicle"], "fields": t.io_table(n["io_raw"])}


def _restore(vn):
    """After a backend restart: last real record from the DB (so the card is never filled by the simulator)."""
    for coll in ("gps_data",):
        rows = [r for r in db.query(coll, vehicle=vn, limit=100) if r.get("source") != "simulator"]
        if rows:
            d = {}
            for r in reversed(rows):            # SMS replies carry only some fields: merge oldest -> newest
                d.update({k: v for k, v in (r.get("data") or {}).items() if v is not None})
            d["last_updated"] = rows[0].get("ts"); d["source"] = rows[0].get("source")
            state.real_latest[vn].update(d)
            with state._lock:
                if not state.latest.get(vn):
                    state.latest[vn].update(d)
                    state.device_seen[vn]["gps"] = 0      # known position, but offline until it reports again
            return d
    return {}


# ---------------------------------------------------------------- commands (instead of Teltonika Configurator)
PRESETS = [
    {"cmd": "getgps", "label": "Location now", "help": "GPS fix, lat/long, speed, UTC time"},
    {"cmd": "getio", "label": "Inputs / outputs", "help": "DIN1 (yellow wire = ignition), AIN, DOUT"},
    {"cmd": "readio 239", "label": "Ignition (IO 239)", "help": "1 = ON, 0 = OFF"},
    {"cmd": "readio 66", "label": "External voltage (IO 66)", "help": "mV"},
    {"cmd": "getinfo", "label": "Device info", "help": "runtime info, GSM, records"},
    {"cmd": "getver", "label": "Firmware / IMEI", "help": "version, IMEI, uptime"},
    {"cmd": "getstatus", "label": "Modem / GPRS status", "help": "data link, operator, signal"},
    {"cmd": "battery", "label": "Battery", "help": "internal battery state"},
    {"cmd": "getparam 2004;2005;2006", "label": "Main server settings", "help": "domain, port, protocol (read only)"},
    {"cmd": "getparam 2007;2008;2010", "label": "Second server settings", "help": "our TCP server"},
    {"cmd": "getrecord", "label": "Send a record now", "help": "tracker sends a fresh record to the servers"},
    {"cmd": "setparam 2007:{ip};2008:5027;2009:0;2010:2", "label": "Point second server to our TCP (duplicate)",
     "help": "main AWS server is not touched. Replace {ip} with the public IP/domain", "confirm": True},
    {"cmd": "setdigout 1", "label": "DOUT1 ON (relay / immobilizer)", "help": "only if a relay is wired", "confirm": True},
    {"cmd": "setdigout 0", "label": "DOUT1 OFF", "help": "", "confirm": True},
    {"cmd": "cpureset", "label": "Restart tracker", "help": "no reply", "confirm": True},
]
# never offered: anything that changes the MAIN server (2004-2006), data protocol (113) or wipes the device
BLOCKED = (re.compile(r"setparam\s+.*\b(200[456]|113)\s*:", re.I), re.compile(r"^(defaultcfg|flush|deleterecords)\b", re.I))


def sms_text(cmd):
    return f"{config.TELTONIKA_SMS_LOGIN} {config.TELTONIKA_SMS_PASSWORD} {cmd}"


@router.get("/commands")
def commands(imei: str = ""):
    from ingest.server import TELTONIKA_CONN
    def fill(c):
        if config.PUBLIC_HOST:
            c = c.replace("{ip}", config.PUBLIC_HOST).replace("2008:5027", f"2008:{config.PUBLIC_TCP_PORT}")
        return c
    presets = [{**p, "cmd": fill(p["cmd"])} for p in PRESETS]
    return {"presets": [{**p, "sms_text": sms_text(p["cmd"])} for p in presets], "public": [config.PUBLIC_HOST, config.PUBLIC_TCP_PORT],
            "online": sorted(TELTONIKA_CONN.keys()), "sms_login": config.TELTONIKA_SMS_LOGIN}


@router.post("/command")
async def command(request: Request):
    from ingest.server import TELTONIKA_CONN, teltonika_command
    b = await request.json()
    cmd = (b.get("command") or "").strip()
    trackers = real_trackers()
    tr = next((x for x in trackers if x["imei"] == str(b.get("imei"))), trackers[0] if trackers else None)
    if not tr or not cmd:
        return {"ok": False, "error": "Need a real tracker and a command"}
    if "{ip}" in cmd:
        return {"ok": False, "error": "Replace {ip} with the public IP / domain of our server first"}
    if any(r.search(cmd) for r in BLOCKED):
        return {"ok": False, "error": "Blocked: this would change the main (production) server, the data protocol or wipe the tracker"}
    log = {"command": cmd, "imei": tr["imei"], "vehicle": tr["vehicle"]}
    if tr["imei"] not in TELTONIKA_CONN:
        db.insert("teltonika_commands", {**log, "via": "sms", "status": "send this SMS", "sms_text": sms_text(cmd)},
                  vehicle=tr["vehicle"], device_id=tr["imei"], source="app")
        return {"ok": True, "via": "sms", "sms_text": sms_text(cmd),
                "note": "Tracker is not connected over TCP. Send this SMS to the tracker SIM and paste the reply below."}
    try:
        reply = await teltonika_command(tr["imei"], cmd)
    except asyncio.TimeoutError:
        reply = None
    except LookupError as e:
        return {"ok": False, "error": str(e)}
    db.insert("teltonika_commands", {**log, "via": "tcp", "status": "replied" if reply is not None else "no reply (timeout)",
                                     "reply": reply}, vehicle=tr["vehicle"], device_id=tr["imei"], source="device")
    out = {"ok": True, "via": "tcp", "reply": reply}
    if reply:
        if parse_getgps(reply):
            await _apply_gps_reply(tr, reply)
        else:
            out.update(apply_reply(tr, reply, via="tcp", log=False))
    return out


async def _apply_gps_reply(tr, text):
    return apply_text(text, tr["imei"], via="tcp")


def parse_reply(text: str) -> dict:
    """getio / readio / getparam replies -> {fields, io, params}. Unknown text is kept raw."""
    tx = (text or "").strip()
    io, params = {}, {}
    for kind, num, v in re.findall(r"\b(DIN|DOUT|DI|DO)\s?(\d)\s*[:=]?\s*(-?\d+)\b", tx, re.I):
        kk = kind.upper().replace("DIN", "DI").replace("DOUT", "DO") + num
        io[{"DI1": 1, "DI2": 2, "DI3": 3, "DO1": 179, "DO2": 180}.get(kk, kk)] = int(v)
    m = re.search(r"\b(?:Ignition|IGN)\s*[:=]?\s*(On|Off|1|0)\b", tx, re.I)
    if m and 239 not in io:
        io[239] = 1 if m.group(1).lower() in ("on", "1") else 0
    m = re.search(r"AIN\d?\s*[:=]\s*(-?\d+(?:\.\d+)?)", tx, re.I)
    if m:
        io[9] = float(m.group(1))
    for a, v in re.findall(r"IO\s*ID\s*[:=]\s*(\d+)\s*Val(?:ue)?\s*[:=]\s*(-?\d+)", tx, re.I):
        io[int(a)] = int(v)
    for a, v in re.findall(r"Param\s*ID\s*[:=]\s*(\d+)\s*(?:New\s*)?Val(?:ue)?\s*[:=]\s*([^\s;,]*)", tx, re.I):
        params[a] = v
    return {"io": io, "params": params}


def apply_reply(tr, text, via="sms", log=True):
    p = parse_reply(text)
    vn = tr["vehicle"]
    data = {}
    ign = p["io"].get(239, p["io"].get(1))
    if ign is not None:
        data.update({"ignition": int(ign), "ignition_text": "On" if int(ign) else "Off", "digital_input_1": p["io"].get(1, ign)})
    if 66 in p["io"]:
        data["external_voltage"] = round(p["io"][66] / 1000, 3)
    if data:
        spd = (state.real_latest.get(vn) or {}).get("speed") or 0
        data["status"] = "moving" if spd > 2 and data.get("ignition") else ("idle" if data.get("ignition") else "stopped")
        data["imei"] = tr["imei"]
        rl = state.real_latest[vn]
        rl["io_raw"] = {int(k): v for k, v in (rl.get("io_raw") or {}).items() if str(k).isdigit()}
        for k, v in p["io"].items():
            if isinstance(k, int):
                rl["io_raw"][k] = v
        data["io_raw"] = rl["io_raw"]
        if via != "modem":
            data["force_alert"] = True      # a reply the user asked for by hand: always show it
        state.ingest(vn, "gps", data, source="sms")
    if log:
        db.insert("teltonika_commands", {"command": "(auto SMS reply)" if via == "modem" else "(reply pasted)", "imei": tr["imei"], "vehicle": vn, "via": via,
                                         "status": "reply", "reply": text.strip()}, vehicle=vn, device_id=tr["imei"], source=via)
    applied = bool(data)
    return {"ok": True, "vehicle": vn, "imei": tr["imei"], "kind": "reply", "parsed": p, "applied": applied,
            "message": ("Ignition " + data["ignition_text"].upper() if "ignition" in data else "Applied") if applied
            else "Reply saved (nothing to apply to live data)"}


def restore_all():
    """Backend start: put every real tracker's last real record back (map position, odometer, ignition)."""
    for tr in real_trackers():
        if not state.real_latest.get(tr["vehicle"]):
            _restore(tr["vehicle"])


@router.post("/odometer-reset")
async def odometer_reset(request: Request):
    """Vehicle odometer -> 0 from now on (tracker counter and production feed are not touched)."""
    b = await request.json()
    tr = find_tracker(b.get("imei"))
    if not tr:
        return {"ok": False, "error": "no real tracker"}
    rl = state.real_latest.get(tr["vehicle"]) or _restore(tr["vehicle"])
    io = rl.get("io_raw") or {}
    total_m = io.get(16, io.get("16"))
    if total_m is None:
        return {"ok": False, "error": "No odometer from the tracker yet (wait for a TCP record)"}
    base = odometer.reset(tr["imei"], total_m)
    rl["odometer"] = 0.0; rl["odometer_total"] = round(total_m / 1000, 1); rl["odometer_since"] = base["at"]
    with state._lock:
        state.latest[tr["vehicle"]]["odometer"] = 0.0
    return {"ok": True, "vehicle": tr["vehicle"], "baseline_km": round(total_m / 1000, 1), "since": base["at"]}


# ---------------------------------------------------------------- BLE fuel sensor through the tracker
@router.get("/fuel")
def fuel_get(imei: str = ""):
    tr = find_tracker(imei or None)
    if not tr:
        return {"ok": False, "error": "no real tracker"}
    rl = state.real_latest.get(tr["vehicle"]) or {}
    return {"ok": True, "imei": tr["imei"], "vehicle": tr["vehicle"], "config": fuel.get(tr["imei"]),
            "now": {k: rl.get(k) for k in ("fuel_raw", "fuel_level_percent", "fuel_level_liters", "fuel_temp", "fuel_sensor_battery", "fuel_status", "last_updated")}}


@router.post("/fuel")
async def fuel_set(request: Request):
    """{"imei", "io", "mac", "tank_l"}  or  {"imei", "calibrate": "empty"|"full"} (uses the value the tracker sends now)."""
    b = await request.json()
    tr = find_tracker(b.get("imei"))
    if not tr:
        return {"ok": False, "error": "no real tracker"}
    kw = {k: b[k] for k in ("io", "mac", "tank_l") if b.get(k) not in (None, "")}
    if "io" in kw:
        kw["io"] = int(kw["io"])
    if "tank_l" in kw:
        kw["tank_l"] = float(kw["tank_l"])
    if b.get("calibrate") in ("empty", "full"):
        raw = (state.real_latest.get(tr["vehicle"]) or {}).get("fuel_raw")
        if raw is None or raw in fuel.ERRORS:
            return {"ok": False, "error": "No valid fuel value from the tracker yet - check the sensor is seen by the tracker"}
        kw[b["calibrate"] + "_raw"] = raw
    c = fuel.set_cfg(tr["imei"], **kw)
    state.real_assigned_reset()
    return {"ok": True, "config": c}


# ---------------------------------------------------------------- BLE TPMS (Tyremate) through the tracker
@router.get("/tpms")
def tpms_get(imei: str = ""):
    tr = find_tracker(imei or None)
    if not tr:
        return {"ok": False, "error": "no real tracker"}
    rl = state.real_latest.get(tr["vehicle"]) or {}
    return {"ok": True, "imei": tr["imei"], "vehicle": tr["vehicle"], "config": tpms_ble.get(tr["imei"]),
            "positions": tpms_ble.POSITIONS, "slots": tpms_ble.SLOT_IOS, "now": rl.get("tpms") or [], "last_updated": rl.get("last_updated")}


@router.post("/tpms")
async def tpms_set(request: Request):
    """{"imei", "low_psi", "high_psi", "sensors": [{"position", "mac", "slot"}]}"""
    b = await request.json()
    tr = find_tracker(b.get("imei"))
    if not tr:
        return {"ok": False, "error": "no real tracker"}
    c = tpms_ble.set_cfg(tr["imei"], b)
    state.real_assigned_reset()
    return {"ok": True, "config": c}
