"""Italon fuel level sensor — LLS-compatible protocol over RS485.

Used two ways:
  * Through the Teltonika tracker (FMC RS485 port) -> arrives as IO 201/202 (see teltonika.py).
  * Through an RS485->TCP gateway (this module). The gateway first sends "LOGIN,<serial>\r\n",
    then forwards raw LLS answer frames.

LLS periodic data answer (command 0x06):
  0x3E | addr | 0x06 | temp (int8 °C) | level (uint16 LE, 0..4095) | freq (uint16 LE) | CRC8
CRC8 = Dallas/Maxim (poly 0x31 reflected = 0x8C), over everything before it.
"""
import struct


def crc8_maxim(data: bytes) -> int:
    crc = 0
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0x8C if crc & 1 else crc >> 1
    return crc


def encode_frame(addr: int, level_raw: int, temp_c: int, freq: int = 0) -> bytes:
    body = struct.pack("<BBBbHH", 0x3E, addr, 0x06, int(temp_c), int(level_raw), int(freq))
    return body + bytes([crc8_maxim(body)])


FRAME_LEN = 9


def decode_frame(frame: bytes) -> dict:
    if len(frame) != FRAME_LEN or frame[0] != 0x3E:
        raise ValueError("not an LLS answer frame")
    if crc8_maxim(frame[:-1]) != frame[-1]:
        raise ValueError("LLS CRC mismatch")
    _, addr, cmd, temp, level, freq = struct.unpack("<BBBbHH", frame[:-1])
    if cmd != 0x06:
        raise ValueError(f"unsupported LLS cmd 0x{cmd:02X}")
    return {"addr": addr, "temp_c": temp, "level_raw": level, "freq": freq}


def make_calibration(tank_l: float, points: int = 11):
    """Linear calibration table raw(0..4095) -> litres. Replace with the real per-tank table."""
    table = [(round(4095 * i / (points - 1)), round(tank_l * i / (points - 1), 1)) for i in range(points)]

    def cal(raw):
        raw = max(0, min(4095, int(raw)))
        for (r0, l0), (r1, l1) in zip(table, table[1:]):
            if r0 <= raw <= r1:
                lit = l0 + (l1 - l0) * (raw - r0) / max(1, (r1 - r0))
                return round(lit, 1), round(lit / tank_l * 100, 1)
        return round(tank_l, 1), 100.0
    cal.table = table
    return cal


def liters_to_raw(liters: float, tank_l: float) -> int:
    return int(round(max(0, min(tank_l, liters)) / tank_l * 4095))
