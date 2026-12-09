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
        "vehicle_number": "TN09BY7788", "company": "Demo Company", "route": "CHN-VLR", "driver": ("DRV-002", "Senthil R", "+91 98840 22334"),
        "gps": {"model": "FMC125", "imei": "868618083943613", "codec": "8"},
        "fuel": {"brand": "Italon", "model": "Italon Proton", "serial": "IT-FL-0002", "tank_l": 300, "via": "gateway"},
        "tpms": {"receiver_id": "TP0002", "tyres": ["FL", "FR", "RL", "RR"]},
        "dashcam": {"model": "Jimi JC400", "imei": "862798050001002", "phone": "013800000002"},
    },
    {
        "vehicle_number": "TN05AB4567", "company": "Demo Company", "route": "CBE-TUP", "driver": ("DRV-003", "Karthik M", "+91 98422 55110"),
        "gps": {"model": "FMC650", "imei": "868618084455661", "codec": "8"},
        "fuel": {"brand": "Italon", "model": "Italon Proton", "serial": "IT-FL-0003", "tank_l": 350, "via": "gateway"},
        "tpms": {"receiver_id": "TP0003", "tyres": ["FL", "FR", "RL", "RR"]},
        "elock": {"model": "T-98", "id": "675080194567"},
        "dashcam": {"model": "Jimi JC400", "imei": "862798050004567", "phone": "013800004567"},
    },
    {
        "vehicle_number": "TN01SG7859", "company": "RRD Logistics", "route": "CHN-VLR", "driver": ("DRV-004", "Prakash V", "+91 98401 77859"),
        "gps": {"model": "FMC125", "imei": "868618087788992", "codec": "8"},
        "fuel": {"brand": "Italon", "model": "Italon Proton", "serial": "IT-FL-0004", "tank_l": 400, "via": "gateway"},
        "tpms": {"receiver_id": "TP0004", "tyres": ["FL", "FR", "RL", "RR"]},
        "elock": {"model": "T-98", "id": "675080197859"},
        "dashcam": {"model": "Jimi JC400", "imei": "862798050007859", "phone": "013800007859"},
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
