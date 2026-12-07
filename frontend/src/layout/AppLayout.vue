<template>
  <div class="app-shell">
    <!-- Left black sidebar -->
    <aside class="sb" :class="{ collapsed }">
      <div class="sb-logo">
        <div class="sb-logo-box">
          <img src="/logo.png" alt="Hauloop" :class="collapsed ? 'sb-logo-sm' : 'sb-logo-img'" />
        </div>
      </div>
      <nav class="sb-nav">
        <div v-for="m in menu" :key="m.label" class="sb-group">
          <component :is="m.to ? 'router-link' : 'button'" :to="m.to" class="sb-item" :class="{ active: isMenuActive(m) || open[m.label] }" :title="m.label" @click="toggle(m)">
            <i :class="m.icon" />
            <span v-if="!collapsed" class="sb-label">{{ m.label }}</span>
            <i v-if="!collapsed && m.children" class="pi sb-chev" :class="open[m.label] ? 'pi-chevron-up' : 'pi-chevron-down'" />
          </component>
          <div v-if="!collapsed && open[m.label] && m.children" class="sb-tree">
            <div v-for="c in m.children" :key="c.label" class="sb-node">
              <component :is="c.children ? 'button' : 'router-link'" :to="c.children ? undefined : linkOf(c, m)" class="sb-subitem" :class="{ on: open[m.label + '/' + c.label] }"
                @click="c.children && (open[m.label + '/' + c.label] = !open[m.label + '/' + c.label])">
                <i :class="c.icon" class="sb-sub-ic" /><span class="flex-1">{{ c.label }}</span>
                <i v-if="c.children" class="pi sb-chev" :class="open[m.label + '/' + c.label] ? 'pi-chevron-up' : 'pi-chevron-down'" />
              </component>
              <div v-if="c.children && open[m.label + '/' + c.label]" class="sb-tree sb-tree2">
                <router-link v-for="g in c.children" :key="g.label" :to="linkOf(g, m, c)" class="sb-subitem sb-leaf">
                  <i :class="g.icon" class="sb-sub-ic" /><span>{{ g.label }}</span>
                </router-link>
              </div>
            </div>
          </div>
        </div>
      </nav>
      <div class="sb-user-wrap">
        <div class="sb-user" :class="{ open: userMenu }" @click.stop="toggleUserMenu" title="Account">
          <span class="sb-avatar">{{ initial }}<span v-if="unread" class="sb-badge">{{ unread > 99 ? '99+' : unread }}</span></span>
          <span v-if="!collapsed" class="sb-uname">{{ userName }}</span>
        </div>
        <!-- User menu (same pattern as production) -->
        <div v-if="userMenu" class="um" :class="{ 'um-collapsed': collapsed }" @click.stop>
          <div class="um-head">
            <span class="um-avatar">{{ initial }}</span>
            <div class="min-w-0"><div class="um-name">{{ userName }}</div><div class="um-mail" :title="userEmail">{{ userEmail }}</div></div>
          </div>
          <button class="um-item" @click="openSettings"><i class="pi pi-cog" /> Settings</button>
          <button class="um-item" @click="openNotifs"><i class="pi pi-bell" /> Notifications
            <span v-if="unread" class="um-count">{{ unread > 99 ? '99+' : unread }}</span></button>
          <div class="um-sep" />
          <button class="um-item um-logout" @click="logout"><i class="pi pi-sign-out" /> Log out</button>
        </div>
      </div>
    </aside>

    <!-- Main column -->
    <div class="main">
      <header class="topbar">
        <div class="tb-left">
          <button class="tb-burger" @click="collapsed = !collapsed"><i class="pi pi-bars" /></button>
          <i class="pi pi-home tb-home" />
          <i class="pi pi-angle-right tb-sep" />
          <span class="tb-crumb">Dashboard</span>
        </div>
        <div class="tb-right">
          <div class="tb-search"><i class="pi pi-search" /><input placeholder="Search..." /></div>
          <button class="tb-bell-btn" title="Notifications" @click.stop="openNotifs"><i class="pi pi-bell tb-bell" />
            <span v-if="unread" class="tb-bell-badge">{{ unread > 99 ? '99+' : unread }}</span></button>
        </div>
      </header>

      <div class="tabs">
        <button class="tab-nav" :disabled="!canLeft" title="Scroll left" @click="scrollTabs(-1)"><i class="pi pi-angle-left" /></button>
        <div ref="strip" class="tab-strip" :class="{ grabbing: dragScroll.moved }" @scroll="updateArrows" @wheel.prevent="onWheel"
          @mousedown="startDragScroll">
          <router-link v-for="(t, i) in orderedTabs" :key="t.to" :to="t.to" class="tab" :class="{ active: isActive(t), 'drop-before': dropAt === i && dragIdx !== null && dragIdx !== i }"
            draggable="true" @dragstart="onDragStart(i, $event)" @dragover.prevent="dropAt = i" @drop.prevent="onDrop(i)" @dragend="dragIdx = dropAt = null"
            @click="onTabClick">
            <i :class="t.icon" /> {{ t.label }}
          </router-link>
        </div>
        <button class="tab-nav" :disabled="!canRight" title="Scroll right" @click="scrollTabs(1)"><i class="pi pi-angle-right" /></button>
      </div>

      <SettingsModal :open="settings" @close="settings = false" />
      <NotificationsPanel :open="notifPanel" @close="notifPanel = false" @changed="loadNotifs" />
      <LiveAlarms />
      <div class="layout-content-wrapper">
        <div class="layout-content">
          <slot />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { nextTick, onMounted, onUnmounted, reactive, ref, watch } from 'vue';
