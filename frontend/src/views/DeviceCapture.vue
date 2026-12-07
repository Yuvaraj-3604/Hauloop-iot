<template>
  <div class="p-4 space-y-4 text-slate-800">
    <div class="bg-white border border-slate-200 rounded-xl p-4 flex justify-between items-start">
      <div>
        <div class="text-[10px] font-bold text-red-600 tracking-wider">REAL DEVICE INTEGRATION</div>
        <div class="text-2xl font-bold">Device Capture</div>
        <div class="text-[12px] text-slate-500">Point the device to <b>your server IP : {{ d.port || 5050 }}</b>. Every packet it sends shows here (auto-detects JT/T 808, GT06 and text protocols).</div>
        <div class="text-[11px] text-slate-400 mt-1">Saved to <code>{{ d.file }}</code></div>
      </div>
      <div class="flex gap-2 items-center">
        <span class="text-[11px] flex items-center gap-1" :class="live ? 'text-emerald-600' : 'text-slate-400'"><span class="w-2 h-2 rounded-full" :class="live ? 'bg-emerald-500 animate-pulse' : 'bg-slate-300'" />{{ live ? 'Live' : 'Paused' }}</span>
        <button class="btn-o" @click="live = !live"><i :class="live ? 'pi pi-pause' : 'pi pi-play'" /> {{ live ? 'Pause' : 'Resume' }}</button>
        <button class="btn-o" @click="exportJson"><i class="pi pi-download" /> Download</button>
        <button class="btn-red" @click="clearAll"><i class="pi pi-trash" /> Clear</button>
      </div>
    </div>

    <!-- Real GPS tracker — live decoded data (every IO) + raw packets (TCP 5027 / SMS / pasted JSON) -->
    <div class="bg-white border border-slate-200 rounded-xl p-4 space-y-3">
      <div class="flex justify-between items-start">
        <div>
          <b class="text-[14px]">GPS tracker — live data</b>
          <div class="text-[12px] text-slate-500" v-if="trk.ok">{{ trk.tracker.model }} · IMEI {{ trk.tracker.imei }} → <b>{{ trk.vehicle }}</b> · last update {{ trk.summary.last_updated || '—' }} · via {{ srcLabel(trk.summary.source) }}{{ trk.summary.codec ? ' · format ' + trk.summary.codec : '' }}</div>
          <div v-if="trk.ok" class="text-[11.5px] mt-0.5" :class="trk.online ? 'text-emerald-600' : 'text-slate-400'">
            <i class="pi pi-circle-fill text-[8px]" /> {{ trk.online ? `Online over TCP from ${trk.online.peer} since ${trk.online.since}` : 'Not connected over TCP (data from SMS / pasted payload only)' }}
          </div>
          <div class="text-[12px] text-amber-600" v-else>{{ trk.error || 'Waiting…' }}</div>
        </div>
        <div class="flex gap-2" v-if="trk.ok && trk.has_data">
          <span class="px-2 py-1 rounded-md text-[12px] font-bold" :class="trk.summary.ignition ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-500'"><i class="pi pi-key" /> Ignition {{ trk.summary.ignition ? 'ON' : 'OFF' }}</span>
          <span class="px-2 py-1 rounded-md text-[12px] font-bold bg-slate-100 text-slate-600"><i class="pi pi-compass" /> {{ trk.summary.gnss_status_text || 'GNSS —' }}</span>
          <span class="px-2 py-1 rounded-md text-[12px] font-bold bg-slate-100 text-slate-600"><i class="pi pi-bolt" /> {{ trk.summary.external_voltage ?? '—' }} V</span>
          <span class="px-2 py-1 rounded-md text-[12px] font-bold bg-slate-100 text-slate-600" :title="trk.summary.odometer_since ? `Counting since ${trk.summary.odometer_since} · tracker total ${trk.summary.odometer_total} km` : 'Tracker total odometer'">
            <i class="pi pi-gauge" /> {{ trk.summary.odometer ?? '—' }} km
          </span>
          <button class="btn-o" @click="resetOdo" title="Vehicle odometer starts from 0 now. The tracker's own counter (and production) is not changed."><i class="pi pi-refresh" /> Odometer 0</button>
        </div>
      </div>
      <div v-if="trk.ok && !trk.has_data" class="text-[12.5px] text-amber-700 bg-amber-50 rounded-md px-3 py-2">
        No real data from this tracker yet. Only the real device fills this card (simulator is switched off for {{ trk.vehicle }}).
        Send <b>getgps</b> / <b>getio</b> from the Commands box below, or paste a JSON payload.
      </div>
      <div v-if="trk.ok" class="grid grid-cols-2 gap-4">
        <div>
          <div class="lbl mb-1">DECODED (EVERY IO)</div>
          <table class="w-full text-[11.5px]">
            <tr class="text-left text-slate-400"><th class="py-1">IO</th><th>Name</th><th>Raw</th><th>Value</th></tr>
            <tr class="border-t border-slate-100"><td class="py-1 text-slate-400">—</td><td>Location</td><td></td><td><b>{{ trk.summary.latitude }}, {{ trk.summary.longitude }}</b> · {{ trk.summary.satellites ?? 0 }} sat · {{ trk.summary.speed ?? 0 }} km/h</td></tr>
            <tr v-for="r in trk.io" :key="r.id" class="border-t border-slate-100" :class="{ 'bg-emerald-50/60': r.id === 239 || r.id === 1 }">
              <td class="py-1 text-slate-400">{{ r.id }}</td><td>{{ r.label }}</td><td class="font-mono text-slate-500">{{ r.raw }}</td><td><b>{{ r.value }}</b> {{ r.unit }}</td>
            </tr>
          </table>
        </div>
        <div>
          <div class="lbl mb-1">RAW PACKETS (STORED IN DB)</div>
          <div v-if="!trk.raw_packets.length" class="text-[12px] text-slate-400">No TCP packets yet (SMS / pasted data has no raw packet).</div>
          <div v-for="(p, i) in trk.raw_packets" :key="i" class="border-b border-slate-100 py-1">
            <div class="text-[10.5px] text-slate-400">{{ p.received_at }} · {{ p.remote }}</div>
            <code class="text-[10.5px] break-all">{{ p.raw_hex.length > 160 ? p.raw_hex.slice(0, 160) + '…' : p.raw_hex }}</code>
          </div>
          <div class="lbl mt-3 mb-1">PASTE A CODEC JSON PAYLOAD (as seen on MQTT)</div>
          <textarea v-model="jsonText" rows="3" class="w-full border border-slate-200 rounded-md px-2 py-1.5 text-[11px] font-mono" placeholder='{"state":{"reported":{"239":1,"66":11820,"latlng":"10.82,78.68", ...}}}' />
          <button class="btn-o mt-1" @click="pasteJson"><i class="pi pi-upload" /> Decode &amp; apply</button>
          <span v-if="jsonMsg" class="text-[11.5px] ml-2" :class="jsonErr ? 'text-red-600' : 'text-emerald-600'">{{ jsonMsg }}</span>
        </div>
      </div>
      <!-- BLE fuel level sensor read by the tracker -->
      <div v-if="trk.ok" class="border-t border-slate-100 pt-3">
        <div class="lbl mb-1">BLE FUEL SENSOR (THROUGH THE GPS TRACKER)</div>
        <div class="grid grid-cols-5 gap-2 text-[12px] items-end">
          <label>Tracker IO
            <select v-model.number="fc.io" class="w-full mt-1 border border-slate-200 rounded-md px-2 py-1.5">
              <option :value="270">270 · BLE Fuel Level #1</option><option :value="306">306 · BLE Fuel Frequency #1</option>
              <option :value="331">331 · BLE Custom #1</option><option :value="463">463 · BLE Custom #2</option><option :value="332">332 · BLE Custom #1 (sensor 2)</option><option :value="467">467 · BLE Custom #2 (sensor 2)</option>
              <option :value="464">464 · BLE Custom #3</option><option :value="465">465 · BLE Custom #4</option><option :value="466">466 · BLE Custom #5</option>
            </select></label>
          <label>Sensor MAC<input v-model="fc.mac" class="w-full mt-1 border border-slate-200 rounded-md px-2 py-1.5 font-mono" placeholder="CA2A487E1CCB" /></label>
          <label>Tank (litres)<input v-model.number="fc.tank_l" type="number" class="w-full mt-1 border border-slate-200 rounded-md px-2 py-1.5" /></label>
          <button class="btn-red" @click="fuelSave()"><i class="pi pi-save" /> Save</button>
          <div class="text-[12px]">
            <div>Raw: <b>{{ fuel.now?.fuel_raw ?? '—' }}</b></div>
            <div>Level: <b>{{ fuel.now?.fuel_level_percent ?? '—' }}%</b> · <b>{{ fuel.now?.fuel_level_liters ?? '—' }} L</b></div>
            <div>Temp: <b>{{ fuel.now?.fuel_temp ?? '—' }}°C</b> · Battery: <b>{{ fuel.now?.fuel_sensor_battery ?? '—' }}%</b></div>
          </div>
        </div>
        <div class="flex gap-2 items-center mt-2 text-[12px]">
          <button class="btn-o" @click="fuelSave('empty')"><i class="pi pi-arrow-down" /> Sensor in air / tank empty → set EMPTY</button>
          <button class="btn-o" @click="fuelSave('full')"><i class="pi pi-arrow-up" /> Sensor fully in liquid → set FULL</button>
          <span class="text-slate-500">Empty = {{ fuel.config?.empty_raw ?? '—' }} · Full = {{ fuel.config?.full_raw ?? '—' }} · {{ fuel.now?.fuel_status || 'waiting for the tracker to send the sensor value' }}</span>
          <span v-if="fuelMsg" :class="fuelErr ? 'text-red-600' : 'text-emerald-600'">{{ fuelMsg }}</span>
        </div>
      </div>
      <!-- BLE TPMS (Tyremate) sensors read by the tracker -->
      <div v-if="trk.ok" class="border-t border-slate-100 pt-3">
        <div class="lbl mb-1">BLE TPMS · TYREMATE (THROUGH THE GPS TRACKER)</div>
        <table class="w-full text-[12px]">
          <thead><tr class="text-left text-slate-500"><th class="py-1">Tyre</th><th>Sensor MAC</th><th>Tracker sensor slot</th><th>Pressure</th><th>Temp</th><th>Battery</th><th>Raw (P / byte7 / hdr)</th><th></th></tr></thead>
          <tbody>
            <tr v-for="(s, i) in tc.sensors" :key="i" class="border-t border-slate-100">
              <td class="py-1 pr-2"><select v-model="s.position" class="border border-slate-200 rounded-md px-2 py-1">
                <option v-for="p in (tp.positions || ['FL','FR','RL','RR','SP'])" :key="p" :value="p">{{ p }}</option></select></td>
              <td class="pr-2"><input v-model="s.mac" class="border border-slate-200 rounded-md px-2 py-1 font-mono w-36" placeholder="C00000000169" /></td>
              <td class="pr-2"><select v-model.number="s.slot" class="border border-slate-200 rounded-md px-2 py-1">
                <option v-for="n in [1, 2, 3, 4]" :key="n" :value="n">Sensor {{ n }} (IO {{ (tp.slots || {})[n]?.join(' / ') }})</option></select></td>
              <template v-if="tyreNow(s)">
                <td :class="tyreNow(s).low_pressure || tyreNow(s).high_pressure ? 'text-red-600 font-bold' : 'font-bold'">{{ tyreNow(s).pressure_psi ?? '—' }} psi
                  <div v-if="tyreNow(s).signal_lost" class="text-[10.5px] font-normal text-amber-600">{{ tyreNow(s).last_seen ? 'sensor not heard now · last ' + tyreNow(s).last_seen.slice(11, 16) : 'sensor not heard by the tracker yet' }}</div></td>
                <td>{{ tyreNow(s).temperature_c ?? '—' }}°C</td>
                <td>{{ tyreNow(s).battery_v != null ? tyreNow(s).battery_v + ' V' : '—' }}</td>
                <td class="font-mono text-slate-500">{{ tyreNow(s).raw?.pressure ?? '—' }} / {{ tyreNow(s).raw?.value ?? '—' }} / {{ tyreNow(s).raw?.header != null ? '0x' + Number(tyreNow(s).raw.header).toString(16).toUpperCase() : '—' }}</td>
              </template>
              <td v-else colspan="4" class="text-slate-400">waiting for the tracker to send this sensor</td>
              <td><button class="text-slate-400 hover:text-red-600" title="Remove" @click="tc.sensors.splice(i, 1)"><i class="pi pi-trash" /></button></td>
            </tr>
          </tbody>
        </table>
        <div class="flex gap-2 items-center mt-2 text-[12px]">
          <button class="btn-o" @click="tc.sensors.push({ position: 'FL', mac: '', slot: 2 })"><i class="pi pi-plus" /> Add tyre sensor</button>
          <label>Low alert below <input v-model.number="tc.low_psi" type="number" class="border border-slate-200 rounded-md px-2 py-1 w-16" /> psi</label>
          <label>High alert above <input v-model.number="tc.high_psi" type="number" class="border border-slate-200 rounded-md px-2 py-1 w-16" /> psi</label>
          <button class="btn-red" @click="tpmsSave"><i class="pi pi-save" /> Save</button>
          <span v-if="tpMsg" :class="tpErr ? 'text-red-600' : 'text-emerald-600'">{{ tpMsg }}</span>
        </div>
      </div>

      <!-- Commands: our own replacement for Teltonika Configurator -->
      <div v-if="trk.ok" class="border-t border-slate-100 pt-3">
        <div class="lbl mb-1">COMMANDS &amp; SETTINGS (NO TELTONIKA CONFIGURATOR NEEDED)</div>
        <div class="flex gap-2 items-center">
          <select v-model="cmdPick" @change="cmdText = cmdPick" class="border border-slate-200 rounded-md px-2 py-1.5 text-[12px] w-[300px]">
            <option value="">Pick a command…</option>
            <option v-for="p in presets" :key="p.cmd" :value="p.cmd">{{ p.label }} — {{ p.cmd }}</option>
          </select>
          <input v-model="cmdText" class="flex-1 border border-slate-200 rounded-md px-2 py-1.5 text-[12px] font-mono" placeholder="getio" @keyup.enter="sendCmd" />
          <button class="btn-red" @click="sendCmd" :disabled="cmdBusy"><i class="pi" :class="cmdBusy ? 'pi-spin pi-spinner' : 'pi-send'" /> {{ trk.online ? 'Send over TCP' : 'Get SMS text' }}</button>
        </div>
        <div v-if="presetHelp" class="text-[11px] text-slate-400 mt-1">{{ presetHelp }}</div>
        <div v-if="cmdRes" class="mt-2 text-[12px] rounded-md px-3 py-2" :class="cmdRes.ok ? 'bg-slate-50' : 'bg-red-50 text-red-700'">
          <template v-if="!cmdRes.ok">{{ cmdRes.error }}</template>
          <template v-else-if="cmdRes.via === 'sms'">
            {{ cmdRes.note }}<br />
            <code class="text-[13px] font-bold">{{ cmdRes.sms_text }}</code>
            <button class="btn-o ml-2" @click="copy(cmdRes.sms_text)"><i class="pi pi-copy" /> {{ copied ? 'Copied' : 'Copy' }}</button>
            <span class="text-slate-400 ml-2">→ to SIM 89255 53049, then paste the reply in "GPS tracker via SMS" below.</span>
          </template>
          <template v-else>Reply: <code>{{ cmdRes.reply ?? 'no reply (timeout)' }}</code> <b v-if="cmdRes.message" class="ml-2 text-emerald-700">{{ cmdRes.message }}</b></template>
        </div>
        <div v-if="trk.commands && trk.commands.length" class="mt-2">
          <div v-for="(c, i) in trk.commands" :key="i" class="text-[11px] text-slate-500 border-b border-slate-50 py-0.5">
            {{ c.ts }} · <b>{{ c.via }}</b> · <code>{{ c.command }}</code> → {{ c.reply || c.sms_text || c.status }}
          </div>
        </div>
      </div>
    </div>

    <!-- Data store: raw + decoded data written to MongoDB (demo) / TimescaleDB (production) and read back from there -->
    <div class="bg-white border border-slate-200 rounded-xl p-4 space-y-3">
      <div class="flex justify-between items-start gap-3">
        <div>
          <b class="text-[14px]">Data store · {{ st.kind === 'timescaledb' ? 'TimescaleDB' : st.kind === 'mongodb' ? 'MongoDB' : 'not connected' }}</b>
          <div class="text-[12px] text-slate-500">Every raw packet and every decoded record of the real devices is saved here; the tables below are read back from the store, not from the server's memory.</div>
          <div class="text-[11.5px] text-slate-500 mt-1">
            <span v-if="st.url">{{ st.url }} · </span>written {{ st.written ?? 0 }} · failed {{ st.failed ?? 0 }} · queued {{ st.queued ?? 0 }}
            <span v-if="st.counts"> · rows: raw {{ st.counts.hauloop_raw_packets }} · decoded {{ st.counts.hauloop_telemetry }}</span>
            <span v-if="st.last_write"> · last write {{ st.last_write }}</span>
          </div>
          <div v-if="st.last_error" class="text-[11.5px] text-red-600 mt-1">{{ st.last_error }}</div>
        </div>
        <span class="shrink-0 text-[11px] font-bold px-2 py-1 rounded-full" :class="st.connected ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-500'">{{ st.connected ? 'connected' : (st.url ? 'connecting…' : 'off') }}</span>
      </div>
      <div class="flex gap-2 items-center text-[12px]">
        <label>Device <select v-model="stType" class="border border-slate-200 rounded-md px-2 py-1">
          <option value="">all</option><option value="gps">GPS (with fuel + TPMS)</option><option value="dashcam">Dashcam</option><option value="elock">E-lock</option></select></label>
        <label>Vehicle <input v-model="stVehicle" class="border border-slate-200 rounded-md px-2 py-1 w-32" placeholder="TN09BY7788" /></label>
        <button class="btn-o" @click="loadStore"><i class="pi pi-refresh" /> Refresh</button>
        <span v-if="stErr" class="text-red-600">{{ stErr }}</span>
      </div>
      <div class="grid grid-cols-2 gap-3">
        <div>
          <div class="lbl mb-1">RAW (LATEST 20, FROM THE STORE)</div>
          <div class="max-h-[340px] overflow-auto border border-slate-100 rounded-lg">
            <table class="w-full text-[11.5px]">
              <thead><tr class="text-left text-slate-500"><th class="p-1">Time</th><th>Device</th><th>Via</th><th>Raw</th></tr></thead>
              <tbody><tr v-for="(r, i) in stRaw" :key="i" class="border-t border-slate-100 align-top">
                <td class="p-1 whitespace-nowrap">{{ r.ts }}</td><td>{{ r.device_type || '—' }}<div class="text-slate-400">{{ r.imei }}</div></td><td>{{ r.transport }}</td>
                <td class="font-mono break-all text-[10.5px]">{{ (r.raw_text || r.raw_hex || '').slice(0, 260) }}</td></tr>
                <tr v-if="!stRaw.length"><td colspan="4" class="p-2 text-slate-400">No rows yet</td></tr></tbody>
            </table>
          </div>
        </div>
        <div>
          <div class="lbl mb-1">REAL DATA (DECODED, LATEST 20, FROM THE STORE)</div>
          <div class="max-h-[340px] overflow-auto border border-slate-100 rounded-lg">
            <table class="w-full text-[11.5px]">
              <thead><tr class="text-left text-slate-500"><th class="p-1">Time</th><th>Device</th><th>Values</th></tr></thead>
              <tbody><tr v-for="(r, i) in stTel" :key="i" class="border-t border-slate-100 align-top">
                <td class="p-1 whitespace-nowrap">{{ r.ts }}</td><td>{{ r.device_type || r.collection }}<div class="text-slate-400">{{ r.vehicle }}</div></td>
                <td class="text-[11px]">{{ stSummary(r) }}</td></tr>
                <tr v-if="!stTel.length"><td colspan="3" class="p-2 text-slate-400">No rows yet</td></tr></tbody>
            </table>
          </div>
        </div>
      </div>
    </div>

    <!-- Automatic SMS through a USB GSM modem: no paste, no phone app -->
    <div class="bg-white border border-slate-200 rounded-xl p-4 space-y-3">
      <div class="flex justify-between items-start">
        <div>
          <b class="text-[14px]">Automatic SMS (USB GSM modem)</b>
          <div class="text-[12px] text-slate-500">The app sends <code>getio</code> / <code>getgps</code> to the tracker by itself and reads every reply — no copy / paste.</div>
        </div>
        <span class="px-2 py-1 rounded-md text-[12px] font-bold" :class="{ 'bg-emerald-50 text-emerald-700': mdm.status.state === 'running', 'bg-red-50 text-red-700': mdm.status.state === 'error', 'bg-slate-100 text-slate-500': !['running','error'].includes(mdm.status.state) }">
          <i class="pi pi-circle-fill text-[8px]" /> {{ mdm.status.state || '—' }}<span v-if="mdm.status.operator"> · {{ mdm.status.operator }} · signal {{ mdm.status.signal }}/31</span>
        </span>
      </div>
      <div class="text-[11.5px]" :class="mdm.status.state === 'error' ? 'text-red-600' : 'text-slate-400'">{{ mdm.status.detail }}</div>
      <div class="grid grid-cols-4 gap-3 text-[12px]">
        <label class="col-span-2">Modem COM port
          <div class="flex gap-1 mt-1">
            <select v-model="mc.port" class="flex-1 border border-slate-200 rounded-md px-2 py-1.5">
              <option value="">Choose…</option>
              <option v-for="p in mdm.ports" :key="p.port" :value="p.port">{{ p.port }} — {{ p.desc }}</option>
              <option value="socket://127.0.0.1:7777">socket://127.0.0.1:7777 — fake modem (test)</option>
              <option v-if="mc.port && !mdm.ports.some(p => p.port === mc.port) && mc.port !== 'socket://127.0.0.1:7777'" :value="mc.port">{{ mc.port }}</option>
            </select>
          </div>
        </label>
        <label>Tracker SIM number<input v-model="mc.tracker_number" class="w-full mt-1 border border-slate-200 rounded-md px-2 py-1.5 font-mono" /></label>
        <label>Baud<input v-model.number="mc.baud" class="w-full mt-1 border border-slate-200 rounded-md px-2 py-1.5" /></label>
        <label>getio every (min) <span class="text-slate-400">ignition</span><input v-model.number="mc.poll_getio_min" type="number" min="0" step="0.5" class="w-full mt-1 border border-slate-200 rounded-md px-2 py-1.5" /></label>
        <label>getgps every (min) <span class="text-slate-400">location</span><input v-model.number="mc.poll_getgps_min" type="number" min="0" step="1" class="w-full mt-1 border border-slate-200 rounded-md px-2 py-1.5" /></label>
        <label>E-lock SIM number <span class="text-slate-400">optional</span><input v-model="mc.lock_number" class="w-full mt-1 border border-slate-200 rounded-md px-2 py-1.5 font-mono" /></label>
        <label>Lock pwd / every (min)
          <div class="flex gap-1 mt-1"><input v-model="mc.lock_password" class="w-1/2 border border-slate-200 rounded-md px-2 py-1.5 font-mono" /><input v-model.number="mc.poll_lock_min" type="number" min="0" class="w-1/2 border border-slate-200 rounded-md px-2 py-1.5" /></div>
        </label>
      </div>
      <div class="flex gap-2 items-center">
        <button class="btn-red" @click="saveModem(true)"><i class="pi pi-play" /> Save &amp; start</button>
        <button class="btn-o" @click="saveModem(false)"><i class="pi pi-stop" /> Stop</button>
        <button class="btn-o" :disabled="mdm.status.state !== 'running'" @click="modemSend('getio')"><i class="pi pi-send" /> getio now</button>
        <button class="btn-o" :disabled="mdm.status.state !== 'running'" @click="modemSend('getgps')"><i class="pi pi-map-marker" /> getgps now</button>
        <span v-if="mdmMsg" class="text-[11.5px] text-slate-600">{{ mdmMsg }}</span>
        <span class="text-[11.5px] text-slate-400">0 = don't poll. Each poll is one SMS from the modem SIM. Sent {{ mdm.status.sent }} · received {{ mdm.status.received }}</span>
      </div>
      <div v-if="mdm.log.length" class="max-h-[180px] overflow-auto border-t border-slate-100 pt-2">
        <div v-for="(l, i) in mdm.log" :key="i" class="text-[11px] py-0.5" :class="l.dir === 'in' ? 'text-slate-700' : 'text-slate-400'">
          {{ l.time.slice(11) }} · <b>{{ l.dir === 'in' ? '⬇ in' : l.dir === 'out' ? '⬆ out' : 'ℹ' }}</b> <span v-if="l.number">{{ l.number }} ·</span> <code>{{ l.text }}</code> <span class="text-emerald-700">{{ l.note }}</span>
        </div>
      </div>
    </div>

    <!-- GPS tracker (Teltonika FMC920 / FMC125 / FMC650) location over SMS: send "  getgps" to the tracker SIM -->
    <div class="bg-white border border-slate-200 rounded-xl p-4 space-y-3">
      <div class="flex justify-between items-start">
        <div>
          <b class="text-[14px]">GPS tracker via SMS (Teltonika)</b>
          <div class="text-[12px] text-slate-500">Send <code>Flexi 2k25 getgps</code> / <code>getio</code> / <code>readio 239</code> to the tracker's SIM and paste any reply here.</div>
        </div>
        <select v-model="trkImei" class="border border-slate-200 rounded-md px-2 py-1.5 text-[12px]">
          <option v-if="!trackers.length" value="">No real tracker — add one on Device Onboarding and assign a vehicle</option>
          <option v-for="t in trackers" :key="t.imei" :value="t.imei">{{ t.model || 'Tracker' }} · {{ t.imei }} → {{ t.vehicle }}</option>
        </select>
      </div>
      <div class="flex gap-2">
        <textarea v-model="trkText" rows="2" class="flex-1 border border-slate-200 rounded-md px-2 py-1.5 text-[12px] font-mono" placeholder="GPS:1 Sat:9 Lat:10.823878 Long:78.686487 Alt:85 Speed:0 Dir:90 Date: 2026/12/2 Time: 5:30:12" />
        <button class="btn-red self-start" @click="pasteTracker"><i class="pi pi-check" /> Apply</button>
      </div>
      <div v-if="trkMsg" class="text-[12px]" :class="trkErr ? 'text-red-600' : 'text-emerald-600'">{{ trkMsg }}</div>
    </div>

    <!-- Lock GPS over SMS (local only: the lock answers HL<password>:GPS with its location) -->
    <div class="bg-white border border-slate-200 rounded-xl p-4 space-y-3">
      <div class="flex justify-between items-start">
        <div>
          <b class="text-[14px]">Lock GPS via SMS</b>
          <div class="text-[12px] text-slate-500">The lock replies to <code>HL&lt;password&gt;:GPS</code> with its own GPS. Paste the reply here, or let a phone forward it automatically.</div>
        </div>
        <div class="text-[11.5px] text-right text-slate-500">
          <div v-if="sms.location?.loc_source === 'lock-sms'"><i class="pi pi-map-marker text-red-500" /> {{ sms.location.latitude }}, {{ sms.location.longitude }} · {{ sms.location.loc_label }}</div>
          <div>Last request {{ cfg.last_request || '—' }} · last reply {{ cfg.last_reply || '—' }}</div>
        </div>
      </div>
      <div class="flex gap-2">
        <textarea v-model="smsText" rows="2" class="flex-1 border border-slate-200 rounded-md px-2 py-1.5 text-[12px] font-mono" placeholder="HL:GPS,675080192168,12-01 16:48:13,0Km/h,Baytery:98%,Seal,Normal,GPS:Invalid,http://maps.google.com/?q=10.823878,78.686487" />
        <button class="btn-red self-start" @click="pasteSms"><i class="pi pi-check" /> Apply</button>
      </div>
      <div v-if="smsMsg" class="text-[12px]" :class="smsErr ? 'text-red-600' : 'text-emerald-600'">{{ smsMsg }}</div>

      <details class="text-[12px]">
        <summary class="cursor-pointer font-semibold text-slate-600">Automatic (phone as SMS gateway) — settings</summary>
        <div class="grid grid-cols-3 gap-2 mt-2">
          <label>Phone gateway URL<input v-model="cfg.gateway_url" class="inp" placeholder="http://192.168.1.50:8080" /></label>
          <label>Gateway username<input v-model="cfg.username" class="inp" /></label>
          <label>Gateway password<input v-model="cfg.password" type="password" class="inp" /></label>
          <label>Lock SIM number<input v-model="cfg.lock_number" class="inp" placeholder="+91…" /></label>
          <label>Lock SMS password<input v-model="cfg.lock_password" type="password" class="inp" /></label>
          <label>Ask every (minutes)<input v-model.number="cfg.poll_minutes" type="number" min="2" class="inp" /></label>
        </div>
        <div class="flex gap-3 items-center mt-2">
          <label class="flex items-center gap-1"><input v-model="cfg.enabled" type="checkbox" /> Auto request</label>
          <button class="btn-o" @click="saveCfg"><i class="pi pi-save" /> Save</button>
          <button class="btn-o" @click="requestNow"><i class="pi pi-send" /> Request location now</button>
          <span class="text-slate-400">Incoming SMS → POST <code>http://&lt;this PC IP&gt;:8000/iot/sms/incoming</code></span>
        </div>
        <div class="mt-2 max-h-40 overflow-auto border border-slate-100 rounded">
          <div v-for="(l, i) in sms.log" :key="i" class="px-2 py-1 border-b border-slate-50 font-mono text-[11px]" :class="l.dir === 'error' ? 'text-red-600' : l.dir === 'out' ? 'text-blue-600' : ''">
            {{ l.time.slice(11) }} {{ l.dir === 'out' ? '→' : l.dir === 'in' ? '←' : '!' }} {{ l.text }}
          </div>
          <div v-if="!sms.log?.length" class="px-2 py-2 text-slate-400">No SMS yet</div>
        </div>
      </details>
    </div>

    <!-- Live e-lock location (the lock's Bluetooth broadcast has no GPS; laptop location by IP is often wrong) -->
    <div class="bg-white border border-slate-200 rounded-xl p-4">
      <div class="flex justify-between items-start gap-4">
        <div>
          <b class="text-[14px]">Live E-Lock location</b>
          <div class="text-[12px] text-slate-500">Lock {{ lockId }} · shown on Fleet Command map & E-Lock panel</div>
          <div class="text-[13px] mt-1" v-if="loc.latitude">
            <i class="pi pi-map-marker text-red-500" /> <b>{{ loc.latitude }}, {{ loc.longitude }}</b>
            <span class="text-slate-500"> · {{ locAddr || '' }} · source: {{ loc.loc_source }}<span v-if="loc.accuracy_m"> ±{{ Math.round(loc.accuracy_m) }} m</span></span>
            <a class="text-blue-600 ml-2" target="_blank" :href="`https://www.google.com/maps?q=${loc.latitude},${loc.longitude}`">check on Google Maps</a>
          </div>
          <div class="text-[12px] text-amber-600 mt-1" v-else>No location yet.</div>
          <div v-if="locMsg" class="text-[12px] mt-1" :class="locErr ? 'text-red-600' : 'text-emerald-600'">{{ locMsg }}</div>
        </div>
        <div class="flex flex-col gap-2 items-end">
          <div class="flex gap-2">
            <button class="btn-red" @click="useBrowser"><i class="pi pi-compass" /> Use this browser's location</button>
            <button class="btn-o" @click="setAuto" title="Go back to the laptop's Windows location">Auto</button>
          </div>
          <div class="flex gap-2 items-center">
            <input v-model="manual" placeholder="Paste lat, lng  e.g. 10.7905, 78.7047" class="border border-slate-200 rounded-md px-2 py-1.5 text-[12px] w-64" @keyup.enter="saveManual" />
            <button class="btn-o" @click="saveManual">Save</button>
          </div>
          <div class="text-[10.5px] text-slate-400">Tip: Google Maps → long-press the lock's place → copy the numbers → paste here.</div>
        </div>
      </div>
    </div>

    <div class="grid grid-cols-4 gap-3">
      <div v-if="!d.sessions?.length" class="col-span-4 bg-white border border-dashed border-slate-300 rounded-xl p-6 text-center text-[13px] text-slate-500">
        <i class="pi pi-wifi text-2xl text-slate-300" /><div class="mt-1 font-semibold">Waiting for a device to connect…</div>
        <div class="text-[12px] text-slate-400">Test without a device: <code>python tools/test_capture.py</code> (in the backend folder)</div>
      </div>
      <div v-for="s in d.sessions" :key="s.peer + s.connected" class="bg-white border rounded-xl p-3 text-[12px] cursor-pointer"
        :class="filter === s.device_id ? 'border-red-400 ring-1 ring-red-200' : 'border-slate-200'" @click="filter = filter === s.device_id ? '' : s.device_id">
        <div class="flex justify-between"><b class="text-[13px]">{{ s.device_id || 'Unknown device' }}</b>
          <span class="text-[10px] font-semibold px-1.5 rounded" :class="s.open ? 'bg-emerald-50 text-emerald-600' : 'bg-slate-100 text-slate-500'">{{ s.open ? 'Connected' : 'Closed' }}</span></div>
        <div class="text-slate-500">{{ s.protocol || 'detecting…' }} · {{ s.packets }} packets</div>
        <div class="text-[11px] text-slate-400">{{ s.peer }} · since {{ s.connected?.slice(11) }} · last {{ s.last?.slice(11) || '—' }}</div>
      </div>
    </div>

    <div class="bg-white border border-slate-200 rounded-xl">
      <div class="flex justify-between items-center px-4 py-3 border-b border-slate-100">
        <b class="text-[14px]">Packets <span class="text-slate-400 font-normal">({{ rows.length }})</span></b>
        <span v-if="filter" class="text-[12px] text-red-600 cursor-pointer" @click="filter = ''">Device {{ filter }} ✕</span>
      </div>
      <table class="w-full text-[12px]">
        <thead class="text-[10.5px] text-slate-400 uppercase text-left"><tr><th class="px-4 py-2">Time</th><th>Device</th><th>Protocol</th><th>Message</th><th>Decoded</th><th></th></tr></thead>
        <tbody>
          <template v-for="p in rows" :key="p.id">
            <tr class="border-t border-slate-100 hover:bg-slate-50 cursor-pointer align-top" @click="open[p.id] = !open[p.id]">
              <td class="px-4 py-2 whitespace-nowrap">{{ p.time.slice(11) }}</td>
              <td class="whitespace-nowrap">{{ p.device_id || '—' }}</td>
              <td class="whitespace-nowrap">{{ p.protocol }}</td>
              <td class="whitespace-nowrap">{{ p.msg || '—' }}<span v-if="p.error" class="text-red-500"> · {{ p.error }}</span></td>
              <td class="py-2 text-slate-600">{{ summary(p) }}</td>
              <td class="pr-3 text-right"><i class="pi" :class="open[p.id] ? 'pi-angle-up' : 'pi-angle-down'" /></td>
            </tr>
            <tr v-if="open[p.id]" class="bg-slate-50">
              <td colspan="6" class="px-4 py-3 space-y-2">
                <div><div class="lbl">RAW HEX (in)</div><code class="break-all text-[11px]">{{ p.hex }}</code></div>
                <div><div class="lbl">ASCII</div><code class="break-all text-[11px]">{{ p.ascii }}</code></div>
                <div v-if="p.reply_hex"><div class="lbl">OUR REPLY (out)</div><code class="break-all text-[11px]">{{ p.reply_hex }}</code></div>
                <div v-if="p.decoded"><div class="lbl">DECODED</div><pre class="text-[11px] bg-white border border-slate-200 rounded p-2 overflow-auto">{{ JSON.stringify(p.decoded, null, 2) }}</pre></div>
                <a v-if="p.decoded?.latitude" class="text-blue-600 text-[12px]" target="_blank" :href="`https://www.google.com/maps?q=${p.decoded.latitude},${p.decoded.longitude}`">Open location in Google Maps →</a>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
// Live view of the raw capture port (backend/ingest/capture.py) — used to integrate a real device without a vendor document.
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue';
import { apiClient } from '@/core/api/apiClient';
const d = ref({ sessions: [], packets: [] });
const live = ref(true); const filter = ref(''); const open = reactive({});
const lockId = '675080192168';
const loc = ref({}); const locAddr = ref(''); const manual = ref(''); const locMsg = ref(''); const locErr = ref(false);
async function loadLoc() { try { loc.value = (await apiClient.get('/iot/real/location')).data || {}; } catch { /* offline */ } }
async function saveLoc(lat, lng, source, acc) {
  try {
    const r = (await apiClient.post('/iot/real/location', { latitude: lat, longitude: lng, source, accuracy_m: acc })).data;
    loc.value = r.location; locAddr.value = r.address || ''; locErr.value = false; locMsg.value = 'Saved — the map updates within 30 s.';
  } catch (e) { locErr.value = true; locMsg.value = 'Could not save: ' + e.message; }
}
function useBrowser() {
  if (!navigator.geolocation) { locErr.value = true; locMsg.value = 'This browser has no location support.'; return; }
  locErr.value = false; locMsg.value = 'Getting location… allow the browser prompt.';
  navigator.geolocation.getCurrentPosition(
    (p) => saveLoc(p.coords.latitude, p.coords.longitude, 'browser', p.coords.accuracy),
    (e) => { locErr.value = true; locMsg.value = 'Browser location failed: ' + e.message + ' — paste lat, lng instead.'; },
    { enableHighAccuracy: true, timeout: 20000, maximumAge: 0 });
}
function saveManual() {
  const m = manual.value.match(/(-?\d+(?:\.\d+)?)\s*[, ]\s*(-?\d+(?:\.\d+)?)/);
  if (!m) { locErr.value = true; locMsg.value = 'Enter as: 10.7905, 78.7047'; return; }
  saveLoc(parseFloat(m[1]), parseFloat(m[2]), 'manual', 5);
}
async function setAuto() { await apiClient.post('/iot/real/location', { source: 'auto' }); loc.value = {}; locAddr.value = ''; locErr.value = false; locMsg.value = 'Back to laptop (Windows) location.'; }
const sms = ref({ log: [], location: {} }); const cfg = ref({}); const smsText = ref(''); const smsMsg = ref(''); const smsErr = ref(false);
async function loadSms() { try { sms.value = (await apiClient.get('/iot/sms/log')).data; } catch { /* offline */ } }
async function loadCfg() { try { cfg.value = (await apiClient.get('/iot/sms/config')).data; } catch { /* offline */ } }
async function pasteSms() {
  if (!smsText.value.trim()) return;
  const r = (await apiClient.post('/iot/sms/incoming', { text: smsText.value.trim() })).data;
  if (r.parsed?.latitude !== undefined) {
    smsErr.value = false; smsMsg.value = `Location ${r.parsed.latitude}, ${r.parsed.longitude} applied (GPS ${r.parsed.gps_valid ? 'valid' : 'not fixed — last/cell location'}). Battery ${r.parsed.battery_pct ?? '—'}%.`;
    smsText.value = ''; loadSms(); loadLoc();
  } else { smsErr.value = true; smsMsg.value = 'Not a lock GPS reply (expected HL:GPS,…).'; }
}
async function saveCfg() { cfg.value = (await apiClient.post('/iot/sms/config', cfg.value)).data; smsErr.value = false; smsMsg.value = 'Settings saved.'; }
async function requestNow() {
  await saveCfg();
  const r = (await apiClient.post('/iot/sms/request-location')).data;
  smsErr.value = !r.ok; smsMsg.value = r.ok ? 'GPS request sent to the lock — reply comes in ~1 minute.' : 'Failed: ' + r.error;
  loadSms(); loadCfg();
}
const mdm = ref({ status: {}, ports: [], log: [], config: {} }); const mc = reactive({}); let mcLoaded = false; const mdmMsg = ref('');
async function loadModem() {
  try {
    mdm.value = (await apiClient.get('/iot/modem/status')).data;
    if (!mcLoaded) { Object.assign(mc, mdm.value.config); mcLoaded = true; }
  } catch { /* offline */ }
}
async function saveModem(on) { await apiClient.post('/iot/modem/config', { ...mc, enabled: on }); mc.enabled = on; loadModem(); }
async function modemSend(cmd) { const r = (await apiClient.post('/iot/modem/send', { to: 'tracker', text: cmd })).data; mdmMsg.value = r.ok ? `Queued: ${r.text}` : r.error; loadModem(); }
async function resetOdo() {
  if (!window.confirm('Start this vehicle odometer from 0 km now?\n(The tracker counter and production data are not changed.)')) return;
  const r = (await apiClient.post('/iot/teltonika/odometer-reset', { imei: trkImei.value })).data;
  jsonErr.value = !r.ok; jsonMsg.value = r.ok ? `Odometer 0 from ${r.since} (tracker total was ${r.baseline_km} km)` : r.error; loadLive();
}
const fuel = ref({}); const fc = reactive({ io: 270, mac: 'CA2A487E1CCB', tank_l: 200 }); let fcLoaded = false; const fuelMsg = ref(''); const fuelErr = ref(false);
async function loadFuel() {
  try {
    fuel.value = (await apiClient.get('/iot/teltonika/fuel', { params: { imei: trkImei.value } })).data;
    if (!fcLoaded && fuel.value.config) { Object.assign(fc, fuel.value.config); fcLoaded = true; }
  } catch { /* offline */ }
}
async function fuelSave(cal) {
  const r = (await apiClient.post('/iot/teltonika/fuel', cal ? { imei: trkImei.value, calibrate: cal } : { imei: trkImei.value, ...fc })).data;
  fuelErr.value = !r.ok; fuelMsg.value = r.ok ? (cal ? `${cal.toUpperCase()} point saved` : 'Saved') : r.error; loadFuel();
}
const tp = ref({}); const tc = reactive({ low_psi: 90, high_psi: 130, sensors: [{ position: 'FL', mac: 'C00000000169', slot: 2 }] }); let tcLoaded = false;
const tpMsg = ref(''); const tpErr = ref(false);
const tyreNow = (s) => (tp.value.now || []).find(t => t.sensor_id === String(s.mac || '').replace(/:/g, '').toUpperCase() || (!s.mac && t.position === s.position));
async function loadTpms() {
  try {
    tp.value = (await apiClient.get('/iot/teltonika/tpms', { params: { imei: trkImei.value } })).data;
    if (!tcLoaded && tp.value.config) { Object.assign(tc, JSON.parse(JSON.stringify(tp.value.config))); tcLoaded = true; }
  } catch { /* offline */ }
}
async function tpmsSave() {
  const r = (await apiClient.post('/iot/teltonika/tpms', { imei: trkImei.value, ...tc })).data;
  tpErr.value = !r.ok; tpMsg.value = r.ok ? 'Saved' : r.error; loadTpms();
}
const st = ref({}); const stRaw = ref([]); const stTel = ref([]); const stType = ref(''); const stVehicle = ref('TN09BY7788'); const stErr = ref('');
async function loadStore() {
  try {
    st.value = (await apiClient.get('/iot/store/status')).data || {};
    if (!st.value.url) { stRaw.value = []; stTel.value = []; return; }
    const params = { limit: 20, device_type: stType.value, vehicle: stVehicle.value };
    const [r, t] = await Promise.all([apiClient.get('/iot/store/raw', { params: { ...params, vehicle: '' } }), apiClient.get('/iot/store/telemetry', { params })]);
    stRaw.value = r.data.rows || []; stTel.value = t.data.rows || [];
    stErr.value = r.data.ok === false ? r.data.error : (t.data.ok === false ? t.data.error : '');
  } catch (e) { stErr.value = 'store not reachable'; }
}
function stSummary(r) {
  const d = r.data || {};
  if (d.elock) { const e = d.elock; return `${e.lock_state || ''} · seal ${e.seal ? 'yes' : 'no'} · battery ${e.battery_level ?? '—'}% · ${e.latitude ?? ''}, ${e.longitude ?? ''}`; }
  if (d.cam_gps) { const c = d.cam_gps; return `${c.latitude}, ${c.longitude} · ${c.online ? 'online' : 'offline'} · ACC ${c.cam_ignition} · ${c.speed} km/h`; }
  if (d.cam_alert_type) return `${d.cam_alert_type} (${d.cam_alert_code}) · ${d.cam_alert_timestamp || ''}`;
  if (d.latitude !== undefined) {
    const t = (d.tpms || []).map(x => `${x.position} ${x.pressure_psi ?? '—'} psi`).join(', ');
    return `${d.latitude}, ${d.longitude} · ign ${d.ignition_text || d.ignition} · ${d.external_voltage ?? '—'} V · odo ${d.odometer ?? '—'} km`
      + (d.fuel_raw !== undefined ? ` · fuel ${d.fuel_level_percent ?? '—'}% (raw ${d.fuel_raw})` : '') + (t ? ` · ${t}` : '');
  }
  return JSON.stringify(d).slice(0, 220);
}
const trk = ref({}); const jsonText = ref(''); const jsonMsg = ref(''); const jsonErr = ref(false);
async function loadLive() { try { trk.value = (await apiClient.get('/iot/teltonika/live', { params: { imei: trkImei.value } })).data; } catch { /* offline */ } }
async function pasteJson() {
  try {
    const r = (await apiClient.post('/iot/teltonika/json', { imei: trkImei.value, payload: jsonText.value })).data;
    jsonErr.value = !r.ok; jsonMsg.value = r.ok ? `Decoded ${r.fields.length} fields → ${r.vehicle}` : r.error; if (r.ok) loadLive();
  } catch (e) { jsonErr.value = true; jsonMsg.value = 'Not valid JSON'; }
}
const presets = ref([]); const cmdPick = ref(''); const cmdText = ref(''); const cmdRes = ref(null); const cmdBusy = ref(false); const copied = ref(false);
const presetHelp = computed(() => (presets.value.find(p => p.cmd === cmdText.value) || {}).help || '');
const srcLabel = (s) => ({ device: 'TCP (real device)', sms: 'SMS reply', pasted: 'pasted JSON' }[s] || s || '—');
async function loadPresets() { try { presets.value = (await apiClient.get('/iot/teltonika/commands')).data.presets || []; } catch { /* offline */ } }
async function sendCmd() {
  const cmd = cmdText.value.trim(); if (!cmd) return;
  const p = presets.value.find(x => x.cmd === cmd);
  if (p && p.confirm && !window.confirm(`Send "${cmd}" to the tracker?\n${p.help || ''}`)) return;
  cmdBusy.value = true; copied.value = false;
  try { cmdRes.value = (await apiClient.post('/iot/teltonika/command', { imei: trkImei.value, command: cmd }, { timeout: 40000 })).data; loadLive(); }
  catch (e) { cmdRes.value = { ok: false, error: 'Backend not reachable' }; }
  cmdBusy.value = false;
}
function copy(t) { try { navigator.clipboard.writeText(t); copied.value = true; } catch { /* no clipboard */ } }
const trackers = ref([]); const trkImei = ref(''); const trkText = ref(''); const trkMsg = ref(''); const trkErr = ref(false);
async function loadTrackers() {
  try { trackers.value = (await apiClient.get('/iot/teltonika/real-devices')).data || []; if (!trkImei.value && trackers.value.length) trkImei.value = trackers.value[0].imei; } catch { /* offline */ }
}
async function pasteTracker() {
  if (!trkText.value.trim()) return;
  const r = (await apiClient.post('/iot/teltonika/sms', { text: trkText.value.trim(), imei: trkImei.value })).data;
  trkErr.value = !r.ok;
  if (r.ok && r.kind === 'reply') { trkErr.value = false; trkMsg.value = `${r.vehicle}: ${r.message}`; trkText.value = ''; loadLive(); return; }
  trkMsg.value = r.ok ? `${r.vehicle}: ${r.parsed.latitude}, ${r.parsed.longitude} · ${r.parsed.satellites ?? 0} satellites · GPS ${r.parsed.gps_valid ? 'fixed' : 'not fixed (last position)'} · ${r.parsed.time_ist || ''}. Open Fleet Command → ${r.vehicle}.` : r.error;
  if (r.ok) { trkText.value = ''; loadLive(); }
}
const rows = computed(() => (d.value.packets || []).filter(p => !filter.value || p.device_id === filter.value));
async function load() { if (!live.value) return; try { d.value = (await apiClient.get('/iot/capture', { params: { limit: 300 } })).data; } catch { /* backend offline */ } }
async function clearAll() { await apiClient.post('/iot/capture/clear'); live.value = true; await load(); }
function summary(p) {
  const x = p.decoded || {};
  if (x.latitude !== undefined) return `${x.latitude}, ${x.longitude} · ${x.speed_kmh ?? 0} km/h · ${x.time || ''}${x.extra_items ? ' · extras ' + Object.keys(x.extra_items).join(' ') : ''}`;
  if (x.text) return x.text.slice(0, 90);
  if (x.imei) return 'IMEI ' + x.imei;
  return p.hex.slice(0, 60) + (p.hex.length > 60 ? '…' : '');
}
function exportJson() {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify(d.value.packets, null, 2)], { type: 'application/json' }));
  a.download = `device-capture-${new Date().toISOString().slice(0, 19).replace(/:/g, '')}.json`; a.click();
}
let t = null; let tStore = null;
onMounted(() => { load(); loadLoc(); loadSms(); loadCfg(); loadTrackers(); loadPresets(); loadLive(); loadModem(); t = setInterval(() => { load(); loadSms(); loadLive(); loadModem(); loadFuel(); loadTpms(); }, 2000); loadStore(); tStore = setInterval(loadStore, 5000); });
onUnmounted(() => { clearInterval(t); clearInterval(tStore); });
</script>

<style scoped>
@reference "tailwindcss";
.btn-o { @apply border border-slate-200 rounded-md px-3 py-1.5 text-[12px] flex items-center gap-1 bg-white; }
.btn-red { @apply bg-red-600 text-white rounded-md px-3 py-1.5 text-[12px] font-semibold flex items-center gap-1; }
.lbl { @apply text-[10px] font-bold text-slate-400 tracking-wider; }
.inp { @apply block w-full mt-0.5 border border-slate-200 rounded-md px-2 py-1.5 text-[12px] font-normal; }
label { @apply text-[11px] font-semibold text-slate-500; }
</style>
