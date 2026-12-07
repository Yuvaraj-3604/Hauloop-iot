"""Mock device simulator.

Each vehicle gets one shared physical state (position, speed, fuel, temperatures ...)
and one TCP client per fitted device. The clients speak the real wire protocols, so the
ingestion servers cannot tell them apart from hardware. Turn off with RUN_SIMULATOR=0.
"""
import asyncio
import random
import struct
import time
from datetime import timedelta

import config
import fleet
from devices.can_j1939 import protocol as can_j1939
from devices.elock_t98e import mock_protocol as t98
from devices.italon_fuel import protocol as italon_lls
from devices.jimi_dashcam import protocol as jt808
from devices.teltonika_gps import protocol as teltonika
from devices.tpms import protocol as tpms
from store import state
from store.geo import bearing, haversine_km


class VehicleSim:
    def __init__(self, v, seed):
        self.v = v
        self.rng = random.Random(seed)
        self.route = fleet.ROUTES[v["route"]]
        self.seg_len = [haversine_km(*a, *b) for a, b in zip(self.route, self.route[1:])]
        self.total_km = sum(self.seg_len)
        self.pos_km = self.rng.uniform(0, self.total_km * 0.6)
        self.direction = 1
        self.speed = 0.0
        self.ignition = 1
        self.phase, self.phase_until = "drive", time.time() + self.rng.uniform(240, 480)
        self.odometer_km = self.rng.uniform(80000, 240000)
        self.engine_hours = self.rng.uniform(3000, 9000)
        f = v.get("fuel")
        self.tank = f["tank_l"] if f else 300
        self.fuel = self.tank * self.rng.uniform(0.45, 0.9)
        self.reefer_tank = f.get("reefer_tank_l", 0) if f else 0
        self.reefer_fuel = self.reefer_tank * 0.7
        self.coolant = 82.0
        self.reefer = bool(v.get("dallas")) and v["vehicle_number"] != "KA01MN3344"
        self.cargo_temp = -18.0 if self.reefer else 27.0
        tyres = v.get("tpms", {}).get("tyres", [])
        self.tyres = {t: {"psi": self.rng.uniform(108, 116), "temp": 30.0, "sensor": self.rng.randint(0x10000000, 0xFFFFFFFF)} for t in tyres}
        self.leaking = None
        self.locked, self.sealed, self.shackle = True, True, True
        self.lock_battery = self.rng.randint(70, 98)
        self.pending_lock_event = 1
        self.pending_lock_alarm = 0
        self.overspeed_until = 0
        self.dtc = None
        self.cam_recording = True
        self.lat, self.lng, self.heading = self._point(self.pos_km)

    def _point(self, km):
        km = max(0, min(self.total_km, km))
        acc = 0
        for (a, b), L in zip(zip(self.route, self.route[1:]), self.seg_len):
            if acc + L >= km:
                t = (km - acc) / L if L else 0
                lat, lng = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                h = bearing(*a, *b) if self.direction > 0 else bearing(*b, *a)
                return lat, lng, h
            acc += L
        return self.route[-1][0], self.route[-1][1], 0

    def step(self, dt):
        r, now = self.rng, time.time()
        if self.v["vehicle_number"] in fleet.WORKSHOP:
            self.phase, self.ignition, self.speed = "stop", 0, 0.0
            self.coolant += (35 - self.coolant) * 0.05
            return
        role = fleet.PARKED.get(self.v["vehicle_number"])
        # The vehicle carrying the REAL lock stands exactly where the lock is (SMS GPS / Bluetooth location)
        if self.v["vehicle_number"] == config.REAL_ELOCK_VEHICLE:
            from devices.elock_t98e import live as _live
            loc = _live.REAL_LOC
            if loc and loc.get("latitude"):
                self.lat, self.lng = loc["latitude"], loc["longitude"]
                role = "parked"
        if role:
            self.phase, self.ignition, self.speed = ("idle", 1, 0.0) if role == "idle" else ("stop", 0, 0.0)
            if self.ignition:
                self.engine_hours += dt / 3600
                self.fuel = max(self.tank * 0.3, self.fuel - 0.0004 * dt)
            if r.random() < 0.002 and self.v.get("fuel"):
                self.fuel = max(5, self.fuel - r.uniform(12, 25))  # simulated theft while parked
            self.coolant += ((80 if self.ignition else 40) - self.coolant) * 0.05
            self.cargo_temp += r.uniform(-0.25, 0.27) + ((-18 if self.reefer else 27) - self.cargo_temp) * 0.03
            return
        self.phase, self.phase_until = "drive", now + 3600   # on-trip vehicles keep driving
        if False:
            if self.phase == "drive":
                self.phase, self.phase_until = ("stop", now + r.uniform(60, 150)) if r.random() < 0.75 else ("idle", now + r.uniform(40, 90))
                if self.phase == "stop" and self.v.get("elock") and r.random() < 0.5:
                    self.sealed, self.shackle, self.pending_lock_event = False, False, 2
            else:
                if self.v.get("elock") and not self.sealed:
                    self.sealed, self.shackle, self.pending_lock_event = True, True, 1
                self.phase, self.phase_until = "drive", now + r.uniform(240, 540)
        self.ignition = 0 if self.phase == "stop" else 1
        if self.phase == "drive":
            target = r.uniform(45, 72)
            if now < self.overspeed_until:
                target = r.uniform(83, 90)
            elif r.random() < 0.01:
                self.overspeed_until = now + 25
            self.speed += max(-8, min(8, target - self.speed)) * 0.6
        else:
            self.speed = max(0.0, self.speed - 25)
        self.speed = max(0, self.speed)
        km = self.speed * dt / 3600
        self.pos_km += km * self.direction
        if self.pos_km >= self.total_km or self.pos_km <= 0:
            self.direction *= -1
            self.pos_km = max(0, min(self.total_km, self.pos_km))
        self.lat, self.lng, self.heading = self._point(self.pos_km)
        self.odometer_km += km
        if self.ignition:
            self.engine_hours += dt / 3600
            self.fuel -= (0.00012 * self.speed + 0.0004) * dt
        if self.phase == "stop" and r.random() < 0.004 and self.v.get("fuel"):
            self.fuel -= r.uniform(12, 25)          # simulated theft
        if self.fuel < self.tank * 0.18:
            self.fuel = self.tank * r.uniform(0.85, 0.95)  # refuel
        self.fuel = max(5, self.fuel)
        if self.reefer_tank:
            self.reefer_fuel = max(5, self.reefer_fuel - 0.002 * dt)
        self.coolant += ((88 if self.ignition else 40) - self.coolant) * 0.05 + r.uniform(-0.5, 0.5)
        self.cargo_temp += r.uniform(-0.25, 0.27) + ((-18 if self.reefer else 27) - self.cargo_temp) * 0.03
        if r.random() < 0.002:
            self.cargo_temp += 4  # door open spike
        for name, t in self.tyres.items():
            t["temp"] += ((55 if self.speed > 20 else 32) - t["temp"]) * 0.05
            t["psi"] += r.uniform(-0.2, 0.2) + (0.02 if self.speed > 20 else -0.02)
            if self.leaking == name:
                t["psi"] -= 0.6
        if self.tyres and self.leaking is None and r.random() < 0.003:
            self.leaking = r.choice(list(self.tyres))
        if self.leaking and self.tyres[self.leaking]["psi"] < 92:
            self.tyres[self.leaking]["psi"] = 112  # tyre fixed
            self.leaking = None
        if self.v.get("can") and r.random() < 0.002:
            self.dtc = (110, 0) if r.random() < 0.5 else (100, 1)
        elif self.dtc and r.random() < 0.05:
            self.dtc = None
        if self.v.get("elock") and r.random() < 0.0015:
            self.pending_lock_alarm = 1


