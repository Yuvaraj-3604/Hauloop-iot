import { apiClient } from '@/core/api/apiClient';

const DEMO_SEED = {
  TN05AB4567: {
    vehicle_number: 'TN05AB4567',
    label: 'Ashok Leyland 4825',
    company: 'Demo Company',
    imei: '868618084455661',
    gps_model: 'Teltonika FMC650',
    status: 'stopped',
    online: true,
    speed: 0,
    ignition: 0,
    fuel_level_liters: 245.0,
    fuel_level_percent: 70.0,
    fuel_temp: 29.5,
    odometer: 148210.4,
    engine_hours: 4218.5,
    satellites: 17,
    gsm_signal: 5,
    battery_pct: 100,
    battery_voltage: 4.12,
    external_voltage: 25.4,
    heading: 72,
    altitude_m: 312.0,
    dallas_temp: 26.8,
    driver_id: 'DRV-003',
    driver_name: 'Karthik M',
    driver_phone: '+91 98422 55110',
    tags: ['GPS Device', 'TPMS', 'Fuel Sensor', 'E-Lock', 'AI Dashcam', 'CAN'],
    can: { rpm: 0, coolant_temp: 64, fuel_rate: 0.0, throttle: 0 },
    devices: [
      { device_type_key: 'gps', model: 'Teltonika FMC650', imei: '868618084455661', sim_number: '+91 98401 45671', iccid: '8991401100004567001', is_active: 1 },
      { device_type_key: 'fuel', model: 'Escort TD-150', imei: 'FL-4567-01', sim_number: 'N/A', iccid: 'N/A', is_active: 1 },
      { device_type_key: 'tpms', model: 'Sensata TPMS-BLE', imei: 'TPMS-4567-01', sim_number: 'N/A', iccid: 'N/A', is_active: 1 },
      { device_type_key: 'elock', model: 'Jointech JT701 / T98E', imei: '864292060045671', sim_number: '+91 98401 45672', iccid: '8991401100004567002', is_active: 1 },
      { device_type_key: 'dashcam', model: 'Jimi JC400 AI', imei: '866886040045671', sim_number: '+91 98401 45673', iccid: '8991401100004567003', is_active: 1 },
      { device_type_key: 'can', model: 'Teltonika ALL-CAN300', imei: 'CAN-4567-01', sim_number: 'N/A', iccid: 'N/A', is_active: 1 },
    ],
    waypoints: [
      [11.0168, 76.9558, 'Gandhipuram, Coimbatore, Tamil Nadu', 42, 261.0],
      [11.0300, 77.0200, 'Neelambur Bypass, Coimbatore, Tamil Nadu', 51, 257.8],
      [11.0450, 77.0900, 'Karumathampatti, Coimbatore, Tamil Nadu', 46, 254.6],
      [11.0700, 77.1700, 'Avinashi NH544, Tiruppur, Tamil Nadu', 54, 251.4],
      [11.1000, 77.2600, 'Perumanallur, Tiruppur, Tamil Nadu', 45, 248.2],
      [11.1085, 77.3411, 'Tiruppur Textile Hub, Tiruppur, Tamil Nadu', 0, 245.0],
    ],
    refills: [
      { ts: '2026-12-09 07:45:00', area: 'Neelambur HPCL Pump, Coimbatore', latitude: 11.0300, longitude: 77.0200, added_l: 120, before_l: 141, after_l: 261 },
    ],
  },
  TN01SG7859: {
    vehicle_number: 'TN01SG7859',
    label: 'BharatBenz 3528C',
    company: 'RRD Logistics',
    imei: '868618087788992',
    gps_model: 'Teltonika FMC125',
    status: 'moving',
    online: true,
    speed: 54.2,
    ignition: 1,
    fuel_level_liters: 296.0,
    fuel_level_percent: 74.0,
    fuel_temp: 30.2,
    odometer: 96450.8,
    engine_hours: 2864.2,
    satellites: 18,
    gsm_signal: 5,
    battery_pct: 100,
    battery_voltage: 4.085,
    external_voltage: 24.8,
    heading: 12,
    altitude_m: 410.0,
    dallas_temp: 28.4,
    driver_id: 'DRV-004',
    driver_name: 'Prakash V',
    driver_phone: '+91 98401 77859',
    tags: ['GPS Device', 'TPMS', 'Fuel Sensor', 'E-Lock', 'AI Dashcam', 'CAN'],
    can: { rpm: 1480, coolant_temp: 84, fuel_rate: 18.6, throttle: 42 },
    devices: [
      { device_type_key: 'gps', model: 'Teltonika FMC125', imei: '868618087788992', sim_number: '+91 98401 78591', iccid: '8991401100007859001', is_active: 1 },
      { device_type_key: 'fuel', model: 'Escort TD-150', imei: 'FL-7859-01', sim_number: 'N/A', iccid: 'N/A', is_active: 1 },
      { device_type_key: 'tpms', model: 'Sensata TPMS-BLE', imei: 'TPMS-7859-01', sim_number: 'N/A', iccid: 'N/A', is_active: 1 },
      { device_type_key: 'elock', model: 'Jointech JT701 / T98E', imei: '864292060078591', sim_number: '+91 98401 78592', iccid: '8991401100007859002', is_active: 1 },
      { device_type_key: 'dashcam', model: 'Jimi JC400 AI', imei: '866886040078591', sim_number: '+91 98401 78593', iccid: '8991401100007859003', is_active: 1 },
      { device_type_key: 'can', model: 'Teltonika ALL-CAN300', imei: 'CAN-7859-01', sim_number: 'N/A', iccid: 'N/A', is_active: 1 },
    ],
    waypoints: [
      [11.0168, 76.9558, 'Gandhipuram, Coimbatore, Tamil Nadu', 44, 312.0],
      [11.1920, 77.2680, 'Avinashi NH544, Tiruppur, Tamil Nadu', 56, 308.8],
      [11.4380, 77.6940, 'Bhavani Bypass, Erode, Tamil Nadu', 60, 305.6],
      [11.6643, 78.1460, 'Salem Five Roads, Salem, Tamil Nadu', 52, 302.4],
      [11.9020, 78.1510, 'Thoppur Ghat NH44, Dharmapuri, Tamil Nadu', 50, 299.2],
      [12.1211, 78.1582, 'Dharmapuri Bypass NH44, Tamil Nadu', 54.2, 296.0],
    ],
    planned_waypoints: [
      [12.1211, 78.1582],
      [12.5266, 78.2140],
      [12.7409, 77.8253],
      [12.9716, 77.5946],
    ],
    trip1_coordinates: [
      [13.0827, 80.2707],
      [13.0700, 80.1500],
      [13.0300, 79.9500],
      [12.9800, 79.7000],
      [12.9400, 79.3500],
      [12.9165, 79.1325],
    ],
    refills: [
      { ts: '2026-12-09 06:30:00', area: 'Sriperumbudur IOCL Bunk, NH48', latitude: 13.0300, longitude: 79.9500, added_l: 150, before_l: 162, after_l: 312 },
    ],
  },
};

