"""Dummy data for the other dashboard tabs (HRMS, Transport, Compliance, FMS, TMS, WMS, Fuel).

Mock only — no production calls. Vehicle numbers, drivers and live positions come from the
simulated fleet so every screen tells the same story. Mounted at /iot/dash/*.
"""
import random
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter

import config
import fleet
from store import state

router = APIRouter(prefix="/iot/dash")
IST = timezone(timedelta(hours=5, minutes=30))
CLIENTS = ["Demo Client A", "Demo Client B", "Demo Client C", "Demo Client D", "Demo Client E"]
BRANCHES = ["Chennai Branch", "Coimbatore Branch", "Bengaluru Branch"]
ROUTE_PAIRS = [("Chennai", "Tiruchirappalli"), ("Chennai", "Salem"), ("Coimbatore", "Tiruppur"), ("Chennai", "Vellore"),
               ("Madurai", "Tiruchirappalli"), ("Bengaluru", "Hosur"), ("Salem", "Erode"), ("Chennai", "Puducherry"),
               ("Bengaluru", "Mysuru"), ("Madurai", "Thoothukudi"), ("Chennai", "Nellore"), ("Hyderabad", "Kurnool")]


def _rng(tag):
    return random.Random(f"{tag}-{datetime.now(IST).strftime('%Y%m%d')}")


def _now():
    return datetime.now(IST)


def _vehicles():
    return [v["vehicle_number"] for v in fleet.VEHICLES]


def _months(n=6):
    d = _now().replace(day=1)
    out = []
    for _ in range(n):
        out.append(d.strftime("%b %Y"))
        d = (d - timedelta(days=1)).replace(day=1)
    return out[::-1]


STATUS_COLORS = {"On trip": "#3b82f6", "Available": "#16a34a", "Idle": "#d97706", "In service": "#475569", "Breakdown": "#dc2626"}
STATUS_NOTE = {"On trip": "Moving on assigned trip", "Available": "Ready for next load", "Idle": "Idle — consider reassigning",
               "In service": "At workshop — PM service", "Breakdown": "Breakdown reported — recovery in progress"}


def _fleet_status():
    """Every vehicle gets exactly one status. All counts and lists on FMS/TMS come from here."""
    r = _rng("fleet-status")
    out = []
    for i, v in enumerate(fleet.VEHICLES):
        vn = v["vehicle_number"]
        lv = state.latest.get(vn, {})
        st = lv.get("status") or "stopped"
        out.append({"vehicle": vn, "model": f"Teltonika {v['gps']['model']}", "driver": v["driver"][1], "branch": BRANCHES[i % 3],
                    "location": lv.get("area") or "—", "speed": lv.get("speed", 0), "live": st,
                    "status": "On trip" if st == "moving" else "Idle" if st == "idle" else None,
                    "unused_days": r.randint(1, 4), "last_trip": "Today" if st != "offline" else f"{r.randint(2, 9)} days ago"})
    for x in out:
        if x["vehicle"] in fleet.WORKSHOP:
            x["status"] = fleet.WORKSHOP[x["vehicle"]]
        elif x["status"] is None:
            x["status"] = "Available"
    for x in out:
        x["note"] = STATUS_NOTE[x["status"]]
    return out


@router.get("/hrms")
def hrms():
    r = _rng("hrms")
    now = _now()
    drivers = [v["driver"][1] for v in fleet.VEHICLES]
    queries = [{"id": f"HRQ-{now.year}-{9 - i:05d}", "title": t, "by": drivers[i % len(drivers)], "category": c,
                "date": (now - timedelta(days=i * 3 + 1)).strftime("%d-%m-%Y"), "status": "OPEN"}
               for i, (t, c) in enumerate([("Payslip missing for this month", "Payslip"), ("Previous Month Payslip Required", "Payslip"),
                                          ("Leave balance not updated", "Leave"), ("Bata allowance clarification", "Allowance")])]
    return {
        "open_disciplinary": r.randint(0, 2), "open_queries": len(queries) + r.randint(3, 6),
        "portal_users": r.randint(8, 14), "total_staff": 20 + len(drivers),
        "queries": queries,
        "announcements": [
            {"title": "Safety Week — Defensive Driving Refresher", "posted": (now - timedelta(days=2)).strftime("%Y-%m-%d"),
             "body": "Dear Team, all drivers must attend the defensive driving refresher at the Chennai yard this Saturday 9 AM. Attendance will be recorded."},
            {"title": "Monday Holiday", "posted": (now - timedelta(days=6)).strftime("%Y-%m-%d"), "body": "There will be holiday on this Monday."},
            {"title": "New TPMS sensors fitted on heavy trucks", "posted": (now - timedelta(days=10)).strftime("%Y-%m-%d"),
             "body": "Tyre pressure alerts will now appear in Fleet Command. Report any low-pressure alert to the workshop immediately."},
        ],
    }


STATUS_LABEL = {"draft": "Draft", "booked": "Booked", "trip_started": "Trip Started", "trip_completed": "Trip Completed",
                "pod_uploaded": "POD Uploaded", "pod_verified": "POD Verified", "completed": "Completed"}
