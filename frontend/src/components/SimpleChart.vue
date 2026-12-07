<template>
  <div class="sc">
    <div v-if="legend?.length" class="sc-legend">
      <span v-for="(l, i) in legend" :key="l"><i :style="{ background: colors[i] }" />{{ l }}</span>
    </div>
    <svg :viewBox="`0 0 ${W} ${H}`" preserveAspectRatio="none" class="sc-svg">
      <g v-for="t in ticks" :key="t">
        <line :x1="P" :x2="W - 8" :y1="y(t)" :y2="y(t)" stroke="#eef2f7" />
        <text v-if="!hideValues" :x="P - 6" :y="y(t) + 3" text-anchor="end" class="sc-t">{{ fmt(t) }}</text>
      </g>
      <template v-if="type === 'bar'">
        <g v-for="(lab, i) in labels" :key="lab">
          <rect v-for="(s, si) in series" :key="si"
            :x="bx(i, si)" :y="y(s[i] || 0)" :width="bw" :height="Math.max(0, y(0) - y(s[i] || 0))" :fill="colors[si]" rx="2" />
        </g>
      </template>
      <template v-else>
        <g v-for="(s, si) in series" :key="si">
          <path :d="area(s)" :fill="colors[si]" opacity=".12" />
          <path :d="line(s)" :stroke="colors[si]" stroke-width="2" fill="none" />
          <circle v-for="(v, i) in s" :key="i" :cx="cx(i)" :cy="y(v)" r="3" :fill="colors[si]" />
        </g>
      </template>
      <text v-for="(lab, i) in labels" :key="'l' + i" :x="cx(i)" :y="H - 4" text-anchor="middle" class="sc-t">{{ lab }}</text>
    </svg>
  </div>
</template>

<script setup>
import { computed } from 'vue';
const props = defineProps({
  type: { type: String, default: 'bar' },
  labels: { type: Array, default: () => [] },
  series: { type: Array, default: () => [] },
  colors: { type: Array, default: () => ['#10b981', '#f87171', '#3b82f6'] },
  legend: Array,
  height: { type: Number, default: 220 },
  hideValues: Boolean,
});
const W = 600, P = 46;
const H = computed(() => props.height).value;
const max = computed(() => {
  const m = Math.max(1, ...props.series.flat().map(Number));
  const p = Math.pow(10, Math.floor(Math.log10(m)));
  return Math.ceil(m / p) * p;
});
const ticks = computed(() => [0, 1, 2, 3, 4].map(i => (max.value / 4) * i));
const y = (v) => 10 + (H - 30) * (1 - v / max.value);
const n = computed(() => Math.max(1, props.labels.length));
const cx = (i) => P + ((W - 8 - P) / n.value) * (i + 0.5);
const slot = computed(() => (W - 8 - P) / n.value);
const bw = computed(() => Math.min(28, (slot.value * 0.6) / Math.max(1, props.series.length)));
const bx = (i, si) => cx(i) - (bw.value * props.series.length) / 2 + si * bw.value;
const line = (s) => s.map((v, i) => `${i ? 'L' : 'M'}${cx(i)},${y(v)}`).join(' ');
const area = (s) => `${line(s)} L${cx(s.length - 1)},${y(0)} L${cx(0)},${y(0)} Z`;
const fmt = (v) => (v >= 1000 ? `${Math.round(v / 100) / 10}k` : Math.round(v));
</script>

<style scoped>
.sc { width: 100%; }
.sc-svg { width: 100%; height: 220px; }
.sc-t { font-size: 10px; fill: #94a3b8; }
.sc-legend { display: flex; gap: 14px; justify-content: center; font-size: 11px; color: #475569; margin-bottom: 4px; }
.sc-legend i { display: inline-block; width: 22px; height: 9px; border-radius: 2px; margin-right: 5px; vertical-align: middle; }
</style>
