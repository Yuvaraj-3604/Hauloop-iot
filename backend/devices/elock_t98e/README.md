# T98E e-lock (Shenzhen HHD Technology "G-Lock")  — REAL DEVICE

Lock ID `675080192168`, BLE MAC `E4:3F:D4:1A:83:00`, modem IMEI `864675080192168`, SIM APN `cmiot`.
Installed (in this mock) on vehicle **TN38AX4521** (`config.REAL_ELOCK_VEHICLE`). Its mock e-lock is switched off.

## How data comes in (no vendor server, everything local)
1. **Bluetooth broadcast** (every ~200 ms, no connection needed) → `ble_live.py` on a laptop near the lock.
   Manufacturer data (company 0x0059), length-type-value items:
   | item | example | meaning |
   |---|---|---|
   | `03 01 xx xx` | `01 74` = 372 | battery voltage ×100 (3.72 V). Values outside 250–450 are an event code, not battery |
   | `02 03 xx` | `17` | **status byte**: bit0 = shackle closed, bit1 = sealed, bit4 = charging (bit2 unknown). Any other bit → tamper alarm |
   | `07 04 <6 bytes>` | MAC | lock MAC |
   Bits were found by testing (open / close / seal card / charger) and are set in `config.py`
   (`REAL_ELOCK_LOCK_BIT=0`, `REAL_ELOCK_SEAL_BIT=1`, `REAL_ELOCK_CHARGE_BIT=4`).
2. **SMS** (lock's own GPS) → `sms.py`. From the whitelisted phone send `HL<password>:GPS`, the lock answers
   `HL:GPS,<id>,<MM-dd HH:mm:ss>,<speed>Km/h,Baytery:<n>%,<Seal|Unseal>,<Normal|...>,GPS:<Valid|Invalid>,http://maps.google.com/?q=<lat>,<lng>`
   Paste it on the Device Capture page, or forward it automatically to `POST /iot/sms/incoming`.
   (GPS:Invalid = no satellite fix, the position is the last / cell location.)
3. **4G TCP (future, needs a public server)**: `HL<password>:IP,<server ip>,<port>,675080192168,0030` points the lock
   to our server. Current setting (from `HL<password>:INFO`): `13.206.141.0:3809`, interval 60 s.
   To go back: `HL<password>:IP,13.206.141.0,3809,675080192168,0060`. **Never send `DEFAULT*HHD`** (factory reset).
   The SMS password is NOT stored in the code — enter it on the Device Capture page (saved only in `data/sms_gateway.json`).

## Files
| File | What it does |
|---|---|
| `live.py` | Live logic + API: `/iot/real/elock` (status from BLE), `/iot/real/location`, `/iot/real/alarms`. Builds the E-Lock panel data, open/close/seal events (with time + location), alarms (pop-up, sound, Windows notification), keeps the lock location (SMS GPS > manual > laptop) |
| `sms.py` | SMS GPS: parse `HL:GPS` replies, `/iot/sms/incoming`, optional automatic request through an Android "SMS Gateway" phone (`/iot/sms/config`, `/iot/sms/request-location`) |
| `ble_live.py` | Laptop script: reads the BLE broadcast, decodes status/battery, sends to the backend, auto-reconnect. Run `run-ble-live.bat` (or `elock-live.bat` at the project root) |
| `ble_bridge.py` | Bluetooth debug: scan, connect to the Nordic UART (`6e400001…`), send/receive bytes, `--adv` broadcast watch |
| `ble_probe.py` | Sends read-only query commands over the Nordic UART (result: the lock does not answer text commands over BLE) |
| `mock_protocol.py` | ASCII format used only by the simulator's mock e-locks (TCP 5041) |

## Frontend pieces
`components/ElockAnim.vue` (animated lock + sound on/off), `components/LiveAlarms.vue` (pop-ups 3 s, siren, Windows
notification), Fleet Command E-Lock panel auto-refresh every 5 s (small block at the end of `views/FleetOperations.vue`),
`views/DeviceCapture.vue` (SMS paste, gateway settings, location card).

## Stored (store/db.py)
`elock_events` (every status), `elock_live_events`, `elock_alarms`, `elock_locations`, `sms_log`, `alerts`.
Read: `GET /iot/storage/elock_live_events?vehicle=TN38AX4521`.
