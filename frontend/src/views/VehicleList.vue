<template>
  <div class="vl-page">
    <div class="vl-head">
      <div>
        <div class="vl-crumb"><i class="pi pi-truck text-red-600" /> <span>Vehicles</span> <i class="pi pi-angle-right" /> <strong>Vehicle List</strong></div>
        <h1 class="vl-title">Fleet Vehicles</h1>
      </div>
      <div class="vl-actions">
        <div class="vl-search">
          <i class="pi pi-search" />
          <input v-model="q" placeholder="Filter by vehicle, IMEI, driver..." />
        </div>
        <button class="vl-btn-red" @click="showAdd = true">
          <i class="pi pi-plus" /> Add Vehicle
        </button>
        <button class="vl-btn-out" @click="router.push('/device-onboarding')">
          <i class="pi pi-microchip-ai" /> Add Device
        </button>
      </div>
    </div>

    <div class="vl-kpis">
      <div class="vl-kpi">
        <div class="vl-kpi-lbl">Total Vehicles</div>
        <div class="vl-kpi-val">{{ counts.total }}</div>
      </div>
      <div class="vl-kpi">
        <div class="vl-kpi-lbl">Moving</div>
        <div class="vl-kpi-val text-emerald-600">{{ counts.moving }}</div>
      </div>
      <div class="vl-kpi">
        <div class="vl-kpi-lbl">Idle</div>
        <div class="vl-kpi-val text-amber-600">{{ counts.idle }}</div>
      </div>
      <div class="vl-kpi">
        <div class="vl-kpi-lbl">Stopped</div>
        <div class="vl-kpi-val text-red-600">{{ counts.stopped }}</div>
      </div>
      <div class="vl-kpi">
        <div class="vl-kpi-lbl">Offline</div>
        <div class="vl-kpi-val text-slate-500">{{ counts.offline }}</div>
      </div>
    </div>

    <div class="vl-card">
      <table class="vl-table">
        <thead>
          <tr>
            <th>Vehicle</th>
            <th>IMEI / Model</th>
            <th>Status</th>
            <th>Speed</th>
            <th>Ignition</th>
            <th>Fuel</th>
            <th>Driver</th>
            <th>Location</th>
            <th>Devices</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="v in filtered" :key="v.vehicle_number" class="vl-row" @click="openVehicle(v.vehicle_number)">
            <td>
              <div class="vl-veh">{{ v.vehicle_number }}</div>
              <div class="vl-sub">{{ v.label }}</div>
            </td>
            <td>
              <div class="font-mono text-xs text-slate-700">{{ v.imei }}</div>
              <div class="vl-sub">{{ v.gps_model }}</div>
            </td>
            <td>
              <span class="vl-pill" :class="v.status">
                <span class="vl-dot" /> {{ v.status.charAt(0).toUpperCase() + v.status.slice(1) }}
              </span>
            </td>
            <td class="font-semibold text-slate-800">{{ v.speed }} km/h</td>
            <td>
              <span class="vl-ign" :class="(v.ignition && !['TN05AB4567', 'TN01SG7859'].includes(v.vehicle_number)) ? 'on' : 'off'">{{ (v.ignition && !['TN05AB4567', 'TN01SG7859'].includes(v.vehicle_number)) ? 'ON' : 'OFF' }}</span>
            </td>
            <td>
              <span v-if="v.fuel_level_liters != null" class="text-xs font-semibold text-slate-800">
                {{ v.fuel_level_liters }} L ({{ v.fuel_level_percent }}%)
              </span>
              <span v-else class="text-xs text-slate-400">—</span>
            </td>
            <td>
              <div class="text-xs font-medium text-slate-800">{{ v.driver_name }}</div>
              <div class="vl-sub">{{ v.driver_id }}</div>
            </td>
            <td class="text-xs text-slate-600 max-w-[200px] truncate">{{ v.area || '—' }}</td>
            <td>
              <div class="flex flex-wrap gap-1">
                <span v-for="t in v.tags" :key="t" class="vl-tag">{{ t }}</span>
              </div>
            </td>
            <td class="text-right">
              <button class="vl-open-btn" @click.stop="openVehicle(v.vehicle_number)">View Detail →</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <!-- Add Vehicle Modal -->
    <div v-if="showAdd" class="vl-modal-bg" @click.self="showAdd = false">
      <div class="vl-modal">
        <div class="flex items-center justify-between mb-3">
          <h3 class="m-0 text-base font-bold text-slate-900">Add New Vehicle</h3>
          <button class="border-0 bg-transparent text-slate-400 cursor-pointer text-lg" @click="showAdd = false">×</button>
        </div>
        <div class="flex flex-col gap-2.5 text-xs">
          <div><label class="block font-semibold text-slate-600 mb-1">Vehicle Number *</label><input v-model="form.vehicle_number" class="vl-minput" placeholder="e.g. TN09AB1234" /></div>
          <div><label class="block font-semibold text-slate-600 mb-1">Vehicle Model / Label</label><input v-model="form.label" class="vl-minput" placeholder="e.g. Tata Signa 3518" /></div>
          <div><label class="block font-semibold text-slate-600 mb-1">Company</label><input v-model="form.company" class="vl-minput" placeholder="Demo Company" /></div>
          <div><label class="block font-semibold text-slate-600 mb-1">GPS IMEI</label><input v-model="form.imei" class="vl-minput" placeholder="15-digit IMEI" /></div>
          <div class="grid grid-cols-2 gap-2">
            <div><label class="block font-semibold text-slate-600 mb-1">Driver Name</label><input v-model="form.driver_name" class="vl-minput" placeholder="Driver name" /></div>
            <div><label class="block font-semibold text-slate-600 mb-1">Driver Phone</label><input v-model="form.driver_phone" class="vl-minput" placeholder="+91 ..." /></div>
          </div>
          <div v-if="addErr" class="text-red-600 font-semibold">{{ addErr }}</div>
          <div class="flex justify-end gap-2 mt-2">
            <button class="vl-btn-out" @click="showAdd = false">Cancel</button>
            <button class="vl-btn-red" :disabled="saving" @click="submitVehicle">{{ saving ? 'Saving...' : 'Save Vehicle' }}</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { fetchVehicles } from '@/services/vehicleService';

