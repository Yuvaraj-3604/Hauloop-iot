"""TCP ingestion servers (story 4492 protocol handlers + 4493 listener/auth/validation).

One asyncio server per protocol. Each handler:
  1. authenticates the device against device_master (fleet.lookup)
  2. reads frames, validates checksum, decodes
  3. logs the raw packet, normalizes and calls state.ingest()
  4. sends the protocol ACK
Real devices and the simulator connect the same way.
"""
import asyncio
import json
import struct
import uuid

import config
import fleet
from devices.can_j1939 import protocol as can_j1939
from devices.elock_t98e import mock_protocol as t98
from devices.italon_fuel import protocol as italon_lls
from devices.jimi_dashcam import protocol as jt808
from devices.teltonika_gps import protocol as teltonika
from devices.teltonika_gps import odometer, fuel, tpms_ble
from devices.tpms import protocol as tpms
from store import state

LOOKUP = fleet.lookup()
CAL = {}
for _v in fleet.VEHICLES:
    if _v.get("fuel"):
        CAL[_v["vehicle_number"]] = (italon_lls.make_calibration(_v["fuel"]["tank_l"]),
                                     italon_lls.make_calibration(_v["fuel"].get("reefer_tank_l", 100)))


def _src(writer):
    """simulator connections come from localhost; anything else is treated as a real device."""
    peer = writer.get_extra_info("peername") or ("?", 0)
    return ("simulator" if peer[0] in ("127.0.0.1", "::1") and config.RUN_SIMULATOR else "device"), f"{peer[0]}:{peer[1]}"


_KEY_TO_TYPE = {"gps": "gps", "fuel": "fuel", "tpms": "tpms", "can": "can", "cam": "dashcam", "lock": "elock", "temp": "gps"}


def _auth(identifier, expected_type=None):
    """Accept a device if it is in fleet.py (mock) OR was added on Device Onboarding and assigned to a vehicle (real)."""
    hit = LOOKUP.get(identifier)
    if hit and (not expected_type or hit[1] == expected_type):
        return hit[0]
    from api import fleeta
    for d in fleeta.DEVICES.values():
        if str(d.get("imei")) == str(identifier) and d.get("vehicle") and d.get("is_active", 1):
            if not expected_type or _KEY_TO_TYPE.get(d.get("device_type_key"), d.get("device_type_key")) == expected_type:
                return d["vehicle"]
    return None


async def _close(writer):
    try:
        writer.close()
        await writer.wait_closed()
    except Exception:
        pass


# ------------------------------------------------------------------ Teltonika FMC650/125/920
TELTONIKA_CONN = {}   # imei -> {"writer", "vehicle", "peer", "since", "reply": Future|None}  (trackers online over TCP)


async def teltonika_command(imei: str, command: str, timeout: float = 25.0) -> str:
    """Send a text command (Codec 12) to an ONLINE tracker and wait for its reply."""
    c = TELTONIKA_CONN.get(str(imei))
    if not c:
        raise LookupError("tracker is not connected over TCP")
    fut = asyncio.get_running_loop().create_future()
    c["reply"] = fut
    c["writer"].write(teltonika.build_codec12(command))
    await c["writer"].drain()
    try:
        return await asyncio.wait_for(fut, timeout)
    finally:
        c["reply"] = None


