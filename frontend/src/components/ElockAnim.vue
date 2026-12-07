<template>
  <!-- Animated padlock: the shackle lifts and swings open when the lock opens, drops and clicks shut when it closes -->
  <div class="ea" :class="[closed ? 'ea-closed' : 'ea-open', { 'ea-pulse': pulse }]">
    <svg viewBox="0 0 64 72" class="ea-svg" aria-hidden="true">
      <!-- shackle -->
      <g class="ea-shackle">
        <path d="M18 34 V22 a14 14 0 0 1 28 0 V34" fill="none" stroke="currentColor" stroke-width="6" stroke-linecap="round" />
      </g>
      <!-- body -->
      <rect x="8" y="32" width="48" height="36" rx="8" class="ea-body" />
      <circle cx="32" cy="47" r="5" class="ea-hole" />
      <rect x="29.5" y="49" width="5" height="10" rx="2.5" class="ea-hole" />
    </svg>
    <div class="ea-text">
      <div class="ea-state">{{ closed ? 'LOCKED' : 'OPEN' }}</div>
      <div v-if="sealed !== undefined" class="ea-seal">{{ sealed ? 'Sealed' : 'Not sealed' }}</div>
    </div>
    <!-- alarm sound on / off (shared with the alert pop-ups) -->
    <button class="ea-sound" :class="{ off: muted }" :title="muted ? 'Alarm sound OFF — click to turn on' : 'Alarm sound ON — click to turn off'" @click.stop="toggle">
      <i class="pi" :class="muted ? 'pi-volume-off' : 'pi-volume-up'" />
      <span>{{ muted ? 'Sound off' : 'Sound on' }}</span>
    </button>
  </div>
</template>

<script setup>
import { onMounted, onUnmounted, ref, watch } from 'vue';
const props = defineProps({ closed: { type: Boolean, default: true }, sealed: { type: Boolean, default: undefined } });
const pulse = ref(false);
const KEY = 'hauloop_alarm_mute';
const muted = ref(localStorage.getItem(KEY) === '1');
function toggle() {
  muted.value = !muted.value;
  localStorage.setItem(KEY, muted.value ? '1' : '0');
  window.dispatchEvent(new CustomEvent('hauloop-mute', { detail: muted.value }));
}
const sync = (e) => { muted.value = e.detail; };
onMounted(() => window.addEventListener('hauloop-mute', sync));
onUnmounted(() => window.removeEventListener('hauloop-mute', sync));
watch(() => props.closed, () => { pulse.value = false; requestAnimationFrame(() => { pulse.value = true; setTimeout(() => (pulse.value = false), 900); }); });
</script>

<style scoped>
.ea { display: flex; align-items: center; justify-content: center; gap: 12px; padding: 10px; border-radius: 10px; transition: background .4s; }
.ea-closed { background: #ecfdf5; color: #059669; }
.ea-open { background: #fff1f2; color: #e11d48; }
.ea-svg { width: 46px; height: 52px; overflow: visible; }
.ea-body { fill: currentColor; transition: fill .4s; }
.ea-hole { fill: #fff; }
/* shackle pivots on its right leg: closed = down, open = lifted and swung */
.ea-shackle { transform-box: view-box; transform-origin: 46px 34px; transition: transform .55s cubic-bezier(.34, 1.56, .64, 1); color: #64748b; }
.ea-closed .ea-shackle { transform: translateY(0) rotate(0deg); }
.ea-open .ea-shackle { transform: translateY(-9px) rotate(28deg); }
.ea-pulse .ea-svg { animation: ea-shake .45s ease .5s; }
.ea-closed.ea-pulse .ea-svg { animation: ea-click .35s ease .45s; }
@keyframes ea-shake { 0%, 100% { transform: rotate(0); } 25% { transform: rotate(-8deg); } 75% { transform: rotate(8deg); } }
@keyframes ea-click { 0% { transform: scale(1); } 50% { transform: scale(.9); } 100% { transform: scale(1); } }
.ea-sound { margin-left: auto; display: flex; flex-direction: column; align-items: center; gap: 2px; border: 1px solid currentColor; background: #fff; color: inherit; border-radius: 8px; padding: 5px 8px; font-size: 9px; font-weight: 800; cursor: pointer; }
.ea-sound i { font-size: 14px; }
.ea-sound.off { color: #94a3b8; border-color: #cbd5e1; }
.ea-state { font-size: 13px; font-weight: 900; letter-spacing: .12em; }
.ea-seal { font-size: 10px; font-weight: 700; opacity: .75; }
</style>
