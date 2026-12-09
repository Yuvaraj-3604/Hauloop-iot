"""Device Dashboard + Device Onboarding APIs (new, mock-only — no production calls/data).

Mounted at /iot/fleeta/*. Device inventory = devices fitted on the simulated vehicles
(from fleet.py) + a few spare-pool units + anything registered through Device Onboarding.
Live readings come from the TCP-ingested state (store.state).
"""
import time
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Request

import config
import fleet
from store import state

router = APIRouter(prefix="/iot/fleeta")
IST = timezone(timedelta(hours=5, minutes=30))

DEVICE_TYPES = [
    {"name": "DT-GPS-TELTONIKA", "device_type_key": "gps", "device_type_name": "GPS", "model": "Teltonika FMC650 / FMC125 / FMC920", "profile_code": "FMC", "capabilities": ["GNSS", "4G", "CAN", "RS485", "1-Wire"]},
    {"name": "DT-FUEL-ITALON", "device_type_key": "fuel", "device_type_name": "Fuel", "model": "Italon Fuel Sensor", "profile_code": "LLS", "capabilities": ["RS485", "LLS", "Temperature"]},
    {"name": "DT-TEMP-DS18B20", "device_type_key": "temp", "device_type_name": "Temperature Sensor", "model": "Dallas DS18B20", "profile_code": "1WIRE", "capabilities": ["1-Wire", "-55..125°C"]},
    {"name": "DT-TPMS-RF433", "device_type_key": "tpms", "device_type_name": "TPMS", "model": "TPMS Sensor", "profile_code": "TPMS", "capabilities": ["433 MHz", "Pressure", "Temperature"]},
    {"name": "DT-CAM-JC400", "device_type_key": "cam", "device_type_name": "AI Dash Cam", "model": "Jimi IoT Dashcam JC400", "profile_code": "JT808", "capabilities": ["2 Channel", "ADAS", "DMS", "4G"]},
    {"name": "DT-LOCK-T98", "device_type_key": "lock", "device_type_name": "E-Lock", "model": "T-98 E-Lock", "profile_code": "T98", "capabilities": ["GPRS", "RFID", "Seal", "GPS"]},
    {"name": "DT-CAN-J1939", "device_type_key": "can", "device_type_name": "CAN Adapter", "model": "CAN Adapter (J1939)", "profile_code": "J1939", "capabilities": ["J1939", "250 kbps", "DTC"]},
]
TYPE_BY_NAME = {d["name"]: d for d in DEVICE_TYPES}
VEHICLE_TYPE = {"TN38AX4521": "heavy_truck", "TN09BY7788": "heavy_truck", "TN05AB4567": "heavy_truck", "TN01SG7859": "heavy_truck",
                "KA01MN3344": "light_van", "TN58CZ1209": "heavy_truck", "TN30DE5566": "pickup", "TS08FG9012": "heavy_truck",
                "TN37EF2210": "heavy_truck", "TN22GH6634": "light_van", "KA05JK8812": "pickup", "TN69LM4407": "heavy_truck",
                "TN45NP3390": "light_van", "AP26QR5521": "heavy_truck"}
VEHICLE_LABEL = {"TN38AX4521": "Ashok Leyland 4825 Reefer", "TN09BY7788": "Tata Signa 3518", "TN05AB4567": "Ashok Leyland 4825",
                 "TN01SG7859": "BharatBenz 3528C", "KA01MN3344": "Tata Ace Gold",
                 "TN58CZ1209": "BharatBenz 3528C", "TN30DE5566": "Mahindra Bolero Pickup", "TS08FG9012": "Eicher Pro 6028 Reefer",
                 "TN37EF2210": "Ashok Leyland 3120", "TN22GH6634": "Tata Ultra T.7 Reefer", "KA05JK8812": "Isuzu D-Max",
                 "TN69LM4407": "BharatBenz 2823R", "TN45NP3390": "Eicher Pro 2049", "AP26QR5521": "Tata Prima 4028 Reefer"}

DEVICES = {}      # name -> device record
ALERT_LOG = []    # lifecycle / offline alerts
BULK_UPLOADS = []
_seq = [0]


def _now_iso():
    return datetime.now(IST).isoformat()