MATERIALS = ["Frozen Foods", "Dairy Products", "FMCG Cartons", "Pharma (2-8°C)", "Agro Produce", "Packaged Water", "Auto Parts"]


def _bookings():
    """One consistent set of dummy bookings. Tile counts on Transport/TMS are computed from this list,
    so clicking a tile always shows exactly that many bookings."""
    r = _rng("bookings")
    now = _now()
    overall = {"draft": r.randint(2, 6), "booked": r.randint(8, 14), "trip_started": r.randint(6, 12), "trip_completed": r.randint(120, 180),
               "pod_uploaded": r.randint(60, 90), "pod_verified": r.randint(40, 70), "completed": r.randint(30, 50)}
    today_n = {"draft": r.randint(0, 3), "booked": r.randint(2, 6), "trip_started": r.randint(3, 8), "trip_completed": r.randint(2, 6),
               "pod_uploaded": r.randint(1, 4), "pod_verified": r.randint(0, 3), "completed": r.randint(0, 3)}
    out, seq = [], 200
    for st, n in overall.items():
        for i in range(n):
            seq += 1
            is_today = i < min(today_n[st], n)
            created = now - timedelta(minutes=r.randint(10, 600)) if is_today else now - timedelta(days=r.randint(1, 60), hours=r.randint(0, 23))
            a, b = ROUTE_PAIRS[r.randrange(len(ROUTE_PAIRS))]
            v = fleet.VEHICLES[r.randrange(len(fleet.VEHICLES))] if st != "draft" else None
            pickup = created + timedelta(hours=r.randint(2, 20))
            out.append({"booking_no": f"FTL/MFT/{seq:05d}", "booking_type": r.choice(["FTL", "FTL", "LTL"]),
                        "status_key": st, "status": STATUS_LABEL[st], "today": is_today,
                        "created": created.strftime("%d %b %Y, %H:%M"), "created_ts": created.timestamp(),
                        "client": CLIENTS[r.randrange(len(CLIENTS))], "from": a, "to": b,
                        "material": r.choice(MATERIALS), "weight_tons": round(r.uniform(4, 24), 1),
                        "vehicle": v["vehicle_number"] if v else "—", "driver": v["driver"][1] if v else "—",
                        "pickup": pickup.strftime("%d %b, %H:%M"), "eta": (pickup + timedelta(hours=r.randint(4, 30))).strftime("%d %b, %H:%M"),
                        "pod_no": f"POD-{seq:05d}" if st in ("pod_uploaded", "pod_verified", "completed") else "—",
                        "created_by": r.choice(["ops.chennai", "ops.coimbatore", "ops.bengaluru"])})
    out.sort(key=lambda x: -x["created_ts"])
    return out


@router.get("/bookings")
def bookings(status: str = "", scope: str = "overall"):
    rows = [b for b in _bookings() if (not status or b["status_key"] == status) and (scope != "today" or b["today"])]
    return {"status": STATUS_LABEL.get(status, "All"), "scope": scope, "count": len(rows), "rows": rows}


@router.get("/transport")
def transport():
    r = _rng("transport")
    months = _months(6)
    bk = _bookings()
    overall = {k: sum(1 for b in bk if b["status_key"] == k) for k in STATUS_LABEL}
    today = {k: sum(1 for b in bk if b["status_key"] == k and b["today"]) for k in STATUS_LABEL}
    return {
        "today": today, "overall": overall,
        "revenue_vs_cost": [{"month": m, "revenue": r.randint(380, 620) * 1000, "cost": r.randint(250, 420) * 1000} for m in months],
        "monthly_tonnage": [{"month": m, "tonnes": r.randint(900, 2400)} for m in months],
        "booking_distribution": [{"status": STATUS_LABEL[k], "key": k, "count": overall[k], "pct": 0}
                                 for k in sorted(overall, key=lambda k: -overall[k])],
        "freight_revenue": [{"month": m, "amount": r.randint(400, 700) * 1000} for m in months],
        "last_updated": _now().strftime("%H:%M:%S"),
    }