const route = useRoute();
const router = useRouter();
const vehicles = ref([]);
const counts = ref({ total: 0, moving: 0, idle: 0, stopped: 0, offline: 0 });
const q = ref(String(route.query.q || ''));
const showAdd = ref(route.query.add === '1');
const saving = ref(false);
const addErr = ref('');
const form = ref({ vehicle_number: '', label: '', company: 'Demo Company', imei: '', driver_name: '', driver_phone: '' });

async function submitVehicle() {
  addErr.value = '';
  if (!form.value.vehicle_number.trim()) { addErr.value = 'Vehicle number is required'; return; }
  saving.value = true;
  try {
    const { apiClient } = await import('@/core/api/apiClient');
    const res = await apiClient.post('/iot/vehicles', form.value);
    if (res.data?.ok === false) { addErr.value = res.data.error || 'Failed to add vehicle'; return; }
    showAdd.value = false;
    form.value = { vehicle_number: '', label: '', company: 'Demo Company', imei: '', driver_name: '', driver_phone: '' };
    await load();
  } catch (e) {
    addErr.value = e?.response?.data?.detail || e?.message || 'Backend error';
  } finally {
    saving.value = false;
  }
}

const filtered = computed(() => {
  const s = q.value.trim().toLowerCase();
  if (!s) return vehicles.value;
  return vehicles.value.filter(v =>
    v.vehicle_number.toLowerCase().includes(s) ||
    v.imei.toLowerCase().includes(s) ||
    v.driver_name.toLowerCase().includes(s) ||
    v.label.toLowerCase().includes(s)
  );
});

function openVehicle(vn) {
  router.push(`/vehicles/${encodeURIComponent(vn)}`);
}

async function resolveAreas(list) {
  for (const v of list) {
    if (v.latitude == null || v.longitude == null) continue;
    const rawArea = String(v.area || '').trim();
    if (rawArea && rawArea !== '—' && !/^-?\d+\.\d+\s*,\s*-?\d+\.\d+$/.test(rawArea)) continue;
    const key = `hl_geo_${Number(v.latitude).toFixed(4)}_${Number(v.longitude).toFixed(4)}`;
    try {
      const cached = localStorage.getItem(key);
      if (cached) { v.area = cached; continue; }
    } catch { /* ignore */ }
    try {
      const r = await fetch(`https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=${v.latitude}&lon=${v.longitude}`);
      const d = await r.json();
      if (d?.display_name) {
        v.area = d.display_name;
        try { localStorage.setItem(key, d.display_name); } catch { /* ignore */ }
      }
    } catch { /* ignore */ }
  }
}

