"""
Vehicle odometer that starts at 0 in OUR app, without touching the tracker's own counter
(the tracker's Total Odometer, IO 16, is also used by the production AWS feed, so it is never reset).

    shown odometer (km) = tracker total odometer - baseline taken when "Reset to 0" was pressed
    odometer_total (km) = the tracker's own value, kept for reference

Baselines: backend/data/odometer_baseline.json   {imei: {"base_m": 1224000, "at": "..."}}
"""
import json
import os
import time

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "odometer_baseline.json")
_cache = {"t": 0, "data": {}}


def _load():
    if time.time() - _cache["t"] > 5:
        try:
            _cache["data"] = json.load(open(FILE))
        except (OSError, ValueError):
            _cache["data"] = {}
        _cache["t"] = time.time()
    return _cache["data"]


def reset(imei, total_m):
    d = dict(_load())
    d[str(imei)] = {"base_m": int(total_m), "at": time.strftime("%Y-%m-%d %H:%M:%S")}
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    json.dump(d, open(FILE, "w"), indent=2)
    _cache["t"] = 0
    return d[str(imei)]


def baseline(imei):
    return _load().get(str(imei))


def adjust(n: dict):
    """n = normalized record (has imei, odometer km, io_raw). Rewrites n['odometer'] in place."""
    io = n.get("io_raw") or {}
    total_m = io.get(16, io.get("16"))
    if total_m is None:
        return n
    n["odometer_total"] = round(total_m / 1000, 1)
    b = baseline(n.get("imei"))
    if b:
        n["odometer"] = round(max(0, total_m - b["base_m"]) / 1000, 1)
        n["odometer_since"] = b["at"]
    return n
