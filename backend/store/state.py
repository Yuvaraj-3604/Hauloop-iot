"""Live state + history store.

Everything decoded by the TCP servers lands here through ingest(). The FastAPI
layer only reads from here. If MONGO_URL is set, every raw packet and normalized
record is also written to MongoDB (collections from story 4494).
"""
import json
import threading
import time
import uuid
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone

import config
import fleet
from store.geo import haversine_km, reverse_geocode, reverse_geocode_live
from store import db

IST = timezone(timedelta(hours=5, minutes=30))
_lock = threading.RLock()


def now_ist():
    return datetime.now(IST)


def fmt(dt):
    return dt.astimezone(IST).strftime("%Y-%m-%d %H:%M:%S")


# ------------------------------------------------------------------ Mongo (optional)
class _Mongo:
    def __init__(self):
        self.db = None
        if config.MONGO_URL:
            try:
                from pymongo import MongoClient
                self.db = MongoClient(config.MONGO_URL, serverSelectionTimeoutMS=3000)[config.MONGO_DB]
                self.db.command("ping")
                self.db.device_master.create_index("imei", unique=True)
                for row in fleet.device_master_rows():
                    self.db.device_master.update_one({"imei": row["imei"]}, {"$set": row}, upsert=True)
                    self.db.device_vehicle_mapping.update_one({"imei": row["imei"]}, {"$set": {"imei": row["imei"], "vehicle": row["vehicle"], "device_category": row["device_category"]}}, upsert=True)
                print(f"[mongo] connected -> {config.MONGO_DB}")
            except Exception as e:  # keep running in-memory
                print(f"[mongo] disabled ({e})")
                self.db = None

    def insert(self, coll, doc):
        if self.db is None:
            return
        try:
            self.db[coll].insert_one(dict(doc))
        except Exception as e:
            print(f"[mongo] insert {coll} failed: {e}")


mongo = _Mongo()

COLLECTION_BY_TYPE = {"gps": "gps_data", "fuel": "fuel_sensor_data", "tpms": "tpms_sensor_data", "temperature": "temperature_data",
                      "can": "can_bus_data", "elock": "elock_events", "dashcam": "dashcam_events"}

# ------------------------------------------------------------------ in-memory state
latest = defaultdict(dict)                 # vehicle -> merged latest normalized fields
device_seen = defaultdict(dict)            # vehicle -> device_type -> epoch seconds
points = defaultdict(lambda: deque(maxlen=60000))   # vehicle -> gps points
trips = defaultdict(list)                  # vehicle -> completed trips
open_trip = {}                             # vehicle -> current trip accumulator
events = deque(maxlen=2000)                # fleet-wide alert feed (fleet.events)
vehicle_events = defaultdict(lambda: deque(maxlen=300))
elock_events = defaultdict(lambda: deque(maxlen=200))
elock_alarms = defaultdict(lambda: deque(maxlen=100))
cam_alerts = defaultdict(lambda: deque(maxlen=100))
raw_log = defaultdict(lambda: deque(maxlen=50))     # vehicle -> raw packets (debug)
manifests = []
listeners = []                              # callbacks(event) e.g. bridge, websocket
_last_alert = {}


def log_raw(vehicle, device_type, port, raw_hex, remote="", real=False):
    doc = {"vehicle": vehicle, "device_type": device_type, "port": port, "raw_hex": raw_hex, "remote": remote,
           "received_at": fmt(now_ist())}
    with _lock:
        raw_log[vehicle].appendleft(doc)
    mongo.insert("gps_raw_data", doc)
    if real or not str(remote).startswith(("127.0.0.1", "::1")) or config.STORE_SIMULATOR_DATA:
        db.insert("raw_packets", doc, vehicle=vehicle, source="device")


real_seen = {}   # (vehicle, device_type) -> until when the REAL device wins over the simulator
real_latest = defaultdict(dict)   # vehicle -> latest data from REAL sources only (TCP / SMS / pasted), never simulator
_rv = {"t": 0.0, "set": set()}


def real_assigned_reset():
    _rv["t"] = 0.0


