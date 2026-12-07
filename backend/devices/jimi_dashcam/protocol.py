"""JT/T 808-2013 (Jimi IoT dashcam JC400 location channel).

Frame: 0x7E | header | body | checksum(XOR of header+body) | 0x7E, with escaping 0x7E->0x7D02, 0x7D->0x7D01.
Header: msg id (2B) | props (2B, low 10 bits = body length) | phone BCD (6B) | serial (2B)

Messages handled:
  0x0100 terminal register      -> 0x8100 register reply (with auth code)
  0x0102 terminal auth          -> 0x8001 general reply
  0x0002 heartbeat              -> 0x8001
  0x0200 location report        -> 0x8001
        alarm (4B) | status (4B) | lat (4B, 1e-6) | lng (4B, 1e-6) | alt (2B) | speed (2B, 0.1 km/h) | dir (2B) | time BCD (6B)
        + additional items: 0x01 mileage (4B, 0.1 km), 0x30 signal (1B), 0x65 DSM alarm (SuBiao): alarm id 4B, flag 1B, type 1B
"""
import struct
from datetime import datetime, timezone, timedelta

IST = timezone(timedelta(hours=5, minutes=30))
DSM_TYPES = {1: "fatigue-driving-alert", 2: "phone-call-alert", 3: "smoking-alert", 4: "distraction-alert", 5: "no-face-alert"}


def _bcd(s: str) -> bytes:
    return bytes.fromhex(s)


def _escape(b: bytes) -> bytes:
    return b.replace(b"\x7d", b"\x7d\x01").replace(b"\x7e", b"\x7d\x02")


def _unescape(b: bytes) -> bytes:
    return b.replace(b"\x7d\x02", b"\x7e").replace(b"\x7d\x01", b"\x7d")


def _xor(b: bytes) -> int:
    x = 0
    for c in b:
        x ^= c
    return x


def build(msg_id: int, phone: str, serial: int, body: bytes) -> bytes:
    hdr = struct.pack(">HH", msg_id, len(body) & 0x3FF) + _bcd(phone.rjust(12, "0")) + struct.pack(">H", serial & 0xFFFF)
    raw = hdr + body
    return b"\x7e" + _escape(raw + bytes([_xor(raw)])) + b"\x7e"


def parse(frame: bytes) -> dict:
    raw = _unescape(frame.strip(b"\x7e"))
    data, cs = raw[:-1], raw[-1]
    if _xor(data) != cs:
        raise ValueError("JT808 checksum mismatch")
    msg_id, props = struct.unpack(">HH", data[:4])
    phone = data[4:10].hex()
    serial = struct.unpack(">H", data[10:12])[0]
    body = data[12:12 + (props & 0x3FF)]
    return {"msg_id": msg_id, "phone": phone, "serial": serial, "body": body}


def general_reply(phone, serial, ack_serial, ack_id, result=0):
    return build(0x8001, phone, serial, struct.pack(">HHB", ack_serial, ack_id, result))


def encode_location(lat, lng, speed, heading, ignition, mileage_km, ts=None, dsm=None, recording=True):
    ts = ts or datetime.now(IST)
    status = (1 if ignition else 0) | (1 << 1)  # bit0 ACC, bit1 located
    if not recording:
        status |= 1 << 25  # vendor bit used here for "recording stopped"
    body = struct.pack(">IIIIHHH", 0, status, int(lat * 1e6), int(lng * 1e6), 400, int(speed * 10), int(heading))
    body += _bcd(ts.strftime("%y%m%d%H%M%S"))
    body += bytes([0x01, 4]) + struct.pack(">I", int(mileage_km * 10))
    body += bytes([0x30, 1, 25])
    if dsm:
        body += bytes([0x65, 6]) + struct.pack(">IBB", dsm["id"], 1, dsm["type"])
    return body


def decode_location(body: bytes) -> dict:
    alarm, status, lat, lng, alt, spd, hdg = struct.unpack(">IIIIHHH", body[:22])
    t = body[22:28].hex()
    ts = datetime.strptime(t, "%y%m%d%H%M%S").replace(tzinfo=IST)
    out = {"alarm_flags": alarm, "ignition": status & 1, "located": bool(status & 2), "recording": not bool(status & (1 << 25)),
           "latitude": lat / 1e6, "longitude": lng / 1e6, "altitude": alt, "speed": spd / 10, "heading": hdg, "ts": ts}
    p = 28
    while p + 2 <= len(body):
        iid, ln = body[p], body[p + 1]
        val = body[p + 2:p + 2 + ln]
        if iid == 0x01:
            out["mileage_km"] = struct.unpack(">I", val)[0] / 10
        elif iid == 0x30:
            out["signal"] = val[0]
        elif iid == 0x65 and ln >= 6:
            aid, flag, typ = struct.unpack(">IBB", val[:6])
            out["dsm_alarm"] = {"id": aid, "type": DSM_TYPES.get(typ, f"dsm-{typ}")}
        p += 2 + ln
    return out
