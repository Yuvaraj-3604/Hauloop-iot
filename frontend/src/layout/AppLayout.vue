<template>
  <div class="hl-shell" :class="{ 'hl-dark': darkMode }">
    <!-- Dark Navy Sidebar -->
    <aside class="hl-sb" :class="{ collapsed }">
      <div class="hl-brand" @click="router.push('/dashboard')">
        <img src="/hauloop-mark.png" alt="Hauloop" class="h-8 w-8 object-contain rounded-md bg-white/95 p-0.5 shrink-0" />
        <div v-if="!collapsed" class="hl-brand-text">
          <div class="hl-brand-name">HAULOOP</div>
          <div class="hl-brand-sub">Fleet &amp; Transport Platform</div>
        </div>
      </div>

      <nav class="hl-nav">
        <div v-for="m in menu" :key="m.label" class="hl-nav-group">
          <button
            class="hl-nav-item"
            :class="{ active: isGroupActive(m) }"
            :title="m.label"
            @click="onMenuClick(m)"
          >
            <i :class="m.icon" class="hl-nav-ic" />
            <span v-if="!collapsed" class="hl-nav-lbl">{{ m.label }}</span>
            <span v-if="!collapsed && m.badge" class="hl-nav-badge">{{ m.badge }}</span>
            <i
              v-if="!collapsed && m.children"
              class="pi hl-nav-chev"
              :class="open[m.label] ? 'pi-chevron-down' : 'pi-chevron-right'"
            />
          </button>

          <div v-if="!collapsed && m.children && open[m.label]" class="hl-subnav">
            <router-link
              v-for="c in m.children"
              :key="c.label"
              :to="c.to"
              class="hl-sub-item"
              :class="{ active: route.path === c.to }"
            >
              <span class="hl-sub-ic">{{ c.prefix }}</span>
              <span>{{ c.label }}</span>
            </router-link>
          </div>
        </div>
      </nav>

      <!-- Bottom Truck Graphic (seamlessly merged with sidebar) -->
      <div v-if="!collapsed" class="hl-sb-footer">
        <div class="hl-truck-banner">
          <img src="/sidebar-truck.jpg" alt="Hauloop Fleet" class="w-full h-[210px] object-cover object-bottom block" />
        </div>
      </div>
    </aside>

    <!-- Main Area -->
    <div class="hl-main">
      <!-- Top Header Bar -->
      <header class="hl-topbar">
        <div class="hl-tb-left">
          <button class="hl-burger" title="Toggle sidebar" @click="collapsed = !collapsed">
            <i class="pi pi-bars" />
          </button>
          <div class="hl-search-wrap">
            <i class="pi pi-search hl-search-ic" />
            <input
              ref="searchInput"
              v-model="searchQuery"
              placeholder="Search vehicle, driver, device, IMEI or page..."
              @keydown.enter="runSearch"
            />
            <span class="hl-kbd">Ctrl + K</span>
          </div>
        </div>

        <div class="hl-tb-right">
          <div class="hl-theme-pill" title="Toggle theme" @click="toggleTheme">
            <span class="hl-theme-opt" :class="{ active: !darkMode }"><i class="pi pi-sun" /></span>
            <span class="hl-theme-opt" :class="{ active: darkMode }"><i class="pi pi-moon" /></span>
          </div>

          <button class="hl-icon-btn" title="Notifications" @click.stop="openNotifs">
            <i class="pi pi-bell" />
            <span v-if="unread > 0" class="hl-dot" />
          </button>

          <button class="hl-icon-btn" title="Device Capture & Diagnostics" @click="router.push('/device-capture')">
            <i class="pi pi-question-circle" />
          </button>

          <button class="hl-icon-btn" title="Devices & Dashboards" @click="router.push('/fleeta/dashboard')">
            <i class="pi pi-th-large" />
          </button>

          <div class="hl-user-wrap" @click.stop="userMenu = !userMenu">
            <span class="hl-user-avatar">{{ initial }}</span>
            <div class="hl-user-meta">
              <div class="hl-user-name">{{ userName }}</div>
              <div class="hl-user-role">Fleet Admin</div>
            </div>
            <i class="pi pi-chevron-down hl-user-chev" />

            <div v-if="userMenu" class="hl-um" @click.stop>
              <div class="hl-um-head">
                <span class="hl-user-avatar">{{ initial }}</span>
                <div class="min-w-0">
                  <div class="hl-um-name">{{ userName }}</div>
                  <div class="hl-um-mail">{{ userEmail }}</div>
                </div>
              </div>
              <button class="hl-um-item" @click="openSettings"><i class="pi pi-cog" /> Settings</button>
              <button class="hl-um-item" @click="openNotifs">
                <i class="pi pi-bell" /> Notifications
                <span v-if="unread" class="hl-um-count">{{ unread }}</span>
              </button>
              <div class="hl-um-sep" />
              <button class="hl-um-item hl-um-logout" @click="logout"><i class="pi pi-sign-out" /> Log out</button>
            </div>
          </div>
        </div>
      </header>

      <SettingsModal :open="settings" @close="settings = false" />
      <NotificationsPanel :open="notifPanel" @close="notifPanel = false" @changed="loadNotifs" />
      <LiveAlarms />

      <main class="hl-content">
        <slot />
      </main>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { apiClient } from '@/core/api/apiClient';
