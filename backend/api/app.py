"""FastAPI layer.

/api/method/<frappe.method.path>  -> same URLs + response shapes the production Fleet Command
                                      screen already calls, so FleetOperations.vue runs unchanged.
/iot/...                          -> device platform APIs from story 4495 (registration, latest,
                                      history, health, raw packets, alerts, downlink commands).
"""
import asyncio
from collections import deque
import json
import os
import subprocess
from datetime import datetime, timedelta

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse

import config
import fleet
from store import state
from store import db
from store.geo import haversine_km, reverse_geocode

app = FastAPI(title="Hauloop IoT TCP Platform", version="1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.middleware("http")
async def _persist_device_changes(request, call_next):
    resp = await call_next(request)
    if request.method in ("POST", "PUT", "DELETE") and request.url.path.startswith("/iot/fleeta/") and resp.status_code < 400:
        from api import fleeta as _f
        _f.persist()
    return resp


from api.fleeta import router as fleeta_router  # noqa: E402
app.include_router(fleeta_router)
from api.dashboards import router as dash_router  # noqa: E402
app.include_router(dash_router)
from api.auth import router as auth_router  # noqa: E402
app.include_router(auth_router)
from devices.elock_t98e.sms import router as sms_router  # noqa: E402
app.include_router(sms_router)


# ---- real devices (each device has its own folder under backend/devices/)
from devices.generic_capture.api import router as capture_router  # noqa: E402
app.include_router(capture_router)
from devices.elock_t98e.live import router as elock_router, REAL_LOC, REAL_LOCK_ASSET  # noqa: E402,F401
app.include_router(elock_router)
from devices.teltonika_gps.sms import router as teltonika_sms_router  # noqa: E402
app.include_router(teltonika_sms_router)
from devices.gsm_modem.api import router as modem_router  # noqa: E402
app.include_router(modem_router)
from devices.jimi_dashcam.cloud_api import router as jimi_router  # noqa: E402
app.include_router(jimi_router)
from api.store_api import router as store_router  # noqa: E402
app.include_router(store_router)
from api.vehicles import router as vehicles_router  # noqa: E402
app.include_router(vehicles_router)


@app.get("/iot/storage")
def storage_summary():
    """What is saved in the local DB (backend/data/hauloop_iot.db)."""
    return db.counts()


@app.get("/iot/storage/{collection}")
def storage_rows(collection: str, vehicle: str = "", limit: int = 100):
    """Saved rows, newest first. e.g. /iot/storage/elock_live_events?vehicle=TN38AX4521"""
    return db.query(collection, vehicle or None, limit)


STATIC = os.path.join(os.path.dirname(__file__), "..", "static")
os.makedirs(STATIC, exist_ok=True)


def ok(message):
    return JSONResponse({"message": message})


def _vehicle_id(p):
    return p.get("objectno") or p.get("vehicle_id") or p.get("vehicle") or ""


def _resolve(vid):
    vid = str(vid or "").strip()
    if config.REAL_ELOCK_VEHICLE and vid.upper() in (f"ELOCK-{config.REAL_ELOCK_ID}", config.REAL_ELOCK_ID):
        vid = config.REAL_ELOCK_VEHICLE   # the live lock's map asset -> its vehicle
    for v in fleet.VEHICLES:
        if vid.replace(" ", "").upper() in (v["vehicle_number"], v["gps"]["imei"]):
            return v
    return None


# ------------------------------------------------------------------ handlers (production method names)
def get_fleet_settings(p):
    return {"use_webfleet_api_orders": 0}


def fleet_stats(p):
    return {}


def fleet_vehicles(p):
    rows = []
    for v in fleet.VEHICLES:
        vn = v["vehicle_number"]
        lv = dict(state.latest.get(vn, {}))
        if not lv:
            continue
        health = state.device_health(vn)
        gps_online = health.get("gps", {}).get("online", False)
        row = {k: lv.get(k) for k in ("latitude", "longitude", "speed", "ignition", "heading", "area", "odometer", "engine_hours",
                                       "fuel_level_percent", "fuel_level_liters", "fuel_temp", "fuel_sensor_battery", "reefer_fuel_level_liters",
                                       "reefer_fuel_level_percent", "reefer_fuel_temp", "dallas_temperature_c", "dallas_sensor_id",
                                       "external_voltage", "battery_voltage", "coolant_temp", "last_updated")}
        row.update({"vehicle_id": vn, "vehicle": vn, "name": vn, "vehicle_number": vn, "imei": v["gps"]["imei"],
                    "device_tracking_id": v["gps"]["imei"], "bearing": lv.get("heading"),
                    "status": lv.get("status", "stopped") if gps_online else "offline",
                    "webfleet_status": None if gps_online else "Offline", "driver_id": v["driver"][0],
                    "telemetry_data_json": json.dumps({"tpms": _tpms(lv)}) if lv.get("tpms") else None,
                    "device_battery": 100})
        rows.append(row)
    return rows


def _tpms(lv):
    return [{"sensor_id": t["position"], "pressure_psi": t["pressure_psi"], "temperature_c": t["temperature_c"],
             "battery": t.get("battery"), "leak": t.get("leak"), "stale": t.get("stale"), "signal_lost": t.get("signal_lost"),
             "last_seen": t.get("last_seen")} for t in lv.get("tpms", [])]


def fleet_events(p):
    cutoff = (state.now_ist() - timedelta(hours=24)).isoformat()
    return [e for e in list(state.events) if e["timestamp"] >= cutoff][:300]


def fleet_drivers(p):
    return [{"driver_id": v["driver"][0], "name": v["driver"][0], "driver_name": v["driver"][1], "phone": v["driver"][2]} for v in fleet.VEHICLES]


def vehicle_masters(p):
    rows = []
    for v in fleet.VEHICLES:
        vn = v["vehicle_number"]
        rows.append({"name": vn, "vehicle_number": vn, "company": config.COMPANY, "organization": config.COMPANY, "is_asset": 0,
                     "data_source": "HAULOOP", "tracking_provider": "HAULOOP", "gps_device_id": v["gps"]["imei"],
                     "elock_device_id": v["elock"]["id"] if v.get("elock") else None,
                     "has_camera": 1 if v.get("dashcam") else 0, "camera_id": v["dashcam"]["imei"] if v.get("dashcam") else None,
                     "current_driver": v["driver"][0], "current_driver_name": v["driver"][1], "current_driver_phone": v["driver"][2],
                     "is_active": 1, "vehicle_status": "Available", "fuel_capacity": v.get("fuel", {}).get("tank_l"),
                     "trip_status": "IN TRANSIT", "manifest_name": f"MAN-{vn[-4:]}-LIVE",
                     "assigned_trailer": None})   # no trailer pill on the map — truck icon only
    if False and REAL_LOC.get("latitude") and config.REAL_ELOCK_VEHICLE:   # lock is shown by its truck — no separate asset pill
        el = state.latest.get(config.REAL_ELOCK_VEHICLE, {}).get("elock") or {}
        rows.append({"name": REAL_LOCK_ASSET, "vehicle_number": REAL_LOCK_ASSET, "trailer_number": REAL_LOCK_ASSET, "company": config.COMPANY,
                     "organization": config.COMPANY, "is_asset": 1, "asset_type": "E-Lock (live)", "assigned_vehicle": config.REAL_ELOCK_VEHICLE,
                     "data_source": "HAULOOP", "tracking_provider": "HAULOOP", "is_active": 1,
                     "vehicle_status": ("Open" if el.get("shackle_close") == 0 else "Closed") + (" · Sealed" if el.get("seal") else ""),
                     "latitude": REAL_LOC["latitude"], "longitude": REAL_LOC["longitude"], "speed": 0, "status": "A",
                     "area": REAL_LOC.get("address") or state.reverse_geocode(REAL_LOC["latitude"], REAL_LOC["longitude"]), "ignition": 0, "has_elock": 1,
                     "elock_device_id": config.REAL_ELOCK_ID})
    for t, cv in fleet.TRAILERS:
        lv = state.latest.get(cv, {})
        rows.append({"name": t, "vehicle_number": t, "trailer_number": t, "company": config.COMPANY, "organization": config.COMPANY,
                     "is_asset": 1, "asset_type": "Reefer Trailer" if "RF" in t else "Flatbed Trailer", "assigned_vehicle": None, "parked_with": cv,
                     "data_source": "HAULOOP", "tracking_provider": "HAULOOP", "is_active": 1, "vehicle_status": "Coupled",
                     "latitude": lv.get("latitude", 0), "longitude": lv.get("longitude", 0), "speed": lv.get("speed", 0),
                     "status": "A", "area": lv.get("area", ""), "ignition": lv.get("ignition", 0)})
    return rows


def get_all_elocks(p):
    return {}


def get_list(p):
    doctype = p.get("doctype")
    if doctype == "Trailer Mapping Master":
        rows = [{"name": t, "trailer_number": t, "webfleet_object_no": None, "assigned_vehicle": None} for t, cv in fleet.TRAILERS]
        if REAL_LOC.get("latitude"):
            rows.append({"name": REAL_LOCK_ASSET, "trailer_number": REAL_LOCK_ASSET, "webfleet_object_no": None, "assigned_vehicle": config.REAL_ELOCK_VEHICLE})
        return rows
    if doctype != "TMS Manifest":
        return []
    ids = set()
    try:
        for f in json.loads(p.get("filters") or "[]"):
            if f[0] == "vehicle_no":
                ids |= {str(x).upper() for x in (f[2] if isinstance(f[2], list) else [f[2]])}
    except Exception:
        pass
    rows = [{k: val for k, val in m.items() if not k.startswith("_")} for m in state.manifests if not ids or m["vehicle_no"].upper() in ids]
    rows.sort(key=lambda m: m["creation"], reverse=True)
    return rows[: int(p.get("limit_page_length") or 50)]


def get_live_telemetry(p):
    v = _resolve(_vehicle_id(p) or p.get("imei"))
    if not v:
        return {"status": "error", "message": "unknown vehicle"}
    lv = state.latest.get(v["vehicle_number"], {})
    data = {"lat": lv.get("latitude"), "lng": lv.get("longitude"), "speed": lv.get("speed"), "heading": lv.get("heading"),
            "ignition": lv.get("ignition"), "battery": 100, "fuel_level_liters": lv.get("fuel_level_liters"),
            "fuel_level_percent": lv.get("fuel_level_percent"), "fuel_temp": lv.get("fuel_temp"), "fuel_sensor_battery": lv.get("fuel_sensor_battery"),
            "reefer_fuel_level_liters": lv.get("reefer_fuel_level_liters"), "reefer_fuel_level_percent": lv.get("reefer_fuel_level_percent"),
            "reefer_fuel_temp": lv.get("reefer_fuel_temp"), "dallas_temperature_c": lv.get("dallas_temperature_c"),
            "dallas_sensor_id": lv.get("dallas_sensor_id"), "external_voltage": lv.get("external_voltage"),
            "battery_voltage": lv.get("battery_voltage"), "odometer": lv.get("odometer"), "tpms": _tpms(lv), "area": lv.get("area")}
    return {"status": "success", "vehicle_id": v["vehicle_number"], "data": {"data": data}}


def reverse_geocode_api(p):
    la, ln = float(p.get("latitude") or 0), float(p.get("longitude") or 0)
    if REAL_LOC.get("address") and abs(la - REAL_LOC["latitude"]) < 1e-4 and abs(ln - REAL_LOC["longitude"]) < 1e-4:
        return {"formatted_address": REAL_LOC["address"]}
    return {"formatted_address": reverse_geocode(la, ln)}


def _all_trips(vn):
    out = list(state.trips.get(vn, []))
    t = state.open_trip.get(vn)
    if t and len(t["pts"]) > 1:
        live = state.build_trip(vn, t["pts"])
        live["trip_end"], live["status"] = None, "In Progress"
        out.append(live)
    return out


def get_trip_history(p):
    v = _resolve(_vehicle_id(p) or p.get("imei"))
    if not v:
        return {"status": "success", "data": {"trips": []}}
    d_from = p.get("date_from") or p.get("date") or state.now_ist().strftime("%Y-%m-%d")
    d_to = p.get("date_to") or d_from
    trips = [{k: val for k, val in t.items() if k != "coordinates"} for t in _all_trips(v["vehicle_number"])
             if d_from <= t["trip_start"][:10] <= d_to]
    trips.sort(key=lambda t: t["trip_start"], reverse=True)
    return {"status": "success", "data": {"trips": trips}}


def get_trip_coordinates(p):
    key = p.get("name") or p.get("trip_id")
    for vn in state.trips:
        for t in _all_trips(vn):
            if t["name"] == key:
                return {"success": True, "status": "success", "coordinates": t["coordinates"], "start_location": t["start_location"],
                        "end_location": t["end_location"], "trip_start": t["trip_start"], "trip_end": t["trip_end"]}
    return {"success": False, "coordinates": []}


def running_notification(p):
    return {"success": True, "notifications": []}


def camera_status(p):
    return {"success": True, "vehicles": []}


def get_webfleet_orders(p):
    return {"success": True, "orders": []}


def get_vehicle_with_webfleet(p):
    v = _resolve(_vehicle_id(p))
    if not v:
        return {"success": False}
    vn = v["vehicle_number"]
    lv = state.latest.get(vn, {})
    return {"success": True, "vehicle": {"name": vn, "vehicle_number": vn, "gps_device_id": v["gps"]["imei"],
                                         "elock_device_id": v["elock"]["id"] if v.get("elock") else None,
                                         "camera_id": v["dashcam"]["imei"] if v.get("dashcam") else None},
            "vehicle_master": {"current_odometer": lv.get("odometer"), "current_driver": v["driver"][0]},
            "assigned_driver": {"driver_id": v["driver"][0], "driver_name": v["driver"][1], "phone": v["driver"][2]},
            "device": v["gps"]["imei"], "fuel_capacity": v.get("fuel", {}).get("tank_l"), "current_odometer": lv.get("odometer"),
            "devices": [r for r in fleet.device_master_rows() if r["vehicle"] == vn], "device_health": state.device_health(vn)}


def get_trip_list(p):
    return {"success": True, "data": []}


def get_elock_status(p):
    v = _resolve(_vehicle_id(p))
    lv = state.latest.get(v["vehicle_number"], {}) if v else {}
    return {"success": True, "elock": lv.get("elock")}


def get_elock_events(p):
    v = _resolve(_vehicle_id(p))
    return {"success": True, "data": list(state.elock_events.get(v["vehicle_number"], []))[: int(p.get("limit") or 10)] if v else []}


def get_elock_alarms(p):
    v = _resolve(_vehicle_id(p))
    return {"success": True, "data": list(state.elock_alarms.get(v["vehicle_number"], []))[:20] if v else []}


def get_vehicle_events(p):
    v = _resolve(_vehicle_id(p))
    return {"success": True, "data": list(state.vehicle_events.get(v["vehicle_number"], []))[: int(p.get("limit") or 20)] if v else []}


def sync_odometer(p):
    v = _resolve(_vehicle_id(p))
    if not v:
        return {"success": False}
    lv = state.latest.get(v["vehicle_number"], {})
    return {"success": True, "current_odometer": lv.get("can_odometer") or lv.get("odometer"), "engine_hours": lv.get("engine_hours"),
            "coolant_temp": lv.get("coolant_temp"), "fuel_level_liters": lv.get("fuel_level_liters"),
            "fuel_level_percent": lv.get("fuel_level_percent") or lv.get("can_fuel_percent"), "fuel_capacity": v.get("fuel", {}).get("tank_l")}


def get_cam_alerts(p):
    v = _resolve(_vehicle_id(p))
    return {"success": True, "data": list(state.cam_alerts.get(v["vehicle_number"], []))[: int(p.get("limit") or 20)] if v else []}


def get_cam_gps_status(p):
    v = _resolve(_vehicle_id(p))
    cam = state.latest.get(v["vehicle_number"], {}).get("cam_gps") if v and v.get("dashcam") else None
    return {"success": True, "cam_gps": cam}


def get_live_stream(p):
    v = _resolve(_vehicle_id(p))
    if not v or not v.get("dashcam"):
        return {"success": False, "error": "No dashcam mapped to this vehicle"}
    vn = v["vehicle_number"]
    if v["dashcam"].get("real"):                 # real Jimi camera -> Tracksolid live page (both channels inside)
        # our own player: both channels at once, low latency, Record button (saves to our server)
        url = f"/iot/jimi/player?imei={v['dashcam']['imei']}&vehicle={vn}"
        return {"success": True, "channel_1": url, "channel_2": url, "source": "Tracksolid Pro (direct stream)",
                "fetched_at": state.fmt(state.now_ist())}
    return {"success": True, "channel_1": f"/mock/camera?vehicle={vn}&channel=1", "channel_2": f"/mock/camera?vehicle={vn}&channel=2",
            "fetched_at": state.fmt(state.now_ist())}


def get_signed_clip_url(p):
    return {"success": True, "url": "/mock/clip.mp4?key=" + (p.get("s3_key") or "")}


def _manifest(p):
    key = p.get("manifest_name") or p.get("order_id")
    for m in state.manifests:
        if key in (m["name"], m["trip_id"], m["manifest_number"]):
            return m
    return None


def get_order_live_route(p):
    m = _manifest(p)
    v = _resolve(p.get("vehicle_id") or (m or {}).get("vehicle_no"))
    if not m or not v:
        return {"data": None}
    vn = v["vehicle_number"]
    lv = state.latest.get(vn, {})
    route = fleet.ROUTES[v["route"]]
    cur = (lv.get("latitude"), lv.get("longitude"))
    since = datetime.strptime(m["creation"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=state.IST)
    trail = [[p_["lat"], p_["lng"]] for p_ in state.points[vn] if p_["ts"] >= since][-1500:]
    nearest = min(range(len(route)), key=lambda i: haversine_km(*route[i], *cur)) if cur[0] else 0
    remaining = [list(cur)] + [list(x) for x in route[nearest + 1:]]
    return {"data": {"source": {"lat": m["source_latitude"], "lng": m["source_longitude"], "address": m["source_address_display"]},
                     "destination": {"lat": m["destination_latitude"], "lng": m["destination_longitude"], "address": m["destination_address_display"]},
                     "current_position": {"lat": cur[0], "lng": cur[1], "speed": lv.get("speed", 0)},
                     "covered_path": trail, "remaining_path": remaining, "planned_route": [list(x) for x in route],
                     "traveled_trail": [{"lat": a, "lng": b} for a, b in trail]}}


def get_order_playback_data(p):
    m = _manifest(p)
    if not m:
        return {"status": "not_found", "message": "Order not found"}
    if "COMPLETED" not in m["manifest_status"]:
        return {"status": "in_transit", "message": "This trip is currently in-transit. Live tracking active."}
    trip = next((t for t in state.trips.get(m["vehicle_no"], []) if t["name"] == m.get("_trip")), None)
    if not trip:
        return {"status": "not_found", "message": "No GPS telemetry data recorded for this trip."}
    s = datetime.strptime(trip["trip_start"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=state.IST)
    e = datetime.strptime(trip["trip_end"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=state.IST)
    pts = [x for x in state.points[m["vehicle_no"]] if s <= x["ts"] <= e]
    out, dist = [], 0.0
    for a, b in zip([None] + pts, pts):
        if a:
            dist += haversine_km(a["lat"], a["lng"], b["lat"], b["lng"])
        out.append({"lat": b["lat"], "lng": b["lng"], "speed": b["speed"], "timestamp": state.fmt(b["ts"]), "dist": round(dist, 2)})
    stops, run = [], []
    for x in out + [{"speed": 99}]:
        if x["speed"] < 3:
            run.append(x)
        else:
            if len(run) >= 6:  # >= 3 minutes at 30 s sampling
                mins = len(run) * 30 // 60
                stops.append({"stop_num": len(stops) + 1, "lat": run[0]["lat"], "lng": run[0]["lng"], "arrival_time": run[0]["timestamp"][11:16],
                              "departure_time": run[-1]["timestamp"][11:16], "duration_text": f"{mins}m",
                              "distance_from_start_km": run[0]["dist"], "address": reverse_geocode(run[0]["lat"], run[0]["lng"])})
            run = []
    moving = [x["speed"] for x in out if x["speed"] > 2]
    return {"status": "success", "data": {
        "points": out, "route_geometry": [[x["lat"], x["lng"]] for x in out], "stops": stops,
        "summary": {"total_distance_km": round(dist, 1), "total_duration": trip["trip_duration"], "moving_duration": trip["trip_duration"],
                    "total_idle_duration": f"{sum(int(s_['duration_text'][:-1]) for s_ in stops)}m", "avg_speed_kmh": round(sum(moving) / len(moving), 1) if moving else 0,
                    "max_speed_kmh": max(moving or [0]), "start_time": trip["trip_start"], "end_time": trip["trip_end"],
                    "start_location": trip["start_location"], "end_location": trip["end_location"]}}}


def not_supported(p):
    return {"success": False, "message": "Not available in TCP mock"}


METHODS = {
    "cargoa_transport.api.map_settings.get_fleet_settings": get_fleet_settings,
    "cargoa_transport.api.fleet.stats": fleet_stats,
    "cargoa_transport.api.fleet.vehicles": fleet_vehicles,
    "cargoa_transport.api.fleet.events": fleet_events,
    "cargoa_transport.api.fleet.drivers": fleet_drivers,
    "cargoa_transport.api.fleet.vehicle_masters": vehicle_masters,
    "cargoa_transport.api.timescale_telemetry.get_all_elocks": get_all_elocks,
    "frappe.client.get_list": get_list,
    "cargoa_transport.api.timescale_telemetry.get_live_telemetry": get_live_telemetry,
    "cargoa_transport.api.google_maps.reverse_geocode": reverse_geocode_api,
    "cargoa_transport.api.timescale_telemetry.get_trip_history": get_trip_history,
    "cargoa_transport.api.timescale_telemetry.get_trip_coordinates": get_trip_coordinates,
    "cargoa_transport.api.webfleet_trip.running_notification": running_notification,
    "cargoa_transport.api.webfleet_trip.camera_status": camera_status,
    "cargoa_transport.api.webfleet_order.get_webfleet_orders": get_webfleet_orders,
    "cargoa_transport.api.vehicle.get_vehicle_with_webfleet": get_vehicle_with_webfleet,
    "cargoa_transport.api.timescale_telemetry.get_trip_list": get_trip_list,
    "cargoa_transport.api.timescale_telemetry.get_elock_status": get_elock_status,
    "cargoa_transport.api.timescale_telemetry.get_elock_events": get_elock_events,
    "cargoa_transport.api.timescale_telemetry.get_elock_alarms": get_elock_alarms,
    "cargoa_transport.api.timescale_telemetry.get_vehicle_events": get_vehicle_events,
    "cargoa_transport.api.vehicle_movement_tracking.sync_vehicle_odometer_engine_hours_from_webfleet": sync_odometer,
    "cargoa_transport.api.timescale_telemetry.get_cam_alerts": get_cam_alerts,
    "cargoa_transport.api.timescale_telemetry.get_cam_gps_status": get_cam_gps_status,
    "cargoa_transport.api.timescale_telemetry.get_live_stream": get_live_stream,
    "cargoa_transport.api.timescale_telemetry.get_signed_clip_url": get_signed_clip_url,
    "cargoa_transport.api.order_playback.get_order_live_route": get_order_live_route,
    "cargoa_transport.api.order_playback.get_order_playback_data": get_order_playback_data,
}


@app.api_route("/api/method/{method}", methods=["GET", "POST"])
async def frappe_method(method: str, request: Request):
    params = dict(request.query_params)
    if request.method == "POST":
        try:
            params.update(await request.json())
        except Exception:
            pass
    handler = METHODS.get(method, not_supported)
    with state._lock:
        return ok(handler(params))


# ------------------------------------------------------------------ device platform APIs (story 4495)
@app.get("/iot/devices")
def iot_devices():
    return [{**r, "health": state.device_health(r["vehicle"])} for r in fleet.device_master_rows()]


@app.get("/iot/vehicles/{vehicle}/latest")
def iot_latest(vehicle: str):
    return state.latest.get(vehicle.upper(), {})


@app.get("/iot/vehicles/{vehicle}/history")
def iot_history(vehicle: str, limit: int = 500):
    return [{**p, "ts": state.fmt(p["ts"])} for p in list(state.points.get(vehicle.upper(), []))[-limit:]]


@app.get("/iot/vehicles/{vehicle}/raw")
def iot_raw(vehicle: str):
    return list(state.raw_log.get(vehicle.upper(), []))


@app.get("/iot/vehicles/{vehicle}/health")
def iot_health(vehicle: str):
    return state.device_health(vehicle.upper())


@app.get("/iot/alerts")
def iot_alerts(limit: int = 100):
    return list(state.events)[:limit]


@app.post("/iot/vehicles/{vehicle}/commands")
async def iot_command(vehicle: str, request: Request):
    body = await request.json()
    # Downlink placeholder: queue the command; the protocol handler sends it on next connection cycle.
    return {"queued": True, "vehicle": vehicle, "command": body}


@app.get("/bridge/status")
def bridge_status():
    from bridge.mqtt_bridge import bridge
    return bridge.status()


@app.websocket("/ws/live")
async def ws_live(ws: WebSocket):
    await ws.accept()
    q: asyncio.Queue = asyncio.Queue(maxsize=500)
    loop = asyncio.get_running_loop()
    cb = lambda evt: loop.call_soon_threadsafe(lambda: q.full() or q.put_nowait(evt))
    state.listeners.append(cb)
    try:
        while True:
            await ws.send_text(json.dumps(await q.get(), default=str))
    except WebSocketDisconnect:
        pass
    finally:
        state.listeners.remove(cb)


# ------------------------------------------------------------------ mock camera
@app.get("/mock/camera", response_class=HTMLResponse)
def mock_camera(vehicle: str = "", channel: int = 1):
    label = "FRONT CAMERA" if channel == 1 else "CABIN CAMERA"
    return f"""<!doctype html><html><body style="margin:0;background:#0b1220;overflow:hidden">
<canvas id=c style="width:100vw;height:100vh;display:block"></canvas><script>
const c=document.getElementById('c'),x=c.getContext('2d');let t=0;
function f(){{c.width=innerWidth;c.height=innerHeight;const w=c.width,h=c.height;
x.fillStyle='#1e293b';x.fillRect(0,0,w,h);x.fillStyle='#334155';x.beginPath();x.moveTo(w*.42,h*.45);x.lineTo(w*.58,h*.45);x.lineTo(w,h);x.lineTo(0,h);x.fill();
x.strokeStyle='#e2e8f0';x.lineWidth=4;x.setLineDash([30,30]);x.lineDashOffset=-t*6;x.beginPath();x.moveTo(w/2,h*.45);x.lineTo(w/2,h);x.stroke();x.setLineDash([]);
x.fillStyle='rgba(0,0,0,.5)';x.fillRect(0,0,w,34);x.fillStyle='#f8fafc';x.font='bold 14px monospace';
x.fillText('{vehicle} CH{channel} {label}',10,22);x.fillStyle='rgba(0,0,0,.5)';x.fillRect(0,h-30,w,30);x.fillStyle='#f8fafc';x.fillText('SIMULATED  '+new Date().toLocaleTimeString(),10,h-10);t++;requestAnimationFrame(f)}}f();
</script></body></html>"""


@app.get("/mock/clip.mp4")
def mock_clip(key: str = ""):
    path = os.path.join(STATIC, "clip.mp4")
    if not os.path.exists(path):
        try:
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=640x360:rate=15", "-t", "6",
                            "-pix_fmt", "yuv420p", path], check=True, timeout=60)
        except Exception:
            return JSONResponse({"error": "ffmpeg not available for mock clip"}, status_code=404)
    return FileResponse(path, media_type="video/mp4")