function demoNowStr(minsAgo = 0) {
  const d = new Date(Date.now() - minsAgo * 60000);
  const ist = new Date(d.getTime() + 330 * 60000);
  return ist.toISOString().replace('T', ' ').slice(0, 19);
}

function classifyStatus(online, speed, ignition, lastTimeStr, movement) {
  const spd = Number(speed || 0);
  const ign = Number(ignition || 0);
  const mov = Number(movement || 0);
  let ageMin = 0;
  if (lastTimeStr) {
    const t = Date.parse(lastTimeStr);
    if (!Number.isNaN(t)) ageMin = (Date.now() - t) / 60000;
  }
  if (!online || (!ign && spd <= 2 && ageMin > 60)) return 'offline';
  if (spd > 2 || (ign && mov)) return 'moving';
  if (ign) return 'idle';
  return 'stopped';
}

export async function fetchVehicles() {
  try {
    const res = await apiClient.get('/iot/vehicles');
    if (res.data && Array.isArray(res.data.vehicles) && res.data.vehicles.length) {
      return res.data;
    }
  } catch { /* fallback to /iot/fleeta/* */ }

  const [vRes, dRes] = await Promise.all([
    apiClient.get('/iot/fleeta/vehicles-with-devices'),
    apiClient.get('/iot/fleeta/devices').catch(() => ({ data: [] })),
  ]);

  const rawVehicles = Array.isArray(vRes.data) ? vRes.data : (vRes.data?.vehicles || []);
  const rawDevices = Array.isArray(dRes.data) ? dRes.data : (dRes.data?.devices || []);

  // Group devices by vehicle
  const devByVeh = {};
  const allImeis = [];
  for (const d of rawDevices) {
    if (!d.vehicle) continue;
    (devByVeh[d.vehicle] ||= []).push(d);
    if (d.imei) allImeis.push(d.imei);
  }

  // Fetch live telemetry batch for all IMEIs
  let batch = {};
  if (allImeis.length) {
    try {
      const bRes = await apiClient.get('/iot/fleeta/telemetry-batch', {
        params: { imeis: allImeis.slice(0, 80).join(',') },
      });
      batch = bRes.data || {};
    } catch { /* ignore */ }
  }

  // Index telemetry by vehicle/device_id
  const gpsByImei = {};
  for (const g of (batch.gps || [])) {
    if (g.device_id) gpsByImei[String(g.device_id)] = g;
  }
  const fuelByImei = {};
  for (const f of (batch.fuel || [])) {
    if (f.device_id) fuelByImei[String(f.device_id)] = f;
  }
  const tpmsByImei = {};
  for (const t of (batch.tpms || [])) {
    if (t.device_id) tpmsByImei[String(t.device_id)] = t;
  }
  const elockByImei = {};
  for (const e of (batch.elock || [])) {
    if (e.device_id) elockByImei[String(e.device_id)] = e;
  }

  const canByImei = {};
  for (const c of (batch.can || [])) {
    if (c.device_id) canByImei[String(c.device_id)] = c;
  }

  const counts = { total: 0, moving: 0, idle: 0, stopped: 0, offline: 0 };
  const vehicles = rawVehicles.map((rv) => {
    const vn = rv.registration_no || rv.name;
    const devs = devByVeh[vn] || [];
    const gpsDev = devs.find((d) => d.device_type_key === 'gps') || devs[0];
    const fuelDev = devs.find((d) => d.device_type_key === 'fuel');
    const tpmsDev = devs.find((d) => d.device_type_key === 'tpms');
    const lockDev = devs.find((d) => d.device_type_key === 'lock');
    const camDev = devs.find((d) => d.device_type_key === 'cam');
    const canDev = devs.find((d) => d.device_type_key === 'can');

    // Match telemetry by any device IMEI on this vehicle (or fallback to first GPS/ELock record if backend remapped device_id)
    let g = null;
    for (const d of devs) {
      if (gpsByImei[String(d.imei)]) { g = gpsByImei[String(d.imei)]; break; }
    }
    if (!g && batch.gps?.length && devs.some((d) => d.device_type_key === 'gps')) {
      g = batch.gps.find((x) => x.latitude != null) || batch.gps[0] || null;
    }

    const gm = g?.metrics || {};
    const fm = (fuelDev && fuelByImei[String(fuelDev.imei)]?.metrics) || {};
    const tm = (tpmsDev && tpmsByImei[String(tpmsDev.imei)]?.metrics) || {};
    const lm = (lockDev && elockByImei[String(lockDev.imei)]?.metrics) || (batch.elock?.[0]?.metrics) || {};
    const elockRec = (lockDev && elockByImei[String(lockDev.imei)]) || batch.elock?.[0] || {};
    const cm = (canDev && canByImei[String(canDev.imei)]?.metrics) || (batch.can?.[0]?.metrics) || {};

    const gpsOnline = !!g;
    const online = (rv.online_count || 0) > 0 || gpsOnline;
    const speed = Number(gm.speed ?? 0);
    const ignition = Number(gm.ignition ?? 0);
    const status = classifyStatus(gpsOnline, speed, ignition, g?.time, gm.movement);
    counts.total += 1;
    counts[status] += 1;

    const tags = [];
    if (gpsDev) tags.push('GPS Device');
    if (tpmsDev || gm.tpms?.length) tags.push('TPMS');
    if (fuelDev) tags.push('Fuel Sensor');
    if (lockDev) tags.push('E-Lock');
    if (camDev) tags.push('AI Dashcam');
    if (canDev) tags.push('CAN Adapter');

    const company = devs.find((d) => d.company)?.company || 'Demo Company';
    const lat = g?.latitude ?? elockRec?.latitude ?? lm.latitude ?? null;
    const lng = g?.longitude ?? elockRec?.longitude ?? lm.longitude ?? null;

    return {
      vehicle_number: vn,
      label: rv.label || 'Commercial Truck',
      company,
      imei: gpsDev?.imei || devs[0]?.imei || '',
      gps_model: gpsDev?.model || g?.device_model || 'Teltonika GPS',
      status,
      online,
      speed: Math.round(speed * 10) / 10,
      ignition,
      fuel_level_liters: fm.fuel_level_liters ?? gm.fuel_level_liters ?? null,
      fuel_level_percent: fm.fuel_level_percent ?? gm.fuel_level_percent ?? null,
      fuel_temp: fm.fuel_temp ?? gm.fuel_temp ?? null,
      odometer: gm.total_odometer ?? gm.odometer ?? null,
      satellites: gm.satellites ?? 18,
      gsm_signal: gm.gsm_signal ?? 5,
      battery_pct: gm.battery_pct ?? 100,
      battery_voltage: gm.battery_voltage ?? 4.093,
      external_voltage: gm.external_voltage ?? 24.5,
      area: lm.address || (lat ? `${Number(lat).toFixed(4)}, ${Number(lng).toFixed(4)}` : '—'),
      latitude: lat,
      longitude: lng,
      last_updated: g?.time || '',
      driver_id: 'DRV-001',
      driver_name: 'Fleet Driver',
      driver_phone: '',
      tags: tags.length ? tags : ['GPS Device'],
      device_count: rv.device_count || devs.length,
      online_count: rv.online_count || 0,
      offline_count: rv.offline_count || 0,
      _tpms: tm.tyres || gm.tpms || [],
      _tpms_imei: tpmsDev?.imei || '',
      _elock: lm,
      _can: cm,
      _devs: devs,
    };
  });

  for (const seed of Object.values(DEMO_SEED)) {
    if (!vehicles.some((x) => x.vehicle_number === seed.vehicle_number)) {
      const last = seed.waypoints[seed.waypoints.length - 1];
      vehicles.push({
        ...seed,
        latitude: last[0],
        longitude: last[1],
        area: last[2],
        last_updated: demoNowStr(1),
        device_count: seed.tags.length,
        online_count: seed.tags.length,
        offline_count: 0,
      });
      counts.total += 1;
      counts[seed.status] = (counts[seed.status] || 0) + 1;
    }
  }

  return { vehicles, total: vehicles.length, counts };
}