# ------------------------------------------------------------------ device clients
class Client:
    port = 0

    def __init__(self, sim: VehicleSim):
        self.sim, self.reader, self.writer = sim, None, None

    async def ensure(self):
        if self.writer and not self.writer.is_closing():
            return True
        try:
            self.reader, self.writer = await asyncio.open_connection(config.SIM_TARGET_HOST, self.port)
            await self.login()
            return True
        except Exception:
            self.writer = None
            return False

    async def login(self):
        pass

    async def tick(self, n):
        if not await self.ensure():
            return
        try:
            await self.send(n)
        except Exception:
            self.writer = None


class TeltonikaClient(Client):
    port = config.PORT_TELTONIKA

    async def login(self):
        self.writer.write(teltonika.encode_imei(self.sim.v["gps"]["imei"])); await self.writer.drain()
        if await self.reader.readexactly(1) != b"\x01":
            raise ConnectionError("IMEI rejected")

    async def send(self, n):
        s, v = self.sim, self.sim.v
        io = {teltonika.IO_IGNITION: s.ignition, teltonika.IO_MOVEMENT: 1 if s.speed > 2 else 0, teltonika.IO_GSM: 4,
              teltonika.IO_EXT_VOLTAGE: int((27.8 if s.ignition else 25.4) * 1000 + s.rng.uniform(-150, 150)),
              teltonika.IO_BATTERY_VOLTAGE: 4100, teltonika.IO_TOTAL_ODOMETER: int(s.odometer_km * 1000),
              teltonika.IO_ENGINE_HOURS: int(s.engine_hours * 60)}
        if v.get("dallas"):
            io[teltonika.IO_DALLAS_TEMP_1] = int(round(s.cargo_temp * 10))
            io[teltonika.IO_DALLAS_ID_1] = bytes.fromhex(v["dallas"]["rom"])
        if v.get("fuel") and v["fuel"]["via"] == "teltonika":
            io[teltonika.IO_LLS1_LEVEL] = italon_lls.liters_to_raw(s.fuel, s.tank)
            io[teltonika.IO_LLS1_TEMP] = int(28 + s.rng.uniform(-1, 3))
            if s.reefer_tank:
                io[teltonika.IO_LLS2_LEVEL] = italon_lls.liters_to_raw(s.reefer_fuel, s.reefer_tank)
                io[teltonika.IO_LLS2_TEMP] = int(26 + s.rng.uniform(-1, 2))
        rec = {"ts": time.time(), "lat": s.lat, "lng": s.lng, "alt": 400, "angle": s.heading, "sats": s.rng.randint(10, 15),
               "speed": s.speed, "event_id": 0, "io": io}
        self.writer.write(teltonika.encode_avl([rec], v["gps"]["codec"])); await self.writer.drain()
        await self.reader.readexactly(4)