def _add(key, imei, vehicle=None, type_name=None, extra=None, created_days_ago=60):
    _seq[0] += 1
    while f"FD-{_seq[0]:04d}" in DEVICES:      # devices loaded from the DB: never reuse an existing name
        _seq[0] += 1
    name = f"FD-{_seq[0]:04d}"
    dt = TYPE_BY_NAME.get(type_name) or next(d for d in DEVICE_TYPES if d["device_type_key"] == key)
    created = datetime.now(IST) - timedelta(days=created_days_ago + _seq[0])
    DEVICES[name] = {
        "name": name, "imei": imei, "device_type_key": key, "device_type": dt["name"], "device_type_name": dt["device_type_name"],
        "vendor": dt["model"].split(" ")[0], "vendor_model": dt["model"], "model": dt["model"], "manufacturer": dt["model"].split(" ")[0],
        "company": config.COMPANY, "vehicle": vehicle, "lifecycle_state": "active", "is_active": 1, "health_status": "Healthy",
        "lifespan_status": "Active", "warranty_expiry_date": (created + timedelta(days=730)).strftime("%Y-%m-%d"),
        "expected_lifespan_months": 60, "end_of_life_date": (created + timedelta(days=1825)).strftime("%Y-%m-%d"),
        "purchase_date": created.strftime("%Y-%m-%d"), "aws_thing_name": imei, "owner": "admin@hauloop.local",
        "creation": created.strftime("%Y-%m-%d %H:%M:%S"), "modified": created.strftime("%Y-%m-%d %H:%M:%S"),
        "notes": "", "gateway_device": None, **(extra or {})}
    return name


def _seed():
    for v in fleet.VEHICLES:
        vn = v["vehicle_number"]
        comp = v.get("company") or config.COMPANY
        gps_name = _add("gps", v["gps"]["imei"], vn, extra={"company": comp, "vendor_model": f"Teltonika {v['gps']['model']}", "model": f"Teltonika {v['gps']['model']}"})
        if v.get("fuel"):
            _add("fuel", f"FUEL-{v['gps']['imei']}", vn, extra={"company": comp, "gateway_device": gps_name, "notes": "Main tank (Tank 1)"})
            if v["fuel"].get("dual_tank"):
                _add("fuel", f"FUEL-{v['gps']['imei']}-T2", vn, extra={"company": comp, "gateway_device": gps_name, "tank": 2, "notes": "Reefer tank 2 (secondary)"})
        if v.get("dallas"):
            _add("temp", v["dallas"]["rom"], vn, extra={"gateway_device": gps_name})
        if v.get("tpms"):
            _add("tpms", f"TPMS-{v['tpms']['receiver_id']}", vn)
        if v.get("dashcam"):
            _add("cam", v["dashcam"]["imei"], vn)
        if v.get("elock"):
            _add("lock", v["elock"]["id"], vn)
        if v.get("can"):
            _add("can", v["can"]["device_id"], vn)
    # Only devices installed on a vehicle are seeded (no spare-pool units), so the
    # Device Dashboard matches the vehicles shown in Fleet Command.

_seed()
# Devices created / edited / deleted in the app are kept in the local DB (store/db.py) — load them over the seed.
from store import db as _db  # noqa: E402
_saved = _db.load_devices()
if _saved is not None:
    DEVICES.clear(); DEVICES.update(_saved)
else:
    _db.save_devices(DEVICES)


