"""Builds docs/Hauloop-IoT-Backend-Handover.pdf  (python docs/build_handover_pdf.py)"""
import os
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (KeepTogether, PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Hauloop-IoT-Backend-Handover.pdf")
RED = colors.HexColor("#C8102E"); INK = colors.HexColor("#0F172A"); MUTED = colors.HexColor("#475569")
LINE = colors.HexColor("#CBD5E1"); HEAD = colors.HexColor("#F1F5F9")

ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=15, textColor=INK, spaceBefore=10, spaceAfter=6)
H2 = ParagraphStyle("H2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=12, textColor=RED, spaceBefore=8, spaceAfter=4)
P = ParagraphStyle("P", parent=ss["BodyText"], fontName="Helvetica", fontSize=10.5, leading=14.5, textColor=INK, alignment=TA_LEFT, spaceAfter=5)
S = ParagraphStyle("S", parent=P, fontSize=9.5, leading=12.5, textColor=MUTED)
B = ParagraphStyle("B", parent=P, leftIndent=12, bulletIndent=2, spaceAfter=2)
CELL = ParagraphStyle("CELL", parent=P, fontSize=9, leading=11.5, spaceAfter=0)
CELLB = ParagraphStyle("CELLB", parent=CELL, fontName="Helvetica-Bold")
CODE = ParagraphStyle("CODE", fontName="Courier", fontSize=8.6, leading=11, textColor=INK, backColor=colors.HexColor("#F8FAFC"),
                      borderColor=LINE, borderWidth=0.5, borderPadding=5, spaceBefore=3, spaceAfter=7)


def bullets(items):
    return [Paragraph(t, B, bulletText="•") for t in items]


def table(rows, widths, header=True):
    data = [[Paragraph(str(c), CELLB if (header and i == 0) else CELL) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1 if header else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.4, LINE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if header:
        st.append(("BACKGROUND", (0, 0), (-1, 0), HEAD))
    t.setStyle(TableStyle(st))
    return t


def code(text):
    return Preformatted(text.strip("\n"), CODE)


def footer(c, d):
    c.saveState()
    c.setFont("Helvetica", 8); c.setFillColor(MUTED)
    c.drawString(18 * mm, 10 * mm, "Hauloop IoT — Backend handover (mock build)")
    c.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {d.page}")
    c.setStrokeColor(RED); c.setLineWidth(1.2); c.line(18 * mm, A4[1] - 12 * mm, A4[0] - 18 * mm, A4[1] - 12 * mm)
    c.restoreState()


st = []
st += [Spacer(1, 20 * mm),
       Paragraph("HAULOOP IoT", ParagraphStyle("k", parent=P, fontName="Helvetica-Bold", fontSize=11, textColor=RED)),
       Paragraph("TCP Device Platform — Backend Handover", ParagraphStyle("t", parent=H1, fontSize=22, leading=27)),
       Paragraph("What was built, how the code is organised, how data flows and is stored, and what the backend team "
                 "needs to do next. Includes the live integration of the real T98E e-lock.", P),
       Spacer(1, 4 * mm),
       table([["Item", "Value"],
              ["Project folder", "hauloop-iot/ (backend = Python 3.10+ / FastAPI, frontend = Vue 3 + PrimeVue)"],
              ["Date", "01 December 2026"],
              ["Status", "Mock platform complete (12 vehicles, all device types simulated with real protocol frames). "
                         "Real T98E e-lock integrated (Bluetooth status + SMS GPS). Production MQTT bridge built, OFF by default."],
              ["Rules followed", "No production API or production data is used. Mock company / IMEIs / names only. "
                                 "Production screens kept as-is (small marked additions listed in section 9)."]], [38, 132]),
       PageBreak()]

st += [Paragraph("1. Summary", H1),
       Paragraph("Production runs on MQTT. This project rebuilds the device side on <b>plain TCP</b> so every device can be "
                 "tested end-to-end locally: devices (or the simulator) open a TCP socket, the backend decodes the vendor "
                 "protocol, keeps live state, raises alerts, saves data, and serves the same Frappe-style API the production "
                 "Vue screens already call (<font name='Courier'>/api/method/&lt;name&gt;</font>), so the production UI runs unchanged.", P),
       *bullets(["<b>Mock:</b> Teltonika FMC650/125/920 GPS, Italon fuel (LLS), Dallas DS18B20, TPMS, CAN J1939, Jimi JC400 dashcam (JT/T 808), "
                 "T-98 e-lock — simulator sends real-format frames over TCP for 12 vehicles.",
                 "<b>Real:</b> T98E (Shenzhen HHD 'G-Lock') e-lock ID 675080192168 on vehicle TN38AX4521: open / close / seal / battery / "
                 "charging / tamper live over Bluetooth, the lock's own GPS over SMS, alarms with pop-up + sound + Windows notification, "
                 "event history with time and location.",
                 "<b>Storage:</b> everything from real devices, device changes made in the app, alerts and lock events are saved in "
                 "<font name='Courier'>backend/data/hauloop_iot.db</font> (SQLite) and survive restarts.",
                 "<b>Bridge:</b> <font name='Courier'>bridge/mqtt_bridge.py</font> can forward decoded data to the production MQTT broker "
                 "(OFF by default, allow-list per vehicle)."])]

st += [Paragraph("2. Architecture", H1),
       table([["Source", "Arrives at", "Decoded by", "Then"],
              ["Teltonika GPS (+ Italon / Dallas IO)", "TCP 5027", "devices/teltonika_gps/protocol.py", "state.ingest()"],
              ["Italon LLS gateway", "TCP 5030", "devices/italon_fuel/protocol.py", "state.ingest()"],
              ["TPMS receiver", "TCP 5031", "devices/tpms/protocol.py", "state.ingest()"],
              ["CAN J1939 adapter", "TCP 5032", "devices/can_j1939/protocol.py", "state.ingest()"],
              ["Jimi dashcam", "TCP 6808", "devices/jimi_dashcam/protocol.py", "state.ingest()"],
              ["T-98 mock e-lock (simulator)", "TCP 5041", "devices/elock_t98e/mock_protocol.py", "state.ingest()"],
              ["Any new real device", "TCP 5050", "devices/generic_capture/capture.py", "Device Capture page + DB"],
              ["T98E lock — Bluetooth", "ble_live.py → POST /iot/real/elock", "devices/elock_t98e/live.py", "state.ingest() + alarms"],
              ["T98E lock — SMS GPS", "POST /iot/sms/incoming", "devices/elock_t98e/sms.py", "location + state.ingest()"]], [44, 42, 56, 28]),
       Spacer(1, 2 * mm),
       Paragraph("From <font name='Courier'>state.ingest()</font> the data goes to: live state (read by the FastAPI endpoints the Vue screens call) → "
                 "alert engine → SQLite storage → MongoDB (optional) → production MQTT bridge (OFF). The TCP servers live in "
                 "<font name='Courier'>ingest/server.py</font> (one asyncio server per port: authenticate by IMEI, log raw, decode, ACK).", P),
       Paragraph("One entry point for every decoded record: <font name='Courier'>state.ingest(vehicle, device_type, data, ts, source)</font>. "
                 "Adding a device = write a decoder + call ingest().", P)]

st += [Paragraph("3. Folder map", H1),
       table([["Path", "What it is"],
              ["start-all.bat, start-backend.bat, start-frontend.bat", "run everything (Windows)"],
              ["elock-live.bat, open-capture-port.bat", "real lock Bluetooth status; firewall (once, as admin)"],
              ["docs/", "this PDF + build_handover_pdf.py"],
              ["backend/main.py", "starts FastAPI + all TCP servers + simulator + offline watchdog + SMS poller"],
              ["backend/config.py", "ports, thresholds, MONGO_URL, BRIDGE_*, real e-lock settings, STORE_SIMULATOR_DATA"],
              ["backend/fleet.py", "12 mock vehicles + device IDs, workshop / parked roles, trailers"],
              ["backend/api/app.py", "Frappe-style /api/method/* for FleetOperations.vue, /iot/* helpers, storage API"],
              ["backend/api/fleeta.py", "Device Dashboard + Onboarding API (/iot/fleeta/*), companies"],
              ["backend/api/dashboards.py", "dummy HRMS / Transport / Compliance / FMS / TMS / WMS / Fuel dashboards"],
              ["backend/api/auth.py + users.json", "mock login"],
              ["backend/devices/&lt;device&gt;/", "ONE FOLDER PER DEVICE: protocol / logic code + README.md + .bat tools"],
              ["backend/devices/elock_t98e/", "REAL lock: live.py, sms.py, ble_live.py, ble_bridge.py, ble_probe.py, mock_protocol.py"],
              ["backend/devices/generic_capture/", "port 5050 capture, api.py, test_capture.py, serial_sniff.py"],
              ["backend/ingest/server.py", "TCP servers (one per port)"],
              ["backend/store/", "state.py (live data), db.py (SQLite storage), geo.py (addresses)"],
              ["backend/alerts/engine.py", "alert rules (overspeed, fuel theft, temperature, TPMS, engine, e-lock, offline)"],
              ["backend/simulator/sim.py", "12 vehicles sending real-format frames over TCP"],
              ["backend/bridge/mqtt_bridge.py", "production MQTT forwarder (OFF by default)"],
              ["backend/data/", "hauloop_iot.db, companies.json, real_elock_location.json, sms_gateway.json (git-ignored)"],
              ["frontend/src/views/", "FleetOperations / DeviceDashboard / DeviceOnboarding (production), DeviceCapture, Login, Companies, dash/*"],
              ["frontend/src/components/", "LiveAlarms.vue, ElockAnim.vue, DetailModal.vue, SettingsModal.vue, ..."],
              ["frontend/src/core, src/domains", "small stand-ins for production imports (apiClient, auth store, ...)"]], [62, 108]),
       PageBreak()]

st += [Paragraph("4. How to run", H1),
       Paragraph("<b>Windows (double-click):</b>", P),
       table([["File", "When", "What it does"],
              ["start-all.bat", "every time", "Opens backend + frontend windows and the browser (http://localhost:5173, login jones / 12345678)"],
              ["elock-live.bat", "laptop near the real lock", "Reads the lock's Bluetooth broadcast and sends status to the backend"],
              ["open-capture-port.bat", "once, as Administrator", "Windows Firewall: TCP 5050 (devices) and 8000 on the LAN (phone SMS forwarding)"],
              ["backend/devices/elock_t98e/run-*.bat", "debug", "Bluetooth watch / bridge / probe tools"],
              ["backend/devices/generic_capture/run-*.bat", "debug", "Fake device packets to 5050, USB serial monitor"]], [52, 33, 85]),
       Spacer(1, 3 * mm),
       Paragraph("<b>Any OS (two terminals):</b>", P),
       code("""
# terminal 1 - backend  (API http://localhost:8000, Swagger /docs)
cd backend
python -m venv .venv
.venv\\Scripts\\activate          (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
python main.py

# terminal 2 - frontend (UI http://localhost:5173)
cd frontend
npm install
npm run dev
"""),
       Paragraph("Useful env vars: <font name='Courier'>RUN_SIMULATOR=0</font> (real devices only), <font name='Courier'>MONGO_URL</font>, "
                 "<font name='Courier'>BRIDGE_ENABLED=1</font>, <font name='Courier'>STORE_SIMULATOR_DATA=1</font>, "
                 "<font name='Courier'>REAL_ELOCK_VEHICLE</font> / <font name='Courier'>REAL_ELOCK_ID</font> / <font name='Courier'>REAL_ELOCK_MAC</font>.", S)]

st += [Paragraph("5. Devices", H1),
       table([["Device", "Folder", "Connection", "Status"],
              ["Teltonika FMC650 / FMC125 / FMC920", "teltonika_gps", "TCP 5027, Codec 8 / 8E, IMEI handshake", "mock (real format)"],
              ["Italon fuel sensor (LLS)", "italon_fuel", "Teltonika IO 201-204, or RS485→TCP 5030", "mock"],
              ["Dallas DS18B20", "dallas_temp", "Teltonika 1-Wire IO 72 / 76", "mock"],
              ["TPMS", "tpms", "RF receiver → TCP 5031 (placeholder frame)", "mock"],
              ["CAN adapter J1939", "can_j1939", "TCP 5032 text lines (PGN decode)", "mock"],
              ["Jimi JC400 dashcam", "jimi_dashcam", "TCP 6808 JT/T 808 (+ DSM alarms)", "mock"],
              ["T98E / HHD G-Lock", "elock_t98e", "Bluetooth broadcast + SMS GPS (4G TCP later)", "REAL"],
              ["Any new device", "generic_capture", "TCP 5050 auto-detect JT808 / GT06 / text, USB serial, BLE", "tool"]], [46, 28, 70, 26]),
       Paragraph("To connect a real Teltonika / dashcam etc.: add its IMEI on Device Onboarding (or fleet.py), set the device's server "
                 "to <font name='Courier'>&lt;server ip&gt;:&lt;port&gt;</font>, run with <font name='Courier'>RUN_SIMULATOR=0</font>. "
                 "Raw packets: <font name='Courier'>GET /iot/vehicles/&lt;vehicle&gt;/raw</font>.", P),
       PageBreak()]

st += [Paragraph("6. Real T98E e-lock integration", H1),
       table([["Field", "Value"],
              ["Maker / model", "Shenzhen HHD Technology 'G-Lock' (T98E), 4G + GPS/BDS + BLE + RFID"],
              ["Lock ID / modem IMEI", "675080192168 / 864675080192168"],
              ["Bluetooth", "MAC E4:3F:D4:1A:83:00, Nordic chip (company 0x0059), Nordic UART service 6e400001-…"],
              ["SIM / server (from HL…:INFO)", "APN cmiot; currently reporting to 13.206.141.0:3809, interval 60 s"],
              ["Vehicle in the app", "TN38AX4521 (config.REAL_ELOCK_VEHICLE); its mock lock is off; the truck is drawn at the lock's location"]], [45, 125]),
       Paragraph("6.1 Status over Bluetooth (no connection, ~200 ms broadcast)", H2),
       Paragraph("Manufacturer data is a list of <i>length, type, value</i> items. Found by testing on 01-Dec-2026:", P),
       table([["Item", "Example", "Meaning"],
              ["03 01 &lt;2 bytes&gt;", "01 74 = 372", "battery voltage x100 (3.72 V). Values outside 250-450 = an event code (seen: 0x0E10)"],
              ["02 03 &lt;1 byte&gt;", "0x17", "status byte: <b>bit0 shackle closed, bit1 sealed, bit4 charging</b>, bit2 unknown. Any other bit → tamper alarm"],
              ["07 04 &lt;6 bytes&gt;", "E4 3F D4 1A 83 00", "lock MAC"]], [30, 32, 108]),
       Paragraph("Observed: 0x05 closed / not sealed · 0x17 closed + sealed + charging · 0x10 / 0x14 open. "
                 "Bit positions are config values (REAL_ELOCK_LOCK_BIT=0, SEAL_BIT=1, CHARGE_BIT=4). "
                 "While a phone/laptop is <i>connected</i> the lock stops broadcasting, so ble_live.py only listens. "
                 "Text commands over the Nordic UART get no reply (probe result).", S),
       Paragraph("6.2 Lock GPS over SMS", H2),
       Paragraph("From the whitelisted phone send <font name='Courier'>HL&lt;password&gt;:GPS</font>. Reply example:", P),
       code("""
HL:GPS,675080192168,12-01 16:48:13,0Km/h,Baytery:98%,Seal,Normal,
GPS:Invalid,http://maps.google.com/?q=10.823878,78.686487
"""),
       Paragraph("sms.py parses it (id, time, speed, battery %, seal, status, GPS valid, lat/lng) and moves the lock + truck there. "
                 "GPS:Invalid = no satellite fix (last / cell position). The reply reaches the backend by paste (Device Capture page) or "
                 "automatically: Android phone with an SMS-forwarding app → <font name='Courier'>POST /iot/sms/incoming</font>; sending "
                 "can be automated with 'SMS Gateway for Android' (Local Server) → <font name='Courier'>/iot/sms/config</font>, "
                 "<font name='Courier'>/iot/sms/request-location</font>, every N minutes.", P),
       Paragraph("6.3 SMS commands (from the vendor manual)", H2),
       table([["Purpose", "SMS", "Note"],
              ["Read settings", "HL&lt;pwd&gt;:INFO", "safe"],
              ["Location", "HL&lt;pwd&gt;:GPS", "safe — used by the app"],
              ["Point 4G to a server", "HL&lt;pwd&gt;:IP,&lt;ip&gt;,&lt;port&gt;,675080192168,0030", "needs a PUBLIC server (section 11)"],
              ["Back to current server", "HL&lt;pwd&gt;:IP,13.206.141.0,3809,675080192168,0060", "restore"],
              ["APN", "HL&lt;pwd&gt;:APN,&lt;apn&gt;,&lt;user&gt;,&lt;pass&gt;", ""],
              ["Do NOT send", "DEFAULT*HHD  /  HL&lt;pwd&gt;:KEY,…", "factory reset / password change"]], [36, 82, 52]),
       Paragraph("The SMS password is not written in the code or this document. It is entered on the Device Capture page and kept only "
                 "in backend/data/sms_gateway.json.", S),
       Paragraph("6.4 What the user sees", H2),
       *bullets(["Fleet Command → TN38AX4521 → lock tab: animated lock (opens / closes), battery, seal, shackle, alarm, exact address; refreshes every 5 s.",
                 "Event History: open / close / sealed / unsealed with time (seconds) and location (address + coordinates, link to Google Maps).",
                 "Pop-up on every page for 3 s + short siren (sound on/off button) + Windows notification: opened (red), closed / sealed (green), unsealed (amber), tamper (red).",
                 "Location priority: lock SMS GPS → set by hand / browser → laptop Windows location (only if accuracy ≤ 300 m). Address from OpenStreetMap (internet), offline fallback."]),
       PageBreak()]

st += [Paragraph("7. Storage (store/db.py)", H1),
       Paragraph("SQLite file <font name='Courier'>backend/data/hauloop_iot.db</font> (built into Python, nothing to install). "
                 "Two tables: <b>devices</b> (the full device list, rewritten after every create / edit / delete in the app and loaded at start) and "
                 "<b>records</b> (append-only; columns collection, ts, vehicle, device_id, source, doc JSON).", P),
       table([["collection", "written by", "content"],
              ["gps_data, fuel_sensor_data, elock_events, …", "state.ingest()", "every decoded message from REAL devices (simulator skipped unless STORE_SIMULATOR_DATA=1)"],
              ["alerts", "state.add_alert()", "every alert in the fleet feed"],
              ["elock_live_events", "elock_t98e/live.py", "open / close / seal / unseal with time + location (reloaded into Event History at start)"],
              ["elock_alarms", "elock_t98e/live.py", "pop-up alarms (opened, closed, sealed, tamper, event code)"],
              ["elock_locations", "elock_t98e/live.py", "every change of the lock location (source, accuracy, address)"],
              ["sms_log", "elock_t98e/sms.py", "SMS sent to / received from the lock (password masked)"],
              ["raw_packets", "generic_capture, ingest", "raw bytes from real devices"]], [48, 36, 86]),
       Paragraph("Read: <font name='Courier'>GET /iot/storage</font> (counts) and <font name='Courier'>GET /iot/storage/&lt;collection&gt;?vehicle=&amp;limit=</font>. "
                 "To move to MongoDB / PostgreSQL replace the four functions insert(), query(), save_devices(), load_devices() — nothing else "
                 "calls the database. (MongoDB mirroring of raw + normalized data already exists in state.py when MONGO_URL is set.)", P)]

st += [Paragraph("8. API reference (main endpoints)", H1),
       table([["Path", "Used by", "Purpose"],
              ["GET/POST /api/method/&lt;frappe method&gt;", "FleetOperations.vue", "vehicles, live telemetry, trips, e-lock status/events/alarms, camera, orders — same names as production"],
              ["/iot/fleeta/*", "Device Dashboard / Onboarding", "devices CRUD, assign, lifecycle, provision, health, shadow, history, bulk upload, companies"],
              ["/iot/dash/*", "dashboards", "hrms, transport, compliance, fms, tms, wms, fuel, detail drill-downs, notifications"],
              ["/iot/auth/*", "login / settings", "mock login, profile, change password (users.json)"],
              ["POST /iot/real/elock", "ble_live.py", "real lock status (battery V, status byte, laptop location)"],
              ["GET/POST /iot/real/location", "Device Capture", "lock location by hand / browser; {'source':'auto'} reset"],
              ["GET /iot/real/alarms?after=", "LiveAlarms.vue", "new alarms for pop-up / sound / notification"],
              ["/iot/sms/incoming · config · request-location · log", "SMS gateway / Device Capture", "lock GPS over SMS"],
              ["/iot/capture · /iot/capture/ble · /iot/capture/clear", "Device Capture", "raw packets of any real device"],
              ["/iot/storage · /iot/storage/&lt;collection&gt;", "backend team", "saved data"],
              ["/iot/vehicles/&lt;v&gt;/latest|history|raw|health · /iot/alerts · /ws/live", "debug / integrations", "live state, raw frames, device health, alert feed, websocket"],
              ["/bridge/status", "ops", "production MQTT bridge state"]], [62, 36, 72]),
       PageBreak()]

st += [Paragraph("9. Frontend changes vs production", H1),
       *bullets(["<b>FleetOperations.vue</b> (production): two marked additions, search <font name='Courier'>[mock build</font> — e-lock panel auto-refresh every 5 s "
                 "+ animated lock component; event time + location lines in both Event History lists. Everything else unchanged.",
                 "<b>DeviceDashboard.vue</b>: label 'AWS IoT Thing' → 'IMEI Number' (requested). <b>DeviceOnboarding.vue</b>: unchanged.",
                 "New: LiveAlarms.vue (alarms), ElockAnim.vue (lock animation + sound toggle), DeviceCapture.vue, Login.vue, Companies.vue, "
                 "ModulePage.vue (placeholder pages for sidebar items), dash/*.vue (7 dashboards), layout/AppLayout.vue (sidebar as production, "
                 "tabs with scroll / drag, user menu).",
                 "Production imports (@/core/api/apiClient, auth store, transportApiService, …) are small stand-ins under src/core and src/domains "
                 "that call this backend. Swap them back to the production modules when merging."])]

st += [Paragraph("10. Security notes", H1),
       *bullets(["Login is a MOCK (backend/users.json, plain passwords, in-memory sessions). Must be replaced by the real auth before any public deployment.",
                 "Lock SMS password and gateway credentials are kept only in backend/data/sms_gateway.json (git-ignored), masked in API responses and logs.",
                 "Port 8000 is opened only for private/domain networks (phone on office Wi-Fi). Do not expose 8000 / 5050 to the internet without auth + HTTPS.",
                 "Never send DEFAULT*HHD or KEY commands to the lock."])]

st += [Paragraph("11. Next steps for the backend team", H1),
       table([["#", "Task", "Detail"],
              ["1", "Public server", "Small Linux VM (Ubuntu 22.04/24.04, 2 vCPU / 2 GB), static public IP, open TCP 5050 (devices) + 443 (app). Run the backend there."],
              ["2", "Lock 4G direct", "SMS HL&lt;pwd&gt;:IP,&lt;VM ip&gt;,5050,675080192168,0030 → packets appear on Device Capture → write devices/elock_t98e/protocol.py "
                                      "from the captured frames → live GPS + status every 30 s without Bluetooth / SMS."],
              ["3", "Real auth", "Replace auth.py / users.json with the production user + role system."],
              ["4", "Database", "Point store/db.py (or MONGO_URL) to the production database; add retention for records."],
              ["5", "Production bridge", "Align bridge/mqtt_bridge.py to_production_payload() with production MQTT samples; enable per vehicle (BRIDGE_VEHICLE_ALLOWLIST)."],
              ["6", "Other real devices", "Teltonika / Jimi / CAN: connect to their ports with RUN_SIMULATOR=0. TPMS: replace the placeholder frame in devices/tpms/protocol.py."],
              ["7", "Mock data", "Remove / switch off the simulator and dummy dashboards when real data is enough (RUN_SIMULATOR=0, dashboards.py)."]], [8, 32, 130]),
       Spacer(1, 4 * mm),
       Paragraph("Each device folder has its own README.md with the same details as this document, close to the code.", S)]

SimpleDocTemplate(OUT, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=18 * mm, bottomMargin=18 * mm,
                  title="Hauloop IoT — Backend Handover", author="Hauloop IoT").build(st, onFirstPage=footer, onLaterPages=footer)
print(OUT)
