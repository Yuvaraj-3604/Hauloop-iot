<template>
  <div class="p-4 space-y-4 text-slate-800" v-if="d">
    <div class="flex justify-between items-start">
      <div><div class="text-2xl font-bold">Fleet Ops Cockpit</div><div class="text-[12px] text-slate-500">Live operations, maintenance and risk — with AI-assisted insights</div><div class="text-[11px] text-emerald-600">● {{ d.updated }}</div></div>
      <div class="flex items-center gap-2"><i class="pi pi-refresh text-slate-400" /><button class="bg-red-600 text-white rounded-md px-3 py-1.5 text-[12px] font-semibold">✦ Fleet AI <span class="bg-white/30 px-1 rounded">AI</span></button></div>
    </div>
    <div class="flex gap-2 text-[12px]"><select class="sel"><option>All organisations</option></select><select class="sel"><option>Branch  Chennai Branch</option></select><select class="sel"><option>Period  All time</option></select></div>

    <div class="grid grid-cols-4 gap-3">
      <div class="kpi" @click="dk = 'fms_fleet'"><div class="kl">Fleet size <span class="ki bg-red-50 text-red-500"><i class="pi pi-truck" /></span></div><div class="kv">{{ d.fleet_size }}</div><div class="ks">{{ d.fleet_breakdown }}</div><div class="bar bg-red-500" /></div>
      <div class="kpi" @click="dk = 'fms_due'"><div class="kl">Due for service <span class="ki bg-red-50 text-red-500"><i class="pi pi-wrench" /></span></div><div class="kv">{{ d.due_for_service }}</div><div class="ks text-red-500">{{ d.overdue }} overdue · next 2 weeks</div><div class="bar bg-red-500" /></div>
      <div class="kpi" @click="dk = 'fms_jobcards'"><div class="kl">Open job cards <span class="ki bg-red-50 text-red-500"><i class="pi pi-file-edit" /></span></div><div class="kv">{{ d.open_job_cards }}</div><div class="ks">None critical</div><div class="bar bg-emerald-500" /></div>
      <div class="kpi" @click="dk = 'fms_incidents'"><div class="kl">Open incidents <span class="ki bg-red-50 text-red-500"><i class="pi pi-exclamation-triangle" /></span></div><div class="kv">{{ d.open_incidents }}</div><div class="ks text-red-500">1 critical severity</div><div class="bar bg-red-500" /></div>
    </div>

    <div class="card">
      <div class="flex justify-between items-center mb-3"><div class="font-semibold text-[14px]"><i class="pi pi-truck text-red-500 mr-2" />Fleet status right now</div><div class="text-[11px] text-slate-500">Count as idle after <select class="sel"><option>3 days unused</option></select></div></div>
      <div class="flex gap-1">
        <div v-for="s in d.status" :key="s.label" @click="selStatus = s.label"
          class="cursor-pointer text-white text-[12px] font-semibold px-3 py-2.5 flex justify-between rounded-md transition"
          :class="selStatus === s.label ? 'ring-2 ring-offset-2 ring-slate-900' : 'opacity-90 hover:opacity-100'"
          :style="{ background: s.color, flex: Math.max(1, s.count) }">
          <span>{{ s.count }} {{ s.label }}</span><span class="opacity-80">{{ Math.round(100 * s.count / d.fleet_size) }}%</span></div>
      </div>
      <div class="text-[11px] text-slate-400 mt-1">{{ d.fleet_size }} active vehicles · click a segment to see its vehicles</div>
      <div class="border border-slate-200 rounded-lg mt-3">
        <div class="px-3 py-2 text-[12px] font-semibold border-b border-slate-200"><span :style="{ color: selColor }">●</span> {{ selStatus }} · {{ selRows.length }} of {{ d.fleet_size }} vehicles</div>
        <table class="w-full text-[12px]"><thead><tr class="text-left text-slate-400 text-[10px]"><th class="p-2">VEHICLE</th><th>BRANCH</th><th>DRIVER</th><th>LOCATION</th><th>{{ selStatus === 'On trip' ? 'SPEED' : 'UNUSED FOR' }}</th><th>LAST TRIP ENDED</th><th>GOOD TO KNOW</th><th>ACTION</th></tr></thead>
          <tbody><tr v-for="v in selRows" :key="v.vehicle" class="border-t border-slate-100"><td class="p-2"><div class="font-semibold">{{ v.vehicle }}</div><div class="text-[10px] text-slate-400">{{ v.model }}</div></td><td>{{ v.branch }}</td><td>{{ v.driver }}</td><td class="text-[11px]">{{ v.location }}</td>
            <td><template v-if="selStatus === 'On trip'">{{ v.speed }} km/h</template><template v-else><div class="h-1.5 rounded inline-block mr-2 align-middle" :style="{ width: (v.unused_days * 25) + 'px', background: selColor }" />{{ v.unused_days }} days</template></td>
            <td>{{ v.last_trip }}</td><td><span class="px-2 rounded-full text-[11px]" :style="{ background: selColor + '1a', color: selColor }">{{ v.note }}</span></td>
            <td><router-link :to="{ path: '/fleet-operations', query: { focus_vehicle: v.vehicle } }" class="text-slate-500 hover:text-blue-600">View on map</router-link></td></tr>
            <tr v-if="!selRows.length"><td colspan="8" class="p-3 text-center text-slate-400">No vehicles in this status right now</td></tr></tbody></table>
      </div>
    </div>

    <div class="card">
      <div class="flex justify-between items-center mb-2"><div class="font-semibold text-[14px]"><i class="pi pi-wrench text-red-500 mr-2" />Upcoming services</div><span class="text-red-600 text-[12px] font-semibold cursor-pointer hover:underline" @click="dk = 'fms_pm_all'">All PM schedules →</span></div>
      <div class="bg-orange-50 border border-orange-200 rounded-lg p-3 text-[13px] cursor-pointer" @click="dk = 'fms_overdue'"><b class="text-red-600">{{ d.overdue }} vehicles are overdue</b> for a service and <b class="text-red-600">{{ d.this_week.length }} more</b> need one in the next 2 weeks.</div>
      <div class="grid gap-1 mt-3" style="grid-template-columns: repeat(14, 1fr)">
        <div v-for="(c, i) in d.calendar" :key="i" class="border rounded-lg text-center py-1.5 text-[11px]" :class="i === 0 ? 'border-red-400 bg-red-50' : 'border-slate-200'">
          <div class="text-[9px] text-slate-400">{{ i === 0 ? 'TODAY' : c.dow }}</div><div class="font-bold">{{ c.day }}</div><div v-if="c.count" class="text-[9px] text-amber-600">🔧 {{ c.count }}</div></div>
      </div>
      <div class="grid grid-cols-4 gap-3 mt-3">
        <div v-for="col in cols" :key="col.t" class="bg-slate-50 rounded-lg p-2">
          <div class="text-[12px] font-semibold mb-2">{{ col.t }} <span class="px-1.5 rounded-full text-[10px] text-white" :class="col.c">{{ col.items.length }}</span><div class="text-[10px] text-slate-400 font-normal">{{ col.s }}</div></div>
          <div v-for="(s, i) in col.items.slice(0, 3)" :key="i" class="bg-white border border-slate-200 rounded-lg p-2.5 mb-2">
            <div class="flex justify-between"><b class="text-[12px]">{{ s.vehicle }}</b><span class="text-[10px] px-1.5 rounded" :class="s.due_offset < 0 ? 'bg-red-50 text-red-500' : 'bg-blue-50 text-blue-600'">{{ s.due_offset < 0 ? -s.due_offset + ' days late' : s.due }}</span></div>
            <div class="text-[12px]">{{ s.service }}</div><div class="text-[10px] text-slate-400">◷ {{ s.due_offset < 0 ? 'Was due ' + s.due : 'At ' + s.km }}</div>
            <div class="h-0.5 my-1.5" :class="s.due_offset < 0 ? 'bg-red-400' : 'bg-blue-300'" />
            <div class="text-[10px]" :class="s.status === 'Draft' ? 'text-slate-400' : 'text-emerald-600'">{{ s.status === 'Draft' ? '⊘ Draft — activate it to create the service reminder' : '✓ ' + s.status }}</div>
            <div class="flex justify-between items-center mt-1.5"><b class="text-[12px]">₹ —</b><button class="text-[11px] rounded px-2 py-1" :class="s.status === 'Draft' ? 'bg-red-600 text-white' : 'text-slate-600'">{{ s.status === 'Draft' ? 'Activate schedule' : 'Open job card' }}</button></div>
          </div>
          <div v-if="col.items.length > 3" class="text-center text-[11px] text-slate-500 cursor-pointer hover:text-red-600" @click="dk = col.k">+ {{ col.items.length - 3 }} more</div>
        </div>
      </div>
      <div class="bg-amber-50 border border-amber-200 rounded-lg p-2.5 mt-3 flex gap-2 items-center flex-wrap text-[12px]"><span class="text-amber-700 font-semibold cursor-pointer" @click="dk = 'fms_no_pm'">⚠ {{ d.no_pm.length }} vehicles without a PM schedule</span>
        <span v-for="v in d.no_pm" :key="v" class="bg-white border border-slate-200 rounded px-2 py-0.5">{{ v }} <span class="text-red-600">+ PM schedule</span></span></div>
    </div>

    <div class="grid grid-cols-3 gap-4">
      <div class="card col-span-2">
        <div class="flex justify-between mb-2"><div><div class="font-semibold text-[14px]"><i class="pi pi-map-marker text-red-500 mr-1" />Live Fleet Map</div><div class="text-[11px] text-slate-400">{{ d.live.length }} vehicles reporting GPS</div></div><router-link to="/fleet-operations" class="text-red-600 text-[12px] font-semibold">Open Fleet Command →</router-link></div>
        <div class="relative"><div ref="mapEl" class="h-[340px] rounded-lg" />
          <div class="absolute top-2 right-2 z-[400] flex gap-1 text-[11px]"><span class="mc"><span class="text-emerald-500">●</span> {{ d.map_counts.moving }} Moving</span><span class="mc"><span class="text-amber-500">●</span> {{ d.map_counts.idle }} Idle</span><span class="mc"><span class="text-red-500">●</span> {{ d.map_counts.stopped ?? 0 }} Stopped</span><span class="mc"><span class="text-slate-400">●</span> {{ d.map_counts.offline }} Offline</span></div></div>
      </div>
      <div class="card">
        <div class="flex gap-1 text-[12px] mb-2">
          <span v-for="t in sideTabs" :key="t.k" class="cursor-pointer" :class="side === t.k ? 'tab-a' : 'tab-i'" @click="side = t.k">{{ t.l }} <span v-if="t.n" class="bg-red-500 text-white px-1 rounded-full text-[10px]">{{ t.n }}</span></span></div>
        <template v-if="side === 'attention'">
          <div v-for="a in (d.attention || [])" :key="a.ref + a.type" class="flex justify-between items-center border-b border-slate-100 py-2 text-[12px] cursor-pointer hover:bg-slate-50" @click="dk = a.type === 'BREAKDOWN' ? 'fms_incidents' : 'fms_overdue'">
            <div><div class="text-[10px] font-bold" :class="a.type === 'BREAKDOWN' ? 'text-red-500' : 'text-amber-600'">{{ a.type }}</div><div class="font-semibold">{{ a.ref }}</div><div class="text-[10px] text-slate-400">{{ a.note }}</div></div><i class="pi pi-angle-right text-slate-300" /></div>
          <div class="text-center text-[11px] text-red-600 font-semibold pt-2 cursor-pointer" @click="dk = 'fms_attention'">View all →</div>
        </template>
        <template v-else-if="side === 'risk'">
          <div v-for="a in (d.at_risk || [])" :key="a.vehicle + a.risk" class="flex justify-between items-center border-b border-slate-100 py-2 text-[12px] cursor-pointer hover:bg-slate-50" @click="router.push({ path: '/fleet-operations', query: { focus_vehicle: a.vehicle } })">
            <div><div class="text-[10px] font-bold text-red-500">{{ a.risk.toUpperCase() }}</div><div class="font-semibold">{{ a.vehicle }}</div><div class="text-[10px] text-slate-400">{{ a.detail }}</div></div><i class="pi pi-map-marker text-slate-300" /></div>
          <div class="text-center text-[11px] text-red-600 font-semibold pt-2 cursor-pointer" @click="dk = 'fms_atrisk'">View all →</div>
        </template>
        <template v-else>
          <div v-for="(t, i) in (d.insights || [])" :key="i" class="flex gap-2 border-b border-slate-100 py-2.5 text-[12px]"><span class="text-red-500">✦</span><span>{{ t }}</span></div>
        </template>
      </div>
    </div>

    <div class="grid grid-cols-3 gap-4">
      <div class="card cursor-pointer" @click="dk = 'fms_jobcards'"><div class="flex justify-between"><b class="text-[13px]">Job cards</b><span class="text-red-600 text-[12px]">View all</span></div>
        <div class="grid grid-cols-5 gap-1 mt-3 text-center"><div v-for="(v, k) in d.job_cards" :key="k" class="border border-slate-200 rounded p-1.5"><div class="text-[9px] text-slate-500 capitalize">{{ String(k).replace('_', ' ') }}</div><div class="text-lg font-bold">{{ v }}</div></div></div></div>
      <div class="card cursor-pointer" @click="dk = 'fms_incidents'"><div class="flex justify-between"><b class="text-[13px]">Fleet incident score</b><span class="text-red-600 text-[12px]">View all</span></div>
        <div class="text-4xl font-bold text-emerald-600 mt-2">{{ d.incident_score.score }}<span class="text-sm text-slate-400">/100</span> <span class="text-[11px] bg-emerald-50 text-emerald-600 px-2 rounded">Good</span></div>
        <div class="grid grid-cols-3 gap-2 mt-2 text-[11px]"><div>{{ d.incident_score.incidents }}<br><span class="text-slate-400">Incidents</span></div><div>{{ d.incident_score.open }}<br><span class="text-slate-400">Still open</span></div><div>{{ d.incident_score.per10 }}<br><span class="text-slate-400">Per 10 vehicles</span></div></div></div>
      <div class="card cursor-pointer" @click="dk = 'fms_inspections'"><div class="flex justify-between"><b class="text-[13px]">Quality inspections</b><span class="text-red-600 text-[12px]">View all</span></div>
        <div class="text-4xl font-bold text-emerald-600 mt-2">{{ d.inspections.pass_rate }}<span class="text-sm">%</span> <span class="text-[11px] text-slate-400">pass rate</span></div>
        <div class="grid grid-cols-3 gap-2 mt-2 text-[11px] text-center"><div class="bg-emerald-50 rounded p-1">{{ d.inspections.passed }}<br>Passed</div><div class="bg-red-50 rounded p-1">{{ d.inspections.failed }}<br>Failed</div><div class="bg-slate-50 rounded p-1">{{ d.inspections.awaiting }}<br>Awaiting</div></div></div>
    </div>
    <DetailModal :kind="dk" @close="dk = null" />
  </div>
