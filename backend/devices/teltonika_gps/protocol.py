"""Teltonika Codec 8 / Codec 8 Extended (FMC650, FMC125, FMC920).

Wire format (TCP):
  1. Device sends IMEI:   [2B length][IMEI ascii]      -> server replies 0x01 (accept) / 0x00 (reject)
  2. Device sends AVL:    [4B zeros][4B data len][codec][N1][records...][N2][4B CRC-16/IBM]
                          -> server replies [4B number of records accepted]
"""
import struct
from datetime import datetime, timezone

# IO element IDs used in this project
IO_IGNITION = 239
IO_MOVEMENT = 240
IO_GSM = 21
IO_EXT_VOLTAGE = 66      # mV
IO_BATTERY_VOLTAGE = 67  # mV
IO_TOTAL_ODOMETER = 16   # metres
IO_DALLAS_TEMP_1 = 72    # 0.1 °C, signed
IO_DALLAS_ID_1 = 76      # 8 bytes
IO_LLS1_LEVEL = 201      # Italon fuel level (raw 0..4095)
IO_LLS1_TEMP = 202       # °C signed
IO_LLS2_LEVEL = 203      # second tank (reefer / AC tank)
IO_LLS2_TEMP = 204
IO_ENGINE_HOURS = 449    # minutes (vendor IO, ignition-on counter)

# Full FMC920 IO table (Teltonika "FMC920 Data Sending Parameters ID" + BLE sensor elements)
# id: (field name, label, multiplier, unit, value meanings)
IO_INFO = {
    1:   ("digital_input_1", "Digital Input 1 (yellow wire)", 1, "", {0: "Off", 1: "On"}),
    9:   ("analog_input_1", "Analog Input 1", 0.001, "V", None),
    16:  ("odometer_m", "Total Odometer", 1, "m", None),
    21:  ("gsm_signal", "GSM Signal", 1, "/5", None),
    24:  ("gnss_speed", "Speed (GNSS)", 1, "km/h", None),
    25:  ("ble_temperature_1", "BLE Temperature #1", 0.01, "°C", None),
    29:  ("ble_battery_1", "BLE Battery #1", 1, "%", None),
    66:  ("external_voltage", "External Voltage (red wire)", 0.001, "V", None),
    67:  ("battery_voltage", "Internal Battery Voltage", 0.001, "V", None),
    68:  ("battery_current", "Battery Current", 0.001, "A", None),
    69:  ("gnss_status", "GNSS Status", 1, "", {0: "GNSS off", 1: "On with fix", 2: "On without fix", 3: "Sleep", 4: "On with fix, invalid data"}),
    80:  ("data_mode", "Data Mode", 1, "", {0: "Home on stop", 1: "Home on moving", 2: "Roaming on stop", 3: "Roaming on moving", 4: "Unknown on stop", 5: "Unknown on moving"}),
    113: ("battery_level", "Internal Battery Level", 1, "%", None),
    179: ("digital_output_1", "Digital Output 1", 1, "", {0: "Off", 1: "On"}),
    181: ("gnss_pdop", "GNSS PDOP", 0.1, "", None),
    182: ("gnss_hdop", "GNSS HDOP", 0.1, "", None),
    199: ("trip_odometer_m", "Trip Odometer", 1, "m", None),
    200: ("sleep_mode", "Sleep Mode", 1, "", {0: "No sleep", 1: "GPS sleep", 2: "Deep sleep", 3: "Online sleep", 4: "Ultra sleep"}),
    239: ("ignition", "Ignition", 1, "", {0: "Off", 1: "On"}),
    240: ("movement", "Movement", 1, "", {0: "Off", 1: "On"}),
    241: ("gsm_operator", "Active GSM Operator", 1, "", None),
    463: ("ble_custom2_1", "BLE Custom #2 (sensor 1)", 1, "", None),
    270: ("ble_fuel_level_1", "BLE Fuel Level #1", 1, "", None),
    306: ("ble_fuel_frequency_1", "BLE Fuel Frequency #1", 1, "", None),
    331: ("ble_custom1_1", "BLE Custom #1 (sensor 1)", 1, "", None),
    332: ("ble_custom1_2", "BLE Custom #1 (sensor 2)", 1, "", None),
    467: ("ble_custom2_2", "BLE Custom #2 (sensor 2)", 1, "", None),
    468: ("ble_custom3_2", "BLE Custom #3 (sensor 2)", 1, "", None),
    464: ("ble_custom3_1", "BLE Custom #3 (sensor 1)", 1, "", None),
    465: ("ble_custom4_1", "BLE Custom #4 (sensor 1)", 1, "", None),
    466: ("ble_custom5_1", "BLE Custom #5 (sensor 1)", 1, "", None),
    86:  ("ble_humidity_1", "BLE Humidity #1", 0.1, "%", None),
    335: ("ble_luminosity_1", "BLE Luminosity #1", 1, "lx", None),
}
BLE_NO_DATA = (32767, 3000, 2000, 4000)          # BLE temperature: no sensor / disconnected / error codes
SIGNED_IDS = {25, 26, 27, 28, IO_DALLAS_TEMP_1, IO_LLS1_TEMP, IO_LLS2_TEMP}