def _sync_real_devices():
    """All real devices on one test vehicle: the live T98E lock follows REAL_ELOCK_VEHICLE, and the BLE fuel
    sensor / TPMS sensors read by a real tracker are listed on that tracker's vehicle (gateway = the tracker)."""
    changed = False
    vn = config.REAL_ELOCK_VEHICLE
    if vn:
        locks = [d for d in DEVICES.values() if str(d.get("imei")) == str(config.REAL_ELOCK_ID)]
        for d in locks:
            if d.get("vehicle") != vn:
                d["vehicle"] = vn; changed = True
        if not locks:
            _add("lock", config.REAL_ELOCK_ID, vn, extra={"notes": "T98E live (BLE / SMS)"}); changed = True
    try:
        from devices.teltonika_gps import fuel as _fuel, tpms_ble as _tp
        trackers = {str(d["imei"]): d for d in DEVICES.values() if d.get("device_type_key") == "gps"}
        for imei, c in _fuel.load().items():
            tr = trackers.get(imei)
            mac = (c.get("mac") or "").upper()
            if tr and tr.get("vehicle") and mac and not any(str(d.get("imei")).upper() == mac for d in DEVICES.values()):
                _add("fuel", mac, tr["vehicle"], extra={"gateway_device": tr["name"], "notes": "BLE fuel level sensor (via GPS tracker)"}); changed = True
        for imei, c in _tp.load().items():
            tr = trackers.get(imei)
            for s in c.get("sensors") or []:
                mac = (s.get("mac") or "").upper()
                if tr and tr.get("vehicle") and mac and not any(str(d.get("imei")).upper() == mac for d in DEVICES.values()):
                    _add("tpms", mac, tr["vehicle"], extra={"gateway_device": tr["name"], "notes": f"Tyremate BLE TPMS {s.get('position')} (via GPS tracker)"}); changed = True
        # the vehicle with a real tracker shows only real devices: its mock (simulator) units are unassigned
        mock = fleet.lookup()
        real_vs = {d["vehicle"] for d in DEVICES.values() if d.get("device_type_key") == "gps" and d.get("vehicle")
                   and str(d.get("imei")) not in mock}
        def _is_mock(imei):
            imei = str(imei)
            return imei != str(config.REAL_ELOCK_ID) and (imei in mock or imei.startswith(("FUEL-", "TPMS-")))
        for d in DEVICES.values():
            # old mock locks that no vehicle has any more (TN38's T-98) -> unassigned
            if (d.get("device_type_key") == "lock" and d.get("vehicle") and str(d.get("imei")) != str(config.REAL_ELOCK_ID)
                    and str(d.get("imei")) not in mock):
                d["vehicle"] = None; d["notes"] = (d.get("notes") or "") + " (mock lock removed)"; changed = True
            if d.get("vehicle") in real_vs and _is_mock(d.get("imei")):
                d["vehicle"] = None; d["notes"] = (d.get("notes") or "") + " (mock unit, unassigned: vehicle uses real devices)"; changed = True
    except Exception as e:
        print(f"[fleeta] sync real devices: {e}")
    if changed:
        _db.save_devices(DEVICES)


_sync_real_devices()


def persist():
    _db.save_devices(DEVICES)

KEY_TO_STATE = {"gps": "gps", "fuel": "gps", "temp": "gps", "tpms": "tpms", "cam": "dashcam", "lock": "elock", "can": "can"}


def _snapshot(d):
    vn = d.get("vehicle")
    lv = state.latest.get(vn, {}) if vn else {}
    k = d["device_type_key"]
    if not lv:
        return {}
    if k == "gps":
        return {"latitude": lv.get("latitude"), "longitude": lv.get("longitude"), "speed": lv.get("speed"), "ignition": lv.get("ignition"),
                "satellites": lv.get("satellites"), "gsm_signal": lv.get("gsm_signal"), "battery_level": 100,
                "external_voltage": lv.get("external_voltage"), "battery_voltage": lv.get("battery_voltage"), "total_odometer": lv.get("odometer")}
    if k == "fuel":
        if d.get("tank") == 2:
            return {"reefer_fuel_level_liters": lv.get("reefer_fuel_level_liters"), "reefer_fuel_level_percent": lv.get("reefer_fuel_level_percent"),
                    "reefer_fuel_temp": lv.get("reefer_fuel_temp"), "tank": 2}
        return {"fuel_level_liters": lv.get("fuel_level_liters"), "fuel_level": lv.get("fuel_level_liters"),
                "fuel_level_percent": lv.get("fuel_level_percent"), "fuel_pct": lv.get("fuel_level_percent"), "fuel_temp": lv.get("fuel_temp")}
    if k == "temp":
        return {"temp_c": lv.get("dallas_temperature_c"), "temperature": lv.get("dallas_temperature_c"), "probe_id": d["imei"]}
    if k == "tpms":
        t = [{"sensor_id": x["position"], "position": x["position"], "pressure_psi": x["pressure_psi"], "temperature_c": x["temperature_c"]} for x in lv.get("tpms", [])]
        return {"tpms_data": t, "tire_pressure": t[0]["pressure_psi"] if t else None, "temp_c": t[0]["temperature_c"] if t else None}
    if k == "lock":
        e = lv.get("elock") or {}
        return {"sealed": e.get("seal"), "shackle_closed": e.get("shackle_close"), "battery_level": e.get("battery_level"),
                "locked": e.get("locked"), "latitude": e.get("latitude"), "longitude": e.get("longitude")}
    if k == "cam":
        c = lv.get("cam_gps") or {}
        return {"latitude": c.get("latitude"), "longitude": c.get("longitude"), "speed": c.get("speed"), "recording": c.get("recording"), "ignition": c.get("cam_ignition")}
    if k == "can":
        return {"rpm": lv.get("rpm"), "coolant_temp_c": lv.get("coolant_temp"), "fuel_pct": lv.get("can_fuel_percent"),
                "odometer_km": lv.get("can_odometer"), "engine_hours": lv.get("can_engine_hours"), "dtc_codes": [f"SPN{lv['dtc']['spn']}-FMI{lv['dtc']['fmi']}"] if lv.get("dtc") else []}
    return {}


