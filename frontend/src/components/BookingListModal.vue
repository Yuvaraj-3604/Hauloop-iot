<template>
  <div v-if="open" class="fixed inset-0 z-[1000] bg-slate-900/40 flex items-start justify-center pt-10" @click.self="$emit('close')">
    <div class="bg-white rounded-xl shadow-2xl w-[min(1200px,94vw)] max-h-[85vh] flex flex-col">
      <div class="flex items-center justify-between px-5 py-4 border-b border-slate-200">
        <div>
          <div class="text-lg font-semibold">{{ data?.status }} bookings <span class="text-slate-400 font-normal">· {{ scope === 'today' ? 'Today' : 'Overall' }}</span></div>
          <div class="text-[12px] text-slate-500">{{ rows.length }} of {{ data?.count ?? 0 }} bookings</div>
        </div>
        <div class="flex items-center gap-2">
          <div class="flex items-center gap-2 border border-slate-200 rounded-md px-2 py-1.5 text-[12px]"><i class="pi pi-search text-slate-400" /><input v-model="q" placeholder="Search booking, client, route, vehicle..." class="outline-none w-64" /></div>
          <button class="w-8 h-8 rounded-md hover:bg-slate-100" @click="$emit('close')"><i class="pi pi-times" /></button>
        </div>
      </div>
      <div class="overflow-auto">
        <div v-if="loading" class="p-10 text-center text-slate-400 text-[13px]"><i class="pi pi-spin pi-spinner mr-2" />Loading bookings…</div>
        <div v-else-if="!rows.length" class="p-10 text-center text-slate-400 text-[13px]">No bookings in this status.</div>
        <table v-else class="w-full text-[12px]">
          <thead class="sticky top-0 bg-slate-50"><tr class="text-left text-slate-500 text-[10.5px] uppercase">
            <th class="px-4 py-2.5">Booking No</th><th>Created</th><th>Client</th><th>Route</th><th>Material</th><th>Weight</th><th>Vehicle / Driver</th><th>Pickup</th><th>ETA</th><th>POD</th><th>Status</th></tr></thead>
          <tbody>
            <tr v-for="b in rows" :key="b.booking_no" class="border-t border-slate-100 hover:bg-slate-50">
              <td class="px-4 py-2.5"><div class="font-semibold text-blue-600">{{ b.booking_no }}</div><div class="text-[10px] text-slate-400">{{ b.booking_type }} · {{ b.created_by }}</div></td>
              <td>{{ b.created }}</td><td class="font-medium">{{ b.client }}</td>
              <td>{{ b.from }} <i class="pi pi-arrow-right text-[9px] text-slate-400" /> {{ b.to }}</td>
              <td>{{ b.material }}</td><td>{{ b.weight_tons }} t</td>
              <td><div class="font-medium">{{ b.vehicle }}</div><div class="text-[10px] text-slate-400">{{ b.driver }}</div></td>
              <td>{{ b.pickup }}</td><td>{{ b.eta }}</td><td>{{ b.pod_no }}</td>
              <td><span class="px-2 py-0.5 rounded-full text-[10.5px] font-semibold" :style="{ background: color(b.status_key) + '1a', color: color(b.status_key) }">{{ b.status }}</span></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue';
import { apiClient } from '@/core/api/apiClient';

const props = defineProps({ open: Boolean, status: String, scope: { type: String, default: 'overall' } });
defineEmits(['close']);
const data = ref(null); const loading = ref(false); const q = ref('');
const COLORS = { draft: '#64748b', booked: '#3b82f6', trip_started: '#f59e0b', trip_completed: '#ef4444', pod_uploaded: '#10b981', pod_verified: '#8b5cf6', completed: '#14b8a6' };
const color = (k) => COLORS[k] || '#64748b';

watch(() => [props.open, props.status, props.scope], async ([o]) => {
  if (!o) return;
  q.value = ''; loading.value = true; data.value = null;
  try { data.value = (await apiClient.get('/iot/dash/bookings', { params: { status: props.status, scope: props.scope } })).data; } finally { loading.value = false; }
}, { immediate: true });

const rows = computed(() => {
  const s = q.value.trim().toLowerCase();
  const all = data.value?.rows || [];
  return s ? all.filter(b => [b.booking_no, b.client, b.from, b.to, b.vehicle, b.driver, b.material].join(' ').toLowerCase().includes(s)) : all;
});
</script>
