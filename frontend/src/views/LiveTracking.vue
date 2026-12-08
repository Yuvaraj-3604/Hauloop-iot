<template>
  <div class="lt-page">
    <!-- Top Header + Small Status Boxes -->
    <div class="lt-top">
      <div class="lt-head-left">
        <div class="lt-crumb"><i class="pi pi-map-marker text-red-600" /> <strong>Live Tracking</strong></div>
        <div class="lt-sub">Real-time fleet map (Google Maps via Leaflet) — click any vehicle to open Vehicle Details</div>
      </div>

      <!-- Small Status Boxes: All / Moving / Idle / Stopped / Offline -->
      <div class="lt-boxes">
        <button
          v-for="b in statusBoxes"
          :key="b.key"
          class="lt-box"
          :class="[b.cls, { active: statusFilter === b.key }]"
          @click="statusFilter = b.key"
        >
          <span class="lt-box-dot" />
          <div class="lt-box-meta">
            <span class="lt-box-val">{{ b.count }}</span>
            <span class="lt-box-lbl">{{ b.label }}</span>
          </div>
        </button>
      </div>
    </div>

    <!-- Split Layout: Vehicle List + Google-Tile Leaflet Map -->
    <div class="lt-body">
      <!-- Left Vehicle List -->
      <div class="lt-list-card">
        <div class="lt-search">
          <i class="pi pi-search" />
          <input v-model="search" placeholder="Search vehicle, company, IMEI..." />
        </div>

        <div class="lt-list">
          <div
            v-for="v in filteredVehicles"
            :key="v.vehicle_number"
            class="lt-vrow"
            @click="openVehicle(v.vehicle_number)"
          >
            <div class="lt-vrow-top">
              <div>
                <div class="lt-vno">{{ v.vehicle_number }}</div>
                <div class="lt-vcomp">{{ v.company }} · {{ v.label }}</div>
              </div>
              <span class="lt-st-pill" :class="v.status">{{ statusLabel(v.status) }}</span>
            </div>
            <div class="lt-vrow-bot">
              <span><i class="pi pi-gauge" /> {{ v.speed }} km/h</span>
              <span><i class="pi pi-power-off" /> {{ v.ignition ? 'ON' : 'OFF' }}</span>
              <span class="truncate max-w-[130px]"><i class="pi pi-map-marker" /> {{ v.area || '—' }}</span>
            </div>
          </div>
          <div v-if="!filteredVehicles.length" class="text-center text-xs text-slate-400 py-8">
            No vehicles match this filter.
          </div>
        </div>
      </div>

      <!-- Right Map -->
      <div class="lt-map-card">
        <div class="lt-map-toolbar">
          <div class="lt-map-layers">
            <button
              v-for="m in mapLayers"
              :key="m.key"
              class="lt-layer-btn"
              :class="{ active: mapType === m.key }"
              @click="switchLayer(m.key)"
            >{{ m.label }}</button>
          </div>
          <span class="lt-live-pill"><span class="lt-pulse" /> Live ({{ filteredVehicles.length }} vehicles)</span>
        </div>
        <div ref="mapEl" class="lt-map" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue';
import { useRouter } from 'vue-router';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { fetchVehicles } from '@/services/vehicleService';

const router = useRouter();
const vehicles = ref([]);
const counts = ref({ total: 0, moving: 0, idle: 0, stopped: 0, offline: 0 });
const statusFilter = ref('all');
const search = ref('');
const mapType = ref('m');
const mapEl = ref(null);

let map = null;
let tileLayer = null;
let markersLayer = null;
let fittedOnce = false;

const mapLayers = [
  { key: 'm', label: 'Google Streets' },
  { key: 'y', label: 'Google Hybrid' },
  { key: 's', label: 'Google Satellite' },
];

const statusBoxes = computed(() => [
  { key: 'all', label: 'All', count: counts.value.total, cls: 'all' },
  { key: 'moving', label: 'Moving', count: counts.value.moving, cls: 'moving' },
  { key: 'idle', label: 'Idle', count: counts.value.idle, cls: 'idle' },
  { key: 'stopped', label: 'Stopped', count: counts.value.stopped, cls: 'stopped' },
  { key: 'offline', label: 'Offline', count: counts.value.offline, cls: 'offline' },
]);

