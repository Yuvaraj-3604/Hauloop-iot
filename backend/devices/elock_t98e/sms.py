"""
Lock GPS over SMS (HHD G-Lock / T98E) — fully local, no internet server.

The lock answers   HL<password>:GPS   with e.g.
  HL:GPS,675080192168,12-01 16:48:13,0Km/h,Baytery:98%,Seal,Normal,GPS:Invalid,http://maps.google.com/?q=10.823878,78.686487

Ways to get the reply into the app:
  1. Paste it on the Device Capture page            -> POST /iot/sms/incoming  {"text": "..."}
  2. An Android phone (the lock's whitelisted number) running an SMS-forwarding / SMS-gateway app that POSTs
     incoming SMS to  http://<this PC>:8000/iot/sms/incoming   (JSON, form or plain text are all accepted).
  3. Automatic polling: with "SMS Gateway for Android" (Local Server mode) the backend SENDS the GPS query itself
     every N minutes through the phone (POST http://<phone-ip>:8080/message, Basic auth).
Settings (phone URL, user, password, lock SIM number, lock password) are stored only in backend/data/sms_gateway.json.
"""
import asyncio
import base64
import json
import os
import re
import urllib.request
from collections import deque
from urllib.parse import parse_qs

from fastapi import APIRouter, Request

import config
from store import state

router = APIRouter(prefix="/iot/sms")
CFG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "sms_gateway.json")
LOG = deque(maxlen=200)
DEFAULT = {"enabled": False, "gateway_url": "", "username": "", "password": "", "lock_number": "", "lock_password": "",
           "poll_minutes": 10, "last_request": None, "last_reply": None}
_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def load_cfg():
    try:
        return {**DEFAULT, **json.load(open(CFG_FILE))}
    except (OSError, ValueError):
        return dict(DEFAULT)


def save_cfg(c):
    os.makedirs(os.path.dirname(CFG_FILE), exist_ok=True)
    json.dump(c, open(CFG_FILE, "w"), indent=2)


def _log(direction, text, extra=None):
    LOG.appendleft({"time": state.fmt(state.now_ist()), "dir": direction, "text": text, **(extra or {})})
    from store import db
    db.insert("sms_log", LOG[0], vehicle=config.REAL_ELOCK_VEHICLE, device_id=config.REAL_ELOCK_ID, source="sms")


# ------------------------------------------------------------------ parsing
def parse_reply(text: str):
    """Returns a dict for HL:GPS / HL:INFO replies, else None."""
    t = (text or "").strip()
    if not t.upper().startswith("HL"):
        return None
    m = re.search(r"q=(-?\d+(?:\.\d+)?),\s*(-?\d+(?:\.\d+)?)", t)
    parts = [p.strip() for p in t.split(",")]
    d = {"type": parts[0].replace("HL:", "").replace("HL", "").strip().upper() if parts else "", "raw": t}
    if d["type"] == "GPS":
        d["lock_id"] = parts[1] if len(parts) > 1 else None
        d["lock_time"] = parts[2] if len(parts) > 2 else None
        sp = re.search(r"(\d+(?:\.\d+)?)\s*km/?h", t, re.I)
        d["speed"] = float(sp.group(1)) if sp else None
        bt = re.search(r"Ba\w*:\s*(\d+)\s*%", t, re.I)
        d["battery_pct"] = int(bt.group(1)) if bt else None
        low = [p.lower() for p in parts]
        d["sealed"] = 1 if "seal" in low else 0 if ("unseal" in low or "unsealed" in low) else None
        d["status"] = next((p for p in parts if p.lower() in ("normal", "alarm", "tamper", "lowbattery", "low battery")), None)
        g = re.search(r"GPS:\s*(\w+)", t, re.I)
        d["gps_valid"] = (g.group(1).lower() == "valid") if g else None
        if m:
            d["latitude"], d["longitude"] = float(m.group(1)), float(m.group(2))
    elif d["type"] == "INFO" and len(parts) >= 6:
        d.update({"server_ip": parts[1], "server_port": parts[2], "lock_id": parts[3], "interval": parts[4], "apn": parts[5]})
    return d


def apply_gps(d):
    """Push an SMS GPS reply into the live e-lock (map + E-Lock panel)."""
    from devices.elock_t98e import live as A
    vn = config.REAL_ELOCK_VEHICLE
    if not vn or d.get("latitude") is None:
        return
    src = "lock GPS (SMS)" if d.get("gps_valid") else "lock last/cell location (SMS)"
    A.set_real_loc(d["latitude"], d["longitude"], "lock-sms", src, 10 if d.get("gps_valid") else 500, {"lock_time": d.get("lock_time")})
    lv = state.latest.get(vn, {})
    el = dict(lv.get("elock") or {"imei": config.REAL_ELOCK_ID, "model": "T98E", "shackle_close": 1})
    el.update({"latitude": A.REAL_LOC["latitude"], "longitude": A.REAL_LOC["longitude"], "address": A.REAL_LOC["address"],
               "location_source": src, "gps_valid": d.get("gps_valid"), "lock_time": d.get("lock_time"), "source": el.get("source") or "live-sms"})
    if d.get("battery_pct") is not None:
        el["battery_level"] = d["battery_pct"]
    if d.get("sealed") is not None:
        el["seal"] = d["sealed"]
    if d.get("status") and d["status"].lower() != "normal":
        el["alarm_type"] = d["status"]
        A._real_alarm(vn, "tamper", f"E-LOCK {d['status'].upper()} (SMS)", "critical", d["latitude"], d["longitude"])
    state.ingest(vn, "elock", {"elock": el}, source="live-sms")


