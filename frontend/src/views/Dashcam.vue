<template>
  <AppLayout>
    <div class="max-w-7xl mx-auto px-4 sm:px-6 py-5 space-y-5">
      <!-- Top Bar: Vehicle Selector & Status -->
      <div class="bg-[#0f172a] text-white rounded-2xl p-4 sm:p-5 flex flex-wrap items-center justify-between gap-4 shadow-lg">
        <div class="flex items-center gap-3">
          <div class="w-10 h-10 rounded-xl bg-white/10 flex items-center justify-center">
            <i class="pi pi-video text-blue-400 text-lg"></i>
          </div>
          <div>
            <div class="flex items-center gap-2.5">
              <h1 class="text-base sm:text-lg font-black tracking-wide uppercase">
                {{ selectedVehicle?.vehicle_number || 'Dashcam' }}
              </h1>
              <span
                class="px-2 py-0.5 rounded text-[10px] font-black uppercase tracking-wider bg-white/10 text-slate-200"
              >
                Dashcam
              </span>
            </div>
            <div class="flex items-center gap-2 mt-0.5 text-xs font-bold uppercase tracking-wider text-slate-300">
              <span
                class="w-2 h-2 rounded-full"
                :class="isMoving ? 'bg-emerald-400 animate-pulse' : 'bg-rose-500'"
              ></span>
              <span>{{ isMoving ? `MOVING · ${Math.round(selectedVehicle?.speed || 0)} KM/H` : 'STOPPED' }}</span>
              <span v-if="selectedVehicle?.camera_id" class="text-slate-400 font-mono text-[11px]">
                · IMEI {{ selectedVehicle.camera_id }}
              </span>
            </div>
          </div>
        </div>

        <div class="flex items-center gap-2.5">
          <label class="text-[11px] font-bold uppercase tracking-wider text-slate-400">Vehicle</label>
          <select
            v-model="selectedId"
            @change="loadAll()"
            class="bg-slate-800 border border-slate-700 text-white text-xs font-bold rounded-xl px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
          >
            <option v-for="v in camVehicles" :key="v.vehicle_number" :value="v.vehicle_number">
              {{ v.vehicle_number }} {{ v.camera_id ? `(${v.camera_id})` : '' }}
            </option>
          </select>
          <button
            @click="loadAll()"
            class="px-3 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white text-xs font-black uppercase tracking-wider flex items-center gap-1.5 transition"
          >
            <i class="pi pi-refresh text-[11px]" :class="{ 'pi-spin': loading }"></i>
            Refresh
          </button>
        </div>
      </div>

      <!-- Main Grid: Live Feed + History & Recordings -->
      <div class="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        <!-- Left Column: DASHCAM LIVE FEED -->
        <div class="lg:col-span-6 space-y-4">
          <div class="bg-white rounded-2xl border border-slate-200 shadow-sm p-4 flex items-center justify-between">
            <h2 class="text-xs font-black text-slate-800 uppercase tracking-widest">Dashcam Live Feed</h2>
            <span
              v-if="streamUrl && !streamError"
              class="text-[10px] font-black text-emerald-600 uppercase tracking-wider flex items-center gap-1.5"
            >
              <span class="w-2 h-2 bg-emerald-500 rounded-full animate-pulse"></span>
              Connected
            </span>
            <span
              v-else-if="streamLoading"
              class="text-[10px] font-black text-amber-600 uppercase tracking-wider flex items-center gap-1.5"
            >
              <i class="pi pi-spin pi-spinner text-[10px]"></i>
              Connecting...
            </span>
            <span
              v-else
              class="text-[10px] font-black text-rose-600 uppercase tracking-wider flex items-center gap-1.5"
            >
              <span class="w-2 h-2 bg-rose-500 rounded-full"></span>
              Offline
            </span>
          </div>

          <div class="bg-[#0b1120] rounded-2xl border border-slate-800 shadow-xl overflow-hidden h-[540px] relative">
            <div
              v-if="streamLoading"
              class="absolute inset-0 flex flex-col items-center justify-center text-slate-400 gap-3"
            >
              <div class="w-9 h-9 border-2 border-white/20 border-t-white rounded-full animate-spin"></div>
              <span class="text-[11px] font-black uppercase tracking-[0.25em]">Connecting Stream...</span>
            </div>

            <div
              v-else-if="streamError || !streamUrl"
              class="absolute inset-0 flex flex-col items-center justify-center text-slate-400 gap-2 p-6 text-center"
            >
              <i class="pi pi-video text-3xl text-slate-600"></i>
              <p class="text-xs font-black uppercase tracking-widest">{{ streamError || 'No Stream Available' }}</p>
              <button
                @click="fetchLiveStream()"
                class="mt-2 px-4 py-1.5 rounded-lg bg-white/10 hover:bg-white/20 text-white text-[10px] font-black uppercase tracking-wider transition"
              >
                <i class="pi pi-refresh text-[9px] mr-1"></i> Retry
              </button>
            </div>

            <iframe
              v-else
              :src="streamUrl"
              class="w-full h-full border-0"
              allowfullscreen
            ></iframe>
          </div>
        </div>

        <!-- Right Column: DASHCAM EVENT HISTORY & DASHCAM RECORDINGS -->
        <div class="lg:col-span-6 space-y-5">
          <!-- DASHCAM EVENT HISTORY -->
          <div class="bg-white rounded-2xl border border-slate-200 shadow-sm p-4 space-y-3">
            <div class="flex items-center justify-between">
              <h2 class="text-xs font-black text-slate-800 uppercase tracking-widest">Dashcam Event History</h2>
              <button
                @click="fetchAlerts()"
                class="text-[11px] font-bold text-slate-500 hover:text-blue-600 flex items-center gap-1 transition"
              >
                <i class="pi pi-refresh text-[10px]" :class="{ 'pi-spin': alertsLoading }"></i>
                Refresh
              </button>
            </div>

            <div v-if="!alerts.length" class="py-8 text-center text-xs text-slate-400 font-semibold">
              No dashcam events recorded for {{ selectedId || 'this vehicle' }}.
            </div>

            <div v-else class="space-y-2.5 max-h-[260px] overflow-y-auto pr-1">
              <div
                v-for="(al, idx) in alerts"
                :key="al.name || idx"
                class="p-3 rounded-xl border border-slate-100 bg-slate-50/70 hover:bg-slate-50 transition space-y-1.5"
              >
                <div class="flex items-center justify-between gap-2">
                  <span class="px-2 py-0.5 rounded-md border border-amber-300 bg-amber-50 text-amber-800 text-[10px] font-black uppercase tracking-wide">
                    {{ formatAlertType(al.cam_alert_type || al.event_name || al.alert_type || 'Alert') }}
                  </span>
                  <span class="text-[11px] font-bold text-slate-500 whitespace-nowrap">
                    {{ formatShortTime(al.msg_time || al.cam_alert_timestamp) }}
                  </span>
                </div>
                <div class="flex items-center justify-between gap-2 text-[11px] text-slate-500">
                  <span class="flex items-center gap-1 truncate">
                    <i class="pi pi-map-marker text-blue-500 text-[11px] shrink-0"></i>
                    <span class="truncate">{{ al.pos_text || al.address || 'Location unavailable' }}</span>
                  </span>
                  <span class="font-bold text-slate-600 whitespace-nowrap">
                    {{ Math.round(al.speed ?? 0) }} km/h
                  </span>
                </div>
              </div>
            </div>
          </div>

          <!-- DASHCAM RECORDINGS -->
          <div class="bg-white rounded-2xl border border-slate-200 shadow-sm p-4 space-y-3">
            <div class="flex items-center justify-between">
              <h2 class="text-xs font-black text-slate-800 uppercase tracking-widest">Dashcam Recordings</h2>
              <button
                @click="fetchRecordings()"
                class="text-[11px] font-bold text-slate-500 hover:text-blue-600 flex items-center gap-1 transition"
              >
                <i class="pi pi-refresh text-[10px]" :class="{ 'pi-spin': recLoading }"></i>
                Refresh
              </button>
            </div>

            <!-- Inline Video Player when a recording is selected -->
            <div v-if="playingRec" class="rounded-xl border border-blue-200 bg-slate-900 overflow-hidden">
              <div class="px-3 py-2 bg-slate-800 flex items-center justify-between text-white text-[11px] font-bold">
                <span>
                  {{ channelLabel(playingRec.channel) }} · {{ playingRec.started }}
                </span>
                <button @click="playingRec = null" class="text-slate-300 hover:text-white">
                  <i class="pi pi-times"></i>
                </button>
              </div>
              <video
                :src="recordingUrl(playingRec.id)"
                class="w-full aspect-video bg-black"
                controls
                autoplay
                playsinline
              ></video>
            </div>

            <div v-if="!recordings.length" class="py-8 text-center text-xs text-slate-400 font-semibold">
              No saved recordings yet. Use the Record button in the live player to save clips.
            </div>

            <div v-else class="space-y-2.5 max-h-[260px] overflow-y-auto pr-1">
              <div
                v-for="rec in recordings"
                :key="rec.id"
                class="p-3 rounded-xl border border-slate-100 bg-slate-50/70 flex items-center justify-between gap-3"
              >
                <div class="min-w-0">
                  <div class="flex items-center gap-2 flex-wrap">
                    <span class="px-2 py-0.5 rounded bg-slate-200/80 text-slate-800 text-[10px] font-black uppercase tracking-wide">
                      {{ channelLabel(rec.channel) }}
                    </span>
                    <span class="text-[11px] font-bold text-slate-700">{{ rec.seconds || 0 }}s</span>
                    <span class="text-[11px] text-slate-400">{{ formatBytes(rec.bytes) }}</span>
                  </div>
                  <div class="text-xs font-semibold text-slate-500 mt-1">{{ rec.started }}</div>
                </div>

                <div class="flex items-center gap-2 shrink-0">
                  <button
                    @click="playingRec = rec"
                    class="px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-[11px] font-black uppercase tracking-wider flex items-center gap-1.5 transition"
                  >
                    <i class="pi pi-play text-[10px]"></i>
                    Play
                  </button>
                  <a
                    :href="recordingUrl(rec.id)"
                    target="_blank"
                    rel="noopener"
                    title="Open recording in new tab"
                    class="w-8 h-8 rounded-lg border border-slate-200 bg-white hover:bg-slate-100 text-slate-600 flex items-center justify-center transition"
                  >
                    <i class="pi pi-external-link text-xs"></i>
                  </a>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </AppLayout>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue';
