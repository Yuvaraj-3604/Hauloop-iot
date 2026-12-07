<template>
  <div class="p-4 space-y-4 text-slate-800" v-if="d">
    <div class="card flex items-center justify-between">
      <div class="flex items-center gap-3"><span class="w-9 h-9 rounded-lg bg-blue-50 text-blue-600 flex items-center justify-center"><i class="pi pi-truck" /></span><span class="text-lg font-semibold">Transport Dashboard</span></div>
      <div class="flex items-center gap-2 text-[12px]">
        <span class="pill"><i class="pi pi-calendar" /> PERIOD <b>{{ period }}</b></span>
        <button class="pill" @click="load"><i class="pi pi-refresh" /></button>
        <span class="pill"><span class="w-1.5 h-1.5 rounded-full bg-emerald-500 inline-block" /> Auto</span>
        <span class="pill font-mono">{{ clock }} · {{ today }}</span>
      </div>
    </div>

    <div class="sec">Operations on Today</div>
    <div class="grid grid-cols-6 gap-3">
      <Tile v-for="t in todayTiles" :key="t.k" v-bind="t" :value="d.today[t.k]" @click="show(t.k, 'today')" />
    </div>
    <div class="sec">Overall Overview</div>
    <div class="grid grid-cols-7 gap-3">
      <Tile v-for="t in overallTiles" :key="t.k" v-bind="t" :value="d.overall[t.k]" @click="show(t.k, 'overall')" />
    </div>

    <div class="grid grid-cols-2 gap-4">
      <div class="card"><Head icon="pi pi-chart-bar" color="bg-emerald-50 text-emerald-600" title="Revenue vs Cost" sub="Billing vs Transporter Payout" />
        <SimpleChart type="bar" :labels="d.revenue_vs_cost.map(x => x.month)" :series="[d.revenue_vs_cost.map(x => x.revenue), d.revenue_vs_cost.map(x => x.cost)]" :legend="['Revenue', 'Cost']" :colors="['#10b981', '#f87171']" hide-values /></div>
      <div class="card"><Head icon="pi pi-box" color="bg-orange-50 text-orange-500" title="Monthly Tonnage" sub="Chargeable Weight (tons)" />
        <SimpleChart type="line" :labels="d.monthly_tonnage.map(x => x.month)" :series="[d.monthly_tonnage.map(x => x.tonnes)]" :colors="['#f59e0b']" /></div>
      <div class="card"><Head icon="pi pi-chart-pie" color="bg-violet-50 text-violet-600" title="Booking Distribution" sub="Current status breakdown" />
        <table class="w-full text-[12px]"><thead><tr class="text-slate-400 text-left"><th class="py-2">#</th><th>STATUS</th><th class="text-right">COUNT</th><th class="text-right">VOLUME %</th></tr></thead>
          <tbody><tr v-for="(b, i) in d.booking_distribution" :key="b.status" class="border-t border-slate-100 cursor-pointer hover:bg-slate-50" @click="show(b.key, 'overall')"><td class="py-2">{{ i + 1 }}</td><td>{{ b.status }}</td><td class="text-right font-semibold">{{ b.count }}</td>
            <td class="text-right w-40"><div class="flex items-center gap-2 justify-end"><div class="h-1.5 bg-slate-100 rounded w-20"><div class="h-1.5 bg-violet-500 rounded" :style="{ width: pct(b.count) + '%' }" /></div>{{ pct(b.count) }}%</div></td></tr></tbody></table></div>
      <div class="card"><Head icon="pi pi-wallet" color="bg-cyan-50 text-cyan-600" title="Freight Revenue" sub="Monthly trend comparison" />
        <SimpleChart type="bar" :labels="d.freight_revenue.map(x => x.month)" :series="[d.freight_revenue.map(x => x.amount)]" :colors="['#06b6d4']" hide-values /></div>
    </div>
    <div class="text-[11px] text-slate-400">Last updated: {{ d.last_updated }} · Click any tile to see its bookings</div>
    <BookingListModal :open="!!sel" :status="sel?.status" :scope="sel?.scope" @close="sel = null" />
  </div>
