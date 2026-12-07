"""
Replay a REAL tracker over TCP to this backend — tests the full TCP flow on this PC while the real FMC920 cannot reach
the PC (office internet is behind CGNAT). Same IMEI, same IO values, real Teltonika wire format.

    python -m devices.teltonika_gps.replay_tracker                        # Codec 8E binary, every 10 s, ignition as in the sample
    python -m devices.teltonika_gps.replay_tracker --ignition toggle      # ON / OFF every 30 s (like the yellow wire)
    python -m devices.teltonika_gps.replay_tracker --ignition on --codec json
    python -m devices.teltonika_gps.replay_tracker --payload my_payload.json --imei 868618083943613

The tracker must be added on Device Onboarding and assigned to a vehicle (else the server rejects the IMEI).
"""
import argparse
import json
import os
import select
import socket
import struct
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from devices.teltonika_gps import protocol as t  # noqa: E402

# Sample = the FMC920 'Codec JSON' record seen on 02-Dec-2026 (no fix, ignition off, on the desk)
SAMPLE = {"state": {"reported": {"16": 1224405, "21": 5, "25": 32767, "29": 0, "66": 11820, "67": 3844, "68": 139, "69": 2,
                                 "113": 26, "181": 0, "182": 0, "200": 0, "239": 0, "240": 1, "241": 40494, "463": 0,
                                 "pr": 0, "latlng": "10.823598,78.686072", "alt": 0, "ang": 0, "sat": 0, "sp": 0, "evt": 0}}}

ap = argparse.ArgumentParser()
ap.add_argument("--host", default="127.0.0.1")
ap.add_argument("--port", type=int, default=5027)
ap.add_argument("--imei", default="868618083943613")
ap.add_argument("--payload", help="JSON file with a Codec JSON payload ({'state':{'reported':{...}}})")
ap.add_argument("--codec", choices=["8E", "8", "json"], default="8E")
ap.add_argument("--ignition", choices=["sample", "on", "off", "toggle"], default="sample")
ap.add_argument("--every", type=int, default=10, help="seconds between records")
ap.add_argument("--count", type=int, default=0, help="stop after N records (0 = run until Ctrl+C)")
a = ap.parse_args()

payload = json.load(open(a.payload)) if a.payload else SAMPLE
rep = payload["state"]["reported"]

s = socket.create_connection((a.host, a.port), timeout=10)
s.sendall(t.encode_imei(a.imei))
if s.recv(1) != b"\x01":
    sys.exit(f"Server rejected IMEI {a.imei} — add it on Device Onboarding and assign it to a vehicle first.")
print(f"Connected to {a.host}:{a.port} as {a.imei} ({a.codec}). Ctrl+C to stop.")

def _recv(k):
    b = b""
    while len(b) < k:
        c = s.recv(k - len(b))
        if not c:
            raise ConnectionError("server closed")
        b += c
    return b


def _answer(r, rest_after_preamble=None):
    """Server sent a Codec 12 command (from the app's Commands box) -> answer like the real FMC920 would."""
    hdr = rest_after_preamble if rest_after_preamble is not None else _recv(8)[4:]
    (ln,) = struct.unpack(">I", hdr)
    body = _recv(ln + 4)[:-4]
    cmd = body[7:7 + struct.unpack(">I", body[3:7])[0]].decode(errors="replace").strip()
    lat, lng = (r.get("latlng") or "0,0").split(",")
    if cmd == "getio":
        reply = f"DI1:{r.get('1', r.get('239', 0))} DI2:0 DI3:0 AIN1:0.000 DO1:0 DO2:0"
    elif cmd.startswith("readio"):
        i = cmd.split()[-1]
        reply = f"IO ID:{i} Value:{r.get(i, 0)}"
    elif cmd == "getgps":
        reply = (f"GPS:{1 if r.get('sat') else 0} Sat:{r.get('sat', 0)} Lat:{lat} Long:{lng} Alt:{r.get('alt', 0)} "
                 f"Speed:{r.get('sp', 0)} Dir:{r.get('ang', 0)} Date: {time.strftime('%Y/%m/%d', time.gmtime())} "
                 f"Time: {time.strftime('%H:%M:%S', time.gmtime())}")
    elif cmd.startswith("getparam"):
        reply = " ".join(f"Param ID:{x} Value:(replay)" for x in cmd.split()[-1].split(";"))
    else:
        reply = f"(replay) OK {cmd}"
    c = reply.encode()
    rb = bytes([t.CODEC12, 1, 0x06]) + struct.pack(">I", len(c)) + c + bytes([1])
    s.sendall(b"\x00\x00\x00\x00" + struct.pack(">I", len(rb)) + rb + struct.pack(">I", t.crc16_ibm(rb)))
    print(f"{time.strftime('%H:%M:%S')}  command from app: {cmd!r} -> replied {reply!r}")


def _wait(r, seconds):
    end = time.time() + seconds
    while (left := end - time.time()) > 0:
        ready, _, _ = select.select([s], [], [], left)
        if ready:
            _answer(r)


n = 0
try:
    while True:
        r = dict(rep)
        r["ts"] = int(time.time() * 1000)
        if a.ignition in ("on", "off"):
            r["239"] = r["1"] = 1 if a.ignition == "on" else 0
        elif a.ignition == "toggle":
            r["239"] = r["1"] = (n // 3) % 2          # 3 records ON, 3 records OFF ...
        if a.codec == "json":
            data = json.dumps({"state": {"reported": r}}).encode()
        else:
            rec = t.decode_json_payload({"state": {"reported": r}})
            data = t.encode_avl([{"ts": rec["ts"].timestamp(), "lat": rec["lat"], "lng": rec["lng"], "alt": rec["alt"],
                                  "angle": rec["heading"], "sats": rec["sats"], "speed": rec["speed"],
                                  "event_id": rec["event_id"], "io": rec["io"]}], a.codec)
        s.sendall(data)
        ack = _recv(4)
        while ack == b"\x00\x00\x00\x00":          # a command arrived before the ack
            _answer(r, _recv(4)); ack = _recv(4)
        n += 1
        print(f"{time.strftime('%H:%M:%S')}  record {n}: ignition={r.get('239')}  lat,lng={r.get('latlng')}  "
              f"ext {r.get('66', 0) / 1000:.2f} V  -> ack {struct.unpack('>I', ack)[0] if len(ack) == 4 else ack}")
        if a.count and n >= a.count:
            break
        _wait(r, a.every)
except KeyboardInterrupt:
    pass
finally:
    s.close()