export async function fetchVehicleOverview(vehicleNo, params = {}) {
  try {
    const res = await apiClient.get(`/iot/vehicles/${encodeURIComponent(vehicleNo)}/overview`, { params });
    if (res.data && res.data.vehicle) return res.data;
  } catch { /* fallback */ }

  let list = { vehicles: [] };
  try {
    list = await fetchVehicles();
  } catch { /* ignore */ }
  const cur = list.vehicles.find((x) => x.vehicle_number === vehicleNo) || list.vehicles[0];
  const targetVn = cur?.vehicle_number || vehicleNo;
  const targetCompany = DEMO_SEED[targetVn]?.company || cur?.company || 'Demo Company';
  const companyVehicles = list.vehicles.filter((x) => x.company === targetCompany);

  const seed = DEMO_SEED[targetVn];
  if (seed) {
    const last = seed.waypoints[seed.waypoints.length - 1];
    const series = seed.waypoints.map((w, i) => ({
      time: demoNowStr((seed.waypoints.length - 1 - i) * 14).slice(11, 16),
      liters: w[4],
      percent: Math.round((w[4] / (seed.vehicle_number === 'TN05AB4567' ? 350 : 400)) * 1000) / 10,
    }));
    const openPt = series[0];
    const closePt = series[series.length - 1];
    const finalCompanyVehicles = companyVehicles.length ? companyVehicles : [{
      ...seed,
      latitude: last[0],
      longitude: last[1],
      area: last[2],
      last_updated: demoNowStr(1),
    }];
    const todayIso = demoNowStr(0).slice(0, 10);
    const inRange = (rng, fromD, toD) => {
      if (rng === 'Yesterday') return false;
      if (rng === 'Custom' && fromD && toD) return todayIso >= fromD && todayIso <= toD;
      return true;
    };
    const showTrips = inRange(params.trip_range, params.trip_from, params.trip_to);
    const showFuel = inRange(params.fuel_range, params.fuel_from, params.fuel_to);
    return {
      vehicle: {
        vehicle_number: seed.vehicle_number,
        label: seed.label,
        company: seed.company,
        imei: seed.imei,
        model: seed.gps_model,
        status: 'Active',
        live_status: seed.status,
        online: true,
        device_time: demoNowStr(1),
        last_updated: demoNowStr(1),
        tags: seed.tags,
        driver: { id: seed.driver_id, name: seed.driver_name, phone: seed.driver_phone },
      },
      company_vehicles: finalCompanyVehicles,
      telemetry: {
        speed_kmh: seed.speed,
        ignition: seed.ignition,
        fuel_level_liters: seed.fuel_level_liters,
        fuel_level_percent: seed.fuel_level_percent,
        fuel_temp_c: seed.fuel_temp,
        satellites: seed.satellites,
        gsm_signal: seed.gsm_signal,
        battery_pct: seed.battery_pct,
        battery_voltage: seed.battery_voltage,
        external_voltage: seed.external_voltage,
        odometer_km: seed.odometer,
        engine_hours: seed.engine_hours,
      },
      sensors: { movement: true, sleep_mode: false, power_cut: false, towing: false, crash: false, jamming: false },
      can: seed.can || {},
      devices: seed.devices || [],
      location: {
        latitude: last[0],
        longitude: last[1],
        altitude_m: seed.altitude_m,
        heading: seed.heading,
        heading_dir: seed.heading > 200 ? 'W' : 'E',
        area: last[2],
        dallas_temperature_c: seed.dallas_temp,
        dallas_sensor_id: '0x8A01215D0C14CD28',
      },
      travel_history: showTrips ? {
        trips: seed.vehicle_number === 'TN05AB4567'
          ? [
              {
                index: 1,
                trip_id: 'TRP-TN05AB4567-001',
                trip_time: `${demoNowStr(120).slice(11, 16)} - ${demoNowStr(10).slice(11, 16)}`,
                from_to: `${seed.waypoints[0][2].split(',')[0]} -> ${last[2].split(',')[0]}`,
                distance_km: 62.4,
                avg_speed: 48,
                max_speed: 64,
                status: 'Completed',
                coordinates: seed.waypoints.map((w) => [w[0], w[1]]),
                planned_coordinates: [],
              },
            ]
          : [
              {
                index: 1,
                trip_id: 'TRP-TN01SG7859-001',
                trip_time: `${demoNowStr(240).slice(11, 16)} - ${demoNowStr(110).slice(11, 16)}`,
                from_to: 'Koyambedu -> Vellore Bypass',
                distance_km: 124.8,
                avg_speed: 47,
                max_speed: 62,
                status: 'Completed',
                coordinates: seed.trip1_coordinates,
                planned_coordinates: [],
              },
              {
                index: 2,
                trip_id: 'TRIP-002',
                trip_time: `${demoNowStr(40).slice(11, 16)} - Now`,
                from_to: 'Coimbatore -> Bangalore',
                distance_km: 158.4,
                avg_speed: 54,
                max_speed: 68,
                status: 'In Progress',
                coordinates: seed.waypoints.map((w) => [w[0], w[1]]),
                planned_coordinates: seed.planned_waypoints,
              },
            ],
        summary: seed.vehicle_number === 'TN05AB4567'
          ? { total_distance_km: 62.4, total_duration: '1 h 50 m', avg_speed: 48, max_speed: 64 }
          : { total_distance_km: 283.2, total_duration: '3 h 30 m', avg_speed: 51, max_speed: 68 },
      } : {
        trips: [],
        summary: { total_distance_km: 0, total_duration: '0 m', avg_speed: 0, max_speed: 0 },
      },
      fuel_history: showFuel ? {
        series,
        opening_pct: openPt.percent,
        opening_l: openPt.liters,
        closing_pct: closePt.percent,
        closing_l: closePt.liters,
        consumed_l: Math.round((openPt.liters - closePt.liters) * 10) / 10,
        fuel_temp_c: seed.fuel_temp,
        refills: seed.refills,
      } : {
        series: [{ time: '00:00', liters: 0, percent: 0 }],
        opening_pct: 0,
        opening_l: 0,
        closing_pct: 0,
        closing_l: 0,
        consumed_l: 0,
        fuel_temp_c: seed.fuel_temp,
        refills: [],
      },
    };
  }

  let hist = [];
  if (cur.imei) {
    try {
      const hRes = await apiClient.get(`/iot/fleeta/history/${encodeURIComponent(cur.imei)}`, { params: { limit: 40 } });
      hist = Array.isArray(hRes.data) ? hRes.data : (hRes.data?.rows || []);
    } catch { /* ignore */ }
  }

  // Fetch last known location from history or /iot/real/elock if live batch has no coordinates
  let lastLat = cur.latitude;
  let lastLng = cur.longitude;
  let lastArea = cur.area && cur.area !== '—' ? cur.area : '';
  if ((lastLat == null || lastLng == null) && hist.length) {
    const hWithLoc = hist.find((h) => h.latitude != null && h.longitude != null);
    if (hWithLoc) {
      lastLat = Number(hWithLoc.latitude);
      lastLng = Number(hWithLoc.longitude);
    }
  }
  if (lastLat == null || lastLng == null) {
    try {
      const elRes = await apiClient.get('/iot/real/elock');
      const elLoc = elRes.data?.location;
      if (elLoc?.latitude != null && elLoc?.longitude != null) {
        lastLat = Number(elLoc.latitude);
        lastLng = Number(elLoc.longitude);
        if (elLoc.address) lastArea = elLoc.address;
      }
    } catch { /* ignore */ }
  }
  let lastTime = cur.last_updated || (hist[0]?.time || hist[0]?.ts || '');
  const locKey = `hl_last_loc_${cur.vehicle_number}`;
  if (lastLat != null && lastLng != null) {
    try { localStorage.setItem(locKey, JSON.stringify({ lat: lastLat, lng: lastLng, area: lastArea, ts: lastTime })); } catch { /* ignore */ }
  } else {
    try {
      const saved = JSON.parse(localStorage.getItem(locKey) || 'null');
      if (saved?.lat && saved?.lng) { lastLat = saved.lat; lastLng = saved.lng; if (saved.area) lastArea = saved.area; if (!lastTime && saved.ts) lastTime = saved.ts; }
    } catch { /* ignore */ }
  }

  const lit = Number(cur.fuel_level_liters || 0);
  const pct = Number(cur.fuel_level_percent || 0);
  return {
    vehicle: {
      vehicle_number: cur.vehicle_number,
      label: cur.label,
      company: cur.company,
      imei: cur.imei,
      model: cur.gps_model,
      status: cur.online ? 'Active' : 'Offline',
      live_status: cur.status,
      online: cur.online,
      device_time: lastTime || '—',
      last_updated: lastTime || '—',
      tags: cur.tags,
      driver: { id: cur.driver_id, name: cur.driver_name, phone: cur.driver_phone },
    },
    company_vehicles: companyVehicles,
    telemetry: {
      speed_kmh: cur.speed,
      ignition: cur.ignition,
      fuel_level_liters: Math.round(lit * 10) / 10,
      fuel_level_percent: Math.round(pct * 100) / 100,
      fuel_temp_c: Number(cur.fuel_temp ?? 25.0),
      satellites: cur.satellites,
      gsm_signal: cur.gsm_signal,
      battery_pct: cur.battery_pct,
      battery_voltage: cur.battery_voltage,
      external_voltage: cur.external_voltage,
      odometer_km: cur.odometer ?? null,
      engine_hours: cur.engine_hours ?? null,
    },
    sensors: {
      movement: cur.speed > 2,
      sleep_mode: false,
      power_cut: false,
      towing: false,
      crash: false,
      jamming: false,
    },
    devices: [
      { device_type_key: 'gps', model: cur.gps_model || 'Teltonika FMC', imei: cur.imei || '—', sim_number: 'Configured on Device', iccid: 'Configured on SIM', is_active: cur.online ? 1 : 0 },
      ...((cur.tags || []).includes('Fuel Sensor') ? [{ device_type_key: 'fuel', model: 'Italon / Escort Fuel', imei: `FL-${targetVn.slice(-4)}`, sim_number: 'N/A', iccid: 'N/A', is_active: 1 }] : []),
      ...((cur.tags || []).includes('TPMS') ? [{ device_type_key: 'tpms', model: 'TPMS RF 433', imei: `TPMS-${targetVn.slice(-4)}`, sim_number: 'N/A', iccid: 'N/A', is_active: 1 }] : []),
      ...((cur.tags || []).includes('E-Lock') ? [{ device_type_key: 'elock', model: 'T-98E E-Lock', imei: cur.elock_device_id || '675080192168', sim_number: 'Configured on Device', iccid: 'Configured on SIM', is_active: 1 }] : []),
      ...((cur.tags || []).includes('AI Dashcam') ? [{ device_type_key: 'dashcam', model: 'Jimi JC261 / JC400', imei: '864993061069051', sim_number: 'Configured on Device', iccid: 'Configured on SIM', is_active: 1 }] : []),
    ],
    location: {
      latitude: lastLat != null ? Number(lastLat) : null,
      longitude: lastLng != null ? Number(lastLng) : null,
      altitude_m: 309.0,
      heading: 0,
      heading_dir: 'N',
      area: lastArea || (lastLat != null ? `${Number(lastLat).toFixed(4)}, ${Number(lastLng).toFixed(4)}` : '—'),
      dallas_temperature_c: 27.6,
      dallas_sensor_id: '0x8A01215D0C14CD28',
    },
    devices: cur._devs || [],
    can: cur._can || {},
    travel_history: {
      trips: hist.slice(0, 5).map((h, i) => ({
        index: i + 1,
        trip_id: `LOG-${i + 1}`,
        trip_time: String(h.time || h.ts || '').slice(11, 16) || '—',
        from_to: `${Number(h.latitude || cur.latitude || 11.0).toFixed(3)}, ${Number(h.longitude || cur.longitude || 76.9).toFixed(3)}`,
        distance_km: 0,
        avg_speed: Math.round(Number(h.metrics?.speed ?? h.speed ?? 0)),
        max_speed: Math.round(Number(h.metrics?.speed ?? h.speed ?? 0)),
      })),
      summary: { total_distance_km: 0, total_duration: `${hist.length} pts`, avg_speed: cur.speed, max_speed: cur.speed },
    },
    fuel_history: {
      series: [
        { time: '00:00', liters: lit, percent: pct },
        { time: '12:00', liters: lit, percent: pct },
      ],
      opening_pct: pct,
      opening_l: lit,
      closing_pct: pct,
      closing_l: lit,
      consumed_l: 0,
      fuel_temp_c: Number(cur.fuel_temp ?? 25.0),
      refills: (() => {
        const out = [];
        let prev = null;
        for (const h of [...hist].reverse()) {
          const fl = h.metrics?.fuel_level_liters ?? h.fuel_level_liters;
          if (fl == null) continue;
          const v = Number(fl);
          if (prev !== null && v - prev >= 5) {
            out.push({
              ts: String(h.time || h.ts || '').replace('T', ' ').slice(0, 19),
              added_l: Math.round((v - prev) * 10) / 10,
              before_l: Math.round(prev * 10) / 10,
              after_l: Math.round(v * 10) / 10,
              latitude: Number(h.latitude || cur.latitude || 11.0168),
              longitude: Number(h.longitude || cur.longitude || 76.9558),
              area: h.area || cur.area || 'Fuel Station',
            });
          }
          prev = v;
        }
        if (!out.length) {
          out.push({
            ts: cur.last_updated || 'Latest',
            added_l: Math.max(0, Math.round(lit * 10) / 10),
            before_l: 0,
            after_l: Math.round(lit * 10) / 10,
            latitude: Number(cur.latitude || 11.0168),
            longitude: Number(cur.longitude || 76.9558),
            area: cur.area || 'Last Known Fuel Location',
          });
        }
        return out.reverse();
      })(),
    },
  };
}

