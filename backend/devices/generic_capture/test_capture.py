"""
Test the raw capture port without a real device:  python -m devices.generic_capture.test_capture [host] [port]
Sends a JT808 register + location, a GT06 login + location and a text line, then prints the server replies.
"""
import socket, struct, sys, time
sys.path.insert(0, __import__("os").path.abspath(__import__("os").path.join(__import__("os").path.dirname(__file__), "..", "..")))
from devices.generic_capture.capture import _jt_escape, _xor, _crc_itu

host = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
port = int(sys.argv[2]) if len(sys.argv) > 2 else 5050


def jt(msg_id, body, serial):
    raw = struct.pack(">HH", msg_id, len(body)) + bytes.fromhex("067508019216") + struct.pack(">H", serial) + body
    return b"\x7e" + _jt_escape(raw + bytes([_xor(raw)])) + b"\x7e"


def bcd_now():
    return bytes.fromhex(time.strftime("%y%m%d%H%M%S"))


def send(frames, label):
    s = socket.create_connection((host, port), timeout=5)
    for f in frames:
        s.sendall(f); time.sleep(0.3)
        try:
            print(label, "reply:", s.recv(1024).hex().upper())
        except socket.timeout:
            print(label, "no reply")
    s.close()


loc = struct.pack(">IIIIHHH", 0, 0x03, int(11.0168 * 1e6), int(76.9558 * 1e6), 420, 0, 90) + bcd_now() + bytes([0x30, 1, 25, 0x31, 1, 9, 0xF1, 2, 0x00, 0x55])
send([jt(0x0100, b"\x00" * 37 + b"T98E", 1), jt(0x0200, loc, 2)], "JT808")

def gt(proto, info, serial=1):
    content = bytes([proto]) + info + struct.pack(">H", serial)
    ln = bytes([len(content) + 2])
    return b"\x78\x78" + ln + content + struct.pack(">H", _crc_itu(ln + content)) + b"\x0d\x0a"
t = time.localtime()
gps = bytes([t.tm_year % 100, t.tm_mon, t.tm_mday, t.tm_hour, t.tm_min, t.tm_sec, 0xC9]) + struct.pack(">II", int(11.0168 * 1800000), int(76.9558 * 1800000)) + bytes([0]) + struct.pack(">H", 0x1400 | 90)
send([gt(0x01, bytes.fromhex("0675080192168000")), gt(0x22, gps + b"\x00" * 8, 2)], "GT06")

send([b"*HQ,675080192168,V1,143000,A,1101.0080,N,07657.3480,E,0.00,0,011226,FFFFFBFF#"], "TEXT")
print("Done — open http://localhost:5173/device-capture")
