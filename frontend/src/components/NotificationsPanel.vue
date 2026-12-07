<template>
  <Teleport to="body">
    <div v-if="open" class="np-backdrop" @click="$emit('close')" />
    <transition name="np-slide">
      <aside v-if="open" class="np" @click.stop>
        <div class="np-head">
          <h2>Notifications</h2>
          <button class="np-x" title="Close" @click="$emit('close')"><i class="pi pi-times" /></button>
        </div>

        <div class="np-search">
          <i class="pi pi-search" />
          <input v-model="q" placeholder="Search notifications..." @input="debouncedLoad" />
        </div>

        <div class="np-actions">
          <button class="np-pill" :disabled="!items.length" @click="mark(true)">Read All</button>
          <button class="np-pill" :disabled="!items.length" @click="mark(false)">Unread All</button>
          <button class="np-pill ml-auto" :disabled="!items.length" @click="clearAll">Clear All</button>
        </div>

        <div class="np-list">
          <div v-if="loading && !items.length" class="np-empty">Loading…</div>
          <div v-else-if="!items.length" class="np-empty">{{ q ? 'No notifications match your search' : 'No notifications' }}</div>
          <div v-for="n in items" :key="n.id" class="np-card" :class="{ unread: !n.read }" @click="toggleRead(n)">
            <i class="pi pi-bell np-bell" />
            <div class="np-body">
              <div class="np-title">{{ n.title }}</div>
              <div class="np-text">{{ n.text }}</div>
              <div class="np-meta">{{ n.read ? 'Read' : 'Unread' }} · {{ ago(n.time) }}</div>
            </div>
            <button class="np-del" title="Delete" @click.stop="remove(n)"><i class="pi pi-trash" /></button>
          </div>
        </div>
      </aside>
    </transition>
  </Teleport>
</template>

<script setup>
import { ref, watch } from 'vue';
import { apiClient } from '@/core/api/apiClient';

const props = defineProps({ open: Boolean });
const emit = defineEmits(['close', 'changed']);
const items = ref([]); const q = ref(''); const loading = ref(false);

async function load() {
  loading.value = true;
  try { items.value = (await apiClient.get('/iot/dash/notifications', { params: { limit: 100, q: q.value } })).data || []; }
  catch { /* backend offline */ }
  loading.value = false;
}
let t = null;
function debouncedLoad() { clearTimeout(t); t = setTimeout(load, 250); }
const changed = () => emit('changed');

async function mark(read) {
  items.value.forEach(n => { n.read = read; });
  await apiClient.post('/iot/dash/notifications/mark', { all: true, read }).catch(() => {});
  changed();
}
async function toggleRead(n) {
  n.read = !n.read;
  await apiClient.post('/iot/dash/notifications/mark', { ids: [n.id], read: n.read }).catch(() => {});
  changed();
}
async function remove(n) {
  items.value = items.value.filter(x => x.id !== n.id);
  await apiClient.post('/iot/dash/notifications/clear', { ids: [n.id] }).catch(() => {});
  changed();
}
async function clearAll() {
  items.value = [];
  await apiClient.post('/iot/dash/notifications/clear', { all: true }).catch(() => {});
  changed();
}

function ago(ts) {
  const d = new Date(ts); if (isNaN(d)) return ts || '';
  const s = Math.max(0, (Date.now() - d.getTime()) / 1000);
  if (s < 60) return 'just now';
  if (s < 3600) return `${Math.floor(s / 60)}m ago`;
  if (s < 86400) return `${Math.floor(s / 3600)}h ago`;
  return `${Math.floor(s / 86400)}d ago`;
}

let timer = null;
watch(() => props.open, (o) => {
  clearInterval(timer);
  if (o) { load(); timer = setInterval(load, 15000); }
});
</script>

<style scoped>
.np-backdrop { position: fixed; inset: 0; z-index: 1999; background: transparent; }
.np { position: fixed; top: 12px; right: 12px; bottom: 12px; width: 448px; max-width: calc(100vw - 24px); z-index: 2000;
  background: #fff; border-radius: 18px; box-shadow: 0 20px 50px rgba(15, 23, 42, .18); display: flex; flex-direction: column; font-family: inherit; }
.np-head { display: flex; align-items: center; justify-content: space-between; padding: 22px 16px 14px 18px; }
.np-head h2 { font-size: 18px; font-weight: 700; color: #1e293b; margin: 0; }
.np-x { width: 40px; height: 40px; border-radius: 50%; border: 1.5px solid #334155; background: #fff; color: #334155; display: grid; place-items: center; cursor: pointer; }
.np-x:hover { background: #f1f5f9; }
.np-search { margin: 0 16px; display: flex; align-items: center; gap: 10px; border: 1px solid #e2e8f0; border-radius: 8px; padding: 0 12px; height: 36px; }
.np-search i { color: #64748b; font-size: 14px; }
.np-search input { border: 0; outline: 0; flex: 1; font-size: 13px; color: #334155; background: transparent; }
.np-actions { display: flex; gap: 8px; padding: 10px 16px 14px; border-bottom: 1px solid #f1f5f9; }
.np-pill { background: #fde2e2; color: #c81e1e; font-weight: 600; font-size: 13px; border: 0; border-radius: 8px; padding: 5px 12px; cursor: pointer; }
.np-pill:hover:not(:disabled) { background: #fbd0d0; }
.np-pill:disabled { opacity: .5; cursor: default; }
.ml-auto { margin-left: auto; }
.np-list { flex: 1; overflow-y: auto; padding: 14px 16px; display: flex; flex-direction: column; gap: 12px; }
.np-empty { text-align: center; color: #94a3b8; font-size: 13px; padding: 40px 0; }
.np-card { display: flex; gap: 12px; align-items: flex-start; border: 1px solid #e5e7eb; border-radius: 12px; padding: 16px 14px; background: #fff; cursor: pointer; }
.np-card.unread { background: #fff5f5; border-color: #fde2e2; }
.np-bell { color: #dc2626; font-size: 18px; margin-top: 2px; }
.np-body { flex: 1; min-width: 0; }
.np-title { font-size: 14px; color: #475569; }
.np-text { font-size: 13px; color: #475569; margin-top: 4px; }
.np-card.unread .np-title, .np-card.unread .np-text { color: #0f172a; font-weight: 700; }
.np-meta { font-size: 11px; color: #64748b; margin-top: 8px; }
.np-del { border: 0; background: transparent; color: #94a3b8; cursor: pointer; padding: 2px; }
.np-del:hover { color: #dc2626; }
.np-slide-enter-active, .np-slide-leave-active { transition: transform .18s ease, opacity .18s ease; }
.np-slide-enter-from, .np-slide-leave-to { transform: translateX(24px); opacity: 0; }
</style>
