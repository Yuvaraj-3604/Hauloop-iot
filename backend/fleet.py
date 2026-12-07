"""Device master + device->vehicle mapping (seed data).

In production this comes from the device_master and device_vehicle_mapping
collections. Each vehicle lists the devices fitted to it.
"""

# Road-ish waypoints (lat, lng) for each simulated route
ROUTES = {
    "CBE-TUP": [(11.0168, 76.9558), (11.0300, 77.0200), (11.0450, 77.0900), (11.0700, 77.1700), (11.1000, 77.2600), (11.1085, 77.3411)],
    "CHN-VLR": [(13.0827, 80.2707), (13.0700, 80.1500), (13.0300, 79.9500), (12.9800, 79.7000), (12.9400, 79.3500), (12.9165, 79.1325)],
    "BLR-HSR": [(12.9716, 77.5946), (12.9300, 77.6500), (12.8700, 77.7000), (12.8000, 77.7600), (12.7400, 77.8100), (12.7409, 77.8253)],
    "MDU-TRY": [(9.9252, 78.1198), (10.0500, 78.2000), (10.2500, 78.3500), (10.4500, 78.5500), (10.6500, 78.6600), (10.7905, 78.7047)],
    "SLM-ERD": [(11.6643, 78.1460), (11.6000, 78.0000), (11.5000, 77.8500), (11.4100, 77.7500), (11.3410, 77.7172)],
    "CHN-PDY": [(13.0827, 80.2707), (12.9000, 80.2270), (12.6200, 80.1900), (12.2000, 79.9500), (11.9416, 79.8083)],
    "BLR-MYS": [(12.9716, 77.5946), (12.8600, 77.4300), (12.7200, 77.2800), (12.5200, 76.9000), (12.2958, 76.6394)],
    "CBE-PKD": [(11.0168, 76.9558), (10.9500, 76.8500), (10.8700, 76.7400), (10.7867, 76.6548)],
    "MDU-TUT": [(9.9252, 78.1198), (9.6500, 78.0500), (9.3500, 78.0000), (9.0500, 78.0800), (8.7642, 78.1348)],
    "TRY-TNJ": [(10.7905, 78.7047), (10.7800, 78.8500), (10.7700, 79.0000), (10.7870, 79.1378)],
    "CHN-NLR": [(13.0827, 80.2707), (13.3000, 80.2000), (13.6000, 80.0500), (14.0000, 79.9800), (14.4426, 79.9865)],
    "HYD-KRN": [(17.3850, 78.4867), (17.2000, 78.3500), (16.9000, 78.2000), (16.5000, 78.1000), (16.1000, 78.0500), (15.8281, 78.0373)],
}