class LLSGatewayClient(Client):
    port = config.PORT_ITALON_LLS

    async def login(self):
        self.writer.write(f"LOGIN,{self.sim.v['fuel']['serial']}\r\n".encode()); await self.writer.drain()
        if not (await self.reader.readline()).startswith(b"OK"):
            raise ConnectionError("LLS login denied")

    async def send(self, n):
        s = self.sim
        self.writer.write(italon_lls.encode_frame(1, italon_lls.liters_to_raw(s.fuel, s.tank), 28 + s.rng.randint(-1, 2), 1200))
        await self.writer.drain()


class TPMSClient(Client):
    port = config.PORT_TPMS

    async def send(self, n):
        if n % 2:
            return
        s = self.sim
        tyres = [{"pos": k, "sensor": t["sensor"], "psi": t["psi"], "temp": t["temp"], "battery": 90, "flags": 1 if s.leaking == k else 0}
                 for k, t in s.tyres.items()]
        self.writer.write(tpms.encode_frame(s.v["tpms"]["receiver_id"], tyres)); await self.writer.drain()
        await self.reader.readexactly(1)


class CANClient(Client):
    port = config.PORT_CAN

    async def login(self):
        self.writer.write(f"LOGIN,{self.sim.v['can']['device_id']}\r\n".encode()); await self.writer.drain()
        if not (await self.reader.readline()).startswith(b"OK"):
            raise ConnectionError("CAN login denied")

    async def send(self, n):
        s = self.sim
        vals = {"rpm": (650 + s.speed * 18 + s.rng.uniform(-40, 40)) if s.ignition else 0, "coolant": s.coolant, "fuel_pct": s.fuel / s.tank * 100,
                "odometer_km": s.odometer_km, "engine_hours": s.engine_hours, "speed": s.speed, "dtc": s.dtc}
        lines = "".join(f"CAN,{cid:08X},{data.hex().upper()}\r\n" for cid, data in can_j1939.encode(vals))
        self.writer.write(lines.encode()); await self.writer.drain()


