"""Central configuration. Override any value with an environment variable."""
import os


def _load_env_files():
    """Load backend/.env and deploy/secrets.env without overriding existing OS env vars."""
    base = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(base, ".env"),
        os.path.join(os.path.dirname(base), "deploy", "secrets.env"),
    ]
    for path in candidates:
        if not os.path.isfile(path):
            continue
        try:
            with open(path, encoding="utf-8") as f:
                for line in f:
                    s = line.strip()
                    if not s or s.startswith("#") or "=" not in s:
                        continue
                    k, v = s.split("=", 1)
                    k = k.strip()
                    v = v.strip()
                    if len(v) >= 2 and ((v[0] == v[-1] == "'") or (v[0] == v[-1] == '"')):
                        v = v[1:-1]
                    if k and k not in os.environ:
                        os.environ[k] = v
        except Exception as e:
            print(f"[config] failed to load {path}: {e}")


_load_env_files()

API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))

# TCP ingestion ports (one listener per protocol)
TCP_HOST = os.getenv("TCP_HOST", "0.0.0.0")
PORT_TELTONIKA = int(os.getenv("PORT_TELTONIKA", "5027"))   # FMC650 / FMC125 / FMC920 (Codec 8 / 8E)
PORT_ITALON_LLS = int(os.getenv("PORT_ITALON_LLS", "5030"))  # Italon fuel sensor via RS485->TCP gateway
PORT_TPMS = int(os.getenv("PORT_TPMS", "5031"))              # TPMS RF receiver
PORT_CAN = int(os.getenv("PORT_CAN", "5032"))                # J1939 CAN adapter
PORT_JT808 = int(os.getenv("PORT_JT808", "6808"))            # Jimi IoT dashcam (JT/T 808)
PORT_ELOCK = int(os.getenv("PORT_ELOCK", "5041"))            # T-98 e-lock
# Real T98E e-lock (live over Bluetooth via devices/elock_t98e/ble_live.py). It replaces the mock e-lock of this vehicle.
REAL_ELOCK_ID = os.getenv("REAL_ELOCK_ID", "675080192168")
REAL_ELOCK_MAC = os.getenv("REAL_ELOCK_MAC", "E4:3F:D4:1A:83:00")
REAL_ELOCK_VEHICLE = os.getenv("REAL_ELOCK_VEHICLE", "TN09BY7788")   # set "" to disable
# Which bit of the broadcast status byte means "locked" (unknown until tested: lock -> note byte, unlock -> note byte).
# (tested 01-Dec)  -1 = not known yet (dashboard shows the raw status instead of Locked/Unlocked).
REAL_ELOCK_LOCK_BIT = int(os.getenv("REAL_ELOCK_LOCK_BIT", "0"))      # observed: 0x05/0x17 closed -> 0x10/0x14 opened  => bit0 = shackle closed
REAL_ELOCK_SEAL_BIT = int(os.getenv("REAL_ELOCK_SEAL_BIT", "1"))      # observed: 0x05 closed (not sealed) -> 0x17 closed + seal card scanned  => bit1 = sealed
REAL_ELOCK_CHARGE_BIT = int(os.getenv("REAL_ELOCK_CHARGE_BIT", "4"))  # observed: set only while the charging cable was connected
# Permanent storage (SQLite file backend/data/hauloop_iot.db). Simulator data is not stored unless this is 1.
STORE_SIMULATOR_DATA = os.getenv("STORE_SIMULATOR_DATA", "0") == "1"
PORT_CAPTURE = int(os.getenv("PORT_CAPTURE", "5050"))          # raw capture for real-device integration (any protocol)

# Simulator: set RUN_SIMULATOR=1 to enable mock device simulator
RUN_SIMULATOR = os.getenv("RUN_SIMULATOR", "0") == "1"
SIM_TARGET_HOST = os.getenv("SIM_TARGET_HOST", "127.0.0.1")
SIM_INTERVAL_SEC = float(os.getenv("SIM_INTERVAL_SEC", "5"))

# MongoDB (optional). Empty = in-memory store only.
MONGO_URL = os.getenv("MONGO_URL", "")
MONGO_DB = os.getenv("MONGO_DB", "hauloop_iot")

# Production bridge (forward normalized data to existing MQTT production). OFF by default.
BRIDGE_ENABLED = os.getenv("BRIDGE_ENABLED", "0") == "1"
BRIDGE_MQTT_HOST = os.getenv("BRIDGE_MQTT_HOST", "localhost")
BRIDGE_MQTT_PORT = int(os.getenv("BRIDGE_MQTT_PORT", "1883"))
BRIDGE_MQTT_USER = os.getenv("BRIDGE_MQTT_USER", "")
BRIDGE_MQTT_PASS = os.getenv("BRIDGE_MQTT_PASS", "")
BRIDGE_TOPIC_TEMPLATE = os.getenv("BRIDGE_TOPIC_TEMPLATE", "hauloop/{vehicle_id}/{device_type}")
BRIDGE_ALLOW_SIMULATOR = os.getenv("BRIDGE_ALLOW_SIMULATOR", "0") == "1"
BRIDGE_VEHICLE_ALLOWLIST = [v for v in os.getenv("BRIDGE_VEHICLE_ALLOWLIST", "").split(",") if v]

# Alert thresholds
OVERSPEED_KMH = float(os.getenv("OVERSPEED_KMH", "80"))
TPMS_LOW_PSI = float(os.getenv("TPMS_LOW_PSI", "100"))
TPMS_HIGH_TEMP_C = float(os.getenv("TPMS_HIGH_TEMP_C", "70"))
FUEL_THEFT_LITERS = float(os.getenv("FUEL_THEFT_LITERS", "8"))
DEVICE_OFFLINE_SEC = int(os.getenv("DEVICE_OFFLINE_SEC", "120"))
COOLANT_HIGH_C = float(os.getenv("COOLANT_HIGH_C", "100"))

COMPANY = os.getenv("COMPANY", "Demo Company")

# Teltonika SMS login/password set in the tracker (Configurator -> SMS/Call settings). Used only to build SMS command text.
TELTONIKA_SMS_LOGIN = os.getenv("TELTONIKA_SMS_LOGIN", "Flexi")
TELTONIKA_SMS_PASSWORD = os.getenv("TELTONIKA_SMS_PASSWORD", "2k25")
# Real tracker reached only by SMS (no TCP server yet): stays "online" this long after its last reply
REAL_SMS_ONLINE_SEC = int(os.getenv("REAL_SMS_ONLINE_SEC", "1800"))
# Address the trackers use to reach THIS server (filled in the "Point second server" command)
PUBLIC_HOST = os.getenv("PUBLIC_HOST", "")
PUBLIC_TCP_PORT = int(os.getenv("PUBLIC_TCP_PORT", str(PORT_TELTONIKA)))