async def handle_teltonika(reader, writer):
    source, peer = _src(writer)
    try:
        (ln,) = struct.unpack(">H", await reader.readexactly(2))
        imei = (await reader.readexactly(ln)).decode()
        vehicle = _auth(imei, "gps")
        writer.write(b"\x01" if vehicle else b"\x00")
        await writer.drain()
        if not vehicle:
            print(f"[teltonika] rejected unknown IMEI {imei} from {peer}")
            return
        if imei not in LOOKUP:
            source = "device"          # added on Device Onboarding = a real tracker (even when replayed from this PC)
            print(f"[teltonika] REAL tracker {imei} -> {vehicle} connected from {peer}")
        fuel_cal, reefer_cal = CAL.get(vehicle, (None, None))
        if source == "device":         # only real trackers can get commands / count as "online over TCP"
            TELTONIKA_CONN[imei] = {"writer": writer, "vehicle": vehicle, "peer": peer, "since": state.fmt(state.now_ist()), "reply": None}
        while True:
            head = await reader.readexactly(8)
            if head[:1] == b"{":       # 'Codec JSON' over TCP (tracker's Data Protocol = Codec JSON)
                buf = head
                while True:
                    try:
                        payload = json.loads(buf.decode()); break
                    except ValueError:
                        more = await reader.read(4096)
                        if not more:
                            raise asyncio.IncompleteReadError(buf, None)
                        buf += more
                state.log_raw(vehicle, "gps", config.PORT_TELTONIKA, buf.hex().upper(), peer, real=source == "device")
                r = teltonika.decode_json_payload(payload)
                n = teltonika.normalize(r, fuel_cal, reefer_cal)
                n["status"] = "moving" if n["speed"] > 2 else ("idle" if n["ignition"] else "stopped")
                n["imei"] = imei
                odometer.adjust(n)
                fuel.apply(n)
                tpms_ble.apply(n)
                _tpms_alerts(vehicle, n)
                state.ingest(vehicle, "gps", n, r["ts"], source)
                writer.write(struct.pack(">I", 1)); await writer.drain()
                continue
            (dlen,) = struct.unpack(">I", head[4:8])
            rest = await reader.readexactly(dlen + 4)
            packet = head + rest
            state.log_raw(vehicle, "gps", config.PORT_TELTONIKA, packet.hex().upper(), peer, real=source == "device")
            if len(packet) > 8 and packet[8] == teltonika.CODEC12:       # reply to a command we sent
                try:
                    text = teltonika.parse_codec12(packet)
                except teltonika.TeltonikaError as e:
                    text = f"(bad reply: {e})"
                print(f"[teltonika] {vehicle} command reply: {text}")
                fut = (TELTONIKA_CONN.get(imei) or {}).get("reply")
                if fut and not fut.done():
                    fut.set_result(text)
                continue
            try:
                records = teltonika.decode_avl(packet)
            except teltonika.TeltonikaError as e:
                print(f"[teltonika] {vehicle} decode error: {e}")
                writer.write(struct.pack(">I", 0)); await writer.drain()
                continue
            records.sort(key=lambda x: x["ts"])
            for r in records:
                n = teltonika.normalize(r, fuel_cal, reefer_cal)
                n["status"] = "moving" if n["speed"] > 2 else ("idle" if n["ignition"] else "stopped")
                n["imei"] = imei
                odometer.adjust(n)
                fuel.apply(n)
                tpms_ble.apply(n)
                _tpms_alerts(vehicle, n)
                state.ingest(vehicle, "gps", n, r["ts"], source)
            writer.write(struct.pack(">I", len(records)))
            await writer.drain()
    except (asyncio.IncompleteReadError, ConnectionResetError):
        pass
    finally:
        for k, c in list(TELTONIKA_CONN.items()):
            if c["writer"] is writer:
                TELTONIKA_CONN.pop(k, None)
        await _close(writer)


def _tpms_alerts(vehicle, n):
    """Low / high tyre pressure from the BLE TPMS sensors -> alert (once per 5 min per tyre)."""
    for t in n.get("tpms") or []:
        if t.get("signal_lost"):
            continue                       # old reading: no new alert
        for flag, label, sev in (("low_pressure", "low", "critical"), ("high_pressure", "high", "warning")):
            if t.get(flag):
                state.add_alert(vehicle, f"tpms_{label}_{t['position']}", f"{vehicle}: {t['position']} tyre {label} pressure {t['pressure_psi']} psi", sev)