@router.get("/compliance")
def compliance():
    r = _rng("compliance")
    now = _now()
    docs = ["RC Book", "Insurance", "Fitness Certificate", "Permit", "Pollution (PUC)", "Road Tax"]
    vehicle_docs, driver_docs = [], []
    for i, v in enumerate(fleet.VEHICLES):
        for d in docs:
            days = r.randint(-20, 400)
            vehicle_docs.append({"vehicle": v["vehicle_number"], "vehicle_label": v["gps"]["model"], "document": d,
                                 "expiry": (now + timedelta(days=days)).strftime("%d %b %Y"), "days": days,
                                 "status": "Expired" if days < 0 else "Due Soon" if days <= 30 else "Valid",
                                 "created_by": "Administrator", "created_at": (now - timedelta(days=200 + i)).strftime("%d %b %Y, %H:%M"),
                                 "modified_by": "fleet.admin@hauloop.local", "modified_at": (now - timedelta(days=i)).strftime("%d %b %Y, %H:%M")})
        for d in ["Driving Licence", "Medical Certificate", "Hazmat Endorsement"]:
            days = r.randint(-10, 500)
            driver_docs.append({"driver": v["driver"][1], "vehicle": v["vehicle_number"], "document": d,
                                "expiry": (now + timedelta(days=days)).strftime("%d %b %Y"), "days": days,
                                "status": "Expired" if days < 0 else "Due Soon" if days <= 30 else "Valid"})
    allds = vehicle_docs + driver_docs
    return {"company": config.COMPANY, "vehicle_docs": vehicle_docs, "driver_docs": driver_docs,
            "penalties": [{"vehicle": fleet.VEHICLES[2]["vehicle_number"], "notice": "AARTO-2026-1182", "offence": "Overspeed 92 km/h in 80 zone",
                           "amount": 1500, "status": "Unpaid", "date": (now - timedelta(days=9)).strftime("%d %b %Y")}],
            "expired": [d for d in allds if d["status"] == "Expired"], "due_soon": [d for d in allds if d["status"] == "Due Soon"],
            "counts": {"expired": sum(d["status"] == "Expired" for d in allds), "due_soon": sum(d["status"] == "Due Soon" for d in allds),
                       "valid": sum(d["status"] == "Valid" for d in allds)}}


@router.get("/fms")
def fms():
    r = _rng("fms")
    now = _now()
    vs = _vehicles()
    svc_types = ["Air Brake System Service", "Clutch Inspection & Adjustment", "Commercial Service", "Engine Oil Change",
                 "AdBlue / DEF Refill (SCR System)", "Air Filter Replacement", "Gearbox / Transmission Service", "Wheel Alignment"]

    def card(i, due_offset, status):
        v = vs[i % len(vs)]
        due = now + timedelta(days=due_offset)
        return {"vehicle": v, "service": svc_types[i % len(svc_types)], "due": due.strftime("%a %d %b"), "due_offset": due_offset,
                "km": f"{r.randint(1, 240) * 1000:,} km", "cost": r.choice([200, 2350, 2500, 3450, 3580, 4500, 9000]), "status": status}
    overdue = [card(i, -r.randint(3, 35), "Draft") for i in range(9)]
    this_week = [card(i + 3, r.randint(0, 6), "Draft") for i in range(7)]
    next_week = [card(i + 5, r.randint(7, 13), "Draft" if i else "Job card raised") for i in range(4)]
    later = [card(i + 7, r.randint(14, 30), "Job card raised" if i == 0 else "Draft") for i in range(3)]
    fs = _fleet_status()
    live = [{"vehicle": x["vehicle"], "lat": state.latest[x["vehicle"]]["latitude"], "lng": state.latest[x["vehicle"]]["longitude"],
             "speed": x["speed"], "status": x["live"]} for x in fs if state.latest.get(x["vehicle"], {}).get("latitude")]
    n = len(vs)
    cnt = {k: sum(1 for x in fs if x["status"] == k) for k in STATUS_COLORS}
    on_trip, available, idle, in_service = cnt["On trip"], cnt["Available"], cnt["Idle"], cnt["In service"]
    moving = sum(1 for x in live if x["status"] == "moving")
    days = [{"dow": (now + timedelta(days=i)).strftime("%a").upper(), "day": (now + timedelta(days=i)).day,
             "count": r.randint(0, 4) if i < 7 else r.randint(0, 2)} for i in range(14)]
    return {
        "updated": "Updated just now", "fleet_size": n, "fleet_breakdown": f"{on_trip} on trip · {available} available · {idle} idle · {in_service} in service",
        "due_for_service": len(overdue) + len(this_week), "overdue": len(overdue), "open_job_cards": r.randint(6, 16), "open_incidents": r.randint(2, 5),
        "status": [{"label": k, "count": cnt[k], "color": c} for k, c in STATUS_COLORS.items()],
        "status_vehicles": {k: [x for x in fs if x["status"] == k] for k in STATUS_COLORS},
        "idle_vehicles": [x for x in fs if x["status"] == "Idle"],
        "calendar": days, "overdue_cards": overdue, "this_week": this_week, "next_week": next_week, "later": later,
        "no_pm": vs[-4:],
        "live": live, "map_counts": {"moving": moving, "idle": sum(1 for x in live if x["status"] == "idle"), "stopped": sum(1 for x in live if x["status"] == "stopped"), "offline": n - len(live)},
        "attention": [{"type": "BREAKDOWN", "ref": f"BD-{now.year}-0008{6 - i}", "vehicle": vs[i], "note": "High · Draft"} for i in range(2)] +
                     [{"type": "PM OVERDUE", "ref": c["vehicle"], "vehicle": c["vehicle"], "note": f"{-c['due_offset']} days late"} for c in overdue[:5]],
        "at_risk": [{"vehicle": x["vehicle"], "risk": "Breakdown" if x["status"] == "Breakdown" else "Workshop", "detail": x["note"]} for x in fs if x["status"] in ("Breakdown", "In service")] +
                   [{"vehicle": c["vehicle"], "risk": "PM overdue", "detail": f"{-c['due_offset']} days late — {c['service']}"} for c in overdue[:3]],
        "insights": [f"{on_trip} of {n} vehicles are on trip right now — utilisation {round(100 * on_trip / max(1, n))}%.",
                     f"{len(overdue)} services are overdue; booking them this week avoids breakdown risk.",
                     f"{idle} vehicles are idling with engine on — check for fuel wastage.",
                     f"{cnt['In service'] + cnt['Breakdown']} vehicles are off-road (workshop / breakdown)."],
        "job_cards": {"draft": 1, "pending": 5, "approved": 3, "in_progress": 7, "completed": 8},
        "incident_score": {"score": 75, "incidents": 5, "open": 5, "per10": 1.9},
        "inspections": {"pass_rate": 100, "passed": 6, "failed": 0, "awaiting": 3},
    }