def real_assigned():
    """(vehicle, device_type) pairs that have a REAL device on Device Onboarding.
    The simulator never writes to these - the vehicle shows only what the real device sent."""
    if time.time() - _rv["t"] > 10:
        try:
            from api import fleeta
            mock = fleet.lookup()
            k2s = getattr(fleeta, "KEY_TO_STATE", {})
            _rv["set"] = {(d.get("vehicle"), k2s.get(d.get("device_type_key"), d.get("device_type_key"))) for d in fleeta.DEVICES.values()
                          if d.get("vehicle") and d.get("imei") and str(d.get("imei")) not in mock}
            try:                                  # a tracker with a BLE fuel sensor: the fuel simulator stops for that vehicle
                from devices.teltonika_gps import fuel as _fuel
                cfg = _fuel.load()
                _rv["set"] |= {(d.get("vehicle"), "fuel") for d in fleeta.DEVICES.values()
                               if d.get("vehicle") and str(d.get("imei")) in cfg}
            except Exception:
                pass
            try:                                  # a tracker with BLE TPMS sensors: the TPMS simulator stops for that vehicle
                from devices.teltonika_gps import tpms_ble as _tp
                tcfg = _tp.load()
                _rv["set"] |= {(d.get("vehicle"), "tpms") for d in fleeta.DEVICES.values()
                               if d.get("vehicle") and (tcfg.get(str(d.get("imei"))) or {}).get("sensors")}
            except Exception:
                pass
        except Exception as e:
            print(f"[state] real_assigned: {e}")
        _rv["t"] = time.time()
    return _rv["set"]


def ingest(vehicle, device_type, data: dict, ts: datetime = None, source="simulator"):
    """Single entry point for every decoded record."""
    ts = ts or now_ist()
    prev_ign = None
    is_stale_gps = False
    force_alert = bool(data.pop("force_alert", False))
    # A real device on this vehicle wins: ignore the simulator for that device type while real data is fresh (5 min)
    if source != "simulator":
        # SMS positions come rarely, so they hold the vehicle for 24 h; live TCP devices for 5 min
        real_seen[(vehicle, device_type)] = time.time() + (86400 if source == "sms" else 300)
    elif time.time() < real_seen.get((vehicle, device_type), 0) or (vehicle, device_type) in real_assigned():
        return None
    with _lock:
        if source != "simulator" and device_type == "gps":      # GPS tracker card only (camera etc. have their own data)
            rl = real_latest[vehicle]
            prev_ign = rl.get("ignition")
            prev_ts = rl.get("_last_ts")
            if prev_ts is not None and ts < prev_ts and not force_alert:
                is_stale_gps = True
            if not is_stale_gps:
                if source == "device" and device_type == "gps":
                    # a full record from the tracker: drop values that came only from older SMS replies
                    for k in ("location_source", "digital_input_1"):
                        if k not in data:
                            rl.pop(k, None)
                    data.setdefault("location_source", "GPS tracker (TCP)")
                rl.update({k: v for k, v in data.items() if v is not None})
                rl["last_updated"] = fmt(ts); rl["source"] = source; rl["_last_ts"] = ts
        lv = latest[vehicle]
        lv.update({k: v for k, v in data.items() if v is not None})
        if data.get("fuel_source"):          # real BLE fuel sensor: never keep old/simulated level or temperature
            for k in ("fuel_level_percent", "fuel_level_liters", "fuel_temp", "fuel_sensor_battery"):
                if data.get(k) is None:
                    lv.pop(k, None)
                    if vehicle in real_latest:
                        real_latest[vehicle].pop(k, None)
        device_seen[vehicle][device_type] = time.time()
        device_src[vehicle][device_type] = source
        lv["last_updated"] = fmt(ts)
        if device_type == "gps":
            lv["area"] = (reverse_geocode_live if source != "simulator" else reverse_geocode)(lv.get("latitude"), lv.get("longitude"))
            import config as _cfg
            from devices.elock_t98e import live as _live
            _loc = _live.REAL_LOC
            if vehicle == _cfg.REAL_ELOCK_VEHICLE and _loc.get("address") and lv.get("latitude") == _loc.get("latitude"):
                lv["area"] = _loc["address"]          # real-lock vehicle: exact address
            _track_point(vehicle, ts, lv)
        evt = {"vehicle_id": vehicle, "device_type": device_type, "ts": fmt(ts), "data": data, "source": source}
    mongo.insert(COLLECTION_BY_TYPE.get(device_type, "device_data"), {**evt, "data": json.loads(json.dumps(data, default=str))})
    if source != "simulator" or config.STORE_SIMULATOR_DATA:      # real devices -> permanent storage
        db.insert(COLLECTION_BY_TYPE.get(device_type, "device_data"), evt, vehicle=vehicle, source=source, ts=fmt(ts))
    # Ignition alert (pop-up + sound + notification): on every change from the real tracker,
    # and on every SMS/command reply (the user asked for the reading, so always show it)
    if source != "simulator" and device_type == "gps" and not is_stale_gps and data.get("ignition") is not None:
        ign = int(data["ignition"])
        turned_on = ign == 1 and (prev_ign is None or int(prev_ign) == 0)
        turned_off = ign == 0 and prev_ign is not None and int(prev_ign) == 1
        if force_alert or turned_on or turned_off:
            try:
                from devices.elock_t98e.live import push_alarm
                via = {"sms": "SMS reply", "pasted": "pasted payload"}.get(source, "TCP")
                push_alarm(vehicle, "ignition_on" if ign else "ignition_off", f"Ignition {'ON' if ign else 'OFF'}",
                           severity="warning" if ign else "info", device_label=f"GPS tracker · {via}",
                           device_id=data.get("imei"))
            except Exception as e:
                print(f"[state] ignition alarm: {e}")
    from alerts.engine import evaluate
    evaluate(vehicle, device_type, data, ts)
    for cb in listeners:
        try:
            cb(evt)
        except Exception as e:
            print(f"[listener] {e}")