const filteredVehicles = computed(() => {
  const q = search.value.trim().toLowerCase();
  return vehicles.value.filter((v) => {
    if (statusFilter.value !== 'all' && v.status !== statusFilter.value) return false;
    if (!q) return true;
    return (
      v.vehicle_number.toLowerCase().includes(q) ||
      (v.company || '').toLowerCase().includes(q) ||
      (v.imei || '').toLowerCase().includes(q) ||
      (v.area || '').toLowerCase().includes(q)
    );
  });
});

function statusLabel(s) {
  return { moving: 'Moving', idle: 'Idle', stopped: 'Stopped', offline: 'Offline' }[s] || s;
}

function openVehicle(vn) {
  router.push(`/vehicles/${encodeURIComponent(vn)}`);
}

function googleTileUrl(lyrs) {
  return `https://mt1.google.com/vt/lyrs=${lyrs}&x={x}&y={y}&z={z}`;
}

function switchLayer(lyrs) {
  mapType.value = lyrs;
  if (!map) return;
  if (tileLayer) map.removeLayer(tileLayer);
  tileLayer = L.tileLayer(googleTileUrl(lyrs), {
    maxZoom: 20,
  }).addTo(map);
}

function statusColor(s) {
  return { moving: '#16a34a', idle: '#f59e0b', stopped: '#ef4444', offline: '#64748b' }[s] || '#2563eb';
}

function truckIcon(color) {
  return L.divIcon({
    className: '',
    iconSize: [34, 34],
    iconAnchor: [17, 17],
    html: `<div style="width:34px;height:34px;border-radius:9999px;background:${color};border:2.5px solid #ffffff;box-shadow:0 3px 8px rgba(15,23,42,0.35);display:flex;align-items:center;justify-content:center;"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#ffffff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2"/><path d="M15 18H9"/><path d="M19 18h2a1 1 0 0 0 1-1v-3.65a1 1 0 0 0-.22-.624l-3.48-4.35A1 1 0 0 0 17.52 8H14"/><circle cx="17" cy="18" r="2"/><circle cx="7" cy="18" r="2"/></svg></div>`,
  });
}

function renderMap() {
  if (!mapEl.value) return;
  if (!map) {
    map = L.map(mapEl.value, { zoomControl: true, attributionControl: false }).setView([11.0168, 76.9558], 7);
    tileLayer = L.tileLayer(googleTileUrl(mapType.value), {
      maxZoom: 20,
    }).addTo(map);
    markersLayer = L.layerGroup().addTo(map);
  }
  markersLayer.clearLayers();
  const bounds = [];
  for (const v of filteredVehicles.value) {
    if (v.latitude == null || v.longitude == null) continue;
    const latlng = [Number(v.latitude), Number(v.longitude)];
    bounds.push(latlng);
    const col = statusColor(v.status);
    const marker = L.marker(latlng, { icon: truckIcon(col) }).addTo(markersLayer);

    marker.bindTooltip(`${v.vehicle_number} (${statusLabel(v.status)} · ${v.speed} km/h)`, { direction: 'top' });
    marker.on('click', () => openVehicle(v.vehicle_number));
  }
  if (!fittedOnce && bounds.length === 1) {
    map.setView(bounds[0], 13);
    fittedOnce = true;
  } else if (!fittedOnce && bounds.length > 1) {
    map.fitBounds(bounds, { padding: [40, 40] });
    fittedOnce = true;
  }
}

async function load() {
  try {
    const data = await fetchVehicles();
    vehicles.value = data?.vehicles || [];
    if (data?.counts) counts.value = data.counts;
  } catch { /* ignore */ }
  renderMap();
}

watch(filteredVehicles, renderMap);

let timer = null;
onMounted(() => {
  renderMap();
  load();
  timer = setInterval(load, 6000);
});
onUnmounted(() => {
  clearInterval(timer);
  map?.remove();
});
</script>