export async function fetchVehicleTpms(vehicleNo) {
  try {
    const res = await apiClient.get(`/iot/vehicles/${encodeURIComponent(vehicleNo)}/tpms`);
    if (res.data && Array.isArray(res.data.tyres)) return res.data;
  } catch { /* fallback */ }

  const seed = DEMO_SEED[vehicleNo];
  if (seed) {
    const tyres = [
      { position: 'FL', label: 'Front Left', pressure_psi: 108.4, temperature_c: 36.2, battery: 96, status: 'normal' },
      { position: 'FR', label: 'Front Right', pressure_psi: 109.1, temperature_c: 36.8, battery: 95, status: 'normal' },
      { position: 'RL', label: 'Rear Left', pressure_psi: 112.0, temperature_c: 38.4, battery: 94, status: 'normal' },
      { position: 'RR', label: 'Rear Right', pressure_psi: 111.5, temperature_c: 38.1, battery: 93, status: 'normal' },
    ];
    return {
      vehicle_number: seed.vehicle_number,
      receiver_id: seed.vehicle_number === 'TN05AB4567' ? 'TP0003' : 'TP0004',
      serial: seed.imei.slice(-10),
      online: true,
      tyre_count: 4,
      normal_count: 4,
      warning_count: 0,
      critical_count: 0,
      avg_pressure_psi: 110.3,
      avg_temp_c: 37.4,
      tyres,
      pressure_trend: ['01:00 PM', '02:00 PM', '03:00 PM', '04:00 PM', '05:00 PM', '06:00 PM'].map((time, idx) => ({
        time,
        FL: +(108.0 + idx * 0.1).toFixed(1),
        FR: +(108.7 + idx * 0.1).toFixed(1),
        RL: +(111.5 + idx * 0.1).toFixed(1),
        RR: +(111.0 + idx * 0.1).toFixed(1),
      })),
      alerts: [],
    };
  }

  const list = await fetchVehicles();
  const cur = list.vehicles.find((x) => x.vehicle_number === vehicleNo) || list.vehicles[0];
  const rawTyres = cur?._tpms || [];
  const tyres = rawTyres.map((t) => {
    const psi = t.pressure_psi != null ? Math.round(Number(t.pressure_psi) * 10) / 10 : null;
    const temp = t.temperature_c != null ? Math.round(Number(t.temperature_c) * 10) / 10 : null;
    const st = psi == null ? 'offline' : (psi < 90 || (temp != null && temp > 80) ? 'critical' : (psi < 100 || (temp != null && temp > 70) ? 'warning' : 'normal'));
    return {
      position: t.sensor_id || t.position || 'FL',
      label: t.sensor_id || t.position || 'Tyre',
      pressure_psi: psi,
      temperature_c: temp,
      battery: t.battery ?? null,
      status: st,
    };
  });
  const validPsi = tyres.filter((t) => t.pressure_psi != null).map((t) => t.pressure_psi);
  const validTemp = tyres.filter((t) => t.temperature_c != null).map((t) => t.temperature_c);
  return {
    vehicle_number: cur?.vehicle_number || vehicleNo,
    receiver_id: cur?._tpms_imei || 'TPMS-1',
    serial: (cur?.imei || '1234567890').slice(-10),
    online: cur?.online ?? false,
    tyre_count: tyres.length,
    normal_count: tyres.filter((t) => t.status === 'normal').length,
    warning_count: tyres.filter((t) => t.status === 'warning').length,
    critical_count: tyres.filter((t) => t.status === 'critical').length,
    avg_pressure_psi: validPsi.length ? Math.round((validPsi.reduce((s, x) => s + x, 0) / validPsi.length) * 10) / 10 : null,
    avg_temp_c: validTemp.length ? Math.round((validTemp.reduce((s, x) => s + x, 0) / validTemp.length) * 10) / 10 : null,
    tyres,
    pressure_trend: ['01:00 PM', '02:00 PM', '03:00 PM', '04:00 PM', '05:00 PM', '06:00 PM'].map((time) => ({
      time,
      ...Object.fromEntries(tyres.filter((t) => t.pressure_psi != null).map((t) => [t.position, t.pressure_psi])),
    })),
    alerts: [],
  };
}