import LiveAlarms from '@/components/LiveAlarms.vue';
import SettingsModal from '@/components/SettingsModal.vue';
import NotificationsPanel from '@/components/NotificationsPanel.vue';
import { useAuthStore } from '@/core/auth/stores/auth.store';

const auth = useAuthStore();
const route = useRoute();
const router = useRouter();

const collapsed = ref(false);
const darkMode = ref((() => { try { return localStorage.getItem('fleeta_theme') === 'dark'; } catch { return false; } })());
const userMenu = ref(false);
const settings = ref(false);
const notifPanel = ref(false);
const unread = ref(12);
const searchQuery = ref('');
const searchInput = ref(null);
const open = reactive({ Vehicles: true });

const userName = computed(() => auth.user?.full_name || auth.user?.username || 'Viewer');
const userEmail = computed(() => auth.user?.email || auth.user?.username || 'admin@hauloop.local');
const initial = computed(() => (userName.value || 'V')[0].toUpperCase());

const menu = computed(() => [
  { label: 'Dashboard', icon: 'pi pi-home', to: '/dashboard' },
  { label: 'Live Tracking', icon: 'pi pi-map-marker', to: '/live-tracking' },
  {
    label: 'Vehicles',
    icon: 'pi pi-truck',
    base: '/vehicles',
    children: [
      { label: 'Vehicle List', prefix: '÷', to: '/vehicles' },
      { label: 'Add Vehicle', prefix: '+', to: '/vehicles?add=1' },
      { label: 'Vehicle Groups', prefix: '+', to: '/companies' },
    ],
  },
  { label: 'Devices', icon: 'pi pi-tablet', to: '/fleeta/dashboard' },
  { label: 'Trips & Routes', icon: 'pi pi-directions', to: '/trips', tab: 'trip' },
  { label: 'Maintenance', icon: 'pi pi-wrench', to: '/vehicles/TN09BY7788?tab=maintenance', tab: 'maintenance' },
  { label: 'Alerts & Events', icon: 'pi pi-bell', to: '/vehicles/TN09BY7788?tab=alerts', tab: 'alerts', badge: unread.value || null },
  { label: 'Reports & Analytics', icon: 'pi pi-chart-bar', to: '/vehicles/TN09BY7788?tab=travel', tab: 'travel' },
  { label: 'Master Data', icon: 'pi pi-database', to: '/device-capture' },
  { label: 'Settings', icon: 'pi pi-cog', action: () => (settings.value = true) },
]);