def _seen(d):
    vn = d.get("vehicle")
    if not vn:
        return None
    t = state.device_seen.get(vn, {}).get(KEY_TO_STATE[d["device_type_key"]])
    return datetime.fromtimestamp(t, IST).isoformat() if t else None


def _full(d):
    vn = d.get("vehicle")
    lv = state.latest.get(vn, {}) if vn else {}
    snap = _snapshot(d)
    hb = _seen(d)
    k = d["device_type_key"]
    proto = "offline" if not hb else ("wired" if k in ("fuel", "temp") else "ble" if k == "tpms" else "gprs")
    return {**d, "vehicle_label": VEHICLE_LABEL.get(vn) if vn else None, "vehicle_reg": vn, "vehicle_type": VEHICLE_TYPE.get(vn),
            "battery_health_percent": snap.get("battery_level") if k in ("gps", "lock") else None,
            "connectivity": {"protocol": proto, "signal_strength": 4 if hb else 0, "last_heartbeat_at": hb,
                             "last_speed_kmh": lv.get("speed") if k == "gps" else None, "last_latitude": lv.get("latitude"),
                             "last_longitude": lv.get("longitude"), "telemetry_snapshot": snap, "config_sync_state": "synced"},
            "config": {"shadow_push_status": "synced", "type_config": {}}}


def _status(d):
    f = _full(d)
    if d["lifecycle_state"] == "faulty":
        return "faulty"
    hb = f["connectivity"]["last_heartbeat_at"]
    return "online" if hb and (time.time() - datetime.fromisoformat(hb).timestamp()) < config.DEVICE_OFFLINE_SEC else "offline"


def _find(name_or_imei):
    if name_or_imei in DEVICES:
        return DEVICES[name_or_imei]
    return next((d for d in DEVICES.values() if d["imei"] == name_or_imei), None)


# ------------------------------------------------------------------ reads
@router.get("/devices")
def all_devices():
    return [_full(d) for d in DEVICES.values()]


@router.get("/summary")
def summary():
    c = {"online": 0, "warning": 0, "offline": 0, "faulty": 0}
    for d in DEVICES.values():
        c[_status(d)] += 1
    return {**c, "total": len(DEVICES), "vehicle_count": len(fleet.VEHICLES)}


@router.get("/vehicles-with-devices")
def vehicles_with_devices():
    out = []
    for v in fleet.VEHICLES:
        vn = v["vehicle_number"]
        devs = [d for d in DEVICES.values() if d.get("vehicle") == vn]
        sts = [_status(d) for d in devs]
        worst = "no_device" if not devs else "offline" if "offline" in sts or "faulty" in sts else "online"
        out.append({"name": vn, "registration_no": vn, "label": VEHICLE_LABEL[vn], "vehicle_type": VEHICLE_TYPE[vn],
                    "worst_status": worst, "device_count": len(devs), "online_count": sts.count("online"),
                    "offline_count": len(devs) - sts.count("online"), "devices": [{"name": d["name"], "imei": d["imei"]} for d in devs],
                    "required_devices": []})
    return out


@router.get("/vehicles")
def vehicles_list():
    return [{"name": v["vehicle_number"], "registration_no": v["vehicle_number"], "label": VEHICLE_LABEL[v["vehicle_number"]],
             "vehicle_type": VEHICLE_TYPE[v["vehicle_number"]]} for v in fleet.VEHICLES]


