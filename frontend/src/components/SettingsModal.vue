<template>
  <div v-if="open" class="fixed inset-0 z-[2000] bg-slate-900/40 flex items-center justify-center" @click.self="$emit('close')">
    <div class="bg-white rounded-2xl shadow-2xl w-[min(720px,94vw)] h-[560px] flex flex-col overflow-hidden">
      <div class="flex justify-between items-center px-6 py-5 border-b border-slate-100">
        <div class="text-xl font-semibold text-slate-800">Settings</div>
        <button class="w-9 h-9 rounded-full border border-slate-300 hover:bg-slate-50" @click="$emit('close')"><i class="pi pi-times" /></button>
      </div>
      <div class="flex flex-1 min-h-0">
        <div class="w-56 bg-slate-50 border-r border-slate-100 p-4 flex flex-col">
          <button v-for="t in tabs" :key="t.k" class="flex items-center gap-3 px-2 py-2 text-[14px] rounded-md text-left" :class="tab === t.k ? 'font-semibold text-slate-900' : 'text-slate-500'" @click="tab = t.k"><i :class="t.i" />{{ t.l }}</button>
          <div class="mt-auto text-[11px] text-slate-400">v6.2.0</div>
        </div>
        <div class="flex-1 p-7 overflow-auto">
          <template v-if="tab === 'general'">
            <div class="h">General Settings</div>
            <div class="flex items-center gap-5 my-6">
              <div class="w-16 h-16 rounded-full bg-orange-600 text-white flex items-center justify-center text-2xl font-bold">{{ initial }}</div>
              <div><div class="font-semibold text-[16px]">{{ u.full_name }}</div><div class="text-[13px] text-slate-500">{{ u.email }}</div></div>
            </div>
            <div class="bg-slate-50 border border-slate-100 rounded-xl p-5">
              <div class="flex justify-between items-center mb-4"><b class="text-[14px]">Personal Information</b>
                <button v-if="!edit" class="btn-red" @click="startEdit">Edit Profile</button>
                <div v-else class="flex gap-2"><button class="btn-o" @click="edit = false">Cancel</button><button class="btn-red" @click="saveProfile">Save</button></div></div>
              <div class="grid grid-cols-[120px_1fr] gap-y-3 text-[13px] items-center">
                <div class="text-slate-500">Full Name</div><div><input v-if="edit" v-model="form.full_name" class="inp" /><span v-else>{{ u.full_name }}</span></div>
                <div class="text-slate-500">Phone Number</div><div><input v-if="edit" v-model="form.phone" class="inp" /><span v-else>{{ u.phone || 'Not set' }}</span></div>
                <div class="text-slate-500">Username</div><div>{{ u.username }}</div>
              </div>
            </div>
          </template>
          <template v-else-if="tab === 'roles'">
            <div class="h">Assigned Roles</div>
            <p class="text-[13px] text-slate-500 my-4">These are the roles currently assigned to your account. Your available modules and permissions are based on these roles.</p>
            <div class="flex flex-wrap gap-2"><span v-for="r in u.roles" :key="r" class="chip"><span class="dot" />{{ r }}</span></div>
          </template>
          <template v-else-if="tab === 'companies'">
            <div class="h">Assigned Companies</div>
            <p class="text-[13px] text-slate-500 my-4">These are the companies your account is mapped to. Select a company to switch your active context.</p>
            <router-link to="/companies" class="text-[12px] text-red-600 font-semibold" @click="$emit('close')">+ Add / manage companies</router-link>
            <div class="flex flex-wrap gap-2 mt-3"><button v-for="(c, i) in u.companies" :key="c" class="chip" :class="i === 0 ? 'ring-1 ring-slate-700' : ''" @click="auth.setActiveCompany(c)"><span class="dot" />{{ c }}</button></div>
          </template>
          <template v-else>
            <div class="h">Security &amp; Login</div>
            <div class="border border-slate-200 rounded-xl p-5 mt-5">
              <div class="flex items-center gap-4"><span class="w-10 h-10 rounded-lg bg-slate-100 flex items-center justify-center"><i class="pi pi-key" /></span>
                <div class="flex-1"><b class="text-[14px]">Password</b><div class="text-[12px] text-slate-500">A strong password helps prevent unauthorized access to your account.</div></div>
                <button v-if="!pw.open" class="btn-red" @click="pw.open = true">Change Password</button></div>
              <div v-if="pw.open" class="mt-4 space-y-2">
                <input v-model="pw.current" type="password" class="inp" placeholder="Current password" />
                <input v-model="pw.next" type="password" class="inp" placeholder="New password (min 8 characters)" />
                <div v-if="pw.msg" class="text-[12px]" :class="pw.ok ? 'text-emerald-600' : 'text-red-600'">{{ pw.msg }}</div>
                <div class="flex gap-2 justify-end"><button class="btn-o" @click="pw.open = false">Cancel</button><button class="btn-red" @click="changePw">Update</button></div>
              </div>
            </div>
          </template>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, reactive, ref } from 'vue';
import { useRouter } from 'vue-router';
import { useAuthStore } from '@/core/auth/stores/auth.store';
defineProps({ open: Boolean });
const emit = defineEmits(['close']);
const auth = useAuthStore(); const router = useRouter();
const u = computed(() => auth.user || {});
const initial = computed(() => (u.value.full_name || u.value.username || '?')[0].toUpperCase());
const tabs = [{ k: 'general', l: 'General', i: 'pi pi-user' }, { k: 'roles', l: 'Roles', i: 'pi pi-users' }, { k: 'companies', l: 'Companies', i: 'pi pi-building' }, { k: 'security', l: 'Security', i: 'pi pi-lock' }];
const tab = ref('general'); const edit = ref(false); const form = reactive({ full_name: '', phone: '' });
const pw = reactive({ open: false, current: '', next: '', msg: '', ok: false });
function startEdit() { form.full_name = u.value.full_name; form.phone = u.value.phone; edit.value = true; }
async function saveProfile() { await auth.updateProfile({ ...form }); edit.value = false; }
async function changePw() {
  pw.msg = '';
  try { await auth.changePassword(pw.current, pw.next); pw.ok = true; pw.msg = 'Password updated.'; pw.current = pw.next = ''; }
  catch (e) { pw.ok = false; pw.msg = e?.response?.data?.message || 'Could not update password'; }
}
</script>

<style scoped>
@reference "tailwindcss";
.h { @apply text-[17px] font-semibold text-slate-800 pb-3 border-b border-slate-100; }
.btn-red { @apply bg-red-600 text-white text-[12px] font-semibold rounded-md px-3 py-1.5; }
.btn-o { @apply border border-slate-200 text-[12px] rounded-md px-3 py-1.5; }
.inp { @apply w-full border border-slate-200 rounded-md px-2 py-1.5 text-[13px] bg-white; }
.chip { @apply flex items-center gap-2 border border-red-200 bg-red-50/60 rounded-full px-3 py-1 text-[13px] text-slate-700; }
.dot { @apply w-2 h-2 rounded-full bg-red-600; }
</style>
