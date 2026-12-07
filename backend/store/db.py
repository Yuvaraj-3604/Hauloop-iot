"""
Local permanent storage (SQLite, built into Python — no install).   File: backend/data/hauloop_iot.db

What is stored
  devices        every device created / edited / deleted on Device Onboarding (survives restart)
  records        decoded data of REAL devices (live e-lock, real TCP devices) — one row per message
                 collection names follow production: gps_data, elock_events, fuel_sensor_data, ...
                 (simulator data is NOT stored unless STORE_SIMULATOR_DATA=1, so the DB stays small)
  extra record collections:
                 alerts            every alert raised (fleet feed)
                 elock_live_events lock open / close / seal / unseal with time + location
                 elock_alarms      pop-up alarms (opened, tamper, ...)
                 elock_locations   every location change of the real lock (SMS GPS / laptop / manual)
                 sms_log           SMS sent to / received from the lock
                 raw_packets       raw bytes from real devices (Device Capture page)

The backend team can replace this file with MongoDB / PostgreSQL: every write goes through insert() and
save_devices(), every read through query() / load_devices().
"""
import json
import os
import sqlite3
import threading
from datetime import datetime, timedelta, timezone

DB_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "hauloop_iot.db")
IST = timezone(timedelta(hours=5, minutes=30))
_lock = threading.RLock()
_conn = None


def _db():
    global _conn
    if _conn is None:
        os.makedirs(os.path.dirname(DB_FILE), exist_ok=True)
        _conn = sqlite3.connect(DB_FILE, check_same_thread=False)
        _conn.execute("PRAGMA journal_mode=WAL")
        _conn.executescript("""
            CREATE TABLE IF NOT EXISTS devices (name TEXT PRIMARY KEY, imei TEXT, vehicle TEXT, company TEXT,
                                                data TEXT NOT NULL, updated_at TEXT);
            CREATE TABLE IF NOT EXISTS records (id INTEGER PRIMARY KEY AUTOINCREMENT, collection TEXT NOT NULL,
                                                ts TEXT NOT NULL, vehicle TEXT, device_id TEXT, source TEXT, doc TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS ix_records_coll_ts ON records(collection, ts);
            CREATE INDEX IF NOT EXISTS ix_records_vehicle ON records(vehicle, collection);
            CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT);
        """)
        _conn.commit()
    return _conn


def _now():
    return datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")


def insert(collection, doc, vehicle=None, device_id=None, source=None, ts=None):
    """Append one record. Never raises (storage must not break live data)."""
    try:
        d = json.loads(json.dumps(doc, default=str))
        with _lock:
            c = _db()
            c.execute("INSERT INTO records(collection, ts, vehicle, device_id, source, doc) VALUES (?,?,?,?,?,?)",
                      (collection, ts or _now(), vehicle or d.get("vehicle") or d.get("vehicle_id"),
                       device_id or d.get("imei") or d.get("lock_id") or d.get("device_id"), source or d.get("source"), json.dumps(d)))
            c.commit()
    except Exception as e:
        print(f"[db] insert {collection} failed: {e}")
        return
    try:                                   # same record to MongoDB / TimescaleDB when DATA_STORE_URL is set
        from store import tsstore
        tsstore.put(collection, d, vehicle or d.get("vehicle") or d.get("vehicle_id"),
                    device_id or d.get("imei") or d.get("lock_id") or d.get("device_id"), source or d.get("source"), ts or _now())
    except Exception as e:
        print(f"[db] data store queue: {e}")


def query(collection, vehicle=None, limit=100, since=None):
    sql, args = "SELECT ts, vehicle, device_id, source, doc FROM records WHERE collection=?", [collection]
    if vehicle:
        sql += " AND vehicle=?"; args.append(vehicle)
    if since:
        sql += " AND ts>=?"; args.append(since)
    sql += " ORDER BY id DESC LIMIT ?"; args.append(int(limit))
    with _lock:
        rows = _db().execute(sql, args).fetchall()
    return [{"ts": r[0], "vehicle": r[1], "device_id": r[2], "source": r[3], **json.loads(r[4])} for r in rows]


def counts():
    with _lock:
        c = _db()
        rec = dict(c.execute("SELECT collection, COUNT(*) FROM records GROUP BY collection").fetchall())
        dev = c.execute("SELECT COUNT(*) FROM devices").fetchone()[0]
    return {"file": DB_FILE, "devices": dev, "records": rec}


# ------------------------------------------------------------------ devices
def save_devices(devices: dict):
    """Write the full device table (called after every create / edit / delete). Deleted devices are removed."""
    try:
        with _lock:
            c = _db()
            c.execute("DELETE FROM devices")
            c.executemany("INSERT INTO devices(name, imei, vehicle, company, data, updated_at) VALUES (?,?,?,?,?,?)",
                          [(n, d.get("imei"), d.get("vehicle"), d.get("company"), json.dumps(d, default=str), _now()) for n, d in devices.items()])
            c.execute("INSERT OR REPLACE INTO meta(k, v) VALUES ('devices_saved', ?)", (_now(),))
            c.commit()
    except Exception as e:
        print(f"[db] save devices failed: {e}")


def load_devices():
    """Returns {name: record} if the device table was ever saved, else None (first run -> keep the seed)."""
    with _lock:
        c = _db()
        if not c.execute("SELECT v FROM meta WHERE k='devices_saved'").fetchone():
            return None
        return {r[0]: json.loads(r[1]) for r in c.execute("SELECT name, data FROM devices").fetchall()}