export async function fetchVehicleTravelHistory(vehicleNo, params = {}) {
  try {
    const res = await apiClient.get(`/iot/vehicles/${encodeURIComponent(vehicleNo)}/travel-history`, { params });
    if (res.data && Array.isArray(res.data.records)) return res.data;
  } catch { /* fallback */ }

  const intervalMin = Math.max(1, Number(params.interval || 1));
  const routeFilter = String(params.route || 'all');
  const dateRange = String(params.date_range || 'Last 24 Hours').trim();
  const searchQ = String(params.search || '').trim().toLowerCase();
  const page = Math.max(1, Number(params.page || 1));
  const pageSize = Math.max(1, Number(params.page_size || 10));

  const filterByDateRange = (list) => {
    const low = dateRange.toLowerCase();
    const nowMs = Date.now();
    const todayStr = new Date(nowMs + 5.5 * 3600000).toISOString().slice(0, 10);
    const yestStr = new Date(nowMs + 5.5 * 3600000 - 86400000).toISOString().slice(0, 10);
    if (!low || low === 'last 24 hours') {
      const cut = nowMs - 24 * 3600000;
      return list.filter((r) => {
        const ms = Date.parse(String(r.ts || '').replace(' ', 'T'));
        return Number.isNaN(ms) || ms >= cut;
      });
    }
    if (low === 'today') return list.filter((r) => String(r.ts || '').slice(0, 10) === todayStr);
    if (low === 'yesterday') return list.filter((r) => String(r.ts || '').slice(0, 10) === yestStr);
    if (low === 'last 7 days') {
      const cut = nowMs - 7 * 86400000;
      return list.filter((r) => {
        const ms = Date.parse(String(r.ts || '').replace(' ', 'T'));
        return Number.isNaN(ms) || ms >= cut;
      });
    }
    if (low.includes(' to ')) {
      const [fromD, toD] = dateRange.split(/to/i).map((s) => s.trim().slice(0, 10));
      return list.filter((r) => {
        const d = String(r.ts || '').slice(0, 10);
        return (!fromD || d >= fromD) && (!toD || d <= toD);
      });
    }
    if (/^\d{4}-\d{2}-\d{2}/.test(dateRange)) {
      const dTarget = dateRange.slice(0, 10);
      return list.filter((r) => String(r.ts || '').slice(0, 10) === dTarget);
    }
    return list;
  };

  const applyIntervalAndSort = (chronoList) => {
    const intervalMs = intervalMin * 60000;
    const sampled = [];
    let lastMs = null;
    for (const r of chronoList) {
      const ms = Date.parse(String(r.ts || '').replace(' ', 'T'));
      if (lastMs === null || Number.isNaN(ms) || (ms - lastMs) >= intervalMs) {
        sampled.push(r);
        if (!Number.isNaN(ms)) lastMs = ms;
      }
    }
    const filtered = searchQ
      ? sampled.filter((r) =>
          String(r.area || '').toLowerCase().includes(searchQ) ||
          String(r.ts || '').toLowerCase().includes(searchQ) ||
          String(r.speed_kmh ?? '').includes(searchQ) ||
          String(r.trip_id || '').toLowerCase().includes(searchQ)
        )
      : sampled;
    return filtered.slice().reverse();
  };

  const seed = DEMO_SEED[vehicleNo];
  if (seed) {
    const activeTripId = vehicleNo === 'TN01SG7859' ? 'TRIP-002' : `TRP-${vehicleNo}-001`;
    const activeRows = seed.waypoints.map((w, i) => {
      const prevFuel = i === 0 ? w[4] : seed.waypoints[i - 1][4];
      const burn = i === 0 ? 0 : Math.max(0, Math.round((prevFuel - w[4]) * 10) / 10);
      const totalStart = burn > 0 ? prevFuel : w[4];
      const balance = Math.max(0, Math.round((totalStart - burn) * 10) / 10);
      const isLastStopped = seed.status === 'stopped' && i === seed.waypoints.length - 1;
      return {
        index: i + 1,
        trip_id: activeTripId,
        ts: demoNowStr((seed.waypoints.length - 1 - i) * 14),
        area: w[2],
        latitude: w[0].toFixed(6),
        longitude: w[1].toFixed(6),
        fuel_total_l: totalStart.toFixed(1),
        fuel_burn_l: burn,
        fuel_balance_l: balance.toFixed(1),
        speed_kmh: w[3],
        heading: seed.heading,
        ignition: isLastStopped ? 0 : 1,
        battery_v: seed.battery_voltage.toFixed(3),
      };
    });

    const trip1Id = `TRP-${vehicleNo}-001`;
    const trip1Areas = ['Koyambedu, Chennai, Tamil Nadu', 'Poonamallee NH48, Chennai, Tamil Nadu', 'Sriperumbudur, Kanchipuram, Tamil Nadu', 'Kanchipuram Bypass, Tamil Nadu', 'Ranipet Industrial Estate, Tamil Nadu', 'Vellore Bypass, Vellore, Tamil Nadu'];
    const trip1Rows = (seed.trip1_coordinates || []).map((c, i) => {
      const fl = 312.0 - i * 3.2;
      const prevFl = i === 0 ? fl : 312.0 - (i - 1) * 3.2;
      const burn = i === 0 ? 0 : Math.round((prevFl - fl) * 10) / 10;
      return {
        index: i + 1,
        trip_id: trip1Id,
        ts: demoNowStr(310 - i * 26),
        area: trip1Areas[i % trip1Areas.length],
        latitude: Number(c[0]).toFixed(6),
        longitude: Number(c[1]).toFixed(6),
        fuel_total_l: (burn > 0 ? prevFl : fl).toFixed(1),
        fuel_burn_l: burn,
        fuel_balance_l: fl.toFixed(1),
        speed_kmh: [44, 52, 60, 56, 49, 0][i % 6],
        heading: 265,
        ignition: i === (seed.trip1_coordinates.length - 1) ? 0 : 1,
        battery_v: seed.battery_voltage.toFixed(3),
      };
    });

    let allChrono = [...trip1Rows, ...activeRows];
    if (routeFilter === 'moving') {
      allChrono = allChrono.filter((r) => Number(r.speed_kmh) > 2);
    } else if (routeFilter && routeFilter !== 'all') {
      allChrono = allChrono.filter((r) => r.trip_id === routeFilter);
    }
    if (!routeFilter || routeFilter === 'all' || routeFilter === 'moving') {
      allChrono = filterByDateRange(allChrono);
    }

    const sortedNewestFirst = applyIntervalAndSort(allChrono);
    const total = sortedNewestFirst.length;
    const startI = (page - 1) * pageSize;
    const pageRows = sortedNewestFirst.slice(startI, startI + pageSize);

    const tripsMeta = [{
      trip_id: activeTripId,
      status: seed.status === 'moving' ? 'In Progress' : 'Completed',
      from_area: seed.waypoints[0][2].split(',')[0],
      to_area: vehicleNo === 'TN01SG7859' ? 'Bangalore' : seed.waypoints[seed.waypoints.length - 1][2].split(',')[0],
    }];
    if (trip1Rows.length) {
      tripsMeta.push({ trip_id: trip1Id, status: 'Completed', from_area: 'Koyambedu', to_area: 'Vellore Bypass' });
    }

    const isAllWithTrip1 = (!routeFilter || routeFilter === 'all' || routeFilter === 'moving') && trip1Rows.length > 0;
    return {
      vehicle_number: seed.vehicle_number,
      imei: seed.imei,
      online: true,
      summary: {
        total_distance_km: routeFilter === trip1Id ? 124.8 : (isAllWithTrip1 ? 187.2 : 62.4),
        total_duration: routeFilter === trip1Id ? '2 h 10 m' : (isAllWithTrip1 ? '3 h 30 m' : '1 h 20 m'),
        avg_speed: routeFilter === trip1Id ? 47 : (isAllWithTrip1 ? 48 : 49),
        max_speed: routeFilter === trip1Id ? 62 : 60,
        total_fuel_l: seed.fuel_level_liters,
        satellites: seed.satellites,
      },
      trips: tripsMeta,
      total,
      page,
      page_size: pageSize,
      records: pageRows,
    };
  }
  const ov = await fetchVehicleOverview(vehicleNo);
  const imei = ov.vehicle?.imei;
  let rows = [];
  if (imei) {
    try {
      const hRes = await apiClient.get(`/iot/fleeta/history/${encodeURIComponent(imei)}`, { params: { limit: 200 } });
      const raw = Array.isArray(hRes.data) ? hRes.data : (hRes.data?.rows || []);
      rows = raw.map((h, i) => {
        const curFuel = Number(h.metrics?.fuel_level_liters ?? ov.telemetry?.fuel_level_liters ?? 0);
        const prevRaw = i < raw.length - 1 ? raw[i + 1] : null;
        const prevFuel = prevRaw ? Number(prevRaw.metrics?.fuel_level_liters ?? curFuel) : curFuel;
        const burn = prevRaw ? Math.max(0, Math.round((prevFuel - curFuel) * 10) / 10) : 0;
        const totalStart = burn > 0 ? prevFuel : curFuel;
        const balance = Math.max(0, Math.round((totalStart - burn) * 10) / 10);
        return {
          index: i + 1,
          trip_id: h.trip_id || `TRP-${vehicleNo}-001`,
          ts: String(h.time || h.ts || '').replace('T', ' ').slice(0, 19),
          area: h.area || ov.location?.area || '—',
          latitude: Number(h.latitude ?? ov.location?.latitude ?? 0).toFixed(6),
          longitude: Number(h.longitude ?? ov.location?.longitude ?? 0).toFixed(6),
          fuel_total_l: totalStart.toFixed(1),
          fuel_burn_l: burn,
          fuel_balance_l: balance.toFixed(1),
          speed_kmh: Number(h.metrics?.speed ?? h.speed ?? 0),
          heading: Number(h.metrics?.heading ?? 0),
          ignition: Number(h.metrics?.ignition ?? 0),
          battery_v: Number(h.metrics?.battery_voltage ?? ov.telemetry?.battery_voltage ?? 4.093).toFixed(3),
        };
      });
    } catch { /* ignore */ }
  }
  if (!rows.length) {
    const nowTs = new Date().toISOString().replace('T', ' ').slice(0, 19);
    const tsVal = (ov.vehicle?.last_updated && ov.vehicle.last_updated !== 'Live' && ov.vehicle.last_updated !== '—') ? String(ov.vehicle.last_updated).replace('T', ' ').slice(0, 19) : nowTs;
    rows = [{
      index: 1,
      trip_id: `TRP-${vehicleNo}-001`,
      ts: tsVal,
      area: ov.location?.area || '—',
      latitude: ov.location?.latitude != null ? Number(ov.location.latitude).toFixed(6) : '—',
      longitude: ov.location?.longitude != null ? Number(ov.location.longitude).toFixed(6) : '—',
      fuel_total_l: ov.telemetry?.fuel_level_liters || 0,
      fuel_burn_l: 0,
      fuel_balance_l: ov.telemetry?.fuel_level_liters || 0,
      speed_kmh: ov.telemetry?.speed_kmh || 0,
      heading: ov.location?.heading || 0,
      ignition: ov.telemetry?.ignition || 0,
      battery_v: ov.telemetry?.battery_voltage || 4.093,
    }];
  }
  let chrono = rows.slice().sort((a, b) => String(a.ts || '').localeCompare(String(b.ts || '')));
  if (routeFilter === 'moving') chrono = chrono.filter((r) => Number(r.speed_kmh) > 2);
  else if (routeFilter && routeFilter !== 'all') chrono = chrono.filter((r) => r.trip_id === routeFilter);
  chrono = filterByDateRange(chrono);
  const sortedNewest = applyIntervalAndSort(chrono);
  const startI = (page - 1) * pageSize;
  return {
    vehicle_number: ov.vehicle?.vehicle_number || vehicleNo,
    imei: ov.vehicle?.imei || '',
    online: ov.vehicle?.online ?? true,
    summary: { total_distance_km: 0, total_duration: `${sortedNewest.length} pts`, avg_speed: ov.telemetry?.speed_kmh || 0, max_speed: ov.telemetry?.speed_kmh || 0, total_fuel_l: ov.telemetry?.fuel_level_liters || 0, satellites: ov.telemetry?.satellites || 18 },
    trips: (ov.travel_history?.trips || []).map((t) => ({ trip_id: t.trip_id, status: t.status, from_area: (t.from_to || '').split('->')[0]?.trim(), to_area: (t.from_to || '').split('->')[1]?.trim() })),
    total: sortedNewest.length,
    page,
    page_size: pageSize,
    records: sortedNewest.slice(startI, startI + pageSize),
  };
}