VEHICLES = [
    {
        "vehicle_number": "TN38AX4521", "route": "CBE-TUP", "driver": ("DRV-001", "Murugan K", "+91 98430 11223"),
        "gps": {"model": "FMC650", "imei": "352093081234501", "codec": "8E"},
        "fuel": {"brand": "Italon", "model": "Italon Proton", "serial": "IT-FL-0001", "tank_l": 400, "via": "teltonika", "dual_tank": True, "reefer_tank_l": 120},
        "tpms": {"receiver_id": "TP0001", "tyres": ["FL", "FR", "RL1", "RR1", "RL2", "RR2"]},
        "dallas": {"rom": "28FF4C1A6216039E"},
        "can": {"device_id": "357544370000101"},
        "dashcam": {"model": "Jimi JC400", "imei": "862798050001001", "phone": "013800000001"},
        # no e-lock: the real T98E lock is on REAL_ELOCK_VEHICLE (TN09BY7788)
    },
    {
        "vehicle_number": "TN09BY7788", "route": "CHN-VLR", "driver": ("DRV-002", "Senthil R", "+91 98840 22334"),
        "gps": {"model": "FMC125", "imei": "352093081234502", "codec": "8"},
        "fuel": {"brand": "Italon", "model": "Italon Proton", "serial": "IT-FL-0002", "tank_l": 300, "via": "gateway"},
        "tpms": {"receiver_id": "TP0002", "tyres": ["FL", "FR", "RL", "RR"]},
        "dashcam": {"model": "Jimi JC400", "imei": "862798050001002", "phone": "013800000002"},
    },
    {
        "vehicle_number": "KA01MN3344", "route": "BLR-HSR", "driver": ("DRV-003", "Ravi Kumar", "+91 99000 33445"),
        "gps": {"model": "FMC920", "imei": "352093081234503", "codec": "8"},
        "dallas": {"rom": "28FF7D2B1116044A"},
        "elock": {"model": "T-98", "id": "868120300000103"},
    },
    {
        "vehicle_number": "TN58CZ1209", "route": "MDU-TRY", "driver": ("DRV-004", "Pandian S", "+91 94430 44556"),
        "gps": {"model": "FMC650", "imei": "352093081234504", "codec": "8E"},
        "fuel": {"brand": "Italon", "model": "Italon Proton", "serial": "IT-FL-0004", "tank_l": 350, "via": "teltonika"},
        "tpms": {"receiver_id": "TP0004", "tyres": ["FL", "FR", "RL1", "RR1", "RL2", "RR2"]},
        "can": {"device_id": "357544370000104"},
        "elock": {"model": "T-98", "id": "868120300000104"},
    },
    {
        "vehicle_number": "TN30DE5566", "route": "SLM-ERD", "driver": ("DRV-005", "Karthik V", "+91 90030 55667"),
        "gps": {"model": "FMC125", "imei": "352093081234505", "codec": "8"},
        "dashcam": {"model": "Jimi JC400", "imei": "862798050001005", "phone": "013800000005"},
    },
    {
        "vehicle_number": "TS08FG9012", "route": "HYD-KRN", "driver": ("DRV-006", "Srinivas Rao", "+91 98480 66778"),
        "gps": {"model": "FMC920", "imei": "352093081234506", "codec": "8"},
        "fuel": {"brand": "Italon", "model": "Italon Proton", "serial": "IT-FL-0006", "tank_l": 250, "via": "teltonika"},
        "dallas": {"rom": "28FF11AA3316055B"},
    },
    {
        "vehicle_number": "TN37EF2210", "route": "CBE-PKD", "driver": ("DRV-007", "Arun Prakash", "+91 97890 77889"),
        "gps": {"model": "FMC650", "imei": "352093081234507", "codec": "8E"},
        "fuel": {"brand": "Italon", "model": "Italon Proton", "serial": "IT-FL-0007", "tank_l": 300, "via": "teltonika"},
        "tpms": {"receiver_id": "TP0007", "tyres": ["FL", "FR", "RL1", "RR1", "RL2", "RR2"]},
        "dashcam": {"model": "Jimi JC400", "imei": "862798050001007", "phone": "013800000007"},
        "elock": {"model": "T-98", "id": "868120300000107"},
        "can": {"device_id": "357544370000107"},
    },
    {
        "vehicle_number": "TN22GH6634", "route": "CHN-PDY", "driver": ("DRV-008", "Vignesh M", "+91 98400 88990"),
        "gps": {"model": "FMC125", "imei": "352093081234508", "codec": "8"},
        "dallas": {"rom": "28FF22BB4416066C"},
        "dashcam": {"model": "Jimi JC400", "imei": "862798050001008", "phone": "013800000008"},
    },
    {
        "vehicle_number": "KA05JK8812", "route": "BLR-MYS", "driver": ("DRV-009", "Manjunath H", "+91 99860 99001"),
        "gps": {"model": "FMC920", "imei": "352093081234509", "codec": "8"},
        "fuel": {"brand": "Italon", "model": "Italon Proton", "serial": "IT-FL-0009", "tank_l": 200, "via": "teltonika"},
        "elock": {"model": "T-98", "id": "868120300000109"},
    },
    {
        "vehicle_number": "TN69LM4407", "route": "MDU-TUT", "driver": ("DRV-010", "Selvam P", "+91 94860 10112"),
        "gps": {"model": "FMC650", "imei": "352093081234510", "codec": "8E"},
        "fuel": {"brand": "Italon", "model": "Italon Proton", "serial": "IT-FL-0010", "tank_l": 400, "via": "teltonika"},
        "tpms": {"receiver_id": "TP0010", "tyres": ["FL", "FR", "RL1", "RR1", "RL2", "RR2"]},
        "can": {"device_id": "357544370000110"},
    },
    {
        "vehicle_number": "TN45NP3390", "route": "TRY-TNJ", "driver": ("DRV-011", "Rajesh Kannan", "+91 90950 11223"),
        "gps": {"model": "FMC125", "imei": "352093081234511", "codec": "8"},
        "tpms": {"receiver_id": "TP0011", "tyres": ["FL", "FR", "RL", "RR"]},
    },
    {
        "vehicle_number": "AP26QR5521", "route": "CHN-NLR", "driver": ("DRV-012", "Venkata Reddy", "+91 98490 12334"),
        "gps": {"model": "FMC650", "imei": "352093081234512", "codec": "8E"},
        "fuel": {"brand": "Italon", "model": "Italon Proton", "serial": "IT-FL-0012", "tank_l": 350, "via": "teltonika", "dual_tank": True, "reefer_tank_l": 100},
        "dallas": {"rom": "28FF33CC5516077D"},
        "dashcam": {"model": "Jimi JC400", "imei": "862798050001012", "phone": "013800000012"},
        "elock": {"model": "T-98", "id": "868120300000112"},
        "can": {"device_id": "357544370000112"},
    },
]