# ------------------------------------------------------------------ Italon LLS via RS485 gateway
async def handle_lls(reader, writer):
    source, peer = _src(writer)
    try:
        line = (await reader.readline()).decode().strip()
        serial = line.split(",", 1)[1] if line.startswith("LOGIN,") else ""
        vehicle = _auth(serial, "fuel")
        writer.write(b"OK\r\n" if vehicle else b"DENIED\r\n"); await writer.drain()
        if not vehicle:
            return
        cal = CAL[vehicle][0]
        while True:
            frame = await reader.readexactly(italon_lls.FRAME_LEN)
            state.log_raw(vehicle, "fuel", config.PORT_ITALON_LLS, frame.hex().upper(), peer)
            try:
                d = italon_lls.decode_frame(frame)
            except ValueError as e:
                print(f"[lls] {vehicle}: {e}"); continue
            lit, pct = cal(d["level_raw"])
            state.ingest(vehicle, "fuel", {"fuel_raw": d["level_raw"], "fuel_level_liters": lit, "fuel_level_percent": pct, "fuel_temp": d["temp_c"]}, source=source)
            # feed theft/refuel rules with fuel coming from the gateway path as well
            from alerts.engine import evaluate
            evaluate(vehicle, "gps", {"fuel_level_liters": lit, "speed": state.latest[vehicle].get("speed", 0)}, state.now_ist())
    except (asyncio.IncompleteReadError, ConnectionResetError):
        pass
    finally:
        await _close(writer)


# ------------------------------------------------------------------ TPMS receiver
async def handle_tpms(reader, writer):
    source, peer = _src(writer)
    try:
        while True:
            head = await reader.readexactly(9)
            frame = head + await reader.readexactly(tpms.frame_length(head) - 9)
            receiver = head[2:8].decode(errors="replace")
            vehicle = _auth(receiver, "tpms")
            if not vehicle:
                print(f"[tpms] unknown receiver {receiver}"); return
            state.log_raw(vehicle, "tpms", config.PORT_TPMS, frame.hex().upper(), peer)
            try:
                d = tpms.decode_frame(frame)
            except ValueError as e:
                print(f"[tpms] {vehicle}: {e}"); continue
            state.ingest(vehicle, "tpms", {"tpms": d["tyres"]}, source=source)
            writer.write(b"\x06"); await writer.drain()
    except (asyncio.IncompleteReadError, ConnectionResetError):
        pass
    finally:
        await _close(writer)


# ------------------------------------------------------------------ CAN J1939 adapter
async def handle_can(reader, writer):
    source, peer = _src(writer)
    vehicle = None
    try:
        while True:
            line = (await reader.readline()).decode().strip()
            if not line:
                if reader.at_eof(): return
                continue
            if line.startswith("LOGIN,"):
                vehicle = _auth(line.split(",", 1)[1], "can")
                writer.write(b"OK\r\n" if vehicle else b"DENIED\r\n"); await writer.drain()
                if not vehicle: return
                continue
            if not vehicle or not line.startswith("CAN,"):
                continue
            state.log_raw(vehicle, "can", config.PORT_CAN, line, peer)
            _, cid, data = line.split(",")
            d = can_j1939.decode(int(cid, 16), bytes.fromhex(data))
            if d:
                if "can_engine_hours" in d: d["engine_hours"] = d["can_engine_hours"]
                state.ingest(vehicle, "can", d, source=source)
    except (asyncio.IncompleteReadError, ConnectionResetError, ValueError):
        pass
    finally:
        await _close(writer)