<style scoped>
.lt-page { display: flex; flex-direction: column; gap: 12px; height: calc(100vh - 96px); }
.lt-top { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
.lt-crumb { display: flex; align-items: center; gap: 6px; font-size: 15px; color: #0f172a; }
.lt-sub { font-size: 11.5px; color: #64748b; margin-top: 2px; }

.lt-boxes { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.lt-box { display: flex; align-items: center; gap: 8px; background: #fff; border: 1px solid #e2e8f0; border-radius: 10px; padding: 7px 12px; cursor: pointer; transition: all 0.15s; min-width: 92px; }
.lt-box:hover { border-color: #94a3b8; }
.lt-box.active { border-color: #dc2626; box-shadow: 0 2px 8px rgba(220, 38, 38, 0.16); background: #fff5f5; }
.lt-box-dot { width: 9px; height: 9px; border-radius: 50%; flex-shrink: 0; }
.lt-box.all .lt-box-dot { background: #2563eb; }
.lt-box.moving .lt-box-dot { background: #16a34a; }
.lt-box.idle .lt-box-dot { background: #f59e0b; }
.lt-box.stopped .lt-box-dot { background: #ef4444; }
.lt-box.offline .lt-box-dot { background: #64748b; }
.lt-box-meta { display: flex; flex-direction: column; align-items: flex-start; line-height: 1.1; }
.lt-box-val { font-size: 15px; font-weight: 800; color: #0f172a; }
.lt-box-lbl { font-size: 10.5px; color: #64748b; font-weight: 600; }

.lt-body { flex: 1; min-height: 0; display: grid; grid-template-columns: 330px 1fr; gap: 12px; }
.lt-list-card { background: #fff; border: 1px solid #e2e8f0; border-radius: 14px; padding: 10px; display: flex; flex-direction: column; gap: 8px; min-height: 0; }
.lt-search { display: flex; align-items: center; gap: 8px; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 9px; padding: 7px 10px; }
.lt-search i { color: #94a3b8; font-size: 12px; }
.lt-search input { border: none; background: transparent; outline: none; font-size: 12px; width: 100%; }

.lt-list { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 6px; padding-right: 2px; }
.lt-vrow { border: 1px solid #f1f5f9; border-radius: 10px; padding: 9px 11px; cursor: pointer; transition: all 0.12s; background: #fff; }
.lt-vrow:hover { border-color: #dc2626; background: #fffafa; }
.lt-vrow-top { display: flex; align-items: flex-start; justify-content: space-between; gap: 8px; }
.lt-vno { font-size: 13px; font-weight: 800; color: #0f172a; }
.lt-vcomp { font-size: 10.5px; color: #64748b; }
.lt-vrow-bot { display: flex; align-items: center; gap: 10px; margin-top: 6px; font-size: 11px; color: #475569; }
.lt-vrow-bot i { font-size: 10px; color: #94a3b8; }

.lt-st-pill { font-size: 10.5px; font-weight: 700; padding: 2px 8px; border-radius: 999px; white-space: nowrap; }
.lt-st-pill.moving { background: #dcfce7; color: #15803d; }
.lt-st-pill.idle { background: #fef3c7; color: #b45309; }
.lt-st-pill.stopped, .lt-st-pill.offline { background: #fee2e2; color: #dc2626; }

.lt-map-card { position: relative; background: #fff; border: 1px solid #e2e8f0; border-radius: 14px; overflow: hidden; display: flex; flex-direction: column; }
.lt-map-toolbar { position: absolute; top: 10px; left: 54px; right: 12px; z-index: 500; display: flex; align-items: center; justify-content: space-between; pointer-events: none; }
.lt-map-layers { display: flex; gap: 4px; background: rgba(255, 255, 255, 0.95); padding: 3px; border-radius: 9px; border: 1px solid #e2e8f0; pointer-events: auto; box-shadow: 0 2px 8px rgba(15, 23, 42, 0.1); }
.lt-layer-btn { border: none; background: transparent; padding: 4px 10px; border-radius: 6px; font-size: 11px; font-weight: 600; color: #475569; cursor: pointer; }
.lt-layer-btn.active { background: #dc2626; color: #fff; }
.lt-live-pill { background: rgba(255, 255, 255, 0.95); border: 1px solid #e2e8f0; border-radius: 999px; padding: 4px 10px; font-size: 11px; font-weight: 700; color: #0f172a; display: inline-flex; align-items: center; gap: 6px; box-shadow: 0 2px 8px rgba(15, 23, 42, 0.1); }
.lt-pulse { width: 7px; height: 7px; border-radius: 50%; background: #16a34a; }
.lt-map { flex: 1; width: 100%; height: 100%; z-index: 1; }

@media (max-width: 960px) {
  .lt-body { grid-template-columns: 1fr; }
}
</style>