</template>

<script setup>
import { computed, h, onMounted, onUnmounted, ref } from 'vue';
import SimpleChart from '@/components/SimpleChart.vue';
import BookingListModal from '@/components/BookingListModal.vue';
import { useDash } from '@/composables/useDash';
const { data: d, load } = useDash('transport');
const sel = ref(null);
const show = (status, scope) => { sel.value = { status, scope }; };
const clock = ref(''); let t;
onMounted(() => { const f = () => (clock.value = new Date().toLocaleTimeString('en-GB')); f(); t = setInterval(f, 1000); }); onUnmounted(() => clearInterval(t));
const today = new Date().toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' });
const period = `${today} - ${today}`;
const total = computed(() => d.value.booking_distribution.reduce((a, b) => a + b.count, 0));
const pct = (c) => Math.round((100 * c) / Math.max(1, total.value));
const T = (k, label, sub, emoji, color) => ({ k, label, sub, emoji, color });
const todayTiles = [T('draft', 'Draft', 'Draft bookings created', '📝', '#94a3b8'), T('booked', 'Booked', 'Transport booked', '📦', '#3b82f6'),
  T('trip_started', 'Trip Started', 'Trips started', '🚚', '#f59e0b'), T('trip_completed', 'Trip Completed', 'Trips completed', '📍', '#ef4444'),
  T('pod_uploaded', 'POD Uploaded', 'POD uploaded', '🧾', '#10b981'), T('pod_verified', 'POD Verified', 'POD verified', '✅', '#8b5cf6')];
const overallTiles = [T('draft', 'Draft', 'Draft bookings', '📝', '#94a3b8'), T('booked', 'Booked', 'Transport booked', '📦', '#3b82f6'),
  T('trip_started', 'Trip Started', 'Trips in progress', '🚚', '#f59e0b'), T('trip_completed', 'Trip Completed', 'Trips awaiting POD', '📍', '#ef4444'),
  T('pod_uploaded', 'POD Uploaded', 'POD uploaded', '🧾', '#10b981'), T('pod_verified', 'POD Verified', 'POD verified', '✅', '#8b5cf6'),
  T('completed', 'Completed', 'Completed bookings', '☑️', '#14b8a6')];
const Tile = (p) => h('div', { class: 'bg-white border border-slate-200 rounded-xl p-3 cursor-pointer hover:shadow-md transition', onClick: p.onClick, style: { borderTop: `3px solid ${p.color}` } }, [
  h('div', { class: 'flex justify-between items-center' }, [h('span', { class: 'text-xl' }, p.emoji), h('span', { class: 'text-2xl font-bold', style: { color: p.color } }, p.value ?? 0)]),
  h('div', { class: 'text-[11px] font-bold uppercase mt-1' }, p.label), h('div', { class: 'text-[10px] text-slate-400' }, p.sub)]);
const Head = (p) => h('div', { class: 'flex items-center justify-between mb-2' }, [h('div', { class: 'flex items-center gap-2' }, [
  h('span', { class: `w-8 h-8 rounded-md flex items-center justify-center ${p.color}` }, [h('i', { class: p.icon })]),
  h('div', [h('div', { class: 'text-[13px] font-semibold' }, p.title), h('div', { class: 'text-[11px] text-slate-400' }, p.sub)])]),
  h('span', { class: 'text-slate-400 border border-slate-200 rounded px-2' }, '⋮')]);
</script>

<style scoped>
@reference "tailwindcss";
.card { @apply bg-white border border-slate-200 rounded-xl p-4; }
.pill { @apply border border-slate-200 rounded-md px-2 py-1 flex items-center gap-1 bg-white; }
.sec { @apply text-[11px] font-bold uppercase text-slate-500 tracking-wide; }
</style>
