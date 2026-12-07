<template>
  <div class="p-6 max-w-3xl mx-auto text-slate-800">
    <div class="flex items-center justify-between mb-5">
      <div><div class="text-2xl font-bold">Companies</div><div class="text-[13px] text-slate-500">Companies added here appear in Add Devices → Company.</div></div>
      <router-link to="/device-onboarding" class="text-[13px] border border-slate-200 bg-white rounded-lg px-3 py-2"><i class="pi pi-plus text-[11px] mr-1" />Add Devices</router-link>
    </div>
    <div class="bg-white border border-slate-200 rounded-xl p-5">
      <form class="flex gap-2" @submit.prevent="add">
        <input v-model="name" class="flex-1 border border-slate-200 rounded-lg px-3 py-2 text-[13px] outline-none focus:border-red-400" placeholder="Enter company name" />
        <button class="bg-red-600 text-white rounded-lg px-4 text-[13px] font-semibold disabled:opacity-50" :disabled="!name.trim()">Add Company</button>
      </form>
      <div v-if="msg" class="text-[12px] mt-2" :class="ok ? 'text-emerald-600' : 'text-red-600'">{{ msg }}</div>
      <table class="w-full text-[13px] mt-5">
        <thead><tr class="text-left text-[11px] uppercase text-slate-400 border-b border-slate-200"><th class="py-2">Company</th><th>Devices</th><th class="text-right">Action</th></tr></thead>
        <tbody><tr v-for="c in rows" :key="c.name" class="border-b border-slate-100">
          <td class="py-2.5 font-semibold">{{ c.name }}</td><td>{{ c.devices }}</td>
          <td class="text-right"><button class="text-[12px] text-red-600 disabled:text-slate-300" :disabled="c.devices > 0" :title="c.devices ? 'Has devices' : ''" @click="del(c.name)">Delete</button></td></tr></tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue';
import { apiClient } from '@/core/api/apiClient';
const rows = ref([]); const name = ref(''); const msg = ref(''); const ok = ref(true);
const load = async () => { rows.value = (await apiClient.get('/iot/fleeta/companies')).data; };
async function add() {
  msg.value = '';
  try { await apiClient.post('/iot/fleeta/companies', { name: name.value.trim() }); ok.value = true; msg.value = `${name.value.trim()} added`; name.value = ''; await load(); }
  catch (e) { ok.value = false; msg.value = e?.response?.data?.message || 'Could not add company'; }
}
async function del(n) {
  try { await apiClient.delete(`/iot/fleeta/companies/${encodeURIComponent(n)}`); await load(); }
  catch (e) { ok.value = false; msg.value = e?.response?.data?.message || 'Could not delete'; }
}
onMounted(load);
</script>