</template>

<script setup>
import { computed, nextTick, onUnmounted, ref, watch } from 'vue';
import * as Lmod from 'leaflet';
// Fleet Command patches the shared leaflet module; resolve the real L at use time.
const getL = () => (Lmod.default && Lmod.default.map ? Lmod.default : (Lmod.map ? Lmod : window.L));
import 'leaflet/dist/leaflet.css';
import { useDash } from '@/composables/useDash';
import DetailModal from '@/components/DetailModal.vue';
import { useRouter } from 'vue-router';
const dk = ref(null);
const router = useRouter();
const side = ref('attention');
const { data: d } = useDash('fms', 15000);
const mapEl = ref(null); let map = null; let layer = null;
const selStatus = ref('Idle');
const selRows = computed(() => d.value?.status_vehicles?.[selStatus.value] || []);
const selColor = computed(() => d.value?.status?.find(s => s.label === selStatus.value)?.color || '#64748b');
const sideTabs = computed(() => [{ k: 'attention', l: 'Needs attention', n: (d.value?.attention || []).length }, { k: 'risk', l: 'At-risk', n: (d.value?.at_risk || []).length }, { k: 'insights', l: 'Insights' }]);
const cols = computed(() => [
  { t: 'Overdue', k: 'fms_overdue', s: 'Book these first', c: 'bg-red-500', items: d.value?.overdue_cards || [] },
  { t: 'This week', k: 'fms_week', s: 'Next 7 days', c: 'bg-amber-500', items: d.value?.this_week || [] },
  { t: 'Next week', k: 'fms_next', s: 'In 8–14 days', c: 'bg-blue-500', items: d.value?.next_week || [] },
  { t: 'Later this month', k: 'fms_later', s: 'Plus undated', c: 'bg-slate-400', items: d.value?.later || [] }]);
