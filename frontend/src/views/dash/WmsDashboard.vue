<template>
  <div class="p-4 space-y-4 text-slate-800" v-if="d">
    <div class="flex justify-between items-center">
      <div class="flex bg-white border border-slate-200 rounded-lg p-0.5 text-[12px]"><button v-for="t in tabs" :key="t" class="px-3 py-1.5 rounded-md" :class="tab === t ? 'bg-slate-100 font-semibold' : 'text-slate-500'" @click="tab = t">{{ t }}</button></div>
      <div class="flex gap-2 items-center"><select class="sel"><option v-for="w in d.warehouses" :key="w">{{ w }}</option></select><i class="pi pi-refresh text-slate-400" /><span class="sel">● Auto</span></div>
    </div>
    <div class="flex justify-end gap-2"><span class="sel"><i class="pi pi-calendar" /> {{ dt }}</span><span class="sel font-mono">{{ clock }} · {{ today }}</span></div>

    <template v-if="tab === 'Outbound'">
      <div class="text-lg font-bold">Pick Dashboard</div>
      <div class="grid grid-cols-3 gap-4">
        <div class="pk border-t-blue-500" @click="dk = 'wms_pick_created'"><div class="flex justify-between"><span>📝</span><b class="text-xl">{{ d.pick.created }}</b></div><div class="pt">PICK CREATED</div><div class="ps">Picks created today</div></div>
        <div class="pk border-t-orange-500" @click="dk = 'wms_pick_started'"><div class="flex justify-between"><span>⚡</span><b class="text-xl">{{ d.pick.started }}</b></div><div class="pt">PICK STARTED</div><div class="ps">Picks currently in progress</div></div>
        <div class="pk border-t-emerald-500" @click="dk = 'wms_pick_completed'"><div class="flex justify-between"><span>✅</span><b class="text-xl">{{ d.pick.completed }}</b></div><div class="pt">PICK COMPLETED (LAST 30 DAYS)</div><div class="ps">Picks completed in the last 30 days</div></div>
      </div>
      <div class="flex justify-between items-end"><div class="text-lg font-bold">Outbound Dashboard</div><div class="text-[12px] text-slate-500">Cutoff Time: <b>{{ d.cutoff }}</b></div></div>
      <div class="bg-white border border-slate-200 rounded-xl grid grid-cols-5">
        <Box kind="pending_before" title="PENDING SO'S WHILE OPENING" :v="o.pending_before.total" color="text-blue-600" :sub="[['BACKLOG AWBS', o.pending_before.backlog, 'text-red-500'], ['WITHIN 1ST CUTOFF', o.pending_before.within, 'text-amber-500'], ['AFTER 1ST CUTOFF', o.pending_before.after, 'text-emerald-500']]" />
        <Box kind="received_today" title="SO'S RECEIVED TODAY" :v="o.received_today.total" color="text-blue-600" :sub="[['WITHIN TODAY CUTOFF', o.received_today.within, 'text-blue-500'], ['AFTER TODAY CUTOFF', o.received_today.after_today, 'text-amber-500'], ['AFTER TODAY CUTOFF', o.received_today.after_cutoff, 'text-emerald-500']]" />
        <Box kind="dispatched_today" title="SO'S DISPATCHED TODAY" :v="o.dispatched_today.total" color="text-emerald-600" :sub="[['WITHIN TODAY CUTOFF', o.dispatched_today.within, 'text-emerald-500'], ['AFTER TODAY CUTOFF', o.dispatched_today.after_today, 'text-amber-500'], ['AFTER TODAY CUTOFF', o.dispatched_today.after_cutoff, 'text-emerald-500']]" />
        <Box kind="total_pending" title="TOTAL SO'S PENDING" :v="o.total_pending.total" color="text-red-500" badge="PENDING" :sub="[['BACKLOG', o.total_pending.backlog, 'text-red-500'], ['WITHIN TODAY CUTOFF', o.total_pending.within, 'text-amber-500'], ['AFTER TODAY CUTOFF', o.total_pending.after, 'text-blue-500']]" />
        <Box title="ONTIME DISPATCH KPI TODAY" :v="o.otd_pct + '%'" color="text-blue-600" />
        <Box kind="no_action" title="SO'S RECEIVED BUT NO ACTION TAKEN" :v="o.no_action" color="text-blue-600" />
        <Box kind="yet_to_pick" title="SO'S YET TO BE PICKED" :v="o.yet_to_pick" color="text-violet-600" />
        <Box kind="shortfall" title="SO'S WITH SHORTFALL QUANTITY" :v="o.shortfall" color="text-blue-600" />
        <Box kind="picked_not_dispatched" title="BRNS — SO'S PICKED BUT NOT YET DISPATCHED" :v="o.picked_not_dispatched" color="text-blue-600" />
        <Box kind="cancelled" title="CANCELLED SO'S" :v="o.cancelled" color="text-blue-600" />
      </div>
    </template>
    <div v-else class="bg-white border border-slate-200 rounded-xl p-10 text-center text-slate-400 text-[13px]">{{ tab }} — dummy data not configured for this sub-tab yet.</div>
    <DetailModal :kind="dk" @close="dk = null" />
  </div>
</template>

<script setup>
import { computed, h, onMounted, onUnmounted, ref } from 'vue';
import { useDash } from '@/composables/useDash';
import DetailModal from '@/components/DetailModal.vue';
const dk = ref(null);
const { data: d } = useDash('wms');
const o = computed(() => d.value.outbound);
const tabs = ['Outbound', 'Facility Manager', 'Inbound', 'WMS Usage']; const tab = ref('Outbound');
const today = new Date().toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' });
const dt = new Date().toLocaleDateString('en-GB').replace(/\//g, '-');
const clock = ref(''); let t; onMounted(() => { const f = () => (clock.value = new Date().toLocaleTimeString('en-GB')); f(); t = setInterval(f, 1000); }); onUnmounted(() => clearInterval(t));
const Box = (p) => h('div', { class: 'border-r border-b border-slate-100 p-4 text-center relative' + (p.kind ? ' cursor-pointer hover:bg-slate-50' : ''), onClick: () => { if (p.kind) dk.value = 'wms_' + p.kind; } }, [
  p.badge ? h('span', { class: 'absolute top-2 right-2 bg-red-500 text-white text-[9px] px-1.5 rounded' }, p.badge) : null,
  h('div', { class: 'text-[10px] text-slate-500 font-semibold' }, p.title), h('div', { class: `text-4xl font-bold my-2 ${p.color}` }, p.v),
  p.sub ? h('div', { class: 'flex justify-around' }, p.sub.map(([l, v, c]) => h('div', { class: 'text-[9px] text-slate-400' }, [h('div', { class: `text-[13px] font-bold ${c}` }, v), l]))) : null]);
</script>

<style scoped>
@reference "tailwindcss";
.sel { @apply border border-slate-200 rounded-md px-2 py-1.5 text-[12px] bg-white flex items-center gap-1; }
.pk { @apply bg-white border border-slate-200 border-t-2 rounded-xl p-4 cursor-pointer hover:shadow-md; }
.pt { @apply text-[12px] font-bold mt-1; }
.ps { @apply text-[10px] text-slate-400; }
</style>
