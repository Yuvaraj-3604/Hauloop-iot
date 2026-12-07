<template>
  <div class="p-4 space-y-4 text-slate-800" v-if="d">
    <div class="card flex justify-between items-start">
      <div><div class="text-[10px] font-bold text-red-600 tracking-wider">COMPLIANCE DOCUMENT TRACKER</div><div class="text-2xl font-bold">Document Compliance Dashboard</div>
        <div class="text-[12px] text-slate-500">All driver &amp; vehicle documents with expiry tracking and AARTO penalty management</div></div>
      <div class="flex gap-2 items-center relative"><select class="sel"><option>{{ d.company }}</option></select>
        <button class="btn-red" @click="exportRegister"><i class="pi pi-download" /> Export Register</button>
        <button class="btn-o" :class="{ 'border-red-400 text-red-600': activeFilters }" @click="showFilter = !showFilter"><i class="pi pi-filter" /> Filter<span v-if="activeFilters" class="cnt bg-red-500 text-white">{{ activeFilters }}</span></button>
        <div v-if="showFilter" class="absolute right-0 top-10 z-50 bg-white border border-slate-200 rounded-lg shadow-lg p-3 w-64 space-y-2 text-[12px]">
          <div><div class="lbl mb-1">Status</div><select v-model="fStatus" class="sel w-full"><option value="">All</option><option>Valid</option><option>Due Soon</option><option>Expired</option><option>Unpaid</option></select></div>
          <div><div class="lbl mb-1">Document</div><select v-model="fDoc" class="sel w-full"><option value="">All</option><option v-for="x in docTypes" :key="x">{{ x }}</option></select></div>
          <div><div class="lbl mb-1">Vehicle</div><select v-model="fVeh" class="sel w-full"><option value="">All</option><option v-for="x in vehicles" :key="x">{{ x }}</option></select></div>
          <div class="flex justify-between pt-1"><button class="text-slate-500" @click="fStatus = fDoc = fVeh = ''">Clear</button><button class="btn-red" @click="showFilter = false">Apply</button></div>
        </div></div>
    </div>

    <div class="card">
      <div class="flex justify-between items-start">
        <div><div class="font-semibold text-[14px]"><span class="text-red-500">●</span> Document Watchlist — Action Queue</div><div class="text-[11px] text-slate-500">All expired documents and upcoming renewals across vehicles and drivers. Click a stat to jump to that group.</div></div>
        <div class="flex gap-6 text-center"><div class="cursor-pointer" @click="jump('Expired')"><div class="text-2xl font-bold text-red-500">{{ d.counts.expired }}</div><div class="lbl">Expired</div></div>
          <div class="cursor-pointer" @click="jump('Due Soon')"><div class="text-2xl font-bold text-amber-500">{{ d.counts.due_soon }}</div><div class="lbl">Due Soon</div></div>
          <div class="cursor-pointer" @click="jump('Valid')"><div class="text-2xl font-bold text-emerald-600">{{ d.counts.valid }}</div><div class="lbl">Valid</div></div></div>
      </div>
      <div class="sub-h"><span><span class="text-red-500">●</span> <b>Expired — Immediate Action Required</b> <span class="text-slate-400 text-[11px]">Documents past their expiry date — vehicles and drivers</span></span><span class="cnt bg-red-50 text-red-500">{{ d.expired.length }}</span></div>
      <div v-if="!d.expired.length" class="empty">🎉 Nothing expired — fleet is fully compliant!</div>
      <div v-else class="grid grid-cols-3 gap-2 py-2"><div v-for="e in d.expired" :key="(e.vehicle || '') + e.document + (e.driver || '')" class="doc border-red-200 bg-red-50/50 cursor-pointer hover:shadow" @click="viewFile(e)"><b>{{ e.vehicle || e.driver }}</b> · {{ e.document }}<div class="text-[11px] text-red-500">Expired {{ -e.days }} days ago · {{ e.expiry }}</div></div></div>
      <div class="sub-h"><span><span class="text-amber-500">●</span> <b>Due Soon</b> <span class="text-slate-400 text-[11px]">Expiring within the next 30 days</span></span><span class="cnt bg-amber-50 text-amber-600">{{ d.due_soon.length }}</span></div>
      <div v-if="!d.due_soon.length" class="empty">✓ Nothing due in the selected window.</div>
      <div v-else class="grid grid-cols-3 gap-2 py-2"><div v-for="e in d.due_soon" :key="(e.vehicle || '') + e.document + (e.driver || '')" class="doc border-amber-200 bg-amber-50/50 cursor-pointer hover:shadow" @click="viewFile(e)"><b>{{ e.vehicle || e.driver }}</b> · {{ e.document }}<div class="text-[11px] text-amber-600">Due in {{ e.days }} days · {{ e.expiry }}</div></div></div>
    </div>

    <div class="card" ref="tableCard">
      <div class="flex gap-6 border-b border-slate-200 text-[13px]">
        <button v-for="t in tabs" :key="t.k" class="pb-2 -mb-px" :class="tab === t.k ? 'border-b-2 border-red-500 font-semibold' : 'text-slate-500'" @click="tab = t.k">{{ t.i }} {{ t.l }} <span class="cnt bg-slate-100">{{ t.n }}</span></button>
      </div>
      <div class="flex justify-between items-center py-3 text-[11px] text-slate-500">
        <div class="flex gap-3"><span><span class="text-emerald-500">●</span> Valid</span><span><span class="text-amber-500">●</span> Due Soon</span><span><span class="text-slate-400">●</span> Not Uploaded</span><span><span class="text-red-500">●</span> Expired</span></div>
        <div class="flex gap-2"><input v-model="q" class="sel w-56" placeholder="Search reg no, vehicle type..." /><button class="btn-red" @click="exportTab"><i class="pi pi-download" /> Export</button></div>
      </div>
      <table class="w-full text-[12px]">
        <thead><tr class="text-left text-slate-500 border-b border-slate-200"><th class="py-2">{{ tab === 'driver' ? 'Driver' : 'Vehicle' }}</th><th>Document</th><th>Status</th><th>Expiry</th><th v-if="tab === 'vehicle'">Created By</th><th v-if="tab === 'vehicle'">Modified At</th><th class="text-right">Actions</th></tr></thead>
        <tbody>
          <tr v-for="r in rows" :key="(r.vehicle || '') + (r.driver || '') + (r.document || r.notice)" class="border-b border-slate-100">
            <td class="py-2"><div class="font-semibold">{{ tab === 'driver' ? r.driver : r.vehicle }}</div><div class="text-[10px] text-slate-400">{{ tab === 'driver' ? r.vehicle : 'Heavy Commercial Vehicle' }}</div></td>
            <td>{{ r.document || r.offence }}</td>
            <td><span class="px-2 py-0.5 rounded text-[11px] font-semibold" :class="cls(r.status)">{{ r.status }}</span></td>
            <td>{{ r.expiry || r.date }}</td><td v-if="tab === 'vehicle'">{{ r.created_by }}</td><td v-if="tab === 'vehicle'">{{ r.modified_at }}</td>
            <td class="text-right whitespace-nowrap"><button v-if="tab !== 'aarto'" class="text-blue-600 hover:underline mr-3" @click="viewFile(r)"><i class="pi pi-eye text-[11px]" /> View File</button><button class="text-blue-600 hover:underline" @click="profile = tab === 'driver' ? { driver: r.driver } : { vehicle: r.vehicle }">View Profile</button></td></tr>
        </tbody>
      </table>
      <div class="text-[11px] text-slate-500 pt-3">Total {{ rows.length }} records<span v-if="activeFilters" class="ml-2 text-red-600 cursor-pointer" @click="fStatus = fDoc = fVeh = ''">· clear filters</span></div>
    </div>

    <!-- View File: mock document preview -->
    <div v-if="file" class="fixed inset-0 z-[1000] bg-slate-900/40 flex items-center justify-center" @click.self="file = null">
      <div class="bg-white rounded-xl shadow-2xl w-[min(620px,94vw)] max-h-[90vh] flex flex-col">
        <div class="flex justify-between items-center px-5 py-3 border-b border-slate-200"><div><div class="font-semibold">{{ file.document }}</div><div class="text-[11px] text-slate-500">{{ file.vehicle || '' }}{{ file.driver ? ' · ' + file.driver : '' }}</div></div>
          <div class="flex gap-2"><button class="btn-o" @click="downloadFile(file)"><i class="pi pi-download" /> Download</button><button class="w-8 h-8 rounded-md hover:bg-slate-100" @click="file = null"><i class="pi pi-times" /></button></div></div>
        <div class="p-5 overflow-auto bg-slate-100">
          <div class="bg-white border border-slate-300 rounded-md p-6 shadow-sm text-[12px] relative">
            <div class="absolute top-3 right-3 text-[10px] font-bold px-2 py-0.5 rounded" :class="cls(file.status)">{{ file.status }}</div>
            <div class="text-center text-[10px] tracking-widest text-slate-400">SAMPLE DOCUMENT · MOCK DATA</div>
            <div class="text-center text-lg font-bold mt-1">{{ file.document }}</div>
            <div class="border-t border-dashed border-slate-300 my-3" />
            <div class="grid grid-cols-2 gap-y-2">
              <div class="text-slate-400">Document No.</div><div class="font-medium">{{ docNo(file) }}</div>
              <div class="text-slate-400">{{ file.driver ? 'Holder' : 'Registration No.' }}</div><div class="font-medium">{{ file.driver || file.vehicle }}</div>
              <div v-if="file.driver" class="text-slate-400">Vehicle</div><div v-if="file.driver" class="font-medium">{{ file.vehicle }}</div>
              <div class="text-slate-400">Valid till</div><div class="font-medium">{{ file.expiry }}</div>
              <div class="text-slate-400">Days</div><div class="font-medium">{{ file.days < 0 ? 'Expired ' + -file.days + ' days ago' : file.days + ' days left' }}</div>
              <div class="text-slate-400">Uploaded by</div><div class="font-medium">{{ file.created_by || 'Administrator' }}</div>
              <div class="text-slate-400">Uploaded on</div><div class="font-medium">{{ file.created_at || file.modified_at || '—' }}</div>
            </div>
            <div class="border-t border-dashed border-slate-300 my-3" />
            <div class="text-[10px] text-slate-400 text-center">Issuing authority · Demo Transport Office</div>
          </div>
        </div>
      </div>
    </div>

    <!-- View Profile: all documents for the vehicle / driver -->
    <div v-if="profile" class="fixed inset-0 z-[1000] bg-slate-900/30 flex justify-end" @click.self="profile = null">
      <aside class="bg-white w-[min(520px,96vw)] h-full shadow-2xl flex flex-col">
        <div class="flex justify-between items-start px-5 pt-5 pb-3"><div><div class="text-xl font-semibold">{{ profile.driver || profile.vehicle }}</div><div class="text-[12px] text-slate-500">{{ profileRows.length }} documents</div></div><button class="w-8 h-8 rounded-md hover:bg-slate-100" @click="profile = null"><i class="pi pi-times" /></button></div>
        <div class="flex-1 overflow-auto px-3">
          <div v-for="(r, i) in profileRows" :key="i" class="flex items-center gap-3 rounded-lg px-3 py-2.5 hover:bg-slate-50">
            <div class="flex-1"><div class="text-[13px] font-semibold">{{ r.document || r.offence }}</div><div class="text-[11px] text-slate-500">{{ r.expiry ? 'Expiry ' + r.expiry : r.date }}{{ r.driver && !profile.driver ? ' · ' + r.driver : '' }}</div></div>
            <span class="text-[10.5px] font-semibold px-1.5 py-0.5 rounded" :class="cls(r.status)">{{ r.status }}</span>
            <button v-if="r.document" class="text-blue-600 text-[12px]" @click="viewFile(r)"><i class="pi pi-eye" /></button>
          </div>
        </div>
      </aside>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, ref } from 'vue';