# Vehicles parked at the workshop: the simulator keeps them stopped (ignition off) and the
# dashboards show them as In service / Breakdown.
WORKSHOP = {"TN45NP3390": "In service", "KA05JK8812": "In service", "TN30DE5566": "Breakdown"}
# Fixed roles so every page shows the same counts (Fleet Command, FMS, TMS, Transport).
# idle = engine on, not moving · parked = engine off at the yard (Available). Everything else is always on trip.
PARKED = {"TN58CZ1209": "idle", "TN22GH6634": "idle", "TN37EF2210": "parked"}
# Reefer trailers tracked as assets (coupled to a vehicle; shown in Fleet Command → Assets).
TRAILERS = [("TRL-RF-001", "TN38AX4521"), ("TRL-RF-002", "TN09BY7788"), ("TRL-RF-003", "TN69LM4407"), ("TRL-FB-004", "TN30DE5566")]


def device_master_rows():
    """Flatten VEHICLES into device_master documents (story 4489 fields)."""
    rows = []
    for v in VEHICLES:
        vn = v["vehicle_number"]
        g = v["gps"]
        rows.append({"device_category": "GPS Tracker", "brand": "Teltonika", "model": g["model"], "imei": g["imei"],
                     "protocol": f"Teltonika Codec {g['codec']} / TCP", "firmware": "03.28.07", "connectivity": "4G SIM, APN airtelgprs.com",
                     "status": "Active", "vehicle": vn})
        if v.get("fuel"):
            f = v["fuel"]
            rows.append({"device_category": "Fuel Sensor", "brand": f["brand"], "model": f["model"], "imei": f["serial"],
                         "protocol": "Italon LLS / RS485" + (" via FMC IO" if f["via"] == "teltonika" else " via TCP gateway"),
                         "firmware": "2.1", "connectivity": "RS485", "status": "Active", "vehicle": vn})
        if v.get("tpms"):
            rows.append({"device_category": "TPMS", "brand": "Generic", "model": "TPMS RF 433", "imei": v["tpms"]["receiver_id"],
                         "protocol": "TPMS RF -> TCP gateway", "firmware": "1.0", "connectivity": "433 MHz RF", "status": "Active", "vehicle": vn})
        if v.get("dallas"):
            rows.append({"device_category": "Temperature Sensor", "brand": "Maxim", "model": "Dallas DS18B20", "imei": v["dallas"]["rom"],
                         "protocol": "1-Wire via FMC IO 72", "firmware": "-", "connectivity": "1-Wire", "status": "Active", "vehicle": vn})
        if v.get("can"):
            rows.append({"device_category": "CAN Adapter", "brand": "Generic", "model": "J1939 CAN Gateway", "imei": v["can"]["device_id"],
                         "protocol": "SAE J1939 / TCP", "firmware": "1.4", "connectivity": "CAN 250 kbps", "status": "Active", "vehicle": vn})
        if v.get("dashcam"):
            d = v["dashcam"]
            rows.append({"device_category": "Dashcam", "brand": "Jimi IoT", "model": d["model"], "imei": d["imei"],
                         "protocol": "JT/T 808", "firmware": "JC400_V2.3", "connectivity": "4G SIM", "status": "Active", "vehicle": vn})
        if v.get("elock"):
            e = v["elock"]
            rows.append({"device_category": "E-Lock", "brand": "T-98", "model": e["model"], "imei": e["id"],
                         "protocol": "T-98 ASCII / TCP", "firmware": "1.2", "connectivity": "4G SIM", "status": "Active", "vehicle": vn})
    return rows


def lookup():
    """identifier -> (vehicle_number, device_type)  -- used for device authentication."""
    m = {}
    for v in VEHICLES:
        vn = v["vehicle_number"]
        m[v["gps"]["imei"]] = (vn, "gps")
        if v.get("fuel"): m[v["fuel"]["serial"]] = (vn, "fuel")
        if v.get("tpms"): m[v["tpms"]["receiver_id"]] = (vn, "tpms")
        if v.get("can"): m[v["can"]["device_id"]] = (vn, "can")
        if v.get("dashcam"):
            m[v["dashcam"]["phone"]] = (vn, "dashcam")
            m[v["dashcam"]["imei"]] = (vn, "dashcam")
        if v.get("elock"): m[v["elock"]["id"]] = (vn, "elock")
    return m


def get_vehicle(vn):
    for v in VEHICLES:
        if v["vehicle_number"] == vn:
            return v
    return None


# ---- real device override: the live T98E lock takes the place of this vehicle's mock e-lock
def _apply_real_elock():
    import config
    vn = config.REAL_ELOCK_VEHICLE
    for v in VEHICLES:
        if vn and v["vehicle_number"] == vn:
            v["elock"] = {"model": "T98E (live · BLE)", "id": config.REAL_ELOCK_ID, "real": True}


_apply_real_elock()