import { computed } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { apiClient } from '@/core/api/apiClient';
import LiveAlarms from '@/components/LiveAlarms.vue';
import SettingsModal from '@/components/SettingsModal.vue';
import NotificationsPanel from '@/components/NotificationsPanel.vue';
import { useAuthStore } from '@/core/auth/stores/auth.store';
const auth = useAuthStore();
const settings = ref(false);
const userMenu = ref(false); const notifPanel = ref(false); const unread = ref(0);
const userEmail = computed(() => auth.user?.email || auth.user?.username || '');
async function loadNotifs() { try { unread.value = (await apiClient.get('/iot/dash/notifications/count')).data?.unread || 0; } catch { /* backend offline */ } }
function openNotifs() { userMenu.value = false; notifPanel.value = true; }
function toggleUserMenu() { userMenu.value = !userMenu.value; if (userMenu.value) loadNotifs(); }
function openSettings() { userMenu.value = false; settings.value = true; }
function logout() { userMenu.value = false; auth.logout(); router.replace('/login'); }
const closeMenu = () => { userMenu.value = false; };
let notifTimer = null;
onMounted(() => { document.addEventListener('click', closeMenu); loadNotifs(); notifTimer = setInterval(loadNotifs, 20000); });
onUnmounted(() => { document.removeEventListener('click', closeMenu); clearInterval(notifTimer); });
const userName = computed(() => auth.user?.full_name || auth.user?.username || '');
const initial = computed(() => (userName.value || '?')[0].toUpperCase());

const route = useRoute();
const router = useRouter();
const collapsed = ref(false);
// Device Dashboard runs with the icon rail (as in production); other pages show the full sidebar
watch(() => route.path, (p) => { collapsed.value = p.startsWith('/fleeta'); }, { immediate: true });
const open = reactive({ Dashboard: false });