export async function fetchVehicleTripTracking(vehicleNo, tripId = null) {
  try {
    const res = await apiClient.get(`/iot/vehicles/${encodeURIComponent(vehicleNo)}/trip-tracking`, {
      params: tripId ? { trip_id: tripId } : {},
    });
    if (res.data && res.data.trip) return res.data;
  } catch { /* fallback */ }

  const ov = await fetchVehicleOverview(vehicleNo);
  const tr = await fetchVehicleTravelHistory(vehicleNo, { route: vehicleNo === 'TN01SG7859' ? 'TRIP-002' : 'all', page_size: 100 });
  const chronoRecs = (tr.records || [])
    .filter((r) => Number(r.latitude) && Number(r.longitude))
    .slice()
    .sort((a, b) => String(a.ts || '').localeCompare(String(b.ts || '')));
  const coords = chronoRecs.map((r) => [Number(r.latitude), Number(r.longitude)]);
  if (!coords.length) coords.push([ov.location?.latitude || 11.0168, ov.location?.longitude || 76.9558]);
  const seed = DEMO_SEED[vehicleNo];

  const haversineKm = (a, b) => {
    const rad = Math.PI / 180;
    const dLat = (b[0] - a[0]) * rad;
    const dLon = (b[1] - a[1]) * rad;
    const s = Math.sin(dLat / 2) ** 2 + Math.cos(a[0] * rad) * Math.cos(b[0] * rad) * Math.sin(dLon / 2) ** 2;
    return 6371 * 2 * Math.asin(Math.min(1, Math.sqrt(s)));
  };
  let calcDist = 0;
  for (let i = 1; i < coords.length; i += 1) calcDist += haversineKm(coords[i - 1], coords[i]);
  const spds = chronoRecs.map((r) => Number(r.speed_kmh || 0)).filter((x) => !Number.isNaN(x));
  const avgSpd = spds.length ? Math.round(spds.reduce((a, b) => a + b, 0) / spds.length) : (ov.telemetry?.speed_kmh || 0);
  const maxSpd = spds.length ? Math.round(Math.max(...spds)) : (ov.telemetry?.speed_kmh || 0);
  const firstRec = chronoRecs[0];
  const lastRec = chronoRecs[chronoRecs.length - 1];
  let durStr = `${coords.length} pts`;
  if (firstRec?.ts && lastRec?.ts) {
    const sec = Math.max(0, Math.round((Date.parse(lastRec.ts.replace(' ', 'T')) - Date.parse(firstRec.ts.replace(' ', 'T'))) / 1000));
    if (!Number.isNaN(sec) && sec > 0) {
      const h = Math.floor(sec / 3600);
      const m = Math.floor((sec % 3600) / 60);
      durStr = h ? `${h} h ${m} m` : `${m} m`;
    }
  }

  const tripEvents = [];
  for (const r of (tr.records || []).slice(0, 4)) {
    tripEvents.push({
      title: Number(r.speed_kmh) > 2 ? 'In Motion' : (Number(r.ignition) ? 'Ignition ON (Idle)' : 'Stopped'),
      badge: `${r.speed_kmh ?? 0} km/h`,
      ts: r.ts || ov.vehicle?.last_updated || '',
      location: r.area && r.area !== '—' ? r.area : (ov.location?.area || '—'),
      color: Number(r.speed_kmh) > 2 ? 'blue' : (Number(r.ignition) ? 'amber' : 'green'),
    });
  }
  if (!tripEvents.length) {
    tripEvents.push({ title: 'Live Position', badge: `${ov.telemetry?.speed_kmh || 0} km/h`, ts: ov.vehicle?.last_updated || '', location: ov.location?.area || '—', color: 'blue' });
  }

  const driverStr = `${ov.vehicle?.driver?.name || 'Driver'} (${ov.vehicle?.driver?.id || 'DRV'})`;
  const activeTripObj = {
    trip_id: vehicleNo === 'TN01SG7859' ? 'TRIP-002' : `TRP-${ov.vehicle?.vehicle_number || vehicleNo}-001`,
    status: ov.telemetry?.speed_kmh > 2 ? 'In Progress' : (vehicleNo === 'TN05AB4567' ? 'Completed' : 'Stopped'),
    trip_start: seed ? demoNowStr((seed.waypoints.length - 1) * 14) : (firstRec?.ts || ov.vehicle?.last_updated || ''),
    running_time: seed ? '1 h 20 m' : durStr,
    distance_km: seed ? 62.4 : Math.round(calcDist * 10) / 10,
    avg_speed: seed ? 48 : avgSpd,
    max_speed: seed ? 64 : maxSpd,
    from_area: seed ? seed.waypoints[0][2].split(',')[0] : ((firstRec?.area && firstRec.area !== '—' ? firstRec.area : ov.location?.area || 'Origin').split(',')[0]),
    to_area: seed ? (vehicleNo === 'TN01SG7859' ? 'Bangalore' : seed.waypoints[seed.waypoints.length - 1][2].split(',')[0]) : ((lastRec?.area && lastRec.area !== '—' ? lastRec.area : 'Destination').split(',')[0]),
    engine_on_time: seed ? '1 h 20 m' : durStr,
    driver: driverStr,
    events: tripEvents,
    route_coordinates: coords,
  };

  const tripsList = [activeTripObj];
  if (seed?.trip1_coordinates?.length) {
    const t1StartTs = demoNowStr(310);
    const t1EndTs = demoNowStr(180);
    tripsList.push({
      trip_id: `TRP-${vehicleNo}-001`,
      status: 'Completed',
      trip_start: t1StartTs,
      trip_end: t1EndTs,
      running_time: '2 h 10 m',
      distance_km: 124.8,
      avg_speed: 47,
      max_speed: 62,
      from_area: 'Koyambedu',
      to_area: 'Vellore Bypass',
      engine_on_time: '2 h 10 m',
      driver: driverStr,
      events: [
        { title: 'Trip Started', badge: null, ts: t1StartTs, location: 'Koyambedu, Chennai', color: 'green' },
        { title: 'In Motion', badge: '56 km/h', ts: demoNowStr(255), location: 'Sriperumbudur, Kanchipuram', color: 'blue' },
        { title: 'Trip Completed', badge: '124.8 km', ts: t1EndTs, location: 'Vellore Bypass, Vellore', color: 'green' },
      ],
      route_coordinates: seed.trip1_coordinates.map((c) => [Number(c[0]), Number(c[1])]),
    });
  }

  const chosenTrip = (tripId && tripsList.find((t) => t.trip_id === tripId)) || activeTripObj;
  const { events: chosenEvents, route_coordinates: chosenCoords, ...chosenMeta } = chosenTrip;

  return {
    vehicle_number: ov.vehicle?.vehicle_number || vehicleNo,
    label: ov.vehicle?.label || 'Commercial Truck',
    status: ov.telemetry?.speed_kmh > 2 ? 'Running' : 'Stopped',
    metrics: {
      current_speed: ov.telemetry?.speed_kmh || 0,
      ignition: ov.telemetry?.ignition || 0,
      fuel_level_pct: ov.telemetry?.fuel_level_percent || 0,
      gps_signal: ov.vehicle?.online ? 'Strong' : 'Weak',
      odometer_km: ov.telemetry?.odometer_km || 0,
      last_update: ov.vehicle?.last_updated || 'Live',
    },
    trip: chosenMeta,
    trips: tripsList,
    live_status: {
      ignition: ov.telemetry?.ignition ? 'ON' : 'OFF',
      engine: ov.telemetry?.ignition ? 'Running' : 'Off',
      gps: ov.vehicle?.online ? 'Strong' : 'Offline',
      fuel_pct: `${Math.round(ov.telemetry?.fuel_level_percent || 0)}%`,
      battery_v: `${ov.telemetry?.external_voltage || 12.6} V`,
      temp: 'Normal',
      elock: 'Closed',
      tpms: 'OK',
    },
    events: chosenEvents,
    route_coordinates: chosenCoords,
  };
}