IO_SIZES = {1: 1, 9: 2, 21: 1, 24: 2, 25: 2, 29: 1, 68: 2, 69: 1, 80: 1, 113: 1, 179: 1, 181: 2, 182: 2,
            199: 4, 200: 1, 241: 4, 463: 4, 270: 2, 306: 2, 86: 2, 335: 2, 464: 4, 465: 4, 466: 4,
            IO_IGNITION: 1, IO_MOVEMENT: 1, IO_GSM: 1, IO_LLS1_TEMP: 1, IO_LLS2_TEMP: 1,
            IO_EXT_VOLTAGE: 2, IO_BATTERY_VOLTAGE: 2, IO_LLS1_LEVEL: 2, IO_LLS2_LEVEL: 2,
            IO_TOTAL_ODOMETER: 4, IO_DALLAS_TEMP_1: 4, IO_ENGINE_HOURS: 4,
            IO_DALLAS_ID_1: 8}


def crc16_ibm(data: bytes) -> int:
    crc = 0
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc & 0xFFFF


# ----------------------------------------------------------------- encoder (simulator)
def encode_imei(imei: str) -> bytes:
    return struct.pack(">H", len(imei)) + imei.encode()


def encode_avl(records: list, codec: str = "8") -> bytes:
    """records: [{ts, lat, lng, alt, angle, sats, speed, event_id, io: {id: int}}]"""
    ext = codec == "8E"
    body = bytes([0x8E if ext else 0x08, len(records)])
    for r in records:
        body += struct.pack(">QB", int(r["ts"] * 1000), 0)
        body += struct.pack(">iihHBH", int(r["lng"] * 1e7), int(r["lat"] * 1e7), int(r.get("alt", 0)),
                            int(r.get("angle", 0)) % 360, int(r.get("sats", 12)), int(round(r.get("speed", 0))))
        groups = {1: [], 2: [], 4: [], 8: []}
        for io_id, val in r["io"].items():
            if not ext and io_id > 255:
                continue  # Codec 8 only carries 1-byte IO ids
            groups[IO_SIZES[io_id]].append((io_id, val))
        total = sum(len(g) for g in groups.values())
        fmt_id, fmt_cnt = (">H", ">H") if ext else (">B", ">B")
        body += struct.pack(fmt_id, r.get("event_id", 0)) + struct.pack(fmt_cnt, total)
        for size, items in groups.items():
            body += struct.pack(fmt_cnt, len(items))
            for io_id, val in items:
                body += struct.pack(fmt_id, io_id)
                if size == 8:
                    body += val if isinstance(val, bytes) else struct.pack(">q", int(val))
                else:
                    body += int(val).to_bytes(size, "big", signed=True)
        if ext:
            body += struct.pack(">H", 0)  # NX elements
    body += bytes([len(records)])
    return b"\x00\x00\x00\x00" + struct.pack(">I", len(body)) + body + struct.pack(">I", crc16_ibm(body))


