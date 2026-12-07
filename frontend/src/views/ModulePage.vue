<template>
  <div class="p-4 space-y-4 text-slate-800">
    <div class="bg-white border border-slate-200 rounded-xl p-4 flex justify-between items-start">
      <div>
        <div class="text-[10px] font-bold text-red-600 tracking-wider uppercase">{{ parent }}</div>
        <div class="text-2xl font-bold">{{ title }}</div>
        <div class="text-[12px] text-slate-500">Mock build — this screen will be connected to the backend by the backend team.</div>
      </div>
      <div class="flex gap-2">
        <button class="border border-slate-200 rounded-md px-3 py-1.5 text-[12px] flex items-center gap-1"><i class="pi pi-filter" /> Filter</button>
        <button class="bg-red-600 text-white rounded-md px-3 py-1.5 text-[12px] font-semibold flex items-center gap-1"><i class="pi pi-plus" /> New</button>
      </div>
    </div>
    <div class="bg-white border border-slate-200 rounded-xl p-4">
      <div class="flex justify-between items-center mb-3">
        <div class="font-semibold text-[14px]">{{ title }} list</div>
        <div class="flex items-center gap-2 border border-slate-200 rounded-md px-2 py-1.5 text-[12px] w-64"><i class="pi pi-search text-slate-400" /><input placeholder="Search..." class="outline-none w-full" /></div>
      </div>
      <div class="border border-dashed border-slate-200 rounded-lg py-16 text-center">
        <i class="pi pi-inbox text-3xl text-slate-300" />
        <div class="text-[13px] font-semibold text-slate-500 mt-2">No records yet</div>
        <div class="text-[12px] text-slate-400">Records for “{{ title }}” will appear here.</div>
      </div>
    </div>
  </div>
</template>

<script setup>
// Placeholder screen for sidebar items that don't have their own page yet.
import { computed } from 'vue';
import { useRoute } from 'vue-router';
const route = useRoute();
const title = computed(() => route.query.t || String(route.params.slug || '').split('--').pop().replace(/-/g, ' '));
const parent = computed(() => route.query.p || '');
</script>
