"""
Fake USB GSM modem + fake FMC920 + fake e-lock, for testing "Automatic SMS" WITHOUT any hardware.

    python -m devices.gsm_modem.fake_modem          (from backend/)
    Device Capture -> Automatic SMS -> port:  socket://127.0.0.1:7777  -> Save & start

Answers AT commands like a real modem. When the app sends "... getio" to the tracker number it replies
after 2 s with "DI1:x ..." (--flip N: the wire flips every N getio), "getgps" -> a getgps reply, "HL..:GPS" -> lock reply.
Type  on / off  in this window to fake the yellow wire, or  evt  to fake an ignition event SMS.
"""
import re
import socket
import sys
import threading
import time

TRACKER = "+918925553049"
LOCK = "+919999900000"
inbox, ign, polls = {}, [1], [0]
FLIP = int(sys.argv[sys.argv.index("--flip") + 1]) if "--flip" in sys.argv else 0   # flip the wire every N getio
idx = [0]


def store(num, text):
    idx[0] += 1
    inbox[idx[0]] = (num, text)
    return idx[0]


def handle(conn):
    buf = b""
    pending_cmgs = None

    def out(s):
        conn.sendall((s + "\r\n").encode())

    def later(num, text):
        def go():
            time.sleep(2)
            i = store(num, text)
            out(f'+CMTI: "SM",{i}')
        threading.Thread(target=go, daemon=True).start()

    def keyboard():
        for line in sys.stdin:
            w = line.strip().lower()
            if w in ("on", "off"):
                ign[0] = 1 if w == "on" else 0; print("yellow wire", w.upper())
            elif w == "evt":
                later(TRACKER, f"Ignition: {'On' if ign[0] else 'Off'}")
    threading.Thread(target=keyboard, daemon=True).start()

    while True:
        d = conn.recv(1024)
        if not d:
            return
        buf += d
        if pending_cmgs is not None:
            if b"\x1a" in buf:
                text, buf = buf.split(b"\x1a", 1)
                text = text.decode(errors="replace").strip()
                num = pending_cmgs; pending_cmgs = None
                print(f"SMS to {num}: {text}")
                out("+CMGS: 1"); out("OK")
                low = text.lower()
                if re.sub(r"\D", "", num)[-10:] == re.sub(r"\D", "", TRACKER)[-10:]:
                    if low.endswith("getio"):
                        polls[0] += 1
                        if FLIP and polls[0] % FLIP == 0:
                            ign[0] ^= 1; print("yellow wire", "ON" if ign[0] else "OFF", "(auto flip)")
                        later(TRACKER, f"DI1:{ign[0]} DI2:0 DI3:0 AIN1:0.000 DO1:0 DO2:0")
                    elif low.endswith("getgps"):
                        later(TRACKER, "GPS:1 Sat:9 Lat:10.823878 Long:78.686487 Alt:85 Speed:0 Dir:90 "
                                       f"Date: {time.strftime('%Y/%m/%d', time.gmtime())} Time: {time.strftime('%H:%M:%S', time.gmtime())}")
                    else:
                        later(TRACKER, "OK")
                elif ":GPS" in text.upper():
                    later(LOCK, "HL:GPS,675080192168,12-02 13:10:00,0Km/h,Battery:97%,Seal,Normal,GPS:Valid,"
                                "http://maps.google.com/?q=10.823878,78.686487")
            continue
        while b"\r" in buf:
            line, buf = buf.split(b"\r", 1)
            at = line.decode(errors="replace").strip()
            if not at:
                continue
            u = at.upper()
            if u.startswith("AT+CMGS="):
                pending_cmgs = at.split("=", 1)[1].strip('"')
                conn.sendall(b"\r\n> ")
                break
            elif u.startswith("AT+COPS?"):
                out('+COPS: 0,0,"FAKE-AIRTEL"'); out("OK")
            elif u.startswith("AT+CSQ"):
                out("+CSQ: 22,0"); out("OK")
            elif u.startswith('AT+CMGL'):
                for i, (n, t) in sorted(inbox.items()):
                    out(f'+CMGL: {i},"REC UNREAD","{n}",,"26/12/02,13:00:00+22"'); out(t)
                out("OK")
            elif u.startswith("AT+CMGD="):
                inbox.pop(int(u.split("=")[1].split(",")[0]), None); out("OK")
            else:
                out("OK")


def main():
    s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("127.0.0.1", 7777)); s.listen(1)
    print("Fake GSM modem on socket://127.0.0.1:7777  (type on / off / evt)")
    while True:
        c, _ = s.accept()
        print("app connected")
        try:
            handle(c)
        except (ConnectionResetError, BrokenPipeError):
            pass
        print("app disconnected")


if __name__ == "__main__":
    main()