IGNITION_OFF_INTERVAL_SEC = 600  # 10 minutes ignition OFF closes a trip and updates trip history


def _trip_event(title, ts, area, badge=None, color="blue"):
    return {
        "title": title,
        "badge": badge,
        "ts": fmt(ts) if hasattr(ts, "strftime") else str(ts),
        "location": area or "En Route",
        "color": color,
    }


def _close_open_trip(vehicle, t):
    completed = build_trip(vehicle, t["pts"], trip_id=t.get("trip_id"), events=t.get("events"))
    trips[vehicle].append(completed)
    mongo.insert("trips", completed)
    del open_trip[vehicle]


def _track_point(vehicle, ts, lv):
    area = lv.get("area") or reverse_geocode(lv["latitude"], lv["longitude"])
    p = {
        "ts": ts, "lat": lv["latitude"], "lng": lv["longitude"],
        "speed": lv.get("speed", 0), "heading": lv.get("heading"),
        "ignition": lv.get("ignition", 0),
        "fuel": lv.get("fuel_level_liters"), "temp": lv.get("dallas_temperature_c"),
        "battery_v": lv.get("battery_voltage"), "area": area,
    }
    points[vehicle].append(p)
    t = open_trip.get(vehicle)
    ign = bool(p["ignition"])
    spd = float(p.get("speed") or 0)
    if t and t.get("pts"):
        last_p = t["pts"][-1]
        if spd <= 3 and haversine_km(last_p["lat"], last_p["lng"], p["lat"], p["lng"]) < 0.05:
            p["lat"], p["lng"], p["speed"] = last_p["lat"], last_p["lng"], 0
            p["area"] = last_p.get("area") or p["area"]
    if ign:
        if t is not None and t.get("off_since") is not None:
            if (ts - t["off_since"]).total_seconds() >= IGNITION_OFF_INTERVAL_SEC:
                _close_open_trip(vehicle, t)
                t = None
        if t is None:
            tid = f"TRIP-{vehicle}-{ts.strftime('%Y%m%d%H%M%S')}"
            p["trip_id"] = tid
            open_trip[vehicle] = {
                "trip_id": tid,
                "start": p,
                "pts": [p],
                "off_since": None,
                "last_moving": spd > 2,
                "events": [_trip_event("Trip Started", ts, area, color="green")],
            }
        else:
            p["trip_id"] = t.get("trip_id")
            t["off_since"] = None
            t["pts"].append(p)
            moving = spd > 2
            if moving != t.get("last_moving"):
                t["last_moving"] = moving
                ev = _trip_event("In Motion" if moving else "Ignition ON (Idle)", ts, area, badge=f"{round(spd)} km/h", color="blue" if moving else "amber")
                t.setdefault("events", []).append(ev)
                if len(t["events"]) > 25:
                    t["events"] = [t["events"][0]] + t["events"][-24:]
    elif t is not None:
        p["trip_id"] = t.get("trip_id")
        t["pts"].append(p)
        if t.get("off_since") is None:
            t["off_since"] = ts
            t.setdefault("events", []).append(_trip_event("Ignition OFF", ts, area, badge="0 km/h", color="amber"))
        elif (ts - t["off_since"]).total_seconds() >= IGNITION_OFF_INTERVAL_SEC:
            _close_open_trip(vehicle, t)


