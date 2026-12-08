"""
Time-series data store for the raw packets and the decoded (real) data of REAL devices.

One setting picks where the data goes (deploy/secrets.env or the environment):

    DATA_STORE_URL=mongodb+srv://user:pass@cluster0.xxxx.mongodb.net/hauloop_iot     -> MongoDB  (demo)
    DATA_STORE_URL=postgresql://user:pass@host:5432/telemetry                         -> TimescaleDB (production)
    (empty)                                                                           -> off, only the local SQLite file

Two "tables" are created by us, nothing else is touched:
    MongoDB      time-series collections  hauloop_raw_packets, hauloop_telemetry  (timeField ts, metaField meta)
    TimescaleDB  hypertables              hauloop_raw_packets, hauloop_telemetry  (create_hypertable on ts)

hauloop_raw_packets  ts, imei, vehicle, device_type, transport, source, direction, raw_hex, raw_text
hauloop_telemetry    ts, imei, vehicle, device_type, collection, source, data (the decoded record)

Writes go through a background queue, so a slow or unreachable store never delays a device ACK; the local
SQLite copy (store/db.py) is always written as well. Switching demo -> production = change the URL, restart.
"""
import json
import os
import queue
import threading
import time
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
URL = os.getenv("DATA_STORE_URL", "").strip()
RAW, TEL = "hauloop_raw_packets", "hauloop_telemetry"
DEVICE_RAW_COLLECTIONS = {
    "gps": "gps_raw_value",
    "fuel": "fuel_sensor_raw_value",
    "tpms": "tpms_raw_value",
    "elock": "elock_raw_value",
    "lock": "elock_raw_value",
    "dashcam": "dashcam_raw_value",
    "cam": "dashcam_raw_value",
    "jimi": "dashcam_raw_value",
    "can": "can_adapter_raw_value",
    "temperature": "temperature_sensor_raw_value",
    "temp": "temperature_sensor_raw_value",
    "dallas": "temperature_sensor_raw_value",
}
ALL_MONGO_COLLECTIONS = (
    RAW,
    TEL,
    "gps_raw_value",
    "fuel_sensor_raw_value",
    "tpms_raw_value",
    "elock_raw_value",
    "dashcam_raw_value",
    "can_adapter_raw_value",
    "temperature_sensor_raw_value",
)
RAW_COLLECTIONS = {"raw_packets", "jimi_raw"}
SKIP = {"alerts"}                       # simulator-heavy feed: stays in SQLite only

STATUS = {"kind": None, "url": None, "connected": False, "written": 0, "failed": 0, "queued": 0,
          "last_error": None, "last_write": None}
_q = queue.Queue(maxsize=20000)
_backend = None


def _mask(u):
    if "@" not in u:
        return u
    head, tail = u.split("@", 1)
    return head.split("://", 1)[0] + "://***@" + tail