@router.get("/vehicles/{vehicle}/devices")
def vehicle_devices(vehicle: str):
    return [_full(d) for d in DEVICES.values() if d.get("vehicle") == vehicle]


@router.get("/recent-alerts")
def recent_alerts(limit: int = 5):
    out = list(ALERT_LOG)
    for d in DEVICES.values():
        if d.get("vehicle") and _status(d) == "offline":
            out.append({"name": f"AL-{d['name']}", "device": d["imei"], "type": "offline", "state": "offline", "severity": "offline", "event_at": _now_iso()})
    for e in list(state.events)[:limit]:
        out.append({"name": e["name"], "device": fleet.get_vehicle(e["vehicle_id"])["gps"]["imei"], "type": "alert",
                    "state": e["msg_text"].lower(), "severity": "warning", "event_at": e["timestamp"]})
    out.sort(key=lambda a: a["event_at"], reverse=True)
    return out[:limit]


@router.get("/telemetry-batch")
def telemetry_batch():
    gps, elock = [], []
    for v in fleet.VEHICLES:
        vn = v["vehicle_number"]
        lv = state.latest.get(vn)
        if not lv:
            continue
        seen = state.device_seen.get(vn, {})
        if "gps" in seen:
            m = {"speed": lv.get("speed"), "ignition": lv.get("ignition"), "satellites": lv.get("satellites"), "gsm_signal": lv.get("gsm_signal"),
                 "battery_voltage": lv.get("battery_voltage"), "external_voltage": lv.get("external_voltage"), "total_odometer": lv.get("odometer"),
                 "battery_pct": 100, "fuel_level_liters": lv.get("fuel_level_liters"), "fuel_level_percent": lv.get("fuel_level_percent"),
                 "fuel_temp": lv.get("fuel_temp"), "reefer_fuel_level_liters": lv.get("reefer_fuel_level_liters"),
                 "reefer_fuel_level_percent": lv.get("reefer_fuel_level_percent"), "reefer_fuel_temp": lv.get("reefer_fuel_temp"),
                 "tpms": [{"sensor_id": t["position"], "pressure_psi": t["pressure_psi"], "temperature_c": t["temperature_c"]} for t in lv.get("tpms", [])]}
            if lv.get("dallas_temperature_c") is not None:
                m["dallas_temperature_1"] = lv["dallas_temperature_c"]
                m["dallas_temperature_id_1"] = v.get("dallas", {}).get("rom")
            gps.append({"device_id": v["gps"]["imei"], "time": datetime.fromtimestamp(seen["gps"], IST).isoformat(),
                        "latitude": lv.get("latitude"), "longitude": lv.get("longitude"), "device_model": v["gps"]["model"], "metrics": m})
        if v.get("elock") and lv.get("elock"):
            e = lv["elock"]
            elock.append({"device_id": v["elock"]["id"], "time": datetime.fromtimestamp(seen.get("elock", time.time()), IST).isoformat(),
                          "latitude": e.get("latitude"), "longitude": e.get("longitude"),
                          "metrics": {"sealed": e.get("seal"), "shackleClosed": e.get("shackle_close"), "battery_level": e.get("battery_level")}})
    return {"gps": gps, "elock": elock}


@router.get("/shadow/{imei}")
def shadow(imei: str):
    d = _find(imei)
    if not d:
        return {}
    f = _full(d)
    snap = f["connectivity"]["telemetry_snapshot"]
    lv = state.latest.get(d.get("vehicle"), {}) if d.get("vehicle") else {}
    ts = f["connectivity"]["last_heartbeat_at"]
    ign = lv.get("ignition")
    return {**snap, "timestamp": int(datetime.fromisoformat(ts).timestamp() * 1000) if ts else None,
            "ignition": None if ign is None else ("on" if ign else "off"), "movement": 1 if (lv.get("speed") or 0) > 2 else 0,
            "battery_v": lv.get("battery_voltage"), "external_voltage": lv.get("external_voltage"), "charging": True,
            "gsm_signal": lv.get("gsm_signal"), "satellites": lv.get("satellites"), "speed": lv.get("speed")}


