"""Automatic SMS settings / status for the Device Capture page."""
from fastapi import APIRouter, Request

from devices.gsm_modem import modem

router = APIRouter(prefix="/iot/modem")


@router.get("/status")
def status():
    c = modem.load_cfg()
    return {"config": c, "status": modem.STATUS, "log": list(modem.LOG)[:40], "ports": modem.list_ports()}


@router.post("/config")
async def set_config(request: Request):
    b = await request.json()
    c = modem.load_cfg()
    for k, v in modem.DEFAULT.items():
        if k in b:
            c[k] = type(v)(b[k]) if v is not None and b[k] not in (None, "") else b[k]
    modem.save_cfg(c)
    modem.start()
    return {"ok": True, "config": c}


@router.post("/send")
async def send_now(request: Request):
    """{"to": "tracker"|"lock"|<number>, "text": "..."}  (text optional for tracker = getio)"""
    b = await request.json()
    c = modem.load_cfg()
    if modem.STATUS["state"] != "running":
        return {"ok": False, "error": f"Modem not running ({modem.STATUS['detail']})"}
    to = b.get("to") or "tracker"
    if to == "tracker":
        from devices.teltonika_gps.sms import sms_text
        num, txt = c["tracker_number"], sms_text((b.get("text") or "getio").strip())
    elif to == "lock":
        num, txt = c["lock_number"], b.get("text") or f"HL{c['lock_password']}:GPS"
    else:
        num, txt = to, b.get("text", "")
    if not num or not txt:
        return {"ok": False, "error": "number / text missing"}
    modem.send(num, txt)
    return {"ok": True, "to": num, "text": txt}
