"""
Automatic SMS for real devices - our own code, no phone app, no third-party service.

A USB GSM modem (any SIM, any operator) is plugged into this PC. It shows up as a COM port.
This module talks to it with standard AT commands (works with SIM800 / SIM7600 / Quectel EC200 / EC25 /
Huawei E173 in modem mode ...):

  * sends   "Flexi 2k25 getio" / "getgps" to the FMC920 SIM every N minutes   (Settings: poll_* below)
  * sends   "HL<pwd>:GPS" to the e-lock SIM (optional)
  * reads   every SMS that arrives (+CMTI) -> sender is the tracker  -> teltonika apply_text()  (ignition, location ...)
                                           -> sender is the e-lock   -> elock parse_reply()/apply_gps()
  * the tracker can also send an SMS by itself on ignition change (event SMS) -> same path, instant alert

Settings live in backend/data/gsm_modem.json (Device Capture page -> "Automatic SMS").
Testing without a modem: run fake_modem.py and set the port to  socket://127.0.0.1:7777
"""
import json
import os
import queue
import re
import threading
import time
from collections import deque

CFG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "gsm_modem.json")
DEFAULT = {"enabled": False, "port": "", "baud": 115200,
           "tracker_number": "8925553049", "tracker_imei": "",
           "poll_getio_min": 2.0, "poll_getgps_min": 10.0,
           "lock_number": "", "lock_password": "", "poll_lock_min": 0.0}
LOG = deque(maxlen=300)
STATUS = {"state": "stopped", "detail": "", "operator": None, "signal": None, "last_sent": None, "last_received": None,
          "sent": 0, "received": 0}
_out = queue.Queue()          # (number, text) to send now
_thread = None
_stop = threading.Event()


def load_cfg():
    try:
        return {**DEFAULT, **json.load(open(CFG_FILE))}
    except (OSError, ValueError):
        return dict(DEFAULT)


def save_cfg(c):
    os.makedirs(os.path.dirname(CFG_FILE), exist_ok=True)
    json.dump({k: c.get(k, v) for k, v in DEFAULT.items()}, open(CFG_FILE, "w"), indent=2)


def _now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def _log(direction, number, text, note=""):
    LOG.appendleft({"time": _now(), "dir": direction, "number": number, "text": text, "note": note})
    print(f"[modem] {direction} {number}: {text} {note}")


def digits(n):
    return re.sub(r"\D", "", str(n or ""))[-10:]       # compare by last 10 digits (+91 / 0 prefixes ignored)


def list_ports():
    try:
        from serial.tools import list_ports as lp
        return [{"port": p.device, "desc": p.description, "hwid": p.hwid} for p in lp.comports()]
    except Exception as e:
        return [{"port": "", "desc": f"pyserial not installed ({e})"}]


def send(number, text):
    _out.put((number, text))


# ---------------------------------------------------------------- what to do with an incoming SMS
def dispatch(number, text):
    c = load_cfg()
    STATUS["last_received"] = _now(); STATUS["received"] += 1
    try:
        if c["tracker_number"] and digits(number) == digits(c["tracker_number"]):
            from devices.teltonika_gps.sms import apply_text
            r = apply_text(text, c.get("tracker_imei") or None, via="modem")
            note = r.get("message") or (f"location {r['parsed']['latitude']},{r['parsed']['longitude']}" if r.get("ok") and r.get("parsed") else r.get("error", ""))
            _log("in", number, text, f"tracker -> {note}")
            return r
        if c["lock_number"] and digits(number) == digits(c["lock_number"]):
            from devices.elock_t98e import sms as lock
            d = lock.parse_reply(text)
            if d and d.get("type") == "GPS":
                lock.apply_gps(d)
            lock._log("in", text, {"via": "gsm-modem"})
            _log("in", number, text, "e-lock -> applied" if d else "e-lock -> saved")
            return d
        _log("in", number, text, "unknown sender (ignored)")
    except Exception as e:
        _log("in", number, text, f"error: {e}")