import * as XLSX from 'xlsx';
import { useDash } from '@/composables/useDash';
const { data: d } = useDash('compliance', 0);
const tab = ref('vehicle'); const q = ref('');
const showFilter = ref(false); const fStatus = ref(''); const fDoc = ref(''); const fVeh = ref('');
const file = ref(null); const profile = ref(null); const tableCard = ref(null);
const tabs = computed(() => [{ k: 'vehicle', l: 'Vehicle Documents', i: '🚛', n: d.value.vehicle_docs.length }, { k: 'driver', l: 'Driver Documents', i: '🪪', n: d.value.driver_docs.length }, { k: 'aarto', l: 'AARTO Penalties', i: '⚠️', n: d.value.penalties.length }]);
const all = computed(() => [...d.value.vehicle_docs, ...d.value.driver_docs]);
const docTypes = computed(() => [...new Set(all.value.map(r => r.document))].sort());
const vehicles = computed(() => [...new Set(all.value.map(r => r.vehicle).filter(Boolean))].sort());
const activeFilters = computed(() => [fStatus.value, fDoc.value, fVeh.value].filter(Boolean).length);
const rows = computed(() => {
  const src = tab.value === 'vehicle' ? d.value.vehicle_docs : tab.value === 'driver' ? d.value.driver_docs : d.value.penalties;
  const s = q.value.toLowerCase();
  return src.filter(r => (!s || JSON.stringify(r).toLowerCase().includes(s)) && (!fStatus.value || r.status === fStatus.value)
    && (!fDoc.value || r.document === fDoc.value) && (!fVeh.value || r.vehicle === fVeh.value));
});
const profileRows = computed(() => {
  const p = profile.value; if (!p) return [];
  if (p.driver) return d.value.driver_docs.filter(r => r.driver === p.driver);
  return [...d.value.vehicle_docs, ...d.value.driver_docs, ...d.value.penalties].filter(r => r.vehicle === p.vehicle);
});
const cls = (s) => ({ Valid: 'bg-emerald-50 text-emerald-600', 'Due Soon': 'bg-amber-50 text-amber-600', Expired: 'bg-red-50 text-red-500', Unpaid: 'bg-red-50 text-red-500' }[s] || 'bg-slate-100');
async function jump(status) {
  tab.value = 'vehicle'; fStatus.value = status; await nextTick();
  tableCard.value?.scrollIntoView({ behavior: 'smooth', block: 'start' });
}
function viewFile(r) {
  const full = all.value.find(x => x.document === r.document && x.vehicle === r.vehicle && (x.driver || '') === (r.driver || '')) || r;
  file.value = full;
}
const docNo = (r) => (r.document || 'DOC').split(/\s+/).map(w => w[0]).join('').toUpperCase() + '-' + (r.vehicle || '').slice(-4) + '-' + String((r.expiry || '').replace(/\D/g, '')).slice(-6);
const sheetRows = (list, kind) => list.map(r => kind === 'aarto'
  ? { Vehicle: r.vehicle, Notice: r.notice, Offence: r.offence, Date: r.date, Status: r.status }
  : { ...(kind === 'driver' ? { Driver: r.driver } : {}), Vehicle: r.vehicle, Document: r.document, Status: r.status, Expiry: r.expiry, Days: r.days,
      ...(kind === 'vehicle' ? { 'Created By': r.created_by, 'Modified At': r.modified_at } : {}) });
