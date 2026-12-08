import { createApp } from 'vue';
import { createPinia } from 'pinia';
import { createRouter, createWebHistory } from 'vue-router';
import PrimeVue from 'primevue/config';
import ToastService from 'primevue/toastservice';
import Aura from '@primevue/themes/aura';
import 'primeicons/primeicons.css';
import './style.css';
import App from './App.vue';

// Production screenshots use the light theme on Device Dashboard; default to it the first time.
try { if (!localStorage.getItem('fleeta_theme')) localStorage.setItem('fleeta_theme', 'light'); } catch (e) {}

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', component: () => import('./views/Login.vue'), meta: { public: true } },
    { path: '/', redirect: '/vehicles/TN09BY7788' },
    { path: '/dashboard', component: () => import('./views/VehicleList.vue') },
    { path: '/vehicles', component: () => import('./views/VehicleList.vue') },
    { path: '/vehicles/:vehicleNo', component: () => import('./views/VehicleDetail.vue') },
    { path: '/trips', redirect: '/vehicles/TN09BY7788?tab=trip' },
    { path: '/live-tracking', component: () => import('./views/LiveTracking.vue') },
    { path: '/fleet-operations', component: () => import('./views/FleetOperations.vue') },
    { path: '/fleeta/dashboard', component: () => import('./views/DeviceDashboard.vue') },
    { path: '/companies', component: () => import('./views/Companies.vue') },
    { path: '/device-onboarding', component: () => import('./views/DeviceOnboarding.vue') },
    { path: '/hrms-dashboard', component: () => import('./views/dash/HrmsDashboard.vue') },
    { path: '/transport-dashboard', redirect: '/dashboard' },
    { path: '/compliance-dashboard', component: () => import('./views/dash/ComplianceDashboard.vue') },
    { path: '/fms-dashboard', component: () => import('./views/dash/FmsDashboard.vue') },
    { path: '/tms-dashboard', component: () => import('./views/dash/TmsDashboard.vue') },
    { path: '/wms-dashboard', component: () => import('./views/dash/WmsDashboard.vue') },
    { path: '/fuel-dashboard', component: () => import('./views/dash/FuelDashboard.vue') },
    { path: '/device-capture', component: () => import('./views/DeviceCapture.vue') },
    { path: '/dashcam', component: () => import('./views/Dashcam.vue') },
    { path: '/m/:slug', component: () => import('./views/ModulePage.vue') },
    { path: '/:pathMatch(.*)*', redirect: '/fleet-operations' }
  ]
});

// Mock login guard: every page except /login needs a signed-in user (see backend/users.json).
const pinia = createPinia();
router.beforeEach(async (to) => {
  const { useAuthStore } = await import('./core/auth/stores/auth.store');
  const auth = useAuthStore(pinia);
  if (to.meta.public) return auth.isLoggedIn && to.path === '/login' ? '/vehicles/TN38AX4521' : true;
  if (!auth.isLoggedIn) return { path: '/login', query: { next: to.fullPath } };
  if (!auth._checked) { auth._checked = true; await auth.refresh(); if (!auth.isLoggedIn) return { path: '/login', query: { next: to.fullPath } }; }
  return true;
});

createApp(App)
  .use(pinia)
  .use(router)
  .use(PrimeVue, { theme: { preset: Aura, options: { darkModeSelector: '.app-dark' } } })
  .use(ToastService)
  .mount('#app');