// Sidebar menu — same structure as production. Items without their own screen open a placeholder page (/m/<slug>).
const I = (label, icon, extra = {}) => ({ label, icon: 'pi ' + icon, ...extra });
const menu = [
  I('Dashboard', 'pi-chart-line', { to: '/transport-dashboard' }),
  I('Fleet Management', 'pi-car', { children: [
    I('Tyre Management', 'pi-circle'),
    I('Maintenance', 'pi-cog', { children: [I('Preventive Maintenance', 'pi-history'), I('Service Reminder', 'pi-clock'), I('Job Card', 'pi-wrench'), I('Work Completion', 'pi-check-square'), I('Inspection', 'pi-list')] }),
    I('Accident & Incident', 'pi-exclamation-triangle', { children: [I('Breakdown Management', 'pi-exclamation-triangle'), I('Roadside Assistance', 'pi-map-marker'), I('Accident Management', 'pi-info-circle'), I('Warranty Claim', 'pi-check-circle')] }),
    I('Fuel Management', 'pi-percentage', { children: [I('Fuel Slip Entry', 'pi-file')] }),
    I('Fuel Reconciliation', 'pi-percentage', { to: '/fuel-dashboard' }),
    I('Reports', 'pi-file'),
  ] }),
  I('HRMS', 'pi-list', { children: [
    I('Documents & Policies', 'pi-upload'), I('Upload Payslips', 'pi-money-bill'), I('Post Announcements', 'pi-megaphone'), I('Manage Attendance', 'pi-circle'),
    I('Upload Leave History', 'pi-circle'), I('Upload Leave Balance', 'pi-circle'), I('Disciplinary Cases', 'pi-bars'), I('Manage Users', 'pi-users'),
    I('HR Queries', 'pi-search'), I('Reports', 'pi-file'),
  ] }),
  I('Transport', 'pi-truck', { children: [
    I('Trip Profitability', 'pi-circle'), I('Order Booking', 'pi-copy'), I('Load Planner', 'pi-circle'), I('Trips', 'pi-circle'), I('Consignment', 'pi-box'),
    I('Enroute Expense Reconciliation', 'pi-wallet'), I('Manifest', 'pi-copy'), I('Gatepass', 'pi-sign-in'), I('POD Verification', 'pi-file-check'),
    I('Journey Log', 'pi-map'), I('Reports', 'pi-file'),
  ] }),
  I('Warehouse', 'pi-building', { children: [
    I('Inward', 'pi-download'), I('Outward', 'pi-upload'), I('Pick', 'pi-shopping-cart'), I('Release', 'pi-sign-out'), I('Adjustment', 'pi-sliders-h'),
    I('Cycle Count', 'pi-sync'), I('Inventory', 'pi-sitemap'), I('Reports', 'pi-file'),
  ] }),
  I('Master Data', 'pi-database', { children: [
    I('General Master', 'pi-folder-open', { children: [I('Organization', 'pi-home', { to: '/companies' }), I('Product', 'pi-inbox'), I('Service Center', 'pi-circle')] }),
    I('Finance Master', 'pi-wallet', { children: [I('Rating Master', 'pi-star'), I('Costing Master', 'pi-calculator')] }),
    I('Customer Profiles', 'pi-id-card'),
    I('Fleet Master', 'pi-car', { children: [
      I('Tire Master', 'pi-circle'), I('Service Schedule', 'pi-calendar'), I('Fuel Card Management', 'pi-circle'), I('Batteries', 'pi-bolt'),
      I('Landmark Master', 'pi-map-marker'), I('Geofence Master', 'pi-map'), I('Fuel Station Master', 'pi-map-marker'), I('Fuel Card Master', 'pi-credit-card'),
      I('Fuel Card Provider', 'pi-building'), I('Fuel Card Topup', 'pi-wallet'), I('Maintenance Settings', 'pi-cog')] }),
    I('Transport Master', 'pi-truck', { children: [
      I('Vehicle Types', 'pi-tag'), I('Trailer Master', 'pi-truck'), I('Route Master', 'pi-directions'), I('Vehicle Trailer Mapping', 'pi-link'),
      I('Vehicles', 'pi-truck'), I('Drivers', 'pi-users')] }),
    I('Warehouse Master', 'pi-building', { children: [I('Warehouse Master', 'pi-building'), I('Warehouse Location', 'pi-map-marker'), I('WMS Area', 'pi-map-marker')] }),
  ] }),
  I('Finance', 'pi-circle', { children: [I('Rating', 'pi-percentage'), I('Costing', 'pi-money-bill'), I('Reports', 'pi-file')] }),
  I('My Portal', 'pi-user', { children: [
    I('Documents and Policies', 'pi-folder'), I('My Payslips', 'pi-money-bill'), I('View Disciplinary Cases', 'pi-circle'), I('View Announcements', 'pi-megaphone'), I('Reports', 'pi-file')] }),
  I('Management Overview', 'pi-eye', { children: [I('Fleet Overview', 'pi-truck', { to: '/fms-dashboard' }), I('Reports', 'pi-file')] }),
];
const slug = (x) => x.toLowerCase().replace(/&/g, 'and').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
function linkOf(item, top, mid) {
  if (item.to) return item.to;
  return { path: '/m/' + [top, mid, item].filter(Boolean).map(x => slug(x.label)).join('--'), query: { t: item.label, p: [top.label, mid?.label].filter(Boolean).join(' / ') } };
}
const DASH_PATHS = ['/transport-dashboard', '/hrms-dashboard', '/fleet-operations', '/fleeta/dashboard', '/device-onboarding', '/compliance-dashboard', '/fms-dashboard', '/tms-dashboard', '/wms-dashboard', '/fuel-dashboard', '/dashcam'];
// Keep the clicked item's groups open after navigation.
watch(() => route.fullPath, () => {
  const parts = String(route.query.p || '').split(' / ').filter(Boolean);
  if (route.path.startsWith('/m/') && parts.length) { open[parts[0]] = true; if (parts[1]) open[parts[0] + '/' + parts[1]] = true; }
}, { immediate: true });
function isMenuActive(m) {
  if (m.label === 'Dashboard') return DASH_PATHS.includes(route.path);
  return route.path.startsWith('/m/' + slug(m.label) + '--');
}