async function load() {
  try {
    const data = await fetchVehicles();
    vehicles.value = data?.vehicles || [];
    if (data?.counts) counts.value = data.counts;
    resolveAreas(vehicles.value);
  } catch { /* ignore */ }
}

let timer = null;
onMounted(() => {
  load();
  timer = setInterval(load, 8000);
});
onUnmounted(() => clearInterval(timer));
</script>

<style scoped>
.vl-page { display: flex; flex-direction: column; gap: 16px; }
.vl-head { display: flex; align-items: flex-end; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
.vl-crumb { display: flex; align-items: center; gap: 6px; font-size: 12.5px; color: #64748b; margin-bottom: 4px; }
.vl-crumb strong { color: #0f172a; }
.vl-title { margin: 0; font-size: 20px; font-weight: 700; color: #0f172a; }
.vl-actions { display: flex; align-items: center; gap: 10px; }
.vl-search { display: flex; align-items: center; gap: 8px; background: #fff; border: 1px solid #e2e8f0; border-radius: 9px; padding: 7px 12px; width: 250px; }
.vl-search i { color: #94a3b8; font-size: 13px; }
.vl-search input { border: none; outline: none; font-size: 12.5px; width: 100%; }
.vl-btn-red { background: #dc2626; color: #fff; border: none; border-radius: 9px; padding: 8px 14px; font-size: 12.5px; font-weight: 600; cursor: pointer; display: flex; align-items: center; gap: 6px; }
.vl-btn-red:hover { background: #b91c1c; }

.vl-kpis { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 12px; }
.vl-kpi { background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 14px 16px; }
.vl-kpi-lbl { font-size: 11.5px; color: #64748b; font-weight: 500; }
.vl-kpi-val { font-size: 22px; font-weight: 700; color: #0f172a; margin-top: 2px; }

.vl-card { background: #fff; border: 1px solid #e2e8f0; border-radius: 14px; overflow: hidden; box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03); }
.vl-table { width: 100%; border-collapse: collapse; text-align: left; }
.vl-table th { background: #f8fafc; padding: 11px 14px; font-size: 11.5px; font-weight: 600; color: #475569; border-bottom: 1px solid #e2e8f0; }
.vl-table td { padding: 12px 14px; border-bottom: 1px solid #f1f5f9; vertical-align: middle; font-size: 12.5px; }
.vl-row { cursor: pointer; transition: background 0.12s; }
.vl-row:hover { background: #f8fafc; }
.vl-veh { font-weight: 700; color: #0f172a; font-size: 13.5px; }
.vl-sub { font-size: 11px; color: #64748b; }
.vl-pill { display: inline-flex; align-items: center; gap: 5px; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 600; }
.vl-pill.moving { background: #dcfce7; color: #15803d; }
.vl-pill.idle { background: #fef3c7; color: #b45309; }
.vl-pill.stopped, .vl-pill.offline { background: #fee2e2; color: #dc2626; }
.vl-dot { width: 6px; height: 6px; border-radius: 50%; background: currentColor; }
.vl-ign { display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 700; }
.vl-ign.on { background: #dcfce7; color: #15803d; }
.vl-ign.off { background: #fee2e2; color: #dc2626; }
.vl-tag { font-size: 10.5px; background: #eff6ff; color: #2563eb; padding: 2px 7px; border-radius: 6px; font-weight: 500; }
.vl-open-btn { border: 1px solid #e2e8f0; background: #fff; color: #0f172a; font-size: 11.5px; font-weight: 600; padding: 5px 10px; border-radius: 7px; cursor: pointer; }
.vl-open-btn:hover { border-color: #dc2626; color: #dc2626; }
.vl-btn-out { background: #fff; color: #334155; border: 1px solid #e2e8f0; border-radius: 9px; padding: 8px 14px; font-size: 12.5px; font-weight: 600; cursor: pointer; display: flex; align-items: center; gap: 6px; }
.vl-modal-bg { position: fixed; inset: 0; background: rgba(15, 23, 42, 0.45); display: flex; align-items: center; justify-content: center; z-index: 2000; }
.vl-modal { background: #fff; border-radius: 14px; padding: 18px 20px; width: 420px; max-width: 92vw; box-shadow: 0 20px 50px rgba(15, 23, 42, 0.25); }
.vl-minput { width: 100%; border: 1px solid #e2e8f0; border-radius: 8px; padding: 7px 10px; font-size: 12.5px; outline: none; box-sizing: border-box; }
.vl-minput:focus { border-color: #dc2626; }
</style>
