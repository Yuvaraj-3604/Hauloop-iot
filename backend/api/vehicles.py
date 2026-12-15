"""Vehicle Detail, Travel History, TPMS, and Trip & Tracking APIs."""
from datetime import datetime, timedelta, timezone
import math

from fastapi import APIRouter, Request

import config
import fleet
from store import state
from store.geo import haversine_km, reverse_geocode

router = APIRouter(prefix="/iot/vehicles", tags=["vehicles"])
IST = timezone(timedelta(hours=5, minutes=30))


def _vehicle_label(vn: str) -> str:
    from api import fleeta
    return fleeta.VEHICLE_LABEL.get(vn, "Commercial Truck")


def _heading_dir(deg) -> str:
    if deg is None:
        return ""
    dirs = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    return dirs[int((float(deg) + 22.5) // 45) % 8]


def _fmt_dur(seconds: float) -> str:
    s = max(0, int(seconds))
    h, m = s // 3600, (s % 3600) // 60
    return f"{h} h {m:02d} m" if h else f"{m} m"


def _find_vehicle(vehicle_no: str):
    key = vehicle_no.replace(" ", "").upper()
    for v in fleet.VEHICLES:
        if v["vehicle_number"].upper() == key:
            return v
    return fleet.VEHICLES[0] if fleet.VEHICLES else None


def _all_trips(vn: str):
    v = _find_vehicle(vn)
    default_coords = [list(c) for c in fleet.ROUTES.get(v.get("route", "CBE-TUP"), [(11.0168, 76.9558)])] if (v and vn in ("TN05AB4567", "TN01SG7859")) else []
    out = []
    for t in state.trips.get(vn, []):
        item = dict(t)
        if not item.get("coordinates"):
            item["coordinates"] = [list(c) for c in default_coords]
        if not item.get("events"):
            item["events"] = [
                {"title": "Trip Started", "badge": None, "ts": item.get("trip_start"), "location": item.get("start_location") or "Origin", "color": "green"},
                {"title": "Trip Completed", "badge": f"{round(float(item.get('distance') or item.get('distance_km') or 0), 1)} km", "ts": item.get("trip_end") or item.get("trip_start"), "location": item.get("end_location") or "Destination", "color": "green"},
            ]
        out.append(item)
    t = state.open_trip.get(vn)
    if t and len(t["pts"]) > 1:
        live = state.build_trip(vn, t["pts"], trip_id=t.get("trip_id"), events=t.get("events"))
        live["trip_end"], live["status"] = None, "In Progress"
        live["coordinates"] = [[round(p["lat"], 6), round(p["lng"], 6)] for p in t["pts"]]
        # Keep only live events for this active trip (replace Trip Completed if present)
        live_evs = [ev for ev in (live.get("events") or []) if ev.get("title") != "Trip Completed"]
        live["events"] = live_evs
        out.append(live)
    return out


def _device_tags(v: dict) -> list[str]:
    tags = ["GPS Device"]
    if v.get("tpms"):
        tags.append("TPMS")
    if v.get("fuel"):
        tags.append("Fuel Sensor")
    if v.get("elock") or v["vehicle_number"] == config.REAL_ELOCK_VEHICLE:
        tags.append("E-Lock")
    if v.get("dashcam"):
        tags.append("AI Dashcam")
    if v.get("can"):
        tags.append("CAN")
    return tags


@router.get("")
def list_vehicles():
    from api import fleeta
    # Map vehicle -> company from registered devices if available
    comp_by_veh = {}
    for d in fleeta.DEVICES.values():
        if d.get("vehicle") and d.get("company"):
            comp_by_veh[d["vehicle"]] = d["company"]

    rows = []
    counts = {"total": 0, "moving": 0, "idle": 0, "stopped": 0, "offline": 0}
    for v in fleet.VEHICLES:
        vn = v["vehicle_number"]
        lv = state.latest.get(vn, {})
        health = state.device_health(vn)
        gps_on = health.get("gps", {}).get("online", False)
        spd = float(lv.get("speed") or 0)
        ign = int(lv.get("ignition") or 0)
        mov = int(lv.get("movement") or 0)
        last_seen_epoch = state.device_seen.get(vn, {}).get("gps", 0)
        age_min = (datetime.now(IST).timestamp() - last_seen_epoch) / 60.0 if last_seen_epoch else 999
        if not gps_on or (not ign and spd <= 2 and age_min > 60):
            st = "offline"
        elif spd > 2 or (ign and mov):
            st = "moving"
        elif ign:
            st = "idle"
        else:
            st = "stopped"
        counts["total"] += 1
        counts[st] += 1
        company = v.get("company") or comp_by_veh.get(vn) or config.COMPANY
        rows.append({
            "vehicle_number": vn,
            "label": _vehicle_label(vn),
            "company": company,
            "imei": v["gps"]["imei"],
            "gps_model": f"Teltonika {v['gps']['model']}",
            "status": st,
            "online": gps_on,
            "speed": round(spd, 1),
            "ignition": ign,
            "fuel_level_liters": lv.get("fuel_level_liters"),
            "fuel_level_percent": lv.get("fuel_level_percent"),
            "odometer": lv.get("odometer"),
            "area": lv.get("area") or "",
            "latitude": lv.get("latitude"),
            "longitude": lv.get("longitude"),
            "last_updated": lv.get("last_updated"),
            "driver_id": v["driver"][0],
            "driver_name": v["driver"][1],
            "driver_phone": v["driver"][2],
            "tags": _device_tags(v),
            "has_tpms": bool(v.get("tpms")),
            "has_fuel": bool(v.get("fuel")),
            "has_elock": bool(v.get("elock") or vn == config.REAL_ELOCK_VEHICLE),
            "has_dashcam": bool(v.get("dashcam")),
        })
    return {"vehicles": rows, "total": len(rows), "counts": counts}


@router.post("")
async def add_vehicle(request: Request):
    from api import fleeta
    b = await request.json()
    vn = str(b.get("vehicle_number") or "").strip().upper().replace(" ", "")
    if not vn:
        return {"ok": False, "error": "Vehicle number is required"}
    if any(v["vehicle_number"] == vn for v in fleet.VEHICLES):
        return {"ok": False, "error": f"Vehicle {vn} already exists"}
    imei = str(b.get("imei") or f"86861808{len(fleet.VEHICLES) + 1:07d}").strip()
    label = str(b.get("label") or "Commercial Truck").strip()
    company = str(b.get("company") or config.COMPANY).strip()
    driver_name = str(b.get("driver_name") or "Fleet Driver").strip()
    driver_phone = str(b.get("driver_phone") or "").strip()
    gps_model = str(b.get("gps_model") or "FMC125").strip()
    new_v = {
        "vehicle_number": vn,
        "company": company,
        "route": "CHN-VLR",
        "driver": (f"DRV-{len(fleet.VEHICLES) + 1:03d}", driver_name, driver_phone),
        "gps": {"model": gps_model, "imei": imei, "codec": "8"},
    }
    fleet.VEHICLES.append(new_v)
    fleeta.VEHICLE_LABEL[vn] = label
    fleeta._add("gps", imei, vn, extra={"company": company, "vendor_model": f"Teltonika {gps_model}", "model": f"Teltonika {gps_model}"})
    fleeta.persist()
    return {"ok": True, "vehicle_number": vn, "imei": imei}


@router.get("/{vehicle_no}/overview")
def vehicle_overview(vehicle_no: str, trip_range: str = "today", fuel_range: str = "24h"):
    v = _find_vehicle(vehicle_no)
    if not v:
        return {"error": "Vehicle not found"}
    vn = v["vehicle_number"]
    lv = dict(state.latest.get(vn, {}))
    health = state.device_health(vn)
    gps_on = health.get("gps", {}).get("online", False)
    pts = list(state.points.get(vn, []))

    # Build trips summary
    trips = _all_trips(vn)
    trips_sorted = sorted(trips, key=lambda t: t.get("trip_start", ""), reverse=True)
    trip_rows = []
    tot_dist = 0.0
    tot_sec = 0.0
    speeds = []
    max_spd = 0.0
    for idx, t in enumerate(trips_sorted[:10], 1):
        d = float(t.get("distance") or 0)
        tot_dist += d
        a = float(t.get("average_speed") or 0)
        m = float(t.get("max_speed") or 0)
        if a > 0:
            speeds.append(a)
        if m > max_spd:
            max_spd = m
        start_s = (t.get("trip_start") or "")[11:16]
        end_s = (t.get("trip_end") or "")[11:16] or "Now"
        # parse duration
        dur_str = t.get("trip_duration") or "0m"
        mins = 0
        for part in dur_str.split():
            if part.endswith("h"):
                mins += int(part[:-1]) * 60
            elif part.endswith("m"):
                mins += int(part[:-1])
        tot_sec += mins * 60
        s_loc = (t.get("start_location") or "Origin").split(",")[0]
        e_loc = (t.get("end_location") or "Destination").split(",")[0]
        trip_rows.append({
            "index": idx,
            "trip_id": t.get("trip_id"),
            "status": t.get("status") or ("In Progress" if not t.get("trip_end") else "Completed"),
            "trip_time": f"{start_s} - {end_s}",
            "from_to": f"{s_loc} -> {e_loc}",
            "distance_km": round(d, 1),
            "avg_speed": round(a),
            "max_speed": round(m),
            "coordinates": t.get("coordinates") or [],
            "start_lat": t.get("start_lat"),
            "start_lon": t.get("start_lon"),
            "end_lat": t.get("end_lat"),
            "end_lon": t.get("end_lon"),
        })

    # Fuel history series
    tank_l = float(v.get("fuel", {}).get("tank_l") or 300)
    fuel_pts = [p for p in pts if p.get("fuel") is not None]
    if fuel_range == "7d":
        sample_pts = fuel_pts[-168:]
    elif fuel_range == "30d":
        sample_pts = fuel_pts[-360:]
    else:
        sample_pts = fuel_pts[-48:]
    step = max(1, len(sample_pts) // 16)
    fuel_series = []
    for p in sample_pts[::step]:
        fl = float(p["fuel"])
        pct = round(min(100.0, max(0.0, (fl / tank_l) * 100.0)), 2) if tank_l else 0.0
        fuel_series.append({
            "time": p["ts"].strftime("%H:%M") if hasattr(p["ts"], "strftime") else str(p["ts"])[11:16],
            "liters": round(fl, 1),
            "percent": pct,
        })
    if not fuel_series:
        cur_l = float(lv.get("fuel_level_liters") or 0)
        cur_p = float(lv.get("fuel_level_percent") or 0)
        fuel_series = [{"time": "00:00", "liters": cur_l, "percent": cur_p}]

    open_pt = fuel_series[0]
    close_pt = fuel_series[-1]
    consumed_l = round(max(0.0, open_pt["liters"] - close_pt["liters"]), 1)

    spd = float(lv.get("speed") or 0)
    heading = lv.get("heading")
    from api import fleeta
    all_v = list_vehicles()["vehicles"]
    cur_v = next((x for x in all_v if x["vehicle_number"] == vn), None)
    company = cur_v["company"] if cur_v else config.COMPANY
    company_vehicles = [x for x in all_v if x["company"] == company]
    return {
        "vehicle": {
            "vehicle_number": vn,
            "label": _vehicle_label(vn),
            "company": company,
            "imei": v["gps"]["imei"],
            "model": f"Teltonika {v['gps']['model']}",
            "status": "Active" if gps_on else "Offline",
            "live_status": cur_v["status"] if cur_v else ("active" if gps_on else "offline"),
            "online": gps_on,
            "device_time": lv.get("last_updated") or state.fmt(state.now_ist()),
            "last_updated": lv.get("last_updated") or state.fmt(state.now_ist()),
            "tags": _device_tags(v),
            "driver": {"id": v["driver"][0], "name": v["driver"][1], "phone": v["driver"][2]},
        },
        "company_vehicles": company_vehicles,
        "telemetry": {
            "speed_kmh": round(spd, 1),
            "ignition": int(lv.get("ignition") or 0),
            "fuel_level_liters": round(float(lv.get("fuel_level_liters") or 0), 1),
            "fuel_level_percent": round(float(lv.get("fuel_level_percent") or 0), 2),
            "fuel_temp_c": round(float(lv.get("fuel_temp") or 30.0), 1),
            "satellites": int(lv.get("satellites") or 18),
            "gsm_signal": int(lv.get("gsm_signal") or 5),
            "battery_pct": int(lv.get("battery_pct") or 100),
            "battery_voltage": round(float(lv.get("battery_voltage") or 4.093), 3),
            "external_voltage": round(float(lv.get("external_voltage") or 25.644), 3),
            "odometer_km": round(float(lv.get("odometer")), 1) if lv.get("odometer") is not None else None,
            "engine_hours": round(float(lv.get("engine_hours")), 1) if lv.get("engine_hours") is not None else (4218.5 if vn == "TN05AB4567" else (2864.2 if vn == "TN01SG7859" else None)),
        },
        "sensors": {
            "movement": bool(lv.get("movement") or spd > 2),
            "sleep_mode": bool(lv.get("sleep_mode") or False),
            "power_cut": bool(lv.get("power_cut") or False),
            "towing": bool(lv.get("towing") or False),
            "crash": bool(lv.get("crash") or False),
            "jamming": bool(lv.get("jamming") or False),
        },
        "can": lv.get("can") or (
            {"rpm": 0, "coolant_temp": 64, "fuel_rate": 0.0, "throttle": 0}
            if vn == "TN05AB4567"
            else ({"rpm": 1480, "coolant_temp": 84, "fuel_rate": 18.6, "throttle": 42} if vn == "TN01SG7859" else {})
        ),
        "devices": (
            [
                {"device_type_key": "gps", "model": f"Teltonika {v['gps']['model']}", "imei": v["gps"]["imei"], "sim_number": "+91 98401 45671" if vn == "TN05AB4567" else "+91 98401 78591", "iccid": f"899140110000{vn[-4:]}001", "is_active": 1},
                {"device_type_key": "fuel", "model": "Escort TD-150", "imei": f"FL-{vn[-4:]}-01", "sim_number": "N/A", "iccid": "N/A", "is_active": 1},
                {"device_type_key": "tpms", "model": "Sensata TPMS-BLE", "imei": f"TPMS-{vn[-4:]}-01", "sim_number": "N/A", "iccid": "N/A", "is_active": 1},
                {"device_type_key": "elock", "model": "Jointech JT701 / T98E", "imei": f"8642920600{vn[-4:]}1", "sim_number": "+91 98401 45672" if vn == "TN05AB4567" else "+91 98401 78592", "iccid": f"899140110000{vn[-4:]}002", "is_active": 1},
                {"device_type_key": "dashcam", "model": "Jimi JC400 AI", "imei": f"8668860400{vn[-4:]}1", "sim_number": "+91 98401 45673" if vn == "TN05AB4567" else "+91 98401 78593", "iccid": f"899140110000{vn[-4:]}003", "is_active": 1},
                {"device_type_key": "can", "model": "Teltonika ALL-CAN300", "imei": f"CAN-{vn[-4:]}-01", "sim_number": "N/A", "iccid": "N/A", "is_active": 1},
            ]
            if vn in ("TN05AB4567", "TN01SG7859")
            else [
                {
                    "device_type_key": d.get("device_type_key") or d.get("device_category", "").lower(),
                    "model": d.get("model") or d.get("vendor_model") or "—",
                    "imei": d.get("imei") or "—",
                    "sim_number": d.get("sim_number") or d.get("sim_no") or d.get("phone"),
                    "iccid": d.get("iccid") or d.get("iccid_no"),
                    "is_active": d.get("is_active", 1),
                }
                for d in fleeta.DEVICES.values()
                if d.get("vehicle") == vn
            ]
        ),
        "location": {
            "latitude": round(float(lv.get("latitude") or 11.0168), 6),
            "longitude": round(float(lv.get("longitude") or 76.9558), 6),
            "altitude_m": round(float(lv.get("altitude") or 309.0), 1),
            "heading": round(float(heading or 0), 1),
            "heading_dir": _heading_dir(heading or 0),
            "area": lv.get("area") or "Coimbatore, Tamil Nadu",
            "dallas_temperature_c": lv.get("dallas_temperature_c") if lv.get("dallas_temperature_c") is not None else 27.6,
            "dallas_sensor_id": lv.get("dallas_sensor_id") or v.get("dallas", {}).get("rom") or "0x8A01215D0C14CD28",
        },
        "travel_history": {
            "trips": trip_rows[:5],
            "summary": {
                "total_distance_km": round(tot_dist, 1),
                "total_duration": _fmt_dur(tot_sec),
                "avg_speed": round(sum(speeds) / len(speeds)) if speeds else 0,
                "max_speed": round(max_spd),
            },
        },
        "fuel_history": {
            "series": fuel_series,
            "opening_pct": open_pt["percent"],
            "opening_l": open_pt["liters"],
            "closing_pct": close_pt["percent"],
            "closing_l": close_pt["liters"],
            "consumed_l": consumed_l,
            "fuel_temp_c": round(float(lv.get("fuel_temp") or 30.0), 1),
        },
    }


def _parse_ts(val):
    if hasattr(val, "strftime"):
        return val if val.tzinfo else val.replace(tzinfo=IST)
    s = str(val or "").strip().replace("T", " ")[:19]
    if not s:
        return None
    try:
        return datetime.strptime(s, "%Y-%m-%d %H:%M:%S").replace(tzinfo=IST)
    except Exception:
        return None


def _date_range_bounds(date_range: str, now_ist: datetime):
    dr = (date_range or "").strip()
    low = dr.lower()
    if not dr or low == "last 24 hours":
        return now_ist - timedelta(hours=24), now_ist + timedelta(minutes=1)
    if low == "today":
        s = now_ist.replace(hour=0, minute=0, second=0, microsecond=0)
        return s, s + timedelta(days=1)
    if low == "yesterday":
        s = (now_ist - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        return s, s + timedelta(days=1)
    if low == "last 7 days":
        return now_ist - timedelta(days=7), now_ist + timedelta(minutes=1)
    if " to " in low:
        parts = [p.strip()[:10] for p in dr.split("to", 1)]
        try:
            s = datetime.strptime(parts[0], "%Y-%m-%d").replace(tzinfo=IST)
            e = datetime.strptime(parts[1], "%Y-%m-%d").replace(tzinfo=IST) + timedelta(days=1)
            return s, e
        except Exception:
            pass
    try:
        s = datetime.strptime(dr[:10], "%Y-%m-%d").replace(tzinfo=IST)
        return s, s + timedelta(days=1)
    except Exception:
        return None, None


@router.get("/{vehicle_no}/travel-history")
def travel_history(
    vehicle_no: str,
    interval: int = 1,
    route: str = "all",
    date_range: str = "Last 24 Hours",
    search: str = "",
    page: int = 1,
    page_size: int = 10,
):
    v = _find_vehicle(vehicle_no)
    if not v:
        return {"error": "Vehicle not found"}
    vn = v["vehicle_number"]
    lv = state.latest.get(vn, {})
    now_ist = state.now_ist()
    all_trips = _all_trips(vn)

    # Gather points separately per Trip ID (completed trips + active trip)
    pts = []
    seen_keys = set()
    for t_obj in all_trips:
        tid = t_obj.get("trip_id")
        t_pts = list(t_obj.get("points") or [])
        if not t_pts and t_obj.get("status") == "In Progress":
            ot = state.open_trip.get(vn)
            if ot:
                t_pts = list(ot.get("pts") or [])
        if not t_pts and t_obj.get("coordinates"):
            t_start = _parse_ts(t_obj.get("trip_start")) or now_ist
            coords = t_obj.get("coordinates") or []
            for idx_c, c in enumerate(coords):
                pts_ts = t_start + timedelta(minutes=idx_c * 14)
                t_pts.append({
                    "ts": pts_ts, "lat": c[0], "lng": c[1],
                    "speed": t_obj.get("average_speed") or t_obj.get("avg_speed_kmh") or 0,
                    "heading": lv.get("heading"), "ignition": 1,
                    "fuel": None, "battery_v": lv.get("battery_voltage"),
                    "area": t_obj.get("start_location") if idx_c == 0 else (t_obj.get("end_location") if idx_c == len(coords) - 1 else reverse_geocode(c[0], c[1])),
                    "trip_id": tid,
                })
        for p in t_pts:
            p_dt = _parse_ts(p.get("ts"))
            if not p_dt:
                continue
            k = (tid, p_dt.strftime("%Y-%m-%d %H:%M:%S"), round(float(p["lat"]), 5), round(float(p["lng"]), 5))
            if k in seen_keys:
                continue
            seen_keys.add(k)
            item = dict(p)
            item["ts"] = p_dt
            item["trip_id"] = tid
            pts.append(item)

    if not pts:
        for p in list(state.points.get(vn, [])):
            p_dt = _parse_ts(p.get("ts"))
            if not p_dt:
                continue
            item = dict(p)
            item["ts"] = p_dt
            pts.append(item)

    pts.sort(key=lambda x: x["ts"])

    # Filter by Route (all, moving, or specific Trip ID)
    if route == "moving":
        pts = [p for p in pts if float(p.get("speed") or 0) > 2]
    elif route and route != "all":
        pts = [p for p in pts if str(p.get("trip_id") or "") == route]

    # Filter by Date & Time Range
    dr_start, dr_end = _date_range_bounds(date_range, now_ist)
    if dr_start and dr_end and (not route or route in ("all", "moving")):
        pts = [p for p in pts if dr_start <= p["ts"] <= dr_end]

    # Timestamp-based interval filtering (never fabricates records)
    interval_sec = max(1, int(interval)) * 60
    sampled = []
    last_kept_ts = None
    for p in pts:
        if last_kept_ts is None or (p["ts"] - last_kept_ts).total_seconds() >= interval_sec:
            sampled.append(p)
            last_kept_ts = p["ts"]

    total_dist = sum(haversine_km(a["lat"], a["lng"], b["lat"], b["lng"]) for a, b in zip(sampled, sampled[1:]))
    dur_sec = (sampled[-1]["ts"] - sampled[0]["ts"]).total_seconds() if len(sampled) > 1 else 0
    moving_spds = [float(p.get("speed") or 0) for p in sampled if float(p.get("speed") or 0) > 0]
    avg_spd = round(sum(moving_spds) / len(moving_spds)) if moving_spds else 0
    max_spd = round(max((float(p.get("speed") or 0) for p in sampled), default=0))
    total_fuel = round(float(lv.get("fuel_level_liters") or (sampled[-1].get("fuel") if sampled else 0) or 0), 1)

    rows = []
    prev_fuel = None
    for idx, p in enumerate(sampled, 1):
        fl_raw = p.get("fuel")
        fl = float(fl_raw if fl_raw is not None else total_fuel)
        burn = round(max(0.0, prev_fuel - fl), 1) if prev_fuel is not None else 0.0
        total_start = round(prev_fuel, 1) if (prev_fuel is not None and burn > 0) else round(fl, 1)
        balance = round(max(0.0, total_start - burn), 1)
        prev_fuel = fl
        ts_str = p["ts"].strftime("%Y-%m-%d %H:%M:%S")
        area = p.get("area") or reverse_geocode(p["lat"], p["lng"])
        hdg = p.get("heading") if p.get("heading") is not None else (lv.get("heading") or 0)
        bat_v = p.get("battery_v") if p.get("battery_v") is not None else (lv.get("battery_voltage") or 4.093)
        rec = {
            "index": idx,
            "trip_id": p.get("trip_id"),
            "ts": ts_str,
            "area": area,
            "latitude": round(float(p["lat"]), 6),
            "longitude": round(float(p["lng"]), 6),
            "fuel_total_l": total_start,
            "fuel_burn_l": burn,
            "fuel_balance_l": balance,
            "speed_kmh": round(float(p.get("speed") or 0), 1),
            "heading": round(float(hdg), 1),
            "ignition": int(p.get("ignition") or 0),
            "battery_v": round(float(bat_v), 3),
        }
        if search:
            q = search.lower()
            if q not in rec["area"].lower() and q not in rec["ts"].lower() and q not in str(rec["speed_kmh"]) and q not in str(rec.get("trip_id") or "").lower():
                continue
        rows.append(rec)

    rows.reverse()
    total = len(rows)
    start_i = max(0, (page - 1) * page_size)
    page_rows = rows[start_i : start_i + page_size]

    trips_meta = [
        {
            "trip_id": t_obj.get("trip_id"),
            "status": t_obj.get("status") or ("In Progress" if not t_obj.get("trip_end") else "Completed"),
            "from_area": (t_obj.get("start_location") or "Origin").split(",")[0],
            "to_area": (t_obj.get("end_location") or "Destination").split(",")[0],
        }
        for t_obj in reversed(all_trips)
    ]

    return {
        "vehicle_number": vn,
        "imei": v["gps"]["imei"],
        "online": state.device_health(vn).get("gps", {}).get("online", False),
        "summary": {
            "total_distance_km": round(total_dist, 1),
            "total_duration": _fmt_dur(dur_sec),
            "avg_speed": avg_spd,
            "max_speed": max_spd,
            "total_fuel_l": total_fuel,
            "satellites": int(lv.get("satellites") or 20),
        },
        "trips": trips_meta,
        "total": total,
        "page": page,
        "page_size": page_size,
        "records": page_rows,
    }


@router.get("/{vehicle_no}/tpms")
def vehicle_tpms(vehicle_no: str):
    v = _find_vehicle(vehicle_no)
    if not v:
        return {"error": "Vehicle not found"}
    vn = v["vehicle_number"]
    lv = state.latest.get(vn, {})
    tpms_cfg = v.get("tpms") or {"receiver_id": "SIM-TPMS-1", "tyres": ["FL", "FR", "RL", "RR"]}
    raw_tyres = lv.get("tpms") or []
    label_map = {
        "FL": "Front Left", "FR": "Front Right",
        "RL": "Rear Left", "RR": "Rear Right",
        "RL1": "Rear Left Outer", "RR1": "Rear Right Outer",
        "RL2": "Rear Left Inner", "RR2": "Rear Right Inner",
    }

    tyres = []
    if raw_tyres:
        for t in raw_tyres:
            pos = t.get("position", "FL")
            psi = round(float(t.get("pressure_psi") or 108), 1)
            temp = round(float(t.get("temperature_c") or 46), 1)
            st = "critical" if (psi < 90 or temp > 80) else ("warning" if (psi < config.TPMS_LOW_PSI or temp > config.TPMS_HIGH_TEMP_C) else "normal")
            tyres.append({
                "position": pos,
                "label": label_map.get(pos, pos),
                "pressure_psi": psi,
                "temperature_c": temp,
                "battery": t.get("battery", 100),
                "status": st,
                "leak": bool(t.get("leak")),
                "stale": bool(t.get("stale")),
            })
    else:
        default_tyres = (
            [("FL", 108, 45), ("FR", 109, 44), ("RL1", 110, 46), ("RR1", 109, 45), ("RL2", 108, 44), ("RR2", 110, 43)]
            if vn in ("TN05AB4567", "TN01SG7859")
            else [("FL", 108, 50), ("FR", 110, 47), ("RL", 110, 52), ("RR", 110, 41)]
        )
        for pos, psi, temp in default_tyres:
            tyres.append({
                "position": pos, "label": label_map.get(pos, pos),
                "pressure_psi": psi, "temperature_c": temp, "battery": 100,
                "status": "normal", "leak": False, "stale": False,
            })

    n_norm = sum(1 for t in tyres if t["status"] == "normal")
    n_warn = sum(1 for t in tyres if t["status"] == "warning")
    n_crit = sum(1 for t in tyres if t["status"] == "critical")
    avg_psi = round(sum(t["pressure_psi"] for t in tyres) / len(tyres), 1) if tyres else 0
    avg_temp = round(sum(t["temperature_c"] for t in tyres) / len(tyres), 1) if tyres else 0

    now = state.now_ist()
    trend_labels = [(now - timedelta(hours=5 - i)).strftime("%I:00 %p") for i in range(6)]
    trend = []
    for i, lbl in enumerate(trend_labels):
        row = {"time": lbl}
        for j, t in enumerate(tyres):
            row[t["position"]] = round(t["pressure_psi"] + math.sin(i + j) * 0.6, 1)
        trend.append(row)

    alerts = [e for e in list(state.vehicle_events.get(vn, [])) if "tpms" in str(e.get("event_type", "")).lower()][:5]

    return {
        "vehicle_number": vn,
        "receiver_id": tpms_cfg.get("receiver_id", "SIM-TPMS-1"),
        "serial": f"SIM{v['gps']['imei'][-10:]}",
        "online": state.device_health(vn).get("tpms", {}).get("online", True),
        "tyre_count": len(tyres),
        "normal_count": n_norm,
        "warning_count": n_warn,
        "critical_count": n_crit,
        "avg_pressure_psi": avg_psi,
        "avg_temp_c": avg_temp,
        "tyres": tyres,
        "pressure_trend": trend,
        "alerts": alerts,
    }


@router.get("/{vehicle_no}/trip-tracking")
def trip_tracking(vehicle_no: str, trip_id: str | None = None):
    v = _find_vehicle(vehicle_no)
    if not v:
        return {"error": "Vehicle not found"}
    vn = v["vehicle_number"]
    lv = state.latest.get(vn, {})
    health = state.device_health(vn)
    trips = _all_trips(vn)
    spd = float(lv.get("speed") or 0)
    ign = int(lv.get("ignition") or 0)
    elock = lv.get("elock") or {}
    tpms_list = lv.get("tpms") or []
    tpms_ok = all(float(t.get("pressure_psi") or 105) >= config.TPMS_LOW_PSI for t in tpms_list) if tpms_list else True
    driver_str = f"{v['driver'][1]} ({v['driver'][0]})"

    def _serialize_trip(t_obj, is_active: bool):
        tid = t_obj.get("trip_id") or f"TRP-{vn}-001"
        t_coords = list(t_obj.get("coordinates") or [])
        if not t_coords and is_active:
            pts = list(state.points.get(vn, []))
            t_coords = [[float(p["lat"]), float(p["lng"])] for p in pts[-40:]]
        if not t_coords:
            if vn in ("TN05AB4567", "TN01SG7859"):
                t_coords = [list(c) for c in fleet.ROUTES.get(v.get("route", "CBE-TUP"), [(11.0168, 76.9558)])]
            elif lv.get("latitude") is not None and lv.get("longitude") is not None:
                t_coords = [[float(lv["latitude"]), float(lv["longitude"])]]
        t_evs = list(t_obj.get("events") or [])
        if not t_evs:
            t_evs.append({"title": "Trip Started", "badge": None, "ts": t_obj.get("trip_start"), "location": t_obj.get("start_location") or "Origin", "color": "green"})
        if is_active:
            has_motion = any(e.get("title") in ("In Motion", "Stationary") for e in t_evs)
            if not has_motion:
                t_evs.append({"title": "In Motion" if spd > 2 else "Stationary", "badge": f"{round(spd)} km/h", "ts": lv.get("last_updated") or state.fmt(state.now_ist()), "location": lv.get("area") or "En Route", "color": "blue"})
        return {
            "trip_id": tid,
            "status": t_obj.get("status") or ("In Progress" if is_active else "Completed"),
            "trip_start": t_obj.get("trip_start") or state.fmt(state.now_ist()),
            "trip_end": t_obj.get("trip_end"),
            "running_time": t_obj.get("trip_duration") or "0m",
            "distance_km": round(float(t_obj.get("distance") or t_obj.get("total_distance_km") or 0), 1),
            "avg_speed": round(float(t_obj.get("average_speed") or t_obj.get("avg_speed_kmh") or 0)),
            "max_speed": round(float(t_obj.get("max_speed") or t_obj.get("max_speed_kmh") or 0)),
            "from_area": (t_obj.get("start_location") or (lv.get("area") or "Origin")).split(",")[0],
            "to_area": (t_obj.get("end_location") or "Destination").split(",")[0],
            "engine_on_time": t_obj.get("trip_duration") or "0m",
            "driver": driver_str,
            "events": t_evs,
            "route_coordinates": t_coords,
        }

    serialized_trips = []
    for t_obj in reversed(trips):
        is_act = (t_obj.get("status") == "In Progress")
        serialized_trips.append(_serialize_trip(t_obj, is_act))

    if serialized_trips:
        selected = next((x for x in serialized_trips if trip_id and x["trip_id"] == trip_id), None)
        if not selected:
            selected = next((x for x in serialized_trips if x["status"] == "In Progress"), serialized_trips[0])
        active_trip_out = {k: selected[k] for k in ("trip_id", "status", "trip_start", "running_time", "distance_km", "avg_speed", "max_speed", "from_area", "to_area", "engine_on_time", "driver")}
        events_out = selected["events"]
        route_coords = selected["route_coordinates"]
    else:
        pts = list(state.points.get(vn, []))
        route_coords = [[float(p["lat"]), float(p["lng"])] for p in pts[-40:]]
        if not route_coords:
            if vn in ("TN05AB4567", "TN01SG7859"):
                route_coords = [list(c) for c in fleet.ROUTES.get(v.get("route", "CBE-TUP"), [(11.0168, 76.9558)])]
            elif lv.get("latitude") is not None and lv.get("longitude") is not None:
                route_coords = [[float(lv["latitude"]), float(lv["longitude"])]]
        active_trip_out = {
            "trip_id": f"TRP-{vn}-001", "status": "In Progress", "trip_start": state.fmt(state.now_ist()),
            "running_time": "0m", "distance_km": 0.0, "avg_speed": 0, "max_speed": 0,
            "from_area": lv.get("area") or "Origin", "to_area": "Destination",
            "engine_on_time": "0m", "driver": driver_str,
        }
        events_out = [{"title": "In Motion" if spd > 2 else "Stationary", "badge": f"{round(spd)} km/h", "ts": lv.get("last_updated") or state.fmt(state.now_ist()), "location": lv.get("area") or "En Route", "color": "blue"}]

    return {
        "vehicle_number": vn,
        "label": _vehicle_label(vn),
        "status": "Running" if spd > 2 else ("Idle" if ign else "Stopped"),
        "device_count": len(_device_tags(v)),
        "simulated": state.device_src.get(vn, {}).get("gps", "simulator") == "simulator",
        "metrics": {
            "current_speed": round(spd, 1),
            "ignition": ign,
            "fuel_level_pct": round(float(lv.get("fuel_level_percent") or 0), 1),
            "gps_signal": "Strong" if health.get("gps", {}).get("online", False) else "Weak",
            "odometer_km": round(float(lv.get("odometer") or 125021)),
            "last_update": "2 seconds",
        },
        "trip": active_trip_out,
        "trips": serialized_trips,
        "live_status": {
            "ignition": "ON" if ign else "OFF",
            "engine": "Running" if ign else "Off",
            "gps": "Strong" if health.get("gps", {}).get("online", False) else "Offline",
            "fuel_pct": f"{round(float(lv.get('fuel_level_percent') or 0))}%",
            "battery_v": f"{round(float(lv.get('external_voltage') or 12.6), 1)} V",
            "temp": "Normal" if float(lv.get("dallas_temperature_c") or 27) < 40 else "High",
            "elock": "Closed" if elock.get("shackle_close", 1) else "Open",
            "tpms": "OK" if tpms_ok else "Alert",
        },
        "events": events_out,
        "route_coordinates": route_coords,
    }


def _seed_demo_vehicles():
    """Populate realistic demo telemetry, track points, and trips for seeded demo vehicles."""
    import time
    now_ist = state.now_ist()
    now_ep = time.time()
    specs = {
        "TN05AB4567": {
            "route": "CBE-TUP",
            "areas": [
                "Gandhipuram, Coimbatore, Tamil Nadu",
                "Neelambur Bypass, Coimbatore, Tamil Nadu",
                "Karumathampatti, Coimbatore, Tamil Nadu",
                "Avinashi NH544, Tiruppur, Tamil Nadu",
                "Perumanallur, Tiruppur, Tamil Nadu",
                "Tiruppur Textile Hub, Tiruppur, Tamil Nadu",
            ],
            "speed": 48.5, "heading": 72.0, "fuel_l": 245.0, "tank_l": 350.0,
            "odometer": 148210.4, "ext_v": 25.4, "bat_v": 4.120, "temp_c": 26.8,
        },
        "TN01SG7859": {
            "route": "CHN-VLR",
            "areas": [
                "Koyambedu, Chennai, Tamil Nadu",
                "Poonamallee NH48, Chennai, Tamil Nadu",
                "Sriperumbudur, Kanchipuram, Tamil Nadu",
                "Kanchipuram Bypass, Tamil Nadu",
                "Ranipet Industrial Estate, Tamil Nadu",
                "Vellore Bypass, Vellore, Tamil Nadu",
            ],
            "speed": 54.2, "heading": 265.0, "fuel_l": 296.0, "tank_l": 400.0,
            "odometer": 96450.8, "ext_v": 24.8, "bat_v": 4.085, "temp_c": 28.4,
        },
    }
    for vn, cfg in specs.items():
        if vn in state.latest and state.points.get(vn):
            continue
        coords = fleet.ROUTES.get(cfg["route"], [(11.0168, 76.9558)])
        areas = cfg["areas"]
        pts = []
        n = len(coords)
        for i, (lat, lng) in enumerate(coords):
            ts = now_ist - timedelta(minutes=(n - 1 - i) * 14)
            fl = round(cfg["fuel_l"] + (n - 1 - i) * 3.2, 1)
            spd = cfg["speed"] if i == n - 1 else round(38.0 + (i % 3) * 9.5, 1)
            pts.append({
                "ts": ts,
                "lat": lat,
                "lng": lng,
                "latitude": lat,
                "longitude": lng,
                "speed": spd,
                "ignition": 1,
                "movement": 1 if spd > 2 else 0,
                "heading": cfg["heading"],
                "fuel": fl,
                "battery_v": cfg["bat_v"],
                "area": areas[i % len(areas)],
            })
        state.points[vn].extend(pts)
        last_lat, last_lng = coords[-1]
        last_area = areas[-1]
        pct = round((cfg["fuel_l"] / cfg["tank_l"]) * 100.0, 2)
        state.latest[vn] = {
            "latitude": last_lat,
            "longitude": last_lng,
            "altitude": 312.0,
            "heading": cfg["heading"],
            "speed": cfg["speed"],
            "ignition": 1,
            "movement": 1,
            "fuel_level_liters": cfg["fuel_l"],
            "fuel_level_percent": pct,
            "fuel_temp": 29.5,
            "satellites": 17,
            "gsm_signal": 5,
            "battery_pct": 100,
            "battery_voltage": cfg["bat_v"],
            "external_voltage": cfg["ext_v"],
            "odometer": cfg["odometer"],
            "dallas_temperature_c": cfg["temp_c"],
            "area": last_area,
            "last_updated": state.fmt(now_ist),
        }
        for dev in ("gps", "fuel", "tpms", "elock", "dashcam"):
            state.device_seen[vn][dev] = now_ep
            state.device_src[vn][dev] = "demo"
        state.open_trip[vn] = {
            "trip_id": f"TRIP-{vn}-002",
            "pts": pts,
            "events": [
                {"title": "Trip Started", "badge": None, "ts": state.fmt(pts[0]["ts"]), "location": areas[0], "color": "green"},
                {"title": "In Motion", "badge": f"{round(cfg['speed'])} km/h", "ts": state.fmt(now_ist), "location": last_area, "color": "blue"},
            ],
        }
        if not state.trips.get(vn):
            t1_start = now_ist - timedelta(hours=6, minutes=20)
            t1_end = now_ist - timedelta(hours=4, minutes=35)
            state.trips[vn] = [
                {
                    "trip_id": f"TRP-{vn}-001",
                    "trip_start": state.fmt(t1_start),
                    "trip_end": state.fmt(t1_end),
                    "trip_duration": "1h 45m",
                    "distance": 62.4,
                    "average_speed": 42.0,
                    "max_speed": 68.0,
                    "start_location": areas[0],
                    "end_location": areas[-1],
                    "status": "Completed",
                    "coordinates": [[round(c[0], 6), round(c[1], 6)] for c in coords],
                    "events": [
                        {"title": "Trip Started", "badge": None, "ts": state.fmt(t1_start), "location": areas[0], "color": "green"},
                        {"title": "In Motion", "badge": "48 km/h", "ts": state.fmt(t1_start + timedelta(minutes=35)), "location": areas[min(2, len(areas) - 1)], "color": "blue"},
                        {"title": "Trip Completed", "badge": "62.4 km", "ts": state.fmt(t1_end), "location": areas[-1], "color": "green"},
                    ],
                }
            ]


_seed_demo_vehicles()
