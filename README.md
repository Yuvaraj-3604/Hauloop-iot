# Hauloop IoT — Fleet Telemetry & Multi-Protocol Device Platform

Hauloop IoT is a full-stack fleet telematics and IoT device ingestion platform built with a **Python FastAPI** backend (multi-port TCP protocol decoders, BLE/SMS bridges, alert engine, SQLite/MongoDB/TimescaleDB storage) and a **Vue 3 + Vite + PrimeVue** frontend (Fleet Command, Device Dashboard, Device Onboarding, and Live Device Capture).

---

## Architecture Overview

```text
  Real IoT Devices / Protocol Simulator
   ├─ Teltonika GPS (Codec 8 / 8E)       ── TCP :5027 ──┐
   ├─ Italon Fuel Sensor (RS485 -> TCP)  ── TCP :5030 ──┤
   ├─ TPMS RF Receiver                   ── TCP :5031 ──┤
   ├─ SAE J1939 CAN Adapter              ── TCP :5032 ──┼──► FastAPI + Asyncio Ingest
   ├─ Jimi JC400 Dashcam (JT/T 808)      ── TCP :6808 ──┤     ├─► Live State & Alert Engine
   ├─ T98E E-Lock (TCP / BLE / SMS)      ── TCP :5041 ──┤     ├─► SQLite / MongoDB / TimescaleDB
   └─ Generic Capture (Auto-detect)      ── TCP :5050 ──┘     └─► MQTT Bridge (Optional)
                                                                     │
  Vue 3 Frontend (Vercel)  ◄──── REST / WebSocket (/api, /iot) ──────┘
```

---

## Project Structure

```text
hauloop-iot/
├── vercel.json                      # Vercel SPA build & rewrite configuration
├── .gitignore                       # Excludes secrets, DBs, logs, venv, node_modules
├── README.md                        # Project overview, setup, and deployment guide
├── docs/
│   ├── DEVICES.md                   # Supported hardware, TCP ports, and protocol specs
│   ├── API_CREDENTIALS.md           # Environment variables, API keys, and auth reference
│   └── Hauloop-IoT-Backend-Handover.pdf
├── backend/
│   ├── main.py                      # Unified entrypoint (FastAPI + TCP servers + Simulator)
│   ├── config.py                    # Central environment-driven configuration
│   ├── fleet.py                     # Vehicle registry & device-to-vehicle mapping
│   ├── users.json                   # Demo authentication users
│   ├── requirements.txt             # Python dependencies
│   ├── .env.example                 # Backend environment & API credentials template
│   ├── api/                         # FastAPI routers (/api/method/*, /iot/*, auth)
│   ├── alerts/                      # Real-time alert engine & offline watchdog
│   ├── bridge/                      # Optional production MQTT forwarder
│   ├── devices/                     # Modular per-device protocol decoders & tools
│   │   ├── elock_t98e/              # T98E / HHD G-Lock (BLE + SMS + TCP)
│   │   ├── teltonika_gps/           # Teltonika FMC650/125/920 (Codec 8/8E/12 + SMS)
│   │   ├── italon_fuel/             # Italon LLS fuel level sensor
│   │   ├── dallas_temp/             # Dallas DS18B20 1-Wire temperature sensor
│   │   ├── tpms/                    # Tyre Pressure Monitoring System
│   │   ├── can_j1939/               # SAE J1939 CAN bus adapter
│   │   ├── jimi_dashcam/            # Jimi JC400 (JT/T 808 + Tracksolid Pro API)
│   │   ├── gsm_modem/               # USB GSM modem for automated SMS polling
│   │   └── generic_capture/         # Port 5050 auto-detecting raw packet capture
│   ├── ingest/                      # Asyncio TCP socket listeners
│   ├── simulator/                   # Built-in multi-device protocol simulator
│   └── store/                       # In-memory live state, SQLite, geo, & TS store
├── frontend/
│   ├── package.json                 # Vue 3, Vite 6, PrimeVue 4, Tailwind CSS 4, Pinia
│   ├── vite.config.js               # Vite build & local dev proxy configuration
│   ├── server.config.json           # Target backend presets (local / dev / production)
│   ├── .env.example                 # Frontend environment variables template
│   └── src/
│       ├── views/                   # FleetOperations, DeviceDashboard, DeviceCapture, etc.
│       ├── components/              # LiveAlarms, ElockAnim, modals, charts
│       ├── core/                    # API client, auth store, env config
│       └── domains/                 # Fleeta & transport service layers
└── deploy/                          # Linux VPS deployment scripts (install/start/stop)
```

