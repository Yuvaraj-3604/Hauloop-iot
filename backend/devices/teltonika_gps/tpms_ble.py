"""
Tyremate BLE TPMS sensors read by the GPS tracker (FMC920 Bluetooth, Advanced mode) -> tyre pressure in our app.

Tyremate broadcasts 8 bytes of manufacturer data (EIR 0xFF) mfr[0..7]:
  mfr[0]    header: 0xA0 = pressure + temperature, 0xA5 = pressure + battery
  mfr[1:5]  sensor id
  mfr[5:7]  pressure, big endian, absolute kPa  -> psi = kPa / 6.895 - 15
  mfr[7]    0xA0: temperature = mfr[7] - 52 (C)   0xA5: battery = (mfr[7] + 150) / 100 (V)

The tracker saves three of those bytes into BLE Custom IOs of the sensor slot (one row each in the
Advanced table): pressure (2 bytes), mfr[7] (1 byte), header mfr[0] (1 byte). We decode them here.
Temperature and battery come in different packets, so the last value of each is kept.

Settings per tracker IMEI: backend/data/tpms_ble.json
  {"<imei>": {"low_psi": 90, "high_psi": 130,
              "sensors": [{"position": "FL", "mac": "C00000000169", "io_pressure": 332, "io_value": 467, "io_header": 468}]}}
"""
import json
import os
import time
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "tpms_ble.json")
KPA_PER_PSI = 6.895
POSITIONS = ["FL", "FR", "RL", "RR", "RL1", "RR1", "RL2", "RR2", "RLI", "RRI", "SP"]
# BLE Custom IO ids per tracker sensor slot (Teltonika): Custom1, Custom2, Custom3
SLOT_IOS = {1: (331, 463, 464), 2: (332, 467, 468), 3: (333, 471, 472), 4: (334, 475, 476)}
_cache = {"t": 0, "d": {}}
_last = {}            # (imei, mac) -> {"temperature_c":, "battery_v":, "t":}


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


def set_cfg(imei, cfg):
    d = dict(load())
    sensors = []
    for s in [x for x in (cfg.get("sensors") or []) if (x.get("mac") or "").strip()]:
        slot = int(s.get("slot") or 2)
        p, v, h = SLOT_IOS.get(slot, SLOT_IOS[2])
        sensors.append({"position": s.get("position") or "FL", "mac": (s.get("mac") or "").replace(":", "").upper(), "slot": slot,
                        "io_pressure": int(s.get("io_pressure") or p), "io_value": int(s.get("io_value") or v),
                        "io_header": int(s.get("io_header") or h)})
    d[str(imei)] = {"low_psi": float(cfg.get("low_psi") or 90), "high_psi": float(cfg.get("high_psi") or 130), "sensors": sensors}
    save(d)
    return d[str(imei)]


def _num(x):
    """Tracker JSON gives BLE Custom bytes as a number or as a hex string ("6500")."""
    if isinstance(x, (int, float)):
        return int(x)
    if isinstance(x, str) and x.strip():
        try:
            return int(x.strip().removeprefix("0x"), 16)
        except ValueError:
            return None
    return None


def _kpa(raw):
    """Pressure word. The tracker's endianness setting can hand us the two bytes swapped:
    a real tyre reads 80..1500 kPa absolute, so a value outside that is byte-swapped back."""
    if raw is None or raw <= 0:
        return None
    if raw > 2000:
        sw = ((raw & 0xFF) << 8) | (raw >> 8)
        if 0 < sw <= 2000:
            return sw
    return raw


def decode(press_raw, value_raw, header):
    """One sensor's three IO values -> dict (None fields when not sent)."""
    out = {"pressure_kpa": None, "pressure_psi": None, "temperature_c": None, "battery_v": None}
    press_raw, value_raw, header = _kpa(_num(press_raw)), _num(value_raw), _num(header)
    if isinstance(press_raw, (int, float)) and press_raw > 0:
        out["pressure_kpa"] = int(press_raw)
        out["pressure_psi"] = round(max(0.0, press_raw / KPA_PER_PSI - 15), 1)
    if isinstance(value_raw, (int, float)) and isinstance(header, (int, float)):
        if int(header) == 0xA0:
            out["temperature_c"] = int(value_raw) - 52
        elif int(header) == 0xA5:
            out["battery_v"] = round((int(value_raw) + 150) / 100, 2)
    return out


def _io(io, k):
    return io.get(int(k), io.get(str(k)))


def apply(n: dict):
    """n = normalized tracker record. Adds n["tpms"] (same shape as the TPMS receiver) when sensors are set up."""
    c = get(n.get("imei"))
    if not c or not c.get("sensors"):
        return n
    io = n.get("io_raw") or {}
    tyres, now = [], time.time()
    for s in c["sensors"]:
        if not s.get("mac"):
            continue                       # empty row in the app
        p = _io(io, s["io_pressure"])
        if p is None:
            continue
        d = decode(p, _io(io, s["io_value"]), _io(io, s["io_header"]))
        key = (str(n.get("imei")), s["mac"])
        last = _last.setdefault(key, {})
        for k in ("temperature_c", "battery_v"):
            if d[k] is not None:
                last[k] = d[k]
        stale = d["pressure_psi"] is None
        if not stale:
            last.update(pressure_kpa=d["pressure_kpa"], pressure_psi=d["pressure_psi"], t=now)
        elif last.get("pressure_psi") is not None:          # sensor not heard now: show its last reading + when
            d["pressure_kpa"], d["pressure_psi"] = last["pressure_kpa"], last["pressure_psi"]
        bv = last.get("battery_v")
        lo, hi = c.get("low_psi", 90), c.get("high_psi", 130)
        psi = d["pressure_psi"]
        seen = last.get("t")
        tyres.append({"position": s["position"], "sensor_id": s["mac"], "pressure_kpa": d["pressure_kpa"], "pressure_psi": psi,
                      "temperature_c": last.get("temperature_c"), "battery_v": bv,
                      "battery": None if bv is None else int(max(0, min(100, (bv - 2.6) / (3.0 - 2.6) * 100))),
                      "signal_lost": stale, "stale": stale and psi is not None,
                      "last_seen": datetime.fromtimestamp(seen, IST).strftime("%Y-%m-%d %H:%M:%S") if seen else None,
                      "low_pressure": psi is not None and psi < lo,
                      "high_pressure": psi is not None and psi > hi, "leak": False, "low_battery": bv is not None and bv < 2.7,
                      "raw": {"pressure": p, "value": _io(io, s["io_value"]), "header": _io(io, s["io_header"])}})
    if tyres:
        n["tpms"] = tyres
        n["tpms_source"] = "BLE TPMS via tracker"
    return n
