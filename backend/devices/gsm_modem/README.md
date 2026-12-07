# Automatic SMS (USB GSM modem)

No public IP / TCP yet? This makes the real devices update **automatically** over SMS, with only our own code
(no phone app, no third-party service).

```
 laptop (backend) --USB--> GSM modem (any SIM)  ~~SMS~~>  FMC920 SIM 89255 53049 / e-lock SIM
        ^                                          <~~SMS~~  replies (getio / getgps / HL:GPS)
        |  modem.py reads every SMS (+CMTI) -> teltonika apply_text() / elock apply_gps() -> live data, alerts, DB
```

## Hardware
Any USB GSM/4G modem that gives a COM port and answers AT commands, e.g. a SIM800C USB dongle,
SIM7600 / Quectel EC200U / EC25 USB stick, or a Huawei E173 in modem mode. Put any SIM with SMS pack in it.
(Windows: Device Manager → Ports (COM & LPT) shows "…AT Port" / "USB-SERIAL CH340" etc. — that COM number.)

## Use
1. Plug the modem, start the backend.
2. Device Capture → **Automatic SMS** → choose the COM port, tracker SIM number, poll minutes → **Save & start**.
3. Status turns *running · operator · signal*. Every N minutes the app sends `Flexi 2k25 getio` (ignition) and
   `Flexi 2k25 getgps` (location); replies are applied by themselves. Ignition change → pop-up + sound + Windows alert.
4. Optional: e-lock SIM number + password → `HL<pwd>:GPS` every N minutes → lock location on the map.

Each poll = 1 SMS from the modem SIM. 2 min getio ≈ 720 SMS/day — pick what the SIM pack allows.
Event SMS (instant, no polling): set the FMC920 to SMS the modem number on ignition change; any reply text with
`DI1:x`, `Ignition: On/Off` or `IO ID:239 Value:x` is understood.

## Test without hardware
`run-fake-modem.bat` (or `python -m devices.gsm_modem.fake_modem --flip 3`), then port `socket://127.0.0.1:7777`.
The fake modem answers like the real FMC920; `--flip 3` toggles the yellow wire every 3 getio. Type `on` / `off` in its window.

## Files
- `modem.py` — AT driver + poller + dispatcher (one thread owns the port; retries every 10 s on errors)
- `api.py` — `/iot/modem/status`, `/iot/modem/config`, `/iot/modem/send`
- `fake_modem.py` — fake modem + fake tracker + fake lock for testing
- settings: `backend/data/gsm_modem.json`

When a public server exists, TCP (port 5027) replaces this: the tracker then pushes every 10 s by itself.
