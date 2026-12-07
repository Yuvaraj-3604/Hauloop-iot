"""Alert & notification engine (story 4497).

Rules run on every normalized record. Thresholds live in config.py.
"""
import asyncio
import time

import config
import fleet
from store import state

_prev_fuel = {}   # vehicle -> (epoch, litres, speed)


def evaluate(vehicle, device_type, d, ts):
    lv = state.latest[vehicle]
    if device_type == "gps":
        spd = d.get("speed") or 0
        if spd > config.OVERSPEED_KMH:
            state.add_alert(vehicle, "overspeed", "OVERSPEED", "critical", ts, extra={"speed": spd})
        lit = d.get("fuel_level_liters")
        if lit is not None:
            prev = _prev_fuel.get(vehicle)
            if prev and time.time() - prev[0] < 600 and prev[1] - lit >= config.FUEL_THEFT_LITERS and spd < 3:
                state.add_alert(vehicle, "fuel_theft", "FUEL THEFT", "critical", ts,
                                extra={"drop_liters": round(prev[1] - lit, 1)})
            if prev and lit - prev[1] >= 20:
                state.add_alert(vehicle, "refuel", "REFUEL DETECTED", "info", ts, debounce_sec=600)
            _prev_fuel[vehicle] = (time.time(), lit, spd)
        t = d.get("dallas_temperature_c")
        if t is not None and fleet.get_vehicle(vehicle).get("dallas"):
            lo, hi = (-22, -15) if t < 0 or lv.get("reefer") else (2, 35)
            if t > hi or t < lo:
                state.add_alert(vehicle, "temperature_threshold", "TEMPERATURE THRESHOLD", "warning", ts, extra={"temp": t})
        ev = d.get("external_voltage")
        if ev is not None and ev < 9:
            state.add_alert(vehicle, "power_cut", "POWER CUT", "critical", ts)

    elif device_type == "tpms":
        for ty in d.get("tpms", []):
            if ty["pressure_psi"] < config.TPMS_LOW_PSI:
                state.add_alert(vehicle, f"tpms_low_{ty['position']}", f"TYRE PRESSURE LOW {ty['position']}", "warning", ts)
            if ty["temperature_c"] > config.TPMS_HIGH_TEMP_C:
                state.add_alert(vehicle, f"tpms_temp_{ty['position']}", f"TYRE TEMPERATURE HIGH {ty['position']}", "warning", ts)

    elif device_type == "can":
        if d.get("dtc"):
            state.add_alert(vehicle, "engine_fault", f"ENGINE FAULT SPN {d['dtc']['spn']} FMI {d['dtc']['fmi']}", "critical", ts, debounce_sec=900)
        if (d.get("coolant_temp") or 0) > config.COOLANT_HIGH_C:
            state.add_alert(vehicle, "engine_overheat", "ENGINE OVERHEAT", "critical", ts)

    elif device_type == "elock":
        if d.get("alarm_type"):
            state.add_alert(vehicle, "elock_tamper", f"E-LOCK {d['alarm_type'].upper()}", "critical", ts, debounce_sec=120)

    elif device_type == "dashcam":
        if d.get("dsm_alarm"):
            label = d["dsm_alarm"]["type"].replace("-", " ").upper()
            state.add_alert(vehicle, "driver_safety", label, "warning", ts, debounce_sec=60)


async def offline_watchdog():
    """Device offline alert when no packet for DEVICE_OFFLINE_SEC."""
    while True:
        await asyncio.sleep(15)
        now = time.time()
        for vehicle, devs in list(state.device_seen.items()):
            for dev, seen in devs.items():
                if now - seen > state._online_window(vehicle, dev):
                    state.add_alert(vehicle, f"offline_{dev}", f"DEVICE OFFLINE ({dev.upper()})", "critical", debounce_sec=1800)