@router.get("/tms")
def tms():
    r = _rng("tms")
    now = _now()
    vs = _vehicles()
    fs = _fleet_status()
    loads = []
    for i in range(40):
        a, b = ROUTE_PAIRS[i % len(ROUTE_PAIRS)]
        promised = now - timedelta(days=r.randint(0, 25), hours=r.randint(0, 20))
        delivered = promised + timedelta(hours=r.randint(-10, 8))
        loads.append({"booking": f"FTL/MFT/{940 + i:05d}", "client": CLIENTS[i % len(CLIENTS)], "from": a, "to": b,
                      "truck": vs[i % len(vs)], "driver": fleet.VEHICLES[i % len(vs)]["driver"][1],
                      "promised": promised.strftime("%d %b, %H:%M"), "delivered": delivered.strftime("%d %b, %H:%M"),
                      "status": "Late" if delivered > promised + timedelta(hours=4) else ("Delivered" if i % 10 else ("At risk" if i % 20 else "On track")),
                      "amount": r.randint(18, 75) * 1000, "waiting_days": r.randint(1, 55)})
    late = sum(1 for l in loads if l["status"] == "Late")
    routes = {}
    for l in loads:
        k = f"{l['from']} → {l['to']}"
        routes.setdefault(k, {"route": k, "loads": 0, "ontime": 0, "revenue": 0, "client": l["client"]})
        routes[k]["loads"] += 1
        routes[k]["ontime"] += l["status"] != "Late"
        routes[k]["revenue"] += l["amount"]
    clients = {}
    for l in loads:
        c = clients.setdefault(l["client"], {"client": l["client"], "booked": 0, "open": 0, "ontime": 0, "revenue": 0, "last": l["promised"]})
        c["booked"] += 1
        c["ontime"] += l["status"] != "Late"
        c["revenue"] += l["amount"]
        c["open"] += l["status"] == "On track"
    rev = sum(l["amount"] for l in loads)
    return {
        "period": f"{(now - timedelta(days=29)).strftime('%d %b %Y')} — {now.strftime('%d %b %Y')}",
        "kpi": {"on_promise": round(100 * (len(loads) - late) / len(loads), 1), "loads_delivered": len(loads), "revenue": rev,
                "cash_overdue": r.randint(40, 120) * 1000, "own_on_trip": sum(1 for x in fs if x["status"] == "On trip"),
                "own_total": len(vs)},
        "order_to_cash": [{"label": "Booked, not picked", "amount": r.randint(50, 150) * 1000, "sub": f"{r.randint(2, 6)} loads", "color": "#64748b"},
                          {"label": "On the road", "amount": r.randint(150, 300) * 1000, "sub": f"{r.randint(3, 8)} trips", "color": "#3b82f6"},
                          {"label": "Delivered, no POD", "amount": r.randint(200, 400) * 1000, "sub": "12 loads · oldest 55 d", "color": "#d97706"},
                          {"label": "POD received", "amount": r.randint(100, 250) * 1000, "sub": "4 loads · 2 invoiced", "color": "#0ea5e9"},
                          {"label": "Invoiced, not due", "amount": r.randint(300, 600) * 1000, "sub": "9 invoices", "color": "#16a34a"},
                          {"label": "Overdue", "amount": r.randint(40, 120) * 1000, "sub": "3 invoices", "color": "#dc2626"}],
        "no_pod": sorted(loads, key=lambda l: -l["waiting_days"])[:10],
        "by_status": [{"key": k, "label": STATUS_LABEL[k], "count": sum(1 for b in _bookings() if b["status_key"] == k), "sub": sub}
                      for k, sub in [("draft", "Up to date"), ("booked", "All have a vehicle"), ("trip_started", "On time"), ("trip_completed", "Waiting for POD"),
                                     ("pod_uploaded", "To verify"), ("pod_verified", "To invoice"), ("completed", "Closed")]],
        "promise": {"delivered": sum(l["status"] == "Delivered" for l in loads), "on_track": sum(l["status"] == "On track" for l in loads),
                    "at_risk": sum(l["status"] == "At risk" for l in loads), "late": late},
        "loads": loads[:12], "all_loads": loads,
        "trucks": {"on_trip": sum(1 for x in fs if x["status"] == "On trip"), "available": sum(1 for x in fs if x["status"] == "Available"),
                   "own": len(vs), "hired": 0,
                   "available_list": [{"truck": x["vehicle"], "branch": x["branch"], "last_trip": x["last_trip"], "unused": f"{x['unused_days']} days"}
                                      for x in fs if x["status"] == "Available"]},
        "clients": sorted(clients.values(), key=lambda c: -c["revenue"]),
        "routes": sorted(routes.values(), key=lambda x: -x["loads"]),
    }