@router.get("/history/{imei}")
def history(imei: str, limit: int = 50, offset: int = 0):
    d = _find(imei)
    if not d or not d.get("vehicle"):
        return {"records": [], "source": "none", "total": 0, "never_seen": True}
    vn = d["vehicle"]
    if d["device_type_key"] == "gps":
        trips = sorted(state.trips.get(vn, []), key=lambda t: t["trip_start"], reverse=True)
        recs = [{"source": "aws_s3_gps_trip", "trip_id": t["trip_id"], "trip_start": t["trip_start"], "trip_end": t["trip_end"],
                 "distance_km": t["total_distance_km"], "avg_speed_kmh": t["avg_speed_kmh"], "max_speed_kmh": t["max_speed_kmh"],
                 "duration_secs": int((datetime.strptime(t["trip_end"], "%Y-%m-%d %H:%M:%S") - datetime.strptime(t["trip_start"], "%Y-%m-%d %H:%M:%S")).total_seconds()),
                 "start_lat": t["start_lat"], "start_lng": t["start_lon"], "end_lat": t["end_lat"], "end_lng": t["end_lon"],
                 "event_label": f"Trip · {t['start_location']} → {t['end_location']}"} for t in trips]
        return {"records": recs[offset:offset + limit], "source": "local", "total": len(recs)}
    if d["device_type_key"] == "lock":
        recs = [{"recorded_at": f"{e['history_date']} {e['history_time']}", "timestamp": f"{e['history_date']} {e['history_time']}",
                 "event_label": e["event_name"], "sealed": e["seal"], "shackle_closed": e["shackle_close"]} for e in state.elock_events.get(vn, [])]
        return {"records": recs[offset:offset + limit], "source": "local", "total": len(recs)}
    pts = list(state.points.get(vn, []))[-limit:][::-1]
    recs = [{"recorded_at": state.fmt(p["ts"]), "timestamp": state.fmt(p["ts"]), "latitude": p["lat"], "longitude": p["lng"],
             "speed_kmh": p["speed"], "speed": p["speed"], "ignition": p["ignition"],
             "event_label": f"Fuel {p['fuel']} L" if d["device_type_key"] == "fuel" and p.get("fuel") is not None
             else f"Temp {p['temp']}°C" if d["device_type_key"] == "temp" and p.get("temp") is not None else "Telemetry"} for p in pts]
    return {"records": recs, "source": "local", "total": len(state.points.get(vn, []))}


COMPANIES_FILE = __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__))), "data", "companies.json")


def _companies():
    import json, os
    if not os.path.exists(COMPANIES_FILE):
        return [config.COMPANY]
    with open(COMPANIES_FILE, encoding="utf-8") as f:
        return json.load(f)


def _save_companies(lst):
    import json, os
    os.makedirs(os.path.dirname(COMPANIES_FILE), exist_ok=True)
    with open(COMPANIES_FILE, "w", encoding="utf-8") as f:
        json.dump(lst, f, indent=2)


@router.get("/options")
def add_device_options():
    return {"companies": [{"name": c, "name_field": c} for c in _companies()], "device_types": DEVICE_TYPES}


@router.get("/companies")
def list_companies():
    rows = []
    for c in _companies():
        rows.append({"name": c, "devices": sum(1 for d in DEVICES.values() if d.get("company") == c)})
    return rows


@router.post("/companies")
async def add_company(request: Request):
    name = str((await request.json()).get("name", "")).strip()
    if not name:
        return _err("Company name is required")
    lst = _companies()
    if name.lower() in (c.lower() for c in lst):
        return _err(f"{name} already exists")
    lst.append(name)
    _save_companies(lst)
    return {"name": name}


@router.delete("/companies/{name}")
def delete_company(name: str):
    if any(d.get("company") == name for d in DEVICES.values()):
        return _err("Company has devices — move or delete them first")
    _save_companies([c for c in _companies() if c != name])
    return {"ok": True}


# ------------------------------------------------------------------ writes
@router.post("/devices")
async def add_device(request: Request):
    b = await request.json()
    imei = str(b.get("imei", "")).strip()
    if not imei:
        return _err("IMEI is required")
    if _find(imei):
        return _err(f"Device with IMEI {imei} already exists")
    key = b.get("device_type_key") or TYPE_BY_NAME.get(b.get("device_type"), {}).get("device_type_key", "gps")
    name = _add(key, imei, b.get("vehicle") or None, b.get("device_type"), created_days_ago=0)
    DEVICES[name]["company"] = b.get("company") or config.COMPANY
    DEVICES[name]["creation"] = datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")
    DEVICES[name]["lifecycle_state"] = "active" if not b.get("skip_provision", True) else "provisioned"
    prov = not b.get("skip_provision", True)
    return {"name": name, "provisioned": prov, "aws_thing": imei if prov else None, "message": f"{imei} registered (mock)."}


