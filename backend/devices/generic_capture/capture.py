"""
Raw device capture — for integrating a real device without a vendor protocol document.

Point any real device (e.g. the T98E e-lock) at PORT_CAPTURE (default 5050). This listener:
  * accepts every connection (no IMEI check),
  * saves every packet as hex + ascii to backend/data/capture.jsonl and keeps the last ones in memory,
  * auto-detects the common GPS-tracker protocols and answers them so the device keeps sending:
      - JT/T 808 (frames start/end with 0x7E)         -> replies 0x8100 / 0x8001, decodes 0x0200 location
      - GT06 / Concox family (0x7878 / 0x7979 ... 0x0D0A) -> replies login/heartbeat/location ACK, decodes GPS
      - Text protocols (*HQ,...#  $...  ASCII lines)   -> logged as text, split into fields
      - anything else                                  -> logged as hex for manual analysis
The UI page /device-capture shows the live packets.
"""
import asyncio
import json
import os
import struct
import time
from collections import deque
from datetime import datetime, timezone, timedelta

import config

CAPTURE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "capture.jsonl")
packets = deque(maxlen=500)          # newest first
sessions = {}                        # peer -> session info
_seq = 0
IST = timezone(timedelta(hours=5, minutes=30))


def _now():
    return datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")


def _save(rec):
    global _seq
    _seq += 1
    rec["id"] = _seq
    packets.appendleft(rec)
    from store import db
    db.insert("raw_packets", rec, device_id=rec.get("device_id"), source=rec.get("protocol"))
    try:
        os.makedirs(os.path.dirname(CAPTURE_FILE), exist_ok=True)
        with open(CAPTURE_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except OSError:
        pass


def _ascii(b: bytes) -> str:
    return "".join(chr(c) if 32 <= c < 127 else "." for c in b)


# ------------------------------------------------------------------ JT/T 808
def _jt_unescape(b):
    return b.replace(b"\x7d\x02", b"\x7e").replace(b"\x7d\x01", b"\x7d")


def _jt_escape(b):
    return b.replace(b"\x7d", b"\x7d\x01").replace(b"\x7e", b"\x7d\x02")


def _xor(b):
    x = 0
    for c in b:
        x ^= c
    return x


def _bcd_time(b):
    s = b.hex()
    try:
        return f"20{s[0:2]}-{s[2:4]}-{s[4:6]} {s[6:8]}:{s[8:10]}:{s[10:12]}"
    except IndexError:
        return s


def jt808_parse(frame: bytes):
    data = _jt_unescape(frame[1:-1])
    if len(data) < 13 or _xor(data[:-1]) != data[-1]:
        raise ValueError("JT808 checksum mismatch")
    msg_id, props = struct.unpack(">HH", data[:4])
    v2019 = bool(props & 0x4000)
    off = 5 if v2019 else 4
    phone_len = 10 if v2019 else 6
    phone = data[off:off + phone_len].hex()
    off += phone_len
    serial = struct.unpack(">H", data[off:off + 2])[0]
    off += 2
    if props & 0x2000:
        off += 4  # sub-package info
    body = data[off:-1]
    return {"msg_id": msg_id, "phone": phone, "serial": serial, "body": body, "v2019": v2019, "proto_ver": data[4] if v2019 else None}


def jt808_build(msg_id, msg, serial, body):
    phone = bytes.fromhex(msg["phone"])
    if msg["v2019"]:
        head = struct.pack(">HHB", msg_id, len(body) | 0x4000, msg["proto_ver"] or 1) + phone + struct.pack(">H", serial)
    else:
        head = struct.pack(">HH", msg_id, len(body)) + phone + struct.pack(">H", serial)
    raw = head + body
    return b"\x7e" + _jt_escape(raw + bytes([_xor(raw)])) + b"\x7e"


JT_NAMES = {0x0001: "Terminal general reply", 0x0002: "Heartbeat", 0x0100: "Register", 0x0102: "Authenticate", 0x0200: "Location report",
            0x0704: "Batch location (offline data)", 0x0900: "Pass-through data", 0x0003: "Logout", 0x0107: "Attributes", 0x0108: "Upgrade result"}


def jt808_location(body: bytes):
    alarm, status, lat, lng, alt, spd, head = struct.unpack(">IIIIHHH", body[:22])
    d = {"alarm_flags": f"0x{alarm:08X}", "status_flags": f"0x{status:08X}",
         "latitude": round(lat / 1e6 * (-1 if status & 0x04 else 1), 6), "longitude": round(lng / 1e6 * (-1 if status & 0x08 else 1), 6),
         "altitude_m": alt, "speed_kmh": spd / 10, "heading": head, "time": _bcd_time(body[22:28]),
         "acc_on": bool(status & 0x01), "gps_fixed": bool(status & 0x02)}
    extras, i = {}, 28
    while i + 2 <= len(body):
        eid, ln = body[i], body[i + 1]
        val = body[i + 2:i + 2 + ln]
        extras[f"0x{eid:02X}"] = val.hex().upper()
        i += 2 + ln
    # well-known extra items
    if "0x01" in extras: d["mileage_km"] = int(extras["0x01"], 16) / 10
    if "0x30" in extras: d["gsm_signal"] = int(extras["0x30"], 16)
    if "0x31" in extras: d["satellites"] = int(extras["0x31"], 16)
    d["extra_items"] = extras  # vendor items (lock state, battery …) — identify by toggling the lock and comparing
    return d


async def handle_jt808_stream(first: bytes, reader, writer, sess):
    buf, srv = bytearray(first), 0
    while True:
        while True:
            s = buf.find(b"\x7e")
            if s < 0:
                buf.clear(); break
            e = buf.find(b"\x7e", s + 1)
            if e < 0:
                del buf[:s]; break
            frame = bytes(buf[s:e + 1]); del buf[:e + 1]
            if len(frame) < 5:
                continue
            rec = {"time": _now(), "peer": sess["peer"], "protocol": "JT/T 808", "dir": "in", "hex": frame.hex().upper(), "ascii": _ascii(frame)}
            try:
                m = jt808_parse(frame)
                sess["device_id"] = m["phone"].lstrip("0") or m["phone"]
                rec.update({"device_id": sess["device_id"], "msg": f"0x{m['msg_id']:04X} {JT_NAMES.get(m['msg_id'], 'Unknown message')}",
                            "body_hex": m["body"].hex().upper()})
                if m["msg_id"] == 0x0200 and len(m["body"]) >= 28:
                    rec["decoded"] = jt808_location(m["body"])
                if m["msg_id"] == 0x0100:
                    rec["decoded"] = {"register_body": m["body"].hex().upper(), "plate_or_id": _ascii(m["body"][-12:])}
                srv += 1
                if m["msg_id"] == 0x0100:
                    reply = jt808_build(0x8100, m, srv, struct.pack(">HB", m["serial"], 0) + b"HAULOOP")
                else:
                    reply = jt808_build(0x8001, m, srv, struct.pack(">HHB", m["serial"], m["msg_id"], 0))
                writer.write(reply); await writer.drain()
                rec["reply_hex"] = reply.hex().upper()
            except (ValueError, struct.error) as ex:
                rec["error"] = str(ex)
            _save(rec); sess["packets"] += 1; sess["last"] = rec["time"]
        chunk = await reader.read(4096)
        if not chunk:
            return
        buf += chunk


# ------------------------------------------------------------------ GT06 / Concox family
def _crc_itu(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0x8408 if crc & 1 else crc >> 1
    return (~crc) & 0xFFFF


GT_NAMES = {0x01: "Login", 0x12: "Location", 0x22: "Location", 0x13: "Heartbeat/status", 0x23: "Heartbeat/status", 0x16: "Alarm",
            0x26: "Alarm", 0x15: "Command reply", 0x21: "Command reply", 0x94: "Info transfer", 0x8A: "Time request", 0x32: "Location (4G)", 0xA0: "Location (4G)"}


def _gt_reply(proto, serial: bytes, long=False):
    content = bytes([proto]) + serial
    ln = bytes([len(content) + 2])
    crc = struct.pack(">H", _crc_itu(ln + content))
    return b"\x78\x78" + ln + content + crc + b"\x0d\x0a"


def gt06_decode(proto, info):
    d = {}
    if proto == 0x01 and len(info) >= 8:
        d["imei"] = info[:8].hex().lstrip("0")
    elif proto in (0x12, 0x22, 0x16, 0x26, 0x32, 0xA0) and len(info) >= 18:
        y, mo, da, h, mi, s = info[:6]
        sats = info[6] & 0x0F
        lat, lng = struct.unpack(">II", info[7:15])
        spd = info[15]
        cs = struct.unpack(">H", info[16:18])[0]
        d.update({"time": f"20{y:02d}-{mo:02d}-{da:02d} {h:02d}:{mi:02d}:{s:02d}", "satellites": sats,
                  "latitude": round(lat / 1800000 * (1 if cs & 0x0400 else -1), 6), "longitude": round(lng / 1800000 * (-1 if cs & 0x0800 else 1), 6),
                  "speed_kmh": spd, "heading": cs & 0x03FF, "gps_fixed": bool(cs & 0x1000), "rest_hex": info[18:].hex().upper()})
    elif proto in (0x13, 0x23) and len(info) >= 3:
        d.update({"terminal_info": f"0x{info[0]:02X}", "voltage_level": info[1], "gsm_signal": info[2], "rest_hex": info[3:].hex().upper()})
    return d


async def handle_gt06_stream(first: bytes, reader, writer, sess):
    buf = bytearray(first)
    while True:
        while len(buf) >= 5:
            if buf[:2] == b"\x78\x78":
                total = 2 + 1 + buf[2] + 2
                hdr = 3
            elif buf[:2] == b"\x79\x79":
                total = 2 + 2 + struct.unpack(">H", buf[2:4])[0] + 2
                hdr = 4
            else:
                nxt = min([i for i in (buf.find(b"\x78\x78", 1), buf.find(b"\x79\x79", 1)) if i > 0] or [len(buf)])
                junk = bytes(buf[:nxt]); del buf[:nxt]
                _save({"time": _now(), "peer": sess["peer"], "protocol": "Unknown", "dir": "in", "hex": junk.hex().upper(), "ascii": _ascii(junk)})
                continue
            if len(buf) < total:
                break
            frame = bytes(buf[:total]); del buf[:total]
            proto = frame[hdr]
            info, serial = frame[hdr + 1:-6], frame[-6:-4]
            rec = {"time": _now(), "peer": sess["peer"], "protocol": "GT06 / Concox", "dir": "in", "hex": frame.hex().upper(), "ascii": _ascii(frame),
                   "msg": f"0x{proto:02X} {GT_NAMES.get(proto, 'Unknown')}", "decoded": gt06_decode(proto, info)}
            if proto == 0x01 and rec["decoded"].get("imei"):
                sess["device_id"] = rec["decoded"]["imei"]
            rec["device_id"] = sess.get("device_id")
            if proto in (0x01, 0x13, 0x23, 0x16, 0x26, 0x8A, 0x94) or proto in (0x12, 0x22, 0x32, 0xA0):
                reply = _gt_reply(proto, serial)
                writer.write(reply); await writer.drain()
                rec["reply_hex"] = reply.hex().upper()
            _save(rec); sess["packets"] += 1; sess["last"] = rec["time"]
        chunk = await reader.read(4096)
        if not chunk:
            return
        buf += chunk


# ------------------------------------------------------------------ text / unknown
async def handle_generic_stream(first: bytes, reader, writer, sess):
    data = first
    while True:
        text = all(32 <= c < 127 or c in (9, 10, 13) for c in data)
        rec = {"time": _now(), "peer": sess["peer"], "protocol": "Text" if text else "Unknown (binary)", "dir": "in",
               "hex": data.hex().upper(), "ascii": _ascii(data), "device_id": sess.get("device_id")}
        if text:
            line = data.decode(errors="replace").strip()
            fields = [f for f in line.replace("#", ",").replace("*", "").replace("$", "").split(",") if f != ""]
            rec["decoded"] = {"text": line, "fields": fields}
            for f in fields:  # first 15-digit number is usually the IMEI
                if f.isdigit() and 10 <= len(f) <= 16:
                    sess["device_id"] = rec["device_id"] = f; break
        _save(rec); sess["packets"] += 1; sess["last"] = rec["time"]
        data = await reader.read(4096)
        if not data:
            return


async def handle_capture(reader, writer):
    peer = "%s:%s" % (writer.get_extra_info("peername") or ("?", "?"))[:2]
    sess = sessions[peer] = {"peer": peer, "connected": _now(), "last": None, "packets": 0, "protocol": None, "device_id": None, "open": True}
    print(f"[capture] device connected from {peer}")
    try:
        first = await asyncio.wait_for(reader.read(4096), timeout=300)
        if not first:
            return
        if first[:1] == b"\x7e":
            sess["protocol"] = "JT/T 808"; await handle_jt808_stream(first, reader, writer, sess)
        elif first[:2] in (b"\x78\x78", b"\x79\x79"):
            sess["protocol"] = "GT06 / Concox"; await handle_gt06_stream(first, reader, writer, sess)
        else:
            sess["protocol"] = "Text / unknown"; await handle_generic_stream(first, reader, writer, sess)
    except (asyncio.TimeoutError, ConnectionResetError, asyncio.IncompleteReadError, OSError):
        pass
    finally:
        sess["open"] = False
        print(f"[capture] {peer} disconnected ({sess['packets']} packets)")
        try:
            writer.close()
        except Exception:
            pass


async def start():
    srv = await asyncio.start_server(handle_capture, config.TCP_HOST, config.PORT_CAPTURE)
    print(f"[tcp] {'RAW DEVICE CAPTURE':<22} listening on {config.TCP_HOST}:{config.PORT_CAPTURE}")
    return srv
