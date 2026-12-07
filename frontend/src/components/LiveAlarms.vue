<template>
  <!-- Live device alarms (real T98E e-lock): pop-up + sound + desktop notification on every page -->
  <div class="la-wrap">
    <transition-group name="la">
      <div v-for="a in shown" :key="a.id" class="la-card" :class="['la-' + a.severity, 'lak-' + a.kind]">
        <div class="la-ic"><i class="pi" :class="icon(a)" /></div>
        <div class="la-body">
          <div class="la-title">{{ a.title }}</div>
          <div class="la-sub">{{ a.vehicle }} · {{ a.device_label || 'Lock ' + a.lock_id }}</div>
          <div class="la-sub">{{ a.time.slice(11) }}<span v-if="a.address"> · {{ a.address }}</span></div>
          <div class="la-actions">
            <router-link :to="{ path: '/fleet-operations', query: { focus_vehicle: a.vehicle } }" class="la-btn" @click="ack(a)">View on map</router-link>
            <button class="la-btn la-ack" @click="ack(a)">{{ a.severity === 'critical' ? 'Acknowledge' : 'Dismiss' }}</button>
          </div>
        </div>
      </div>
    </transition-group>
    <!-- desktop (Windows) notifications are off: show how to turn them on -->
    <div v-if="perm !== 'granted' && perm !== 'unsupported' && !hideTip" class="la-tip">
      <i class="pi pi-bell" />
      <div class="flex-1">
        <b>Desktop alerts are off</b>
        <div v-if="perm === 'default'">Allow notifications to get E-Lock alerts in Windows.</div>
        <div v-else>Blocked in the browser. Click the 🔒 icon left of the address bar → Notifications → <b>Allow</b>, then reload.</div>
      </div>
      <button v-if="perm === 'default'" class="la-btn la-ack" @click="askPerm">Turn on</button>
      <button class="la-x" title="Hide" @click="hideTip = true"><i class="pi pi-times" /></button>
    </div>
    <button v-if="shown.length" class="la-mute" :title="muted ? 'Sound off' : 'Sound on'" @click="toggleMute"><i class="pi" :class="muted ? 'pi-volume-off' : 'pi-volume-up'" /></button>
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue';
import { apiClient } from '@/core/api/apiClient';

const SHOW_MS = 3000;   // pop-ups stay 3 seconds
const alarms = ref([]);
const shown = computed(() => alarms.value.slice(0, 4));
const muted = ref(localStorage.getItem('hauloop_alarm_mute') === '1');
let lastId = null; let timer = null; let ctx = null; let siren = null;

const perm = ref('Notification' in window ? Notification.permission : 'unsupported');
const hideTip = ref(false);
async function askPerm() {
  try { perm.value = await Notification.requestPermission(); } catch { /* ignore */ }
  if (perm.value === 'granted') new Notification('Hauloop alerts are on', { body: 'E-Lock open / close / tamper alerts will show here.', icon: '/notify-icon.png', badge: '/notify-icon.png' });
}
const icon = (a) => ({ opened: 'pi-lock-open', closed: 'pi-lock', sealed: 'pi-shield', unsealed: 'pi-exclamation-triangle', tamper: 'pi-bolt', ignition_on: 'pi-key', ignition_off: 'pi-power-off', camera: 'pi-video', cam_eyes: 'pi-eye-slash', cam_fatigue: 'pi-eye-slash', cam_smoking: 'pi-cloud', cam_phone: 'pi-phone', cam_distraction: 'pi-exclamation-circle', cam_overspeed: 'pi-gauge', cam_accel: 'pi-angle-double-up', cam_brake: 'pi-angle-double-down', cam_turn: 'pi-replay', cam_collision: 'pi-car', cam_adas: 'pi-exclamation-triangle' }[a.kind] || 'pi-bell');