class DashcamClient(Client):
    port = config.PORT_JT808

    def __init__(self, sim):
        super().__init__(sim)
        self.serial = 0

    async def _send(self, msg_id, body):
        self.serial += 1
        self.writer.write(jt808.build(msg_id, self.sim.v["dashcam"]["phone"], self.serial, body)); await self.writer.drain()
        await self.reader.readuntil(b"\x7e"); await self.reader.readuntil(b"\x7e")

    async def login(self):
        await self._send(0x0100, struct.pack(">HH", 33, 100) + b"JIMI\x00" + b"JC400".ljust(20, b"\x00") + b"0000001" + b"\x01" + b"TN00X0000")
        await self._send(0x0102, b"AUTH")

    async def send(self, n):
        if n % 2:
            return
        s = self.sim
        dsm = None
        if s.speed > 20 and s.rng.random() < 0.03:
            dsm = {"id": s.rng.randint(1, 10**8), "type": s.rng.choice([1, 4, 5])}
        await self._send(0x0200, jt808.encode_location(s.lat, s.lng, s.speed, s.heading, s.ignition, s.odometer_km, dsm=dsm, recording=s.cam_recording))


class ELockClient(Client):
    port = config.PORT_ELOCK

    async def send(self, n):
        s = self.sim
        if n % 3 and not s.pending_lock_event and not s.pending_lock_alarm:
            return
        alarm = 1 if s.pending_lock_alarm else 0
        self.writer.write(t98.encode_line(s.v["elock"]["id"], s.lat, s.lng, s.speed, s.locked, s.sealed, s.shackle,
                                          s.lock_battery, alarm, s.pending_lock_event))
        await self.writer.drain()
        await self.reader.readuntil(b"#")
        s.pending_lock_event, s.pending_lock_alarm = 0, 0


async def run():
    sims, clients = [], []
    for i, v in enumerate(fleet.VEHICLES):
        s = VehicleSim(v, seed=1000 + i)
        sims.append(s)
        clients.append(TeltonikaClient(s))
        if v.get("fuel") and v["fuel"]["via"] == "gateway": clients.append(LLSGatewayClient(s))
        if v.get("tpms"): clients.append(TPMSClient(s))
        if v.get("can"): clients.append(CANClient(s))
        if v.get("dashcam"): clients.append(DashcamClient(s))
        if v.get("elock") and not v["elock"].get("real"): clients.append(ELockClient(s))   # real lock reports itself
    print(f"[sim] {len(sims)} vehicles, {len(clients)} device connections, every {config.SIM_INTERVAL_SEC}s")
    n = 0
    while True:
        for s in sims:
            s.step(config.SIM_INTERVAL_SEC)
        await asyncio.gather(*(c.tick(n) for c in clients))
        n += 1
        await asyncio.sleep(config.SIM_INTERVAL_SEC)


