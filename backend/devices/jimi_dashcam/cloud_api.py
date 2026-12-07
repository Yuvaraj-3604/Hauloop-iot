"""Dashcam (Tracksolid Pro) endpoints for the Device Capture page and for testing."""
from fastapi import APIRouter

from devices.jimi_dashcam import cloud

router = APIRouter(prefix="/iot/jimi")


@router.get("/status")
def status():
    return {"status": cloud.STATUS, "errors": list(cloud.LOG)[:10], "poll_sec": cloud.POLL_SEC,
            "onboarded": cloud._onboarded()}


@router.get("/devices")
def devices():
    mapped = cloud._onboarded()
    out = []
    for imei, d in cloud.DEVICES.items():
        loc = cloud.LOCATIONS.get(imei, {})
        out.append({"imei": imei, "name": d.get("deviceName"), "model": d.get("mcType") or d.get("deviceType"),
                    "sim": d.get("sim"), "vehicle": mapped.get(imei), "online": str(loc.get("status")) == "1",
                    "acc": loc.get("accStatus"), "lat": loc.get("lat"), "lng": loc.get("lng"), "speed": loc.get("speed"),
                    "gps_time": loc.get("gpsTime"), "raw_device": d, "raw_location": loc})
    return {"ok": True, "status": cloud.STATUS, "devices": out}


@router.get("/alarms")
def alarms(imei: str, hours: int = 24):
    try:
        return {"ok": True, "alarms": cloud.alarms(imei, hours)}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@router.get("/live-url")
def live_url(imei: str):
    """Only when the user opens live video: asks Tracksolid for its H5 live page URL (the camera streams while it is open)."""
    errors = []
    for method, extra in (("jimi.device.live.page.url", {}), ("jimi.device.live.page.url", {"type": "1"})):
        try:
            r = cloud.call(method, access_token=cloud.token(), imei=imei, **extra)
            return {"ok": True, "method": method, "result": r}
        except Exception as e:
            errors.append(str(e))
    return {"ok": False, "errors": errors}


@router.get("/stream")
def stream(imei: str, channel: int = 0):
    """Direct live stream address for one channel. Answers at once when Tracksolid already says the camera is offline."""
    loc = cloud.LOCATIONS.get(imei) or {}
    if loc and str(loc.get("status")) != "1":
        return {"ok": False, "offline": True, "error": f"Camera offline (last seen {cloud._ist(loc.get('hbTime'))}) - power it on / ACC on"}
    try:
        return {"ok": True, "result": cloud.live_stream(imei, channel)}
    except Exception as e:
        return {"ok": False, "error": str(e)}


# ---------------------------------------------------------------- our own live player + recordings
import os as _os
import uuid as _uuid
from fastapi import Request
from fastapi.responses import FileResponse, HTMLResponse

from store import db as _db, state as _state

_HERE = _os.path.dirname(_os.path.abspath(__file__))
REC_DIR = _os.path.join(_HERE, "..", "..", "data", "recordings")


@router.get("/cam-status")
def cam_status(imei: str):
    """Live player polls this every few seconds: connected / disconnected (from Tracksolid's online status)."""
    cloud.watching()
    return cloud.cam_status(imei)


@router.get("/player", response_class=HTMLResponse)
def player():
    """Both camera channels at once, low-latency FLV, with a Record button. Used in the vehicle camera tab."""
    return open(_os.path.join(_HERE, "static", "player.html"), encoding="utf-8").read()


@router.post("/recordings")
async def save_recording(request: Request, imei: str, channel: int = 0, seconds: int = 0, vehicle: str = ""):
    body = await request.body()
    if not body:
        return {"ok": False, "error": "empty recording"}
    vn = vehicle or cloud._onboarded().get(imei) or "unknown"
    rid = _uuid.uuid4().hex[:12]
    folder = _os.path.join(REC_DIR, vn)
    _os.makedirs(folder, exist_ok=True)
    started = _state.fmt(_state.now_ist())
    fname = f"{started.replace(':', '').replace(' ', '_')}_ch{channel}_{rid}.webm"
    with open(_os.path.join(folder, fname), "wb") as f:
        f.write(body)
    rec = {"id": rid, "imei": imei, "vehicle": vn, "channel": channel, "seconds": seconds, "started": started,
           "file": _os.path.join(vn, fname), "bytes": len(body), "mime": "video/webm"}
    _db.insert("dashcam_recordings", rec, vehicle=vn, device_id=imei, source="app")
    return {"ok": True, "recording": rec}


@router.get("/recordings")
def list_recordings(imei: str = "", vehicle: str = ""):
    rows = _db.query("dashcam_recordings", vehicle=vehicle or None, limit=200)
    rows = [r.get("data") or r for r in rows]
    if imei:
        rows = [r for r in rows if r.get("imei") == imei]
    return {"ok": True, "recordings": rows}


@router.get("/recordings/{rid}")
def get_recording(rid: str):
    for r in _db.query("dashcam_recordings", limit=1000):
        d = r.get("data") or r
        if d.get("id") == rid:
            return FileResponse(_os.path.join(REC_DIR, d["file"]), media_type="video/webm")
    return HTMLResponse("not found", status_code=404)
