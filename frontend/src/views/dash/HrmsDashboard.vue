<template>
  <div class="p-4 space-y-4 text-slate-800" v-if="d">
    <div class="grid grid-cols-4 gap-4">
      <div class="kpi border-t-red-500" @click="dk = 'hrms_disciplinary'"><div><div class="kl">Open Disciplinary Cases</div><div class="kv">{{ d.open_disciplinary }}</div><div class="ks">Awaiting investigation/conclusion</div></div><span class="ki bg-red-50 text-red-500"><i class="pi pi-exclamation-triangle" /></span></div>
      <div class="kpi border-t-blue-500" @click="dk = 'hrms_queries'"><div><div class="kl">Open Queries</div><div class="kv">{{ d.open_queries }}</div><div class="ks">Awaiting HR response</div></div><span class="ki bg-blue-50 text-blue-500"><i class="pi pi-comments" /></span></div>
      <div class="kpi border-t-violet-500" @click="dk = 'hrms_users'"><div><div class="kl">Active Portal Users</div><div class="kv">{{ d.portal_users }}</div><div class="ks">of {{ d.total_staff }} total staff</div></div><span class="ki bg-violet-50 text-violet-500"><i class="pi pi-users" /></span></div>
      <div class="kpi"><div><div class="kl">Date and Time</div><div class="text-3xl font-bold tracking-wider mt-1">{{ clock }}</div><div class="ks">{{ today }}</div></div><span class="text-emerald-500"><i class="pi pi-calendar" /></span></div>
    </div>

    <div class="card">
      <div class="text-sm font-semibold mb-3 flex items-center gap-2"><i class="pi pi-bolt text-amber-500" /> Quick Actions</div>
      <div class="grid grid-cols-3 gap-3">
        <div v-for="q in quick" :key="q.t" class="flex items-center gap-3 border border-slate-200 rounded-lg px-3 py-2.5 hover:bg-slate-50 cursor-pointer">
          <span class="w-8 h-8 rounded-md flex items-center justify-center" :class="q.c"><i :class="q.i" /></span>
          <div><div class="text-[13px] font-semibold">{{ q.t }}</div><div class="text-[11px] text-slate-400">{{ q.s }}</div></div>
        </div>
      </div>
    </div>

    <div class="grid grid-cols-2 gap-4">
      <div class="card border-t-2 border-t-blue-500">
        <div class="flex justify-between items-center mb-3"><div class="text-sm font-semibold"><i class="pi pi-comments text-blue-500 mr-2" />Open Queries</div><button class="btn-o" @click="dk = 'hrms_queries'">View All <i class="pi pi-arrow-right text-[10px]" /></button></div>
        <div v-for="q in d.queries" :key="q.id" class="border border-slate-200 rounded-lg p-3 mb-2 flex justify-between">
          <div><div class="text-[11px] text-blue-600 font-semibold">{{ q.id }} <span class="ml-1 px-1.5 rounded bg-red-50 text-red-500 text-[10px]">{{ q.status }}</span></div>
            <div class="text-[13px] font-semibold mt-1">{{ q.title }}</div><div class="text-[11px] text-slate-400 mt-0.5"><i class="pi pi-user text-[10px]" /> {{ q.by }} · {{ q.category }}</div></div>
          <div class="text-[11px] text-slate-400"><i class="pi pi-calendar text-[10px]" /> {{ q.date }}</div>
        </div>
      </div>
      <div class="card border-t-2 border-t-pink-500">
        <div class="flex justify-between items-center mb-3"><div class="text-sm font-semibold"><i class="pi pi-megaphone text-pink-500 mr-2" />Recent Announcements</div><button class="btn-o">Manage <i class="pi pi-arrow-right text-[10px]" /></button></div>
        <div v-for="a in d.announcements" :key="a.title" class="border-l-4 border-pink-400 bg-slate-50 rounded p-3 mb-2">
          <div class="text-[13px] font-semibold">{{ a.title }}</div><div class="text-[11px] text-slate-400">Posted On {{ a.posted }}</div><div class="text-[12px] text-slate-600 mt-1">{{ a.body }}</div>
        </div>
      </div>
    </div>
    <DetailModal :kind="dk" @close="dk = null" />
  </div>
</template>

<script setup>
import { onMounted, onUnmounted, ref } from 'vue';
import { useDash } from '@/composables/useDash';
import DetailModal from '@/components/DetailModal.vue';
const dk = ref(null);
const { data: d } = useDash('hrms');
const clock = ref(''); const today = new Date().toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' });
let t; onMounted(() => { const f = () => (clock.value = new Date().toLocaleTimeString('en-GB')); f(); t = setInterval(f, 1000); }); onUnmounted(() => clearInterval(t));
const quick = [
  { t: 'Upload Documents & Policies', s: 'Manage company policies and documents', i: 'pi pi-folder', c: 'bg-amber-50 text-amber-500' },
  { t: 'Upload Payslip', s: 'Upload and distribute employee payslips', i: 'pi pi-money-bill', c: 'bg-emerald-50 text-emerald-500' },
  { t: 'Post Announcement', s: 'Broadcast messages to employees', i: 'pi pi-megaphone', c: 'bg-pink-50 text-pink-500' },
  { t: 'Disciplinary Cases', s: 'Manage disciplinary records', i: 'pi pi-exclamation-triangle', c: 'bg-red-50 text-red-500' },
  { t: 'Manage Users', s: 'Control user access and roles', i: 'pi pi-users', c: 'bg-violet-50 text-violet-500' },
  { t: 'View Queries', s: 'Respond to employee requests', i: 'pi pi-comments', c: 'bg-cyan-50 text-cyan-500' },
  { t: 'Manage Attendance', s: 'Bulk upload or manage daily attendance', i: 'pi pi-clock', c: 'bg-blue-50 text-blue-500' },
  { t: 'Upload Leave History', s: 'Upload employee leave records', i: 'pi pi-upload', c: 'bg-orange-50 text-orange-500' },
  { t: 'Upload Leave Balance', s: 'Manage leave allocations', i: 'pi pi-upload', c: 'bg-teal-50 text-teal-500' },
];
</script>

<style scoped>
@reference "tailwindcss";
.card { @apply bg-white border border-slate-200 rounded-xl p-4; }
.kpi { @apply bg-white border border-slate-200 border-t-2 rounded-xl p-4 flex justify-between items-start cursor-pointer hover:shadow-md; }
.kl { @apply text-[11px] font-semibold uppercase text-slate-500; }
.kv { @apply text-3xl font-bold mt-1; }
.ks { @apply text-[11px] text-slate-400 mt-1; }
.ki { @apply w-9 h-9 rounded-lg flex items-center justify-center; }
.btn-o { @apply text-[12px] border border-slate-200 rounded-md px-3 py-1 text-slate-600; }
</style>