function audio() { if (!ctx) { try { ctx = new (window.AudioContext || window.webkitAudioContext)(); } catch { return null; } } if (ctx.state === 'suspended') ctx.resume(); return ctx; }
function beep(freq, start, dur, vol = 0.25, type = 'square') {
  const c = audio(); if (!c) return;
  const o = c.createOscillator(); const g = c.createGain();
  o.type = type; o.frequency.value = freq; g.gain.value = vol;
  o.connect(g); g.connect(c.destination); o.start(c.currentTime + start); o.stop(c.currentTime + start + dur);
}
function play(a) {
  if (muted.value) return;
  if (a.kind === 'tamper' || a.kind === 'opened') {        // alarm: repeating two-tone siren until acknowledged
    const run = () => { for (let i = 0; i < 4; i++) { beep(960, i * 0.5, 0.25); beep(640, i * 0.5 + 0.25, 0.25); } };
    run();   // ~2 s alarm burst
  } else if (a.kind === 'unsealed') { beep(700, 0, 0.2, 0.2); beep(700, 0.3, 0.2, 0.2); }
  else if (a.kind === 'ignition_on') { beep(660, 0, 0.18, 0.2, 'triangle'); beep(990, 0.22, 0.25, 0.2, 'triangle'); }
  else { beep(880, 0, 0.15, 0.15, 'sine'); beep(1320, 0.18, 0.2, 0.15, 'sine'); }   // closed / sealed: soft chime
}
function stopSiren() { if (siren) { clearInterval(siren); siren = null; } }
function desktop(a) {
  try {
    if (!('Notification' in window)) return;
    perm.value = Notification.permission;
    if (Notification.permission === 'granted') new Notification(a.title, { body: `${a.vehicle}${a.device_label ? ' · ' + a.device_label : ''} · ${a.time.slice(11)}${a.address ? ' · ' + a.address : ''}`, icon: '/notify-icon.png', badge: '/notify-icon.png', tag: `alarm-${a.id}-${a.time}`, renotify: true, requireInteraction: false });
  } catch { /* ignore */ }
}
function ack(a) { alarms.value = alarms.value.filter(x => x.id !== a.id); if (!alarms.value.some(x => x.severity === 'critical')) stopSiren(); }
function toggleMute() { muted.value = !muted.value; localStorage.setItem('hauloop_alarm_mute', muted.value ? '1' : '0'); window.dispatchEvent(new CustomEvent('hauloop-mute', { detail: muted.value })); if (muted.value) stopSiren(); }
const onMute = (e) => { muted.value = e.detail; if (muted.value) stopSiren(); };

let boot = null;
async function poll() {
  try {
    const r = (await apiClient.get('/iot/real/alarms', { params: { after: lastId ?? 0 } })).data;
    if (lastId === null) { lastId = r.last_id; boot = r.boot; return; }   // don't replay old alarms on page load
    if (r.boot !== boot || r.last_id < lastId) { lastId = 0; boot = r.boot; } // backend restarted: its alarm numbers start again at 1
    const fresh = (r.alarms || []).filter(a => a.id > lastId).sort((x, y) => x.id - y.id);
    for (const a of fresh) { alarms.value.unshift(a); play(a); desktop(a); setTimeout(() => ack(a), String(a.kind || '').startsWith('cam_') ? 8000 : SHOW_MS); }   // every alert disappears by itself
    lastId = Math.max(lastId, r.last_id);
  } catch { /* backend offline */ }
}
const unlock = () => { audio(); if ('Notification' in window) perm.value = Notification.permission; };
// Browsers slow down timers in a background tab (to once a minute), so alerts came late.
// A Web Worker timer is not slowed down -> the alarm check runs every second even when the tab is hidden.
let worker = null;
function startTicker() {
  try {
    const src = 'setInterval(() => postMessage(1), 1000);';
    worker = new Worker(URL.createObjectURL(new Blob([src], { type: 'text/javascript' })));
    worker.onmessage = () => poll();
    return true;
  } catch { return false; }
}
let busy = false;
const pollOnce = async () => { if (busy) return; busy = true; try { await poll(); } finally { busy = false; } };
const onVisible = () => { if (!document.hidden) pollOnce(); };
onMounted(() => { pollOnce(); if (startTicker()) { worker.onmessage = () => pollOnce(); } else { timer = setInterval(pollOnce, 1000); } document.addEventListener('visibilitychange', onVisible); window.addEventListener('click', unlock); window.addEventListener('hauloop-mute', onMute); setInterval(() => { if ('Notification' in window) perm.value = Notification.permission; }, 5000); });
onUnmounted(() => { clearInterval(timer); if (worker) worker.terminate(); document.removeEventListener('visibilitychange', onVisible); stopSiren(); window.removeEventListener('click', unlock); window.removeEventListener('hauloop-mute', onMute); });
</script>