def _parts(r, keys, ranges):
    d = {k: r.randint(*rg) for k, rg in zip(keys, ranges)}
    d["total"] = sum(d.values())
    return d


@router.get("/wms")
def wms():
    r = _rng("wms")
    return {"warehouses": ["All Warehouses", "Chennai DC", "Coimbatore DC", "Bengaluru DC"],
            "pick": {"created": r.randint(10, 30), "started": r.randint(4, 12), "completed": r.randint(200, 400)},
            "outbound": {"pending_before": _parts(r, ["backlog", "within", "after"], [(0, 4), (1, 8), (0, 6)]),
                         "received_today": _parts(r, ["within", "after_today", "after_cutoff"], [(10, 30), (2, 10), (0, 6)]),
                         "dispatched_today": _parts(r, ["within", "after_today", "after_cutoff"], [(8, 30), (1, 8), (0, 4)]),
                         "total_pending": _parts(r, ["backlog", "within", "after"], [(0, 5), (4, 20), (0, 8)]),
                         "otd_pct": r.randint(86, 99), "no_action": r.randint(0, 6), "yet_to_pick": r.randint(2, 15), "shortfall": r.randint(0, 3),
                         "picked_not_dispatched": r.randint(1, 8), "cancelled": r.randint(0, 3)},
            "cutoff": "17:00"}


@router.get("/fuel")
def fuel():
    r = _rng("fuel")
    now = _now()
    depots = ["IOCL Avinashi Road", "HPCL Poonamallee", "BPCL Hosur Highway", "IOCL Melur", "Shell Sankagiri", "HPCL Jadcherla"]
    tx = []
    for i in range(36):
        v = fleet.VEHICLES[i % len(fleet.VEHICLES)]
        lit = r.randint(60, 260)
        price = round(r.uniform(89.5, 92.8), 2)
        tx.append({"date": (now - timedelta(days=i % 7, hours=r.randint(0, 20))).strftime("%d %b %Y %H:%M"), "vehicle": v["vehicle_number"],
                   "driver": v["driver"][1], "depot": depots[i % len(depots)], "product": r.choice(["Diesel", "Diesel", "Diesel", "AdBlue"]),
                   "litres": lit, "amount": round(lit * price), "price": price})
    days = [(now - timedelta(days=6 - i)).strftime("%d %b") for i in range(7)]
    daily = [{"date": d, "amount": sum(t["amount"] for t in tx if t["date"].startswith(d))} for d in days]
    by_v, by_d, by_p = {}, {}, {}
    for t in tx:
        by_v[t["vehicle"]] = by_v.get(t["vehicle"], 0) + t["litres"]
        by_d[t["depot"]] = by_d.get(t["depot"], 0) + t["litres"]
        by_p[t["product"]] = by_p.get(t["product"], 0) + t["amount"]
    total = sum(t["amount"] for t in tx)
    litres = sum(t["litres"] for t in tx)
    return {"range": f"{(now - timedelta(days=6)).strftime('%d/%m/%Y')} - {now.strftime('%d/%m/%Y')}",
            "kpi": {"total_spend": total, "litres": litres, "avg_price": round(total / litres, 2), "vehicles": len(by_v)},
            "daily": daily, "top_vehicles": sorted([{"label": k, "value": v} for k, v in by_v.items()], key=lambda x: -x["value"])[:5],
            "products": [{"label": k, "value": v} for k, v in by_p.items()],
            "top_depots": sorted([{"label": k, "value": v} for k, v in by_d.items()], key=lambda x: -x["value"]),
            "transactions": tx[:12], "all_transactions": tx,
            "vehicles": sorted([{"vehicle": k, "litres": v, "fills": sum(1 for t in tx if t["vehicle"] == k)} for k, v in by_v.items()], key=lambda x: -x["litres"]),
            "drivers": sorted([{"driver": v["driver"][1], "vehicle": v["vehicle_number"], "litres": by_v.get(v["vehicle_number"], 0)} for v in fleet.VEHICLES], key=lambda x: -x["litres"])}


# ------------------------------------------------------------------ generic drill-down
def _so_rows(n, status, r):
    now = _now()
    return [{"so_no": f"SO-{now.strftime('%y%m')}-{1000 + i}", "customer": CLIENTS[r.randrange(len(CLIENTS))],
             "warehouse": r.choice(["Chennai DC", "Coimbatore DC", "Bengaluru DC"]), "lines": r.randint(1, 12),
             "qty": r.randint(10, 400), "created": (now - timedelta(hours=r.randint(1, 30))).strftime("%d %b, %H:%M"), "status": status} for i in range(n)]


