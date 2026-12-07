# Devices — one folder per device

Every device the platform talks to has its own folder. Each folder has a `README.md` (what it is, how it
connects, files, status) and the code that decodes it.

| Folder | Device | How data arrives | Status |
|---|---|---|---|
| `elock_t98e/` | T98E / HHD G-Lock e-lock (GPS + 4G + BLE) | Bluetooth broadcast (status), SMS `HL<pwd>:GPS` (lock GPS) | **REAL device integrated** (status, seal, battery, GPS via SMS, alarms) |
| `teltonika_gps/` | Teltonika FMC650 / FMC125 / FMC920 GPS | TCP 5027, Codec 8 / 8E | mock (simulator) — protocol is the real Teltonika format |
| `italon_fuel/` | Italon fuel level sensor (LLS) | via Teltonika IO 201/202, or RS485→TCP gateway on 5030 | mock |
| `dallas_temp/` | Dallas DS18B20 temperature | via Teltonika 1-Wire IO (72, 76) | mock |
| `tpms/` | TPMS tyre sensors | RF receiver → TCP 5031 | mock (placeholder frame) |
| `can_j1939/` | CAN adapter (J1939) | TCP 5032, text lines | mock |
| `jimi_dashcam/` | Jimi IoT JC400 dashcam | TCP 6808, JT/T 808 | mock |
| `generic_capture/` | ANY new device | TCP 5050 (auto-detects JT808 / GT06 / text), USB serial, BLE | tool for integrating new devices |

Where decoded data goes (same for every device): `store/state.py ingest()` → live state for the UI →
alerts (`alerts/engine.py`) → permanent storage (`store/db.py`, SQLite) → optional MongoDB / MQTT bridge.

- `gsm_modem/` — Automatic SMS through a USB GSM modem (polls the tracker / e-lock, reads replies). No phone app.
