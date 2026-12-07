# Supported IoT Devices & Protocols

This document describes the hardware devices, transport protocols, TCP ports, and data pipelines supported by Hauloop IoT.

---

## 1. Device Matrix

| Folder | Device | Transport | Default Port | Status |
|---|---|---|---|---|
| `backend/devices/elock_t98e/` | **T98E / HHD G-Lock E-Lock** | BLE Broadcast, SMS, TCP | `5041` | Real device integrated |
| `backend/devices/teltonika_gps/` | **Teltonika FMC650 / FMC125 / FMC920** | TCP (Codec 8 / 8E / 12), SMS | `5027` | Real protocol + SMS + Simulator |
| `backend/devices/italon_fuel/` | **Italon Fuel Level Sensor (LLS)** | Teltonika IO `201-204` or RS485->TCP | `5030` | Decoder + Simulator |
| `backend/devices/dallas_temp/` | **Dallas DS18B20 Temperature** | Teltonika 1-Wire IO `72, 76` | via `5027` | Decoder + Simulator |
| `backend/devices/tpms/` | **TPMS Tyre Pressure Sensors** | RF Receiver -> TCP | `5031` | Placeholder frame + Simulator |
| `backend/devices/can_j1939/` | **SAE J1939 CAN Adapter** | TCP text lines | `5032` | Decoder + Simulator |
| `backend/devices/jimi_dashcam/` | **Jimi IoT JC400 Dashcam** | TCP JT/T 808 + Tracksolid Pro API | `6808` | JT/T 808 + Cloud API |
| `backend/devices/gsm_modem/` | **USB GSM Modem** | Serial AT commands | USB/COM | Automated SMS polling |
| `backend/devices/generic_capture/` | **Any New / Unknown Device** | TCP / USB Serial / BLE | `5050` | Live capture & inspection |

---

## 2. Device Integration Details

### T98E / HHD G-Lock E-Lock (`elock_t98e`)
- **Bluetooth Low Energy (BLE):** `ble_live.py` listens for manufacturer data (`0x0059`) every ~200 ms and decodes battery voltage and status bits (`REAL_ELOCK_LOCK_BIT`, `REAL_ELOCK_SEAL_BIT`, `REAL_ELOCK_CHARGE_BIT`).
- **SMS GPS:** Sending `HL<password>:GPS` from a whitelisted number returns battery %, seal state, GPS validity, and Google Maps coordinates, parsed by `sms.py` or forwarded to `POST /iot/sms/incoming`.
- **4G TCP:** Configurable via SMS command `HL<password>:IP,<host>,<port>,<id>,<interval>` to stream directly to port `5041`.

### Teltonika GPS Trackers (`teltonika_gps`)
- **TCP Codec 8 / 8E / 12:** Handshakes via IMEI (`fleet.py` lookup), decodes AVL records and IO elements:
  - `239`: Ignition, `240`: Movement, `66`: External Voltage, `67`: Battery, `21`: GSM Signal, `16`: Odometer
  - `201-204`: Italon Fuel Level (Tank 1 & 2)
  - `72, 76`: Dallas DS18B20 Temperature & Sensor ID
  - `449`: Engine Hours (Codec 8E)
- **Remote Commands:** Supports Codec 12 over active TCP links and SMS fallback (`<login> <password> <command>`).

### Jimi IoT JC400 AI Dashcam (`jimi_dashcam`)
- **TCP JT/T 808 (`6808`):** Handles registration (`0x0100`), auth/heartbeat (`0x0200`), location, and SuBiao `0x65` DSM driver alarms.
- **Tracksolid Pro Open API (`cloud.py`):** Optional read-only cloud poller using `JIMI_APP_KEY`, `JIMI_APP_SECRET`, `JIMI_USER_ID`, and `JIMI_USER_PWD_MD5` to fetch device lists, live locations, and ADAS/DSM alarms.

### Generic Device Capture (`generic_capture`)
- **Port `5050`:** Accepts unknown TCP streams, auto-detects JT808, GT06, or ASCII text frames, logs raw hex packets to SQLite (`raw_packets`), and displays them in the `/device-capture` UI.

---

## 3. Data Pipeline

Every decoded payload follows the same normalized flow:
1. **Ingest:** `ingest/server.py` receives raw bytes and logs to SQLite (`raw_packets`).
2. **Decode:** `devices/<device>/protocol.py` parses binary/text frames.
3. **State & Alerts:** `store/state.py` updates live vehicle state and triggers `alerts/engine.py` (overspeed, low TPMS, fuel theft, tamper, offline watchdog).
4. **Persistence:** `store/db.py` writes to SQLite (`backend/data/hauloop_iot.db`), with optional MongoDB (`MONGO_URL`) or TimescaleDB (`DATA_STORE_URL`).
5. **Bridge:** `bridge/mqtt_bridge.py` optionally forwards normalized telemetry to an external MQTT broker (`BRIDGE_ENABLED=1`).
