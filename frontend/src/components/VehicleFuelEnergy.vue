<template>
<section class="fuel-dashboard">
<svg class="fd-defs" xmlns="http://www.w3.org/2000/svg"><defs>
<symbol id="fd-pump" viewBox="0 0 24 24"><path d="M3 21V3h12v18M1 21h16M5 6h8v6H5zM15 13h2a2 2 0 0 1 2 2v3a2 2 0 0 0 4 0V9l-4-4m1 2v4h3"/></symbol>
<symbol id="fd-drop" viewBox="0 0 24 24"><path d="M12 2C9 7 4 12 4 16a8 8 0 0 0 16 0c0-4-5-9-8-14Z M8 16a4 4 0 0 0 4 4"/></symbol>
<symbol id="fd-db" viewBox="0 0 24 24"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14c0 4 18 4 18 0V5M3 12c0 4 18 4 18 0"/></symbol>
<symbol id="fd-clock" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M12 6v6l5 3"/></symbol>
<symbol id="fd-chart" viewBox="0 0 24 24"><path d="M3 3v18h19M6 15l5-6 4 4 7-8"/></symbol>
<symbol id="fd-signal" viewBox="0 0 24 24"><path d="M4 21v-4m5 4v-8m5 8V9m5 12V3"/></symbol>
<symbol id="fd-power" viewBox="0 0 24 24"><path d="M8 2v6m8-6v6M4 8h16v4a8 8 0 0 1-16 0V8Zm8 12v3"/></symbol>
<symbol id="fd-layers" viewBox="0 0 24 24"><path d="m12 2 10 6-10 6L2 8Zm-10 11 10 6 10-6M2 18l10 6 10-6"/></symbol>
<symbol id="fd-gauge" viewBox="0 0 24 24"><path d="M4 20a10 10 0 1 1 16 0M12 14l5-6M5 12h2m10 0h2M12 5v2"/><circle cx="12" cy="14" r="2"/></symbol>
<symbol id="fd-arrows" viewBox="0 0 24 24"><path d="M3 7h18l-5-5m5 15H3l5 5M3 7l5 5m13 5-5-5"/></symbol>
<symbol id="fd-plus" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><path d="M7 12h10m-5-5v10"/></symbol>
<symbol id="fd-bolt" viewBox="0 0 24 24"><path d="m14 2-11 13h8l-1 7 11-13h-8z"/></symbol>
<symbol id="fd-pulse" viewBox="0 0 24 24"><path d="M1 12h5l3-8 5 16 3-8h6"/></symbol>
</defs></svg>
<header class="fd-card fd-header"><div class="fd-identity"><img class="fd-probe" :src="probeAsset" alt="Fuel level sensor" /><div><span class="fd-pill" :class="vehicle.online === true ? 'green' : 'neutral'">● {{ vehicle.online === true ? 'Tracker Online' : vehicle.online === false ? 'Tracker Offline' : 'Status unavailable' }}</span><h1>Fuel Level Input</h1><div class="fd-id">{{ sensor.imei || vehicle.vehicle_number || '—' }} <button v-if="sensor.imei" class="fd-copy" aria-label="Copy device ID" @click="copyId"><i class="pi pi-copy" /></button></div><div class="fd-tags"><span class="fd-pill orange">Vehicle telemetry</span><span class="fd-pill purple">{{ vehicle.vehicle_number || '—' }}</span><span v-if="sensor.model" class="fd-pill amber">{{ sensor.model }}</span></div></div></div>
<div class="fd-kpis">
<div class="fd-kpi"><svg class="fd-icon red"><use href="#fd-pump"/></svg><div><strong>{{ fmt(pct, '%') }}</strong><small>Current Fuel</small></div></div>
<div class="fd-kpi"><svg class="fd-icon blue"><use href="#fd-db"/></svg><div><strong>{{ fmt(litres, ' L') }}</strong><small>{{ capacity == null ? 'Tank capacity unavailable' : `≈ ${capacity} L (Tank)` }}</small></div></div>
<div class="fd-kpi"><svg class="fd-icon indigo"><use href="#fd-drop"/></svg><div><strong>{{ fmt(history.consumed_l, ' L') }}</strong><small>Reported decrease ({{ rangeLabel }})</small></div></div>
<div class="fd-kpi"><svg class="fd-icon indigo"><use href="#fd-clock"/></svg><div><strong>{{ lastReading }}</strong><small>Last Reading</small></div></div>
</div></header>
<nav class="fd-tabs" aria-label="Fuel views"><button  :class="{ active: tab === 'overview' }" @click="tab = 'overview'" :aria-pressed="tab === 'overview'"><svg class="fd-icon"><use href="#fd-layers"/></svg> Overview</button><button  :class="{ active: tab === 'logs' }" @click="tab = 'logs'" :aria-pressed="tab === 'logs'"><svg class="fd-icon"><use href="#fd-drop"/></svg> Refill / Drop Log</button></nav>
<div class="fd-grid" v-if="tab === 'overview'">
<div class="fd-column"><section class="fd-card fd-level"><div class="fd-level-inner"><div class="fd-tank" role="img" :aria-label="`Fuel level ${fmt(pct, '%')}`"><div class="fd-tank-cap"></div><div class="fd-liquid" v-if="pct != null" :style="{ '--fuel': `${Math.max(0, Math.min(100, pct))}%` }"></div><div class="fd-gloss"></div><div class="fd-drop-bubble"><svg class="fd-icon"><use href="#fd-drop"/></svg></div></div><div class="fd-current"><h2>Current Fuel Level</h2><div class="fd-percent">{{ fmt(pct, '%') }}</div><strong class="fd-muted">{{ fmt(litres, ' L') }} / {{ fmt(capacity, ' L') }}</strong><div class="fd-capacity"><svg class="fd-icon green-text"><use href="#fd-pump"/></svg> Tank Capacity: {{ fmt(capacity, ' L') }} {{ capacity != null ? '(estimated)' : '' }}</div></div><div class="fd-status"><div><svg class="fd-icon violet"><use href="#fd-pump"/></svg><span>Fuel Status</span><b class="fd-pill" :class="statusClass">{{ status }}</b></div><div><svg class="fd-icon green-text"><use href="#fd-signal"/></svg><span>Sensor Signal</span><b class="fd-pill neutral">{{ sensor.signal_status || '—' }}</b></div><div><svg class="fd-icon violet"><use href="#fd-power"/></svg><span>Tracker Supply</span><b class="fd-pill purple">{{ fmt(telemetry.external_voltage, ' V') }}</b></div></div></div></section>
<section class="fd-card fd-info"><h2><svg class="fd-icon violet"><use href="#fd-layers"/></svg> Device Information</h2><div class="fd-info-body"><dl><dt><svg class="fd-icon"><use href="#fd-layers"/></svg>Manufacturer</dt><dd>{{ sensor.manufacturer || sensor.model || '—' }}</dd><dt><svg class="fd-icon"><use href="#fd-db"/></svg>Sensor Input</dt><dd>{{ sensor.input || 'Vehicle telemetry' }}</dd><dt><svg class="fd-icon"><use href="#fd-power"/></svg>Sensor Height</dt><dd>{{ fmt(sensor.sensor_height_mm, ' mm') }}</dd><dt><svg class="fd-icon"><use href="#fd-drop"/></svg>Raw Value</dt><dd>{{ fmt(sensor.raw_value) }}</dd><dt><svg class="fd-icon"><use href="#fd-gauge"/></svg>Calibration</dt><dd>{{ sensor.calibration || '—' }}</dd><dt><svg class="fd-icon"><use href="#fd-clock"/></svg>Last Reading</dt><dd>{{ lastReading }}</dd></dl><img class="fd-storage" :src="storageAsset" alt="Fuel storage tank" /></div></section></div>
<div class="fd-column"><section class="fd-card fd-trend"><div class="fd-heading"><h2><svg class="fd-icon red"><use href="#fd-chart"/></svg> Fuel Level Trend</h2><div class="fd-filters"><button v-for="r in ranges" :key="r.value" :class="{ active: range === r.value }" :aria-pressed="range === r.value" @click="$emit('range-change', r.value)">{{ r.label }}</button></div></div>
<svg v-if="points.length" class="fd-graph" viewBox="0 0 740 174" role="img" aria-label="Fuel level history"><defs><linearGradient id="fd-area" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#55e8a0" stop-opacity=".55"/><stop offset="1" stop-color="#55e8a0" stop-opacity=".03"/></linearGradient></defs><g stroke="#dce2ef"><path d="M58 20H710 M58 50H710 M58 80H710 M58 110H710 M58 140H710"/></g><g class="fd-axis" text-anchor="end"><text v-for="(n,i) in [100,75,50,25,0]" :key="n" x="44" :y="25+i*30">{{ n }}%</text></g><path v-if="points.length > 1" :d="area" fill="url(#fd-area)"/><path :d="line" fill="none" stroke="#00bf55" stroke-width="3"/><circle :cx="lastPoint.x" :cy="lastPoint.y" r="6" fill="white" stroke="#00bf55" stroke-width="3"/><g :transform="`translate(${Math.min(696,Math.max(80,lastPoint.x))},${Math.max(0,lastPoint.y-43)})`"><rect x="-26" y="0" width="52" height="27" rx="8" fill="#00b94e"/><path d="M-5 26 L0 32 L5 26" fill="#00b94e"/><text x="0" y="18" text-anchor="middle" fill="white" font-size="14" font-weight="700">{{ fmt(lastPoint.percent, '%') }}</text></g><g class="fd-axis" text-anchor="middle"><text v-for="p in labels" :key="p.x" :x="p.x" y="163">{{ p.time }}</text></g></svg><p v-else class="fd-empty">No fuel history available.</p></section>
<section class="fd-card fd-insights"><h2><svg class="fd-icon orange-text"><use href="#fd-pump"/></svg> Fuel Insights ({{ rangeLabel }})</h2><div class="fd-insight-grid">
<div class="fd-metric blue-bg"><svg class="fd-icon blue"><use href="#fd-gauge"/></svg><div><small>Opening Level</small><strong>{{ fmt(history.opening_pct, '%') }} ({{ fmt(history.opening_l, ' L') }})</strong></div></div><div class="fd-metric green-bg"><svg class="fd-icon green-text"><use href="#fd-drop"/></svg><div><small>Closing Level</small><strong>{{ fmt(history.closing_pct, '%') }} ({{ fmt(history.closing_l, ' L') }})</strong></div></div><div class="fd-metric orange-bg"><svg class="fd-icon orange-text"><use href="#fd-arrows"/></svg><div><small>Reported Fuel Decrease</small><strong>{{ fmt(history.consumed_l, ' L') }}</strong></div></div><div class="fd-metric purple-bg"><svg class="fd-icon violet"><use href="#fd-plus"/></svg><div><small>Refilled</small><strong>{{ fmt(refilled, ' L') }}</strong></div></div><div class="fd-metric blue-bg"><svg class="fd-icon blue"><use href="#fd-bolt"/></svg><div><small>Avg. Daily Consumption</small><strong>—</strong></div></div><div class="fd-metric green-bg"><svg class="fd-icon green-text"><use href="#fd-pulse"/></svg><div><small>Current Status</small><span class="fd-pill" :class="statusClass">{{ status }}</span></div></div>
</div></section></div></div>
<section v-else class="fd-card fd-log"><h2>Refill / Drop Log</h2><div class="fd-table-wrap" v-if="events.length"><table><thead><tr><th>Time</th><th>Event</th><th>Location</th><th>Volume</th><th>Before → After</th></tr></thead><tbody><tr v-for="(e,i) in events" :key="i"><td>{{ e.ts || '—' }}</td><td>{{ e.kind }}</td><td>{{ e.area || '—' }}</td><td>{{ fmt(e.added_l ?? e.dropped_l, ' L') }}</td><td>{{ fmt(e.before_l, ' L') }} → {{ fmt(e.after_l, ' L') }}</td></tr></tbody></table></div><p v-else>{{ Array.isArray(history.refills) && Array.isArray(history.drops) ? 'No events in this period.' : 'Refill/drop records are not available from the current API response.' }}</p></section>
</section>
</template>
<script setup>
import { computed, ref } from 'vue';
import probeAsset from './fuel-assets/probe.webp';
import storageAsset from './fuel-assets/storage.webp';
const props = defineProps({ overview: { type: Object, default: () => ({}) }, range: { type: String, default: '24 Hours' } });
defineEmits(['range-change']);
const tab = ref('overview');
const ranges = [{label:'24H',value:'24 Hours'}, {label:'7D',value:'7 Days'}, {label:'30D',value:'30 Days'}];
const rangeLabel = computed(() => ranges.find(r => r.value === props.range)?.label || props.range);
const vehicle = computed(() => props.overview.vehicle || {});
const telemetry = computed(() => props.overview.telemetry || {});
const history = computed(() => props.overview.fuel_history || {});
const sensor = computed(() => (props.overview.devices || []).find(d => d.device_type_key === 'fuel') || {});
function num(v) { return v == null || v === '' || !Number.isFinite(Number(v)) ? null : Number(v); }
function fmt(v, suffix = '') { const n = num(v); return n == null ? '—' : `${Number(n.toFixed(2)).toLocaleString('en-IN')}${suffix}`; }
const pct = computed(() => num(telemetry.value.fuel_level_percent));
const litres = computed(() => num(telemetry.value.fuel_level_liters));
const capacity = computed(() => pct.value > 0 && litres.value > 0 ? Math.round(litres.value * 100 / pct.value) : null);
const status = computed(() => pct.value == null ? 'Unknown' : pct.value <= 15 ? 'Critical' : pct.value <= 30 ? 'Low' : 'Normal');
const statusClass = computed(() => pct.value == null ? 'neutral' : pct.value <= 15 ? 'critical' : pct.value <= 30 ? 'amber' : 'green');
const lastReading = computed(() => vehicle.value.last_updated || '—');
const events = computed(() => [...(history.value.refills || []).map(e => ({...e, kind:'Refill'})), ...(history.value.drops || []).map(e => ({...e,kind:'Drop'}))].sort((a,b) => String(b.ts || '').localeCompare(String(a.ts || ''))));
const refilled = computed(() => Array.isArray(history.value.refills) ? history.value.refills.reduce((s,e) => s + (num(e.added_l) ?? 0),0) : null);
const points = computed(() => (history.value.series || []).filter(p => num(p.percent) != null).map((p,i,a) => ({...p,x:58+652*i/Math.max(1,a.length-1),y:140-1.2*Math.max(0,Math.min(100,Number(p.percent)))})));
const lastPoint = computed(() => points.value[points.value.length-1]);
const line = computed(() => points.value.map((p,i) => `${i?'L':'M'} ${p.x} ${p.y}`).join(' '));
const area = computed(() => points.value.length ? `${line.value} L ${lastPoint.value.x} 140 L ${points.value[0].x} 140 Z` : '');
const labels = computed(() => points.value.filter((p,i,a) => [0,Math.round((a.length-1)/3),Math.round(2*(a.length-1)/3),a.length-1].includes(i)));
async function copyId() { try { await navigator.clipboard.writeText(String(sensor.value.imei)); } catch { /* Clipboard unavailable */ } }
</script>
<style scoped src="./VehicleFuelEnergy.css"></style>