@router.get("/detail")
def detail(kind: str):
    """Rows behind any number on the dummy dashboards. Row count always equals the number shown."""
    r = _rng("detail-" + kind)
    cols, rows, title = [], [], kind
    veh_cols = [("vehicle", "Vehicle"), ("model", "Model"), ("driver", "Driver"), ("branch", "Branch"), ("status", "Status"), ("location", "Location")]

    def veh_rows(filter_status=None):
        out = []
        for i, v in enumerate(fleet.VEHICLES):
            lv = state.latest.get(v["vehicle_number"], {})
            st = lv.get("status", "offline")
            if filter_status and st not in filter_status:
                continue
            out.append({"vehicle": v["vehicle_number"], "model": v["gps"]["model"], "driver": v["driver"][1], "branch": BRANCHES[i % 3],
                        "status": st.title(), "location": lv.get("area", "—")})
        return out

    if kind.startswith("fms_"):
        f = fms()
        if kind == "fms_fleet":
            title, cols, rows = "Fleet", veh_cols + [("note", "Good to know")], _fleet_status()
        elif kind in ("fms_due", "fms_overdue"):
            src = f["overdue_cards"] + ([] if kind == "fms_overdue" else f["this_week"])
            title = "Overdue services" if kind == "fms_overdue" else "Due for service"
            cols = [("vehicle", "Vehicle"), ("service", "Service"), ("due", "Due"), ("km", "At"), ("status", "Schedule")]
            rows = src
        elif kind == "fms_jobcards":
            title, cols = "Open job cards", [("jc", "Job Card"), ("vehicle", "Vehicle"), ("work", "Work"), ("priority", "Priority"), ("status", "Status")]
            rows = [{"jc": f"JC-{_now().year}-{630 + i:05d}", "vehicle": fleet.VEHICLES[i % len(fleet.VEHICLES)]["vehicle_number"],
                     "work": r.choice(["Brake pad replacement", "Clutch overhaul", "Tyre rotation", "AC repair", "Electrical fault"]),
                     "priority": r.choice(["High", "Medium", "Low"]), "status": r.choice(["Pending Approval", "Approved", "In Progress"])} for i in range(f["open_job_cards"])]
        elif kind == "fms_incidents":
            title, cols = "Open incidents", [("ref", "Incident"), ("vehicle", "Vehicle"), ("type", "Type"), ("severity", "Severity"), ("date", "Date")]
            rows = [{"ref": f"INC-{_now().year}-{80 + i:04d}", "vehicle": fleet.VEHICLES[i % len(fleet.VEHICLES)]["vehicle_number"],
                     "type": r.choice(["Breakdown", "Minor collision", "Tyre burst", "Overspeed"]), "severity": "Critical" if i == 0 else r.choice(["High", "Medium", "Low"]),
                     "date": (_now() - timedelta(days=r.randint(0, 20))).strftime("%d %b %Y")} for i in range(f["open_incidents"])]
        elif kind in ("fms_pm_all", "fms_week", "fms_next", "fms_later"):
            src = {"fms_pm_all": f["overdue_cards"] + f["this_week"] + f["next_week"] + f["later"], "fms_week": f["this_week"],
                   "fms_next": f["next_week"], "fms_later": f["later"]}[kind]
            title = {"fms_pm_all": "All PM schedules", "fms_week": "Services due this week", "fms_next": "Services due next week", "fms_later": "Services later this month"}[kind]
            cols = [("vehicle", "Vehicle"), ("service", "Service"), ("due", "Due"), ("km", "At"), ("status", "Schedule")]
            rows = src
        elif kind == "fms_no_pm":
            title, cols = "Vehicles without a PM schedule", veh_cols
            rows = [x for x in _fleet_status() if x["vehicle"] in f["no_pm"]]
        elif kind == "fms_inspections":
            ins = f["inspections"]
            title, cols = "Quality inspections", [("ref", "Inspection"), ("vehicle", "Vehicle"), ("type", "Type"), ("inspector", "Inspector"), ("date", "Date"), ("result", "Result")]
            res = ["Passed"] * ins["passed"] + ["Failed"] * ins["failed"] + ["Awaiting"] * ins["awaiting"]
            rows = [{"ref": f"QI-{_now().year}-{210 + i:04d}", "vehicle": fleet.VEHICLES[i % len(fleet.VEHICLES)]["vehicle_number"],
                     "type": r.choice(["Pre-trip", "Reefer unit", "Brake & tyre", "Body & seal"]), "inspector": r.choice(["Workshop A", "Workshop B", "Yard supervisor"]),
                     "date": (_now() - timedelta(days=i)).strftime("%d %b %Y"), "result": x} for i, x in enumerate(res)]
        elif kind == "fms_attention":
            title, cols = "Needs attention", [("type", "Type"), ("ref", "Reference"), ("vehicle", "Vehicle"), ("note", "Note")]
            rows = f["attention"]
        elif kind == "fms_atrisk":
            title, cols = "At-risk vehicles", [("vehicle", "Vehicle"), ("risk", "Risk"), ("detail", "Detail")]
            rows = f["at_risk"]
        elif kind.startswith("fms_status_"):
            lab = kind[len("fms_status_"):].replace("_", " ")
            key = next((k for k in STATUS_COLORS if k.lower() == lab), None)
            title, cols = f"{key} vehicles", veh_cols + [("note", "Good to know")]
            rows = f["status_vehicles"].get(key, [])
    elif kind.startswith("tms_"):
        bk = _bookings()
        bcols = [("booking_no", "Booking"), ("client", "Client"), ("from", "From"), ("to", "To"), ("vehicle", "Vehicle"), ("driver", "Driver"), ("status", "Status")]
        t = tms()
        if kind == "tms_delivered":
            title = "Loads delivered"
            cols = [("booking", "Booking"), ("client", "Client"), ("from", "From"), ("to", "To"), ("truck", "Truck"), ("driver", "Driver"), ("delivered", "Delivered"), ("status", "Status")]
            rows = t["all_loads"]
        elif kind.startswith("tms_promise"):
            want = kind[len("tms_promise_"):].replace("_", " ") if kind != "tms_promise" else ""
            title = f"Client promise — {want.title()}" if want else "Delivered on promise"
            cols = [("booking", "Booking"), ("client", "Client"), ("from", "From"), ("to", "To"), ("truck", "Truck"), ("promised", "Promised"), ("delivered", "Delivered"), ("status", "Status")]
            rows = [l for l in t["all_loads"] if not want or l["status"].lower() == want]
        elif kind in ("tms_ontrip", "tms_available"):
            want = "On trip" if kind == "tms_ontrip" else "Available"
            title, cols, rows = f"Own trucks — {want}", veh_cols, [x for x in _fleet_status() if x["status"] == want]
        elif kind in ("tms_revenue", "tms_overdue") or kind.startswith("tms_o2c_"):
            idx = int(kind.split("_")[-1]) if kind.startswith("tms_o2c_") else None
            label = t["order_to_cash"][idx]["label"] if idx is not None else ("Revenue" if kind == "tms_revenue" else "Cash overdue")
            n = int((t["order_to_cash"][idx]["sub"].split()[0]) if idx is not None else (len(t["loads"]) if kind == "tms_revenue" else 3))
            title, cols, rows = label, bcols, bk[:n]
    elif kind.startswith("wms_"):
        w = wms()
        key = kind[4:]
        o = w["outbound"]
        val = {"pick_created": w["pick"]["created"], "pick_started": w["pick"]["started"], "pick_completed": w["pick"]["completed"],
               "pending_before": o["pending_before"]["total"], "received_today": o["received_today"]["total"], "dispatched_today": o["dispatched_today"]["total"],
               "total_pending": o["total_pending"]["total"], "no_action": o["no_action"], "yet_to_pick": o["yet_to_pick"], "shortfall": o["shortfall"],
               "picked_not_dispatched": o["picked_not_dispatched"], "cancelled": o["cancelled"]}.get(key, 0)
        title = key.replace("_", " ").title()
        cols = [("so_no", "SO No"), ("customer", "Customer"), ("warehouse", "Warehouse"), ("lines", "Lines"), ("qty", "Qty"), ("created", "Created"), ("status", "Status")]
        rows = _so_rows(val, title, r)
    elif kind.startswith("hrms_"):
        h = hrms()
        if kind == "hrms_queries":
            title, cols = "Open queries", [("id", "Query"), ("title", "Subject"), ("by", "Raised By"), ("category", "Category"), ("date", "Date")]
            rows = h["queries"] + [{"id": f"HRQ-{_now().year}-{20 + i:05d}", "title": r.choice(["Salary advance request", "ID card reissue", "Shift change request"]),
                                    "by": fleet.VEHICLES[i % len(fleet.VEHICLES)]["driver"][1], "category": "General", "date": _now().strftime("%d-%m-%Y")}
                                   for i in range(h["open_queries"] - len(h["queries"]))]
        elif kind == "hrms_disciplinary":
            title, cols = "Open disciplinary cases", [("case", "Case"), ("employee", "Employee"), ("reason", "Reason"), ("stage", "Stage")]
            rows = [{"case": f"DC-{_now().year}-{i + 1:04d}", "employee": fleet.VEHICLES[i]["driver"][1], "reason": "Repeated overspeed alerts", "stage": "Investigation"} for i in range(h["open_disciplinary"])]
        elif kind == "hrms_users":
            title, cols = "Active portal users", [("user", "User"), ("role", "Role"), ("last", "Last login")]
            rows = [{"user": fleet.VEHICLES[i % len(fleet.VEHICLES)]["driver"][1], "role": "Driver", "last": f"{r.randint(1, 50)} min ago"} for i in range(h["portal_users"])]
    elif kind.startswith("fuel_"):
        f = fuel()
        if kind == "fuel_vehicles":
            title, cols, rows = "Fleet vehicles (fuel)", [("vehicle", "Vehicle"), ("fills", "Fills"), ("litres", "Litres")], f["vehicles"]
        else:
            title, cols = "Fuel transactions", [("date", "Date"), ("vehicle", "Vehicle"), ("driver", "Driver"), ("depot", "Depot"), ("product", "Product"),
                                                ("litres", "Litres"), ("price", "₹ / Litre"), ("amount_txt", "Amount")]
            for t in f["all_transactions"]:
                t["amount_txt"] = f"₹{t['amount']:,}"
            rows = f["all_transactions"]
    return {"title": title, "columns": [{"field": k, "header": h} for k, h in cols], "rows": rows, "count": len(rows)}


