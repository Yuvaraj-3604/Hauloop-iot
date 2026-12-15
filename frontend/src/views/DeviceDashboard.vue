<template>
  <main class="hd">
    <h2><i class="pi pi-mobile text-red-600" /> Devices</h2>
    <div class="hd-layout">
      <aside class="hd-filter">
        <h3>Filter Devices</h3>
        <div class="hd-search">
          <i class="pi pi-search text-slate-400" />
          <input v-model="draft.q" aria-label="Search devices" placeholder="Search by Device ID, IMEI, SIM..." />
        </div>

        <fieldset>
          <legend>Device Type</legend>
          <label v-for="t in deviceTypes" :key="t">
            <input type="checkbox" :value="t" v-model="draft.types" />
            {{ t }} ({{ data.filter((d) => d.type === t).length }})
          </label>
        </fieldset>

        <fieldset>
          <legend>Status</legend>
          <label v-for="st in deviceStates" :key="st">
            <input type="checkbox" :value="st" v-model="draft.states" />
            {{ st }} ({{ data.filter((d) => d.status === st).length }})
          </label>
        </fieldset>

        <fieldset>
          <legend>Installation</legend>
          <label v-for="inst in ['Installed', 'Not Installed']" :key="inst">
            <input type="checkbox" :value="inst" v-model="draft.installation" />
            {{ inst }} ({{ data.filter((d) => d.installed === (inst === 'Installed')).length }})
          </label>
        </fieldset>

        <label>
          Company / Fleet
          <select v-model="draft.company">
            <option value="">All Companies</option>
            <option v-for="c in companies" :key="c" :value="c">{{ c }}</option>
          </select>
        </label>

        <div class="hd-filterbuttons">
          <button type="button" class="hd-primary" @click="applyFilters"><i class="pi pi-filter" /> Apply Filters</button>
          <button type="button" @click="resetFilters"><i class="pi pi-refresh" /> Reset</button>
        </div>
      </aside>

      <section class="hd-main">
        <div class="hd-stats">
          <div class="hd-stat blue"><i class="pi pi-mobile" /><strong>{{ stats.total }}</strong><span>Total Devices</span></div>
          <div class="hd-stat green"><i class="pi pi-wifi" /><strong>{{ stats.online }}</strong><span>Online</span><small>{{ pct(stats.online) }}% of devices</small></div>
          <div class="hd-stat amber"><i class="pi pi-exclamation-triangle" /><strong>{{ stats.warning }}</strong><span>Warning</span><small>{{ pct(stats.warning) }}% of devices</small></div>
          <div class="hd-stat red"><i class="pi pi-times-circle" /><strong>{{ stats.offline }}</strong><span>Offline</span><small>{{ pct(stats.offline) }}% of devices</small></div>
          <div class="hd-stat gray"><i class="pi pi-power-off" /><strong>{{ stats.inactive }}</strong><span>Inactive</span><small>{{ pct(stats.inactive) }}% of devices</small></div>
          <div class="hd-stat purple"><i class="pi pi-share-alt" /><strong>{{ stats.health }}%</strong><span>Device Health</span></div>
        </div>

        <div class="hd-toolbar">
          <nav>
            <button
              v-for="t in tabs"
              :key="t"
              type="button"
              :class="{ active: tab === t }"
              @click="tab = t; page = 1"
            >{{ t }}{{ t === 'All Devices' ? ` (${stats.total})` : t === 'Alerts' ? ` (${stats.warning + stats.offline})` : '' }}</button>
          </nav>
          <div class="hd-tools">
            <button type="button" aria-label="Grid view" :class="{ active: view === 'grid' }" @click="view = 'grid'"><i class="pi pi-th-large" /></button>
            <button type="button" aria-label="List view" :class="{ active: view === 'list' }" @click="view = 'list'"><i class="pi pi-list" /></button>
            <select v-model="sort" aria-label="Sort devices" @change="page = 1">
              <option value="newest">Last Updated ↓</option>
              <option value="oldest">Last Updated ↑</option>
              <option value="name">Device ID</option>
            </select>
            <button type="button" :disabled="!filteredRows.length" @click="exportCSV"><i class="pi pi-download" /> Export</button>
            <button type="button" class="hd-primary" @click="openAdd"><i class="pi pi-plus" /> Add Device</button>
          </div>
        </div>

        <section class="hd-results">
          <header>
            <div>
              <h3>{{ tab === 'All Devices' ? 'All Registered Devices' : tab }}</h3>
              <small>{{ filteredRows.length }} devices • {{ filteredRows.filter((d) => d.status === 'Online').length }} online</small>
            </div>
            <button type="button" :disabled="busy" @click="loadDevices"><i class="pi pi-refresh" /> {{ busy ? 'Loading…' : 'Refresh' }}</button>
          </header>

          <div v-if="view === 'grid' && tab !== 'SIM & Network'" class="hd-cards">
            <button v-for="d in pagedRows" :key="d.id" type="button" class="hd-device" @click="modal = d">
              <div class="hd-cardtop">
                <img :src="typeImage(d.type)" alt="" />
                <span :class="['hd-status', d.status.toLowerCase()]">● {{ d.status }}</span>
              </div>
              <strong>{{ d.id }}</strong>
              <small>{{ d.type }}</small>
              <b class="hd-vehicle"><i class="pi pi-truck" /> {{ d.vehicle || '—' }}</b>
              <div class="hd-meta">
                <span>IMEI</span><span>{{ d.imei || 'N/A' }}</span>
                <span>Last Update</span><span>{{ formatDate(d.updated) }}</span>
              </div>
              <div class="hd-foot">
                <span>{{ d.type.split(' ')[0] }}</span>
                <i class="pi pi-wifi" :style="{ color: d.status === 'Online' ? '#16a34a' : '#8891a1' }" />
                <span>{{ d.voltage == null ? '—' : `${d.voltage} V` }}</span>
              </div>
            </button>
          </div>

          <div v-else class="hd-table">
            <table>
              <thead>
                <tr>
                  <th>Device ID</th><th>Type</th><th>Vehicle</th><th>IMEI</th><th>SIM</th><th>Status</th><th>Last Update</th><th>Action</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="d in pagedRows" :key="d.id">
                  <td>{{ d.id }}</td>
                  <td>{{ d.type }}</td>
                  <td>{{ d.vehicle || '—' }}</td>
                  <td>{{ d.imei || 'N/A' }}</td>
                  <td>{{ d.sim || 'N/A' }}</td>
                  <td>{{ d.status }}</td>
                  <td>{{ formatDate(d.updated) }}</td>
                  <td><button type="button" aria-label="View device" @click="modal = d"><i class="pi pi-eye" /></button></td>
                </tr>
              </tbody>
            </table>
          </div>

          <p v-if="!filteredRows.length && !busy" class="text-xs text-slate-400 text-center py-6">No devices match your filters.</p>

          <footer>
            <small>Showing {{ filteredRows.length ? (currentPage - 1) * 10 + 1 : 0 }} – {{ Math.min(currentPage * 10, filteredRows.length) }} of {{ filteredRows.length }} Devices</small>
            <div>
              <button type="button" aria-label="Previous page" :disabled="currentPage <= 1" @click="page = currentPage - 1"><i class="pi pi-chevron-left" /></button>
              <button v-for="n in totalPages" :key="n" type="button" :class="{ 'hd-primary': currentPage === n }" @click="page = n">{{ n }}</button>
              <button type="button" aria-label="Next page" :disabled="currentPage >= totalPages" @click="page = currentPage + 1"><i class="pi pi-chevron-right" /></button>
            </div>
          </footer>
        </section>
      </section>
    </div>

    <div v-if="modal" class="hd-overlay" @click="modal = null">
      <section role="dialog" aria-modal="true" class="hd-dialog" @click.stop>
        <header>
          <h3>{{ modal === 'add' ? 'Add Device' : 'Device Details' }}</h3>
          <button type="button" aria-label="Close" @click="modal = null">×</button>
        </header>
        <form v-if="modal === 'add'" @submit.prevent="saveDevice">
          <label>Device ID<input v-model="form.id" required /></label>
          <label>IMEI / Sensor ID<input v-model="form.imei" /></label>
          <label>Vehicle<input v-model="form.vehicle" /></label>
          <label>
            Device Type
            <select v-model="form.type">
              <option v-for="t in deviceTypes" :key="t">{{ t }}</option>
            </select>
          </label>
          <button type="submit" class="hd-primary mt-3">Register Device</button>
        </form>
        <dl v-else>
          <template v-for="(val, k) in modal" :key="k">
            <dt>{{ k }}</dt><dd>{{ val ?? 'N/A' }}</dd>
          </template>
        </dl>
      </section>
    </div>
  </main>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue';