# ----------------------------------------------------------------- decoder (server)
class TeltonikaError(Exception):
    pass


def decode_avl(packet: bytes) -> list:
    if len(packet) < 12 or packet[:4] != b"\x00\x00\x00\x00":
        raise TeltonikaError("bad preamble")
    (length,) = struct.unpack(">I", packet[4:8])
    body = packet[8:8 + length]
    (crc,) = struct.unpack(">I", packet[8 + length:12 + length])
    if crc16_ibm(body) != crc:
        raise TeltonikaError("CRC mismatch")
    codec, n1 = body[0], body[1]
    ext = codec == 0x8E
    if codec not in (0x08, 0x8E):
        raise TeltonikaError(f"unsupported codec 0x{codec:02X}")
    p = 2
    out = []
    id_sz = 2 if ext else 1
    rd = lambda n: int.from_bytes(body[p:p + n], "big")
    for _ in range(n1):
        ts_ms, prio = struct.unpack(">QB", body[p:p + 9]); p += 9
        lng, lat, alt, angle, sats, speed = struct.unpack(">iihHBH", body[p:p + 15]); p += 15
        event_id = rd(id_sz); p += id_sz
        p += id_sz  # total count
        io = {}
        for size in (1, 2, 4, 8):
            cnt = rd(id_sz); p += id_sz
            for _ in range(cnt):
                io_id = rd(id_sz); p += id_sz
                raw = body[p:p + size]; p += size
                io[io_id] = raw if io_id == IO_DALLAS_ID_1 else int.from_bytes(raw, "big", signed=io_id in SIGNED_IDS)
        if ext:
            nx = rd(2); p += 2
            for _ in range(nx):
                io_id = rd(2); p += 2
                ln = rd(2); p += 2
                io[io_id] = body[p:p + ln]; p += ln
        out.append({"ts": datetime.fromtimestamp(ts_ms / 1000, tz=timezone.utc), "priority": prio,
                    "lat": lat / 1e7, "lng": lng / 1e7, "alt": alt, "heading": angle, "sats": sats,
                    "speed": speed, "event_id": event_id, "io": io, "codec": "8E" if ext else "8"})
    if body[p] != n1:
        raise TeltonikaError("record count mismatch")
    return out


def io_fields(io: dict) -> dict:
    """Every IO the table knows -> readable fields (value in units + text for status codes)."""
    out = {}
    for io_id, val in io.items():
        info = IO_INFO.get(io_id)
        if not info or isinstance(val, (bytes, bytearray)):
            continue
        key, _label, mul, _unit, enum = info
        if io_id == 25 and val in BLE_NO_DATA:
            out[key] = None; continue
        out[key] = round(val * mul, 3) if mul != 1 else val
        if enum:
            out[key + "_text"] = enum.get(val, str(val))
    return out


def io_table(io_raw: dict) -> list:
    """For the UI: one row per IO with id, label, raw value, converted value + unit."""
    rows = []
    io_raw = {int(k): v for k, v in (io_raw or {}).items() if str(k).lstrip("-").isdigit()}   # DB/JSON gives "1", live gives 1
    for k, v in sorted(io_raw.items()):
        info = IO_INFO.get(int(k))
        if info and not isinstance(v, str):
            key, label, mul, unit, enum = info
            conv = "no sensor" if int(k) == 25 and v in BLE_NO_DATA else (enum.get(v, v) if enum else (round(v * mul, 3) if mul != 1 else v))
            rows.append({"id": int(k), "name": key, "label": label, "raw": v, "value": conv, "unit": "" if enum else unit})
        else:
            rows.append({"id": int(k), "name": f"io_{k}", "label": f"IO {k}", "raw": v, "value": v, "unit": ""})
    return rows