def _tms_loads():
    t = tms()
    return t["loads"]


# ---- Notifications panel (bell): read / unread / clear state kept in data/notifications_state.json ----
import json as _json
import os as _os
from fastapi import Body as _Body

_NFILE = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "data", "notifications_state.json")


def _nstate():
    try:
        d = _json.load(open(_NFILE))
    except (OSError, ValueError):
        d = {}
    return {"read": set(d.get("read", [])), "cleared": set(d.get("cleared", []))}


def _nsave(st):
    _os.makedirs(_os.path.dirname(_NFILE), exist_ok=True)
    keep = {e.get("name") for e in state.events}                     # forget ids that left the feed
    _json.dump({"read": sorted(st["read"] & keep), "cleared": sorted(st["cleared"] & keep)}, open(_NFILE, "w"))


_KIND = {"ignition_on": "Ignition On", "ignition_off": "Ignition Off", "overspeed": "Overspeed", "cam_eyes": "Eyes closed",
         "cam_phone": "Phone use", "cam_smoking": "Smoking", "cam_distraction": "Distraction", "cam_fatigue": "Fatigue",
         "cam_overspeed": "Overspeed", "cam_accel": "Sudden acceleration", "cam_brake": "Sudden braking", "cam_collision": "Collision",
         "cam_adas": "ADAS warning", "temperature_threshold": "Temperature alert"}