const tabs = [
  { label: 'Transport Dashboard', icon: 'pi pi-truck', to: '/transport-dashboard' },
  { label: 'Dashboard', icon: 'pi pi-home', to: '/hrms-dashboard' },
  { label: 'Fleet Command dashboard', icon: 'pi pi-desktop', to: '/fleet-operations' },
  { label: 'Dashcam', icon: 'pi pi-video', to: '/dashcam' },
  { label: 'Device Dashboard', icon: 'pi pi-chart-bar', to: '/fleeta/dashboard', also: ['/device-onboarding'] },
  { label: 'Compliance Dashboard', icon: 'pi pi-file-check', to: '/compliance-dashboard' },
  { label: 'FMS Dashboard', icon: 'pi pi-circle', to: '/fms-dashboard' },
  { label: 'TMS Dashboard', icon: 'pi pi-circle', to: '/tms-dashboard' },
  { label: 'Dashboard', icon: 'pi pi-th-large', to: '/wms-dashboard' },
  { label: 'Fuel Dashboard', icon: 'pi pi-chart-line', to: '/fuel-dashboard' },
  { label: 'Device Capture', icon: 'pi pi-wifi', to: '/device-capture' },
];

// Tab strip: arrows scroll it, mouse-drag on empty space scrolls it, and tabs can be dragged to reorder (saved in this browser).
const TAB_KEY = 'hauloop_tab_order';
const tabOrder = ref((() => { try { return JSON.parse(localStorage.getItem(TAB_KEY) || '[]'); } catch { return []; } })());
const orderedTabs = computed(() => {
  const pos = (t) => { const i = tabOrder.value.indexOf(t.to); return i < 0 ? 999 + tabs.indexOf(t) : i; };
  return [...tabs].sort((a, b) => pos(a) - pos(b));
});
const strip = ref(null); const canLeft = ref(false); const canRight = ref(false);
const dragIdx = ref(null); const dropAt = ref(null);
const dragScroll = reactive({ active: false, x: 0, left: 0, moved: false });
function updateArrows() {
  const el = strip.value; if (!el) return;
  canLeft.value = el.scrollLeft > 2; canRight.value = el.scrollLeft + el.clientWidth < el.scrollWidth - 2;
}
function scrollTabs(dir) { strip.value?.scrollBy({ left: dir * Math.max(240, (strip.value?.clientWidth || 600) * 0.6), behavior: 'smooth' }); }
function onWheel(e) { strip.value && (strip.value.scrollLeft += (Math.abs(e.deltaY) > Math.abs(e.deltaX) ? e.deltaY : e.deltaX)); }
function startDragScroll(e) {
  if (e.button !== 0 || e.target.closest('.tab')) return;
  Object.assign(dragScroll, { active: true, x: e.clientX, left: strip.value.scrollLeft, moved: false });
  const move = (ev) => { const dx = ev.clientX - dragScroll.x; if (Math.abs(dx) > 3) dragScroll.moved = true; strip.value.scrollLeft = dragScroll.left - dx; };
  const up = () => { dragScroll.active = false; setTimeout(() => (dragScroll.moved = false), 0); window.removeEventListener('mousemove', move); window.removeEventListener('mouseup', up); };
  window.addEventListener('mousemove', move); window.addEventListener('mouseup', up);
}
function onTabClick(e) { if (dragScroll.moved) e.preventDefault(); }
function onDragStart(i, e) { dragIdx.value = i; e.dataTransfer.effectAllowed = 'move'; e.dataTransfer.setData('text/plain', String(i)); }
function onDrop(i) {
  if (dragIdx.value === null || dragIdx.value === i) return;
  const list = orderedTabs.value.map(t => t.to);
  const [m] = list.splice(dragIdx.value, 1); list.splice(i, 0, m);
  tabOrder.value = list; try { localStorage.setItem(TAB_KEY, JSON.stringify(list)); } catch { /* ignore */ }
  dragIdx.value = dropAt.value = null;
}
function scrollActiveIntoView() {
  nextTick(() => { strip.value?.querySelector('.tab.active')?.scrollIntoView({ block: 'nearest', inline: 'nearest' }); updateArrows(); });
}
let tabRo = null;
onMounted(() => { scrollActiveIntoView(); tabRo = new ResizeObserver(updateArrows); strip.value && tabRo.observe(strip.value); });
onUnmounted(() => tabRo?.disconnect());
watch(() => route.path, scrollActiveIntoView);

