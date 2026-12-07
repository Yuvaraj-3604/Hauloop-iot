<template>
  <div class="p-4 space-y-4 text-slate-800" v-if="d">
    <div class="flex justify-between items-start">
      <div><div class="text-2xl font-bold">Transport Ops Cockpit</div><div class="text-[12px] text-slate-500">Loads, trucks and cash — what needs attention today</div><div class="text-[11px] text-emerald-600">● Updated just now · {{ d.period }}</div></div>
      <div class="flex gap-2 items-center"><i class="pi pi-refresh text-slate-400" /><button class="btn-o">✦ Transport AI <span class="bg-red-500 text-white px-1 rounded text-[10px]">AI</span></button><button class="btn-red">+ New booking</button></div>
    </div>
    <div class="flex gap-2"><select class="sel"><option>Transporter  All transporters</option></select><select class="sel"><option>Branch  All branches</option></select><select class="sel"><option>Transport client  All transport clients</option></select><span class="sel">Period  {{ d.period }}</span></div>

    <div class="grid grid-cols-5 gap-3">
      <div class="kpi" @click="dk = 'tms_promise'"><div class="kl">Delivered on promise <i class="pi pi-check-circle text-red-500" /></div><div class="kv">{{ d.kpi.on_promise }}%</div><div class="ks text-emerald-600">▲ vs previous 29 days · target 90%</div></div>
      <div class="kpi" @click="dk = 'tms_delivered'"><div class="kl">Loads delivered <i class="pi pi-box text-red-500" /></div><div class="kv">{{ d.kpi.loads_delivered }}</div><div class="ks">Delivered by own trucks</div></div>
      <div class="kpi" @click="dk = 'tms_revenue'"><div class="kl">Revenue <i class="pi pi-wallet text-red-500" /></div><div class="kv">{{ inr(d.kpi.revenue) }}</div><div class="ks">Own trucks · hired 0</div></div>
      <div class="kpi" @click="dk = 'tms_overdue'"><div class="kl">Cash overdue <i class="pi pi-clock text-red-500" /></div><div class="kv">{{ inr(d.kpi.cash_overdue) }}</div><div class="ks">3 invoices · as of today</div></div>
      <div class="kpi" @click="dk = 'tms_ontrip'"><div class="kl">Own trucks on trip <i class="pi pi-truck text-red-500" /></div><div class="kv">{{ d.kpi.own_on_trip }} / {{ d.kpi.own_total }}</div><div class="ks">{{ Math.round(100 * d.kpi.own_on_trip / d.kpi.own_total) }}% right now</div></div>
    </div>

    <div class="card">
      <div class="font-semibold text-[14px]"><i class="pi pi-money-bill text-red-500 mr-2" />Order to cash</div><div class="text-[11px] text-slate-500 mb-3">Money stuck at each stage · as of now</div>
      <div class="grid grid-cols-6 gap-2"><div v-for="(o, oi) in d.order_to_cash" :key="o.label" @click="dk = 'tms_o2c_' + oi" class="rounded-lg p-3 border cursor-pointer hover:shadow-md" :style="{ borderTop: `3px solid ${o.color}`, background: o.color + '0d' }">
        <div class="text-[11px] text-slate-600">{{ o.label }}</div><div class="text-xl font-bold">{{ inr(o.amount) }}</div><div class="text-[10px] text-slate-500">{{ o.sub }}</div></div></div>
      <div class="border border-slate-200 rounded-lg mt-3">
        <div class="flex justify-between items-center px-3 py-2 border-b border-slate-200 text-[12px]"><b><span class="text-amber-500">■</span> Delivered loads with no POD yet — cannot be invoiced <span class="bg-slate-100 px-1.5 rounded-full">{{ d.no_pod.length }}</span></b><span class="btn-o">Trip completed · {{ d.no_pod.length }}</span></div>
        <table class="w-full text-[12px]"><thead><tr class="th"><th class="p-2">BOOKING</th><th>CLIENT · ROUTE</th><th>AMOUNT</th><th>WAITING</th><th>POD NO.</th><th>POD STATUS</th><th>WHY IT IS WAITING</th></tr></thead>
          <tbody><tr v-for="l in d.no_pod" :key="l.booking" class="border-t border-slate-100"><td class="p-2 font-semibold">{{ l.booking }}</td><td><div class="font-semibold">{{ l.client }}</div><div class="text-[10px] text-slate-400">{{ l.from }} → {{ l.to }}</div></td><td>{{ inr(l.amount) }}</td>
            <td><span class="bg-red-50 text-red-500 px-1.5 rounded">{{ l.waiting_days }} d</span></td><td>—</td><td><span class="bg-red-50 text-red-500 px-1.5 rounded text-[11px]">Not uploaded</span></td><td>Delivered</td></tr></tbody></table>
      </div>
    </div>

    <div class="card">
      <div class="flex justify-between"><div class="font-semibold text-[14px]"><i class="pi pi-list text-red-500 mr-2" />Bookings by status</div><span class="text-red-600 text-[12px] font-semibold">View all</span></div>
      <div class="grid grid-cols-7 gap-2 mt-3"><div v-for="(b, i) in d.by_status" :key="b.label" class="border rounded-lg p-2 cursor-pointer hover:shadow-md" @click="sel = b.key" :style="{ borderTop: `3px solid ${palette[i]}` }"><div class="text-[11px]">{{ b.label }}</div><div class="text-xl font-bold">{{ b.count }}</div><div class="text-[10px] text-slate-400">{{ b.sub }}</div></div></div>
    </div>

    <div class="grid grid-cols-2 gap-4">
      <div class="card">
        <div class="font-semibold text-[14px]"><i class="pi pi-clock text-red-500 mr-2" />Client promise</div>
        <div class="grid grid-cols-4 gap-2 mt-3">
          <div class="pb bg-emerald-50 border-emerald-500" @click="dk = 'tms_promise_delivered'"><div class="text-xl font-bold text-emerald-600">{{ d.promise.delivered }}</div>Delivered</div>
          <div class="pb bg-blue-50 border-blue-500" @click="dk = 'tms_promise_on_track'"><div class="text-xl font-bold text-blue-600">{{ d.promise.on_track }}</div>On track</div>
          <div class="pb bg-amber-50 border-amber-500" @click="dk = 'tms_promise_at_risk'"><div class="text-xl font-bold text-amber-600">{{ d.promise.at_risk }}</div>At risk</div>
          <div class="pb bg-red-50 border-red-500" @click="dk = 'tms_promise_late'"><div class="text-xl font-bold text-red-600">{{ d.promise.late }}</div>Late</div></div>
        <table class="w-full text-[11px] mt-3"><thead><tr class="th"><th class="p-1.5">BOOKING</th><th>FROM → TO</th><th>TRUCK</th><th>PROMISED</th><th>STATUS</th></tr></thead>
          <tbody><tr v-for="l in d.loads" :key="l.booking" class="border-t border-slate-100"><td class="p-1.5"><b>{{ l.booking }}</b><div class="text-[9px] text-slate-400">{{ l.client }}</div></td><td>{{ l.from }} → {{ l.to }}</td><td>{{ l.truck }}<div class="text-[9px] text-slate-400">{{ l.driver }}</div></td><td>{{ l.promised }}</td>
            <td><span class="px-1.5 rounded text-[10px]" :class="l.status === 'Late' ? 'bg-red-50 text-red-500' : l.status === 'On track' ? 'bg-blue-50 text-blue-600' : l.status === 'At risk' ? 'bg-amber-50 text-amber-600' : 'bg-emerald-50 text-emerald-600'">{{ l.status }}</span></td></tr></tbody></table>
      </div>
      <div class="card">
        <div class="flex justify-between"><div class="font-semibold text-[14px]"><i class="pi pi-truck text-red-500 mr-2" />Trucks right now</div><span class="text-red-600 text-[12px] font-semibold">Assign loads</span></div>
        <div class="grid grid-cols-4 gap-2 mt-3">
          <div class="pb bg-blue-50 border-blue-500" @click="dk = 'tms_ontrip'"><div class="text-xl font-bold">{{ d.trucks.on_trip }}</div>On a trip</div><div class="pb bg-emerald-50 border-emerald-500" @click="dk = 'tms_available'"><div class="text-xl font-bold">{{ d.trucks.available }}</div>Available</div>
          <div class="pb bg-slate-50 border-slate-500" @click="dk = 'fms_fleet'"><div class="text-xl font-bold">{{ d.trucks.own }}</div>Own fleet</div><div class="pb bg-slate-50 border-slate-400"><div class="text-xl font-bold">{{ d.trucks.hired }}</div>Hired trips</div></div>
        <div class="text-[12px] font-semibold mt-3"><span class="text-emerald-500">●</span> Available own trucks</div>
        <table class="w-full text-[11px] mt-1"><thead><tr class="th"><th class="p-1.5">TRUCK</th><th>BRANCH</th><th>LAST TRIP</th><th>UNUSED FOR</th></tr></thead>
          <tbody><tr v-for="t in d.trucks.available_list" :key="t.truck" class="border-t border-slate-100"><td class="p-1.5 font-semibold">{{ t.truck }}</td><td>{{ t.branch }}</td><td>{{ t.last_trip }}</td><td><span class="bg-amber-50 text-amber-600 px-1.5 rounded">{{ t.unused }}</span></td></tr></tbody></table>
      </div>
    </div>

    <div class="card">
      <div class="font-semibold text-[14px]"><i class="pi pi-users text-red-500 mr-2" />Clients</div><div class="text-[11px] text-slate-500 mb-2">{{ d.clients[0]?.client }} is your largest client this period</div>
      <table class="w-full text-[12px]"><thead><tr class="th"><th class="p-2">CLIENT</th><th>BOOKED</th><th>OPEN NOW</th><th>DELIVERED ON PROMISE</th><th>REVENUE</th><th>LAST BOOKING</th></tr></thead>
        <tbody><tr v-for="c in d.clients" :key="c.client" class="border-t border-slate-100"><td class="p-2 font-semibold">{{ c.client }}</td><td>{{ c.booked }}</td><td>{{ c.open }}</td>
          <td><div class="flex items-center gap-2"><div class="h-1.5 w-24 bg-slate-100 rounded"><div class="h-1.5 bg-emerald-500 rounded" :style="{ width: (100 * c.ontime / c.booked) + '%' }" /></div>{{ (100 * c.ontime / c.booked).toFixed(1) }}%</div></td><td>{{ inr(c.revenue) }}</td><td>{{ c.last }}</td></tr></tbody></table>
    </div>
    <div class="card">
      <div class="font-semibold text-[14px]"><i class="pi pi-directions text-red-500 mr-2" />Routes</div><div class="text-[11px] text-slate-500 mb-2">{{ d.routes[0]?.route }} carries the most loads</div>
      <table class="w-full text-[12px]"><thead><tr class="th"><th class="p-2">ROUTE</th><th>LOADS</th><th>ON TIME</th><th>REVENUE</th><th>TOP CLIENT</th></tr></thead>
        <tbody><tr v-for="r in d.routes" :key="r.route" class="border-t border-slate-100"><td class="p-2 font-semibold">{{ r.route }}</td><td>{{ r.loads }}</td>
          <td><div class="flex items-center gap-2"><div class="h-1.5 w-32 bg-slate-100 rounded"><div class="h-1.5 rounded" :class="r.ontime / r.loads < .9 ? 'bg-amber-500' : 'bg-emerald-500'" :style="{ width: (100 * r.ontime / r.loads) + '%' }" /></div>{{ (100 * r.ontime / r.loads).toFixed(1) }}%</div></td><td>{{ inr(r.revenue) }}</td><td class="text-[11px]">{{ r.client }}</td></tr></tbody></table>
    </div>
    <BookingListModal :open="!!sel" :status="sel" scope="overall" @close="sel = null" />
    <DetailModal :kind="dk" @close="dk = null" />
  </div>