<style scoped>
.la-wrap { position: fixed; top: 64px; right: 18px; z-index: 5000; display: flex; flex-direction: column; gap: 10px; align-items: flex-end; pointer-events: none; }
.la-card { pointer-events: auto; width: 340px; display: flex; gap: 12px; background: #fff; border-radius: 12px; padding: 12px 14px; box-shadow: 0 12px 32px rgba(15,23,42,.22); border-left: 5px solid #64748b; }
.la-critical { border-left-color: #dc2626; animation: la-pulse 1s ease-in-out infinite alternate; }
.la-warning { border-left-color: #f59e0b; }
.la-info { border-left-color: #16a34a; }
@keyframes la-pulse { from { box-shadow: 0 12px 32px rgba(220,38,38,.25); } to { box-shadow: 0 12px 40px rgba(220,38,38,.6); } }
.la-ic { width: 38px; height: 38px; border-radius: 50%; display: flex; align-items: center; justify-content: center; flex-shrink: 0; background: #f1f5f9; color: #475569; font-size: 16px; }
.la-critical .la-ic { background: #fee2e2; color: #dc2626; }
.la-warning .la-ic { background: #fef3c7; color: #d97706; }
.la-info .la-ic { background: #dcfce7; color: #16a34a; }
/* driver eyes closed / fatigue: blue */
.la-card.lak-cam_eyes, .la-card.lak-cam_fatigue { border-left-color: #2563eb; background: #eff6ff; animation: la-pulse-blue 1s ease-in-out infinite alternate; }
.lak-cam_eyes .la-ic, .lak-cam_fatigue .la-ic { background: #dbeafe !important; color: #2563eb !important; }
.lak-cam_eyes .la-title, .lak-cam_fatigue .la-title { color: #1d4ed8 !important; }
@keyframes la-pulse-blue { from { box-shadow: 0 12px 32px rgba(37,99,235,.25); } to { box-shadow: 0 12px 40px rgba(37,99,235,.6); } }
.la-body { flex: 1; min-width: 0; }
.la-title { font-size: 13.5px; font-weight: 800; color: #0f172a; }
.la-critical .la-title { color: #b91c1c; }
.la-sub { font-size: 11.5px; color: #64748b; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.la-actions { display: flex; gap: 8px; margin-top: 8px; }
.la-btn { font-size: 11.5px; font-weight: 600; padding: 4px 10px; border-radius: 6px; border: 1px solid #e2e8f0; background: #fff; color: #334155; text-decoration: none; cursor: pointer; }
.la-ack { background: #0f172a; color: #fff; border-color: #0f172a; }
.la-tip { pointer-events: auto; width: 340px; display: flex; gap: 10px; align-items: center; background: #0f172a; color: #e2e8f0; border-radius: 12px; padding: 10px 12px; font-size: 11.5px; box-shadow: 0 10px 28px rgba(15,23,42,.3); }
.la-tip b { color: #fff; }
.la-tip .la-ack { background: #dc2626; border-color: #dc2626; color: #fff; }
.la-tip .pi-bell { color: #fbbf24; font-size: 16px; }
.la-x { background: transparent; border: none; color: #94a3b8; cursor: pointer; }
.la-mute { pointer-events: auto; width: 32px; height: 32px; border-radius: 50%; border: none; background: #0f172a; color: #fff; cursor: pointer; }
.la-enter-from, .la-leave-to { opacity: 0; transform: translateX(30px); }
.la-enter-active, .la-leave-active { transition: all .25s ease; }
</style>