# ------------------------------------------------------------------ history seed
def seed_history(days=3):
    """Create past trips + TMS manifests so Track History and Orders have data on day one."""
    rng = random.Random(7)
    now = state.now_ist()
    for idx, v in enumerate(fleet.VEHICLES):
        vn = v["vehicle_number"]
        route = fleet.ROUTES[v["route"]]
        sim = VehicleSim(v, seed=50 + idx)
        tank = sim.tank
        fuel = tank * 0.9
        for d in range(days, -1, -1):
            day = (now - timedelta(days=d)).replace(hour=6, minute=0, second=0, microsecond=0)
            t = day + timedelta(minutes=rng.randint(0, 60))
            for k in range(3):
                if t > now - timedelta(minutes=40):
                    break
                start_km = rng.uniform(0, sim.total_km * 0.3)
                length_km = rng.uniform(sim.total_km * 0.35, sim.total_km * 0.7)
                pts, km, spd = [], start_km, 20
                temp = -18.0 if sim.reefer else 28.0
                while km < start_km + length_km and len(pts) < 900:
                    spd = max(5, min(88, spd + rng.uniform(-6, 9)))
                    lat, lng, _ = sim._point(km)
                    pts.append({"ts": t, "lat": lat, "lng": lng, "speed": round(spd), "ignition": 1, "fuel": round(fuel, 1),
                                "temp": round(temp + rng.uniform(-0.6, 0.6), 1) if v.get("dallas") else None})
                    km += spd * 30 / 3600
                    t += timedelta(seconds=30)
                    fuel -= 0.0035 * spd * 30 / 60
                pts[-1] = {**pts[-1], "speed": 0, "ignition": 0}
                trip = state.build_trip(vn, pts)
                state.trips[vn].append(trip)
                state.points[vn].extend(pts)
                state.manifests.append({
                    "name": f"MAN-{vn[-4:]}-{trip['trip_start'][:10].replace('-', '')}-{k + 1}", "trip_id": f"BK-{rng.randint(100000, 999999)}",
                    "manifest_number": f"MN{rng.randint(10000, 99999)}", "manifest_status": "TRIP COMPLETED", "manifest_type": "FTL",
                    "source_site": trip["start_location"], "source_address_display": trip["start_location"],
                    "source_latitude": trip["start_lat"], "source_longitude": trip["start_lon"],
                    "destination_address_display": trip["end_location"], "destination_site": trip["end_location"],
                    "destination_latitude": trip["end_lat"], "destination_longitude": trip["end_lon"],
                    "receiver_site_name": trip["end_location"].split(",")[0] + " Warehouse", "receiver_name": "Receiving Desk",
                    "route_master": None, "instructions": "", "remarks": "", "modified": trip["trip_end"], "manifest_date": trip["trip_start"][:10],
                    "creation": trip["trip_start"], "vehicle_no": vn, "_trip": trip["name"]})
                t += timedelta(minutes=rng.randint(45, 120))
                if fuel < tank * 0.25:
                    fuel = tank * 0.9
        # one active manifest per vehicle: full route, currently in transit
        a, b = route[0], route[-1]
        from store.geo import reverse_geocode
        state.manifests.append({
            "name": f"MAN-{vn[-4:]}-LIVE", "trip_id": f"BK-{rng.randint(100000, 999999)}", "manifest_number": f"MN{rng.randint(10000, 99999)}",
            "manifest_status": "IN TRANSIT", "manifest_type": "FTL", "source_site": reverse_geocode(*a), "source_address_display": reverse_geocode(*a),
            "source_latitude": a[0], "source_longitude": a[1], "destination_address_display": reverse_geocode(*b), "destination_site": reverse_geocode(*b),
            "destination_latitude": b[0], "destination_longitude": b[1], "receiver_site_name": reverse_geocode(*b).split(",")[0] + " DC",
            "receiver_name": "Receiving Desk", "route_master": None, "instructions": "", "remarks": "",
            "modified": state.fmt(now), "manifest_date": now.strftime("%Y-%m-%d"), "creation": state.fmt(now - timedelta(hours=2)), "vehicle_no": vn})
    print(f"[seed] {sum(len(t) for t in state.trips.values())} historical trips, {len(state.manifests)} manifests")
