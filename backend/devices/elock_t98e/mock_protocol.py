"""T-98 e-lock ASCII protocol (over TCP).

  *T98,<lock id>,<yyMMddHHmmss>,<A|V>,<lat>,<lng>,<speed>,<lock L|U>,<seal 1|0>,<shackle C|O>,<battery %>,<alarm code>,<event code>#

alarm codes: 0 none, 1 tamper, 2 shackle cut, 3 illegal unlock, 4 low battery
event codes: 0 none, 1 sealed, 2 unsealed, 3 shackle closed, 4 shackle opened, 5 RFID unlock, 6 platform unlock

Server replies "*ACK,<lock id>#".
NOTE: placeholder field order for the mock. Adjust decode_line() to the real T-98 document.
"""
from datetime import datetime, timezone, timedelta

IST = timezone(timedelta(hours=5, minutes=30))
ALARMS = {0: None, 1: "Tamper", 2: "Shackle Cut", 3: "Illegal Unlock", 4: "Low Battery"}
EVENTS = {0: None, 1: "Sealed", 2: "Unsealed", 3: "Shackle Closed", 4: "Shackle Opened", 5: "Unlocked by RFID", 6: "Unlocked via Platform"}


def encode_line(lock_id, lat, lng, speed, locked, sealed, shackle_closed, battery, alarm=0, event=0, ts=None):
    ts = ts or datetime.now(IST)
    return (f"*T98,{lock_id},{ts.strftime('%y%m%d%H%M%S')},A,{lat:.6f},{lng:.6f},{int(speed)},"
            f"{'L' if locked else 'U'},{1 if sealed else 0},{'C' if shackle_closed else 'O'},{int(battery)},{alarm},{event}#\r\n").encode()


def decode_line(line: str) -> dict:
    line = line.strip()
    if not (line.startswith("*T98,") and line.endswith("#")):
        raise ValueError("not a T-98 line")
    f = line[1:-1].split(",")
    if len(f) != 13:
        raise ValueError("T-98 field count")
    return {"lock_id": f[1], "ts": datetime.strptime(f[2], "%y%m%d%H%M%S").replace(tzinfo=IST), "gps_valid": f[3] == "A",
            "latitude": float(f[4]), "longitude": float(f[5]), "speed": int(f[6]), "locked": f[7] == "L",
            "seal": f[8] == "1", "shackle_close": f[9] == "C", "battery_level": int(f[10]),
            "alarm_code": int(f[11]), "alarm_type": ALARMS.get(int(f[11])), "event_code": int(f[12]), "event_name": EVENTS.get(int(f[12]))}
