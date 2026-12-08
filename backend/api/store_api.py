"""
Read back what is stored in the data store (MongoDB demo / TimescaleDB production), for the frontend.
    GET /iot/store/status                                   kind, connected, rows written, counts, last error
    GET /iot/store/raw?imei=&vehicle=&device_type=&limit=   raw packets, newest first
    GET /iot/store/telemetry?imei=&vehicle=&device_type=&limit=   decoded records, newest first
"""
from fastapi import APIRouter

from store import tsstore

router = APIRouter(prefix="/iot/store", tags=["data store"])


@router.get("/status")
def status():
    return tsstore.status()


def _read(table, imei, vehicle, device_type, limit):
    if not tsstore.enabled():
        return {"ok": False, "error": "DATA_STORE_URL not set: data is only in the local SQLite file", "rows": []}
    try:
        return {"ok": True, "store": tsstore.STATUS.get("kind"),
                "rows": tsstore.read(table, imei=imei, vehicle=vehicle, device_type=device_type, limit=min(int(limit), 500))}
    except Exception as e:
        return {"ok": False, "error": str(e), "rows": []}


@router.get("/raw")
def raw(imei: str = "", vehicle: str = "", device_type: str = "", limit: int = 50):
    return _read(tsstore.RAW, imei or None, vehicle or None, device_type or None, limit)


@router.get("/telemetry")
def telemetry(imei: str = "", vehicle: str = "", device_type: str = "", limit: int = 50):
    return _read(tsstore.TEL, imei or None, vehicle or None, device_type or None, limit)


@router.get("/device/{device_type}")
def device_raw(device_type: str, imei: str = "", vehicle: str = "", limit: int = 50):
    coll = tsstore.DEVICE_RAW_COLLECTIONS.get(device_type.lower())
    if not coll:
        return {"ok": False, "error": f"unknown device_type '{device_type}'", "rows": []}
    return _read(coll, imei or None, vehicle or None, None, limit)
