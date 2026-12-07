<template>
  <div class="min-h-screen grid grid-cols-1 lg:grid-cols-[44%_56%] bg-white font-sans">
    <div class="flex flex-col justify-center px-10 lg:px-20">
      <div class="flex items-center gap-0.5 text-[30px] font-bold tracking-wide text-red-600 mb-10">
        HAUL<img src="/logo.png" alt="OO" class="h-[22px] mx-0.5" />P
      </div>
      <h1 class="text-3xl font-bold text-slate-900">Welcome back</h1>
      <p class="text-[13px] text-slate-500 mt-2 mb-8 max-w-sm">Sign in to manage your logistics, fleet, warehouse, and financial operations in one place.</p>
      <form class="max-w-md space-y-5" @submit.prevent="submit">
        <div>
          <label class="text-[12px] font-semibold text-slate-700">Email ID</label>
          <input v-model="username" class="inp" placeholder="Enter Email ID" autocomplete="username" />
        </div>
        <div>
          <label class="text-[12px] font-semibold text-slate-700">Password</label>
          <div class="relative">
            <input v-model="password" :type="show ? 'text' : 'password'" class="inp pr-10" placeholder="Enter Password" autocomplete="current-password" />
            <button type="button" class="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400" @click="show = !show"><i :class="show ? 'pi pi-eye' : 'pi pi-eye-slash'" /></button>
          </div>
        </div>
        <div class="text-right text-[12px] text-slate-600 cursor-pointer" @click="forgot = true">Forgot password?</div>
        <div v-if="forgot" class="text-[12px] text-slate-500 bg-slate-50 border border-slate-200 rounded-md p-2">Demo build: passwords are in <code>backend/users.json</code>.</div>
        <div v-if="error" class="text-[12px] text-red-600 bg-red-50 border border-red-200 rounded-md p-2">{{ error }}</div>
        <button class="w-full bg-[#0f2c45] hover:bg-[#0b2236] text-white font-semibold rounded-lg py-3 text-[14px] disabled:opacity-60" :disabled="busy">
          <i v-if="busy" class="pi pi-spin pi-spinner mr-2" />Login
        </button>
      </form>
      <div class="text-[11px] text-slate-400 mt-6">v6.2.0 · mock</div>
    </div>
    <div class="hidden lg:block relative bg-slate-100 overflow-hidden">
      <!-- Image is scaled like object-cover; the address cards are real text on top so they stay sharp at any size. -->
      <div class="hero">
        <img src="/login-hero.jpg" alt="" class="w-full h-full block" />
        <div class="addr" style="left:13.1%;top:19.2%;width:22.4%;height:6%"><span class="pin" /><span>465 Oak Avenue, Houston,<br>Texas, USA</span></div>
        <div class="addr" style="left:71.9%;top:44.6%;width:22.3%;height:5.5%"><span class="pin" /><span>789 Pine Street, Chicago,<br>Illinois, USA</span></div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { useAuthStore } from '@/core/auth/stores/auth.store';
const auth = useAuthStore(); const router = useRouter(); const route = useRoute();
const username = ref(''); const password = ref(''); const show = ref(false); const error = ref(''); const busy = ref(false); const forgot = ref(false);
async function submit() {
  error.value = ''; busy.value = true;
  try { await auth.login(username.value, password.value); router.replace(route.query.next || '/fleet-operations'); }
  catch (e) { error.value = e?.response?.data?.message || 'Login failed. Is the backend running?'; }
  finally { busy.value = false; }
}
</script>

<style scoped>
@reference "tailwindcss";
.hero { position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%); aspect-ratio: 894 / 756; min-width: 100%; min-height: 100%; container-type: inline-size; }
@supports not (aspect-ratio: 1) { .hero { width: 100%; height: 100%; } }
.hero img { object-fit: cover; }
.addr { position: absolute; display: flex; align-items: center; gap: 1.6cqw; padding: 0 1.4cqw 0 1.9cqw; background: #fff; border-radius: 0.7cqw;
  box-shadow: 0 0.3cqw 1.4cqw rgba(15, 23, 42, .10); font-size: 1.3cqw; line-height: 1.3; color: #334155; font-weight: 500; white-space: nowrap; -webkit-font-smoothing: antialiased; }
.pin { width: 1.7cqw; height: 1.7cqw; border-radius: 50%; background: radial-gradient(circle, #fff 0 20%, #111827 24%); flex-shrink: 0; }
.inp { @apply w-full mt-1.5 border border-slate-200 rounded-lg px-3 py-2.5 text-[13px] outline-none focus:border-slate-400; }
</style>
