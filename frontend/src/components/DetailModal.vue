<template>
  <Transition name="dr">
    <div v-if="kind" class="fixed inset-0 z-[1000] bg-slate-900/30 flex justify-end" @click.self="$emit('close')">
      <aside class="bg-white w-[min(560px,96vw)] h-full shadow-2xl flex flex-col">
        <div class="flex items-start justify-between px-5 pt-5 pb-3">
          <div><div class="text-xl font-semibold">{{ data?.title || 'Loading…' }}</div><div class="text-[12px] text-slate-500">{{ data?.count ?? 0 }} records · All time</div></div>
          <button class="w-8 h-8 rounded-md hover:bg-slate-100" @click="$emit('close')"><i class="pi pi-times" /></button>
        </div>
        <div class="px-5 pb-2"><div class="flex items-center gap-2 border border-slate-200 rounded-md px-2 py-1.5 text-[12px]"><i class="pi pi-search text-slate-400" /><input v-model="q" placeholder="Search..." class="outline-none w-full" /></div></div>
        <div class="flex-1 overflow-auto px-3">
          <div v-if="loading" class="p-10 text-center text-slate-400 text-[13px]"><i class="pi pi-spin pi-spinner mr-2" />Loading…</div>
          <div v-else-if="!rows.length" class="p-10 text-center text-slate-400 text-[13px]">No records.</div>
          <template v-else>
            <div v-for="(r, i) in rows" :key="i" class="rounded-lg px-3 py-2.5 hover:bg-slate-50 cursor-pointer" @click="open = open === i ? null : i">
              <div class="flex items-center gap-3">
                <div class="flex-1 min-w-0">
                  <div class="text-[13px] font-semibold truncate">{{ r[cols[0]?.field] }}</div>
                  <div class="text-[11px] text-slate-500 truncate">{{ sub(r) }}</div>
                </div>
                <div class="text-[12px] text-slate-600 text-right">{{ right(r) }}</div>
                <span v-if="badge(r)" class="text-[10.5px] font-semibold px-1.5 py-0.5 rounded" :class="badgeCls(badge(r))">{{ badge(r) }}</span>
                <i class="pi text-slate-400 text-[11px]" :class="open === i ? 'pi-angle-down' : 'pi-angle-right'" />
              </div>
              <div v-if="open === i" class="grid grid-cols-2 gap-x-4 gap-y-1 mt-2 pt-2 border-t border-slate-100 text-[11.5px]">
                <template v-for="c in cols" :key="c.field"><div class="text-slate-400">{{ c.header }}</div><div class="font-medium">{{ r[c.field] ?? '—' }}</div></template>
              </div>
            </div>
          </template>
        </div>
        <div class="px-5 py-3 border-t border-slate-100 text-[12px] text-red-600 font-semibold">Showing {{ rows.length }} of {{ data?.count ?? 0 }} →</div>
      </aside>
    </div>
  </Transition>
</template>

<script setup>
// Right-side drawer list (same pattern as production "Open job cards / Open incidents").
// Rows come from /iot/dash/detail; row count always equals the number on the card that was clicked.
import { computed, ref, watch } from 'vue';
import { apiClient } from '@/core/api/apiClient';
const props = defineProps({ kind: String });
defineEmits(['close']);
const data = ref(null); const loading = ref(false); const q = ref(''); const open = ref(null);
watch(() => props.kind, async (k) => {
  if (!k) return;
  q.value = ''; open.value = null; data.value = null; loading.value = true;
  try { data.value = (await apiClient.get('/iot/dash/detail', { params: { kind: k } })).data; } finally { loading.value = false; }
}, { immediate: true });
const cols = computed(() => data.value?.columns || []);
const rows = computed(() => {
  const s = q.value.trim().toLowerCase(); const all = data.value?.rows || [];
  return s ? all.filter(r => JSON.stringify(r).toLowerCase().includes(s)) : all;
});
const BADGE_FIELDS = ['priority', 'severity', 'status'];
const badgeField = computed(() => BADGE_FIELDS.find(f => cols.value.some(c => c.field === f)));
const badge = (r) => (badgeField.value ? r[badgeField.value] : null);
const sub = (r) => cols.value.slice(1, 3).filter(c => c.field !== badgeField.value).map(c => r[c.field]).filter(v => v != null && v !== '—').join(' · ');
const right = (r) => { const c = cols.value.slice(3).find(c => c.field !== badgeField.value && c.field !== 'status'); return c ? r[c.field] : ''; };
const badgeCls = (v) => {
  const s = String(v).toLowerCase();
  if (['critical', 'breakdown', 'late', 'expired', 'high'].some(k => s.includes(k))) return 'bg-red-50 text-red-600';
  if (['medium', 'at risk', 'pending', 'in service', 'idle', 'due'].some(k => s.includes(k))) return 'bg-amber-50 text-amber-600';
  if (['low', 'on trip', 'on track', 'approved', 'in progress'].some(k => s.includes(k))) return 'bg-blue-50 text-blue-600';
  return 'bg-emerald-50 text-emerald-600';
};
</script>

<style scoped>
.dr-enter-active, .dr-leave-active { transition: opacity .18s; }
.dr-enter-active aside, .dr-leave-active aside { transition: transform .22s ease; }
.dr-enter-from, .dr-leave-to { opacity: 0; }
.dr-enter-from aside, .dr-leave-to aside { transform: translateX(100%); }
</style>
