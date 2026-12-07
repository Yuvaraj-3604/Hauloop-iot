"""
Device Capture API — see the live packets of any real device (page /device-capture).
  GET  /iot/capture            sessions + latest packets
  POST /iot/capture/ble        packets forwarded from Bluetooth tools (devices/elock_t98e/ble_*.py)
  POST /iot/capture/clear      clear the screen list (the DB copy stays)
"""
from fastapi import APIRouter, Request

import config
from devices.generic_capture import capture as _cap

router = APIRouter()


@router.get("/iot/capture")
def capture_view(limit: int = 200, device: str = ""):
    pk = [p for p in _cap.packets if not device or p.get("device_id") == device][:limit]
    return {"port": config.PORT_CAPTURE, "file": _cap.CAPTURE_FILE, "sessions": sorted(_cap.sessions.values(), key=lambda s: s["connected"], reverse=True), "packets": pk}


@router.post("/iot/capture/ble")
async def capture_ble(request: Request):
    """Packets forwarded by devices/elock_t98e/ble_*.py (lock's Nordic UART over Bluetooth)."""
    b = await request.json()
    raw = bytes.fromhex(b.get("hex", ""))
    text = all(32 <= c < 127 or c in (9, 10, 13) for c in raw) and len(raw) > 0
    rec = {"time": _cap._now(), "peer": b.get("mac", "BLE"), "protocol": "BLE Nordic UART", "dir": b.get("dir", "in"),
           "device_id": b.get("name") or b.get("mac"), "hex": raw.hex().upper(), "ascii": _cap._ascii(raw),
           "msg": "Sent to lock" if b.get("dir") == "out" else "From lock"}
    if text:
        line = raw.decode(errors="replace").strip()
        rec["decoded"] = {"text": line, "fields": [f for f in line.replace("#", ",").replace("*", "").split(",") if f]}
    _cap._save(rec)
    sid = "BLE " + (b.get("mac") or "")
    s = _cap.sessions.setdefault(sid, {"peer": sid, "connected": rec["time"], "last": None, "packets": 0, "protocol": "BLE Nordic UART", "device_id": rec["device_id"], "open": True})
    s["packets"] += 1; s["last"] = rec["time"]; s["open"] = b.get("connected", True)
    return {"ok": True}


@router.post("/iot/capture/clear")
def capture_clear():
    _cap.packets.clear(); _cap.sessions.clear()
    return {"ok": True}
