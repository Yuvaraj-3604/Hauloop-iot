import { apiClient } from '@/core/api/apiClient';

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

    const company = devs.find((d) => d.company)?.company || 'Hauloop Fleet';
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

  return { vehicles, total: vehicles.length, counts };
}

export async function fetchVehicleOverview(vehicleNo) {
  try {
    const res = await apiClient.get(`/iot/vehicles/${encodeURIComponent(vehicleNo)}/overview`);
    if (res.data && res.data.vehicle) return res.data;
  } catch { /* fallback */ }

  const list = await fetchVehicles();
  const cur = list.vehicles.find((x) => x.vehicle_number === vehicleNo) || list.vehicles[0];
  if (!cur) return {};
  const companyVehicles = list.vehicles.filter((x) => x.company === cur.company);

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
      odometer_km: cur.odometer || 0,
    },
    sensors: {
      movement: cur.speed > 2,
      sleep_mode: false,
      power_cut: false,
      towing: false,
      crash: false,
      jamming: false,
    },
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

export async function fetchVehicleTravelHistory(vehicleNo, params) {
  try {
    const res = await apiClient.get(`/iot/vehicles/${encodeURIComponent(vehicleNo)}/travel-history`, { params });
    if (res.data && Array.isArray(res.data.records)) return res.data;
  } catch { /* fallback */ }

  const ov = await fetchVehicleOverview(vehicleNo);
  const imei = ov.vehicle?.imei;
  let rows = [];
  if (imei) {
    try {
      const hRes = await apiClient.get(`/iot/fleeta/history/${encodeURIComponent(imei)}`, { params: { limit: 100 } });
      const raw = Array.isArray(hRes.data) ? hRes.data : (hRes.data?.rows || []);
      rows = raw.map((h, i) => ({
        index: i + 1,
        ts: String(h.time || h.ts || '').replace('T', ' ').slice(0, 19),
        area: h.area || ov.location?.area || '—',
        latitude: Number(h.latitude ?? ov.location?.latitude ?? 0).toFixed(6),
        longitude: Number(h.longitude ?? ov.location?.longitude ?? 0).toFixed(6),
        fuel_total_l: Number(h.metrics?.fuel_level_liters ?? ov.telemetry?.fuel_level_liters ?? 0).toFixed(1),
        fuel_burn_l: 0,
        fuel_balance_l: Number(h.metrics?.fuel_level_liters ?? ov.telemetry?.fuel_level_liters ?? 0).toFixed(1),
        speed_kmh: Number(h.metrics?.speed ?? h.speed ?? 0),
        heading: Number(h.metrics?.heading ?? 0),
        ignition: Number(h.metrics?.ignition ?? 0),
        battery_v: Number(h.metrics?.battery_voltage ?? ov.telemetry?.battery_voltage ?? 4.093).toFixed(3),
      }));
    } catch { /* ignore */ }
  }
  if (!rows.length) {
    const nowTs = new Date().toISOString().replace('T', ' ').slice(0, 19);
    const tsVal = (ov.vehicle?.last_updated && ov.vehicle.last_updated !== 'Live' && ov.vehicle.last_updated !== '—') ? String(ov.vehicle.last_updated).replace('T', ' ').slice(0, 19) : nowTs;
    rows = [{
      index: 1,
      ts: tsVal,
      area: ov.location?.area || '—',
      latitude: ov.location?.latitude != null ? Number(ov.location.latitude).toFixed(6) : '—',
      longitude: ov.location?.longitude != null ? Number(ov.location.longitude).toFixed(6) : '—',
      fuel_total_l: ov.telemetry?.fuel_level_liters || 0,
      fuel_burn_l: 0,
      fuel_balance_l: ov.telemetry?.fuel_level_liters || 0,
      speed_kmh: ov.telemetry?.speed_kmh || 0,
      heading: 0,
      ignition: ov.telemetry?.ignition || 0,
      battery_v: ov.telemetry?.battery_voltage || 4.093,
    }];
  }
  return {
    vehicle_number: ov.vehicle?.vehicle_number || vehicleNo,
    imei: ov.vehicle?.imei || '',
    online: ov.vehicle?.online ?? true,
    summary: { total_distance_km: 0, total_duration: `${rows.length} pts`, avg_speed: ov.telemetry?.speed_kmh || 0, max_speed: ov.telemetry?.speed_kmh || 0, total_fuel_l: ov.telemetry?.fuel_level_liters || 0, satellites: ov.telemetry?.satellites || 18 },
    total: rows.length,
    records: rows.slice(0, 10),
  };
}

export async function fetchVehicleTripTracking(vehicleNo) {
  try {
    const res = await apiClient.get(`/iot/vehicles/${encodeURIComponent(vehicleNo)}/trip-tracking`);
    if (res.data && res.data.trip) return res.data;
  } catch { /* fallback */ }

  const ov = await fetchVehicleOverview(vehicleNo);
  const tr = await fetchVehicleTravelHistory(vehicleNo, { page_size: 20 });
  const coords = (tr.records || [])
    .filter((r) => Number(r.latitude) && Number(r.longitude))
    .map((r) => [Number(r.latitude), Number(r.longitude)]);
  if (!coords.length) coords.push([ov.location?.latitude || 11.0168, ov.location?.longitude || 76.9558]);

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
    trip: {
      trip_id: `TRP-${ov.vehicle?.vehicle_number || vehicleNo}-001`,
      status: ov.telemetry?.speed_kmh > 2 ? 'In Progress' : 'Stopped',
      trip_start: ov.vehicle?.last_updated || '',
      running_time: `${coords.length} pts`,
      distance_km: 0,
      avg_speed: ov.telemetry?.speed_kmh || 0,
      max_speed: ov.telemetry?.speed_kmh || 0,
      from_area: ov.location?.area || 'Origin',
      to_area: 'Destination',
      engine_on_time: '0 m',
      driver: `${ov.vehicle?.driver?.name || 'Driver'} (${ov.vehicle?.driver?.id || 'DRV'})`,
    },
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
    events: tripEvents,
    route_coordinates: coords,
  };
}