def _extract(body: bytes, ctype: str):
    """Accept SMS Gateway for Android webhooks, most SMS-forwarder apps, form posts and plain text."""
    text, sender = None, None
    s = body.decode("utf-8", errors="replace").strip()
    if "json" in ctype or s.startswith("{"):
        try:
            j = json.loads(s)
            p = j.get("payload") if isinstance(j.get("payload"), dict) else j
            text = p.get("message") or p.get("text") or p.get("body") or p.get("content") or p.get("msg")
            sender = p.get("sender") or p.get("from") or p.get("phoneNumber") or p.get("phone") or p.get("number")
        except ValueError:
            pass
    elif "form" in ctype:
        q = {k: v[0] for k, v in parse_qs(s).items()}
        text = q.get("message") or q.get("text") or q.get("body") or q.get("content")
        sender = q.get("from") or q.get("sender") or q.get("phone")
    if text is None:
        text = s
    return text, sender


@router.post("/incoming")
async def incoming(request: Request):
    text, sender = _extract(await request.body(), request.headers.get("content-type", ""))
    d = parse_reply(text)
    _log("in", text, {"from": sender, "parsed": d})
    from devices.generic_capture import capture
    capture._save({"time": capture._now(), "peer": f"SMS {sender or ''}".strip(), "protocol": "SMS", "dir": "in",
                   "device_id": (d or {}).get("lock_id") or config.REAL_ELOCK_ID, "hex": text.encode().hex().upper(),
                   "ascii": text, "msg": f"SMS reply {d['type']}" if d else "SMS", "decoded": d})
    if d and d["type"] == "GPS":
        apply_gps(d)
        c = load_cfg(); c["last_reply"] = state.fmt(state.now_ist()); save_cfg(c)
    return {"ok": True, "parsed": d}


# ------------------------------------------------------------------ sending through the phone
def send_sms(text, c=None):
    c = c or load_cfg()
    if not (c["gateway_url"] and c["lock_number"]):
        raise ValueError("Set the phone gateway URL and the lock SIM number first")
    url = c["gateway_url"].rstrip("/") + "/message"
    body = json.dumps({"textMessage": {"text": text}, "phoneNumbers": [c["lock_number"]]}).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    if c["username"]:
        req.add_header("Authorization", "Basic " + base64.b64encode(f"{c['username']}:{c['password']}".encode()).decode())
    res = _opener.open(req, timeout=10).read().decode(errors="replace")
    _log("out", text.replace(c["lock_password"], "********") if c["lock_password"] else text, {"to": c["lock_number"][-4:].rjust(len(c["lock_number"]), "•")})
    return res


def gps_command(c):
    return f"HL{c['lock_password']}:GPS"


@router.get("/config")
def get_config():
    c = load_cfg()
    return {**c, "password": "********" if c["password"] else "", "lock_password": "********" if c["lock_password"] else ""}


@router.post("/config")
async def set_config(request: Request):
    b = await request.json()
    c = load_cfg()
    for k in ("enabled", "gateway_url", "username", "lock_number", "poll_minutes"):
        if k in b:
            c[k] = b[k]
    for k in ("password", "lock_password"):          # keep the old secret when the masked value comes back
        if b.get(k) and b[k] != "********":
            c[k] = b[k]
    c["poll_minutes"] = max(2, int(c.get("poll_minutes") or 10))
    save_cfg(c)
    return get_config()


@router.post("/request-location")
def request_location():
    c = load_cfg()
    if not c["lock_password"]:
        return {"ok": False, "error": "Set the lock SMS password first"}
    try:
        send_sms(gps_command(c), c)
        c["last_request"] = state.fmt(state.now_ist()); save_cfg(c)
        return {"ok": True}
    except Exception as e:
        _log("error", f"send failed: {e}")
        return {"ok": False, "error": str(e)}


@router.get("/log")
def get_log():
    from devices.elock_t98e import live as A
    return {"log": list(LOG)[:50], "location": A.REAL_LOC}


async def poller():
    """Every poll_minutes, ask the lock for its GPS through the phone (when enabled)."""
    while True:
        c = load_cfg()
        await asyncio.sleep(max(2, int(c.get("poll_minutes") or 10)) * 60)
        c = load_cfg()
        if c.get("enabled") and c.get("gateway_url") and c.get("lock_password"):
            try:
                await asyncio.to_thread(send_sms, gps_command(c), c)
                c["last_request"] = state.fmt(state.now_ist()); save_cfg(c)
            except Exception as e:
                _log("error", f"auto request failed: {e}")