function isGroupActive(m) {
  const curTab = String(route.query.tab || '');
  if (m.tab) {
    return (route.path.startsWith('/vehicles/') && curTab === m.tab) || route.path === m.to;
  }
  if (m.label === 'Vehicles') {
    return (route.path === '/vehicles' || (route.path.startsWith('/vehicles/') && !['trip', 'maintenance', 'alerts', 'travel'].includes(curTab))) || route.path === '/device-onboarding';
  }
  if (!m.to) return false;
  return route.path === m.to.split('?')[0];
}

function onMenuClick(m) {
  if (m.action) {
    m.action();
    return;
  }
  if (m.children) {
    if (collapsed.value) collapsed.value = false;
    open[m.label] = !open[m.label];
    return;
  }
  if (m.to) router.push(m.to);
}

function toggleTheme() {
  darkMode.value = !darkMode.value;
  try {
    localStorage.setItem('fleeta_theme', darkMode.value ? 'dark' : 'light');
    document.documentElement.classList.toggle('app-dark', darkMode.value);
  } catch { /* ignore */ }
}

function runSearch() {
  const q = searchQuery.value.trim().toUpperCase();
  if (!q) return;
  if (q.startsWith('TN') || q.startsWith('KA') || q.startsWith('TS') || q.startsWith('AP')) {
    router.push(`/vehicles/${encodeURIComponent(q)}`);
    searchQuery.value = '';
  } else {
    router.push({ path: '/vehicles', query: { q: searchQuery.value.trim() } });
  }
}

async function loadNotifs() {
  try {
    const c = (await apiClient.get('/iot/dash/notifications/count')).data?.unread;
    if (typeof c === 'number') unread.value = c;
  } catch { /* backend offline */ }
}

function openNotifs() {
  userMenu.value = false;
  notifPanel.value = true;
}

function openSettings() {
  userMenu.value = false;
  settings.value = true;
}

function logout() {
  userMenu.value = false;
  auth.logout();
  router.replace('/login');
}

const closeMenu = () => { userMenu.value = false; };
const onKey = (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
    e.preventDefault();
    searchInput.value?.focus();
  }
};

let notifTimer = null;
onMounted(() => {
  document.addEventListener('click', closeMenu);
  window.addEventListener('keydown', onKey);
  loadNotifs();
  notifTimer = setInterval(loadNotifs, 20000);
});
onUnmounted(() => {
  document.removeEventListener('click', closeMenu);
  window.removeEventListener('keydown', onKey);
  clearInterval(notifTimer);
});
</script>

<style scoped>
.hl-shell {
  display: flex;
  height: 100vh;
  width: 100vw;
  overflow: hidden;
  background: #f3f6fb;
  color: #0f172a;
  font-family: 'Inter', system-ui, -apple-system, sans-serif;
}

