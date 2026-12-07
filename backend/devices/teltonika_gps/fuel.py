"""
BLE fuel level sensor read by the GPS tracker (FMC920 Bluetooth) -> fuel level in our app.

The tracker puts the sensor value in an IO element (270 "BLE Fuel Level #1" for supported sensors, or a
BLE Custom IO 331 / 463-466 when the tracker reads the sensor's broadcast in Advanced mode).
We turn that raw value into % and litres with a 2-point calibration (empty / full) and the tank size.

Settings per tracker IMEI: backend/data/fuel_sensor.json
  {"<imei>": {"io": 270, "mac": "CA2A487E1CCB", "empty_raw": 0, "full_raw": 4095, "tank_l": 200}}
Teltonika BLE error values (3000 sensor disconnected, 65535/32767 no data) are shown as "no sensor data".
"""
import json
import os
import time

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "fuel_sensor.json")
ERRORS = {3000: "sensor disconnected", 3001: "sensor not found", 65535: "no data", 32767: "no data", 2147483647: "no data"}
_cache = {"t": 0, "d": {}}


def load():
    if time.time() - _cache["t"] > 3:
        try:
            _cache["d"] = json.load(open(FILE))
        except (OSError, ValueError):
            _cache["d"] = {}
        _cache["t"] = time.time()
    return _cache["d"]


def save(d):
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    json.dump(d, open(FILE, "w"), indent=2)
    _cache["t"] = 0


def get(imei):
    return load().get(str(imei))


def set_cfg(imei, **kw):
    d = dict(load())
    c = d.get(str(imei), {"io": 270, "mac": "", "empty_raw": None, "full_raw": None, "tank_l": None})
    c.update({k: v for k, v in kw.items() if k in ("io", "mac", "empty_raw", "full_raw", "tank_l")})
    d[str(imei)] = c
    save(d)
    return c


TEMP_IO = 25                      # BLE Temperature #1 (tracker row: EIR 77, offset 12, size 1, Save, Temperature, multiplier 100)
BATT_IO = 29                      # BLE Battery #1 (%) - tracker row: EIR 77, offset 11, size 1, Save, Battery
TEMP_BAD = {32767, 32768, 3000, 3001, -32768, 65535}
CLEAR_KEYS = ("fuel_level_percent", "fuel_level_liters", "fuel_temp")   # dropped from the live view when not sent


def apply(n: dict):
    """n = normalized tracker record (imei, io_raw). Adds fuel_* fields when this tracker has a fuel sensor configured."""
    c = get(n.get("imei"))
    if not c:
        return n
    io = n.get("io_raw") or {}
    raw = io.get(int(c["io"]), io.get(str(c["io"])))
    if raw is None:
        return n
    n["fuel_raw"] = raw
    n["fuel_source"] = f"BLE sensor via tracker (IO {c['io']})"
    t = io.get(TEMP_IO, io.get(str(TEMP_IO)))
    if isinstance(t, (int, float)) and t not in TEMP_BAD and abs(t) <= 12500:
        n["fuel_temp"] = round(t / 100.0, 1)
    b = io.get(BATT_IO, io.get(str(BATT_IO)))
    if isinstance(b, (int, float)) and 0 < b <= 100:
        n["fuel_sensor_battery"] = int(b)
    e, f = c.get("empty_raw"), c.get("full_raw")
    # Teltonika error codes only apply to its own fuel IOs (270..); on a Custom IO 3000 is a real level
    if int(c["io"]) in (270, 273, 276, 279) and raw in ERRORS:
        n["fuel_status"] = ERRORS[raw]
        return n
    if raw in (65535, 2147483647) or (raw == 0 and (e or 0) > 0):
        n["fuel_status"] = "no sensor data (sensor off / out of range)"
        return n
    n["fuel_status"] = "ok"
    if e is not None and f is not None and f != e:
        pct = max(0.0, min(100.0, (raw - e) * 100.0 / (f - e)))
        n["fuel_level_percent"] = round(pct, 1)
        if c.get("tank_l"):
            n["fuel_level_liters"] = round(pct * float(c["tank_l"]) / 100.0, 1)
    else:
        n["fuel_status"] = "needs calibration (set empty and full)"
    return n