function isActive(t) {
  return route.path === t.to || (t.also || []).includes(route.path);
}
function toggle(m) {
  if (m.to) return;
  if (collapsed.value) collapsed.value = false;
  open[m.label] = !open[m.label];
}
</script>

<style scoped>
.app-shell { display: flex; height: 100vh; width: 100vw; overflow: hidden; background: #f1f3f6; font-family: 'Inter', system-ui, sans-serif; }

/* Sidebar */
.sb { width: 232px; background: #16181d; color: #e5e7eb; display: flex; flex-direction: column; flex-shrink: 0; transition: width .2s; }
.sb.collapsed { width: 60px; }
.sb-logo { height: 56px; display: flex; align-items: center; padding: 0 14px; border-bottom: 1px solid #23262d; background: #fff; }
.sb-logo-box { display: flex; align-items: center; gap: 8px; }
.sb-logo-img { height: 34px; width: auto; }
.sb-logo-sm { height: 18px; width: auto; }
.sb-nav { flex: 1; overflow-y: auto; padding: 10px 8px; }
.sb-item { width: 100%; display: flex; align-items: center; gap: 12px; padding: 11px 12px; border: none; background: transparent; color: #e5e7eb;
  font-size: 13px; font-weight: 600; border-radius: 8px; cursor: pointer; text-align: left; }
.sb-item:hover { background: #23262d; }
.sb-item.active { color: #ef4444; }
.sb-item i:first-child { font-size: 15px; width: 18px; }
.sb-label { flex: 1; }
.sb-chev { font-size: 11px; color: #9ca3af; }
.sb-group { border-bottom: 1px solid #1f2228; }
a.sb-item { text-decoration: none; }
.sb-tree { position: relative; margin: 0 0 6px 20px; padding-left: 10px; border-left: 1px solid #2c3038; display: flex; flex-direction: column; }
.sb-tree2 { margin: 0 0 4px 12px; }
.sb-node { position: relative; }
.sb-subitem { position: relative; width: 100%; display: flex; align-items: center; gap: 10px; color: #b6bcc8; font-size: 12.5px; padding: 7px 8px; text-decoration: none;
  border: none; background: transparent; border-radius: 6px; cursor: pointer; text-align: left; line-height: 1.25; }
.sb-subitem::before { content: ''; position: absolute; left: -12px; top: 50%; width: 3px; height: 3px; border-radius: 50%; background: #4b5160; }
.sb-subitem:hover { background: #1f2228; color: #fff; }
.sb-subitem.on { color: #fff; }
.sb-subitem.router-link-active { color: #fff; font-weight: 600; background: #1f2228; }
.sb-sub-ic { font-size: 12px; width: 14px; color: #8b93a3; flex-shrink: 0; }
.sb-subitem.router-link-active .sb-sub-ic { color: #fff; }
.sb-user-wrap { position: relative; }
.sb-user.open { background: #1f2228; }
.um { position: absolute; left: 10px; bottom: calc(100% + 6px); width: 232px; background: #fff; border-radius: 14px; box-shadow: 0 10px 30px rgba(0,0,0,.25); padding: 10px; z-index: 3000; color: #334155; }
.um.um-collapsed { left: 64px; bottom: 6px; }
.um-head { display: flex; align-items: center; gap: 10px; background: #f8fafc; border-radius: 10px; padding: 10px; margin-bottom: 6px; }
.um-avatar { width: 38px; height: 38px; border-radius: 50%; background: #ea580c; color: #fff; display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 15px; flex-shrink: 0; }
.um-name { font-size: 13.5px; font-weight: 700; color: #0f172a; }
.um-mail { font-size: 11.5px; color: #64748b; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 150px; }
.um-item { width: 100%; display: flex; align-items: center; gap: 10px; padding: 9px 8px; border: none; background: transparent; border-radius: 8px; font-size: 13px; color: #334155; cursor: pointer; text-align: left; }
.um-item:hover { background: #f1f5f9; }
.um-item i { font-size: 14px; color: #64748b; }
.um-chev { font-size: 11px !important; }
.um-count { background: #ef4444; color: #fff; font-size: 10px; border-radius: 999px; padding: 0 6px; }
.tb-bell-btn { position: relative; border: 0; background: transparent; cursor: pointer; padding: 4px; display: inline-flex; }
.tb-bell-badge { position: absolute; top: -4px; right: -6px; min-width: 16px; height: 16px; padding: 0 4px; border-radius: 8px; background: #dc2626; color: #fff; font-size: 10px; font-weight: 700; line-height: 16px; text-align: center; }
.um-notifs { max-height: 220px; overflow-y: auto; border: 1px solid #f1f5f9; border-radius: 8px; margin: 2px 0 4px; }
.um-n { padding: 7px 9px; border-bottom: 1px solid #f1f5f9; }
.um-n-t { font-size: 11.5px; font-weight: 600; color: #1e293b; }
.um-n-s { font-size: 10.5px; color: #94a3b8; }
.um-empty { font-size: 11.5px; color: #94a3b8; padding: 10px; text-align: center; }
.um-all { display: block; font-size: 11.5px; color: #dc2626; font-weight: 600; padding: 7px 9px; text-decoration: none; }
.um-sep { height: 1px; background: #e5e7eb; margin: 6px 4px; }
.um-logout, .um-logout i { color: #dc2626 !important; }
.sb-user { display: flex; align-items: center; gap: 10px; padding: 12px 14px; border-top: 1px solid #23262d; cursor: pointer; }
.sb-user:hover { background: #1f2228; }
.sb-cog { margin-left: auto; color: #9ca3af; font-size: 13px; }
.sb-avatar { position: relative; width: 30px; height: 30px; border-radius: 50%; background: #ea580c; color: #fff; display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 13px; }
.sb-badge { position: absolute; top: -4px; right: -4px; background: #ef4444; color: #fff; font-size: 9px; border-radius: 999px; padding: 0 4px; }
.sb-uname { font-size: 13px; color: #e5e7eb; }

/* Main */
.main { flex: 1; min-width: 0; display: flex; flex-direction: column; }
.topbar { height: 48px; background: #fff; display: flex; align-items: center; justify-content: space-between; padding: 0 16px; border-bottom: 1px solid #e5e7eb; flex-shrink: 0; }
.tb-left { display: flex; align-items: center; gap: 10px; color: #475569; font-size: 13px; }
.tb-burger { border: none; background: transparent; cursor: pointer; font-size: 16px; color: #334155; }
.tb-home { font-size: 13px; color: #64748b; }
.tb-sep { font-size: 11px; color: #94a3b8; }
.tb-crumb { color: #334155; }
.tb-right { display: flex; align-items: center; gap: 14px; }
.tb-search { display: flex; align-items: center; gap: 8px; background: #f1f5f9; border-radius: 8px; padding: 6px 10px; width: 220px; color: #94a3b8; }
.tb-search input { border: none; background: transparent; outline: none; font-size: 12.5px; width: 100%; }
.tb-bell { color: #64748b; }

.tabs { height: 38px; background: #fff; border-bottom: 1px solid #e5e7eb; display: flex; align-items: stretch; flex-shrink: 0; }
.tab-strip { flex: 1; min-width: 0; display: flex; align-items: stretch; overflow-x: auto; scrollbar-width: none; cursor: grab; user-select: none; }
.tab-strip::-webkit-scrollbar { display: none; }
.tab-strip.grabbing { cursor: grabbing; }
.tab-nav { border: none; background: #f1f5f9; color: #475569; padding: 0 10px; cursor: pointer; flex-shrink: 0; }
.tab-nav:hover:not(:disabled) { background: #e2e8f0; color: #0f172a; }
.tab-nav:disabled { color: #cbd5e1; cursor: default; }
.tab.drop-before { box-shadow: inset 3px 0 0 #3b82f6; }
.tab { display: flex; align-items: center; gap: 6px; padding: 0 16px; font-size: 12.5px; color: #475569; text-decoration: none; white-space: nowrap; border-right: 1px solid #f1f5f9; border-bottom: 2px solid transparent; }
.tab i { font-size: 12px; }
.tab.active { color: #1e293b; background: #f8fafc; border-bottom-color: #3b82f6; font-weight: 600; }

.layout-content-wrapper { flex: 1; min-height: 0; overflow: hidden; }
.layout-content { height: 100%; overflow: auto; }
</style>