import AppLayout from '@/layout/AppLayout.vue';
import { apiClient } from '@/core/api/apiClient';
import { envConfig } from '@/core/config/env.config';

const vehicles = ref([]);
const selectedId = ref('');
const loading = ref(false);

const streamUrl = ref('');
const streamLoading = ref(false);
const streamError = ref('');

const alerts = ref([]);
const alertsLoading = ref(false);

const recordings = ref([]);
const recLoading = ref(false);
const playingRec = ref(null);

const camVehicles = computed(() => {
  const withCam = vehicles.value.filter(v => v.has_camera || v.camera_id);
  return withCam.length ? withCam : vehicles.value;
});

const selectedVehicle = computed(() =>
  vehicles.value.find(v => v.vehicle_number === selectedId.value) || null
);

const isMoving = computed(() => Number(selectedVehicle.value?.speed || 0) > 2);

function apiBase() {
  return (envConfig.apiBaseUrl || '').replace(/\/$/, '');
}

function recordingUrl(id) {
  return `${apiBase()}/iot/jimi/recordings/${encodeURIComponent(id)}`;
}

function channelLabel(ch) {
  return Number(ch) === 2 ? 'CH2 · DRIVER' : 'CH1 · FRONT';
}

function formatBytes(bytes) {
  const b = Number(bytes || 0);
  if (b < 1024) return `${b} B`;
  if (b < 1024 * 1024) return `${Math.round(b / 1024)} KB`;
  return `${(b / (1024 * 1024)).toFixed(1)} MB`;
}

