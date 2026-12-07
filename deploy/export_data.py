"""Read-only export of what the dev server has stored (run on the server by export-data.bat).
Prints one JSON document: counts per collection, latest raw packets and latest decoded records per device,
live dashcam (Tracksolid) records. Nothing is changed."""
import json
import os
import sqlite3
import sys
import urllib.request

DB = os.path.expanduser("~/hauloop-iot/backend/data/hauloop_iot.db")
API = "http://127.0.0.1:18000"
VEH = sys.argv[1] if len(sys.argv) > 1 else "TN09BY7788"
N = 15


def api(path):
    try:
        return json.loads(urllib.request.urlopen(API + path, timeout=15).read())
    except Exception as e:
        return {"error": str(e)}


con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
con.row_factory = sqlite3.Row
out = {"vehicle": VEH, "db_file": DB}
out["counts"] = [dict(r) for r in con.execute(
    "SELECT collection, vehicle, source, COUNT(*) n, MIN(ts) first_ts, MAX(ts) last_ts FROM records "
    "GROUP BY collection, vehicle, source ORDER BY collection, vehicle")]


def latest(coll, vehicle=None, n=N, where=""):
    q = "SELECT ts, vehicle, device_id, source, doc FROM records WHERE collection=?" + (" AND vehicle=?" if vehicle else "") + where + " ORDER BY id DESC LIMIT ?"
    args = [coll] + ([vehicle] if vehicle else []) + [n]
    rows = []
    for r in con.execute(q, args):
        d = dict(r)
        try:
            d["doc"] = json.loads(d["doc"])
        except ValueError:
            pass
        rows.append(d)
    return rows


raw = {}
for dt in ("gps", "elock", "tpms", "fuel"):
    raw["tcp_" + dt] = latest("raw_packets", None, N, f" AND doc LIKE '%\"device_type\": \"{dt}\"%'")
for src in [r[0] for r in con.execute("SELECT DISTINCT source FROM records WHERE collection='raw_packets'")]:
    if src and src != "device":
        raw["capture_" + src] = latest("raw_packets", None, N, f" AND source='{src}'")
out["raw_packets"] = raw
out["sms_log"] = latest("sms_log", None, N)
out["jimi_raw"] = latest("jimi_raw", None, 8)
colls = [r[0] for r in con.execute("SELECT DISTINCT collection FROM records")]
out["collections"] = colls
out["decoded"] = {c: latest(c, VEH, N) for c in colls if c not in ("raw_packets",)}
out["live"] = {
    "tracker": api("/iot/teltonika/live?imei=868618083943613"),
    "fuel": api("/iot/teltonika/fuel"),
    "tpms": api("/iot/teltonika/tpms"),
    "dashcam_devices": api("/iot/jimi/devices"),
    "dashcam_status": api("/iot/jimi/cam-status?imei=864993061069051"),
    "elock_location": api("/iot/real/location"),
    "elock_alarms": api("/iot/real/alarms"),
    "fleet_devices": api(f"/iot/fleeta/vehicles/{VEH}/devices"),
    "telemetry": api("/api/method/cargoa_transport.api.timescale_telemetry.get_live_telemetry?vehicle_id=" + VEH),
}
print(json.dumps(out, default=str))
