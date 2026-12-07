<template>
  <div class="p-4 space-y-4 text-slate-800" v-if="d">
    <div class="card flex items-center gap-3"><span class="w-10 h-10 rounded-lg bg-blue-600 text-white flex items-center justify-center">⛽</span>
      <div><div class="font-bold tracking-wide">FUEL INTELLIGENCE</div><div class="text-[11px] text-slate-500 tracking-wider">GENERAL OPERATIONAL DATA · ACTUAL LIVE METRICS</div></div></div>
    <div class="bg-emerald-50 border border-emerald-200 rounded-lg px-4 py-2.5 text-[13px]"><i class="pi pi-check-square text-emerald-600 mr-2" /><b>Dashboard is Live</b> showing real-time fuel slip data from your records.</div>
    <div class="card grid grid-cols-4 divide-x divide-slate-100">
      <div class="px-4 cursor-pointer" @click="dk = 'fuel_spend'"><div class="kl">💰 TOTAL SPEND</div><div class="kv">{{ inr(d.kpi.total_spend) }}</div></div>
      <div class="px-4 cursor-pointer" @click="dk = 'fuel_litres'"><div class="kl">🛢 LITRES DISPENSED</div><div class="kv text-blue-600">{{ d.kpi.litres.toLocaleString('en-IN') }}L</div></div>
      <div class="px-4 cursor-pointer" @click="dk = 'fuel_spend'"><div class="kl">💲 AVG COST / LITRE</div><div class="kv text-amber-600">₹ {{ d.kpi.avg_price.toFixed(2) }}</div></div>
      <div class="px-4 cursor-pointer" @click="dk = 'fuel_vehicles'"><div class="kl">🚚 FLEET VEHICLES</div><div class="kv text-violet-600">{{ d.kpi.vehicles }}</div></div>
    </div>
    <div class="flex justify-between items-center">
      <div class="flex bg-white border border-slate-200 rounded-lg p-0.5 text-[12px]"><button v-for="t in tabs" :key="t.k" class="px-3 py-1.5 rounded-md font-semibold" :class="tab === t.k ? 'bg-slate-100' : 'text-slate-500'" @click="tab = t.k">{{ t.i }} {{ t.l }}</button></div>
      <div class="flex gap-2"><span class="sel">{{ d.range }} <i class="pi pi-calendar" /></span><button class="bg-red-600 text-white rounded-md px-2" @click="load"><i class="pi pi-refresh" /></button></div>
    </div>

    <template v-if="tab === 'overview'">
      <div class="card"><div class="ct">DAILY FUEL SPEND (₹)</div><SimpleChart type="line" :labels="d.daily.map(x => x.date)" :series="[d.daily.map(x => x.amount)]" :colors="['#2563eb']" /></div>
      <div class="grid grid-cols-2 gap-4">
        <div class="card"><div class="ct">TOP LITRES DISPENSED / VEHICLE</div><div class="text-[11px] text-slate-400 mb-1">Top 5 vehicles · litres</div><SimpleChart type="bar" :labels="d.top_vehicles.map(x => x.label)" :series="[d.top_vehicles.map(x => x.value)]" :colors="['#2563eb']" /></div>
        <div class="card"><div class="ct">FUEL PRODUCTS</div><div class="text-[11px] text-slate-400 mb-3">Spend breakdown</div>
          <div v-for="p in d.products" :key="p.label" class="mb-3"><div class="flex justify-between text-[12px]"><b>{{ p.label }}</b><span>{{ inr(p.value) }}</span></div>
            <div class="h-2 bg-slate-100 rounded mt-1"><div class="h-2 rounded" :class="p.label === 'Diesel' ? 'bg-blue-600' : 'bg-cyan-500'" :style="{ width: (100 * p.value / d.kpi.total_spend) + '%' }" /></div></div></div>
        <div class="card"><div class="ct">TOP DEPOTS BY VOLUME</div><div class="text-[11px] text-slate-400 mb-3">Litres dispensed per station</div>
          <div v-for="p in d.top_depots" :key="p.label" class="flex items-center gap-2 mb-2 text-[12px]"><span class="w-40 truncate">{{ p.label }}</span><div class="flex-1 h-3 bg-slate-100 rounded"><div class="h-3 bg-indigo-500 rounded" :style="{ width: (100 * p.value / d.top_depots[0].value) + '%' }" /></div><span class="w-14 text-right">{{ p.value }} L</span></div></div>
        <div class="card"><div class="ct">RECENT TRANSACTIONS</div><div class="text-[11px] text-slate-400 mb-2">Live feed from FFM</div>
          <table class="w-full text-[11px]"><thead><tr class="text-left text-slate-400 text-[10px]"><th class="py-1">DATE</th><th>VEHICLE / DRIVER</th><th>DEPOT / LOCATION</th><th class="text-right">LITRES</th><th class="text-right">AMOUNT</th></tr></thead>
            <tbody><tr v-for="t in d.transactions" :key="t.date + t.vehicle" class="border-t border-slate-100"><td class="py-1.5">{{ t.date }}</td><td><b>{{ t.vehicle }}</b><div class="text-[9px] text-slate-400">{{ t.driver }}</div></td><td>{{ t.depot }}</td><td class="text-right font-semibold">{{ t.litres }}</td><td class="text-right">{{ inr(t.amount) }}</td></tr></tbody></table></div>
      </div>
    </template>
    <div v-else class="card">
      <table class="w-full text-[12px]"><thead><tr class="text-left text-slate-400 text-[10px] border-b border-slate-200"><th class="py-2">{{ tab === 'vehicles' ? 'VEHICLE' : 'DRIVER' }}</th><th>{{ tab === 'vehicles' ? 'FILLS' : 'VEHICLE' }}</th><th class="text-right">LITRES</th></tr></thead>
        <tbody><tr v-for="r in (tab === 'vehicles' ? d.vehicles : d.drivers)" :key="r.vehicle + (r.driver || '')" class="border-t border-slate-100"><td class="py-2 font-semibold">{{ tab === 'vehicles' ? r.vehicle : r.driver }}</td><td>{{ tab === 'vehicles' ? r.fills : r.vehicle }}</td><td class="text-right">{{ r.litres }} L</td></tr></tbody></table>
    </div>
    <DetailModal :kind="dk" @close="dk = null" />
  </div>
</template>

<script setup>
import { ref } from 'vue';
import SimpleChart from '@/components/SimpleChart.vue';
import { useDash } from '@/composables/useDash';
// Fuel dashboard shows dummy rupee amounts (other dashboards keep amounts hidden).
const inr = (v) => '₹' + Number(v || 0).toLocaleString('en-IN');
import DetailModal from '@/components/DetailModal.vue';
const dk = ref(null);
const { data: d, load } = useDash('fuel', 0);
const tab = ref('overview');
const tabs = [{ k: 'overview', l: 'OVERVIEW', i: '📊' }, { k: 'vehicles', l: 'VEHICLES', i: '🚚' }, { k: 'drivers', l: 'DRIVERS', i: '👤' }];
</script>

<style scoped>
@reference "tailwindcss";
.card { @apply bg-white border border-slate-200 rounded-xl p-4; }
.sel { @apply border border-slate-200 rounded-md px-2 py-1.5 text-[12px] bg-white flex items-center gap-1; }
.kl { @apply text-[11px] font-bold text-slate-500 tracking-wide; }
.kv { @apply text-2xl font-bold mt-1; }
.ct { @apply text-[12px] font-bold tracking-wide; }
</style>