def _ts(v):
    if isinstance(v, datetime):
        return v if v.tzinfo else v.replace(tzinfo=IST)
    try:
        return datetime.strptime(str(v)[:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=IST)
    except (TypeError, ValueError):
        return datetime.now(IST)


def _device_type(collection, doc):
    t = doc.get("device_type")
    if t:
        return t
    for k, v in (("elock", "elock"), ("dashcam", "dashcam"), ("jimi", "dashcam"), ("gps", "gps"), ("teltonika", "gps"),
                 ("fuel", "fuel"), ("tpms", "tpms"), ("can", "can"), ("temperature", "temperature"), ("dallas", "temperature"), ("sms", "elock")):
        if k in collection:
            return v
    return None


def to_rows(collection, doc, vehicle, device_id, source, ts):
    """SQLite record -> list of (table, row) for the store (main + per-device raw collection)."""
    t = _ts(ts)
    imei = str(device_id or doc.get("imei") or doc.get("device_id") or "") or None
    rows = []
    if collection in RAW_COLLECTIONS:
        hexs = doc.get("raw_hex") or doc.get("hex")
        text = doc.get("ascii") or doc.get("raw_text")
        if collection == "jimi_raw":
            text = json.dumps(doc, default=str)[:20000]
        if hexs and not text:
            try:
                text = bytes.fromhex(hexs).decode("utf-8", "replace")
            except ValueError:
                text = None
        dtype = _device_type(collection, doc) or (
            "dashcam" if collection == "jimi_raw" else "elock" if doc.get("protocol") else None
        )
        raw_row = {
            "ts": t, "imei": imei, "vehicle": vehicle, "device_type": dtype,
            "transport": "api" if collection == "jimi_raw" else (doc.get("protocol") or "tcp").split()[0].lower(),
            "source": source, "direction": doc.get("dir") or "in", "raw_hex": hexs, "raw_text": text,
            "remote": doc.get("remote") or doc.get("peer"),
        }
        rows.append((RAW, raw_row))
        dev_coll = DEVICE_RAW_COLLECTIONS.get(dtype)
        if dev_coll:
            rows.append((dev_coll, {
                "ts": t, "imei": imei, "vehicle": vehicle, "device_type": dtype,
                "collection": collection, "source": source,
                "raw_hex": hexs, "raw_text": text,
                "raw_payload": json.loads(json.dumps(doc, default=str)),
            }))
        return rows

    data = doc.get("data") if isinstance(doc.get("data"), dict) else doc
    if not imei and isinstance(data, dict):           # nested device ids: elock.imei, cam_gps.imei
        for k in ("imei", "elock", "cam_gps"):
            v = data.get(k)
            v = v.get("imei") if isinstance(v, dict) else v
            if v:
                imei = str(v); break
    dtype = _device_type(collection, doc)
    clean_data = json.loads(json.dumps(data, default=str))
    rows.append((TEL, {
        "ts": t, "imei": imei, "vehicle": vehicle, "device_type": dtype,
        "collection": collection, "source": source, "data": clean_data,
    }))
    dev_coll = DEVICE_RAW_COLLECTIONS.get(dtype)
    if dev_coll:
        rows.append((dev_coll, {
            "ts": t, "imei": imei, "vehicle": vehicle, "device_type": dtype,
            "collection": collection, "source": source, "raw_payload": clean_data,
        }))
    return rows


# ------------------------------------------------------------------ backends
class Mongo:
    kind = "mongodb"

    def __init__(self, url):
        import pymongo
        self.cli = pymongo.MongoClient(url, serverSelectionTimeoutMS=8000, tz_aware=True, appname="hauloop-iot")
        self.db = self.cli.get_default_database(default="hauloop_iot")
        self.cli.admin.command("ping")
        have = set(self.db.list_collection_names())
        for name in ALL_MONGO_COLLECTIONS:
            if name not in have:
                try:
                    self.db.create_collection(name, timeseries={"timeField": "ts", "metaField": "meta", "granularity": "seconds"})
                except Exception:                     # server without time-series support: plain collection
                    self.db.create_collection(name)
            self.db[name].create_index([("meta.imei", 1), ("ts", -1)])
            self.db[name].create_index([("meta.vehicle", 1), ("ts", -1)])

    @staticmethod
    def _doc(row):
        meta = {k: row.get(k) for k in ("imei", "vehicle", "device_type")}
        d = {k: v for k, v in row.items() if k not in meta}
        d["meta"] = meta
        return d

    def write(self, table, rows):
        self.db[table].insert_many([self._doc(r) for r in rows], ordered=False)

    def read(self, table, imei=None, vehicle=None, device_type=None, limit=50):
        f = {}
        if imei:
            f["meta.imei"] = str(imei)
        if vehicle:
            f["meta.vehicle"] = vehicle
        if device_type:
            f["meta.device_type"] = device_type
        out = []
        for d in self.db[table].find(f).sort("ts", -1).limit(int(limit)):
            d.pop("_id", None)
            m = d.pop("meta", {}) or {}
            d.update(m)
            t = d.get("ts")
            if isinstance(t, datetime):
                d["ts"] = (t if t.tzinfo else t.replace(tzinfo=timezone.utc)).astimezone(IST).strftime("%Y-%m-%d %H:%M:%S")
            out.append(d)
        return out

    def counts(self):
        return {t: self.db[t].estimated_document_count() for t in ALL_MONGO_COLLECTIONS}


class Timescale:
    kind = "timescaledb"

    def __init__(self, url):
        import psycopg2
        self.url = url
        self.c = psycopg2.connect(url, connect_timeout=8)
        self.c.autocommit = True
        with self.c.cursor() as cur:
            cur.execute(f"""CREATE TABLE IF NOT EXISTS {RAW} (ts timestamptz NOT NULL, imei text, vehicle text, device_type text,
                            transport text, source text, direction text, raw_hex text, raw_text text, remote text)""")
            cur.execute(f"""CREATE TABLE IF NOT EXISTS {TEL} (ts timestamptz NOT NULL, imei text, vehicle text, device_type text,
                            collection text, source text, data jsonb)""")
            for t in (RAW, TEL):
                try:
                    cur.execute(f"SELECT create_hypertable('{t}', 'ts', if_not_exists => TRUE)")
                except Exception:
                    pass                                # plain PostgreSQL: normal table
                cur.execute(f"CREATE INDEX IF NOT EXISTS {t}_imei_ts ON {t} (imei, ts DESC)")
                cur.execute(f"CREATE INDEX IF NOT EXISTS {t}_vehicle_ts ON {t} (vehicle, ts DESC)")

    def write(self, table, rows):
        from psycopg2.extras import Json, execute_values
        cols = (["ts", "imei", "vehicle", "device_type", "transport", "source", "direction", "raw_hex", "raw_text", "remote"]
                if table == RAW else ["ts", "imei", "vehicle", "device_type", "collection", "source", "data"])
        vals = [[Json(r.get(c)) if c == "data" else r.get(c) for c in cols] for r in rows]
        with self.c.cursor() as cur:
            execute_values(cur, f"INSERT INTO {table} ({','.join(cols)}) VALUES %s", vals)

    def read(self, table, imei=None, vehicle=None, device_type=None, limit=50):
        w, a = [], []
        for k, v in (("imei", imei), ("vehicle", vehicle), ("device_type", device_type)):
            if v:
                w.append(f"{k}=%s"); a.append(str(v))
        q = f"SELECT * FROM {table}" + (" WHERE " + " AND ".join(w) if w else "") + " ORDER BY ts DESC LIMIT %s"
        with self.c.cursor() as cur:
            cur.execute(q, a + [int(limit)])
            names = [d[0] for d in cur.description]
            rows = [dict(zip(names, r)) for r in cur.fetchall()]
        for r in rows:
            r["ts"] = r["ts"].astimezone(IST).strftime("%Y-%m-%d %H:%M:%S")
        return rows

    def counts(self):
        with self.c.cursor() as cur:
            out = {}
            for t in (RAW, TEL):
                cur.execute(f"SELECT count(*) FROM {t}")
                out[t] = cur.fetchone()[0]
            return out


# ------------------------------------------------------------------ public
def enabled():
    return bool(URL)


def put(collection, doc, vehicle=None, device_id=None, source=None, ts=None):
    """Called by store/db.insert for every saved record. Never raises, never blocks."""
    if not URL or collection in SKIP:
        return
    for item in to_rows(collection, doc, vehicle, device_id, source, ts):
        # TimescaleDB only has the two core tables (hauloop_raw_packets, hauloop_telemetry)
        if URL.startswith(("postgres://", "postgresql://")) and item[0] not in (RAW, TEL):
            continue
        try:
            _q.put_nowait(item)
        except queue.Full:
            STATUS["failed"] += 1


def _connect():
    global _backend
    k = Timescale if URL.startswith(("postgres://", "postgresql://")) else Mongo
    _backend = k(URL)
    STATUS.update(kind=_backend.kind, connected=True, last_error=None)
    print(f"[store] {_backend.kind} connected: {STATUS['url']}")


def _loop():
    while True:
        if _backend is None:
            try:
                _connect()
            except Exception as e:
                STATUS.update(connected=False, last_error=f"connect: {e}"[:300])
                print(f"[store] connect failed: {e}")
                time.sleep(30)
                continue
        batch = [_q.get()]
        while len(batch) < 200:
            try:
                batch.append(_q.get_nowait())
            except queue.Empty:
                break
        by = {}
        for table, row in batch:
            by.setdefault(table, []).append(row)
        try:
            for table, rows in by.items():
                _backend.write(table, rows)
            STATUS["written"] += len(batch)
            STATUS["last_write"] = datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")
        except Exception as e:
            STATUS["failed"] += len(batch)
            STATUS["last_error"] = f"write: {e}"[:300]
            print(f"[store] write failed: {e}")
            _reset()
            time.sleep(5)
        STATUS["queued"] = _q.qsize()


def _reset():
    global _backend
    _backend = None
    STATUS["connected"] = False


def start():
    STATUS["url"] = _mask(URL) if URL else None
    if not URL:
        print("[store] DATA_STORE_URL empty: raw + decoded data only in the local SQLite file")
        return
    threading.Thread(target=_loop, daemon=True, name="tsstore").start()


def read(table, **kw):
    if _backend is None:
        raise RuntimeError(STATUS.get("last_error") or "data store not connected")
    return _backend.read(table, **kw)


def status():
    s = dict(STATUS, queued=_q.qsize())
    if _backend is not None:
        try:
            s["counts"] = _backend.counts()
        except Exception as e:
            s["counts_error"] = str(e)
    return s