def build_trip(vehicle, pts, trip_id=None, events=None):
    dist = sum(haversine_km(a["lat"], a["lng"], b["lat"], b["lng"]) for a, b in zip(pts, pts[1:]))
    s, e = pts[0], pts[-1]
    dur = (e["ts"] - s["ts"]).total_seconds()
    moving = [p["speed"] for p in pts if p["speed"] > 2]
    fuel = (s["fuel"] - e["fuel"]) if (s.get("fuel") is not None and e.get("fuel") is not None) else None
    h, m = int(dur // 3600), int(dur % 3600 // 60)
    tid = trip_id or f"TRIP-{vehicle}-{s['ts'].strftime('%Y%m%d%H%M%S')}"
    s_loc = s.get("area") or reverse_geocode(s["lat"], s["lng"])
    e_loc = e.get("area") or reverse_geocode(e["lat"], e["lng"])
    avg_spd = round(sum(moving) / len(moving), 1) if moving else 0
    max_spd = max([p["speed"] for p in pts] or [0])
    trip_events = list(events or [])
    if not trip_events:
        trip_events.append(_trip_event("Trip Started", s["ts"], s_loc, color="green"))
    trip_events.append(_trip_event("Trip Completed", e["ts"], e_loc, badge=f"{round(dist, 1)} km", color="green"))
    return {"name": tid, "trip_id": tid, "vehicle": vehicle, "imei": fleet.get_vehicle(vehicle)["gps"]["imei"],
            "trip_start": fmt(s["ts"]), "trip_end": fmt(e["ts"]), "trip_duration": f"{h}h {m}m" if h else f"{m}m",
            "total_distance_km": round(dist, 2), "distance_km": round(dist, 2), "distance": round(dist, 2),
            "max_speed_kmh": max_spd, "max_speed": max_spd,
            "avg_speed_kmh": avg_spd, "average_speed": avg_spd,
            "start_location": s_loc, "end_location": e_loc,
            "start_lat": s["lat"], "start_lon": s["lng"], "end_lat": e["lat"], "end_lon": e["lng"],
            "fuel_consumed_liters": round(fuel, 2) if fuel is not None and fuel >= 0 else None,
            "temperature_start_c": s.get("temp"), "temperature_end_c": e.get("temp"), "status": "Completed",
            "events": trip_events,
            "points": [
                {
                    "ts": fmt(pt["ts"]) if hasattr(pt["ts"], "strftime") else str(pt["ts"])[:19],
                    "lat": pt["lat"], "lng": pt["lng"],
                    "speed": pt.get("speed", 0), "heading": pt.get("heading"),
                    "ignition": pt.get("ignition", 0), "fuel": pt.get("fuel"),
                    "battery_v": pt.get("battery_v"), "area": pt.get("area"),
                    "trip_id": tid,
                }
                for pt in pts
            ],
            "coordinates": [[round(p["lat"], 6), round(p["lng"], 6)] for p in pts]}


def add_alert(vehicle, alert_type, message, severity="warning", ts=None, lat=None, lng=None, debounce_sec=300, extra=None):
    """Push an alert into the fleet feed + vehicle events. severity: critical | warning | info"""
    ts = ts or now_ist()
    key = (vehicle, alert_type)
    if debounce_sec and time.time() - _last_alert.get(key, 0) < debounce_sec:
        return None
    _last_alert[key] = time.time()
    v = fleet.get_vehicle(vehicle)
    lv = latest.get(vehicle, {})
    lat = lat if lat is not None else lv.get("latitude")
    lng = lng if lng is not None else lv.get("longitude")
    name = f"EVT-{uuid.uuid4().hex[:10]}"
    area = reverse_geocode(lat, lng)
    feed = {"name": name, "msgid": name, "vehicle_id": vehicle, "objectno": vehicle, "imei": v["gps"]["imei"],
            "msg_text": message, "message": message, "event_type": alert_type, "type": severity, "category": "alarm" if severity == "critical" else severity,
            "timestamp": ts.astimezone(IST).isoformat(), "msg_time": ts.astimezone(IST).isoformat(), "pos_text": area,
            "driver_name": v["driver"][1], "source": "HAULOOP_IOT", "latitude": lat, "longitude": lng, **(extra or {})}
    vevt = {"name": name, "vehicle": vehicle, "imei": v["gps"]["imei"], "history_date": ts.strftime("%Y-%m-%d"),
            "history_time": ts.strftime("%H:%M:%S"), "event_name": message, "event_type": alert_type,
            "event_description": area, "address": area, "latitude": lat, "longitude": lng}
    with _lock:
        events.appendleft(feed)
        vehicle_events[vehicle].appendleft(vevt)
    mongo.insert("alerts", feed)
    db.insert("alerts", feed, vehicle=vehicle, ts=fmt(ts))
    return feed


device_src = defaultdict(dict)   # vehicle -> device_type -> last source ("device" TCP / "sms" / "pasted" / "simulator")


def _online_window(vehicle, d):
    # A real tracker that we only reach by SMS (no TCP yet) reports rarely: treat it online for 30 min after its last reply
    if device_src.get(vehicle, {}).get(d) in ("sms", "pasted"):
        return config.REAL_SMS_ONLINE_SEC
    return config.DEVICE_OFFLINE_SEC


def device_health(vehicle):
    now = time.time()
    out = {d: {"last_seen_sec": round(now - t), "online": now - t < _online_window(vehicle, d),
               "via": device_src.get(vehicle, {}).get(d)}
           for d, t in device_seen.get(vehicle, {}).items()}
    if (vehicle, "gps") in real_assigned():
        try:
            from ingest.server import TELTONIKA_CONN
            if any(c["vehicle"] == vehicle for c in TELTONIKA_CONN.values()):     # connected over TCP right now
                out.setdefault("gps", {"last_seen_sec": 0, "via": "device"})["online"] = True
        except Exception:
            pass
    return out