# ------------------------------------------------------------------ Jimi dashcam (JT/T 808)
async def handle_jt808(reader, writer):
    source, peer = _src(writer)
    srv_serial = 0
    try:
        while True:
            await reader.readuntil(b"\x7e")
            body = await reader.readuntil(b"\x7e")
            if len(body) < 3:
                continue
            frame = b"\x7e" + body
            try:
                msg = jt808.parse(frame)
            except ValueError as e:
                print(f"[jt808] {e}"); continue
            phone_norm = msg["phone"].lstrip("0").rjust(12, "0")
            vehicle_elock = _auth(phone_norm, "elock") or _auth(msg["phone"], "elock")
            vehicle = vehicle_elock or _auth(phone_norm, "dashcam") or _auth(msg["phone"], "dashcam")
            if not vehicle:
                print(f"[jt808] unknown terminal {msg['phone']}"); return
            state.log_raw(vehicle, "elock" if vehicle_elock else "dashcam", config.PORT_JT808, frame.hex().upper(), peer, real=bool(vehicle_elock))
            srv_serial += 1
            if msg["msg_id"] == 0x0100:
                writer.write(jt808.build(0x8100, msg["phone"], srv_serial, struct.pack(">HB", msg["serial"], 0) + b"AUTH-" + msg["phone"][-4:].encode()))
            else:
                writer.write(jt808.general_reply(msg["phone"], srv_serial, msg["serial"], msg["msg_id"]))
            await writer.drain()
            if vehicle_elock:
                if msg["msg_id"] == 0x0200:
                    loc = jt808.decode_location(msg["body"])
                    from devices.elock_t98e import live as elock_live
                    from store import db as _db
                    # Parse battery from 0x69 extra item if present (2 bytes / 100.0 -> V -> %)
                    batt_pct = None
                    body = msg["body"]
                    idx = 28
                    while idx + 2 <= len(body):
                        eid, elen = body[idx], body[idx + 1]
                        if idx + 2 + elen > len(body):
                            break
                        if eid == 0x69 and elen >= 2:
                            batt_v = int.from_bytes(body[idx + 2 : idx + 4], "big") / 100.0
                            batt_pct = elock_live._lipo_pct(batt_v)
                            break
                        idx += 2 + elen
                    prev = (state.latest.get(vehicle, {}).get("elock") or {})
                    status_flags = int.from_bytes(body[4:8], "big") if len(body) >= 8 else 0
                    shackle_close = 0 if (status_flags & 0x20) else 1
                    addr = state.reverse_geocode_live(loc["latitude"], loc["longitude"])
                    el_status = {
                        "battery_level": batt_pct if batt_pct is not None else prev.get("battery_level", 66),
                        "seal": prev.get("seal", 1),
                        "shackle_close": shackle_close,
                        "locked": shackle_close,
                        "alarm_type": None,
                        "latitude": loc["latitude"],
                        "longitude": loc["longitude"],
                        "address": addr,
                        "imei": phone_norm,
                    }
                    elock_live.REAL_LOC.update({"latitude": loc["latitude"], "longitude": loc["longitude"], "address": addr, "source": "4G SIM (JT/T 808)"})
                    state.ingest(vehicle, "elock", {"elock": el_status}, loc["ts"], "device")
                    if prev.get("shackle_close") is not None and int(prev.get("shackle_close")) != shackle_close:
                        elock_live._real_alarm(
                            vehicle,
                            "open" if not shackle_close else "close",
                            "Shackle opened (unlocked)" if not shackle_close else "Shackle closed (locked)",
                            "critical" if not shackle_close else "info",
                            loc["latitude"],
                            loc["longitude"],
                        )
                    _db.insert("elock_live_events", {
                        "name": f"EL-SIM-{uuid.uuid4().hex[:8]}", "vehicle": vehicle, "imei": phone_norm,
                        "history_date": loc["ts"].strftime("%Y-%m-%d"), "history_time": loc["ts"].strftime("%H:%M:%S"),
                        "seal": bool(el_status["seal"]), "unseal": not bool(el_status["seal"]),
                        "shackle_close": bool(shackle_close), "shackle_open": not bool(shackle_close),
                        "event_name": "Shackle closed (locked)" if shackle_close else "Shackle opened (unlocked)",
                        "latitude": loc["latitude"], "longitude": loc["longitude"], "address": addr,
                    }, vehicle=vehicle, device_id=phone_norm, source="device")
                continue
            if msg["msg_id"] == 0x0200:
                loc = jt808.decode_location(msg["body"])
                cam = {"cam_gps": {"latitude": loc["latitude"], "longitude": loc["longitude"], "speed": loc["speed"],
                                   "cam_ignition": "1" if loc["ignition"] else "0", "heading": loc["heading"],
                                   "cam_gps_timestamp": state.fmt(loc["ts"]), "recording": loc["recording"],
                                   "cam_gps_address": state.reverse_geocode(loc["latitude"], loc["longitude"]) if hasattr(state, "reverse_geocode") else ""}}
                if loc.get("dsm_alarm"):
                    a = loc["dsm_alarm"]
                    rec = {"name": f"CAM-{uuid.uuid4().hex[:8]}", "vehicle": vehicle, "imei": fleet.get_vehicle(vehicle)["dashcam"]["imei"],
                           "cam_alert_type": a["type"], "cam_alert_timestamp": loc["ts"].isoformat(),
                           "cam_alert_s3_key": f"clips/{vehicle}/{a['id']}.mp4"}
                    state.cam_alerts[vehicle].appendleft(rec)
                    cam["dsm_alarm"] = a
                state.ingest(vehicle, "dashcam", cam, loc["ts"], source)
    except (asyncio.IncompleteReadError, ConnectionResetError, asyncio.LimitOverrunError):
        pass
    finally:
        await _close(writer)