import { apiClient } from '@/core/api/apiClient';

const deviceTypes = ['GPS Tracker', 'Fuel Sensor', 'TPMS', 'CAN Adapter', 'AI Dashcam'];
const deviceStates = ['Online', 'Offline', 'Warning', 'Inactive'];
const tabs = ['All Devices', 'By Vehicle', 'By Type', 'SIM & Network', 'Alerts'];

const data = ref([]);
const busy = ref(false);
const tab = ref('All Devices');
const view = ref('grid');
const sort = ref('newest');
const page = ref(1);
const modal = ref(null);
const form = ref({ id: '', type: deviceTypes[0], imei: '', vehicle: '' });

const blankFilter = () => ({ q: '', types: [], states: [], installation: [], company: '' });
const draft = ref(blankFilter());
const applied = ref(blankFilter());

function typeImage(type) {
  const idx = deviceTypes.indexOf(type);
  return `/ui-assets/devices/device-${idx >= 0 ? idx : 0}.webp`;
}

function formatDate(v) {
  if (!v) return '—';
  const d = new Date(v);
  if (Number.isNaN(d.getTime())) return String(v);
  return d.toLocaleString('en-IN', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' });
}

async function loadDevices() {
  busy.value = true;
  try {
    const res = await apiClient.get('/api/devices');
    const list = Array.isArray(res) ? res : (res?.devices || res?.items || []);
    data.value = list.map((d, i) => ({
      id: d.device_id || d.id || d.imei || `DEV-${i + 1}`,
      type: d.type || d.device_type || 'GPS Tracker',
      vehicle: d.vehicle_no || d.vehicle || '',
      imei: d.imei || d.device_id || '',
      sim: d.sim || d.sim_no || '',
      company: d.company || 'Demo Company',
      status: d.online ? 'Online' : (d.status || 'Offline'),
      installed: Boolean(d.vehicle_no || d.vehicle),
      updated: d.last_updated || d.updated_at || '',
      voltage: d.voltage ?? null,
    }));
  } catch {
    data.value = [];
  } finally {
    busy.value = false;
  }
}

onMounted(loadDevices);

const companies = computed(() => [...new Set(data.value.map((d) => d.company).filter(Boolean))]);
const stats = computed(() => {
  const total = data.value.length;
  const online = data.value.filter((d) => d.status === 'Online').length;
  const warning = data.value.filter((d) => d.status === 'Warning').length;
  const offline = data.value.filter((d) => d.status === 'Offline').length;
  const inactive = data.value.filter((d) => d.status === 'Inactive').length;
  const health = total ? ((online / total) * 100).toFixed(1) : '0.0';
  return { total, online, warning, offline, inactive, health };
});
const pct = (n) => (stats.value.total ? ((100 * n) / stats.value.total).toFixed(1) : '0.0');

const filteredRows = computed(() => {
  const f = applied.value;
  let list = data.value.filter((d) => {
    if (f.q) {
      const q = f.q.toLowerCase();
      if (!`${d.id} ${d.imei} ${d.sim} ${d.vehicle}`.toLowerCase().includes(q)) return false;
    }
    if (f.types.length && !f.types.includes(d.type)) return false;
    if (f.states.length && !f.states.includes(d.status)) return false;
    if (f.installation.length) {
      const wantInstalled = f.installation.includes('Installed');
      const wantNot = f.installation.includes('Not Installed');
      if (wantInstalled && !wantNot && !d.installed) return false;
      if (wantNot && !wantInstalled && d.installed) return false;
    }
    if (f.company && d.company !== f.company) return false;
    if (tab.value === 'Alerts' && d.status !== 'Warning' && d.status !== 'Offline') return false;
    return true;
  });
  if (sort.value === 'name') list = [...list].sort((a, b) => a.id.localeCompare(b.id));
  else if (sort.value === 'oldest') list = [...list].sort((a, b) => String(a.updated).localeCompare(String(b.updated)));
  else list = [...list].sort((a, b) => String(b.updated).localeCompare(String(a.updated)));
  return list;
});

const totalPages = computed(() => Math.max(1, Math.ceil(filteredRows.value.length / 10)));
const currentPage = computed(() => Math.min(page.value, totalPages.value));
const pagedRows = computed(() => filteredRows.value.slice((currentPage.value - 1) * 10, currentPage.value * 10));

function applyFilters() {
  applied.value = { ...draft.value, types: [...draft.value.types], states: [...draft.value.states], installation: [...draft.value.installation] };
  page.value = 1;
}
function resetFilters() {
  draft.value = blankFilter();
  applied.value = blankFilter();
  page.value = 1;
}
function openAdd() {
  form.value = { id: '', type: deviceTypes[0], imei: '', vehicle: '' };
  modal.value = 'add';
}
function saveDevice() {
  data.value.unshift({
    id: form.value.id.trim(),
    type: form.value.type,
    vehicle: form.value.vehicle,
    imei: form.value.imei,
    sim: '',
    company: 'Demo Company',
    status: 'Inactive',
    installed: Boolean(form.value.vehicle),
    updated: new Date().toISOString(),
    voltage: null,
  });
  modal.value = null;
  page.value = 1;
}
function exportCSV() {
  const cols = ['id', 'type', 'vehicle', 'imei', 'sim', 'status', 'updated'];
  const lines = [cols.join(','), ...filteredRows.value.map((d) => cols.map((k) => `"${String(d[k] ?? '').replaceAll('"', '""')}"`).join(','))];
  const url = URL.createObjectURL(new Blob([lines.join('\n')], { type: 'text/csv;charset=utf-8' }));
  const a = document.createElement('a');
  a.href = url;
  a.download = 'hauloop-devices.csv';
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
</script>

<style scoped>
.hd { font: 14px Inter, Arial, sans-serif; color: #101629; background: #eff2fa; padding: 14px; min-height: 80vh; }
.hd * { box-sizing: border-box; }
.hd h2, .hd h3 { margin: 0 0 12px; }
.hd h2 { display: flex; align-items: center; gap: 8px; font-size: 20px; font-weight: 800; }
.hd h3 { font-size: 16px; font-weight: 700; }
.hd button, .hd input, .hd select { font: inherit; color: inherit; }
.hd button { cursor: pointer; background: #fff; border: 1px solid #e0e4ec; border-radius: 8px; padding: 8px 10px; display: inline-flex; align-items: center; justify-content: center; gap: 6px; }
.hd button:disabled { opacity: 0.45; cursor: not-allowed; }
.hd input:not([type='checkbox']), .hd select { min-width: 0; background: #f9fafc; border: 1px solid #e0e4ec; border-radius: 7px; padding: 8px; }
.hd input[type='checkbox'] { accent-color: #e50914; }
.hd-layout { display: grid; grid-template-columns: 210px minmax(0, 1fr); gap: 12px; }
.hd-filter, .hd-results, .hd-stats, .hd-toolbar { background: #fff; border-radius: 13px; padding: 12px; }
.hd-filter { display: flex; flex-direction: column; gap: 12px; }
.hd-search { display: flex; align-items: center; gap: 5px; }
.hd-search input { width: 100%; font-size: 11px !important; }
.hd fieldset { border: 0; border-bottom: 1px solid #edf0f4; padding: 8px 0 14px; margin: 0; }
.hd legend { font-weight: 700; }
.hd label { display: flex; align-items: center; gap: 6px; margin: 8px 0; font-size: 12px; }
.hd-filter > label, .hd-dialog label { display: flex; flex-direction: column; align-items: stretch; }
.hd-filterbuttons { margin-top: auto; display: grid; gap: 8px; }
.hd .hd-primary { background: #ed101e; color: #fff; border-color: #ed101e; font-weight: 700; }
.hd-main { min-width: 0; display: flex; flex-direction: column; gap: 12px; }
.hd-stats { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 10px; padding: 8px; }
.hd-stat { border-radius: 12px; min-height: 104px; padding: 14px; display: flex; flex-direction: column; gap: 4px; }
.hd-stat strong { font-size: 26px; line-height: 1.2; }
.hd-stat small { font-size: 11px; }
.hd-stat.blue { background: #e9ecfc; color: #164bd2; }
.hd-stat.green { background: #e4f8ed; color: #087e35; }
.hd-stat.amber { background: #fff7e4; color: #a66c00; }
.hd-stat.red { background: #fce8ed; color: #d4162c; }
.hd-stat.gray { background: #f0f1f6; color: #535c76; }
.hd-stat.purple { background: #f0ebfc; color: #6236d6; }
.hd-toolbar { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 8px; }
.hd-toolbar nav, .hd-tools { display: flex; gap: 5px; flex-wrap: wrap; }
.hd-toolbar nav button { border: 0; font-size: 12px; }
.hd-toolbar .active { color: #e50914; background: #fff3f4; border-color: #f3b4bc; }
.hd-results { background: #f8faff; }
.hd-results header, .hd-dialog header, .hd-results footer { display: flex; justify-content: space-between; align-items: center; gap: 10px; }
.hd-results header { margin-bottom: 14px; }
.hd-results header h3 { margin-bottom: 4px; }
.hd small { color: #647086; }
.hd-cards { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 10px; }
.hd .hd-device { display: flex; align-items: stretch; justify-content: flex-start; text-align: left; flex-direction: column; gap: 6px; border: 1px solid #e3e7ef; border-radius: 12px; padding: 12px; min-width: 0; overflow: hidden; }
.hd-cardtop { display: flex; justify-content: space-between; align-items: flex-start; gap: 4px; }
.hd-cardtop img { width: 56px; height: 44px; object-fit: contain; }
.hd-status { border-radius: 20px; padding: 4px 7px; font-size: 10px; font-weight: 700; white-space: nowrap; }
.hd-status.online { color: #087e35; background: #e2fae7; }
.hd-status.warning { color: #a66c00; background: #fff5d9; }
.hd-status.offline { color: #d4162c; background: #ffe7ec; }
.hd-status.inactive { color: #58617b; background: #eceef5; }
.hd-device strong { overflow-wrap: anywhere; font-size: 14px; }
.hd-vehicle { display: flex; align-items: center; gap: 6px; font-size: 12px; }
.hd-meta { display: grid; grid-template-columns: auto 1fr; gap: 5px; font-size: 10px; }
.hd-meta span:nth-child(2n) { text-align: right; overflow-wrap: anywhere; }
.hd-meta span:nth-child(odd) { color: #647086; }
.hd-foot { display: flex; justify-content: space-between; align-items: center; gap: 3px; margin-top: 5px; }
.hd-foot span { padding: 4px 7px; background: #eaf0ff; color: #1558ca; border-radius: 20px; font-size: 11px; font-weight: 700; }
.hd-results footer { margin-top: 18px; flex-wrap: wrap; }
.hd-results footer div { display: flex; gap: 5px; flex-wrap: wrap; }
.hd-table { overflow: auto; }
.hd table { border-collapse: collapse; width: 100%; white-space: nowrap; font-size: 12px; }
.hd th, .hd td { padding: 10px; text-align: left; border-bottom: 1px solid #e6e9f1; }
.hd th { background: #edf0fa; }
.hd-overlay { position: fixed; inset: 0; background: #10162966; display: grid; place-items: center; z-index: 1000; padding: 20px; }
.hd-dialog { background: #fff; border-radius: 14px; padding: 20px; width: min(440px, 100%); max-height: 90vh; overflow: auto; }
.hd-dialog dl { display: grid; grid-template-columns: 1fr 2fr; gap: 10px; }
.hd-dialog dd { margin: 0; overflow-wrap: anywhere; }
@media (max-width: 1400px) { .hd-cards { grid-template-columns: repeat(3, minmax(0, 1fr)); } .hd-stats { grid-template-columns: repeat(3, 1fr); } }
@media (max-width: 760px) { .hd-layout { grid-template-columns: 1fr; } .hd-cards { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 420px) { .hd-cards { grid-template-columns: 1fr; } .hd-stats { grid-template-columns: repeat(2, 1fr); } }
</style>