def decode_json_payload(payload: dict) -> dict:
    """Teltonika 'Codec JSON' (what the FMC920 sends to AWS IoT MQTT) -> same record shape as decode_avl()."""
    rep = payload.get("state", {}).get("reported", payload)
    lat, lng = 0.0, 0.0
    if rep.get("latlng"):
        lat, lng = [float(x) for x in str(rep["latlng"]).split(",")[:2]]
    io = {int(k): v for k, v in rep.items() if str(k).isdigit()}
    ts = rep.get("ts")
    return {"ts": datetime.fromtimestamp(ts / 1000, tz=timezone.utc) if ts else datetime.now(timezone.utc),
            "priority": rep.get("pr", 0), "lat": lat, "lng": lng, "alt": rep.get("alt", 0), "heading": rep.get("ang", 0),
            "sats": rep.get("sat", 0), "speed": rep.get("sp", 0), "event_id": rep.get("evt", 0), "io": io, "codec": "JSON"}


def normalize(rec: dict, fuel_cal=None, reefer_cal=None) -> dict:
    """Turn a decoded AVL record into normalized fields."""
    io = rec["io"]
    d = {
        "latitude": round(rec["lat"], 6), "longitude": round(rec["lng"], 6), "speed": rec["speed"],
        "heading": rec["heading"], "altitude": rec["alt"], "satellites": rec["sats"],
        "ignition": io.get(IO_IGNITION, 0), "gsm_signal": io.get(IO_GSM),
        "external_voltage": round(io[IO_EXT_VOLTAGE] / 1000, 2) if IO_EXT_VOLTAGE in io else None,
        "battery_voltage": round(io[IO_BATTERY_VOLTAGE] / 1000, 2) if IO_BATTERY_VOLTAGE in io else None,
        "odometer": round(io[IO_TOTAL_ODOMETER] / 1000, 1) if IO_TOTAL_ODOMETER in io else None,
        "engine_hours": round(io[IO_ENGINE_HOURS] / 60, 1) if IO_ENGINE_HOURS in io else None,
    }
    d.update(io_fields(io))
    d["io_raw"] = {str(k): (v.hex().upper() if isinstance(v, (bytes, bytearray)) else v) for k, v in io.items()}
    d["priority"] = rec.get("priority"); d["event_io"] = rec.get("event_id"); d["codec"] = rec.get("codec")
    if IO_DALLAS_TEMP_1 in io:
        d["dallas_temperature_c"] = round(io[IO_DALLAS_TEMP_1] / 10, 1)
        if IO_DALLAS_ID_1 in io:
            d["dallas_sensor_id"] = io[IO_DALLAS_ID_1].hex().upper()
    if IO_LLS1_LEVEL in io and fuel_cal:
        lit, pct = fuel_cal(io[IO_LLS1_LEVEL])
        d.update(fuel_raw=io[IO_LLS1_LEVEL], fuel_level_liters=lit, fuel_level_percent=pct, fuel_temp=io.get(IO_LLS1_TEMP))
    if IO_LLS2_LEVEL in io and reefer_cal:
        lit, pct = reefer_cal(io[IO_LLS2_LEVEL])
        d.update(reefer_fuel_level_liters=lit, reefer_fuel_level_percent=pct, reefer_fuel_temp=io.get(IO_LLS2_TEMP))
    return d


# ---------------------------------------------------------------- Codec 12: commands to the tracker over the same TCP link
# Same text commands as SMS (getinfo, getio, setparam 2007:1.2.3.4 ...), but no SMS login/password and no SIM credit.
CODEC12 = 0x0C


def build_codec12(command: str) -> bytes:
    c = command.encode()
    body = bytes([CODEC12, 1, 0x05]) + struct.pack(">I", len(c)) + c + bytes([1])
    return b"\x00\x00\x00\x00" + struct.pack(">I", len(body)) + body + struct.pack(">I", crc16_ibm(body))


def parse_codec12(packet: bytes) -> str:
    """Tracker's reply (type 0x06) -> text."""
    body = packet[8:-4]
    if len(body) < 8 or body[0] != CODEC12:
        raise TeltonikaError("not a Codec 12 packet")
    (size,) = struct.unpack(">I", body[3:7])
    return body[7:7 + size].decode(errors="replace")