function formatAlertType(raw) {
  return String(raw || '').replace(/_/g, ' ').toUpperCase();
}

function formatShortTime(ts) {
  if (!ts) return '';
  const d = new Date(String(ts).replace(' ', 'T'));
  if (Number.isNaN(d.getTime())) return String(ts);
  return d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short' }) +
    ', ' +
    d.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', hour12: false });
}

async function fetchVehicles() {
  const { data } = await apiClient.get('/api/method/cargoa_transport.api.fleet.get_all_vehicles');
  const list = data?.message?.vehicles || data?.message?.data || data?.message || [];
  vehicles.value = Array.isArray(list) ? list : [];
  if (!selectedId.value && camVehicles.value.length) {
    const preferred = camVehicles.value.find(v => v.vehicle_number === 'TN09BY7788') || camVehicles.value[0];
    selectedId.value = preferred.vehicle_number;
  }
}

async function fetchLiveStream() {
  if (!selectedId.value) return;
  streamLoading.value = true;
  streamError.value = '';
  try {
    const { data } = await apiClient.get('/api/method/cargoa_transport.api.timescale_telemetry.get_live_stream', {
      params: { vehicle_id: selectedId.value }
    });
    const m = data?.message || {};
    if (m.success && m.channel_1) {
      streamUrl.value = `${apiBase()}${m.channel_1}`;
    } else {
      streamUrl.value = '';
      streamError.value = m.error || 'No dashcam stream available';
    }
  } catch (e) {
    streamUrl.value = '';
    streamError.value = 'Failed to connect to dashcam stream';
  } finally {
    streamLoading.value = false;
  }
}

async function fetchAlerts() {
  if (!selectedId.value) return;
  alertsLoading.value = true;
  try {
    const { data } = await apiClient.get('/api/method/cargoa_transport.api.timescale_telemetry.get_cam_alerts', {
      params: { vehicle_id: selectedId.value, limit: 30 }
    });
    alerts.value = data?.message?.data || [];
  } catch {
    alerts.value = [];
  } finally {
    alertsLoading.value = false;
  }
}

async function fetchRecordings() {
  if (!selectedId.value) return;
  recLoading.value = true;
  try {
    const { data } = await apiClient.get('/iot/jimi/recordings', {
      params: { vehicle: selectedId.value }
    });
    recordings.value = data?.recordings || [];
  } catch {
    recordings.value = [];
  } finally {
    recLoading.value = false;
  }
}

async function loadAll() {
  loading.value = true;
  playingRec.value = null;
  await Promise.all([fetchLiveStream(), fetchAlerts(), fetchRecordings()]);
  loading.value = false;
}

onMounted(async () => {
  await fetchVehicles();
  await loadAll();
});
</script>
