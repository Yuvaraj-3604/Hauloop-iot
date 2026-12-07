# Teltonika FMC650 / FMC125 / FMC920 (GPS tracker)

* Connects by TCP to **5027** (`config.PORT_TELTONIKA`). Real Teltonika Codec 8 / 8E format (`protocol.py`).
* Handshake: IMEI → server answers 0x01 if the IMEI is known (`fleet.lookup`); AVL packets → server answers the record count.
* IO elements used: ignition 239, movement 240, external voltage 66, battery 67, GSM 21, odometer 16,
  Italon fuel 201/202 (tank 2: 203/204), Dallas temp 72 / ID 76, engine hours 449 (Codec 8E only).
* Decoder entry: `decode_avl()`; handler: `ingest/server.py handle_teltonika`.
* Status: simulator sends real-format packets for 12 mock vehicles. For a real FMC: set its server to `<server ip>:5027`
  (Teltonika Configurator → GPRS) and add its IMEI on Device Onboarding.

## Location over SMS (local, no server) — `sms.py`
* Send `␣␣getgps` (two spaces first) to the tracker's SIM. Reply example:
  `GPS:1 Sat:9 Lat:10.823878 Long:78.686487 Alt:85 Speed:0 Dir:90 Date: 2026/12/2 Time: 5:30:12` (UTC).
* Paste it on the Device Capture page ("GPS tracker via SMS") → `POST /iot/teltonika/sms` → `state.ingest(<vehicle>, "gps", ...)`.
  The tracker must be added on Device Onboarding and assigned to a vehicle (`GET /iot/teltonika/real-devices`).
* GPS:0 / Sat:0 / 0,0 = no satellite fix yet (device indoors).

## Real FMC920 in this project (02-Dec-2026)
IMEI `868618083943613`, Airtel SIM, assigned to TN09BY7788. Its main server is the PRODUCTION AWS IoT (MQTT, TLS,
Codec JSON) — do not change it. For live TCP to this backend use **Second Server → Duplicate → <public ip>:5027, TCP**
once a public IP / cloud server exists (the office internet is behind ISP CGNAT, so port forwarding cannot work).
When the tracker sends real data, the simulator stops for that vehicle (5 min for TCP, 24 h for SMS positions).

## TCP flow (all payload fields)

```
FMC920 --TCP 5027 (Codec 8 / 8E / JSON)--> ingest/server.py handle_teltonika
   1. raw bytes  -> SQLite table raw_packets (hex, remote ip, time)
   2. decode     -> protocol.py (every IO id -> name, scaling, unit: IO_INFO)
   3. normalized -> state.ingest(...)  -> SQLite table gps_data
   4. frontend   -> GET /iot/teltonika/live  (summary + every IO + last raw packets)
```

* Test without the device reaching us: `run-replay.bat` (sends the real FMC920 payload, ignition toggles).
* Paste an MQTT Codec JSON payload: Device Capture → "GPS tracker — live data" → Decode & apply (`POST /iot/teltonika/json`).
* Ignition: yellow wire = DIN1 → IO 1 and IO 239 (ignition source DIN1). Wire to + supply = ON.
* Real device over TCP needs a public IP/server: Configurator → GPRS → **Second Server**, mode *Duplicate*,
  domain `<public ip>`, port `5027`, protocol TCP, TLS none. Do **not** change the main (AWS IoT) server.


## No Teltonika dependency

Nothing from Teltonika runs in this app: no Configurator, no FOTA WEB, no Teltonika cloud, no Teltonika library.
The protocol (Codec 8 / 8E / JSON / 12) is decoded by our own code in `protocol.py`.

| Need | Our app |
|---|---|
| See data | Device Capture → "GPS tracker — live data" (TCP, SMS reply, or pasted JSON) |
| Read inputs / ignition | Commands → `getio`, `readio 239` |
| Location now | Commands → `getgps` |
| Read settings | Commands → `getparam 2007;2008;2010` |
| Point 2nd server at us | Commands → `setparam 2007:<ip>;2008:5027;2009:0;2010:2` (2010: 0 off, 1 backup, 2 duplicate) |
| Restart | Commands → `cpureset` |

* Tracker online over TCP → command goes over the same TCP link (Codec 12) and the reply shows at once.
* Tracker offline → the app shows the exact SMS (`Flexi 2k25 <command>`); send it to the tracker SIM and paste the reply.
  SMS login/password: `config.py` TELTONIKA_SMS_LOGIN / TELTONIKA_SMS_PASSWORD.
* Blocked on purpose: `setparam` on 2004/2005/2006 (main production server) and 113 (data protocol), `defaultcfg`, `flush`, `deleterecords`.
* A vehicle with a real tracker on Device Onboarding is never filled by the simulator.
* Ignition change from the real tracker raises an "Ignition ON/OFF" alert.
* `run-replay.bat` also answers commands like the real FMC920, so the Commands box can be tested without the device.