/* Sidebar */
.hl-sb {
  width: 224px;
  background: linear-gradient(180deg, #0b162c 0%, #0f2040 65%, #112448 100%);
  color: #cbd5e1;
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  transition: width 0.2s ease;
  box-shadow: 2px 0 12px rgba(15, 23, 42, 0.08);
  z-index: 20;
}
.hl-sb.collapsed {
  width: 64px;
}

.hl-brand {
  height: 60px;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 16px;
  cursor: pointer;
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
}
.hl-brand-mark {
  display: flex;
  gap: 3px;
  align-items: center;
}
.hl-slash {
  width: 5px;
  height: 20px;
  background: #ef4444;
  border-radius: 2px;
  transform: skewX(-18deg);
}
.hl-brand-name {
  font-size: 16px;
  font-weight: 800;
  letter-spacing: 0.06em;
  color: #ffffff;
  line-height: 1.1;
}
.hl-brand-sub {
  font-size: 9.5px;
  color: #94a3b8;
  line-height: 1.2;
}

.hl-nav {
  flex: 1;
  overflow-y: auto;
  padding: 12px 10px;
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.hl-nav::-webkit-scrollbar {
  width: 4px;
}
.hl-nav::-webkit-scrollbar-thumb {
  background: rgba(255, 255, 255, 0.14);
  border-radius: 4px;
}

.hl-nav-item {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 9px 12px;
  border: none;
  border-radius: 8px;
  background: transparent;
  color: #cbd5e1;
  font-size: 12.5px;
  font-weight: 500;
  cursor: pointer;
  text-align: left;
  transition: background 0.15s, color 0.15s;
}
.hl-nav-item:hover {
  background: rgba(255, 255, 255, 0.08);
  color: #ffffff;
}
.hl-nav-item.active {
  background: linear-gradient(90deg, #dc2626 0%, #ef4444 100%);
  color: #ffffff;
  font-weight: 600;
  box-shadow: 0 4px 12px rgba(220, 38, 38, 0.35);
}
.hl-nav-ic {
  font-size: 14px;
  width: 16px;
  text-align: center;
  flex-shrink: 0;
}
.hl-nav-lbl {
  flex: 1;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.hl-nav-badge {
  background: #ef4444;
  color: #fff;
  font-size: 10px;
  font-weight: 700;
  padding: 1px 6px;
  border-radius: 999px;
}
.hl-nav-chev {
  font-size: 10px;
  opacity: 0.75;
}

.hl-subnav {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 4px 0 4px 20px;
}
.hl-sub-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 7px 10px;
  border-radius: 6px;
  color: #94a3b8;
  font-size: 12px;
  text-decoration: none;
  transition: color 0.15s, background 0.15s;
}
.hl-sub-item:hover,
.hl-sub-item.active {
  color: #ffffff;
  background: rgba(255, 255, 255, 0.06);
}
.hl-sub-ic {
  font-size: 12px;
  width: 12px;
  text-align: center;
  color: #94a3b8;
}

.hl-sb-footer {
  margin-top: auto;
  padding: 0;
}
.hl-truck-banner {
  position: relative;
  overflow: hidden;
}
.hl-truck-banner img {
  -webkit-mask-image: linear-gradient(to bottom, transparent 0%, rgba(0, 0, 0, 0.7) 14%, #000 28%, #000 100%);
  mask-image: linear-gradient(to bottom, transparent 0%, rgba(0, 0, 0, 0.7) 14%, #000 28%, #000 100%);
  filter: contrast(1.12) saturate(1.15) brightness(1.04);
  image-rendering: -webkit-optimize-contrast;
}
.hl-truck-svg {
  display: block;
  width: 100%;
  height: auto;
}

/* Main Column */
.hl-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.hl-topbar {
  height: 56px;
  background: #ffffff;
  border-bottom: 1px solid #e2e8f0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  flex-shrink: 0;
  gap: 16px;
}
.hl-tb-left {
  display: flex;
  align-items: center;
  gap: 12px;
  flex: 1;
  max-width: 460px;
}
.hl-burger {
  border: none;
  background: transparent;
  color: #475569;
  font-size: 16px;
  cursor: pointer;
  padding: 6px;
  border-radius: 8px;
}
.hl-burger:hover {
  background: #f1f5f9;
}

.hl-search-wrap {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 8px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 6px 10px;
}
.hl-search-ic {
  color: #94a3b8;
  font-size: 13px;
}
.hl-search-wrap input {
  border: none;
  background: transparent;
  outline: none;
  font-size: 12.5px;
  color: #1e293b;
  width: 100%;
}
.hl-kbd {
  font-size: 10.5px;
  font-weight: 600;
  color: #475569;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 2px 6px;
  white-space: nowrap;
}

.hl-tb-right {
  display: flex;
  align-items: center;
  gap: 10px;
}
.hl-theme-pill {
  display: flex;
  align-items: center;
  background: #f1f5f9;
  border-radius: 999px;
  padding: 3px;
  cursor: pointer;
}
.hl-theme-opt {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  color: #64748b;
}
.hl-theme-opt.active {
  background: #fef3c7;
  color: #d97706;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.08);
}

.hl-icon-btn {
  position: relative;
  width: 34px;
  height: 34px;
  border-radius: 50%;
  border: 1px solid #e2e8f0;
  background: #ffffff;
  color: #475569;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  font-size: 14px;
}
.hl-icon-btn:hover {
  background: #f8fafc;
  color: #0f172a;
}
.hl-dot {
  position: absolute;
  top: 6px;
  right: 7px;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #ef4444;
  border: 1.5px solid #fff;
}

.hl-user-wrap {
  position: relative;
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 4px 10px 4px 4px;
  border-radius: 999px;
  border: 1px solid #e2e8f0;
  background: #ffffff;
  cursor: pointer;
}
.hl-user-avatar {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: #0f172a;
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 13px;
  flex-shrink: 0;
}
.hl-user-meta {
  line-height: 1.15;
}
.hl-user-name {
  font-size: 12px;
  font-weight: 700;
  color: #0f172a;
}
.hl-user-role {
  font-size: 10px;
  color: #64748b;
}
.hl-user-chev {
  font-size: 10px;
  color: #64748b;
}

.hl-um {
  position: absolute;
  right: 0;
  top: calc(100% + 8px);
  width: 224px;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  box-shadow: 0 12px 30px rgba(15, 23, 42, 0.14);
  padding: 8px;
  z-index: 3000;
}
.hl-um-head {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px;
  background: #f8fafc;
  border-radius: 8px;
  margin-bottom: 6px;
}
.hl-um-name {
  font-size: 13px;
  font-weight: 700;
  color: #0f172a;
}
.hl-um-mail {
  font-size: 11px;
  color: #64748b;
  overflow: hidden;
  text-overflow: ellipsis;
}
.hl-um-item {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 8px 10px;
  border: none;
  background: transparent;
  border-radius: 8px;
  font-size: 12.5px;
  color: #334155;
  cursor: pointer;
  text-align: left;
}
.hl-um-item:hover {
  background: #f1f5f9;
}
.hl-um-count {
  margin-left: auto;
  background: #ef4444;
  color: #fff;
  font-size: 10px;
  padding: 1px 6px;
  border-radius: 999px;
}
.hl-um-sep {
  height: 1px;
  background: #e2e8f0;
  margin: 4px 0;
}
.hl-um-logout {
  color: #dc2626;
}

.hl-content {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 16px 20px 24px;
}

/* Dark Mode */
.hl-shell.hl-dark,
.hl-dark .hl-main,
.hl-dark .hl-content {
  background: #0b1220;
  color: #e2e8f0;
}
.hl-dark .hl-topbar {
  background: #111827;
  border-bottom-color: #1e293b;
  color: #e2e8f0;
}
.hl-dark .hl-search-wrap,
.hl-dark .hl-theme-pill,
.hl-dark .hl-icon-btn,
.hl-dark .hl-burger {
  background: #1e293b;
  border-color: #334155;
  color: #e2e8f0;
}
.hl-dark .hl-search-wrap input {
  color: #e2e8f0;
}
.hl-dark .hl-user-name {
  color: #f1f5f9;
}
.hl-dark :deep(.vd-card),
.hl-dark :deep(.vd-banner),
.hl-dark :deep(.vd-comp-aside),
.hl-dark :deep(.vl-kpi),
.hl-dark :deep(.vl-table-wrap),
.hl-dark :deep(.vl-search),
.hl-dark :deep(.vd-tab),
.hl-dark :deep(.vd-select),
.hl-dark :deep(.vd-finput),
.hl-dark :deep(.vd-btn-out),
.hl-dark :deep(.vd-comp-item),
.hl-dark :deep(.vd-st-tile),
.hl-dark :deep(.vd-tel-tile),
.hl-dark :deep(.vd-sen-tile) {
  background: #111827 !important;
  border-color: #1e293b !important;
  color: #e2e8f0 !important;
}
.hl-dark :deep(.vd-tab.active) {
  background: #dc2626 !important;
  border-color: #dc2626 !important;
  color: #ffffff !important;
}
.hl-dark :deep(h1),
.hl-dark :deep(strong),
.hl-dark :deep(.vd-veh-no),
.hl-dark :deep(.vd-m-val),
.hl-dark :deep(.vl-kpi-val) {
  color: #f8fafc !important;
}
</style>
