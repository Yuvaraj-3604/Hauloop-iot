# API & Credentials Reference

This document details environment variables, external API credentials, authentication, and core HTTP endpoints.

> **Security Rule:** Never commit `.env`, `deploy/secrets.env`, `deploy/server.env`, or any file containing live API keys or passwords. Use `.env.example` templates and set production secrets via your hosting provider (Vercel Environment Variables / VPS `secrets.env`).

---

## 1. Backend Environment Variables (`backend/.env`)

### Server & Ports
| Variable | Default | Description |
|---|---|---|
| `API_HOST` | `0.0.0.0` | FastAPI bind address |
| `API_PORT` | `8000` | FastAPI HTTP/WebSocket port |
| `TCP_HOST` | `0.0.0.0` | TCP ingestion bind address |
| `PORT_TELTONIKA` | `5027` | Teltonika Codec 8 / 8E TCP port |
| `PORT_ITALON_LLS` | `5030` | Italon RS485->TCP gateway port |
| `PORT_TPMS` | `5031` | TPMS RF receiver TCP port |
| `PORT_CAN` | `5032` | SAE J1939 CAN adapter TCP port |
| `PORT_JT808` | `6808` | Jimi JC400 JT/T 808 TCP port |
| `PORT_ELOCK` | `5041` | T-98 E-Lock TCP port |
| `PORT_CAPTURE` | `5050` | Generic auto-detect capture port |
| `PUBLIC_HOST` | `""` | Public IP/domain used in SMS device setup commands |
| `PUBLIC_TCP_PORT` | `5027` | Public TCP port used in SMS device setup commands |

### Simulator & Storage
| Variable | Default | Description |
|---|---|---|
| `RUN_SIMULATOR` | `1` | `1` = run mock device simulator, `0` = real devices only |
| `SIM_TARGET_HOST` | `127.0.0.1` | Target host for simulator TCP packets |
| `SIM_INTERVAL_SEC` | `5` | Simulator emit interval (seconds) |
| `STORE_SIMULATOR_DATA` | `0` | `1` = persist simulator packets to SQLite |
| `MONGO_URL` | `""` | Optional MongoDB connection URI |
| `MONGO_DB` | `hauloop_iot` | MongoDB database name |
| `DATA_STORE_URL` | `""` | Optional PostgreSQL / TimescaleDB URI (`postgresql://...`) |

### Device Credentials & Hardware IDs
| Variable | Default | Description |
|---|---|---|
| `REAL_ELOCK_ID` | `675080192168` | Physical T98E lock ID |
| `REAL_ELOCK_MAC` | `E4:3F:D4:1A:83:00` | Physical T98E Bluetooth MAC |
| `REAL_ELOCK_VEHICLE` | `TN09BY7788` | Vehicle assigned to the real T98E lock (`""` to disable) |
| `TELTONIKA_SMS_LOGIN` | `Flexi` | Teltonika Configurator SMS login |
| `TELTONIKA_SMS_PASSWORD` | `2k25` | Teltonika Configurator SMS password |
| `REAL_SMS_ONLINE_SEC` | `1800` | Duration (s) an SMS-only tracker stays marked online |

### Jimi / Tracksolid Pro Open API (Read-Only)
| Variable | Default | Description |
|---|---|---|
| `JIMI_APP_KEY` | `""` | Tracksolid Pro App Key |
| `JIMI_APP_SECRET` | `""` | Tracksolid Pro App Secret |
| `JIMI_USER_ID` | `""` | Tracksolid Pro account user ID |
| `JIMI_USER_PWD_MD5` | `""` | MD5 hash of the Tracksolid Pro password |
| `JIMI_BASE_URL` | `""` | Tracksolid Pro REST endpoint (e.g. `https://open.tracksolidpro.com/route/rest`) |
| `JIMI_POLL_SEC` | `30` | Location polling interval (seconds) |
| `JIMI_ALARM_POLL_SEC` | `5` | Alarm polling interval (seconds) |

### Production MQTT Bridge
| Variable | Default | Description |
|---|---|---|
| `BRIDGE_ENABLED` | `0` | `1` = enable forwarding to production MQTT broker |
| `BRIDGE_MQTT_HOST` | `localhost` | MQTT broker hostname |
| `BRIDGE_MQTT_PORT` | `1883` | MQTT broker port |
| `BRIDGE_MQTT_USER` | `""` | MQTT username |
| `BRIDGE_MQTT_PASS` | `""` | MQTT password |
| `BRIDGE_TOPIC_TEMPLATE` | `hauloop/{vehicle_id}/{device_type}` | MQTT topic pattern |
| `BRIDGE_ALLOW_SIMULATOR` | `0` | `1` = forward simulated data |
| `BRIDGE_VEHICLE_ALLOWLIST` | `""` | Comma-separated vehicle IDs to forward |

---

## 2. Frontend Environment Variables (`frontend/.env.local` / Vercel)

| Variable | Default | Description |
|---|---|---|
| `VITE_SERVER` | `dev` | Preset key in `frontend/server.config.json` (`local`, `dev`, `production`) |
| `VITE_API_BASE` | `""` | Full backend API base URL (overrides `server.config.json` on build) |

---

## 3. Core API Endpoints

Interactive Swagger documentation is available at `http://<backend-host>:8000/docs`.

- **Authentication (`/iot/auth/*`):**
  - `POST /iot/auth/login` — Authenticate demo user (returns `token` + user profile)
  - `GET /iot/auth/me` — Validate `x-token` header
- **Fleet Command (`/api/method/*`):**
  - Frappe-compatible endpoints consumed by `FleetOperations.vue`
- **Device Dashboard & Onboarding (`/iot/fleeta/*`):**
  - Device CRUD, vehicle assignment, telemetry summaries
- **Real Device & Capture (`/iot/real/*`, `/iot/teltonika/*`, `/iot/sms/*`):**
  - `GET /iot/real/elock`, `GET /iot/real/alarms`, `POST /iot/sms/incoming`
  - `GET /iot/teltonika/live`, `POST /iot/teltonika/sms`, `POST /iot/teltonika/json`
  - `GET /iot/storage`, `GET /iot/storage/{collection}`