def _err(msg):
    from fastapi.responses import JSONResponse
    return JSONResponse({"exception": msg, "message": msg}, status_code=417)


@router.post("/devices/{name}/assign")
async def assign(name: str, request: Request):
    b = await request.json()
    d = _find(name)
    if not d:
        return _err("Device not found")
    d["vehicle"] = b.get("vehicle") or None
    return {"ok": True}


@router.post("/devices/{name}/lifecycle")
async def lifecycle(name: str, request: Request):
    b = await request.json()
    d = _find(name)
    if not d:
        return _err("Device not found")
    old = d["lifecycle_state"]
    d["lifecycle_state"] = b.get("state") or "active"
    d["is_active"] = 0 if d["lifecycle_state"] in ("inactive", "decommissioned") else 1
    ALERT_LOG.append({"name": f"LC-{uuid.uuid4().hex[:6]}", "device": d["imei"], "type": "lifecycle", "state": d["lifecycle_state"],
                      "to_state": d["lifecycle_state"], "severity": d["lifecycle_state"], "event_at": _now_iso(), "from_state": old})
    return {"ok": True}


@router.post("/devices/{name}/deactivate")
def deactivate(name: str):
    d = _find(name)
    if d:
        d.update(lifecycle_state="inactive", is_active=0, vehicle=None)
    return {"ok": True}


@router.post("/devices/{name}/reactivate")
def reactivate(name: str):
    d = _find(name)
    if d:
        d.update(lifecycle_state="active", is_active=1)
    return {"ok": True}


@router.delete("/devices/{name}")
def delete(name: str):
    d = _find(name)
    if d:
        DEVICES.pop(d["name"], None)
    return {"ok": True}


@router.put("/devices/{name}")
async def update(name: str, request: Request):
    d = _find(name)
    if not d:
        return _err("Device not found")
    d.update({k: v for k, v in (await request.json()).items() if k in ("device_type", "device_type_key", "notes", "vehicle")})
    return d


@router.post("/devices/{name}/provision")
def provision(name: str):
    d = _find(name)
    if d:
        d["aws_thing_name"] = d["imei"]
    return {"provisioned": True, "aws_thing": d["imei"] if d else None}


@router.post("/devices/{name}/health-check")
def health_check(name: str):
    d = _find(name)
    st = _status(d) if d else "offline"
    return {"health_status": "Healthy" if st == "online" else "Warning", "diagnostic_summary": f"Mock diagnostics · device {st}"}


@router.post("/command")
async def command(request: Request):
    b = await request.json()
    d = _find(b.get("imei", ""))
    online = d is not None and _status(d) == "online"
    return {"ok": True, "queued": not online, "command": b.get("command"), "imei": b.get("imei"), "message": "Mock command accepted (not sent to hardware)"}


@router.post("/upload")
async def upload(request: Request):
    # Raw body is enough for the mock (no python-multipart dependency needed).
    data = await request.body()
    return {"file_url": f"/mock/uploads/{uuid.uuid4().hex[:8]}.xlsx", "size": len(data)}


@router.post("/bulk-upload")
async def bulk_upload(request: Request):
    b = await request.json()
    name = f"BU-{datetime.now(IST).strftime('%Y%m%d')}-{len(BULK_UPLOADS) + 1:03d}"
    BULK_UPLOADS.insert(0, {"id": name, "name": name, "status": "Completed", "file_url": b.get("file_url"), "creation": _now_iso(),
                            "total_rows": 0, "success_rows": 0, "failed_rows": 0})
    return {"name": name}


@router.get("/bulk-upload")
def bulk_history():
    return BULK_UPLOADS


@router.get("/vehicles/{vehicle}/tire-positions")
def tire_positions(vehicle: str):
    v = fleet.get_vehicle(vehicle) or {}
    return {"positions": [{"position_code": t, "label": t, "tire": f"TYRE-{vehicle}-{t}"} for t in v.get("tpms", {}).get("tyres", ["FL", "FR", "RL", "RR"])]}