</template>

<script setup>
import { ref } from 'vue';
import BookingListModal from '@/components/BookingListModal.vue';
import { inr, useDash } from '@/composables/useDash';
const sel = ref(null);
import DetailModal from '@/components/DetailModal.vue';
const dk = ref(null);
const { data: d } = useDash('tms');
const palette = ['#94a3b8', '#3b82f6', '#0ea5e9', '#f59e0b', '#f97316', '#16a34a', '#64748b'];
</script>

<style scoped>
@reference "tailwindcss";
.card { @apply bg-white border border-slate-200 rounded-xl p-4; }
.sel { @apply border border-slate-200 rounded-md px-2 py-1.5 text-[12px] bg-white; }
.btn-o { @apply border border-slate-200 rounded-md px-3 py-1.5 text-[12px] bg-white; }
.btn-red { @apply bg-red-600 text-white rounded-md px-3 py-1.5 text-[12px] font-semibold; }
.kpi { @apply bg-white border border-slate-200 rounded-xl p-4 cursor-pointer hover:shadow-md; }
.kl { @apply text-[12px] text-slate-500 flex justify-between; }
.kv { @apply text-2xl font-bold mt-1; }
.ks { @apply text-[11px] text-slate-500 mt-1; }
.th { @apply text-left text-slate-400 text-[10px]; }
.pb { @apply rounded-lg p-2 border-t-2 text-[11px] text-slate-600 cursor-pointer; }
</style>