function save(wb, name) { XLSX.writeFile(wb, `${name}-${new Date().toISOString().slice(0, 10)}.xlsx`); }
function exportRegister() {
  const wb = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(sheetRows(d.value.vehicle_docs, 'vehicle')), 'Vehicle Documents');
  XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(sheetRows(d.value.driver_docs, 'driver')), 'Driver Documents');
  XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(sheetRows(d.value.penalties, 'aarto')), 'AARTO Penalties');
  save(wb, 'compliance-register');
}
function exportTab() {
  const wb = XLSX.utils.book_new();
  XLSX.utils.book_append_sheet(wb, XLSX.utils.json_to_sheet(sheetRows(rows.value, tab.value)), tabs.value.find(t => t.k === tab.value).l.slice(0, 31));
  save(wb, `compliance-${tab.value}`);
}
function downloadFile(r) {
  const txt = `${r.document}\nDocument No: ${docNo(r)}\n${r.driver ? 'Holder: ' + r.driver + '\n' : ''}Vehicle: ${r.vehicle}\nValid till: ${r.expiry}\nStatus: ${r.status}\n\n(Sample document — mock data)`;
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([txt], { type: 'text/plain' }));
  a.download = `${(r.vehicle || r.driver)}-${r.document.replace(/\W+/g, '_')}.txt`; a.click(); URL.revokeObjectURL(a.href);
}
</script>

<style scoped>
@reference "tailwindcss";
.card { @apply bg-white border border-slate-200 rounded-xl p-4; }
.sel { @apply border border-slate-200 rounded-md px-2 py-1.5 text-[12px] bg-white; }
.btn-red { @apply bg-red-600 text-white rounded-md px-3 py-1.5 text-[12px] font-semibold flex items-center gap-1; }
.btn-o { @apply border border-slate-200 rounded-md px-3 py-1.5 text-[12px] flex items-center gap-1; }
.lbl { @apply text-[10px] uppercase text-slate-500 font-semibold; }
.sub-h { @apply flex justify-between items-center border-t border-slate-100 mt-3 pt-3 text-[13px]; }
.cnt { @apply text-[10px] px-1.5 rounded-full ml-1; }
.empty { @apply text-center text-slate-400 text-[12px] py-6; }
.doc { @apply border rounded-lg p-2 text-[12px]; }
</style>