# ---------------------------------------------------------------- the modem (one thread owns the serial port)
class Modem:
    def __init__(self, port, baud):
        import serial
        self.ser = serial.serial_for_url(port, baudrate=baud, timeout=1) if "://" in port else serial.Serial(port, baud, timeout=1)
        self.urc = []                 # unsolicited lines seen while waiting for a command

    def _readline(self):
        return self.ser.readline().decode(errors="replace").strip()

    def cmd(self, at, wait=5.0, expect=("OK", "ERROR")):
        self.ser.write((at + "\r").encode())
        lines, end = [], time.time() + wait
        while time.time() < end:
            ln = self._readline()
            if not ln or ln == at:
                continue
            if ln.startswith("+CMTI"):
                self.urc.append(ln); continue
            lines.append(ln)
            if any(ln.startswith(e) or ln.endswith(e) for e in expect) or "+CMS ERROR" in ln or "+CME ERROR" in ln:
                break
        return lines

    def init(self):
        for at in ("AT", "ATE0", "AT+CMEE=2", "AT+CMGF=1", 'AT+CSCS="GSM"', 'AT+CPMS="SM","SM","SM"', "AT+CNMI=2,1,0,0,0"):
            r = self.cmd(at)
            if at == "AT" and "OK" not in r:
                raise IOError(f"no answer to AT ({r or 'nothing'}) - wrong COM port or modem busy")
        op = self.cmd("AT+COPS?"); sq = self.cmd("AT+CSQ")
        m = re.search(r'"([^"]+)"', " ".join(op)); STATUS["operator"] = m.group(1) if m else None
        m = re.search(r"\+CSQ:\s*(\d+)", " ".join(sq)); STATUS["signal"] = int(m.group(1)) if m else None

    def send_sms(self, number, text):
        self.ser.write(f'AT+CMGS="{number}"\r'.encode())
        end, buf = time.time() + 10, b""
        while time.time() < end and b">" not in buf:
            buf += self.ser.read(1)
        if b">" not in buf:
            raise IOError("modem did not ask for the text (no '>')")
        self.ser.write(text.encode() + b"\x1a")
        r = self._wait_ok(60)
        if not any(x.startswith("+CMGS") for x in r):
            raise IOError(f"send failed: {r}")

    def _wait_ok(self, wait):
        lines, end = [], time.time() + wait
        while time.time() < end:
            ln = self._readline()
            if not ln:
                continue
            if ln.startswith("+CMTI"):
                self.urc.append(ln); continue
            lines.append(ln)
            if ln == "OK" or "ERROR" in ln:
                break
        return lines

    def read_all(self):
        """Every stored SMS -> list of (index, number, text); deleted after reading."""
        lines = self.cmd('AT+CMGL="ALL"', wait=10)
        out, cur = [], None
        for ln in lines:
            m = re.match(r'\+CMGL:\s*(\d+),"[^"]*","([^"]*)"', ln)
            if m:
                cur = [int(m.group(1)), m.group(2), []]; out.append(cur)
            elif ln == "OK":
                break
            elif cur is not None:
                cur[2].append(ln)
        for idx, _, _ in out:
            self.cmd(f"AT+CMGD={idx}")
        return [(i, n, "\n".join(t).strip()) for i, n, t in out]

    def close(self):
        try:
            self.ser.close()
        except Exception:
            pass


def _run():
    from devices.teltonika_gps.sms import sms_text as tel_text
    m, last = None, {"getio": 0.0, "getgps": 0.0, "lock": 0.0}
    while not _stop.is_set():
        c = load_cfg()
        if not c["enabled"] or not c["port"]:
            STATUS.update(state="stopped", detail="Automatic SMS is off" if not c["enabled"] else "Choose the modem COM port")
            if m:
                m.close(); m = None
            time.sleep(2); continue
        try:
            if m is None:
                STATUS.update(state="connecting", detail=f"opening {c['port']}")
                m = Modem(c["port"], int(c["baud"]))
                m.init()
                STATUS.update(state="running", detail=f"modem ready on {c['port']}")
                _log("info", "", f"modem ready on {c['port']} · operator {STATUS['operator']} · signal {STATUS['signal']}/31")
                for _, num, txt in m.read_all():
                    dispatch(num, txt)
            # 1) something arrived?
            got = bool(m.urc); m.urc.clear()
            ln = m._readline()
            if ln.startswith("+CMTI") or got:
                for _, num, txt in m.read_all():
                    dispatch(num, txt)
            # 2) sends asked from the app
            while not _out.empty():
                num, txt = _out.get_nowait()
                m.send_sms(num, txt); STATUS["last_sent"] = _now(); STATUS["sent"] += 1
                _log("out", num, txt)
            # 3) automatic polling
            now = time.time()
            plan = [("getio", c["tracker_number"], tel_text("getio"), c["poll_getio_min"]),
                    ("getgps", c["tracker_number"], tel_text("getgps"), c["poll_getgps_min"]),
                    ("lock", c["lock_number"], f"HL{c['lock_password']}:GPS", c["poll_lock_min"])]
            for key, num, txt, every in plan:
                if num and every and float(every) > 0 and now - last[key] >= float(every) * 60:
                    last[key] = now
                    m.send_sms(num, txt); STATUS["last_sent"] = _now(); STATUS["sent"] += 1
                    _log("out", num, txt, "auto")
        except Exception as e:
            STATUS.update(state="error", detail=str(e))
            _log("info", "", f"modem error: {e} (retry in 10 s)")
            if m:
                m.close(); m = None
            _stop.wait(10)


def start():
    global _thread
    if _thread and _thread.is_alive():
        return
    _stop.clear()
    _thread = threading.Thread(target=_run, name="gsm-modem", daemon=True)
    _thread.start()