# ------------------------------------------------------------------ T-98 e-lock
async def handle_elock(reader, writer):
    source, peer = _src(writer)
    try:
        while True:
            raw = await reader.readuntil(b"#")
            line = raw.decode(errors="replace").strip()
            try:
                d = t98.decode_line(line)
            except ValueError as e:
                print(f"[t98] {e}"); continue
            vehicle = _auth(d["lock_id"], "elock")
            if not vehicle:
                print(f"[t98] unknown lock {d['lock_id']}"); return
            state.log_raw(vehicle, "elock", config.PORT_ELOCK, line, peer)
            writer.write(f"*ACK,{d['lock_id']}#\r\n".encode()); await writer.drain()
            ts = d["ts"]
            status = {k: d[k] for k in ("battery_level", "seal", "shackle_close", "alarm_type", "latitude", "longitude", "locked")}
            status["address"] = state.reverse_geocode(d["latitude"], d["longitude"])
            status["imei"] = d["lock_id"]
            if d["event_name"]:
                state.elock_events[vehicle].appendleft({
                    "name": f"EL-{uuid.uuid4().hex[:8]}", "vehicle": vehicle, "imei": d["lock_id"],
                    "history_date": ts.strftime("%Y-%m-%d"), "history_time": ts.strftime("%H:%M:%S"),
                    "seal": d["event_code"] == 1, "unseal": d["event_code"] == 2,
                    "shackle_close": d["event_code"] == 3, "shackle_open": d["event_code"] in (4, 5, 6),
                    "event_name": d["event_name"]})
            if d["alarm_type"]:
                state.elock_alarms[vehicle].appendleft({
                    "name": f"ELA-{uuid.uuid4().hex[:8]}", "vehicle": vehicle, "imei": d["lock_id"],
                    "history_date": ts.strftime("%Y-%m-%d"), "history_time": ts.strftime("%H:%M:%S"),
                    "event_name": d["alarm_type"], "latitude": d["latitude"], "longitude": d["longitude"]})
            state.ingest(vehicle, "elock", {"elock": status, "alarm_type": d["alarm_type"]}, ts, source)
    except (asyncio.IncompleteReadError, ConnectionResetError, asyncio.LimitOverrunError):
        pass
    finally:
        await _close(writer)


SERVERS = [
    (config.PORT_TELTONIKA, handle_teltonika, "Teltonika Codec 8/8E"),
    (config.PORT_ITALON_LLS, handle_lls, "Italon LLS gateway"),
    (config.PORT_TPMS, handle_tpms, "TPMS receiver"),
    (config.PORT_CAN, handle_can, "CAN J1939"),
    (config.PORT_JT808, handle_jt808, "Jimi JT/T 808"),
    (config.PORT_ELOCK, handle_elock, "T-98 e-lock"),
]


async def start_all():
    servers = []
    for port, handler, label in SERVERS:
        srv = await asyncio.start_server(handler, config.TCP_HOST, port)
        servers.append(srv)
        print(f"[tcp] {label:<22} listening on {config.TCP_HOST}:{port}")
    return servers