def _title(e):
    k = str(e.get("event_type") or "alert")
    if k.startswith("tpms_"):                       # tpms_low_FL -> Tyre FL low pressure
        _, lvl, pos = (k.split("_", 2) + ["", ""])[:3]
        return f"{e.get('vehicle_id') or ''} · Tyre {pos} {lvl} pressure".strip(" ·")
    return f"{e.get('vehicle_id') or ''} · {_KIND.get(k, k.replace('_', ' ').title())}".strip(" ·")


@router.get("/notifications")
def notifications(limit: int = 10, q: str = ""):
    """Bell / user-menu Notifications panel. Newest first, cleared ones hidden, each with read = true/false."""
    st = _nstate()
    out, ql = [], q.strip().lower()
    for e in list(state.events):
        nid = e.get("name")
        if nid in st["cleared"]:
            continue
        res_info = (st.get("resolved") or {}).get(nid)
        row = {"id": nid, "vehicle": e.get("vehicle_id"), "title": _title(e), "text": str(e.get("msg_text") or "").removeprefix(f"{e.get('vehicle_id')}: "),
               "time": e.get("timestamp"), "level": e.get("type") or e.get("category") or "info", "read": nid in st["read"],
               "resolved": bool(res_info), "status": "resolved" if res_info else "active",
               "resolved_at": (res_info or {}).get("resolved_at"), "resolved_by": (res_info or {}).get("resolved_by")}
        if ql and ql not in f"{row['title']} {row['text']} {row['vehicle']}".lower():
            continue
        out.append(row)
        if len(out) >= limit:
            break
    return out


@router.get("/notifications/count")
def notifications_count():
    st = _nstate()
    return {"unread": sum(1 for e in state.events if e.get("name") not in st["cleared"] and e.get("name") not in st["read"])}


@router.post("/notifications/mark")
def notifications_mark(body: dict = _Body(...)):
    """{"ids": [...] | "all": true, "read": true|false}"""
    st = _nstate()
    ids = {e.get("name") for e in state.events} if body.get("all") else set(body.get("ids") or [])
    if body.get("read", True):
        st["read"] |= ids
    else:
        st["read"] -= ids
    _nsave(st)
    return {"ok": True}


@router.post("/notifications/clear")
def notifications_clear(body: dict = _Body(...)):
    """{"ids": [...]} deletes those, {"all": true} clears the whole list."""
    st = _nstate()
    st["cleared"] |= {e.get("name") for e in state.events} if body.get("all") else set(body.get("ids") or [])
    _nsave(st)
    return {"ok": True}


@router.post("/alerts/{alert_id}/resolve")
def resolve_alert(alert_id: str, body: dict = _Body(default={})):
    """Persist alert resolution status, timestamp, and resolver."""
    st = _nstate()
    resolved_map = st.setdefault("resolved", {})
    if alert_id not in resolved_map:
        resolved_map[alert_id] = {
            "resolved": True,
            "status": "resolved",
            "resolved_at": _now().isoformat(),
            "resolved_by": (body or {}).get("resolved_by") or "admin",
        }
    st["read"].add(alert_id)
    _nsave(st)
    return {"ok": True, "id": alert_id, **resolved_map[alert_id]}