---

## Supported Devices & Protocols

| Device / Sensor | Protocol / Transport | Default Port | Integration Status |
|---|---|---|---|
| **T98E / HHD G-Lock E-Lock** | BLE Broadcast, SMS, TCP ASCII | `5041` | Real hardware integrated (BLE + SMS) |
| **Teltonika FMC650 / 125 / 920** | TCP Codec 8 / 8E / 12, SMS | `5027` | Real protocol decoder + SMS + Simulator |
| **Italon Fuel Sensor (LLS)** | Teltonika IO `201-204` or RS485->TCP | `5030` | Decoder + Simulator |
| **Dallas DS18B20 Temperature** | Teltonika 1-Wire IO `72, 76` | via `5027` | Decoder + Simulator |
| **TPMS Tyre Sensors** | RF Receiver -> TCP | `5031` | Placeholder frame + Simulator |
| **SAE J1939 CAN Adapter** | TCP text lines | `5032` | Decoder + Simulator |
| **Jimi IoT JC400 Dashcam** | JT/T 808 TCP + Tracksolid Pro API | `6808` | JT/T 808 + Tracksolid Cloud API |
| **Generic New Device** | Auto-detect (JT808 / GT06 / Text) | `5050` | Live Packet Capture UI |

See [docs/DEVICES.md](docs/DEVICES.md) for detailed protocol frames, IO mappings, and hardware setup.

---

## Local Development

### 1. Backend (Python 3.10+)

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python main.py
```

- **REST API**: `http://localhost:8000`
- **Swagger Docs**: `http://localhost:8000/docs`

### 2. Frontend (Node.js 18+)

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

- **Web App**: `http://localhost:5173`
- **Demo Login** (`backend/users.json`): `jones` / `12345678` (or `demo.operator` / `12345678`)

---

## Deployment

### Frontend on Vercel

The repository includes a root [vercel.json](vercel.json) configured for Vite + Vue Router SPA routing:

1. Import `https://github.com/Yuvaraj-3604/Hauloop-iot` into **Vercel**.
2. Keep the **Root Directory** as `.` (the root `vercel.json` automatically runs `cd frontend && npm install`, `cd frontend && npm run build`, and serves `frontend/dist`).
3. In **Vercel Project Settings -> Environment Variables**, add:
   - `VITE_API_BASE` = your HTTPS backend API URL (e.g. `https://api.yourdomain.com`)
   - `VITE_SERVER` = `production`
4. Deploy.

> **Important Note on Backend & Mixed Content:**
> Vercel hosts the static Vue 3 SPA. Because the backend runs persistent raw TCP socket servers (`5027`, `5030-5032`, `5041`, `5050`, `6808`), BLE listeners, and background pollers, the Python backend must run on a persistent server/VPS (see `deploy/README.md`). Ensure your backend is exposed over **HTTPS** when connecting from a `https://*.vercel.app` frontend to avoid browser mixed-content blocks.

### Backend on Linux VPS

See [deploy/README.md](deploy/README.md) for instructions on deploying the Python backend with `deploy/install.sh`, `deploy/start.sh`, and `deploy/server.env`.

---

## API & Credentials Reference

All environment variables, external API credentials (Tracksolid Pro / Jimi, MQTT Bridge, MongoDB/TimescaleDB, Teltonika SMS), and endpoint groups are documented in [docs/API_CREDENTIALS.md](docs/API_CREDENTIALS.md).