let fitted = false; let ro = null;
watch(d, async (v) => {
  if (!v) return; await nextTick();
  const L = getL();
  if (!map && mapEl.value && L) {
    map = L.map(mapEl.value, { zoomControl: true, attributionControl: false }).setView([12.5, 78.5], 6);
    L.tileLayer('https://{s}.google.com/vt/lyrs=m&hl=en&x={x}&y={y}&z={z}', { subdomains: ['mt0', 'mt1', 'mt2', 'mt3'], maxZoom: 20 }).addTo(map);
    // The card is laid out after the map is created — recompute size so tiles load.
    ro = new ResizeObserver(() => map && map.invalidateSize());
    ro.observe(mapEl.value);
    setTimeout(() => map && map.invalidateSize(), 300);
  }
  if (!map) return;
  layer?.remove(); layer = L.layerGroup().addTo(map);
  const pts = [];
  v.live.forEach(x => {
    pts.push([x.lat, x.lng]);
    L.circleMarker([x.lat, x.lng], { radius: 8, color: '#fff', weight: 2, fillOpacity: 1, fillColor: x.status === 'moving' ? '#16a34a' : x.status === 'idle' ? '#f59e0b' : x.status === 'stopped' ? '#ef4444' : '#94a3b8' })
      .bindTooltip(`${x.vehicle} · ${x.speed} km/h`).on('click', () => router.push({ path: '/fleet-operations', query: { focus_vehicle: x.vehicle } })).addTo(layer);
  });
  if (!fitted && pts.length) { map.fitBounds(pts, { padding: [30, 30] }); fitted = true; }
});
onUnmounted(() => { ro?.disconnect(); map?.remove(); });
</script>

<style scoped>
@reference "tailwindcss";
.card { @apply bg-white border border-slate-200 rounded-xl p-4; }
.sel { @apply border border-slate-200 rounded-md px-2 py-1.5 text-[12px] bg-white; }
.kpi { @apply bg-white border border-slate-200 rounded-xl p-4 relative overflow-hidden cursor-pointer hover:shadow-md; }
.kl { @apply text-[12px] text-slate-500 flex justify-between items-center; }
.ki { @apply w-8 h-8 rounded-lg flex items-center justify-center; }
.kv { @apply text-3xl font-bold; }
.ks { @apply text-[11px] text-slate-500 mt-1; }
.bar { @apply absolute bottom-0 left-0 h-1 w-1/2; }
.mc { @apply bg-white rounded-md px-2 py-0.5 shadow; }
.tab-a { @apply bg-slate-100 rounded px-2 py-1 font-semibold; }
.tab-i { @apply px-2 py-1 text-slate-500; }
</style>
