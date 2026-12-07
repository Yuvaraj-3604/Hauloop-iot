"""TPMS RF receiver -> TCP gateway frame (binary).

  0xAA 0x55 | receiver_id (6 ascii) | count (1B) | count x tyre | XOR checksum (1B)
  tyre = position code (1B) | sensor id (4B) | pressure kPa (uint16 BE) | temp °C + 50 (1B) | battery % (1B) | status flags (1B)
status flags: bit0 = leak, bit1 = sensor low battery, bit2 = signal lost

NOTE: placeholder layout for the mock. Swap decode_frame() once the real receiver's spec arrives.
"""
import struct

POSITIONS = ["FL", "FR", "RL", "RR", "RL1", "RR1", "RL2", "RR2", "RLI", "RRI", "SP"]
KPA_PER_PSI = 6.894757


def _xor(data: bytes) -> int:
    x = 0
    for b in data:
        x ^= b
    return x


def encode_frame(receiver_id: str, tyres: list) -> bytes:
    body = b"\xAA\x55" + receiver_id.encode()[:6].ljust(6, b"0") + bytes([len(tyres)])
    for t in tyres:
        body += struct.pack(">BIHBBB", POSITIONS.index(t["pos"]), t["sensor"], int(round(t["psi"] * KPA_PER_PSI)),
                            int(round(t["temp"])) + 50, int(t.get("battery", 95)), int(t.get("flags", 0)))
    return body + bytes([_xor(body)])


def frame_length(header: bytes):
    """header = first 9 bytes -> total frame length."""
    return 9 + header[8] * 10 + 1


def decode_frame(frame: bytes) -> dict:
    if frame[:2] != b"\xAA\x55":
        raise ValueError("bad TPMS header")
    if _xor(frame[:-1]) != frame[-1]:
        raise ValueError("TPMS checksum mismatch")
    receiver = frame[2:8].decode()
    n = frame[8]
    tyres = []
    for i in range(n):
        pos, sensor, kpa, t50, bat, flags = struct.unpack(">BIHBBB", frame[9 + i * 10: 19 + i * 10])
        tyres.append({"position": POSITIONS[pos], "sensor_id": f"{POSITIONS[pos]}-{sensor:08X}",
                      "pressure_kpa": kpa, "pressure_psi": round(kpa / KPA_PER_PSI, 1), "temperature_c": t50 - 50,
                      "battery": bat, "leak": bool(flags & 1), "low_battery": bool(flags & 2), "signal_lost": bool(flags & 4)})
    return {"receiver_id": receiver, "tyres": tyres}
