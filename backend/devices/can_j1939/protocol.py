"""SAE J1939 CAN adapter -> TCP.

The CAN gateway sends text lines (easy to log / replay):
  LOGIN,<device_id>
  CAN,<29-bit id hex>,<8 data bytes hex>
Server replies "OK\r\n" to LOGIN.

PGNs decoded:
  61444 EEC1   engine speed      bytes 4-5 LE * 0.125 rpm
  65262 ET1    coolant temp      byte 1 - 40 °C
  65276 DD     fuel level        byte 2 * 0.4 %
  65217 VDHR   total distance    bytes 1-4 LE * 5 m
  65253 HOURS  engine hours      bytes 1-4 LE * 0.05 h
  65265 CCVS   wheel speed       bytes 2-3 LE / 256 km/h
  65226 DM1    active DTCs       SPN/FMI of first DTC
"""


def pgn_of(can_id: int) -> int:
    pf = (can_id >> 16) & 0xFF
    ps = (can_id >> 8) & 0xFF
    dp = (can_id >> 24) & 0x01
    return (dp << 16) | (pf << 8) | (ps if pf >= 240 else 0)


def make_id(pgn: int, priority: int = 6, src: int = 0) -> int:
    return (priority << 26) | (pgn << 8) | src


def _le(b, n):
    return int.from_bytes(b[:n], "little")


def encode(values: dict) -> list:
    """values -> list of (can_id, data bytes). Used by the simulator."""
    frames = []
    rpm = int(values["rpm"] / 0.125)
    frames.append((make_id(61444, 3), bytes([0xFF, 0xFF, 0xFF]) + rpm.to_bytes(2, "little") + b"\xFF\xFF\xFF"))
    frames.append((make_id(65262), bytes([int(values["coolant"]) + 40]) + b"\xFF" * 7))
    frames.append((make_id(65276), bytes([0xFF, int(values["fuel_pct"] / 0.4)]) + b"\xFF" * 6))
    frames.append((make_id(65217), int(values["odometer_km"] * 1000 / 5).to_bytes(4, "little") + b"\xFF" * 4))
    frames.append((make_id(65253), int(values["engine_hours"] / 0.05).to_bytes(4, "little") + b"\xFF" * 4))
    frames.append((make_id(65265), b"\xFF" + int(values["speed"] * 256).to_bytes(2, "little") + b"\xFF" * 5))
    if values.get("dtc"):
        spn, fmi = values["dtc"]
        frames.append((make_id(65226), bytes([0x04, 0xFF, spn & 0xFF, (spn >> 8) & 0xFF, ((spn >> 11) & 0xE0) | fmi, 1, 0xFF, 0xFF])))
    return frames


def decode(can_id: int, data: bytes) -> dict:
    pgn = pgn_of(can_id)
    if pgn == 61444:
        return {"rpm": round(_le(data[3:5], 2) * 0.125)}
    if pgn == 65262:
        return {"coolant_temp": data[0] - 40}
    if pgn == 65276:
        return {"can_fuel_percent": round(data[1] * 0.4, 1)}
    if pgn == 65217:
        return {"can_odometer": round(_le(data, 4) * 5 / 1000, 1)}
    if pgn == 65253:
        return {"can_engine_hours": round(_le(data, 4) * 0.05, 1)}
    if pgn == 65265:
        return {"can_speed": round(_le(data[1:3], 2) / 256, 1)}
    if pgn == 65226:
        spn = data[2] | (data[3] << 8) | ((data[4] & 0xE0) << 11)
        return {"dtc": {"spn": spn, "fmi": data[4] & 0x1F}}
    return {}
