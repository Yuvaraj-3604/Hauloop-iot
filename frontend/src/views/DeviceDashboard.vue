<template>
    <div class="shell" :class="{ 'chat-open': chatOpen, 'light': themeMode==='light' }" @click="cmdDropdownId=null; showHealthPanel=false; showBulkUploadMenu=false">

        <!-- Mobile backdrop to close rail -->
        <div v-if="showMobileRail" class="mobile-rail-backdrop" @click="showMobileRail = false"></div>

        <!-- LEFT RAIL — Device Filters -->
        <aside class="left-rail" :class="{ 'mobile-open': showMobileRail }">
            <div class="rail-section" style="flex:1;min-height:0;overflow-y:auto;border-bottom:none;padding:12px 0">
                <!-- IMEI search -->
                <div style="padding:0 14px 10px">
                    <div class="rail-search-wrap">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
                        <input ref="deviceSearchRef" v-model="deviceSearch" class="rail-search" placeholder="Search IMEI or vehicle…" />
                        <button v-if="deviceSearch" class="rail-search-clear" @click="deviceSearch=''">✕</button>
                    </div>
                </div>

                <!-- Device type filter -->
                <div class="rail-label" style="padding:0 16px">Device Type</div>
                <div class="type-chip-wrap">
                    <button class="type-chip" :class="{ active: deviceTypeFilter === 'all' }" @click="deviceTypeFilter='all'">All</button>
                    <button
                        v-for="t in deviceTypes"
                        :key="t.key"
                        class="type-chip"
                        :class="{ active: deviceTypeFilter === t.key }"
                        @click="deviceTypeFilter = deviceTypeFilter === t.key ? 'all' : t.key"
                    >
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="11" height="11" v-html="t.icon"></svg>
                        {{ t.label }}
                    </button>
                </div>

                <!-- Vehicle Type filter -->
                <div class="rail-label" style="padding:0 16px;margin-top:20px">Vehicle Type</div>
                <div class="type-chip-wrap">
                    <button class="type-chip" :class="{ active: vehicleTypeFilter === null }" @click="vehicleTypeFilter=null">All</button>
                    <button
                        v-for="vt in vehicleTypeOptions"
                        :key="vt.key"
                        class="type-chip"
                        :class="{ active: vehicleTypeFilter === vt.key }"
                        @click="vehicleTypeFilter = vehicleTypeFilter === vt.key ? null : vt.key"
                    >
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="11" height="11" v-html="vt.icon"></svg>
                        {{ vt.label }}
                        <span class="type-chip-count">{{ vt.count }}</span>
                    </button>
                </div>

                <!-- Recent Alerts -->
                <div style="padding:0 14px;margin-top:20px;display:flex;align-items:center;justify-content:space-between">
                    <div class="rail-label" style="padding:0;margin:0">
                        Recent Alerts
                        <span v-if="recentAlerts.length" class="ra-count">{{ recentAlerts.length }}</span>
                    </div>
                    <button class="ra-refresh" @click="loadDashboard" title="Refresh alerts">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
                    </button>
                </div>
                <div v-if="!recentAlerts.length" class="ra-empty">
                    <svg viewBox="0 0 64 64" fill="none" width="48" height="48" style="opacity:.18">
                        <circle cx="32" cy="32" r="28" stroke="currentColor" stroke-width="2"/>
                        <path d="M32 14a14 14 0 0 0-14 14c0 9-4 12-4 12h36s-4-3-4-12a14 14 0 0 0-14-14z" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/>
                        <path d="M28 46a4 4 0 0 0 8 0" stroke="currentColor" stroke-width="1.8"/>
                        <circle cx="46" cy="18" r="7" fill="#10b981" opacity=".9"/>
                        <path d="M43 18l2 2 4-4" stroke="#fff" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
                    </svg>
                    <div class="ra-empty-title">All clear</div>
                    <div class="ra-empty-sub">No offline, faulty or warning events in the last 24 hours</div>
                </div>
                <div v-for="a in recentAlerts" :key="a.id" class="ra-item" :style="{ '--ra-c': a.color }">
                    <div class="ra-icon-wrap" :style="{ background: a.color + '18', border: '1px solid ' + a.color + '40' }">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="11" height="11" :style="{ color: a.color }">
                            <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>
                        </svg>
                    </div>
                    <div style="flex:1;min-width:0">
                        <div class="ra-title">{{ a.title }}</div>
                        <div class="ra-meta">{{ a.meta }}</div>
                    </div>
                </div>

                <!-- Clear filters -->
                <div v-if="hasActiveFilters" style="padding:12px 14px 0">
                    <button class="clear-filters-btn" @click="clearDeviceFilters">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="11" height="11"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                        Clear filters
                    </button>
                </div>
            </div>

            <!-- Rail footer: health + theme -->
            <div class="rail-footer">
                <!-- System health pill -->
                <div class="rail-health-wrap" style="position:relative">
                    <button
                        class="rail-health-btn"
                        :class="{ 'rail-health-btn--warn': !systemHealthOk && healthChecks.length > 0 }"
                        @click.stop="toggleHealthPanel"
                        title="System health"
                    >
                        <div class="status-pill-dot" :class="{ 'status-pill-dot--warn': !systemHealthOk && healthChecks.length > 0 }"></div>
                        {{ systemHealthLabel }}
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="9" height="9" style="opacity:.5;margin-left:auto"><polyline points="6 9 12 15 18 9"/></svg>
                    </button>
                    <Transition name="hp">
                    <div v-if="showHealthPanel" class="health-panel health-panel--rail" @click.stop>
                        <div class="hp-header">
                            <div class="hp-title">System Health</div>
                            <button class="hp-refresh" @click="checkSystemHealth" :disabled="healthChecking" title="Re-check">
                                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12"
                                    :style="healthChecking ? 'animation:spin .8s linear infinite' : ''">
                                    <polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/>
                                </svg>
                            </button>
                        </div>
                        <div v-if="healthChecking && !healthChecks.length" class="hp-checking">
                            <div class="dp-spin" style="width:14px;height:14px;border-width:2px"></div>
                            Checking services…
                        </div>
                        <div v-else class="hp-checks">
                            <div v-for="c in healthChecks" :key="c.label" class="hp-row">
                                <div class="hp-dot" :class="c.ok ? 'ok' : 'fail'"></div>
                                <div class="hp-svc">{{ c.label }}</div>
                                <div class="hp-note">{{ c.note ?? '' }}</div>
                                <div class="hp-lat" :class="c.ok ? 'ok' : 'fail'">
                                    {{ c.ok && c.latencyMs != null ? c.latencyMs + 'ms' : c.ok ? '—' : 'Error' }}
                                </div>
                            </div>
                        </div>
                        <div class="hp-footer">Last checked: {{ healthChecks.length ? new Date().toLocaleTimeString('en-IN',{hour:'2-digit',minute:'2-digit'}) : '—' }}</div>
                    </div>
                    </Transition>
                </div>
                <!-- Theme toggle -->
                <button class="rail-theme-btn" @click="toggleTheme" :title="themeMode==='dark' ? 'Switch to Light mode' : 'Switch to Dark mode'">
                    <svg v-if="themeMode==='dark'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14">
                        <circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/>
                    </svg>
                    <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14">
                        <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>
                    </svg>
                    {{ themeMode === 'dark' ? 'Light Mode' : 'Dark Mode' }}
                </button>
            </div>
        </aside>

        <!-- CENTRE PANEL -->
        <main class="centre">
            <!-- Alert Ribbon -->
            <div v-if="showRibbon && ribbonAlert" class="alert-ribbon">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>
                <div class="alert-ribbon-text">
                    <b>{{ ribbonAlert.title }}</b> · {{ ribbonAlert.meta }}
                </div>
                <button class="ribbon-dismiss" @click="showRibbon = false">Dismiss</button>
            </div>

            <!-- Hero KPI Banner -->
            <div class="hero-banner" :class="{ collapsed: heroBannerCollapsed }">
                <div class="hero-card total" :class="{ 'hero-card--active': deviceStatusFilter==='all' }" @click="deviceStatusFilter='all'" title="Show all devices">
                    <div class="hero-card-icon">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 7V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v2"/></svg>
                    </div>
                    <div class="hero-val">{{ heroSummary.total }}</div>
                    <div class="hero-lbl">Total Devices</div>
                    <div v-if="deviceStatusFilter==='all'" class="hero-active-bar"></div>
                </div>
                <div class="hero-card online" :class="{ 'hero-card--active': deviceStatusFilter==='online' }" @click="deviceStatusFilter = deviceStatusFilter==='online' ? 'all' : 'online'" title="Filter: Online">
                    <div class="hero-card-icon">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M5 12.55a11 11 0 0 1 14.08 0"/><path d="M1.42 9a16 16 0 0 1 21.16 0"/><path d="M8.53 16.11a6 6 0 0 1 6.95 0"/><line x1="12" y1="20" x2="12.01" y2="20"/></svg>
                    </div>
                    <div class="hero-val">{{ heroSummary.online }}</div>
                    <div class="hero-lbl">Online Now</div>
                    <div v-if="heroSummary.total" class="hero-trend up">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="18 15 12 9 6 15"/></svg>
                        {{ heroSummary.uptimePct }}% uptime
                    </div>
                    <div v-if="deviceStatusFilter==='online'" class="hero-active-bar"></div>
                </div>
                <div class="hero-card warning" :class="{ 'hero-card--active': deviceStatusFilter==='warning' }" @click="deviceStatusFilter = deviceStatusFilter==='warning' ? 'all' : 'warning'" title="Filter: Warnings">
                    <div class="hero-card-icon">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>
                    </div>
                    <div class="hero-val">{{ heroSummary.warning }}</div>
                    <div class="hero-lbl">Warnings</div>
                    <div v-if="deviceStatusFilter==='warning'" class="hero-active-bar"></div>
                </div>
                <div class="hero-card offline" :class="{ 'hero-card--active': deviceStatusFilter==='offline' }" @click="deviceStatusFilter = deviceStatusFilter==='offline' ? 'all' : 'offline'" title="Filter: Offline">
                    <div class="hero-card-icon">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="1" y1="1" x2="23" y2="23"/><path d="M16.72 11.06A10.94 10.94 0 0 1 19 12.55"/><path d="M5 12.55a10.94 10.94 0 0 1 5.17-2.39"/><path d="M10.71 5.05A16 16 0 0 1 22.56 9"/><path d="M1.42 9a15.91 15.91 0 0 1 4.7-2.88"/><path d="M8.53 16.11a6 6 0 0 1 6.95 0"/><line x1="12" y1="20" x2="12.01" y2="20"/></svg>
                    </div>
                    <div class="hero-val">{{ heroSummary.offline }}</div>
                    <div class="hero-lbl">Offline</div>
                    <div v-if="deviceStatusFilter==='offline'" class="hero-active-bar"></div>
                </div>
                <div class="hero-card faulty" :class="{ 'hero-card--active': deviceStatusFilter==='faulty' }" @click="deviceStatusFilter = deviceStatusFilter==='faulty' ? 'all' : 'faulty'" title="Filter: Faulty">
                    <div class="hero-card-icon">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
                    </div>
                    <div class="hero-val">{{ heroSummary.faulty }}</div>
                    <div class="hero-lbl">Faulty</div>
                    <div v-if="heroSummary.faulty" class="hero-trend down">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="6 9 12 15 18 9"/></svg>
                        Needs action
                    </div>
                    <div v-if="deviceStatusFilter==='faulty'" class="hero-active-bar"></div>
                </div>

                <!-- Fleet Health Score ring -->
                <div class="hero-card hs-card" title="Fleet Health Score">
                    <div class="hs-ring-wrap">
                        <svg viewBox="0 0 60 60" width="58" height="58" style="display:block">
                            <circle cx="30" cy="30" r="24" fill="none" stroke="rgba(255,255,255,.07)" stroke-width="4.5"/>
                            <circle cx="30" cy="30" r="24" fill="none"
                                :stroke="heroSummary.healthScore>=80?'#10b981':heroSummary.healthScore>=50?'#f59e0b':'#ef4444'"
                                stroke-width="4.5" stroke-linecap="round"
                                :style="{
                                    strokeDasharray: hsCircumference,
                                    strokeDashoffset: hsCircumference*(1-heroSummary.healthScore/100),
                                    transform:'rotate(-90deg)', transformOrigin:'50% 50%',
                                    transition:'stroke-dashoffset 1.4s cubic-bezier(.22,.68,0,1.1),stroke .4s'
                                }"
                            />
                        </svg>
                        <div class="hs-pct" :style="{ color: heroSummary.healthScore>=80?'#10b981':heroSummary.healthScore>=50?'#f59e0b':'#ef4444' }">
                            {{ heroSummary.healthScore }}%
                        </div>
                    </div>
                    <div class="hero-lbl" style="margin-top:6px">Fleet Health</div>
                    <div class="hero-trend" :class="heroSummary.healthScore>=80?'up':'down'">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="9" height="9">
                            <polyline v-if="heroSummary.healthScore>=80" points="18 15 12 9 6 15"/>
                            <polyline v-else points="6 9 12 15 18 9"/>
                        </svg>
                        {{ heroSummary.healthScore>=80?'Healthy':heroSummary.healthScore>=50?'Fair':'Critical' }}
                    </div>
                </div>
            </div>

            <!-- Centre Tabs -->
            <div class="centre-tabs">
                <!-- Mobile filter toggle -->
                <button class="c-tab mobile-rail-toggle" @click.stop="showMobileRail = !showMobileRail" :class="{ active: showMobileRail }" title="Filters">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><line x1="4" y1="6" x2="20" y2="6"/><line x1="8" y1="12" x2="16" y2="12"/><line x1="11" y1="18" x2="13" y2="18"/></svg>
                    Filters
                </button>
                <button class="c-tab" :class="{active:centreView==='all-devices'}" @click="switchToAllDevices">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 7V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v2"/></svg>
                    All Devices
                    <span v-if="hasActiveFilters" class="c-tab-count">{{ filteredDevices.length }}</span>
                </button>
                <button class="c-tab" :class="{active:centreView==='devices'}" @click="switchToByVehicle">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><rect x="1" y="3" width="15" height="13" rx="2"/><path d="M16 8h4l3 3v5h-7V8z"/><circle cx="5.5" cy="18.5" r="2.5"/><circle cx="18.5" cy="18.5" r="2.5"/></svg>
                    By Vehicle
                </button>
                <button class="c-tab" :class="{active:centreView==='certificates'}" @click="switchToCertificates">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
                    AWS IoT
                </button>
                <div class="c-tab-right">
                    <div class="c-tab-view-toggle" v-if="centreView==='all-devices'">
                        <button :class="['c-tab-vbtn', deviceViewMode==='grid' ? 'active' : '']" @click="deviceViewMode='grid'" title="Grid view">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/></svg>
                        </button>
                        <button :class="['c-tab-vbtn', deviceViewMode==='list' ? 'active' : '']" @click="deviceViewMode='list'" title="List view">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12"><line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/><line x1="8" y1="18" x2="21" y2="18"/><line x1="3" y1="6" x2="3.01" y2="6"/><line x1="3" y1="12" x2="3.01" y2="12"/><line x1="3" y1="18" x2="3.01" y2="18"/></svg>
                        </button>
                    </div>
                    <!-- Bulk select toggle (All Devices only) -->
                    <button
                        v-if="centreView==='all-devices'"
                        class="bulk-sel-btn"
                        :class="{ active: bulkMode }"
                        @click="toggleBulkMode"
                        title="Multi-select for bulk operations"
                    >
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12"><rect x="3" y="5" width="4" height="4" rx="1"/><rect x="3" y="11" width="4" height="4" rx="1"/><rect x="3" y="17" width="4" height="4" rx="1"/><line x1="10" y1="7" x2="21" y2="7"/><line x1="10" y1="13" x2="21" y2="13"/><line x1="10" y1="19" x2="21" y2="19"/></svg>
                        {{ bulkMode ? 'Cancel Select' : 'Select' }}
                    </button>

                    <!-- Bulk Upload dropdown -->
                    <div class="bu-wrap" style="position:relative">
                        <button class="bulk-sel-btn bu-trigger" @click.stop="showBulkUploadMenu=!showBulkUploadMenu" title="Bulk upload options">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
                            Bulk Upload
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="10" height="10" style="margin-left:2px;opacity:.6"><polyline points="6 9 12 15 18 9"/></svg>
                        </button>
                        <Transition name="bu-dd">
                        <div v-if="showBulkUploadMenu" class="bu-dropdown" @click.stop>
                            <button class="bu-item" @click="downloadCsvTemplate(); showBulkUploadMenu=false">
                                <div class="bu-item-icon bu-item-icon--blue">
                                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
                                </div>
                                <div class="bu-item-text">
                                    <div class="bu-item-label">Download Template</div>
                                    <div class="bu-item-desc">Get the Excel (.xlsx) template</div>
                                </div>
                            </button>
                            <div class="bu-divider"></div>
                            <button class="bu-item" @click="bulkImportModal=true; xlsxFile=null; xlsxFileError=''; bulkImportDone=false; showBulkUploadMenu=false">
                                <div class="bu-item-icon bu-item-icon--green">
                                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
                                </div>
                                <div class="bu-item-text">
                                    <div class="bu-item-label">Bulk Import</div>
                                    <div class="bu-item-desc">Upload Excel (.xlsx) to register devices</div>
                                </div>
                            </button>
                            <div class="bu-divider"></div>
                            <button class="bu-item" @click="showImportHistoryModal=true; loadImportHistory(); showBulkUploadMenu=false">
                                <div class="bu-item-icon bu-item-icon--amber">
                                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
                                </div>
                                <div class="bu-item-text">
                                    <div class="bu-item-label">Import History</div>
                                    <div class="bu-item-desc">{{ csvImportHistory.length ? csvImportHistory.length + ' past upload' + (csvImportHistory.length !== 1 ? 's' : '') : 'No uploads yet' }}</div>
                                </div>
                            </button>
                        </div>
                        </Transition>
                    </div>

                    <button class="c-tab-add" @click.stop="goToAddDevice">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="13" height="13"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
                        Add Device
                    </button>
                </div>
            </div>

            <!-- ── Bulk Action Bar (slides in when devices are selected) ── -->
            <Transition name="bulk-bar">
            <div v-if="bulkMode && selectedCount > 0" class="bulk-bar">
                <div class="bulk-bar-left">
                    <label class="bulk-sel-all" @click.prevent="toggleSelectAll">
                        <div class="bchk" :class="{ checked: allSelected, partial: selectedCount > 0 && !allSelected }">
                            <svg v-if="allSelected" viewBox="0 0 12 12" fill="none" stroke="#fff" stroke-width="2" width="9" height="9"><polyline points="1.5 6 4.5 9 10.5 3"/></svg>
                            <div v-else-if="selectedCount > 0" class="bchk-dash"></div>
                        </div>
                    </label>
                    <span class="bulk-count">{{ selectedCount }} device{{ selectedCount !== 1 ? 's' : '' }} selected</span>
                </div>
                <div class="bulk-bar-actions">
                    <button class="bulk-action-btn" @click="openBulkCmd">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
                        Send Command
                    </button>
                    <button class="bulk-action-btn" @click="openBulkTemplate">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
                        Apply Template
                    </button>
                    <button class="bulk-action-btn" @click="openBulkLifecycle">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
                        Lifecycle State
                    </button>
                    <button class="bulk-action-btn bulk-action-btn--ghost" @click="toggleBulkMode">Cancel</button>
                </div>
            </div>
            </Transition>

            <!-- Active filter tags -->
            <div v-if="hasActiveFilters" class="filter-tags-row">
                <span v-if="deviceStatusFilter!=='all'" class="ftag">
                    Status: <b>{{ deviceStatusFilter }}</b>
                    <span class="ftag-x" @click="deviceStatusFilter='all'">×</span>
                </span>
                <span v-if="deviceTypeFilter!=='all'" class="ftag">
                    Type: <b>{{ deviceTypes.find(t=>t.key===deviceTypeFilter)?.label ?? deviceTypeFilter }}</b>
                    <span class="ftag-x" @click="deviceTypeFilter='all'">×</span>
                </span>
                <span v-if="deviceVehicleFilter" class="ftag">
                    Vehicle: <b>{{ vehicles.find(v=>v.id===deviceVehicleFilter)?.reg ?? deviceVehicleFilter }}</b>
                    <span class="ftag-x" @click="deviceVehicleFilter=null">×</span>
                </span>
                <span v-if="deviceSearch" class="ftag">
                    Search: <b>"{{ deviceSearch }}"</b>
                    <span class="ftag-x" @click="deviceSearch=''">×</span>
                </span>
                <button class="ftag-clear" @click="clearDeviceFilters">Clear all</button>
            </div>

            <!-- By Vehicle Accordion -->
            <div v-if="centreView==='devices'" class="devices-area" @scroll="onCentreScroll">
                <div v-if="allDevicesLoading" style="padding:40px;text-align:center;color:var(--text-3);font-size:13px">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16" style="animation:spin 1s linear infinite;margin-right:8px;vertical-align:middle"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
                    Loading devices…
                </div>
                <div v-else-if="!vehicleGroups.length" class="empty-state-panel">
                    <template v-if="hasActiveFilters">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="48" height="48" style="opacity:.4;margin-bottom:12px"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
                        <div class="esp-title">No matching vehicles</div>
                        <div class="esp-sub">No vehicles match the selected device or vehicle filters.</div>
                        <div class="esp-actions">
                            <button class="esp-btn esp-btn--primary" @click="clearDeviceFilters">
                                Clear all filters
                            </button>
                        </div>
                    </template>
                    <template v-else>
                        <svg viewBox="0 0 80 80" fill="none" width="64" height="64">
                            <circle cx="40" cy="40" r="36" stroke="rgba(59,130,246,.15)" stroke-width="2"/>
                            <rect x="22" y="28" width="36" height="24" rx="4" stroke="rgba(59,130,246,.35)" stroke-width="1.8"/>
                            <line x1="22" y1="36" x2="18" y2="36" stroke="rgba(59,130,246,.35)" stroke-width="1.8" stroke-linecap="round"/>
                            <line x1="22" y1="42" x2="18" y2="42" stroke="rgba(59,130,246,.35)" stroke-width="1.8" stroke-linecap="round"/>
                            <line x1="58" y1="36" x2="62" y2="36" stroke="rgba(59,130,246,.35)" stroke-width="1.8" stroke-linecap="round"/>
                            <line x1="58" y1="42" x2="62" y2="42" stroke="rgba(59,130,246,.35)" stroke-width="1.8" stroke-linecap="round"/>
                            <circle cx="40" cy="40" r="6" stroke="rgba(59,130,246,.5)" stroke-width="1.5"/>
                            <line x1="48" y1="52" x2="56" y2="60" stroke="rgba(59,130,246,.3)" stroke-width="2" stroke-linecap="round"/>
                            <circle cx="57" cy="61" r="4" fill="rgba(59,130,246,.15)" stroke="rgba(59,130,246,.4)" stroke-width="1.5"/>
                            <line x1="55" y1="59" x2="59" y2="63" stroke="rgba(59,130,246,.6)" stroke-width="1.5" stroke-linecap="round"/>
                            <line x1="59" y1="59" x2="55" y2="63" stroke="rgba(59,130,246,.6)" stroke-width="1.5" stroke-linecap="round"/>
                        </svg>
                        <div class="esp-title">No devices yet</div>
                        <div class="esp-sub">Your fleet has no registered devices. Import from AWS IoT or add one manually.</div>
                        <div class="esp-actions">
                            <button class="esp-btn esp-btn--primary" @click="centreView='aws-iot'">
                                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
                                Import from AWS IoT
                            </button>
                            <button class="esp-btn" @click="goToAddDevice">
                                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
                                Add Device
                            </button>
                        </div>
                    </template>
                </div>
                <template v-else>
                    <div v-for="group in vehicleGroups" :key="group.key" class="vsec">
                        <!-- Accordion header -->
                        <div class="vsec-header" @click="toggleVehicleSection(group.key)">
                            <div class="vsec-title">
                                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16" style="color:var(--blue);flex-shrink:0"><path d="M5 17H3a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11a2 2 0 0 1 2 2v3"/><rect x="9" y="11" width="14" height="10" rx="1"/><circle cx="12" cy="21" r="1"/><circle cx="20" cy="21" r="1"/></svg>
                                <span>{{ group.label }}</span>
                                <span v-if="group.reg" style="font-size:11px;color:var(--text-4);font-weight:400">{{ group.reg }}</span>
                            </div>
                            <div class="vsec-meta">
                                <span class="vsec-count">{{ group.devices.length }} device{{ group.devices.length !== 1 ? 's' : '' }}</span>
                                <span style="font-size:11px;color:var(--green)">{{ group.devices.filter((d:any)=>d._status==='online').length }} online</span>
                                <svg class="vsec-chevron" :style="{ transform: (openVehicleSections.has(group.key) || openVehicleSections.has('__all__')) ? 'rotate(180deg)' : 'rotate(0deg)' }" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><polyline points="6 9 12 15 18 9"/></svg>
                            </div>
                        </div>
                        <!-- Gaps only: device types this vehicle's type requires that have
                             NOTHING assigned yet (Vehicle Type > Devices > Required IoT
                             Devices). Types that already have a device show up once, as a
                             full device card below — no need to show them twice. -->
                        <div v-if="(openVehicleSections.has(group.key) || openVehicleSections.has('__all__')) && group.requiredDevices.some((r:any) => !r.assigned.length)" class="vslot-grid">
                            <div
                                v-for="req in group.requiredDevices.filter((r:any) => !r.assigned.length)"
                                :key="req.device_type"
                                class="vslot-card"
                                :class="{ missing: req.is_required }"
                            >
                                <div class="vslot-card-head">
                                    <div class="vslot-card-icon">
                                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="15" height="15"><g v-html="DEVICE_TYPE_ICONS[req.device_type_key] ?? DEFAULT_TYPE_ICON"></g></svg>
                                    </div>
                                    <span class="vslot-card-label">{{ req.label }}</span>
                                </div>
                                <div class="vslot-card-empty" title="Assign an available device of this type from the All Devices tab">
                                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
                                    <span>Assign device</span>
                                </div>
                            </div>
                        </div>
                        <!-- Accordion body: device cards (same dcb design as All Devices) -->
                        <div v-if="openVehicleSections.has(group.key) || openVehicleSections.has('__all__')" class="vsec-body">
                            <div
                                v-for="(dev, index) in group.devices"
                                :key="dev.name"
                                class="dcard dcb"
                                :class="dev._status"
                                @click="openDeviceDetail(buildDevice(dev))"
                            >
                                <div class="dcard-topline"></div>

                                <div class="dcb-icon-section">
                                    <div class="dcb-ring-wrap">
                                        <div v-if="dev._status==='online'" class="dcb-ping dcb-p1"></div>
                                        <div v-if="dev._status==='online'" class="dcb-ping dcb-p2"></div>
                                        <div v-if="dev._status==='faulty'" class="dcb-ping dcb-p1" style="animation-duration:1s"></div>
                                        <div class="dcb-ring">
                                            <img v-if="refDeviceImage(dev.device_type_key)" :src="refDeviceImage(dev.device_type_key)" alt="" class="ref-device-photo"/><svg v-else viewBox="0 0 48 48" fill="none" class="dcb-svg">
                                                <g v-html="dcardIllustration(dev.device_type_key)"></g>
                                            </svg>
                                        </div>
                                    </div>
                                </div>

                                <div class="dcb-body">
                                    <div
                                        class="dcb-imei"
                                        :class="{ 'dcb-imei--copied': copiedImei === dev.imei }"
                                        @click.stop="copyImei(dev._displayImei || dev.imei)"
                                        :title="copiedImei === (dev._displayImei || dev.imei) ? 'Copied!' : 'Click to copy ID'"
                                    >{{ copiedImei === (dev._displayImei || dev.imei) ? 'Copied ✓' : (dev._displayImei || formatDisplayImei(dev.imei)) }}</div>
                                    <div class="dcb-typename">{{ dev._typeName }}</div>
                                    <div class="dcb-chips">
                                        <span v-if="dev.vehicle_label" class="dcb-chip dcb-chip--vehicle">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="9" height="9"><path d="M5 17H3a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11a2 2 0 0 1 2 2v3"/><rect x="9" y="11" width="14" height="10" rx="1"/></svg>
                                            {{ dev.vehicle_label }}
                                        </span>
                                        <span v-else class="dcb-chip dcb-chip--unassigned">Unassigned</span>
                                        <span v-if="dev._isTank2" class="dcb-chip" style="background:rgba(245,158,11,0.15);color:#f59e0b;font-weight:600">Tank 2</span>
                                        <span v-else-if="dev._isTank1 && dev.vehicle_label" class="dcb-chip" style="background:rgba(16,185,129,0.15);color:#10b981;font-weight:600">Tank 1</span>
                                        <span class="dcb-chip dcb-chip--status" :class="dev._status">
                                            <span class="dcb-dot" :class="{ pulse: dev._status === 'online' || dev._status === 'faulty' }"></span>
                                            {{ dev._statusLabel }}
                                        </span>
                                    </div>
                                </div>

                                <div class="dcb-ecg-wrap">
                                    <svg v-if="dev._status==='online'" class="dcb-ecg" viewBox="0 0 220 24" preserveAspectRatio="none">
                                        <path class="dcb-ecg-path" d="M0 12 L40 12 L46 4 L50 20 L54 7 L58 12 L100 12 L106 4 L110 20 L114 7 L118 12 L160 12 L166 4 L170 20 L174 7 L178 12 L220 12"/>
                                    </svg>
                                    <div v-else class="dcb-ecg-flat" :class="dev._status"></div>

                                    <div class="dcb-qbar" @click.stop>
                                        <button class="dqb-btn" :class="{ 'dqb-btn--ok': copiedImei === (dev._displayImei || dev.imei) }" :title="copiedImei === (dev._displayImei || dev.imei) ? 'Copied!' : 'Copy ID'" @click.stop="copyImei(dev._displayImei || dev.imei)">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="10" height="10"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
                                        </button>
                                        <button class="dqb-btn" title="Locate" @click.stop="dispatchCmd(buildDevice(dev),'location_10s')">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="10" height="10"><circle cx="12" cy="12" r="3"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3"/></svg>
                                        </button>
                                        <button class="dqb-btn dqb-btn--cmd" title="Commands" @click.stop="cmdDropdownId = cmdDropdownId===dev.name+'_v' ? null : dev.name+'_v'" style="position:relative">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="10" height="10"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
                                            <div v-if="cmdDropdownId===dev.name+'_v'" class="cmd-dropdown" @click.stop style="bottom:calc(100% + 4px);top:auto;right:0;left:auto;min-width:160px">
                                                <!-- E-Lock commands -->
                                                <template v-if="(dev.device_type_key||'').toLowerCase().includes('lock')">
                                                    <div v-if="isSealed(dev)" class="cmd-item cmd-item--danger" @click="dispatchCmd(buildDevice(dev),'unseal')">🔓 Unseal (Unlock)</div>
                                                    <div v-else class="cmd-item cmd-item--success" @click="dispatchCmd(buildDevice(dev),'seal')">🔒 Seal (Lock)</div>
                                                    <div class="cmd-sep"></div>
                                                    <div class="cmd-item" @click="dispatchCmd(buildDevice(dev),'trigger_upload')">↑ Force Data Upload</div>
                                                </template>
                                                <!-- GPS tracker commands -->
                                                <template v-else>
                                                    <div class="cmd-item" @click="dispatchCmd(buildDevice(dev),'reboot')">Reboot</div>
                                                    <div class="cmd-sep"></div>
                                                    <div class="cmd-item" @click="dispatchCmd(buildDevice(dev),'location_10s')">Location 10s</div>
                                                    <div class="cmd-item" @click="dispatchCmd(buildDevice(dev),'location_30s')">Location 30s</div>
                                                    <div class="cmd-sep"></div>
                                                    <div v-if="engineIgnition(dev) === 'off'" class="cmd-item cmd-item--success" @click="dispatchCmd(buildDevice(dev),'engine_allow')">Engine Allow</div>
                                                    <div v-else class="cmd-item cmd-item--danger" @click="dispatchCmd(buildDevice(dev),'engine_cut')">Engine Cut</div>
                                                </template>
                                            </div>
                                        </button>
                                    </div>
                                </div>

                                <div v-if="dev._speed != null || dev._battery != null || dev._temp != null || dev._fuel != null" class="dcb-footer dcb-footer--metrics">
                                    <template v-if="dev.device_type_key === 'gps'">
                                        <div v-if="dev._speed != null" class="dcbm">
                                            <div class="dcbm-val">{{ dev._speed }}<span class="dcbm-u"> km/h</span></div>
                                            <div class="dcbm-key">Speed</div>
                                        </div>
                                        <div v-if="dev._speed != null && dev._battery != null" class="dcbm-sep"></div>
                                        <div v-if="dev._battery != null" class="dcbm">
                                            <div class="dcbm-val">{{ dev._battery }}%</div>
                                            <div class="dcbm-bar"><div class="dcbm-bar-fill" :style="{ width: dev._battery+'%', background: dev._battery>50?'#10b981':dev._battery>20?'#f59e0b':'#ef4444' }"></div></div>
                                            <div class="dcbm-key">Battery</div>
                                        </div>
                                    </template>
                                    <template v-else-if="dev.device_type_key === 'temp'">
                                        <div class="dcbm">
                                            <div class="dcbm-val" style="color:#06b6d4">{{ dev._temp != null ? Number(dev._temp).toFixed(1) + '°C' : '—' }}</div>
                                            <div class="dcbm-key">Probe Temp</div>
                                        </div>
                                    </template>
                                    <template v-else-if="dev.device_type_key === 'fuel'">
                                        <div class="dcbm">
                                            <div class="dcbm-val" style="color:#f59e0b">
                                                {{ dev._fuel != null ? Number(dev._fuel).toFixed(1) + ' L' : '—' }}
                                                <span v-if="dev._fuelPct != null" style="font-size:10px; color:#94a3b8; margin-left:3px">({{ Math.round(dev._fuelPct) }}%)</span>
                                            </div>
                                            <div class="dcbm-key">{{ dev._isTank2 ? 'Reefer Fuel' : 'Fuel Level' }}</div>
                                        </div>
                                        <div v-if="dev._temp != null" class="dcbm-sep"></div>
                                        <div v-if="dev._temp != null" class="dcbm">
                                            <div class="dcbm-val" style="color:#06b6d4">{{ Number(dev._temp).toFixed(1) }}°C</div>
                                            <div class="dcbm-key">Fuel Temp</div>
                                        </div>
                                    </template>
                                </div>
                                <div v-if="dev._offlineDuration" class="dcb-footer dcb-offline-dur">
                                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="9" height="9"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
                                    {{ dev._offlineDuration }}
                                </div>
                            </div>
                        </div>
                    </div>
                </template>
            </div>

            <!-- All Devices View -->
            <div v-else-if="centreView==='all-devices'" class="devices-area" @scroll="onCentreScroll">
                <div class="all-dev-header">
                    <div>
                        <div class="all-dev-title">All Registered Devices</div>
                        <div class="all-dev-count">
                            {{ hasActiveFilters ? filteredDevices.length + ' of ' + allDevicesFlat.length : allDevicesFlat.length }} devices · {{ vehicles.length }} vehicles
                        </div>
                    </div>
                    <button class="cert-dl-btn" style="padding:7px 14px;gap:6px" @click="switchToAllDevices">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
                        Refresh
                    </button>
                </div>

                <!-- Loading -->
                <div v-if="allDevicesLoading" style="padding:40px;text-align:center;color:var(--text-3);font-size:13px">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16" style="animation:spin 1s linear infinite;margin-right:8px;vertical-align:middle"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
                    Loading all devices…
                </div>

                <!-- Empty state — filters active but no match -->
                <div v-else-if="!allDevicesLoading && filteredDevices.length === 0 && allDevicesFlat.length > 0" class="empty-state-panel">
                    <svg viewBox="0 0 80 80" fill="none" width="56" height="56">
                        <circle cx="40" cy="40" r="36" stroke="rgba(245,158,11,.15)" stroke-width="2"/>
                        <circle cx="35" cy="35" r="14" stroke="rgba(245,158,11,.4)" stroke-width="2"/>
                        <line x1="45" y1="46" x2="58" y2="59" stroke="rgba(245,158,11,.4)" stroke-width="2.5" stroke-linecap="round"/>
                        <line x1="30" y1="35" x2="40" y2="35" stroke="rgba(245,158,11,.5)" stroke-width="1.8" stroke-linecap="round"/>
                        <line x1="35" y1="30" x2="35" y2="40" stroke="rgba(245,158,11,.5)" stroke-width="1.8" stroke-linecap="round"/>
                    </svg>
                    <div class="esp-title">No matches found</div>
                    <div class="esp-sub">No devices match your current filters. Try adjusting the search or device type.</div>
                    <div class="esp-actions">
                        <button class="esp-btn esp-btn--primary" @click="clearDeviceFilters">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><polyline points="1 4 1 10 7 10"/><path d="M3.51 15a9 9 0 1 0 .49-3.5"/></svg>
                            Clear all filters
                        </button>
                    </div>
                </div>

                <!-- No devices at all -->
                <div v-else-if="!allDevicesFlat.length && !allDevicesLoading" class="empty-state-panel">
                    <svg viewBox="0 0 80 80" fill="none" width="64" height="64">
                        <circle cx="40" cy="40" r="36" stroke="rgba(59,130,246,.15)" stroke-width="2"/>
                        <rect x="22" y="28" width="36" height="24" rx="4" stroke="rgba(59,130,246,.35)" stroke-width="1.8"/>
                        <line x1="22" y1="36" x2="18" y2="36" stroke="rgba(59,130,246,.35)" stroke-width="1.8" stroke-linecap="round"/>
                        <line x1="22" y1="42" x2="18" y2="42" stroke="rgba(59,130,246,.35)" stroke-width="1.8" stroke-linecap="round"/>
                        <line x1="58" y1="36" x2="62" y2="36" stroke="rgba(59,130,246,.35)" stroke-width="1.8" stroke-linecap="round"/>
                        <line x1="58" y1="42" x2="62" y2="42" stroke="rgba(59,130,246,.35)" stroke-width="1.8" stroke-linecap="round"/>
                        <circle cx="40" cy="40" r="6" stroke="rgba(59,130,246,.5)" stroke-width="1.5"/>
                    </svg>
                    <div class="esp-title">No fleet devices found</div>
                    <div class="esp-sub">Get started by importing your AWS IoT Things or registering a device manually.</div>
                    <div class="esp-actions">
                        <button class="esp-btn esp-btn--primary" @click="centreView='aws-iot'">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
                            Import from AWS IoT
                        </button>
                        <button class="esp-btn" @click="goToAddDevice">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
                            Add Device
                        </button>
                    </div>
                </div>

                <!-- ─── GRID VIEW  (Concept B – Centered Neon) ─── -->
                <div v-else-if="deviceViewMode==='grid'" class="dcard-grid">
                    <div
                        v-for="(dev, index) in filteredDevicesDisplay"
                        :key="dev.name"
                        class="dcard dcb"
                        :class="[dev._status, { 'dcard--selected': bulkMode && selectedNames.has(dev.name) }]"
                        @click="bulkMode ? toggleDeviceSelect(dev.name) : openDeviceDetail(buildDevice(dev))"
                    >
                        <!-- Bulk select checkbox overlay -->
                        <div v-if="bulkMode" class="dcard-sel-cb" @click.stop="toggleDeviceSelect(dev.name)">
                            <div class="bchk" :class="{ checked: selectedNames.has(dev.name) }">
                                <svg v-if="selectedNames.has(dev.name)" viewBox="0 0 12 12" fill="none" stroke="#fff" stroke-width="2.5" width="9" height="9"><polyline points="1.5 6 4.5 9 10.5 3"/></svg>
                            </div>
                        </div>

                        <!-- Status top accent line -->
                        <div class="dcard-topline"></div>

                        <!-- Central glowing ring + device icon -->
                        <div class="dcb-icon-section">
                            <div class="dcb-ring-wrap">
                                <div v-if="dev._status==='online'" class="dcb-ping dcb-p1"></div>
                                <div v-if="dev._status==='online'" class="dcb-ping dcb-p2"></div>
                                <div v-if="dev._status==='faulty'" class="dcb-ping dcb-p1" style="animation-duration:1s"></div>
                                <div class="dcb-ring">
                                    <img v-if="refDeviceImage(dev.device_type_key)" :src="refDeviceImage(dev.device_type_key)" alt="" class="ref-device-photo"/><svg v-else viewBox="0 0 48 48" fill="none" class="dcb-svg">
                                        <g v-html="dcardIllustration(dev.device_type_key)"></g>
                                    </svg>
                                </div>
                            </div>
                        </div>

                        <!-- Centered info block -->
                        <div class="dcb-body">
                            <div
                                class="dcb-imei"
                                :class="{ 'dcb-imei--copied': copiedImei === dev.imei }"
                                @click.stop="copyImei(dev._displayImei || dev.imei)"
                                :title="copiedImei === (dev._displayImei || dev.imei) ? 'Copied!' : 'Click to copy ID'"
                            >{{ copiedImei === (dev._displayImei || dev.imei) ? 'Copied ✓' : (dev._displayImei || formatDisplayImei(dev.imei)) }}</div>
                            <div class="dcb-typename">{{ dev._typeName }}</div>
                            <div class="dcb-chips">
                                <span v-if="dev.vehicle_label" class="dcb-chip dcb-chip--vehicle">
                                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="9" height="9"><path d="M5 17H3a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11a2 2 0 0 1 2 2v3"/><rect x="9" y="11" width="14" height="10" rx="1"/></svg>
                                    {{ dev.vehicle_label }}
                                </span>
                                <span v-else class="dcb-chip dcb-chip--unassigned">Unassigned</span>
                                <span v-if="dev._isTank2" class="dcb-chip" style="background:rgba(245,158,11,0.15);color:#f59e0b;font-weight:600">Tank 2</span>
                                <span v-else-if="dev._isTank1 && dev.vehicle_label" class="dcb-chip" style="background:rgba(16,185,129,0.15);color:#10b981;font-weight:600">Tank 1</span>
                                <span class="dcb-chip dcb-chip--status" :class="dev._status">
                                    <span class="dcb-dot" :class="{ pulse: dev._status === 'online' || dev._status === 'faulty' }"></span>
                                    {{ dev._statusLabel }}
                                </span>
                                <span class="dcb-chip" :style="{ color: dev._health === 'Healthy' ? '#10b981' : dev._health === 'Warning' ? '#f59e0b' : '#ef4444' }" title="Diagnostic Health">
                                    {{ dev._health }}
                                </span>
                                <span v-if="dev._warranty" class="dcb-chip" style="font-size:10px;opacity:0.85" title="Warranty Expiry Date">
                                    Exp: {{ dev._warranty }}
                                </span>
                            </div>
                        </div>

                        <!-- ECG strip + hover action bar -->
                        <div class="dcb-ecg-wrap">
                            <svg v-if="dev._status==='online'" class="dcb-ecg" viewBox="0 0 220 24" preserveAspectRatio="none">
                                <path class="dcb-ecg-path" d="M0 12 L40 12 L46 4 L50 20 L54 7 L58 12 L100 12 L106 4 L110 20 L114 7 L118 12 L160 12 L166 4 L170 20 L174 7 L178 12 L220 12"/>
                            </svg>
                            <div v-else class="dcb-ecg-flat" :class="dev._status"></div>

                            <!-- Hover action bar (slides up over ECG) -->
                            <div class="dcb-qbar" @click.stop>
                                <button class="dqb-btn" :class="{ 'dqb-btn--ok': copiedImei === (dev._displayImei || dev.imei) }" :title="copiedImei === (dev._displayImei || dev.imei) ? 'Copied!' : 'Copy ID'" @click.stop="copyImei(dev._displayImei || dev.imei)">
                                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="10" height="10"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
                                </button>
                                <button class="dqb-btn" title="Locate" @click.stop="dispatchCmd(buildDevice(dev),'location_10s')">
                                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="10" height="10"><circle cx="12" cy="12" r="3"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3"/></svg>
                                </button>
                                <button class="dqb-btn dqb-btn--cmd" title="Commands" @click.stop="cmdDropdownId = cmdDropdownId===dev.name+'_b' ? null : dev.name+'_b'" style="position:relative">
                                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="10" height="10"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
                                    <div v-if="cmdDropdownId===dev.name+'_b'" class="cmd-dropdown" @click.stop style="bottom:calc(100% + 4px);top:auto;right:0;left:auto;min-width:160px">
                                        <!-- E-Lock commands -->
                                        <template v-if="(dev.device_type_key||'').toLowerCase().includes('lock')">
                                            <div v-if="isSealed(dev)" class="cmd-item cmd-item--danger" @click="dispatchCmd(buildDevice(dev),'unseal')">🔓 Unseal (Unlock)</div>
                                            <div v-else class="cmd-item cmd-item--success" @click="dispatchCmd(buildDevice(dev),'seal')">🔒 Seal (Lock)</div>
                                            <div class="cmd-sep"></div>
                                            <div class="cmd-item" @click="dispatchCmd(buildDevice(dev),'trigger_upload')">↑ Force Data Upload</div>
                                        </template>
                                        <!-- GPS tracker commands -->
                                        <template v-else>
                                            <div class="cmd-item" @click="dispatchCmd(buildDevice(dev),'reboot')">Reboot</div>
                                            <div class="cmd-sep"></div>
                                            <div class="cmd-item" @click="dispatchCmd(buildDevice(dev),'location_10s')">Location 10s</div>
                                            <div class="cmd-item" @click="dispatchCmd(buildDevice(dev),'location_30s')">Location 30s</div>
                                            <div class="cmd-sep"></div>
                                            <div v-if="engineIgnition(dev) === 'off'" class="cmd-item cmd-item--success" @click="dispatchCmd(buildDevice(dev),'engine_allow')">Engine Allow</div>
                                            <div v-else class="cmd-item cmd-item--danger" @click="dispatchCmd(buildDevice(dev),'engine_cut')">Engine Cut</div>
                                        </template>
                                    </div>
                                </button>
                            </div>
                        </div>

                        <!-- Footer: live metrics (GPS, Temp, Fuel, TPMS) -->
                        <div v-if="dev._speed != null || dev._battery != null || dev._temp != null || dev._fuel != null || dev._tpmsCount != null || dev._pressure != null" class="dcb-footer dcb-footer--metrics">
                            <!-- GPS -->
                            <template v-if="dev.device_type_key === 'gps'">
                                <div v-if="dev._speed != null" class="dcbm">
                                    <div class="dcbm-val">{{ dev._speed }}<span class="dcbm-u"> km/h</span></div>
                                    <div class="dcbm-key">Speed</div>
                                </div>
                                <div v-if="dev._speed != null && dev._battery != null" class="dcbm-sep"></div>
                                <div v-if="dev._battery != null" class="dcbm">
                                    <div class="dcbm-val">{{ dev._battery }}%</div>
                                    <div class="dcbm-bar"><div class="dcbm-bar-fill" :style="{ width: dev._battery+'%', background: dev._battery>50?'#10b981':dev._battery>20?'#f59e0b':'#ef4444' }"></div></div>
                                    <div class="dcbm-key">Battery</div>
                                </div>
                            </template>
                            <!-- Temperature Sensor -->
                            <template v-else-if="dev.device_type_key === 'temp'">
                                <div class="dcbm">
                                    <div class="dcbm-val" style="color:#06b6d4">{{ dev._temp != null ? Number(dev._temp).toFixed(1) + '°C' : '—' }}</div>
                                    <div class="dcbm-key">Probe Temp</div>
                                </div>
                                <div class="dcbm-sep"></div>
                                <div class="dcbm">
                                    <div class="dcbm-val" style="color:#10b981">{{ dev._health }}</div>
                                    <div class="dcbm-key">Health</div>
                                </div>
                            </template>
                            <!-- Fuel Sensor -->
                            <template v-else-if="dev.device_type_key === 'fuel'">
                                <div class="dcbm">
                                    <div class="dcbm-val" style="color:#f59e0b">
                                        {{ dev._fuel != null ? Number(dev._fuel).toFixed(1) + ' L' : '—' }}
                                        <span v-if="dev._fuelPct != null" style="font-size:10px; color:#94a3b8; margin-left:3px">({{ Math.round(dev._fuelPct) }}%)</span>
                                    </div>
                                    <div class="dcbm-key">{{ dev._isTank2 ? 'Reefer Fuel' : 'Fuel Level' }}</div>
                                </div>
                                <div v-if="dev._temp != null" class="dcbm-sep"></div>
                                <div v-if="dev._temp != null" class="dcbm">
                                    <div class="dcbm-val" style="color:#06b6d4">{{ Number(dev._temp).toFixed(1) }}°C</div>
                                    <div class="dcbm-key">Fuel Temp</div>
                                </div>
                                <div class="dcbm-sep"></div>
                                <div class="dcbm">
                                    <div class="dcbm-val" style="color:#10b981">{{ dev._health }}</div>
                                    <div class="dcbm-key">Health</div>
                                </div>
                            </template>
                            <!-- TPMS -->
                            <template v-else-if="dev.device_type_key === 'tpms'">
                                <div class="dcbm">
                                    <div class="dcbm-val" style="color:#8b5cf6">{{ dev._tpmsCount != null ? dev._tpmsCount + ' Tyres' : (dev._pressure != null ? dev._pressure + ' PSI' : '—') }}</div>
                                    <div class="dcbm-key">BLE Sensors</div>
                                </div>
                                <div class="dcbm-sep"></div>
                                <div class="dcbm">
                                    <div class="dcbm-val" style="color:#10b981">{{ dev._health }}</div>
                                    <div class="dcbm-key">Health</div>
                                </div>
                            </template>
                            <!-- Default fallback -->
                            <template v-else>
                                <div v-if="dev._battery != null" class="dcbm">
                                    <div class="dcbm-val">{{ dev._battery }}%</div>
                                    <div class="dcbm-key">Battery</div>
                                </div>
                                <div v-if="dev._battery != null && dev._temp != null" class="dcbm-sep"></div>
                                <div v-if="dev._temp != null" class="dcbm">
                                    <div class="dcbm-val">{{ dev._temp }}°C</div>
                                    <div class="dcbm-key">Temp</div>
                                </div>
                            </template>
                        </div>
                        <div v-if="dev._offlineDuration" class="dcb-footer dcb-offline-dur">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="9" height="9"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
                            {{ dev._offlineDuration }}
                        </div>
                    </div>
                </div>

                <!-- ─── LIST VIEW (CommonTable) ─── -->
                <!-- Wrapper gives DataTable a definite height so scrollHeight="flex" works -->
                <div v-else class="device-list-wrap">
                <CommonTable
                    :data="filteredDevicesTable"
                    :columns="deviceTableColumns"
                    :loading="allDevicesLoading"
                    dataKey="name"
                    title="Fleet_Devices"
                    :showRefresh="true"
                    :showAddAction="false"
                    :hideTabs="true"
                    :selectionMode="null"
                    :rowClass="(row: any) => bulkMode && selectedNames.has(row.name) ? 'dt-row-selected' : ''"
                    @row-click="({ data }: any) => bulkMode ? toggleDeviceSelect(data.name) : openDeviceDetail(buildDevice(data))"
                >
                    <!-- IMEI -->
                    <template #imei="{ data }">
                        <div style="font-family:'DM Mono',monospace;font-size:12px;font-weight:600">{{ formatDisplayImei(data.imei) }}</div>
                        <div v-if="data.aws_thing_name && data.aws_thing_name !== data.imei" style="font-size:10px;color:#94a3b8;font-family:'DM Mono',monospace;margin-top:2px">{{ data.aws_thing_name }}</div>
                    </template>

                    <!-- Vehicle assign -->
                    <template #vehicle_label="{ data }">
                        <!-- Show inline assign form first (takes priority over label when active) -->
                        <template v-if="assigningDevice === data.name">
                            <div class="assign-row" style="flex-wrap:wrap">
                                <select v-model="assignVehicleVal" class="assign-select" @click.stop @change="onAssignVehicleChange(data)">
                                    <option value="">— Spare Pool —</option>
                                    <option v-for="v in vehiclesList" :key="v.name" :value="v.name">{{ v.registration_no }} · {{ v.label }}</option>
                                </select>
                                <!-- TPMS attaches to a fitted tyre, not the vehicle directly -->
                                <select v-if="data.device_type_key==='tpms' && assignVehicleVal" v-model="assignTirePosition" class="assign-select" @click.stop>
                                    <option value="">{{ tirePositionsLoading ? 'Loading tyres…' : '— Select Tyre Position —' }}</option>
                                    <option v-for="p in tirePositionOptions" :key="p.tire" :value="p.tire">{{ p.position_label }} ({{ p.tire_id_serial || p.tire }})</option>
                                </select>
                                <button class="assign-save" :disabled="data.device_type_key==='tpms' && !!assignVehicleVal && !assignTirePosition" @click.stop="saveVehicleAssign(data)">Save</button>
                                <button class="assign-cancel" @click.stop="assigningDevice=null">✕</button>
                                <div v-if="data.device_type_key==='tpms' && assignVehicleVal && !tirePositionsLoading && !tirePositionOptions.length" style="flex-basis:100%;font-size:10px;color:#f59e0b;margin-top:2px">
                                    No tyres currently fitted on this vehicle to attach a TPMS sensor to.
                                </div>
                            </div>
                        </template>
                        <!-- Already has a vehicle — show label + Change -->
                        <template v-else-if="data.vehicle_label">
                            <span style="display:flex;align-items:center;gap:8px">
                                {{ data.vehicle_label }}
                                <button class="assign-btn" style="padding:2px 7px;font-size:10px" @click.stop="startAssign(data)">Change</button>
                            </span>
                        </template>
                        <!-- No vehicle — Assign button. TPMS can't be assigned to a vehicle
                             directly — it attaches to a fitted tyre first (which carries the
                             vehicle), so the label reflects that instead of implying a direct
                             vehicle pick. -->
                        <template v-else>
                            <button class="assign-btn" @click.stop="startAssign(data)">
                                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="11" height="11"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
                                {{ data.device_type_key === 'tpms' ? 'Map Tyre' : 'Assign Vehicle' }}
                            </button>
                        </template>
                    </template>

                    <!-- Status badge (shadow-aware online/offline) -->
                    <template #status="{ data }">
                        <span class="badge" :class="data.status?.toLowerCase()">
                            <div class="badge-dot" :class="{ pulse: data.status==='Online' }"></div>
                            {{ data.status || '—' }}
                        </span>
                    </template>

                    <!-- State badge -->
                    <template #lifecycle_state="{ data }">
                        <span class="badge" :class="data.lifecycle_state==='active' ? 'active' : data.lifecycle_state==='faulty' ? 'warning' : 'offline'">
                            <div class="badge-dot"></div>{{ data.lifecycle_state || '—' }}
                        </span>
                    </template>

                    <!-- Last Seen (shadow-aware relative time) -->
                    <template #last_seen="{ data }">
                        <span style="font-size:12px;color:#94a3b8">{{ relativeTime(data.last_seen) }}</span>
                    </template>

                    <!-- Vendor column -->
                    <template #vendor="{ data }">
                        <div style="font-weight:600;font-size:12px">{{ data.vendor || '—' }}</div>
                        <div v-if="data.vendor_model" style="font-size:10px;color:#94a3b8">{{ data.vendor_model }}</div>
                    </template>

                    <!-- Health status badge -->
                    <template #health_status="{ data }">
                        <span class="badge" :class="data.health_status === 'Healthy' ? 'active' : (data.health_status === 'Warning' || data.health_status === 'Degraded') ? 'warning' : 'offline'">
                            <div class="badge-dot" :style="{ background: data.health_status === 'Healthy' ? '#10b981' : (data.health_status === 'Warning' || data.health_status === 'Degraded') ? '#f59e0b' : '#ef4444' }"></div>
                            {{ data.health_status || 'Healthy' }}
                        </span>
                    </template>

                    <!-- Warranty / Expiry date -->
                    <template #warranty_expiry_date="{ data }">
                        <div style="font-size:12px;color:var(--text-color, #e2e8f0)">{{ data.warranty_expiry_date || data.warranty_expiry || '—' }}</div>
                        <div v-if="data.end_of_life_date && data.end_of_life_date !== '—'" style="font-size:10px;color:#94a3b8">EOL: {{ data.end_of_life_date }}</div>
                    </template>

                    <!-- Live telemetry summary -->
                    <template #telemetry_summary="{ data }">
                        <span style="font-family:'DM Mono',monospace;font-size:11px;color:#38bdf8">
                            {{ data.telemetry_summary || '—' }}
                        </span>
                    </template>

                    <!-- Lifespan status badge -->
                    <template #lifespan_status="{ data }">
                        <span class="badge" :class="data.lifespan_status === 'Active' ? 'active' : data.lifespan_status === 'Near EOL' ? 'warning' : 'offline'">
                            {{ data.lifespan_status || 'Active' }}
                        </span>
                    </template>

                    <!-- Actions column -->
                    <template #actions="{ data }">
                        <div style="display:flex;align-items:center;justify-content:flex-end;gap:6px" @click.stop>

                            <!-- Health check button -->
                            <button class="assign-btn" style="color:#0284c7;border-color:#0284c7"
                                @click.stop="runHealthCheck(data)" title="Run Diagnostic Health Check">
                                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12"><path d="M22 12h-4l-3 9L9 3l-3 9H2"/></svg>
                                Check
                            </button>

                            <!-- Deactivate (for active device) -->
                            <template v-if="data.is_active && data.lifecycle_state === 'active'">
                                <template v-if="deactivatingDevice === data.name">
                                    <span style="font-size:11px;color:#ea580c">Deactivate?</span>
                                    <button class="assign-save" style="background:#ea580c" @click.stop="confirmDeactivateDevice(data)">Yes</button>
                                    <button class="assign-cancel" @click.stop="deactivatingDevice=null">No</button>
                                </template>
                                <button v-else class="assign-btn" style="color:#ea580c;border-color:#ea580c"
                                    @click.stop="deactivatingDevice = data.name" title="Deactivate device and unassign vehicle">
                                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12"><circle cx="12" cy="12" r="10"/><line x1="4.93" y1="4.93" x2="19.07" y2="19.07"/></svg>
                                    Deactivate
                                </button>
                            </template>


                            <!-- Activate (for any non-active device) -->
                            <template v-if="data.lifecycle_state !== 'active' || !data.is_active">
                                <template v-if="activatingDevice === data.name + '__loading'">
                                    <svg viewBox="0 0 24 24" fill="none" stroke="#16a34a" stroke-width="2" width="12" height="12" style="animation:spin .8s linear infinite"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
                                    <span style="font-size:11px;color:#16a34a">Activating…</span>
                                </template>
                                <button v-else class="assign-btn" style="color:#16a34a;border-color:#16a34a"
                                    @click.stop="activateDevice(data)" title="Set lifecycle state to Active">
                                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12"><polyline points="20 6 9 17 4 12"/></svg>
                                    Activate
                                </button>
                            </template>

                            <!-- Delete -->
                            <template v-if="deletingDevice === data.name">
                                <span style="font-size:11px;color:#e53935">Delete?</span>
                                <button class="assign-save" style="background:#e53935" @click.stop="confirmDeleteDevice(data)">Yes</button>
                                <button class="assign-cancel" @click.stop="deletingDevice=null">No</button>
                            </template>
                            <button v-else class="assign-btn" style="color:#e53935;border-color:#e53935" @click.stop="confirmDeleteDevice(data)" title="Delete and uncouple vehicle">
                                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/></svg>
                                Delete
                            </button>
                        </div>
                    </template>
                </CommonTable>
                </div><!-- /device-list-wrap -->
            </div>

            <!-- Certificates / AWS IoT Things -->
            <div v-else class="devices-area">
                <div class="all-dev-header">
                    <div>
                        <div class="all-dev-title">AWS IoT Devices</div>
                        <div class="all-dev-count">
                            {{ awsDevices.length }} things in AWS IoT &nbsp;·&nbsp;
                            <span style="color:var(--green)">{{ awsDevices.filter(d=>d.registered).length }} registered</span>
                            <template v-if="awsDevices.filter(d=>!d.registered).length">
                                &nbsp;·&nbsp; <span style="color:var(--amber)">{{ awsDevices.filter(d=>!d.registered).length }} not imported</span>
                            </template>
                        </div>
                    </div>
                    <div style="display:flex;gap:8px">
                        <button
                            v-if="awsDevices.filter(d=>!d.registered).length"
                            class="cert-import-btn"
                            :disabled="bulkImporting"
                            @click="bulkImportAll"
                            style="padding:7px 14px;font-size:12px"
                        >
                            <svg v-if="bulkImporting" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12" style="animation:spin 1s linear infinite"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
                            <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
                            {{ bulkImporting ? 'Importing…' : `Import All (${awsDevices.filter(d=>!d.registered).length})` }}
                        </button>
                        <button class="cert-dl-btn" @click="switchToCertificates" style="padding:7px 14px;gap:6px">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
                            Refresh
                        </button>
                    </div>
                </div>

                <div v-if="certLoading" style="padding:40px;text-align:center;color:var(--text-3);font-size:13px">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16" style="animation:spin 1s linear infinite;margin-right:8px;vertical-align:middle"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
                    Loading from AWS IoT…
                </div>
                <div v-else-if="!awsDevices.length" class="cert-empty">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="36" height="36"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
                    <div>No AWS IoT Things found.</div>
                    <div style="font-size:12px;color:var(--text-4);margin-top:4px">Add a device or check your AWS IoT API key in site_config.json.</div>
                </div>
                <div class="device-list-wrap">
                <CommonTable
                    :data="awsDevicesTable"
                    :columns="awsTableColumns"
                    :loading="certLoading"
                    dataKey="thing_name"
                    title="AWS_IoT_Devices"
                    :showRefresh="false"
                    :showAddAction="false"
                    :hideTabs="true"
                >
                    <!-- Device ID -->
                    <template #thing_name="{ data }">
                        <div style="font-family:'DM Mono',monospace;font-size:12px;font-weight:600;color:#f1f5f9">{{ data.frappe_device || data.thing_name }}</div>
                        <div v-if="data.frappe_device && data.frappe_device !== data.thing_name" style="font-size:10px;color:#475569;font-family:'DM Mono',monospace;margin-top:2px">{{ data.thing_name }}</div>
                    </template>
                    <!-- Device IMEI -->
                    <template #imei="{ data }">
                        <div style="font-family:'DM Mono',monospace;font-size:12px">{{ formatDisplayImei(data.imei) }}</div>
                    </template>
                    <!-- Device Status -->
                    <template #fleet_status="{ data }">
                        <span v-if="data.registered" class="badge active"><div class="badge-dot"></div>Registered</span>
                        <span v-else class="badge offline"><div class="badge-dot"></div>Not Imported</span>
                    </template>
                    <!-- Actions -->
                    <template #aws_actions="{ data }">
                        <div style="display:flex;gap:6px;align-items:center;justify-content:flex-end">
                            <template v-if="data.registered">
                                <button class="cert-dl-btn" :disabled="certDownloading===data.imei" @click="downloadCertificate(data)">
                                    <svg v-if="certDownloading===data.imei" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="11" height="11" style="animation:spin 1s linear infinite"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
                                    <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="11" height="11"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
                                    {{ certDownloading===data.imei ? 'Generating…' : 'Get Certificate' }}
                                </button>
                            </template>
                            <template v-else>
                                <button class="cert-import-btn" :disabled="importingThing===data.thing_name || bulkImporting" @click="importAwsThing(data)">
                                    <svg v-if="importingThing===data.thing_name" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="11" height="11" style="animation:spin 1s linear infinite"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
                                    {{ importingThing===data.thing_name ? 'Importing…' : 'Import to Fleet' }}
                                </button>
                            </template>
                        </div>
                    </template>
                    <!-- Last Updated Date -->
                    <template #last_updated_at="{ data }">
                        <span v-if="data.last_updated_at" style="font-family:'DM Mono',monospace;font-size:11px;color:#64748b">
                            {{ new Date(data.last_updated_at).toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'}) }}
                        </span>
                        <span v-else style="color:#334155">—</span>
                    </template>
                </CommonTable>
                </div><!-- /device-list-wrap -->

                <!-- Import dialog for unregistered things -->
                <div v-if="importDialog.visible" class="import-dialog-overlay" @click.self="importDialog.visible=false">
                    <div class="import-dialog">
                        <div style="font-size:15px;font-weight:700;color:#0A0F1E;margin-bottom:16px">Import Device</div>
                        <div style="font-size:12px;color:#3D4A6B;margin-bottom:14px">
                            Thing: <strong>{{ importDialog.thing_name }}</strong><br>
                            IMEI: <strong>{{ importDialog.imei }}</strong>
                        </div>
                        <div class="add-dev-field" style="margin-bottom:12px">
                            <label>Device Type Key</label>
                            <select v-model="importDialog.device_type_key" class="add-dev-input">
                                <option value="gps">GPS Tracker</option>
                                <option value="obd">OBD-II Dongle</option>
                                <option value="lock">Smart Lock</option>
                                <option value="fuel">Fuel Sensor</option>
                                <option value="cam">Camera</option>
                                <option value="can">CAN Bus Module</option>
                            </select>
                        </div>
                        <div class="add-dev-field" style="margin-bottom:16px">
                            <label>Company</label>
                            <select v-model="importDialog.company" class="add-dev-input">
                                <option value="">— Select Company —</option>
                                <option v-for="c in addDeviceOptions.companies" :key="c.name" :value="c.name">{{ c.name_field || c.name }}</option>
                            </select>
                        </div>
                        <div class="add-dev-actions">
                            <button class="add-dev-cancel" @click="importDialog.visible=false">Cancel</button>
                            <button class="add-dev-submit" @click="confirmImport">Import</button>
                        </div>
                    </div>
                </div>
            </div>
        </main>

    <!-- FleetA AI Chat Panel -->
    <Transition name="chat-slide">
    <aside v-if="chatOpen" class="chat-panel">
        <!-- Header -->
        <div class="cp-header">
            <div class="cp-hd-left">
                <div class="cp-av-ai">
                    <svg viewBox="0 0 36 36" width="18" height="18" fill="none">
                        <line x1="18" y1="3" x2="18" y2="8" stroke="white" stroke-width="2" stroke-linecap="round"/>
                        <circle cx="18" cy="2.5" r="2" fill="white"/>
                        <rect x="4" y="8" width="28" height="20" rx="5" fill="rgba(255,255,255,0.15)" stroke="white" stroke-width="1.8"/>
                        <rect x="1" y="14" width="3" height="6" rx="1.5" fill="white"/>
                        <rect x="32" y="14" width="3" height="6" rx="1.5" fill="white"/>
                        <rect x="8.5" y="14" width="7" height="5" rx="2" fill="white"/>
                        <rect x="10" y="15.5" width="4" height="2" rx="1" fill="#1A56DB"/>
                        <rect x="20.5" y="14" width="7" height="5" rx="2" fill="white"/>
                        <rect x="22" y="15.5" width="4" height="2" rx="1" fill="#1A56DB"/>
                        <path d="M12 24 Q18 28 24 24" stroke="white" stroke-width="2" fill="none" stroke-linecap="round"/>
                    </svg>
                </div>
                <div>
                    <div class="cp-title">FleetA Assistant</div>
                    <div class="cp-subtitle">AI-powered · Always available</div>
                </div>
            </div>
            <div class="cp-hd-right">
                <button class="cp-icon-btn" title="Clear conversation" @click="clearChat">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="15" height="15" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14H6L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/><path d="M9 6V4h6v2"/></svg>
                </button>
                <button class="cp-icon-btn" title="Close" @click="chatOpen = false">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="14" height="14" stroke-linecap="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                </button>
            </div>
        </div>

        <!-- Quick chips -->
        <div class="cp-chips">
            <button v-for="chip in quickChips" :key="chip" class="cp-chip" @click="sendChip(chip)">{{ chip }}</button>
        </div>

        <!-- ══ CUSTOM CHAT RENDERER ══════════════════════════════ -->
        <div class="cp-msgs" ref="cpMsgsRef">
            <div class="cp-msgs-date">{{ new Date().toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'}) }}</div>

            <TransitionGroup name="cp-msg-anim" tag="div">
            <div v-for="(msg, idx) in chatMessages" :key="msg.id"
                class="cp-msg-row" :class="msg.role==='user' ? 'cp-msg-row--user' : 'cp-msg-row--bot'">

                <!-- Bot avatar with persona state -->
                <div v-if="msg.role==='assistant'" class="cp-bot-av" :class="`cp-bot-av--${idx===chatMessages.length-1 ? botState : (msg.avatarState||'idle')}`">
                    <svg viewBox="0 0 36 36" width="16" height="16" fill="none">
                        <line x1="18" y1="2" x2="18" y2="6" stroke="white" stroke-width="2" stroke-linecap="round"/>
                        <circle cx="18" cy="1.5" r="1.5" fill="white"/>
                        <rect x="4" y="6" width="28" height="20" rx="5" fill="rgba(255,255,255,0.15)" stroke="white" stroke-width="1.5"/>
                        <rect x="1" y="12" width="3" height="5" rx="1.5" fill="white"/>
                        <rect x="32" y="12" width="3" height="5" rx="1.5" fill="white"/>
                        <rect x="8" y="12" width="6" height="4" rx="1.5" fill="white"/>
                        <rect x="9.5" y="13" width="3" height="2" rx="1" fill="#1A56DB"/>
                        <rect x="20" y="12" width="6" height="4" rx="1.5" fill="white"/>
                        <rect x="21.5" y="13" width="3" height="2" rx="1" fill="#1A56DB"/>
                        <path d="M12 22 Q18 26 24 22" stroke="white" stroke-width="1.5" fill="none" stroke-linecap="round"/>
                    </svg>
                    <div class="cp-bot-av-ring"></div>
                </div>

                <!-- Bubble -->
                <div class="cp-bubble" :class="msg.role==='user' ? 'cp-bubble--user' : 'cp-bubble--bot'">

                    <!-- ── TEXT ── -->
                    <template v-if="!msg.type || msg.type==='text'">
                        <div class="cp-text" v-html="renderMd(msg.content)"></div>
                    </template>

                    <!-- ── DEVICE CARD ── -->
                    <template v-else-if="msg.type==='device-card'">
                        <div class="cp-card cp-dc">
                            <div class="cp-dc-head">
                                <div class="cp-dc-dot" :class="msg.data.status"></div>
                                <span class="cp-dc-imei">{{ msg.data.imei }}</span>
                                <span class="cp-dc-badge">{{ msg.data.typeName }}</span>
                            </div>
                            <div class="cp-dc-grid">
                                <div class="cp-dc-f"><span class="cp-dc-k">Status</span><span class="cp-dc-v" :class="msg.data.status">{{ msg.data.statusLabel }}</span></div>
                                <div class="cp-dc-f"><span class="cp-dc-k">Vehicle</span><span class="cp-dc-v">{{ msg.data.vehicle || 'Unassigned' }}</span></div>
                                <div v-if="msg.data.speed!=null" class="cp-dc-f"><span class="cp-dc-k">Speed</span><span class="cp-dc-v">{{ msg.data.speed }} km/h</span></div>
                                <div v-if="msg.data.battery!=null" class="cp-dc-f"><span class="cp-dc-k">Battery</span><span class="cp-dc-v">{{ msg.data.battery }}%</span></div>
                            </div>
                            <div class="cp-dc-acts">
                                <button class="cp-dc-btn" @click="openDeviceDetail(buildDevice(msg.data.raw))">View Detail</button>
                                <button class="cp-dc-btn cp-dc-btn--cmd" @click="dispatchCmd(buildDevice(msg.data.raw),'location_10s')">Locate</button>
                                <button class="cp-dc-btn cp-dc-btn--diag" @click="openDeviceDetail(buildDevice(msg.data.raw));nextTick(()=>dpTab='diagnostics')">Diagnose</button>
                            </div>
                        </div>
                    </template>

                    <!-- ── COMMAND RESULT ── -->
                    <template v-else-if="msg.type==='command-result'">
                        <div class="cp-card cp-cr" :class="msg.data.ok ? 'cp-cr--ok' : 'cp-cr--pending'" style="position:relative;overflow:hidden">
                            <div class="cp-cr-head">
                                <div class="cp-cr-icon">
                                    <svg v-if="msg.data.ok" viewBox="0 0 24 24" fill="none" stroke="#34d399" stroke-width="2.5" width="13" height="13"><polyline points="20 6 9 17 4 12"/></svg>
                                    <svg v-else viewBox="0 0 24 24" fill="none" stroke="#f59e0b" stroke-width="2" width="13" height="13"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
                                </div>
                                <div style="flex:1;min-width:0">
                                    <div class="cp-cr-cmd">{{ msg.data.command }}</div>
                                    <div class="cp-cr-imei">{{ msg.data.imei }}</div>
                                </div>
                                <div class="cp-cr-status">{{ msg.data.ok ? 'Received' : 'Pending' }}</div>
                            </div>
                            <div v-if="msg.data.response" class="cp-cr-resp">{{ msg.data.response }}</div>
                            <div v-if="!msg.data.ok" class="cp-cr-note">Will execute when device reconnects</div>
                            <!-- Radar rings -->
                            <div v-if="msg.data.animating" class="cp-radar-wrap">
                                <div v-for="n in 3" :key="n" class="cp-radar-ring" :style="{animationDelay:(n*0.28)+'s'}"></div>
                            </div>
                        </div>
                    </template>

                    <!-- ── ACTION BUTTONS ── -->
                    <template v-else-if="msg.type==='action-buttons'">
                        <div class="cp-text" v-html="renderMd(msg.content)"></div>
                        <div class="cp-act-btns">
                            <button v-for="btn in (msg.data?.buttons as ChatMsgBtn[])" :key="btn.label"
                                class="cp-act-btn"
                                :class="btn.variant==='danger'?'cp-act-btn--danger':btn.variant==='primary'?'cp-act-btn--primary':''"
                                @click="btn.action()">{{ btn.label }}</button>
                        </div>
                    </template>

                    <!-- ── ORCHESTRATION PROGRESS ── -->
                    <template v-else-if="msg.type==='progress'">
                        <div class="cp-card cp-prog">
                            <div class="cp-prog-title">{{ msg.data.title }}</div>
                            <div class="cp-prog-track"><div class="cp-prog-fill" :style="{width:(msg.data.total?Math.round(msg.data.done/msg.data.total*100):0)+'%'}"></div></div>
                            <div class="cp-prog-stats">{{ msg.data.done }}/{{ msg.data.total }} · <span style="color:#34d399">{{ msg.data.success }} ok</span> · <span style="color:#f87171">{{ msg.data.failed }} failed</span></div>
                            <div class="cp-prog-items">
                                <div v-for="item in msg.data.items" :key="item.imei" class="cp-prog-item">
                                    <div class="cp-prog-dot" :class="item.status"></div>
                                    <span class="cp-prog-imei">{{ item.imei }}</span>
                                    <span class="cp-prog-msg">{{ item.message }}</span>
                                </div>
                            </div>
                        </div>
                    </template>

                    <!-- ── CHART ── -->
                    <template v-else-if="msg.type==='chart'">
                        <div class="cp-card cp-chart">
                            <div class="cp-chart-title">{{ msg.data.title }}</div>
                            <svg viewBox="0 0 200 44" width="100%" height="44" preserveAspectRatio="none" class="cp-sparkline">
                                <defs>
                                    <linearGradient id="sg" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset="0%" stop-color="#3b82f6" stop-opacity="0.25"/>
                                        <stop offset="100%" stop-color="#3b82f6" stop-opacity="0"/>
                                    </linearGradient>
                                </defs>
                                <path :d="sparkArea(msg.data.values,200,40)" fill="url(#sg)"/>
                                <path :d="sparkLine(msg.data.values,200,40)" fill="none" stroke="#3b82f6" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                            </svg>
                            <div class="cp-chart-lbl">
                                <span>{{ msg.data.labels?.[0] }}</span>
                                <span style="margin-left:auto">{{ msg.data.labels?.[msg.data.labels.length-1] }}</span>
                            </div>
                        </div>
                    </template>

                    <!-- ── WIINRD ── -->
                    <template v-else-if="msg.type==='wizard'">
                        <div class="cp-text" v-html="renderMd(msg.content)"></div>
                        <div v-if="msg.data?.active && msg.data?.options?.length" class="cp-wiz-opts">
                            <button v-for="opt in msg.data.options" :key="opt.label"
                                class="cp-wiz-btn" @click="handleWizardStep(msg, opt)">
                                {{ opt.label }}
                            </button>
                        </div>
                        <div v-else-if="msg.data?.chosen" class="cp-wiz-chosen">✓ {{ msg.data.chosen }}</div>
                    </template>

                    <!-- ── ALERT ── -->
                    <template v-else-if="msg.type==='alert'">
                        <div class="cp-alert-card" :class="`cp-alert-card--${msg.data?.severity||'warn'}`">
                            <div class="cp-alert-icon">
                                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>
                            </div>
                            <div style="flex:1;min-width:0">
                                <div class="cp-alert-title">{{ msg.data?.title }}</div>
                                <div class="cp-alert-sub">{{ msg.data?.subtitle }}</div>
                            </div>
                        </div>
                        <div v-if="msg.data?.buttons?.length" class="cp-act-btns" style="margin-top:8px">
                            <button v-for="btn in (msg.data.buttons as ChatMsgBtn[])" :key="btn.label"
                                class="cp-act-btn" :class="btn.variant==='danger'?'cp-act-btn--danger':btn.variant==='primary'?'cp-act-btn--primary':''"
                                @click="btn.action()">{{ btn.label }}</button>
                        </div>
                    </template>

                </div><!-- /cp-bubble -->
                <div class="cp-msg-time">{{ msg.time }}</div>
            </div>
            </TransitionGroup>

            <!-- Thinking indicator -->
            <Transition name="cp-typing-fade">
            <div v-if="chatLoading" class="cp-msg-row cp-msg-row--bot cp-msg-row--typing">
                <div class="cp-bot-av cp-bot-av--thinking">
                    <svg viewBox="0 0 36 36" width="16" height="16" fill="none"><line x1="18" y1="2" x2="18" y2="6" stroke="white" stroke-width="2" stroke-linecap="round"/><circle cx="18" cy="1.5" r="1.5" fill="white"/><rect x="4" y="6" width="28" height="20" rx="5" fill="rgba(255,255,255,0.15)" stroke="white" stroke-width="1.5"/><rect x="1" y="12" width="3" height="5" rx="1.5" fill="white"/><rect x="32" y="12" width="3" height="5" rx="1.5" fill="white"/><rect x="8" y="12" width="6" height="4" rx="1.5" fill="white"/><rect x="9.5" y="13" width="3" height="2" rx="1" fill="#1A56DB"/><rect x="20" y="12" width="6" height="4" rx="1.5" fill="white"/><rect x="21.5" y="13" width="3" height="2" rx="1" fill="#1A56DB"/><path d="M12 22 Q18 26 24 22" stroke="white" stroke-width="1.5" fill="none" stroke-linecap="round"/></svg>
                    <div class="cp-bot-av-ring"></div>
                </div>
                <div class="cp-typing-dots"><span></span><span></span><span></span></div>
            </div>
            </Transition>
        </div><!-- /cp-msgs -->

        <!-- Input row -->
        <div class="cp-input-row">
            <input ref="chatFileInputRef" type="file" accept=".txt,.csv,.json,.md,.log,.xml,.yaml,.pdf,.docx,.xlsx,.xls" style="display:none" @change="onCustomFileChange"/>
            <div class="cp-input-wrap">
                <button class="cp-toolbar-btn" title="Attach file" @click="chatFileInputRef?.click()">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14" stroke-linecap="round"><path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg>
                </button>
                <button class="cp-toolbar-btn" :class="{'cp-mic-active':chatRecording}" @click="startVoiceInput" :title="chatRecording?'Stop':'Voice input'">
                    <svg v-if="!chatRecording" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14" stroke-linecap="round"><path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="23"/><line x1="8" y1="23" x2="16" y2="23"/></svg>
                    <svg v-else viewBox="0 0 24 24" fill="currentColor" width="12" height="12"><rect x="5" y="5" width="14" height="14" rx="2"/></svg>
                </button>
                <textarea ref="chatInputRef" v-model="chatInput" class="cp-textarea" placeholder="Ask anything or type a command…" rows="1"
                    @keydown.enter.exact.prevent="submitChatInput"
                    @keydown.enter.shift.exact="chatInput+='\n'"
                    @input="autoResizeChatInput"></textarea>
                <button class="cp-send-btn" :disabled="chatLoading||!chatInput.trim()" @click="submitChatInput">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="15" height="15" stroke-linecap="round" stroke-linejoin="round"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>
                </button>
            </div>
        </div>
    </aside>
    </Transition>

    </div><!-- /shell -->

    <!-- Chat FAB (shown when panel is closed) -->
    <button v-if="!chatOpen" class="chat-fab" @click="chatOpen = true" title="FleetA Assistant">
        <svg viewBox="0 0 36 36" width="28" height="28" fill="none">
            <!-- Antenna stem + ball -->
            <line x1="18" y1="3" x2="18" y2="8" stroke="white" stroke-width="2" stroke-linecap="round"/>
            <circle cx="18" cy="2.5" r="2" fill="white"/>
            <!-- Robot head -->
            <rect x="4" y="8" width="28" height="20" rx="5" fill="rgba(255,255,255,0.18)" stroke="white" stroke-width="1.8"/>
            <!-- Left ear -->
            <rect x="1" y="14" width="3" height="6" rx="1.5" fill="white"/>
            <!-- Right ear -->
            <rect x="32" y="14" width="3" height="6" rx="1.5" fill="white"/>
            <!-- Eye left (glowing rect) -->
            <rect x="8.5" y="14" width="7" height="5" rx="2" fill="white"/>
            <rect x="10" y="15.5" width="4" height="2" rx="1" fill="#1A56DB"/>
            <!-- Eye right -->
            <rect x="20.5" y="14" width="7" height="5" rx="2" fill="white"/>
            <rect x="22" y="15.5" width="4" height="2" rx="1" fill="#1A56DB"/>
            <!-- Smile -->
            <path d="M12 24 Q18 28 24 24" stroke="white" stroke-width="2" fill="none" stroke-linecap="round"/>
        </svg>
    </button>

    <!-- Device Detail Panel — backdrop -->
    <Transition name="dp-bd">
        <div v-if="selectedDeviceDetail" class="dp-bd" @click="closeDeviceDetail"></div>
    </Transition>

    <!-- Device Detail Panel — slide-in drawer (560px, no scroll) -->
    <Transition name="dp">
        <div v-if="selectedDeviceDetail" class="dp" :class="selectedDeviceDetail.status?.toLowerCase()">


            <!-- ── HEADER ── -->
            <div class="dp-head">
                <div class="dp-head-glow" :class="selectedDeviceDetail.status?.toLowerCase()"></div>
                <div class="dp-identity">
                    <!-- Glowing ring icon -->
                    <div class="dp-ring">
                        <div v-if="selectedDeviceDetail.status?.toLowerCase()==='online'" class="dp-ping"></div>
                        <div v-if="selectedDeviceDetail.status?.toLowerCase()==='online'" class="dp-ping dp-ping2"></div>
                        <div v-if="selectedDeviceDetail.status?.toLowerCase()==='faulty'"  class="dp-ping dp-ping--faulty"></div>
                        <div class="dp-ring-inner" :class="selectedDeviceDetail.status?.toLowerCase()">
                            <svg viewBox="0 0 24 24" fill="none" stroke-width="2" width="20" height="20"
                                 :stroke="selectedDeviceDetail.status?.toLowerCase()==='online' ? '#10b981' : selectedDeviceDetail.status?.toLowerCase()==='faulty' ? '#ef4444' : '#64748b'"
                                 v-html="selectedDeviceDetail.iconPath">
                            </svg>
                        </div>
                    </div>
                    <!-- Identity text -->
                    <div class="dp-info">
                        <div class="dp-imei">{{ formatDisplayImei(selectedDeviceDetail.imei) }}</div>
                        <div class="dp-sub">
                            <span class="dp-type-lbl">{{ selectedDeviceDetail.type }}</span>
                            <span class="badge" :class="selectedDeviceDetail.status?.toLowerCase()">
                                <div class="badge-dot"></div>{{ selectedDeviceDetail.status }}
                            </span>
                            <span v-if="selectedDeviceDetail.vehicle_label" class="badge dp-veh-badge">
                                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="9" height="9"><path d="M5 17H3a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11a2 2 0 0 1 2 2v3"/><rect x="9" y="11" width="14" height="10" rx="1"/></svg>
                                {{ selectedDeviceDetail.vehicle_label }}
                            </span>
                        </div>
                    </div>
                    <button class="dp-close" @click="closeDeviceDetail" title="Close (Esc)">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="14" height="14"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                    </button>
                </div>

                <!-- Tabs -->
                <div class="dp-tabs">
                    <button class="dp-tab" :class="{ act: dpTab==='overview' }" @click="dpTab='overview'">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/></svg>
                        Overview
                    </button>
                    <button class="dp-tab" :class="{ act: dpTab==='devinfo' }" @click="dpTab='devinfo'">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
                        Device Info
                    </button>
                    <button class="dp-tab" :class="{ act: dpTab==='history' }" @click="dpTab='history'">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
                        History
                    </button>
                    <button class="dp-tab" :class="{ act: dpTab==='diagnostics' }" @click="dpTab='diagnostics'">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>
                        Diagnostics
                    </button>
                </div>
            </div>

            <!-- ── PANELS CONTAINER ── -->
            <div class="dp-panels">

                <!-- ══ OVERVIEW TAB ══ -->
                <div class="dp-panel" :class="{ act: dpTab==='overview' }">
                    <div class="ov-body">

                        <!-- MAP + METRICS side-by-side, equal height (map only for GPS) -->
                        <div class="ov-top" :class="{ 'no-map': (selectedDeviceDetail?.device_type_key||'') !== 'gps' }">

                            <!-- Google Map (GPS Trackers only) -->
                            <div v-if="(selectedDeviceDetail?.device_type_key||'') === 'gps'" class="ov-map">
                                <iframe
                                    v-if="selectedDeviceDetail.lat && selectedDeviceDetail.lng"
                                    :src="`https://maps.google.com/maps?q=${selectedDeviceDetail.lat},${selectedDeviceDetail.lng}&z=15&output=embed&t=m`"
                                    referrerpolicy="no-referrer-when-downgrade"
                                    allowfullscreen frameborder="0"
                                    style="width:100%;height:100%;border:none;display:block"
                                ></iframe>
                                <div v-else class="ov-map-no">
                                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="28" height="28"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>
                                    <span>No GPS location</span>
                                </div>
                                <template v-if="selectedDeviceDetail.lat">
                                    <div class="ov-map-overlay"></div>
                                    <div v-if="selectedDeviceDetail.parent_gps_imei" class="ov-map-gateway-badge">
                                        📍 Via GPS Gateway: {{ formatDisplayImei(selectedDeviceDetail.parent_gps_imei) }}
                                    </div>
                                    <div class="ov-map-coords">
                                        {{ (selectedDeviceDetail.lat as number).toFixed(4) }}<br>{{ (selectedDeviceDetail.lng as number).toFixed(4) }}
                                    </div>
                                </template>
                                <div v-if="deviceShadow?.timestamp" class="ov-map-ts">
                                    <div class="ts-dot" :class="{ active: selectedDeviceDetail.status?.toLowerCase()==='online' }"></div>
                                    {{ formatShadowTime(deviceShadow.timestamp) }}
                                </div>
                                <div v-if="shadowLoading" class="ov-map-loading">
                                    <div class="dp-spin"></div>
                                </div>
                            </div>

                            <!-- 3×3 or 3x2 Metric tiles -->
                            <div class="ov-metrics" :class="{ 'no-map': (selectedDeviceDetail?.device_type_key||'') !== 'gps' }">
                                <!-- Temperature Sensor Layout (Live Telemetry only - No map, No Normal Range, No AlertStatus) -->
                                <template v-if="(selectedDeviceDetail?.device_type_key||'') === 'temp'">
                                    <div class="m">
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#38bdf8" stroke-width="2" width="11" height="11"><path d="M14 14.76V3.5a2.5 2.5 0 0 0-5 0v11.26a4.5 4.5 0 1 0 5 0z"/></svg></div>
                                        <div class="m-val" :class="displayedTemp != null ? 'g' : ''">
                                            {{ displayedTemp != null ? Number(displayedTemp).toFixed(1) : '—' }}<span v-if="displayedTemp != null" class="m-unit">°C</span>
                                        </div>
                                        <div class="m-lbl">Current Temp</div>
                                    </div>
                                    <div class="m">
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="11" height="11"><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/></svg></div>
                                        <div class="m-val" style="font-size:11px;text-overflow:ellipsis;overflow:hidden;white-space:nowrap" :title="formatDisplayImei(selectedDeviceDetail.imei)">{{ formatDisplayImei(selectedDeviceDetail.imei) }}</div>
                                        <div class="m-lbl">Sensor ID</div>
                                    </div>
                                    <div class="m">
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="11" height="11"><circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/></svg></div>
                                        <div class="m-val" :class="selectedDeviceDetail.status?.toLowerCase()==='online' ? 'g' : selectedDeviceDetail.status?.toLowerCase()==='faulty' ? 'r' : ''">
                                            {{ selectedDeviceDetail.status || 'Active' }}
                                        </div>
                                        <div class="m-lbl">Status</div>
                                    </div>
                                    <div class="m">
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="11" height="11"><rect x="1" y="3" width="15" height="13" rx="2"/><path d="M16 8h4l3 3v5h-7V8z"/><circle cx="5.5" cy="18.5" r="2.5"/><circle cx="18.5" cy="18.5" r="2.5"/></svg></div>
                                        <div class="m-val" style="font-size:11px">{{ selectedDeviceDetail.vehicle_label || selectedDeviceDetail.vehicle || 'Unassigned' }}</div>
                                        <div class="m-lbl">Vehicle</div>
                                    </div>
                                    <div class="m">
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="11" height="11"><path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7z"/><circle cx="12" cy="9" r="2.5"/></svg></div>
                                        <div class="m-val" style="font-size:11px">{{ selectedDeviceDetail.parent_gps_imei ? formatDisplayImei(selectedDeviceDetail.parent_gps_imei) : '—' }}</div>
                                        <div class="m-lbl">Coupled Gateway</div>
                                    </div>
                                    <div class="m">
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="11" height="11"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg></div>
                                        <div class="m-val" style="font-size:10.5px">{{ formatShadowTime(deviceShadow?.timestamp || selectedDeviceDetail.connectivity?.last_heartbeat_at || selectedDeviceDetail.last_seen) || 'Live' }}</div>
                                        <div class="m-lbl">Last Telemetry</div>
                                    </div>
                                </template>

                                <!-- Fuel Level Sensor Layout (Live Telemetry only - No map, No hardcoded ranges or fake models) -->
                                <template v-else-if="(selectedDeviceDetail?.device_type_key||'') === 'fuel'">
                                    <div class="m">
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="11" height="11"><line x1="3" y1="22" x2="21" y2="22"/><rect x="4" y="9" width="16" height="13" rx="1"/><path d="M8 9V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v4"/></svg></div>
                                        <div class="m-val g">{{ displayedFuelLiters != null ? Number(displayedFuelLiters).toFixed(1) : '—' }}<span v-if="displayedFuelLiters != null" class="m-unit"> L</span></div>
                                        <div class="m-lbl">Fuel Volume</div>
                                    </div>
                                    <div class="m">
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="11" height="11"><path d="M14 14.76V3.5a2.5 2.5 0 0 0-5 0v11.26a4.5 4.5 0 1 0 5 0z"/></svg></div>
                                        <div class="m-val" :class="displayedFuelTemp != null && displayedFuelTemp > 60 ? 'a' : 'g'">{{ displayedFuelTemp != null ? Number(displayedFuelTemp).toFixed(1) : '—' }}<span v-if="displayedFuelTemp != null" class="m-unit">°C</span></div>
                                        <div class="m-lbl">Fuel Temp</div>
                                    </div>
                                    <div class="m">
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="11" height="11"><rect x="2" y="7" width="16" height="10" rx="2"/><path d="M22 11v2"/></svg></div>
                                        <div class="m-val b" style="font-size:11px">{{ isDeviceTank2(selectedDeviceDetail) ? 'Tank 2 (Secondary)' : 'Tank 1 (Primary)' }}</div>
                                        <div class="m-lbl">Tank Assignment</div>
                                    </div>
                                    <div class="m">
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="11" height="11"><rect x="4" y="4" width="16" height="16" rx="2"/></svg></div>
                                        <div class="m-val" style="font-size:11px;text-overflow:ellipsis;overflow:hidden;white-space:nowrap" :title="formatDisplayImei(selectedDeviceDetail.imei)">{{ formatDisplayImei(selectedDeviceDetail.imei) }}</div>
                                        <div class="m-lbl">Sensor ID</div>
                                    </div>
                                    <div class="m">
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="11" height="11"><rect x="1" y="3" width="15" height="13" rx="2"/><path d="M16 8h4l3 3v5h-7V8z"/><circle cx="5.5" cy="18.5" r="2.5"/><circle cx="18.5" cy="18.5" r="2.5"/></svg></div>
                                        <div class="m-val" style="font-size:11px">{{ selectedDeviceDetail.vehicle_label || selectedDeviceDetail.vehicle || 'Unassigned' }}</div>
                                        <div class="m-lbl">Vehicle</div>
                                    </div>
                                    <div class="m">
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="11" height="11"><path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7z"/><circle cx="12" cy="9" r="2.5"/></svg></div>
                                        <div class="m-val" style="font-size:11px">{{ selectedDeviceDetail.parent_gps_imei ? formatDisplayImei(selectedDeviceDetail.parent_gps_imei) : '—' }}</div>
                                        <div class="m-lbl">Coupled Gateway</div>
                                    </div>
                                </template>

                                <!-- TPMS Sensor Layout -->
                                <template v-else-if="(selectedDeviceDetail?.device_type_key||'') === 'tpms'">
                                    <div class="m">
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="11" height="11"><path d="m12 14 4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/></svg></div>
                                        <div class="m-val g">{{ displayedTpmsPsi != null ? displayedTpmsPsi : '—' }}<span v-if="displayedTpmsPsi != null" class="m-unit"> PSI</span></div>
                                        <div class="m-lbl">Tyre Pressure</div>
                                    </div>
                                    <div class="m">
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="11" height="11"><path d="M14 14.76V3.5a2.5 2.5 0 0 0-5 0v11.26a4.5 4.5 0 1 0 5 0z"/></svg></div>
                                        <div class="m-val" :class="displayedTpmsTemp != null && displayedTpmsTemp > 70 ? 'a' : 'g'">{{ displayedTpmsTemp != null ? displayedTpmsTemp : '—' }}<span v-if="displayedTpmsTemp != null" class="m-unit">°C</span></div>
                                        <div class="m-lbl">Tyre Temp</div>
                                    </div>
                                    <div class="m">
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="11" height="11"><circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/></svg></div>
                                        <div class="m-val b">105–120</div>
                                        <div class="m-lbl">Target PSI</div>
                                    </div>
                                    <div class="m">
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="11" height="11"><polyline points="6.5 6.5 17.5 17.5 12 23 12 1 17.5 6.5 6.5 17.5"/></svg></div>
                                        <div class="m-val" style="font-size:11px;text-overflow:ellipsis;overflow:hidden;white-space:nowrap">{{ formatDisplayImei(selectedDeviceDetail.imei) }}</div>
                                        <div class="m-lbl">BLE Sensor ID</div>
                                    </div>
                                    <div class="m">
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="11" height="11"><rect x="1" y="3" width="15" height="13" rx="2"/><path d="M16 8h4l3 3v5h-7V8z"/><circle cx="5.5" cy="18.5" r="2.5"/><circle cx="18.5" cy="18.5" r="2.5"/></svg></div>
                                        <div class="m-val" style="font-size:11px">{{ selectedDeviceDetail.vehicle_label || selectedDeviceDetail.vehicle || '—' }}</div>
                                        <div class="m-lbl">Vehicle</div>
                                    </div>
                                    <div class="m">
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="11" height="11"><path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7z"/><circle cx="12" cy="9" r="2.5"/></svg></div>
                                        <div class="m-val" style="font-size:11px">{{ selectedDeviceDetail.parent_gps_imei ? formatDisplayImei(selectedDeviceDetail.parent_gps_imei) : '—' }}</div>
                                        <div class="m-lbl">Coupled Gateway</div>
                                    </div>
                                </template>

                                <!-- Standard GPS & E-Lock Layout -->
                                <template v-else>
                                    <!-- Speed -->
                                    <div class="m">
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="11" height="11"><path d="M12 2a10 10 0 1 0 10 10"/><path d="M12 6v6l4 2"/></svg></div>
                                        <div class="m-val">{{ displayedSpeed ?? '—' }}<span v-if="displayedSpeed != null" class="m-unit"> km/h</span></div>
                                        <div class="m-lbl">Speed</div>
                                    </div>
                                    <!-- Ignition (GPS) / Sealed state (E-Lock) -->
                                    <div class="m" v-if="!(selectedDeviceDetail?.device_type_key||'').includes('lock')">
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="11" height="11"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg></div>
                                        <div class="m-val" :class="deviceShadow?.ignition === 'on' ? 'g' : deviceShadow?.ignition === 'off' ? 'r' : ''">{{ deviceShadow?.ignition ?? '—' }}</div>
                                        <div class="m-lbl">Ignition</div>
                                    </div>
                                    <div class="m" v-else>
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="11" height="11"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg></div>
                                        <div class="m-val" :class="deviceShadow?.sealed === true ? 'g' : deviceShadow?.sealed === false ? 'a' : ''">
                                            {{ deviceShadow?.sealed == null ? '—' : deviceShadow.sealed ? 'Sealed' : 'Open' }}
                                        </div>
                                        <div class="m-lbl">Lock</div>
                                    </div>
                                    <!-- Movement (GPS) / Shackle (E-Lock) -->
                                    <div class="m" v-if="!(selectedDeviceDetail?.device_type_key||'').includes('lock')">
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="11" height="11"><path d="M5 12h14"/><path d="m12 5 7 7-7 7"/></svg></div>
                                        <div class="m-val">{{ deviceShadow?.movement != null ? (deviceShadow.movement ? 'Moving' : 'Stop') : '—' }}</div>
                                        <div class="m-lbl">Movement</div>
                                    </div>
                                    <div class="m" v-else>
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="11" height="11"><path d="M18 8h1a4 4 0 0 1 0 8h-1"/><path d="M2 8h16v9a4 4 0 0 1-4 4H6a4 4 0 0 1-4-4V8z"/><line x1="6" y1="1" x2="6" y2="4"/><line x1="10" y1="1" x2="10" y2="4"/><line x1="14" y1="1" x2="14" y2="4"/></svg></div>
                                        <div class="m-val" :class="deviceShadow?.shackle_closed === true ? 'g' : deviceShadow?.shackle_closed === false ? 'a' : ''">
                                            {{ deviceShadow?.shackle_closed == null ? '—' : deviceShadow.shackle_closed ? 'Closed' : 'Open' }}
                                        </div>
                                        <div class="m-lbl">Shackle</div>
                                    </div>
                                    <!-- Battery -->
                                    <div class="m">
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="11" height="11"><rect x="2" y="7" width="16" height="10" rx="2"/><path d="M22 11v2"/></svg></div>
                                        <div class="m-val" :class="displayedBattery != null && displayedBattery < 20 ? 'a' : displayedBattery != null && displayedBattery >= 20 ? 'g' : ''">
                                            {{ displayedBattery != null ? Math.round(displayedBattery) : '—' }}<span v-if="displayedBattery != null" class="m-unit">%</span>
                                        </div>
                                        <div class="m-lbl">
                                            Battery<span v-if="deviceShadow?.charging === 'Charging'" style="color:#22c55e;margin-left:3px" title="Charging">⚡</span>
                                        </div>
                                    </div>
                                    <!-- GSM -->
                                    <div class="m">
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="11" height="11"><path d="M1 6l5 5 4-4 4 4 9-9"/></svg></div>
                                        <div class="m-val" :class="deviceShadow?.gsm_signal != null && deviceShadow.gsm_signal >= 3 ? 'g' : deviceShadow?.gsm_signal != null ? 'a' : ''">
                                            {{ displayedGsm ?? '—' }}<span v-if="displayedGsm != null" class="m-unit">/5</span>
                                        </div>
                                        <div class="m-lbl">GSM</div>
                                    </div>
                                    <!-- Satellites -->
                                    <div class="m">
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="11" height="11"><circle cx="12" cy="12" r="2"/><path d="M4.93 4.93a10 10 0 0 0 0 14.14M19.07 4.93a10 10 0 0 1 0 14.14"/><path d="M7.76 7.76a6 6 0 0 0 0 8.49m8.49-8.49a6 6 0 0 1 0 8.49"/></svg></div>
                                        <div class="m-val b">{{ displayedSatellites ?? '—' }}</div>
                                        <div class="m-lbl">Satellites</div>
                                    </div>
                                    <!-- Voltage (GPS: external_voltage / E-Lock: battery_v) -->
                                    <div class="m">
                                        <div class="m-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="11" height="11"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg></div>
                                        <template v-if="(selectedDeviceDetail?.device_type_key||'').includes('lock')">
                                            <div class="m-val g">
                                                {{ deviceShadow?.battery_v != null ? Number(deviceShadow.battery_v).toFixed(2) : '—' }}<span v-if="deviceShadow?.battery_v != null" class="m-unit"> V</span>
                                            </div>
                                            <div class="m-lbl">Batt V</div>
                                        </template>
                                        <template v-else>
                                            <div class="m-val g">
                                                {{ deviceShadow?.external_voltage != null
                                                    ? (deviceShadow.external_voltage > 100
                                                        ? (deviceShadow.external_voltage / 1000).toFixed(1)
                                                        : Number(deviceShadow.external_voltage).toFixed(1))
                                                    : '—' }}<span v-if="deviceShadow?.external_voltage != null" class="m-unit"> V</span>
                                            </div>
                                            <div class="m-lbl">Voltage</div>
                                        </template>
                                    </div>
                                </template>
                            </div>
                        </div>

                        <!-- Bottom rows: Commands first, Troubleshoot below -->
                        <div class="ov-bottom">
                            <!-- Quick Commands — Temperature Sensor (Routes live command to coupled GPS gateway) -->
                            <template v-if="(selectedDeviceDetail.device_type_key||'') === 'temp'">
                                <div>
                                    <div class="sec-lbl">Gateway Telemetry</div>
                                    <div class="ov-cmds">
                                        <button class="dp-cmd" @click="handleSensorCmd('locate_now')">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="10" height="10"><circle cx="12" cy="12" r="3"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3"/></svg>Ping Gateway GPS
                                        </button>
                                    </div>
                                </div>
                            </template>

                            <!-- Quick Commands — Fuel Level Sensor (Routes live command to coupled GPS gateway) -->
                            <template v-else-if="(selectedDeviceDetail.device_type_key||'') === 'fuel'">
                                <div>
                                    <div class="sec-lbl">Gateway Telemetry</div>
                                    <div class="ov-cmds">
                                        <button class="dp-cmd" @click="handleSensorCmd('locate_now')">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="10" height="10"><circle cx="12" cy="12" r="3"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3"/></svg>Ping Gateway GPS
                                        </button>
                                    </div>
                                </div>
                            </template>

                            <!-- Quick Commands — TPMS Sensor -->
                            <template v-else-if="(selectedDeviceDetail.device_type_key||'') === 'tpms'">
                                <div>
                                    <div class="sec-lbl">TPMS Commands</div>
                                    <div class="ov-cmds">
                                        <button class="dp-cmd" @click="handleSensorCmd('pair_ble')">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="10" height="10"><polyline points="6.5 6.5 17.5 17.5 12 23 12 1 17.5 6.5 6.5 17.5"/></svg>Pair BLE Sensor
                                        </button>
                                        <button class="dp-cmd" @click="handleSensorCmd('set_psi_range')">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="10" height="10"><line x1="4" y1="21" x2="4" y2="14"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="20" y1="21" x2="20" y2="16"/></svg>Set PSI Range
                                        </button>
                                        <button class="dp-cmd" @click="handleSensorCmd('locate_now')">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="10" height="10"><circle cx="12" cy="12" r="3"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3"/></svg>Ping Location
                                        </button>
                                    </div>
                                </div>
                            </template>

                            <!-- Quick Commands — E-Lock -->
                            <template v-else-if="(selectedDeviceDetail.device_type_key||'').toLowerCase().includes('lock')">
                                <div>
                                    <div class="sec-lbl">Quick Commands</div>
                                    <div class="ov-cmds">
                                        <div class="dp-eng-row">
                                            <span class="dp-eng-side-label dp-eng-side-label--cut" :class="{ active: !deviceShadow?.sealed }">Unseal</span>
                                            <button
                                                class="dp-eng-switch"
                                                :class="{ 'is-allow': deviceShadow?.sealed }"
                                                :title="deviceShadow?.sealed ? 'Sealed — click to unseal' : 'Unsealed — click to seal'"
                                                @click="dispatchCmd(selectedDeviceDetail, deviceShadow?.sealed ? 'unseal' : 'seal')"
                                            >
                                                <span class="dp-eng-switch-knob"></span>
                                            </button>
                                            <span class="dp-eng-side-label dp-eng-side-label--allow" :class="{ active: deviceShadow?.sealed }">Seal</span>
                                        </div>
                                        <button class="dp-cmd" @click="dispatchCmd(selectedDeviceDetail,'trigger_upload')">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="10" height="10"><polyline points="17 1 21 5 17 9"/><path d="M3 11V9a4 4 0 0 1 4-4h14"/></svg>Force Upload
                                        </button>
                                        <button class="dp-cmd" @click="dpTab='diagnostics'">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="10" height="10"><circle cx="12" cy="12" r="3"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/><path d="M4.93 19.07a10 10 0 0 1 0-14.14"/></svg>Set Interval
                                        </button>
                                    </div>
                                </div>
                                <!-- E-Lock Troubleshoot -->
                                <div class="ts-section" :class="{ 'ts-section--disabled': selectedDeviceDetail.status?.toLowerCase() === 'online' }">
                                    <div class="sec-lbl">
                                        Troubleshoot
                                        <span v-if="selectedDeviceDetail.status?.toLowerCase() === 'online'" class="ts-online-badge">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="9" height="9"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
                                            Device online
                                        </span>
                                    </div>
                                    <div class="ts-actions">
                                        <button class="dp-cmd" @click="dispatchCmd(selectedDeviceDetail,'trigger_upload')">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="10" height="10"><polyline points="17 1 21 5 17 9"/><path d="M3 11V9a4 4 0 0 1 4-4h14"/></svg>Force Upload
                                        </button>
                                        <button class="dp-cmd" @click="dpTab='diagnostics'">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="10" height="10"><polygon points="5 3 19 12 5 21 5 3"/></svg>Full Diagnostics
                                        </button>
                                    </div>
                                </div>
                            </template>

                            <!-- Quick Commands — GPS Tracker -->
                            <template v-else>
                                <div>
                                    <div class="sec-lbl">Quick Commands</div>
                                    <div class="ov-cmds">
                                        <button class="dp-cmd" @click="dispatchCmd(selectedDeviceDetail,'reboot')">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="10" height="10"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>Reboot
                                        </button>
                                        <button class="dp-cmd" @click="dispatchCmd(selectedDeviceDetail,'location_10s')">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="10" height="10"><circle cx="12" cy="12" r="3"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3"/></svg>Locate 10s
                                        </button>
                                        <button class="dp-cmd" @click="dispatchCmd(selectedDeviceDetail,'location_30s')">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="10" height="10"><circle cx="12" cy="12" r="3"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3"/></svg>Locate 30s
                                        </button>
                                        <div class="dp-eng-row">
                                            <span class="dp-eng-side-label dp-eng-side-label--cut" :class="{ active: deviceShadow?.ignition === 'off' }">Engine Cut</span>
                                            <button
                                                class="dp-eng-switch"
                                                :class="{ 'is-allow': deviceShadow?.ignition !== 'off' }"
                                                :title="deviceShadow?.ignition !== 'off' ? 'Engine allowed — click to cut' : 'Engine cut — click to allow'"
                                                @click="dispatchCmd(selectedDeviceDetail, deviceShadow?.ignition !== 'off' ? 'engine_cut' : 'engine_allow')"
                                            >
                                                <span class="dp-eng-switch-knob"></span>
                                            </button>
                                            <span class="dp-eng-side-label dp-eng-side-label--allow" :class="{ active: deviceShadow?.ignition !== 'off' }">Engine Allow</span>
                                        </div>
                                    </div>
                                </div>
                                <!-- GPS Troubleshoot -->
                                <div class="ts-section" :class="{ 'ts-section--disabled': selectedDeviceDetail.status?.toLowerCase() === 'online' }">
                                    <div class="sec-lbl">
                                        Troubleshoot
                                        <span v-if="selectedDeviceDetail.status?.toLowerCase() === 'online'" class="ts-online-badge">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="9" height="9"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
                                            Device online
                                        </span>
                                    </div>
                                    <div class="ts-actions">
                                        <button class="dp-cmd" @click="dispatchCmd(selectedDeviceDetail,'get_info')">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="10" height="10"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>Get Info
                                        </button>
                                        <button class="dp-cmd" @click="dispatchCmd(selectedDeviceDetail,'get_gps')">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="10" height="10"><circle cx="12" cy="12" r="3"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3"/></svg>Get GPS
                                        </button>
                                    </div>
                                </div>
                            </template>
                        </div>

                    </div>
                </div><!-- /overview panel -->

                <!-- ══ DEVICE INFO TAB ══ -->
                <div class="dp-panel" :class="{ act: dpTab==='devinfo' }">
                    <div class="di-body">

                        <div class="di-img-card">
                            <div class="di-img">
                                <svg viewBox="0 0 48 48" fill="none" stroke="#60a5fa" stroke-width="1.6" width="52" height="52">
                                    <rect x="8" y="12" width="32" height="24" rx="3"/>
                                    <line x1="8" y1="20" x2="4" y2="20"/><line x1="8" y1="26" x2="4" y2="26"/>
                                    <line x1="40" y1="20" x2="44" y2="20"/><line x1="40" y1="26" x2="44" y2="26"/>
                                    <circle cx="24" cy="24" r="5" opacity=".5"/>
                                    <line x1="16" y1="36" x2="32" y2="36" stroke-linecap="round"/>
                                    <line x1="24" y1="36" x2="24" y2="40"/>
                                </svg>
                            </div>
                            <div class="di-text">
                                <div class="di-model">{{ selectedDeviceDetail.type }}</div>
                                <div class="di-maker">{{ selectedDeviceDetail.manufacturer || 'Fleet Device' }}</div>
                                <div v-if="selectedDeviceDetail.aws_thing_name" class="di-aws">{{ selectedDeviceDetail.aws_thing_name }}</div>
                            </div>
                        </div>

                        <div class="di-rows">
                            <div class="di-row">
                                <div class="di-lbl"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><rect x="5" y="2" width="14" height="20" rx="2"/><line x1="12" y1="18" x2="12.01" y2="18"/></svg>Model</div>
                                <div class="di-val" :class="{ na: !selectedDeviceDetail.model }">{{ selectedDeviceDetail.model || 'Not recorded' }}</div>
                            </div>
                            <div class="di-row">
                                <div class="di-lbl"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/></svg>Manufacturer</div>
                                <div class="di-val" :class="{ na: !selectedDeviceDetail.manufacturer }">{{ selectedDeviceDetail.manufacturer || 'Not recorded' }}</div>
                            </div>
                            <div class="di-row">
                                <div class="di-lbl"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>Purchased Date</div>
                                <div class="di-val" :class="{ na: !selectedDeviceDetail.purchase_date }">{{ selectedDeviceDetail.purchase_date || 'Not recorded' }}</div>
                            </div>
                            <div class="di-row">
                                <div class="di-lbl"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><path d="M20 7H4a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2z"/></svg>Purchased From</div>
                                <div class="di-val" :class="{ na: !selectedDeviceDetail.purchase_from }">{{ selectedDeviceDetail.purchase_from || 'Not recorded' }}</div>
                            </div>
                            <div class="di-row">
                                <div class="di-lbl"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><path d="M22 12h-4l-3 9L9 3l-3 9H2"/></svg>Health Status</div>
                                <div class="di-val" style="color:#10b981;font-weight:600">{{ selectedDeviceDetail.health_status || 'Healthy' }}</div>
                            </div>
                            <div class="di-row">
                                <div class="di-lbl"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 14 14"/></svg>Warranty Expiry</div>
                                <div class="di-val" :class="{ na: !selectedDeviceDetail.warranty_expiry_date }">{{ selectedDeviceDetail.warranty_expiry_date || '—' }}</div>
                            </div>
                            <div class="di-row">
                                <div class="di-lbl"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><path d="M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/></svg>Lifespan State</div>
                                <div class="di-val">{{ selectedDeviceDetail.lifespan_status || 'Active' }} <span v-if="selectedDeviceDetail.expected_lifespan_months" style="font-size:10px;color:#94a3b8">({{ selectedDeviceDetail.expected_lifespan_months }} mos)</span></div>
                            </div>
                            <div class="di-row">
                                <div class="di-lbl"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>IMEI Number</div>
                                <div class="di-val" :class="{ na: !selectedDeviceDetail.imei }" style="font-size:9.5px">{{ formatDisplayImei(selectedDeviceDetail.imei) }}</div>
                            </div>
                            <div class="di-row">
                                <div class="di-lbl"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>Created By</div>
                                <div class="di-val" :class="{ na: !selectedDeviceDetail.owner }">{{ selectedDeviceDetail.owner || '—' }}</div>
                            </div>
                            <div class="di-row">
                                <div class="di-lbl"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/></svg>Registered</div>
                                <div class="di-val" :class="{ na: !selectedDeviceDetail.creation }">
                                    {{ selectedDeviceDetail.creation ? new Date(selectedDeviceDetail.creation).toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'}) : '—' }}
                                </div>
                            </div>
                        </div>
                    </div>
                </div><!-- /devinfo panel -->

                <!-- ══ HISTORY TAB ══ -->
                <div class="dp-panel" :class="{ act: dpTab==='history' }">
                    <div class="hist-body">
                        <div v-if="historyLoading" class="hist-loading">
                            <div class="dp-spin"></div>
                            <span>Loading history…</span>
                        </div>
                        <!-- No data yet (note from backend) -->
                        <div v-else-if="historyNote && !deviceHistory.length" class="hist-empty hist-note">
                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="32" height="32"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
                            <div class="hist-note-title">No History Yet</div>
                            <div class="hist-note-msg">{{ historyNote }}</div>
                            <button class="hist-retry-btn" @click="loadDeviceHistory(historyImei, true)">
                                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="11" height="11"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
                                Refresh
                            </button>
                        </div>
                        <div v-else-if="historyError" class="hist-empty hist-error">
                            <svg viewBox="0 0 24 24" fill="none" stroke="#f87171" stroke-width="1.5" width="28" height="28"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
                            <div class="hist-err-title">Failed to load history</div>
                            <div class="hist-err-msg">{{ historyError }}</div>
                            <button class="hist-retry-btn" @click="loadDeviceHistory(historyImei, true)">
                                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="11" height="11"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
                                Retry
                            </button>
                        </div>
                        <div v-else-if="!deviceHistory.length" class="hist-empty hist-never" :class="{ 'hist-never-seen': historyNeverSeen }">
                            <template v-if="historyNeverSeen">
                                <!-- Device registered but never sent any telemetry -->
                                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="36" height="36" style="opacity:.35">
                                    <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/>
                                    <line x1="2" y1="2" x2="22" y2="22" stroke="currentColor" stroke-width="1.5"/>
                                </svg>
                                <div class="hist-never-title">No Location Data Yet</div>
                                <div class="hist-never-msg">
                                    This device has not sent any GPS data yet.<br>
                                    History will appear automatically once it connects and starts streaming.
                                </div>
                                <div class="hist-never-steps">
                                    <div class="hist-step">
                                        <span class="hist-step-n">1</span>
                                        <span>Make sure the device is powered on and has a SIM card with data</span>
                                    </div>
                                    <div class="hist-step">
                                        <span class="hist-step-n">2</span>
                                        <span>Check the Overview tab for live shadow data once it connects</span>
                                    </div>
                                    <div class="hist-step">
                                        <span class="hist-step-n">3</span>
                                        <span>Telemetry will be stored here automatically</span>
                                    </div>
                                </div>
                            </template>
                            <template v-else>
                                <!-- Data existed before but nothing in range -->
                                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="32" height="32"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
                                <div style="font-size:12px;font-weight:600;color:var(--text-3)">No history records found</div>
                                <div v-if="historyNote" style="font-size:10px;color:var(--text-4);max-width:220px;text-align:center;line-height:1.5;margin-top:2px">{{ historyNote }}</div>
                            </template>
                            <button class="hist-retry-btn" @click="loadDeviceHistory(historyImei, true)" style="margin-top:10px">
                                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="11" height="11"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
                                Refresh
                            </button>
                        </div>
                        <div v-else class="hist-timeline">
                            <!-- Source badge + total count -->
                            <div class="hist-source-bar">
                                <span v-if="historySource === 'local'" class="hist-src-badge local">
                                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="9" height="9"><rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/></svg>
                                    Stored locally
                                    <span v-if="historyTotal != null"> · {{ historyTotal }} records</span>
                                </span>
                                <span v-else-if="historySource === 'aws' || historySource === 'aws_s3_gps_trip'" class="hist-src-badge aws">
                                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="9" height="9"><path d="M3 15a4 4 0 0 0 4 4h9a5 5 0 0 0 1.8-9.7 7 7 0 0 0-13.4 2"/></svg>
                                    AWS S3
                                </span>
                                <span v-else-if="historySource === 'connectivity'" class="hist-src-badge" style="background:#fef9c3;color:#a16207">
                                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="9" height="9"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>
                                    Last known position
                                </span>
                                <button class="hist-retry-btn" style="margin-left:auto" @click="loadDeviceHistory(historyImei, true)">
                                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="11" height="11"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
                                    Refresh
                                </button>
                            </div>
                            <!-- Info note (e.g. "last known position only") -->
                            <div v-if="historyNote && deviceHistory.length" class="hist-info-note">
                                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="11" height="11"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
                                {{ historyNote }}
                            </div>
                            <!-- ── GPS Trip Cards — GPS devices only, never E-Lock ── -->
                            <template v-if="historySource === 'aws_s3_gps_trip' && !isLockDevice">
                                <div
                                    v-for="(ev, idx) in deviceHistory"
                                    :key="idx"
                                    class="trip-card"
                                    :style="{ animationDelay: (idx * 50) + 'ms' }"
                                >
                                    <!-- Header -->
                                    <div class="trip-card-head">
                                        <span class="trip-id">{{ ev.trip_id }}</span>
                                        <span class="trip-badge">COMPLETED</span>
                                    </div>
                                    <!-- Time range -->
                                    <div class="trip-time-row">
                                        <span class="trip-ts">{{ ev.trip_start ? new Date(ev.trip_start).toLocaleString('en-IN', { month:'short', day:'numeric', hour:'2-digit', minute:'2-digit', hour12:true }) : '—' }}</span>
                                        <svg viewBox="0 0 24 24" fill="none" stroke="#60a5fa" stroke-width="2" width="12" height="12" style="flex-shrink:0"><path d="M5 12h14"/><path d="m12 5 7 7-7 7"/></svg>
                                        <span class="trip-ts">{{ ev.trip_end ? new Date(ev.trip_end).toLocaleString('en-IN', { month:'short', day:'numeric', hour:'2-digit', minute:'2-digit', hour12:true }) : '—' }}</span>
                                    </div>
                                    <!-- Duration -->
                                    <div class="trip-duration">
                                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="11" height="11"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
                                        {{ (() => { const s = ev.duration_secs || 0; const h = Math.floor(s/3600); const m = Math.floor((s%3600)/60); const sec = s%60; return `${h}h ${m}m ${sec}s`; })() }}
                                    </div>
                                    <!-- Stats -->
                                    <div class="trip-stats-row">
                                        <span class="trip-stat">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="11" height="11"><path d="M3 3l7.07 16.97 2.51-7.39 7.39-2.51L3 3z"/></svg>
                                            {{ ev.distance_km }} KM
                                        </span>
                                        <span class="trip-stat">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="11" height="11"><path d="M5 12h14"/><path d="m12 5 7 7-7 7"/></svg>
                                            Avg {{ ev.avg_speed_kmh }}
                                        </span>
                                        <span class="trip-stat">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="11" height="11"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
                                            Max {{ ev.max_speed_kmh }}
                                        </span>
                                    </div>
                                    <!-- Start address -->
                                    <div class="trip-loc trip-loc--start">
                                        <div class="trip-loc-dot start"></div>
                                        <span>{{ geocodeCache[`${Number(ev.start_lat).toFixed(5)},${Number(ev.start_lng).toFixed(5)}`] || `${Number(ev.start_lat).toFixed(4)}, ${Number(ev.start_lng).toFixed(4)}` }}</span>
                                    </div>
                                    <!-- End address -->
                                    <div class="trip-loc trip-loc--end">
                                        <div class="trip-loc-dot end"></div>
                                        <span>{{ geocodeCache[`${Number(ev.end_lat).toFixed(5)},${Number(ev.end_lng).toFixed(5)}`] || `${Number(ev.end_lat).toFixed(4)}, ${Number(ev.end_lng).toFixed(4)}` }}</span>
                                    </div>
                                </div>
                            </template>

                            <!-- ── E-Lock / Other Event Timeline ── -->
                            <template v-else>
                            <div
                                v-for="(ev, idx) in deviceHistory"
                                :key="idx"
                                class="hist-item"
                                :style="{ animationDelay: (idx * 40) + 'ms' }"
                            >
                                <div class="hist-line-col">
                                    <div class="hist-dot" :class="{ first: idx === 0 }"></div>
                                    <div v-if="idx < deviceHistory.length - 1" class="hist-connector"></div>
                                </div>
                                <div class="hist-content">
                                    <div class="hist-top-row">
                                        <div class="hist-coords">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="10" height="10"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>
                                            <template v-if="ev.event_label">
                                                <span style="font-weight:600;color:#e2eaf2">{{ ev.event_label }}</span>
                                            </template>
                                            <template v-else-if="ev.latitude != null">
                                                <span>{{ geocodeCache[`${Number(ev.latitude).toFixed(5)},${Number(ev.longitude).toFixed(5)}`] || `${Number(ev.latitude).toFixed(4)}, ${Number(ev.longitude).toFixed(4)}` }}</span>
                                            </template>
                                            <template v-else><span>—</span></template>
                                        </div>
                                        <div class="hist-time">{{ (ev.recorded_at || ev.timestamp) ? new Date(ev.recorded_at || ev.timestamp).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', second: '2-digit' }) : '—' }}</div>
                                    </div>
                                    <div v-if="ev.event_label && ev.latitude != null" style="font-size:9.5px;color:#7a9ab0;margin:1px 0 2px 0;display:flex;align-items:center;gap:4px">
                                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="8" height="8"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg>
                                        {{ geocodeCache[`${Number(ev.latitude).toFixed(5)},${Number(ev.longitude).toFixed(5)}`] || `${Number(ev.latitude).toFixed(4)}, ${Number(ev.longitude).toFixed(4)}` }}
                                    </div>
                                    <div class="hist-meta-row">
                                        <span v-if="isLockDevice ? (ev.speed_kmh || ev.speed) > 0 : (ev.speed_kmh != null || ev.speed != null)" class="hist-badge speed">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="9" height="9"><path d="M12 2a10 10 0 1 0 10 10"/><path d="M12 6v6l4 2"/></svg>
                                            {{ ev.speed_kmh ?? ev.speed }} km/h
                                        </span>
                                        <span v-if="ev.sealed != null" class="hist-badge" :class="ev.sealed ? 'ign-on' : 'ign-off'">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="9" height="9"><rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
                                            {{ ev.sealed ? 'Sealed' : 'Open' }}
                                        </span>
                                        <span v-if="ev.shackle_closed != null" class="hist-badge" :class="ev.shackle_closed ? 'ign-on' : 'ign-off'">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="9" height="9"><path d="M18 8h1a4 4 0 0 1 0 8h-1"/><path d="M2 8h16v9a4 4 0 0 1-4 4H6a4 4 0 0 1-4-4V8z"/></svg>
                                            {{ ev.shackle_closed ? 'Shackle Closed' : 'Shackle Open' }}
                                        </span>
                                        <span v-if="ev.ignition != null" class="hist-badge" :class="(ev.ignition === 1 || ev.ignition === true || ev.ignition === 'on') ? 'ign-on' : 'ign-off'">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="9" height="9"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
                                            Ignition {{ (ev.ignition === 1 || ev.ignition === true || ev.ignition === 'on') ? 'On' : 'Off' }}
                                        </span>
                                        <span v-if="isLockDevice ? ev.battery_level > 0 : ev.battery_level != null" class="hist-badge batt">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="9" height="9"><rect x="2" y="7" width="16" height="10" rx="2"/><path d="M22 11v2"/></svg>
                                            {{ Math.round(ev.battery_level) }}%
                                            <span v-if="ev.charging === 'Charging'" style="color:#22c55e">⚡</span>
                                        </span>
                                        <span v-if="isLockDevice ? ev.gsm_signal > 0 : ev.gsm_signal != null" class="hist-badge gsm">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="9" height="9"><path d="M1 6l5 5 4-4 4 4 9-9"/></svg>
                                            GSM {{ ev.gsm_signal }}/5
                                        </span>
                                        <span v-if="isLockDevice ? ev.satellites > 0 : ev.satellites != null" class="hist-badge">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="9" height="9"><path d="M12 2L2 7l10 5 10-5-10-5z"/><path d="M2 17l10 5 10-5M2 12l10 5 10-5"/></svg>
                                            {{ ev.satellites }} sats
                                        </span>
                                    </div>
                                    <div class="hist-date">{{ (ev.recorded_at || ev.timestamp) ? new Date(ev.recorded_at || ev.timestamp).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }) : '' }}</div>
                                </div>
                            </div>
                            </template>
                        </div>
                    </div>
                </div><!-- /history panel -->

                <!-- ══ DIAGNOSTICS TAB ══ -->
                <div class="dp-panel diag-panel" :class="{ act: dpTab==='diagnostics' }">
                    <div class="diag-body">
                        <div v-if="!selectedDeviceDetail" class="hist-empty"><span>No device selected</span></div>
                        <template v-else>
                            <div
                                v-for="group in diagCatalog"
                                :key="group.category"
                                class="diag-group"
                            >
                                <div class="diag-group-label">{{ group.category }}</div>
                                <div
                                    v-for="cmd in group.commands"
                                    :key="cmd.key"
                                    class="diag-cmd-row"
                                    :class="{ 'diag-cmd-row--danger': cmd.danger }"
                                >
                                    <div class="diag-cmd-info">
                                        <div class="diag-cmd-label">{{ cmd.label }}</div>
                                        <div class="diag-cmd-desc">{{ cmd.desc }}</div>
                                        <div v-if="cmd.smsEquivalent" class="diag-cmd-sms">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="9" height="9"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
                                            SMS: <code>{{ cmd.smsEquivalent }}</code>
                                        </div>
                                        <!-- Param input -->
                                        <div v-if="cmd.params && diagActiveCmd === cmd.key" class="diag-params">
                                            <div v-for="p in cmd.params" :key="p.name" class="diag-param-row">
                                                <label class="diag-param-label">{{ p.name }}</label>
                                                <input
                                                    v-model="diagParamValues[cmd.key + '_' + p.name]"
                                                    :placeholder="p.placeholder"
                                                    class="diag-param-input"
                                                    type="text"
                                                    @click.stop
                                                />
                                            </div>
                                        </div>
                                        <!-- Waiting hint while command is in-flight -->
                                        <div v-if="diagRunning === cmd.key" class="diag-result diag-result--waiting">
                                            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="11" height="11" style="animation:spin .8s linear infinite;flex-shrink:0"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
                                            <span>Waiting for device response — may take up to 15 s…</span>
                                        </div>
                                        <!-- Result row -->
                                        <div v-else-if="diagResults[cmd.key]" class="diag-result" :class="diagResults[cmd.key].ok ? 'diag-result--ok' : 'diag-result--err'">
                                            <svg v-if="diagResults[cmd.key].ok" viewBox="0 0 24 24" fill="none" stroke="#34d399" stroke-width="2.5" width="11" height="11"><polyline points="20 6 9 17 4 12"/></svg>
                                            <svg v-else viewBox="0 0 24 24" fill="none" stroke="#f87171" stroke-width="2.5" width="11" height="11"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                                            <span>{{ diagResults[cmd.key].message }}</span>
                                        </div>
                                    </div>
                                    <button
                                        class="diag-run-btn"
                                        :class="{ 'diag-run-btn--danger': cmd.danger, 'diag-run-btn--running': diagRunning === cmd.key }"
                                        :disabled="!!diagRunning"
                                        @click="runDiagCmd(selectedDeviceDetail.imei, cmd)"
                                    >
                                        <svg v-if="diagRunning === cmd.key" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="11" height="11" style="animation:spin .8s linear infinite"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
                                        <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="11" height="11"><polygon points="5 3 19 12 5 21 5 3"/></svg>
                                        {{ diagRunning === cmd.key ? 'Running…' : 'Run' }}
                                    </button>
                                </div>
                            </div>

                            <!-- Expected response reference -->
                            <div class="diag-ref">
                                <div class="diag-ref-title">
                                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="11" height="11"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
                                    Commands sent via {{ (selectedDeviceDetail?.device_type_key||'').toLowerCase().includes('lock') ? 'REST API → AWS IoT → TCP Server → Device' : 'GPRS / SMS remote management' }}
                                </div>
                            </div>

                            <!-- HHD E-Lock Troubleshooting Guide (lock devices only) -->
                            <template v-if="(selectedDeviceDetail?.device_type_key||'').toLowerCase().includes('lock')">
                                <div class="diag-ts-header">
                                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>
                                    HHD E-Lock Troubleshooting Guide
                                </div>
                                <div class="diag-ts-subtitle">Step-by-step fixes from the official HHD documentation</div>
                                <div
                                    v-for="(section, si) in ELOCK_TROUBLESHOOT"
                                    :key="si"
                                    class="diag-ts-section"
                                >
                                    <button
                                        class="diag-ts-toggle"
                                        :class="{ 'diag-ts-toggle--open': elockTsOpen === si }"
                                        @click="elockTsOpen = elockTsOpen === si ? null : si"
                                    >
                                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="11" height="11" v-html="section.icon"></svg>
                                        <span>{{ si + 1 }}. {{ section.title }}</span>
                                        <svg class="diag-ts-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="10" height="10"><polyline points="6 9 12 15 18 9"/></svg>
                                    </button>
                                    <div v-if="elockTsOpen === si" class="diag-ts-body">
                                        <div
                                            v-for="(issue, ii) in section.issues"
                                            :key="ii"
                                            class="diag-ts-issue"
                                        >
                                            <div class="diag-ts-issue-title">{{ issue.sub }}</div>
                                            <ol class="diag-ts-steps">
                                                <li v-for="(step, idx) in issue.steps" :key="idx">{{ step }}</li>
                                            </ol>
                                            <div v-if="issue.tip" class="diag-ts-tip">
                                                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="10" height="10"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
                                                <span><strong>Tip:</strong> {{ issue.tip }}</span>
                                            </div>
                                            <div v-if="issue.contact" class="diag-ts-contact">
                                                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="10" height="10"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07A19.5 19.5 0 0 1 4.69 13.5 19.79 19.79 0 0 1 1.57 4.9 2 2 0 0 1 3.54 2.72h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l.81-.81a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 21.73 17z"/></svg>
                                                <span><strong>Contact support if:</strong> {{ issue.contact }}</span>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            </template>
                        </template>
                    </div>
                </div><!-- /diagnostics panel -->

            </div><!-- /dp-panels -->
        </div>
    </Transition>

    <!-- Policy Attachment Modal -->
    <div v-if="certPolicyModal.visible" class="modal-overlay" @click.self="certPolicyModal.visible=false">
        <div class="policy-modal">
            <div class="dm-header">
                <div>
                    <div class="dm-imei">Attach IoT Policy</div>
                    <div style="font-size:12px;color:#7B8BB2;margin-top:3px">
                        Certificate: <span style="font-family:'DM Mono',monospace;font-size:11px">{{ certPolicyModal.certificate_id || certPolicyModal.certificate_arn.split('/').pop() }}</span>
                    </div>
                </div>
                <button class="dm-close" @click="certPolicyModal.visible=false">✕</button>
            </div>
            <div style="padding:20px 24px">
                <div style="font-size:12px;color:#7B8BB2;margin-bottom:6px">Device IMEI: <strong style="color:#0A0F1E">{{ certPolicyModal.imei }}</strong></div>
                <div style="font-size:12px;color:#7B8BB2;margin-bottom:16px">
                    Select an AWS IoT policy to attach to this device certificate. The policy defines what MQTT topics and actions the device is allowed to use.
                </div>

                <div v-if="certPolicyModal.loading" style="padding:24px;text-align:center;color:var(--text-3);font-size:13px">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16" style="animation:spin 1s linear infinite;margin-right:8px;vertical-align:middle"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
                    Loading policies from AWS IoT…
                </div>
                <div v-else>
                    <!-- Dropdown when policies loaded from AWS -->
                    <template v-if="certPolicyModal.policies.length">
                        <label style="font-size:12px;font-weight:600;color:#3D4A6B;display:block;margin-bottom:6px">Select Policy Version</label>
                        <select v-model="certPolicyModal.selectedPolicy" class="add-dev-input" style="width:100%;margin-bottom:8px">
                            <option value="">— Choose a policy version —</option>
                            <option v-for="p in certPolicyModal.policies" :key="p.name + p.version" :value="p.name">{{ p.label }}</option>
                        </select>
                        <div v-if="certPolicyModal.selectedPolicy" style="font-size:10.5px;color:#7B8BB2;margin-bottom:16px;font-family:'DM Mono',monospace;word-break:break-all">
                            {{ certPolicyModal.policies.find(p => p.name === certPolicyModal.selectedPolicy)?.arn }}
                        </div>
                        <div v-else style="margin-bottom:16px"></div>
                    </template>
                    <!-- Manual input fallback when policy list not available -->
                    <template v-else>
                        <div style="font-size:12px;color:#F79009;background:#FFFAEB;border:1px solid #FEC84B;border-radius:8px;padding:10px 12px;margin-bottom:14px">
                            Could not load policy list from AWS. Enter the policy name manually (e.g. <strong>IOTadmin</strong>).
                        </div>
                        <label style="font-size:12px;font-weight:600;color:#3D4A6B;display:block;margin-bottom:6px">Policy Name</label>
                        <input v-model="certPolicyModal.selectedPolicy" class="add-dev-input" placeholder="e.g. IOTadmin" style="width:100%;margin-bottom:16px" />
                    </template>

                    <div class="add-dev-actions">
                        <button class="add-dev-cancel" @click="certPolicyModal.visible=false">Cancel</button>
                        <button class="add-dev-submit" :disabled="certPolicyModal.attaching || !certPolicyModal.selectedPolicy" @click="attachPolicy">
                            <svg v-if="certPolicyModal.attaching" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14" style="animation:spin 1s linear infinite"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
                            <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
                            {{ certPolicyModal.attaching ? 'Attaching…' : 'Attach Policy' }}
                        </button>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <Toast />

    <!-- ══════════════ BULK COMMAND MODAL ══════════════ -->
    <div v-if="bulkCmdModal" class="md-overlay" @click.self="bulkCmdModal=false">
        <div class="md md--bulk">
            <div class="md-hero md-hero--amber">
                <div class="md-hero-icon">
                    <svg viewBox="0 0 24 24" fill="none" stroke="rgba(255,255,255,.9)" stroke-width="2" width="22" height="22"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
                </div>
                <div>
                    <div class="md-hero-title">Send Bulk Command</div>
                    <div class="md-hero-sub">{{ bulkCmdRows.length }} device{{ bulkCmdRows.length!==1?'s':'' }} targeted</div>
                </div>
                <button class="md-close" @click="bulkCmdModal=false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="14" height="14"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg></button>
            </div>
            <div class="md-body">
                <div class="md-section-label">Choose command</div>
                <div class="md-chip-grid">
                    <button v-for="c in BULK_COMMANDS" :key="c.key"
                        class="md-chip" :class="{ active: bulkCmdKey===c.key, danger: c.key==='engine_cut', success: c.key==='engine_allow' }"
                        @click="bulkCmdKey=c.key">{{ c.label }}</button>
                </div>
                <div class="md-section-label" style="margin-top:16px">Execution log</div>
                <div class="md-prog-list">
                    <div v-for="row in bulkCmdRows" :key="row.name" class="md-prog-row">
                        <div class="md-prog-imei">{{ row.imei }}</div>
                        <div class="md-prog-status" :class="row.status">
                            <svg v-if="row.status==='ok'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="11" height="11"><polyline points="20 6 9 17 4 12"/></svg>
                            <svg v-else-if="row.status==='fail'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="11" height="11"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                            <div v-else-if="bulkCmdRunning" class="md-micro-spin"></div>
                            <div v-else class="md-prog-dot"></div>
                            <span>{{ row.status==='ok' ? 'Sent' : row.status==='fail' ? (row.msg||'Failed') : bulkCmdRunning ? 'Sending…' : 'Queued' }}</span>
                        </div>
                    </div>
                </div>
            </div>
            <div class="md-footer">
                <button class="md-btn md-btn--ghost" @click="bulkCmdModal=false">Close</button>
                <button class="md-btn md-btn--primary" :disabled="bulkCmdRunning" @click="runBulkCmd">
                    <svg v-if="bulkCmdRunning" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13" style="animation:spin .8s linear infinite"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
                    <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
                    {{ bulkCmdRunning ? 'Running…' : 'Execute on ' + bulkCmdRows.length + ' devices' }}
                </button>
            </div>
        </div>
    </div>

    <!-- ══════════════ BULK TEMPLATE MODAL ══════════════ -->
    <div v-if="bulkTplModal" class="md-overlay" @click.self="bulkTplModal=false">
        <div class="md md--bulk">
            <div class="md-hero md-hero--purple">
                <div class="md-hero-icon">
                    <svg viewBox="0 0 24 24" fill="none" stroke="rgba(255,255,255,.9)" stroke-width="2" width="22" height="22"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><polyline points="10 9 9 9 8 9"/></svg>
                </div>
                <div>
                    <div class="md-hero-title">Apply Device Template</div>
                    <div class="md-hero-sub">{{ bulkTplRows.length }} device{{ bulkTplRows.length!==1?'s':'' }} — assigns device type</div>
                </div>
                <button class="md-close" @click="bulkTplModal=false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="14" height="14"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg></button>
            </div>
            <div class="md-body">
                <div class="md-section-label">Select template</div>
                <div class="md-chip-grid">
                    <button v-for="dt in addDeviceOptions.device_types" :key="dt.device_type_key"
                        class="md-chip" :class="{ active: bulkTplTypeKey===dt.device_type_key }"
                        @click="bulkTplTypeKey=dt.device_type_key; bulkTplTypeName=dt.device_type_name">
                        {{ dt.device_type_name }}
                    </button>
                </div>
                <div v-if="!addDeviceOptions.device_types.length" class="md-empty-note">Loading templates…</div>
                <div class="md-section-label" style="margin-top:16px">Devices</div>
                <div class="md-prog-list">
                    <div v-for="row in bulkTplRows" :key="row.name" class="md-prog-row">
                        <div class="md-prog-imei">{{ row.imei }}</div>
                        <div class="md-prog-status" :class="row.status">
                            <svg v-if="row.status==='ok'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="11" height="11"><polyline points="20 6 9 17 4 12"/></svg>
                            <svg v-else-if="row.status==='fail'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="11" height="11"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                            <div v-else-if="bulkTplRunning" class="md-micro-spin"></div>
                            <div v-else class="md-prog-dot"></div>
                            <span>{{ row.status==='ok' ? 'Applied' : row.status==='fail' ? (row.msg||'Failed') : bulkTplRunning ? 'Applying…' : 'Queued' }}</span>
                        </div>
                    </div>
                </div>
            </div>
            <div class="md-footer">
                <button class="md-btn md-btn--ghost" @click="bulkTplModal=false">{{ bulkTplDone ? 'Close' : 'Cancel' }}</button>
                <button class="md-btn md-btn--primary" :disabled="bulkTplRunning || !bulkTplTypeKey || bulkTplDone" @click="runBulkTemplate">
                    <svg v-if="bulkTplRunning" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13" style="animation:spin .8s linear infinite"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
                    {{ bulkTplRunning ? 'Applying…' : bulkTplDone ? '✓ Done' : 'Apply to ' + bulkTplRows.length + ' devices' }}
                </button>
            </div>
        </div>
    </div>

    <!-- ══════════════ BULK LIFECYCLE MODAL ══════════════ -->
    <div v-if="bulkLcModal" class="md-overlay" @click.self="bulkLcModal=false">
        <div class="md md--bulk">
            <div class="md-hero md-hero--green">
                <div class="md-hero-icon">
                    <svg viewBox="0 0 24 24" fill="none" stroke="rgba(255,255,255,.9)" stroke-width="2" width="22" height="22"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
                </div>
                <div>
                    <div class="md-hero-title">Bulk Lifecycle Change</div>
                    <div class="md-hero-sub">{{ bulkLcRows.length }} device{{ bulkLcRows.length!==1?'s':'' }} — activate, retire or flag</div>
                </div>
                <button class="md-close" @click="bulkLcModal=false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="14" height="14"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg></button>
            </div>
            <div class="md-body">
                <div class="md-section-label">Target state</div>
                <div class="md-chip-grid">
                    <button v-for="s in LIFECYCLE_STATES" :key="s"
                        class="md-chip" :class="{ active: bulkLcState===s, danger: s==='decommissioned'||s==='faulty' }"
                        @click="bulkLcState=s">
                        {{ s.charAt(0).toUpperCase()+s.slice(1) }}
                    </button>
                </div>
                <div class="md-section-label" style="margin-top:16px">Devices</div>
                <div class="md-prog-list">
                    <div v-for="row in bulkLcRows" :key="row.name" class="md-prog-row">
                        <div class="md-prog-imei">{{ row.imei }}</div>
                        <div class="md-prog-status" :class="row.status">
                            <svg v-if="row.status==='ok'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="11" height="11"><polyline points="20 6 9 17 4 12"/></svg>
                            <svg v-else-if="row.status==='fail'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="11" height="11"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                            <div v-else-if="bulkLcRunning" class="md-micro-spin"></div>
                            <div v-else class="md-prog-dot"></div>
                            <span>{{ row.status==='ok' ? 'Updated' : row.status==='fail' ? (row.msg||'Failed') : bulkLcRunning ? 'Updating…' : 'Queued' }}</span>
                        </div>
                    </div>
                </div>
            </div>
            <div class="md-footer">
                <button class="md-btn md-btn--ghost" @click="bulkLcModal=false">{{ bulkLcDone ? 'Close' : 'Cancel' }}</button>
                <button class="md-btn md-btn--primary" :disabled="bulkLcRunning || bulkLcDone || !bulkLcState" @click="runBulkLifecycle">
                    <svg v-if="bulkLcRunning" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13" style="animation:spin .8s linear infinite"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
                    {{ bulkLcRunning ? 'Updating…' : bulkLcDone ? '✓ Done' : 'Apply to ' + bulkLcRows.length + ' devices' }}
                </button>
            </div>
        </div>
    </div>

    <!-- ══════════════ BULK EXCEL IMPORT MODAL ══════════════ -->
    <div v-if="bulkImportModal" class="md-overlay" @click.self="bulkImportModal=false">
        <div class="md md--bulk md--wide">
            <div class="md-hero md-hero--blue">
                <div class="md-hero-icon">
                    <svg viewBox="0 0 24 24" fill="none" stroke="rgba(255,255,255,.9)" stroke-width="2" width="22" height="22"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
                </div>
                <div>
                    <div class="md-hero-title">Bulk Device Import</div>
                    <div class="md-hero-sub">Register up to 500 devices in one action</div>
                </div>
                <button class="md-close" @click="bulkImportModal=false; xlsxFile=null; xlsxFileError=''; bulkImportDone=false; bulkImportRunning=false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="14" height="14"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg></button>
            </div>
            <div class="md-body">
                <!-- Upload zone -->
                <div v-if="!xlsxFile && !bulkImportDone" class="csv-drop-zone" @click="xlsxFileRef?.click()" @dragover.prevent @drop.prevent="handleXlsxDrop">
                    <input ref="xlsxFileRef" type="file" accept=".xlsx" style="display:none" @change="handleXlsxFile" />
                    <div class="csv-drop-icon">
                        <svg viewBox="0 0 48 48" fill="none" width="36" height="36">
                            <rect x="8" y="6" width="32" height="38" rx="4" stroke="currentColor" stroke-width="1.8"/>
                            <path d="M16 14h16M16 20h16M16 26h10" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>
                            <circle cx="36" cy="36" r="8" fill="#3b82f6"/>
                            <path d="M33 36l2.5 2.5L39 33" stroke="white" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
                        </svg>
                    </div>
                    <div class="csv-drop-title">Drop your Excel file here</div>
                    <div class="csv-drop-sub">or click to browse · Excel (.xlsx) · required columns: <code>imei, device_type, device_type_key, company</code></div>
                    <button class="md-btn md-btn--outline" style="margin-top:10px" @click.stop="downloadCsvTemplate">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
                        Download template XLSX
                    </button>
                    <div v-if="xlsxFileError" class="csv-parse-error" style="white-space:pre-line">⚠ {{ xlsxFileError }}</div>
                </div>

                <!-- File selected — ready to submit -->
                <div v-if="xlsxFile && !bulkImportDone" class="csv-preview">
                    <div class="csv-preview-head">
                        <div class="csv-stat-pills">
                            <span class="csv-stat ok">{{ xlsxFile.name }}</span>
                            <span class="csv-stat pending">{{ (xlsxFile.size / 1024).toFixed(1) }} KB</span>
                        </div>
                        <button class="md-btn md-btn--ghost" style="padding:4px 10px;font-size:10.5px" @click="xlsxFile=null; xlsxFileError=''; xlsxFileRef && (xlsxFileRef.value='')">
                            Clear &amp; re-upload
                        </button>
                    </div>
                    <div style="display:flex;align-items:center;gap:10px;padding:20px 0 8px;color:var(--text-2)">
                        <svg viewBox="0 0 24 24" fill="none" stroke="#22c55e" stroke-width="2.5" width="18" height="18"><polyline points="20 6 9 17 4 12"/></svg>
                        <span style="font-size:13px">File ready — click <strong>Import</strong> to submit for background processing.</span>
                    </div>
                    <div v-if="xlsxFileError" class="csv-parse-error" style="margin-top:8px;white-space:pre-line">⚠ {{ xlsxFileError }}</div>
                </div>

                <div v-if="bulkImportDone" class="md-done-banner">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16"><polyline points="20 6 9 17 4 12"/></svg>
                    Import job submitted — Batch <strong>{{ bulkImportBatchId }}</strong> is processing in the background.
                    Open <strong>Import History</strong> to track progress and see per-row results.
                </div>
            </div>
            <div class="md-footer">
                <button class="md-btn md-btn--ghost" @click="bulkImportModal=false">{{ bulkImportDone ? 'Close' : 'Cancel' }}</button>
                <!-- When no file selected: act as "Choose File" trigger (never disabled).
                     When file ready: trigger actual import.
                     When running/done: disabled with status label. -->
                <button class="md-btn md-btn--primary"
                    :disabled="bulkImportRunning || bulkImportDone"
                    @click="!xlsxFile ? xlsxFileRef?.click() : runBulkImport()">
                    <svg v-if="bulkImportRunning" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13" style="animation:spin .8s linear infinite"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
                    {{ bulkImportRunning ? 'Uploading…' : bulkImportDone ? '✓ Submitted' : xlsxFile ? 'Import' : 'Choose File' }}
                </button>
            </div>
        </div>
    </div>

    <!-- ══════════════ IMPORT HISTORY MODAL ══════════════ -->
    <div v-if="showImportHistoryModal" class="md-overlay" @click.self="showImportHistoryModal=false">
        <div class="md md--wide">
            <div class="md-hero md-hero--amber">
                <div class="md-hero-icon">
                    <svg viewBox="0 0 24 24" fill="none" stroke="#f59e0b" stroke-width="2" width="22" height="22"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
                </div>
                <div>
                    <div class="md-hero-title">Import History</div>
                    <div class="md-hero-sub">Past bulk Excel device uploads</div>
                </div>
                <button class="md-close" @click="showImportHistoryModal=false">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                </button>
            </div>
            <div class="md-body" style="padding:0">
                <div v-if="importHistoryLoading" style="padding:32px;text-align:center;color:var(--text-3);font-size:13px">Loading…</div>
                <div v-else-if="!csvImportHistory.length" class="ih-empty">
                    <svg viewBox="0 0 64 64" fill="none" width="52" height="52">
                        <circle cx="32" cy="32" r="28" fill="rgba(245,158,11,.08)" stroke="rgba(245,158,11,.18)" stroke-width="1.5"/>
                        <path d="M32 20v12l7 4" stroke="#f59e0b" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                        <circle cx="32" cy="32" r="12" stroke="rgba(245,158,11,.4)" stroke-width="1.5" fill="none"/>
                    </svg>
                    <div class="ih-empty-title">No imports yet</div>
                    <div class="ih-empty-sub">Your bulk Excel upload history will appear here</div>
                    <button class="md-btn md-btn--primary" style="margin-top:8px" @click="showImportHistoryModal=false; bulkImportModal=true; xlsxFile=null; xlsxFileError=''; bulkImportDone=false">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
                        Start First Import
                    </button>
                </div>
                <div v-else class="ih-list">
                    <div v-for="(entry, idx) in csvImportHistory" :key="idx">
                        <div class="ih-row">
                            <div class="ih-row-left">
                                <div class="ih-icon"
                                    :class="entry.status==='Completed' ? 'ih-icon--ok' : entry.status==='Failed' ? 'ih-icon--fail' : entry.status==='In Progress' ? 'ih-icon--warn' : 'ih-icon--warn'">
                                    <svg v-if="entry.status==='Completed'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="13" height="13"><polyline points="20 6 9 17 4 12"/></svg>
                                    <svg v-else-if="entry.status==='Failed'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="13" height="13"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
                                    <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" width="13" height="13"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>
                                </div>
                                <div class="ih-row-info">
                                    <div class="ih-row-filename">{{ entry.name }}</div>
                                    <div class="ih-row-date">{{ entry.uploaded_on ? new Date(entry.uploaded_on).toLocaleString() : '—' }}</div>
                                </div>
                            </div>
                            <div class="ih-row-right">
                                <span class="ih-badge ih-badge--ok">{{ entry.valid_rows }} ok</span>
                                <span v-if="entry.invalid_rows > 0" class="ih-badge ih-badge--fail">{{ entry.invalid_rows }} failed</span>
                                <span class="ih-badge ih-badge--total">{{ entry.total_rows }} total</span>
                                <span class="ih-badge" :class="entry.status==='Completed'?'ih-badge--ok':entry.status==='Failed'?'ih-badge--fail':'ih-badge--total'">{{ entry.status }}</span>
                                <button v-if="entry.status==='Failed' || entry.invalid_rows > 0"
                                    class="assign-btn" style="font-size:11px;padding:2px 8px"
                                    @click="toggleHistoryDetails(entry.name)">
                                    {{ expandedHistoryRow===entry.name ? 'Hide' : 'Details' }}
                                </button>
                            </div>
                        </div>
                        <!-- Error detail panel -->
                        <div v-if="expandedHistoryRow===entry.name" style="background:rgba(239,68,68,.06);border-left:3px solid #ef4444;margin:0 12px 8px;padding:10px 12px;border-radius:0 6px 6px 0;font-size:12px">
                            <div v-if="historyRowLoading===entry.name" style="color:#94a3b8">Loading details…</div>
                            <template v-else>
                                <div v-if="entry.error_message" style="color:#ef4444;margin-bottom:6px;font-weight:600">{{ entry.error_message }}</div>
                                <template v-if="historyRowDetails[entry.name]?.length">
                                    <div v-for="(row, ri) in historyRowDetails[entry.name].filter((r:any) => r.status==='Failed' || r.row_error)" :key="ri"
                                        style="display:flex;gap:8px;padding:4px 0;border-bottom:1px solid rgba(239,68,68,.12);color:#fca5a5">
                                        <span style="color:#94a3b8;min-width:28px">R{{ row.row_no ?? (ri+1) }}</span>
                                        <span style="color:#e2e8f0;flex:1">{{ row.document_name || '—' }}</span>
                                        <span style="flex:2">{{ row.row_error || 'Unknown error' }}</span>
                                    </div>
                                    <div v-if="!historyRowDetails[entry.name].filter((r:any) => r.status==='Failed' || r.row_error).length"
                                        style="color:#94a3b8">All rows processed successfully.</div>
                                </template>
                                <div v-else style="color:#94a3b8">No row-level details available for this batch.</div>
                            </template>
                        </div>
                    </div>
                </div>
            </div>
            <div class="md-footer">
                <button class="md-btn md-btn--ghost" style="margin-right:auto" @click="loadImportHistory">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12" :style="importHistoryLoading?'animation:spin .8s linear infinite':''"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
                    Refresh
                </button>
                <button class="md-btn md-btn--ghost" @click="showImportHistoryModal=false">Close</button>
                <button class="md-btn md-btn--primary" @click="showImportHistoryModal=false; bulkImportModal=true; xlsxFile=null; xlsxFileError=''; bulkImportDone=false">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="13" height="13"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
                    New Import
                </button>
            </div>
        </div>
    </div>

</template>

<script setup lang="ts">
function refDeviceImage(key: string) { const files: Record<string,string> = {gps:'gps',fuel:'fuel',tpms:'tpms',can:'can-small',dashcam:'camera-small',cam:'camera-small',elock:'lock',lock:'lock'}; const f=files[String(key).toLowerCase()]; return f ? '/hauloop-ui/assets/'+f+'.webp' : ''; }

import { ref, computed, watch, onMounted, onUnmounted, nextTick, reactive } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { register } from 'vue-advanced-chat';
import CommonTable from '@/components/CommonTable.vue';

// ── Theme ────────────────────────────────────────────────────
const themeMode = ref<'dark'|'light'>(
    (localStorage.getItem('fleeta_theme') as 'dark'|'light') ?? 'dark'
);
function toggleTheme() {
    themeMode.value = themeMode.value === 'dark' ? 'light' : 'dark';
    localStorage.setItem('fleeta_theme', themeMode.value);
}

const heroBannerCollapsed = ref(false);
function onCentreScroll(e: Event) {
    // Keep hero banner stable during scroll to prevent height jitter / filter bar flickering
}
register();
import Toast from 'primevue/toast';
import { deviceService } from '@/domains/fleeta/services/device.service';
import { apiClient } from '@/core/api/apiClient';
import { getUrl } from '@/core/api/endpointBuilder';
import { API_ENDPOINTS, ResourceName } from '@/core/api/apiSchema';
import { useToastMessage } from '@/composables/useToastMessage';
import { useAuthStore } from '@/core/auth/stores/auth.store';

// ── Clock ──────────────────────────────────────────────────
const currentTime = ref('--:--:--');
let clockTimer: ReturnType<typeof setInterval>;

function updateClock() {
    const now = new Date();
    currentTime.value = [now.getHours(), now.getMinutes(), now.getSeconds()]
        .map(n => String(n).padStart(2, '0')).join(':');
}

// ── Icons (shared) ─────────────────────────────────────────
const configIcon  = `<circle cx="12" cy="12" r="3"/><path d="M19.07 4.93l-1.41 1.41M4.93 4.93l1.41 1.41M12 2v2M12 20v2M2 12H4M20 12h2"/>`;
const cmdIcon     = `<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>`;
const historyIcon = `<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>`;
const infoIcon    = `<circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>`;
const scanIcon    = `<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>`;

const { showSuccess, showError, showInfo } = useToastMessage();

// ── State ──────────────────────────────────────────────────
const isLoading     = ref(true);
const devicesLoading = ref(false);
const fleetMeta     = ref({ vehicleCount: 0, deviceCount: 0 });
const summary       = ref({ online: 0, warning: 0, offline: 0, faulty: 0 });
const showRibbon    = ref(false);
const ribbonAlert   = ref<any>(null);
const vehicles      = ref<any[]>([]);
const selectedVehicle = ref<any>(null);
const recentAlerts  = ref<any[]>([]);
const topDevices    = ref<any[]>([]);
const obdDevice     = ref<any>(null);

// ── Device-centric filter state ────────────────────────────
const deviceStatusFilter   = ref<'all'|'online'|'warning'|'offline'|'faulty'>('all');
const deviceTypeFilter     = ref<string>('all');
const deviceVehicleFilter  = ref<string | null>(null);
const vehicleTypeFilter    = ref<string | null>(null);

// Map vehicle name → vehicle_type for O(1) lookup during filter
const vehicleTypeMap = computed<Record<string, string>>(() => {
    const map: Record<string, string> = {};
    for (const v of vehiclesRaw.value) {
        if (v.name && v.vehicle_type) map[v.name] = v.vehicle_type;
    }
    for (const d of allDevicesFlat.value) {
        if (d.vehicle && d.vehicle_type && !map[d.vehicle]) {
            map[d.vehicle] = d.vehicle_type;
        }
    }
    return map;
});

const DEFAULT_VEHICLE_ICON = '<rect x="1" y="3" width="15" height="13" rx="2"/><path d="M16 8h4l3 3v5h-7V8z"/><circle cx="5.5" cy="18.5" r="2.5"/><circle cx="18.5" cy="18.5" r="2.5"/>';

const VEHICLE_TYPE_META: Record<string, { label: string; icon: string }> = {
    'TRUCK-20FT':   { label: '20ft Truck', icon: DEFAULT_VEHICLE_ICON },
    heavy_truck:    { label: 'Heavy',     icon: DEFAULT_VEHICLE_ICON },
    light_van:      { label: 'Light Van', icon: '<rect x="2" y="6" width="18" height="11" rx="2"/><path d="M2 11h18"/><circle cx="7" cy="19" r="2"/><circle cx="17" cy="19" r="2"/>' },
    passenger_bus:  { label: 'Bus',       icon: '<rect x="2" y="4" width="20" height="14" rx="2"/><path d="M2 8h20"/><path d="M2 12h20"/><circle cx="7" cy="20" r="2"/><circle cx="17" cy="20" r="2"/>' },
    pickup:         { label: 'Pickup',    icon: '<path d="M5 17H3a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11a2 2 0 0 1 2 2v3"/><rect x="9" y="11" width="14" height="10" rx="1"/>' },
    other:          { label: 'Other',     icon: '<rect x="2" y="7" width="20" height="14" rx="2"/><circle cx="7" cy="21" r="2"/><circle cx="17" cy="21" r="2"/>' },
};

const vehicleTypeOptions = computed(() => {
    // Count devices per vehicle type
    const counts: Record<string, number> = {};
    for (const d of allDevicesFlat.value) {
        if (!d.vehicle) continue;
        const vtype = vehicleTypeMap.value[d.vehicle] || d.vehicle_type;
        if (vtype) counts[vtype] = (counts[vtype] ?? 0) + 1;
    }
    return Object.entries(counts)
        .map(([key, count]) => ({
            key,
            count,
            label: VEHICLE_TYPE_META[key]?.label ?? key.replace(/_/g, ' '),
            icon:  VEHICLE_TYPE_META[key]?.icon  ?? DEFAULT_VEHICLE_ICON,
        }))
        .sort((a, b) => b.count - a.count);
});
const deviceSearch         = ref('');
const deviceViewMode       = ref<'grid'|'list'>('grid');

// Icon per backend device_type_key — falls back to a generic chip icon for any
// type configured server-side that doesn't have a bespoke icon here yet.
const DEVICE_TYPE_ICONS: Record<string, string> = {
    gps:  `<path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5c-1.38 0-2.5-1.12-2.5-2.5s1.12-2.5 2.5-2.5 2.5 1.12 2.5 2.5-1.12 2.5-2.5 2.5z"/>`,
    obd:  `<rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 7V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v2"/>`,
    lock: `<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>`,
    fuel: `<line x1="3" y1="22" x2="21" y2="22"/><rect x="4" y="9" width="16" height="13" rx="1"/>`,
    cam:  `<path d="M23 7l-7 5 7 5V7z"/><rect x="1" y="5" width="15" height="14" rx="2"/>`,
    can:  `<rect x="2" y="7" width="20" height="14" rx="2"/><polyline points="16 2 12 6 8 2"/>`,
    tpms: `<path d="m12 14 4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/>`,
    temp: `<path d="M14 14.76V3.5a2.5 2.5 0 0 0-5 0v11.26a4.5 4.5 0 1 0 5 0z"/>`,
};
const DEFAULT_TYPE_ICON = `<rect x="2" y="7" width="20" height="14" rx="2"/>`;

// Sourced from the backend's configured Device Type list (same data that
// powers the Add Device onboarding form) instead of a hardcoded snapshot —
// so new types (e.g. TPMS) show up here automatically once added server-side.
const deviceTypes = computed(() => {
    const fromApi = (addDeviceOptions.value.device_types ?? []).map(dt => ({
        key: dt.device_type_key,
        label: dt.device_type_name,
        icon: DEVICE_TYPE_ICONS[dt.device_type_key] ?? DEFAULT_TYPE_ICON,
    }));
    if (fromApi.length > 0) return fromApi;
    return [
        { key: 'gps',  label: 'GPS Tracker',           icon: DEVICE_TYPE_ICONS.gps },
        { key: 'tpms', label: 'Tyre Pressure Monitor', icon: DEVICE_TYPE_ICONS.tpms },
        { key: 'fuel', label: 'Fuel Sensor',           icon: DEVICE_TYPE_ICONS.fuel },
        { key: 'temp', label: 'Temperature Sensor',    icon: DEVICE_TYPE_ICONS.temp },
        { key: 'lock', label: 'Smart Lock',            icon: DEVICE_TYPE_ICONS.lock },
    ];
});

const awsTableColumns = [
    { field: 'thing_name',      header: 'Device ID',          style: { minWidth: '200px' } },
    { field: 'imei',            header: 'Device IMEI',        style: { minWidth: '160px' } },
    { field: 'fleet_status',    header: 'Device Status',      filter: false, sortable: false, style: { minWidth: '140px' } },
    { field: 'aws_actions',     header: 'Actions',            filter: false, sortable: false, style: { minWidth: '180px', textAlign: 'right' } },
    { field: 'last_updated_at', header: 'Last Updated Date',  filter: false, sortable: true,  style: { minWidth: '160px' } },
];

const awsDevicesTable = computed(() =>
    awsDevices.value.map(d => {
        // Backend normally normalizes these (thing_name/imei/registered), but
        // fall back to the raw AWS ListThings shape (thingName only) so the
        // table still renders if that merge step is ever skipped upstream.
        const thing_name = d.thing_name ?? d.thingName ?? d.name ?? '';
        return {
            ...d,
            thing_name,
            // AWS thing name IS the IMEI in this deployment (same rule the backend uses)
            imei:            d.imei ?? d.attributes?.imei ?? thing_name,
            fleet_status:    d.registered ? 'registered' : 'not_imported',
            last_updated_at: d.modified ?? d.creation ?? null,
        };
    })
);

const deviceTableColumns = [
    { field: 'imei',                 header: 'IMEI',               style: { minWidth: '180px' } },
    { field: 'type_label',           header: 'Type',               filter: false, sortable: true,  style: { minWidth: '120px' } },
    { field: 'vendor',               header: 'Vendor / Model',     filter: false, sortable: true,  style: { minWidth: '150px' } },
    { field: 'health_status',        header: 'Health',             filter: false, sortable: true,  style: { minWidth: '110px' } },
    { field: 'warranty_expiry_date', header: 'Warranty / Expiry',  filter: false, sortable: true,  style: { minWidth: '140px' } },
    { field: 'telemetry_summary',    header: 'Live Reading',       filter: false, sortable: false, style: { minWidth: '150px' } },
    { field: 'lifespan_status',      header: 'Lifespan',           filter: false, sortable: true,  style: { minWidth: '110px' } },
    { field: 'vehicle_label',        header: 'Vehicle',            style: { minWidth: '160px' } },
    { field: 'vehicle_reg',          header: 'Reg No.',            style: { minWidth: '120px' } },
    { field: 'status',               header: 'Status',             filter: false, sortable: false, style: { minWidth: '110px' } },
    { field: 'lifecycle_state',      header: 'State',              filter: false, sortable: true,  style: { minWidth: '100px' } },
    { field: 'last_seen',            header: 'Last Seen',          filter: false, sortable: false, style: { minWidth: '130px' } },
    // Use Frappe standard field names so CommonTable's AUDIT_COLUMNS auto-append is skipped (no duplicates)
    { field: 'owner',                header: 'Created By',         filter: false, sortable: true,  style: { minWidth: '130px' } },
    { field: 'creation',             header: 'Created At',         filter: false, sortable: true,  style: { minWidth: '140px' } },
    { field: 'actions',              header: 'Action',             filter: false, sortable: false, style: { minWidth: '140px', textAlign: 'right' } },
];

function isDeviceTank2(d: any): boolean {
    if (!d) return false;
    if (d.tank === 2 || d.tank === '2' || d._isTank2 === true || d.is_tank2 === true) return true;
    const snap = (typeof d.connectivity?.telemetry_snapshot === 'string'
        ? (()=>{ try { return JSON.parse(d.connectivity.telemetry_snapshot); } catch(e){ return {}; } })()
        : d.connectivity?.telemetry_snapshot) || {};
    if (snap.tank === 2 || snap.tank === '2' || snap.is_tank2 === true) return true;
    const imei = String(d.imei || '').trim();
    if (imei.endsWith('-T2') || imei.includes('TANK2') || imei.endsWith('_T2') || imei.includes('T2') || imei === '26065400') return true;
    const name = String(d.name || d.id || '').trim();
    if (name.includes('0033') || name.endsWith('-T2')) return true;
    const notes = String(d.notes || '').toLowerCase();
    if (notes.includes('tank 2') || notes.includes('tank2') || notes.includes('reefer') || notes.includes('secondary')) return true;
    const model = String(d.vendor_model || d.model || '').toLowerCase();
    if (model.includes('tank 2') || model.includes('reefer') || model.includes('secondary')) return true;
    const type = String(d.type || d.type_label || d._typeName || d.device_type_name || '').toLowerCase();
    if (type.includes('tank 2') || type.includes('reefer') || type.includes('secondary')) return true;
    return false;
}

const filteredDevicesTable = computed(() =>
    filteredDevices.value.map(d => {
        const shadowTs = shadowTsMap.value[d.imei];
        const lastSeenMs = shadowTs ?? (d.connectivity?.last_heartbeat_at
            ? new Date(d.connectivity.last_heartbeat_at).getTime()
            : d.last_heartbeat_at
                ? new Date(d.last_heartbeat_at).getTime()
                : null);
        const snap = (typeof d.connectivity?.telemetry_snapshot === 'string'
            ? (()=>{ try { return JSON.parse(d.connectivity.telemetry_snapshot); } catch(e){ return {}; } })()
            : d.connectivity?.telemetry_snapshot) || {};
        let teleSummary = '—';
        if (d.device_type_key === 'gps') {
            const spd = d.connectivity?.last_speed_kmh ?? snap.speed ?? 0;
            teleSummary = `${spd} km/h · ${Math.round(d.battery_health_percent ?? snap.battery_level ?? 100)}% bat`;
        } else if (d.device_type_key === 'temp') {
            const t = snap.temp_c ?? snap.temperature ?? snap.dallas_temperature_1;
            teleSummary = t != null ? `${t}°C` : '—';
        } else if (d.device_type_key === 'fuel') {
            const isTank2 = isDeviceTank2(d);
            const fl = isTank2
                ? (snap.reefer_fuel_level_liters ?? snap.lls2_fuel_level ?? snap.fuel_level_2 ?? snap.fuel_level_liters ?? snap.fuel_level)
                : (snap.fuel_level_liters ?? snap.fuel_level);
            const fp = isTank2 ? (snap.reefer_fuel_level_percent ?? snap.fuel_pct) : (snap.fuel_level_percent ?? snap.fuel_pct);
            teleSummary = fl != null ? `${fl} L (${fp != null ? Math.round(fp) : 0}%)` : '—';
        } else if (d.device_type_key === 'tpms') {
            const count = Array.isArray(snap.tpms_data) ? snap.tpms_data.length : 0;
            teleSummary = count > 0 ? `${count} BLE Sensors` : (snap.tire_pressure ? `${snap.tire_pressure} PSI` : '—');
        }

        return {
            ...d,
            type_label:           d.device_type_key === 'fuel' ? (isDeviceTank2(d) ? 'Fuel Sensor (Tank 2 / Secondary)' : (d.vehicle ? 'Fuel Sensor (Tank 1 / Primary)' : 'Fuel Level Sensor')) : typeLabel(d.device_type_key),
            vendor:               d.vendor || d.vendor_model || '—',
            vendor_model:         d.vendor_model || '',
            health_status:        d.health_status || 'Healthy',
            warranty_expiry_date: d.warranty_expiry_date || d.warranty_expiry || '—',
            end_of_life_date:     d.end_of_life_date || '—',
            telemetry_summary:    teleSummary,
            lifespan_status:      d.lifespan_status || 'Active',
            status:               deviceStatus(d),
            last_seen:            lastSeenMs ? new Date(lastSeenMs).toISOString() : null,
            // Frappe standard audit fields — keep original names to match deviceTableColumns
            owner:       d.owner       ?? null,
            creation:    d.creation    ?? null,
            modified_by: d.modified_by ?? null,
            modified:    d.modified    ?? null,
        };
    })
);

const filteredDevices = computed(() => {
    let list = expandedDevicesFlat.value;
    if (deviceStatusFilter.value !== 'all') {
        list = list.filter(d => deviceStatus(d).toLowerCase() === deviceStatusFilter.value);
    }
    if (deviceTypeFilter.value !== 'all') {
        list = list.filter(d => d.device_type_key === deviceTypeFilter.value);
    }
    if (deviceVehicleFilter.value === '__unassigned__') {
        list = list.filter(d => !d.vehicle);
    } else if (deviceVehicleFilter.value) {
        list = list.filter(d => d.vehicle === deviceVehicleFilter.value);
    }
    if (vehicleTypeFilter.value) {
        list = list.filter(d => {
            if (!d.vehicle) return false;
            return vehicleTypeMap.value[d.vehicle] === vehicleTypeFilter.value;
        });
    }
    if (deviceSearch.value.trim()) {
        const q = deviceSearch.value.trim().toLowerCase();
        list = list.filter(d =>
            d.imei?.toLowerCase().includes(q) ||
            formatDisplayImei(d.imei).toLowerCase().includes(q) ||
            d.aws_thing_name?.toLowerCase().includes(q) ||
            d.vehicle_reg?.toLowerCase().includes(q) ||
            d.vehicle_label?.toLowerCase().includes(q)
        );
    }
    return list;
});

const hasActiveFilters = computed(() =>
    deviceStatusFilter.value !== 'all' || deviceTypeFilter.value !== 'all' ||
    !!deviceVehicleFilter.value || !!vehicleTypeFilter.value || !!deviceSearch.value.trim()
);

const scopedDevicesForSummary = computed(() => {
    let list = expandedDevicesFlat.value;
    if (deviceTypeFilter.value !== 'all') {
        list = list.filter(d => d.device_type_key === deviceTypeFilter.value);
    }
    if (deviceVehicleFilter.value === '__unassigned__') {
        list = list.filter(d => !d.vehicle);
    } else if (deviceVehicleFilter.value) {
        list = list.filter(d => d.vehicle === deviceVehicleFilter.value);
    }
    if (vehicleTypeFilter.value) {
        list = list.filter(d => {
            if (!d.vehicle) return false;
            return vehicleTypeMap.value[d.vehicle] === vehicleTypeFilter.value;
        });
    }
    if (deviceSearch.value.trim()) {
        const q = deviceSearch.value.trim().toLowerCase();
        list = list.filter(d =>
            d.imei?.toLowerCase().includes(q) ||
            formatDisplayImei(d.imei).toLowerCase().includes(q) ||
            d.aws_thing_name?.toLowerCase().includes(q) ||
            d.vehicle_reg?.toLowerCase().includes(q) ||
            d.vehicle_label?.toLowerCase().includes(q)
        );
    }
    return list;
});

const heroSummary = computed(() => {
    const isFiltered = (
        deviceTypeFilter.value !== 'all' ||
        !!vehicleTypeFilter.value ||
        !!deviceVehicleFilter.value ||
        !!deviceSearch.value.trim()
    );

    if (isFiltered) {
        const devs = scopedDevicesForSummary.value;
        const total = devs.length;
        let online = 0, warning = 0, offline = 0, faulty = 0;
        for (const d of devs) {
            const st = deviceStatus(d).toLowerCase();
            if (st === 'online') online++;
            else if (st === 'warning') warning++;
            else if (st === 'faulty') faulty++;
            else offline++;
        }
        const healthScore = total > 0 ? Math.round((online / total) * 100) : 0;
        const uptimePct = total > 0 ? Math.round((online / total) * 100) : 0;
        return { total, online, warning, offline, faulty, healthScore, uptimePct };
    }

    const total = fleetMeta.value.deviceCount || (summary.value.online + summary.value.warning + summary.value.offline + summary.value.faulty);
    const online = summary.value.online ?? 0;
    const warning = summary.value.warning ?? 0;
    const offline = summary.value.offline ?? 0;
    const faulty = summary.value.faulty ?? 0;
    const healthScore = total > 0 ? Math.round((online / total) * 100) : 0;
    const uptimePct = total > 0 ? Math.round((online / total) * 100) : 0;
    return { total, online, warning, offline, faulty, healthScore, uptimePct };
});

const _statusLabels: Record<string, string> = { online: 'Online', warning: 'Warning', offline: 'Offline', faulty: 'Faulty', inactive: 'Inactive', provisioned: 'Provisioned' };

function dcardIllustration(typeKey: string): string {
    const m: Record<string, string> = {
        gps: `<path d="M24 5 C16.8 5 11 10.8 11 18 C11 28.5 24 43 24 43 C24 43 37 28.5 37 18 C37 10.8 31.2 5 24 5 Z"
                    stroke="currentColor" stroke-width="2.4" fill="none" stroke-linejoin="round"/>
              <circle cx="24" cy="18" r="5.5" fill="currentColor"/>
              <ellipse cx="24" cy="18" rx="20" ry="5" stroke="currentColor" stroke-width="1.3" fill="none" stroke-dasharray="3 2.8" opacity=".38" transform="rotate(15 24 18)"/>`,
        lock: `<rect x="11" y="22" width="26" height="20" rx="4" stroke="currentColor" stroke-width="2" fill="none"/>
               <path d="M16 22v-6a8 8 0 0 1 16 0v6" stroke="currentColor" stroke-width="2" fill="none" stroke-linecap="round"/>
               <circle cx="24" cy="32" r="3" fill="currentColor"/>
               <line x1="24" y1="35" x2="24" y2="38" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
               <path d="M20 15 Q24 11 28 15" stroke="currentColor" stroke-width="1.5" fill="none" stroke-linecap="round" opacity=".6"/>`,
        obd:  `<rect x="8" y="15" width="32" height="22" rx="3" stroke="currentColor" stroke-width="2" fill="none"/>
               <rect x="14" y="10" width="20" height="7" rx="2" stroke="currentColor" stroke-width="1.5" fill="none"/>
               <circle cx="16" cy="25" r="2" fill="currentColor"/>
               <circle cx="24" cy="25" r="2" fill="currentColor"/>
               <circle cx="32" cy="25" r="2" fill="currentColor"/>
               <circle cx="20" cy="31" r="2" fill="currentColor"/>
               <circle cx="28" cy="31" r="2" fill="currentColor"/>`,
        cam:  `<rect x="5" y="17" width="24" height="16" rx="3" stroke="currentColor" stroke-width="2" fill="none"/>
               <path d="M29 21 L43 14 L43 34 L29 27 Z" stroke="currentColor" stroke-width="2" fill="none" stroke-linejoin="round"/>
               <circle cx="15" cy="25" r="3" stroke="currentColor" stroke-width="1.5" fill="none"/>`,
        fuel: `<rect x="13" y="14" width="18" height="26" rx="4" stroke="currentColor" stroke-width="2" fill="none"/>
               <path d="M17 14 L17 10 L27 10 L27 14" stroke="currentColor" stroke-width="1.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>
               <path d="M25 32 Q25 38 22 38 Q17 38 17 34 Q17 30 20 28 L24 23 Z" fill="currentColor" opacity=".4"/>
               <line x1="31" y1="22" x2="35" y2="22" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>
               <line x1="31" y1="28" x2="35" y2="28" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>`,
        can:  `<circle cx="24" cy="12" r="4" stroke="currentColor" stroke-width="2" fill="none"/>
               <circle cx="11" cy="34" r="4" stroke="currentColor" stroke-width="2" fill="none"/>
               <circle cx="37" cy="34" r="4" stroke="currentColor" stroke-width="2" fill="none"/>
               <line x1="21" y1="15" x2="14" y2="30" stroke="currentColor" stroke-width="1.5"/>
               <line x1="27" y1="15" x2="34" y2="30" stroke="currentColor" stroke-width="1.5"/>
               <line x1="15" y1="34" x2="33" y2="34" stroke="currentColor" stroke-width="1.5"/>`,
        tpms: `<circle cx="24" cy="24" r="16" stroke="currentColor" stroke-width="2" fill="none"/>
               <circle cx="24" cy="24" r="9" stroke="currentColor" stroke-width="1.5" fill="none" opacity=".5"/>
               <path d="M24 16 L28 24 L24 26 L20 24 Z" fill="currentColor"/>`,
        temp: `<path d="M24 8 a4 4 0 0 0 -4 4 v15.2 a7 7 0 1 0 8 0 V12 a4 4 0 0 0 -4 -4 z" stroke="currentColor" stroke-width="2" fill="none"/>
               <circle cx="24" cy="34" r="3.5" fill="currentColor"/>
               <line x1="24" y1="20" x2="24" y2="30" stroke="currentColor" stroke-width="2.2"/>`,
    };
    return m[typeKey] ?? `<rect x="8" y="10" width="32" height="28" rx="4" stroke="currentColor" stroke-width="2" fill="none"/>
                          <line x1="8" y1="19" x2="4" y2="19" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                          <line x1="8" y1="25" x2="4" y2="25" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                          <line x1="40" y1="19" x2="44" y2="19" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                          <line x1="40" y1="25" x2="44" y2="25" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
                          <circle cx="24" cy="24" r="6" stroke="currentColor" stroke-width="1.5" fill="none"/>`;
}

function formatDisplayImei(val: any): string {
    if (!val) return '—';
    const s = String(val).trim();
    if (s.toLowerCase().startsWith('0x')) {
        return s.slice(2);
    }
    return s;
}

function buildDeviceCard(d: any) {
    const conn = d.connectivity ?? {};
    const snap = (typeof conn.telemetry_snapshot === 'string'
        ? (()=>{ try { return JSON.parse(conn.telemetry_snapshot); } catch(e){ return {}; } })()
        : conn.telemetry_snapshot) || {};
    const status = deviceStatus(d).toLowerCase();
    const ci = connInfo(conn);
    const isTank2 = d.device_type_key === 'fuel' && isDeviceTank2(d);
    const isTank1 = d.device_type_key === 'fuel' && !isTank2;
    const typeNm = d.device_type_key === 'fuel'
        ? (isTank2 ? 'Fuel Sensor (Tank 2 / Secondary)' : (d.vehicle ? 'Fuel Sensor (Tank 1 / Primary)' : 'Fuel Level Sensor'))
        : typeLabel(d.device_type_key);
    const rawTemp = isTank2
        ? (snap.reefer_fuel_temp ?? snap.lls2_temperature ?? snap.fuel_temperature_2 ?? snap.fuel_temp ?? snap.temp_c)
        : (snap.fuel_temp ?? snap.fuel_temperature ?? snap.temp_c ?? snap.temperature ?? snap.dallas_temperature_1);
    const cleanTemp = rawTemp != null ? Number(Number(rawTemp).toFixed(1)) : null;
    const rawFuel = isTank2
        ? (snap.reefer_fuel_level_liters ?? snap.lls2_fuel_level ?? snap.fuel_level_2 ?? snap.fuel_level_liters ?? snap.fuel_level)
        : (snap.fuel_level_liters ?? snap.fuel_level ?? snap.analog_input_1 ?? snap.ul202_02_fuel_level);
    const cleanFuel = rawFuel != null ? Number(Number(rawFuel).toFixed(1)) : null;
    const fuelPct = isTank2
        ? (snap.reefer_fuel_level_percent ?? snap.fuel_pct ?? null)
        : (snap.fuel_level_percent ?? snap.fuel_pct ?? null);
    if (d.device_type_key === 'fuel' && (status === 'online' || conn.protocol === 'wired')) {
        ci.quality = 'strong';
        ci.label = 'Wired · Sensor';
        ci.bars = [true, true, true, true];
    }
    return {
        ...d,
        _displayImei: formatDisplayImei(d.imei),
        _status: status,
        _statusLabel: _statusLabels[status] ?? status,
        _typeName: typeNm,
        _isTank2: isTank2,
        _isTank1: isTank1,
        tank: isTank2 ? 2 : 1,
        _signal: conn.signal_strength ?? 0,
        _speed: conn.last_speed_kmh ?? snap.speed ?? null,
        _battery: d.battery_health_percent ?? snap.battery_level ?? null,
        _temp: cleanTemp,
        _fuel: cleanFuel,
        _fuelPct: fuelPct != null ? Math.round(fuelPct) : null,
        _tpmsCount: Array.isArray(snap.tpms_data) ? snap.tpms_data.length : null,
        _pressure: snap.tire_pressure ?? snap.tyre_pressure ?? null,
        _health: d.health_status ?? 'Healthy',
        _warranty: d.warranty_expiry_date ?? d.warranty_expiry ?? null,
        _lastSeen: relativeTime(conn.last_heartbeat_at),
        _offlineDuration: offlineDuration(d),
        _connQuality: ci.quality,
        _signalBars: ci.bars,
    };
}

const filteredDevicesDisplay = computed(() => filteredDevices.value.map(buildDeviceCard));

// Grouped from the backend's own vehicle→device mapping (get_vehicles_with_devices,
// which queries Fleet Device.vehicle against TMS Vehicle Master directly) rather than
// re-deriving it client-side from each device's own .vehicle field — that field can be
// stale (e.g. still pointing at an old pre-TMS "Fleet Vehicle" record), which silently
// dumped every device into Unassigned regardless of its real assignment.
// By Vehicle only shows devices actually attached to a vehicle — unassigned
// devices belong in the All Devices tab (or Spare Pool), not here.
const vehicleGroups = computed(() => {
    const groups: Record<string, { key: string; reg: string; label: string; devices: any[]; requiredDevices: any[] }> = {};
    const deviceByName = new Map(expandedDevicesFlat.value.map(d => [d.name, d]));
    const hasFilter = hasActiveFilters.value;
    const typeFilter = deviceTypeFilter.value;
    const statusFilter = deviceStatusFilter.value;
    const vTypeFilter = vehicleTypeFilter.value;
    const searchQ = deviceSearch.value.trim().toLowerCase();

    vehiclesRaw.value.forEach((v: any) => {
        // Vehicle type filter
        if (vTypeFilter && v.vehicle_type !== vTypeFilter) return;

        // Specific vehicle filter
        if (deviceVehicleFilter.value && deviceVehicleFilter.value !== '__unassigned__' && v.name !== deviceVehicleFilter.value) {
            return;
        }

        let vehicleDevices: any[] = [];
        (v.devices ?? []).forEach((vd: any) => {
            const real = deviceByName.get(vd.name);
            if (!real) return;
            vehicleDevices.push(real);
            // Carry along any synthetic sensor entries if present
            expandedDevicesFlat.value
                .filter(d => d._synthetic && d._parentName === real.name)
                .forEach(syn => vehicleDevices.push(syn));
        });

        // Apply device type filter
        if (typeFilter !== 'all') {
            vehicleDevices = vehicleDevices.filter(d => d.device_type_key === typeFilter);
        }

        // Apply device status filter
        if (statusFilter !== 'all') {
            vehicleDevices = vehicleDevices.filter(d => deviceStatus(d).toLowerCase() === statusFilter);
        }

        // Apply search query
        if (searchQ) {
            const vMatches = (v.registration_no?.toLowerCase().includes(searchQ) || v.label?.toLowerCase().includes(searchQ) || v.name?.toLowerCase().includes(searchQ));
            if (!vMatches) {
                vehicleDevices = vehicleDevices.filter(d =>
                    d.imei?.toLowerCase().includes(searchQ) ||
                    formatDisplayImei(d.imei).toLowerCase().includes(searchQ) ||
                    d.aws_thing_name?.toLowerCase().includes(searchQ)
                );
            }
        }

        const requiredDevices = v.required_devices ?? [];

        // If filters are active, only show vehicles that have matching devices
        if (hasFilter) {
            if (!vehicleDevices.length) return;
        } else {
            // Keep a vehicle visible even with zero devices if its type has applicable device slots
            if (!vehicleDevices.length && !requiredDevices.length) return;
        }

        groups[v.name] = {
            key: v.name,
            reg: v.registration_no ?? '',
            label: v.label || v.registration_no || v.name,
            devices: vehicleDevices.map(buildDeviceCard),
            requiredDevices,
        };
    });

    return Object.values(groups);
});

const openVehicleSections = ref<Set<string>>(new Set(['__all__']));
function toggleVehicleSection(key: string) {
    const s = new Set(openVehicleSections.value);
    if (s.has('__all__')) {
        vehiclesRaw.value.forEach((v: any) => s.add(v.name));
        s.delete('__all__');
        s.delete(key);
    } else if (s.has(key)) {
        s.delete(key);
    } else {
        s.add(key);
    }
    openVehicleSections.value = s;
}

async function switchToByVehicle() {
    centreView.value = 'devices';
    if (!vehiclesRaw.value.length) {
        try {
            allDevicesLoading.value = true;
            const res = await deviceService.getVehiclesWithDevices();
            vehiclesRaw.value = res || [];
            vehicles.value = (res || []).map(mapVehicle);
        } catch (e) {
            console.error('[ByVehicle] load error:', e);
        } finally {
            allDevicesLoading.value = false;
        }
    }
}

function clearDeviceFilters() {
    deviceStatusFilter.value  = 'all';
    deviceTypeFilter.value    = 'all';
    deviceVehicleFilter.value = null;
    vehicleTypeFilter.value   = null;
    deviceSearch.value        = '';
}

// ── System Health ───────────────────────────────────────────
interface ServiceCheck { label: string; ok: boolean; latencyMs: number | null; note?: string; }
const showHealthPanel  = ref(false);
const healthChecking   = ref(false);
const healthChecks     = ref<ServiceCheck[]>([]);
const systemHealthOk   = computed(() => healthChecks.value.length === 0 || healthChecks.value.every(c => c.ok));
const systemHealthLabel = computed(() => {
    if (healthChecks.value.length === 0) return 'All systems operational';
    const bad = healthChecks.value.filter(c => !c.ok).length;
    if (bad === 0) return 'All systems operational';
    if (bad < healthChecks.value.length) return 'Partial outage';
    return 'System degraded';
});

async function checkSystemHealth() {
    healthChecking.value = true;
    const results: ServiceCheck[] = [];

    // 1. Frappe API
    const t0 = Date.now();
    try {
        await deviceService.getFleetSummary();
        results.push({ label: 'Frappe API', ok: true, latencyMs: Date.now() - t0 });
    } catch {
        results.push({ label: 'Frappe API', ok: false, latencyMs: null, note: 'Connection error' });
    }

    // 2. Fleet data
    const t1 = Date.now();
    try {
        const devs = await deviceService.getAllFleetDevices();
        results.push({ label: 'Fleet Service', ok: true, latencyMs: Date.now() - t1, note: `${devs.length} devices registered` });
    } catch {
        results.push({ label: 'Fleet Service', ok: false, latencyMs: null, note: 'Could not reach service' });
    }

    // 3. AWS IoT
    const t2 = Date.now();
    try {
        const aws = await deviceService.getAwsDevices();
        results.push({ label: 'AWS IoT', ok: true, latencyMs: Date.now() - t2, note: `${aws.length} things` });
    } catch {
        results.push({ label: 'AWS IoT', ok: false, latencyMs: null, note: 'Cannot reach AWS IoT endpoint' });
    }

    healthChecks.value = results;
    healthChecking.value = false;
}

function toggleHealthPanel() {
    showHealthPanel.value = !showHealthPanel.value;
    if (showHealthPanel.value && !healthChecks.value.length) checkSystemHealth();
}

// ── Bulk Operations ─────────────────────────────────────────
const bulkMode       = ref(false);
const selectedNames  = ref<Set<string>>(new Set());
const selectedCount  = computed(() => selectedNames.value.size);
const allSelected    = computed(() => filteredDevices.value.length > 0 && filteredDevices.value.every(d => selectedNames.value.has(d.name)));

function toggleBulkMode() {
    bulkMode.value = !bulkMode.value;
    if (!bulkMode.value) selectedNames.value = new Set();
}
function toggleDeviceSelect(name: string) {
    // Synthetic Fuel/TPMS rows (split out of a GPS device's own telemetry) have no
    // real Fleet Device record — keep them out of bulk ops (lifecycle/template/delete).
    if (filteredDevices.value.find(d => d.name === name)?._synthetic) return;
    const s = new Set(selectedNames.value);
    s.has(name) ? s.delete(name) : s.add(name);
    selectedNames.value = s;
}
function toggleSelectAll() {
    if (allSelected.value) {
        selectedNames.value = new Set();
    } else {
        selectedNames.value = new Set(filteredDevices.value.filter(d => !d._synthetic).map(d => d.name));
    }
}
function selectedDeviceObjects() {
    return filteredDevices.value.filter(d => selectedNames.value.has(d.name));
}

// ── Bulk Command ────────────────────────────────────────────
interface BulkCmdRow { name: string; imei: string; status: 'pending' | 'ok' | 'fail'; msg?: string; }
const bulkCmdModal = ref(false);
const bulkCmdKey   = ref('reboot');
const bulkCmdRows  = ref<BulkCmdRow[]>([]);
const bulkCmdRunning = ref(false);
const BULK_COMMANDS = [
    { key: 'reboot',        label: 'Reboot' },
    { key: 'location_10s',  label: 'Locate 10 s' },
    { key: 'location_30s',  label: 'Locate 30 s' },
    { key: 'get_info',      label: 'Get Info' },
    { key: 'get_gps',       label: 'Get GPS' },
    { key: 'engine_cut',    label: 'Engine Cut' },
    { key: 'engine_allow',  label: 'Engine Allow' },
];

function openBulkCmd() {
    bulkCmdRows.value = selectedDeviceObjects().map(d => ({ name: d.name, imei: d.imei, status: 'pending' }));
    bulkCmdRunning.value = false;
    bulkCmdModal.value = true;
}
async function runBulkCmd() {
    bulkCmdRunning.value = true;
    for (const row of bulkCmdRows.value) {
        row.status = 'pending';
        try {
            await deviceService.dispatchCommand(row.imei, bulkCmdKey.value);
            row.status = 'ok';
        } catch (e: any) {
            row.status = 'fail';
            row.msg = e?.response?.data?.exception ?? 'Error';
        }
    }
    bulkCmdRunning.value = false;
}

// ── Bulk Template Apply ──────────────────────────────────────
interface BulkTplRow { name: string; imei: string; status: 'pending' | 'ok' | 'fail'; msg?: string; }
const bulkTplModal    = ref(false);
const bulkTplTypeKey  = ref('');
const bulkTplTypeName = ref('');
const bulkTplRows     = ref<BulkTplRow[]>([]);
const bulkTplRunning  = ref(false);
const bulkTplDone     = ref(false);

function openBulkTemplate() {
    bulkTplTypeKey.value  = '';
    bulkTplTypeName.value = '';
    bulkTplRows.value     = selectedDeviceObjects().map(d => ({ name: d.name, imei: d.imei, status: 'pending' }));
    bulkTplRunning.value  = false;
    bulkTplDone.value     = false;
    bulkTplModal.value    = true;
    if (!addDeviceOptions.value.device_types.length) {
        deviceService.getAddDeviceOptions().then(r => { addDeviceOptions.value = r; }).catch(() => {});
    }
}
async function runBulkTemplate() {
    if (!bulkTplTypeKey.value) return;
    bulkTplRunning.value = true;
    bulkTplDone.value    = false;
    const dt = addDeviceOptions.value.device_types.find(x => x.device_type_key === bulkTplTypeKey.value);
    const device_type = dt?.name ?? '';
    for (const row of bulkTplRows.value) {
        row.status = 'pending';
        try {
            await apiClient.put(
                getUrl(API_ENDPOINTS.frappe, ResourceName.RESOURCE, encodeURIComponent('Fleet Device') + '/' + encodeURIComponent(row.name)),
                { device_type, device_type_key: bulkTplTypeKey.value }
            );
            row.status = 'ok';
        } catch (e: any) {
            row.status = 'fail';
            row.msg = e?.response?.data?.exception ?? 'Error';
        }
    }
    bulkTplRunning.value = false;
    bulkTplDone.value    = true;
    await loadDashboard();
}

// ── Bulk Lifecycle ───────────────────────────────────────────
interface BulkLcRow { name: string; imei: string; status: 'pending' | 'ok' | 'fail'; msg?: string; }
const LIFECYCLE_STATES = ['active', 'inactive', 'faulty', 'decommissioned'];
const bulkLcModal   = ref(false);
const bulkLcState   = ref('active');
const bulkLcRows    = ref<BulkLcRow[]>([]);
const bulkLcRunning = ref(false);
const bulkLcDone    = ref(false);

function openBulkLifecycle() {
    bulkLcRows.value    = selectedDeviceObjects().map(d => ({ name: d.name, imei: d.imei, status: 'pending' }));
    bulkLcRunning.value = false;
    bulkLcDone.value    = false;
    bulkLcState.value   = '';
    bulkLcModal.value   = true;
}
async function runBulkLifecycle() {
    bulkLcRunning.value = true;
    bulkLcDone.value    = false;
    for (const row of bulkLcRows.value) {
        row.status = 'pending';
        try {
            await deviceService.changeLifecycleState(row.name, bulkLcState.value);
            row.status = 'ok';
        } catch (e: any) {
            row.status = 'fail';
            const errMsg = e?.response?.data?.exception
                ?? e?.response?.data?.message
                ?? e?.message
                ?? 'Update failed';
            // Strip HTML and limit length for display
            row.msg = String(errMsg).replace(/<[^>]+>/g, '').slice(0, 120);
        }
    }
    bulkLcRunning.value = false;
    bulkLcDone.value    = true;
    await loadDashboard();
}

// ── Bulk Excel Import (common framework) ─────────────────────
interface ImportHistoryEntry {
    name: string; status: string;
    total_rows: number; valid_rows: number; invalid_rows: number;
    uploaded_on: string; uploaded_by: string;
    error_message?: string;
}

const bulkImportModal        = ref(false);
const xlsxFile               = ref<File | null>(null);
const xlsxFileError          = ref('');
const bulkImportRunning      = ref(false);
const bulkImportDone         = ref(false);
const bulkImportBatchId      = ref('');
const xlsxFileRef            = ref<HTMLInputElement | null>(null);
const showBulkUploadMenu     = ref(false);
const showImportHistoryModal = ref(false);
const csvImportHistory       = ref<ImportHistoryEntry[]>([]);
const importHistoryLoading   = ref(false);

function downloadCsvTemplate() { deviceService.downloadBulkTemplate(); }

function handleXlsxFile(e: Event) {
    xlsxFileError.value  = '';
    xlsxFile.value       = null;
    bulkImportDone.value = false;
    const file = (e.target as HTMLInputElement).files?.[0];
    if (!file) return;
    if (!file.name.toLowerCase().endsWith('.xlsx')) {
        xlsxFileError.value = 'Please upload an Excel (.xlsx) file. Use "Download template" to get the correct format.';
        return;
    }
    xlsxFile.value = file;
}

function handleXlsxDrop(e: DragEvent) {
    const file = e.dataTransfer?.files?.[0];
    if (!file) return;
    xlsxFileError.value  = '';
    xlsxFile.value       = null;
    bulkImportDone.value = false;
    if (!file.name.toLowerCase().endsWith('.xlsx')) {
        xlsxFileError.value = 'Please upload an Excel (.xlsx) file.';
        return;
    }
    xlsxFile.value = file;
}

async function runBulkImport() {
    if (!xlsxFile.value) return;
    bulkImportRunning.value = true;
    xlsxFileError.value     = '';
    try {
        // 1. Client-side validation — parse XLSX before uploading
        const XLSX = await import('xlsx');
        const buffer = await xlsxFile.value.arrayBuffer();
        const wb = XLSX.read(buffer, { type: 'array' });
        const ws = wb.Sheets[wb.SheetNames[0]];
        const rows: any[][] = XLSX.utils.sheet_to_json(ws, { header: 1, defval: '' });
        if (!rows.length || !rows[0]?.length) {
            xlsxFileError.value = 'The file has no data. Please use the template and fill in device rows.';
            return;
        }
        const headers = (rows[0] as string[]).map(h => String(h).trim().toLowerCase());
        const requiredCols = ['imei', 'device_type_key', 'company'];
        const missingCols = requiredCols.filter(c => !headers.includes(c));
        if (missingCols.length) {
            xlsxFileError.value = `Missing required columns: ${missingCols.join(', ')}. Please download the template again.`;
            return;
        }
        const dataRows = rows.slice(1).filter((r: any[]) => r.some((c: any) => c !== '' && c != null));
        if (!dataRows.length) {
            xlsxFileError.value = 'The file has no data rows. Please add at least one device.';
            return;
        }
        const imeiIdx       = headers.indexOf('imei');
        const typeKeyIdx    = headers.indexOf('device_type_key');
        const companyIdx    = headers.indexOf('company');
        const validTypeKeys = ['gps', 'obd', 'can', 'cam', 'lock', 'fuel'];
        const rowErrors: string[] = [];
        dataRows.forEach((row: any[], i: number) => {
            const rowNum = i + 2;
            const imei    = String(row[imeiIdx] ?? '').replace(/\.0$/, '').trim();
            const typeKey = String(row[typeKeyIdx] ?? '').trim().toLowerCase();
            const company = String(row[companyIdx] ?? '').trim();
            if (!imei)                                      rowErrors.push(`Row ${rowNum}: IMEI is required`);
            else if (!/^\d{15}$/.test(imei))                rowErrors.push(`Row ${rowNum}: IMEI "${imei}" must be exactly 15 digits`);
            if (!typeKey)                                   rowErrors.push(`Row ${rowNum}: device_type_key is required`);
            else if (!validTypeKeys.includes(typeKey))      rowErrors.push(`Row ${rowNum}: device_type_key "${typeKey}" must be one of: ${validTypeKeys.join(', ')}`);
            if (!company)                                   rowErrors.push(`Row ${rowNum}: company is required`);
        });
        if (rowErrors.length) {
            xlsxFileError.value = rowErrors.join('\n');
            return;
        }

        // 2. Upload XLSX to Frappe file store
        const fileUrl = await deviceService.uploadFile(xlsxFile.value);
        // 3. Hand off to common Bulk Upload framework — returns BU doc name
        const batchName = await deviceService.createBulkUpload(fileUrl);
        bulkImportBatchId.value = batchName;
        bulkImportDone.value    = true;
        // Refresh device list in background after a short delay
        setTimeout(() => loadDashboard(), 4000);
    } catch (e: any) {
        xlsxFileError.value = e?.response?.data?.exception ?? e?.message ?? 'Upload failed. Please try again.';
    } finally {
        bulkImportRunning.value = false;
    }
}

async function loadImportHistory() {
    importHistoryLoading.value = true;
    try {
        const raw = await deviceService.getBulkUploadHistory();
        // Backend returns { id, status, ... } — normalise to { name, status, ... }
        csvImportHistory.value = raw.map((r: any) => ({ ...r, name: r.id ?? r.name ?? '' }));
    } catch { csvImportHistory.value = []; }
    importHistoryLoading.value = false;
}

const expandedHistoryRow   = ref<string | null>(null);
const historyRowDetails    = ref<Record<string, any[]>>({});
const historyRowLoading    = ref<string | null>(null);

async function toggleHistoryDetails(name: string) {
    if (expandedHistoryRow.value === name) { expandedHistoryRow.value = null; return; }
    expandedHistoryRow.value = name;
    if (historyRowDetails.value[name]) return; // already loaded
    historyRowLoading.value = name;
    try {
        historyRowDetails.value[name] = await deviceService.getBulkUploadDetails(name);
    } catch { historyRowDetails.value[name] = []; }
    historyRowLoading.value = null;
}

// ── Views & Modals ─────────────────────────────────────────
const centreView           = ref<'devices' | 'all-devices' | 'certificates' | 'aws-iot'>('all-devices');
const selectedDeviceDetail = ref<any>(null);
const dpTab                = ref<'overview' | 'devinfo' | 'history' | 'diagnostics'>('overview');
// ── Diagnostics panel state ────────────────────────────────
interface DiagCmd {
    key: string;
    label: string;
    desc: string;
    smsEquivalent?: string;
    params?: { name: string; placeholder?: string; required?: boolean }[];
    danger?: boolean;
}
interface DiagGroup { category: string; commands: DiagCmd[]; }
const diagResults       = ref<Record<string, { ok: boolean; message: string }>>({});
const diagRunning       = ref<string | null>(null);
const diagParamValues   = ref<Record<string, string>>({});
const elockTsOpen       = ref<number | null>(null); // accordion index for HHD troubleshoot guide
const diagActiveCmd   = ref<string | null>(null);
const addDeviceOptions     = ref<{ companies: any[]; device_types: any[] }>({ companies: [], device_types: [] });
const cmdDropdownId        = ref<string | null>(null);
const copiedImei           = ref<string | null>(null);
const shadowTsMap          = ref<Record<string, number>>({}); // imei → shadow timestamp ms
const shadowIgnitionMap    = ref<Record<string, string | null>>({}); // imei → 'on' | 'off' | null (unknown)

function copyImei(imei: string) {
    navigator.clipboard.writeText(imei).then(() => {
        copiedImei.value = imei;
        setTimeout(() => { if (copiedImei.value === imei) copiedImei.value = null; }, 1600);
    });
}
const vehiclesRaw          = ref<any[]>([]);
const allDevicesFlat       = ref<any[]>([]);
const allDevicesLoading    = ref(false);

// Some GPS units are combo hardware that also report fuel/TPMS readings on the
// same IMEI's telemetry snapshot, rather than as their own registered device.
// Split those embedded readings out into their own synthetic device entries so
// they show as separate Fuel/TPMS cards instead of being buried inside the GPS
// device's own stats. Synthetic entries are display-only — flagged via
// `_synthetic`/`_parentName` so mutating actions (delete/assign/provision) can
// be guarded against operating on a fabricated record.
// NOTE: `tpms` candidate field names are a best guess — confirm the actual
// shadow/telemetry field the TPMS hardware reports and adjust here if needed.
const EMBEDDED_SENSOR_FIELDS: Record<string, string[]> = {
    fuel: ['fuel_level', 'fuel_level_liters', 'fuel_pct'],
    tpms: ['tpms_data', 'tire_pressure', 'tyre_pressure'],
};

function splitEmbeddedSensorDevices(devices: any[]): any[] {
    // US-3206: Real devices for all 4 types (GPS, TPMS, Temp, Fuel) are now persisted
    // directly in IoT Device and synced with TimescaleDB. Return real devices directly
    // without synthesizing duplicate fake sensor rows.
    return devices;
}

const expandedDevicesFlat = computed(() => splitEmbeddedSensorDevices(allDevicesFlat.value));
const deletingDevice       = ref<string | null>(null);
const provisioningDevice   = ref<string | null>(null); // device name pending provision confirmation
const certLoading          = ref(false);
const certificates         = ref<any[]>([]);
const awsDevices           = ref<any[]>([]);
const importingThing       = ref<string | null>(null);
const bulkImporting        = ref(false);
const certDownloading      = ref<string | null>(null);
const importDialog         = ref({ visible: false, thing_name: '', imei: '', device_type_key: 'gps', company: '' });
const chatFileInputRef = ref<HTMLInputElement | null>(null);
// ── Chat Panel state ───────────────────────────────────────
// ── ChatMsg — rich message types ──────────────────────────
type ChatMsgType = 'text' | 'device-card' | 'command-result' | 'action-buttons' | 'progress' | 'chart' | 'wizard' | 'alert';
interface ChatMsgBtn { label: string; variant?: 'primary' | 'danger' | 'ghost'; action: () => void; }
interface ChatMsg {
    id: string;
    role: 'user' | 'assistant';
    content: string;
    time: string;
    type?: ChatMsgType;
    data?: any;
    avatarState?: 'idle' | 'thinking' | 'success' | 'alert' | 'executing';
    streaming?: boolean;
}
let _msgSeq = 0;
function _mkMsg(role: ChatMsg['role'], content: string, extra: Partial<ChatMsg> = {}): ChatMsg {
    return { id: `m${++_msgSeq}`, role, content, time: _chatTime(), ...extra };
}
function _chatTime() { return new Date().toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' }); }

// ── Bot persona state ──────────────────────────────────────
const botState = ref<'idle' | 'thinking' | 'success' | 'alert' | 'executing'>('idle');
let _botStateTimer: ReturnType<typeof setTimeout> | null = null;
function setBotState(s: typeof botState.value, autoClear = true) {
    botState.value = s;
    if (_botStateTimer) clearTimeout(_botStateTimer);
    if (autoClear && s !== 'idle') _botStateTimer = setTimeout(() => { botState.value = 'idle'; }, 2200);
}

const chatMessages  = ref<ChatMsg[]>([
    _mkMsg('assistant',
        "Hello! I'm your **FleetA Assistant** — AI-powered fleet control. I can do everything you can do in the UI.\n\n**📋 Filters & Views**\n• show offline / online / faulty devices\n• filter GPS / lock devices\n• filter heavy vehicles\n• grid view / list view · by vehicle view\n• search TN01AB1234\n• clear filters\n\n**📱 Device Actions**\n• open 862272083555668\n• reboot / locate 862272083555668\n• lock / unlock 123456789489046\n• send getinfo to 862272083555668\n• diagnostics / history 862272083555668\n• assign 862272083555668 to vehicle\n• delete 862272083555668\n\n**⚡ Bulk Operations**\n• reboot all offline GPS\n• locate all GPS devices\n• add device · bulk import\n\n**📊 Info & Settings**\n• fleet summary\n• refresh · system health\n• dark mode / light mode\n• troubleshoot lock",
        { avatarState: 'idle' })
]);
const chatLoading   = ref(false);
const chatInput     = ref('');
const chatInputRef  = ref<HTMLTextAreaElement | null>(null);
const cpMsgsRef     = ref<HTMLDivElement | null>(null);
const chatFileName  = ref<string | null>(null);
const chatFileContent = ref<string | null>(null);
const chatRecording = ref(false);
const chatMediaRecorder = ref<MediaRecorder | null>(null);
const chatAudioChunks = ref<Blob[]>([]);
const chatSessionId = ref<string | null>(null);

// ── Wizard state ───────────────────────────────────────────
const wizardMsgId   = ref<string | null>(null);

// ── Proactive alert tracking ───────────────────────────────
let _prevOnlineSet  = new Set<string>();
let _proactiveTimer: ReturnType<typeof setInterval> | null = null;
const quickChips = computed<string[]>(() => {
    if (selectedDeviceDetail.value) {
        const im = selectedDeviceDetail.value.imei ?? '';
        return [
            `Reboot ${im}`,
            `Get GPS fix ${im}`,
            `Run diagnostics ${im}`,
            `Device history ${im}`,
            'All offline devices',
        ];
    }
    if (bulkMode.value && selectedCount.value > 0) {
        return [`Reboot ${selectedCount.value} selected`, `Send command to ${selectedCount.value} devices`, 'All offline devices', 'Clear filters'];
    }
    return ['All offline devices', 'Active faults', 'Filter GPS', 'Filter Locks', 'Filter heavy vehicles', 'Clear filters'];
});
const chatOpen      = ref(false);
const showMobileRail = ref(false);

const vehiclesList         = ref<any[]>([]);
const deviceShadow         = ref<any>(null);
const shadowLoading        = ref(false);

// count-up animated display values
const displayedSpeed      = ref<number | null>(null);
const displayedBattery    = ref<number | null>(null);
const displayedGsm        = ref<number | null>(null);
const displayedSatellites = ref<number | null>(null);
const displayedFuelLiters = ref<number | null>(null);
const displayedFuelPct    = ref<number | null>(null);
const displayedFuelTemp   = ref<number | null>(null);
const displayedTemp       = ref<number | null>(null);
const displayedTpmsPsi    = ref<number | null>(null);
const displayedTpmsTemp   = ref<number | null>(null);
const parentGpsImei       = ref<string | null>(null);

function animateCount(setter: (v: number) => void, to: number, duration = 700) {
    const start = performance.now();
    const tick = (now: number) => {
        const p = Math.min((now - start) / duration, 1);
        setter(Math.round(to * (1 - Math.pow(1 - p, 3))));
        if (p < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
}

// ── Keep detail-panel status in sync with live shadow/device data ──────
watch(shadowTsMap, () => {
    if (!selectedDeviceDetail.value) return;
    const live = allDevicesFlat.value.find(x => x.name === selectedDeviceDetail.value.name);
    if (!live) return;
    const newStatus = deviceStatus(live);
    if (selectedDeviceDetail.value.status !== newStatus) {
        selectedDeviceDetail.value = { ...selectedDeviceDetail.value, status: newStatus };
    }
});

watch(() => deviceShadow.value, (s) => {
    if (!s) {
        displayedSpeed.value = displayedBattery.value = displayedGsm.value = displayedSatellites.value = null;
        displayedFuelLiters.value = displayedFuelPct.value = displayedFuelTemp.value = null;
        displayedTemp.value = displayedTpmsPsi.value = displayedTpmsTemp.value = null;
        return;
    }
    if (s.speed != null)                               animateCount(v => { displayedSpeed.value      = v; }, s.speed, 900);
    const batt = s.battery_level ?? s.battery_pct;
    if (batt != null)                                  animateCount(v => { displayedBattery.value    = v; }, batt, 650);
    if (s.gsm_signal != null)                          animateCount(v => { displayedGsm.value        = v; }, s.gsm_signal, 500);
    if (s.satellites != null)                          animateCount(v => { displayedSatellites.value = v; }, s.satellites, 750);
    if (s.fuel_level_liters != null)                   displayedFuelLiters.value = Number(Number(s.fuel_level_liters).toFixed(1));
    else if (s.fuel_level != null)                     displayedFuelLiters.value = Number(Number(s.fuel_level).toFixed(1));
    else displayedFuelLiters.value = null;
    if (s.fuel_pct != null)                            displayedFuelPct.value    = Math.round(s.fuel_pct);
    else displayedFuelPct.value = null;
    displayedFuelTemp.value = s.fuel_temp != null ? Number(Number(s.fuel_temp).toFixed(1)) : null;
    const rawT = s.temp_c ?? s.temperature ?? s.dallas_temperature_1;
    displayedTemp.value = rawT != null ? Number(Number(rawT).toFixed(1)) : null;
    if (s.tire_pressure != null)                       animateCount(v => { displayedTpmsPsi.value    = v; }, Math.round(s.tire_pressure), 700);
    else displayedTpmsPsi.value = null;
    displayedTpmsTemp.value = s.tpms_temp ?? null;
});

const fleetHealthScore = computed(() => heroSummary.value.healthScore);
const hsCircumference = 150.8; // 2π × 24

// ── Offline Duration ───────────────────────────────────────
function offlineDuration(d: any): string | null {
    if (deviceStatus(d).toLowerCase() !== 'offline') return null;
    const lastSeen = d.connectivity?.last_heartbeat_at ?? d.last_heartbeat_at;
    if (!lastSeen) return null;
    const diffMin = Math.floor((Date.now() - new Date(lastSeen).getTime()) / 60000);
    if (diffMin < 1) return 'Offline <1m';
    if (diffMin < 60) return `Offline ${diffMin}m`;
    const h = Math.floor(diffMin / 60), m = diffMin % 60;
    return m > 0 ? `Offline ${h}h ${m}m` : `Offline ${h}h`;
}

// ── Last Refresh & Auto-refresh ────────────────────────────
const lastRefreshed        = ref<Date | null>(null);
const autoRefresh          = ref(false);
let   autoRefreshTimer: ReturnType<typeof setInterval> | null = null;
const lastRefreshedLabel   = computed(() => {
    if (!lastRefreshed.value) return '';
    const s = Math.floor((Date.now() - lastRefreshed.value.getTime()) / 1000);
    if (s < 60)   return 'Just now';
    if (s < 3600) return `${Math.floor(s / 60)}m ago`;
    return `${Math.floor(s / 3600)}h ago`;
});
function toggleAutoRefresh() {
    autoRefresh.value = !autoRefresh.value;
    if (autoRefresh.value) {
        autoRefreshTimer = setInterval(() => { loadDashboard(); }, 30000);
    } else {
        if (autoRefreshTimer !== null) { clearInterval(autoRefreshTimer); autoRefreshTimer = null; }
    }
}

// ── Reverse Geocoding (Nominatim) ──────────────────────────
// Plain reactive object: key="lat5,lng5" → address string.
// Vue 3 reactive() tracks property additions, so setting a new key triggers re-render.
const geocodeCache: Record<string, string> = reactive({});
let _geocodeRunning = false;
const _geocodeQueue: Array<() => Promise<void>> = [];

async function _drainGeocodeQueue() {
    if (_geocodeRunning) return;
    _geocodeRunning = true;
    while (_geocodeQueue.length > 0) {
        const task = _geocodeQueue.shift()!;
        await task();
        await new Promise(r => setTimeout(r, 1200)); // 1 req/sec Nominatim limit
    }
    _geocodeRunning = false;
}

function geocodeAddress(lat: number, lng: number): void {
    const key = `${Number(lat).toFixed(5)},${Number(lng).toFixed(5)}`;
    if (key in geocodeCache) return; // already fetched or queued
    geocodeCache[key] = '';          // mark as in-progress (prevents duplicate queuing)

    _geocodeQueue.push(async () => {
        try {
            const r = await fetch(
                `https://nominatim.openstreetmap.org/reverse?lat=${lat}&lon=${lng}&format=json&zoom=16`,
                { headers: { 'Accept-Language': 'en', 'User-Agent': 'CargoaFleetApp/1.0' } }
            );
            if (!r.ok) throw new Error(`HTTP ${r.status}`);
            const d = await r.json();
            // Take first 3 meaningful parts: "Area, District, State"
            const parts = (d.display_name || '').split(',').map((s: string) => s.trim()).filter(Boolean);
            const addr = parts.slice(0, 3).join(', ') || `${Number(lat).toFixed(4)}, ${Number(lng).toFixed(4)}`;
            geocodeCache[key] = addr;
            console.debug('[Geocode]', key, '->', addr);
        } catch (e) {
            console.warn('[Geocode] failed for', key, e);
            geocodeCache[key] = `${Number(lat).toFixed(4)}, ${Number(lng).toFixed(4)}`;
        }
    });
    _drainGeocodeQueue();
}

/** Enqueue geocoding for all unique coordinates in history records */
function preloadAddresses(records: any[]) {
    const seen = new Set<string>();
    const enqueue = (lat: number, lng: number) => {
        if (!lat || !lng) return;
        const key = `${lat.toFixed(5)},${lng.toFixed(5)}`;
        if (seen.has(key)) return;
        seen.add(key);
        geocodeAddress(lat, lng);
    };
    for (const rec of records) {
        if (rec.source === 'aws_s3_gps_trip') {
            // Trip summary: geocode start and end points
            enqueue(Number(rec.start_lat), Number(rec.start_lng));
            enqueue(Number(rec.end_lat),   Number(rec.end_lng));
        } else {
            // Event record: geocode the single coordinate
            enqueue(Number(rec.latitude), Number(rec.longitude));
        }
    }
}

function getAddress(lat: number | null, lng: number | null): string {
    if (!lat || !lng) return '';
    const key = `${Number(lat).toFixed(5)},${Number(lng).toFixed(5)}`;
    return geocodeCache[key] || '';
}

// ── Device History ─────────────────────────────────────────
const deviceHistory      = ref<any[]>([]);
const historyLoading     = ref(false);
const historyError       = ref<string | null>(null);
const historyNote        = ref<string | null>(null); // informational note (e.g. "not available for this device type")
const historyImei        = ref('');
const historySource      = ref<string>('');   // 'local' | 'aws' | 'connectivity' | 'none' | ''
const historyTotal       = ref<number | null>(null); // total local records for this device
const historyNeverSeen   = ref(false);  // true when device was never seen (no telemetry ever)

async function loadDeviceHistory(imei: string, forceRefresh = false) {
    historyLoading.value  = true;
    deviceHistory.value   = [];
    historyError.value    = null;
    historyNote.value     = null;
    historySource.value   = '';
    historyTotal.value    = null;
    historyNeverSeen.value = false;
    historyImei.value     = imei;

    try {
        const data = await deviceService.getDeviceHistory(imei, 50, 0, forceRefresh);
        // Service always returns { records, source, total?, note? }
        deviceHistory.value    = data.records  || [];
        historySource.value    = data.source   || '';
        historyNeverSeen.value = !!(data as any).never_seen;
        if (data.total != null) historyTotal.value = data.total;
        if (data.note) historyNote.value = data.note;
        // Preload addresses for visible records in background
        preloadAddresses(deviceHistory.value);
    } catch (e: any) {
        const raw = e?.response?.data?.exception
            ?? e?.response?.data?.message
            ?? e?.message
            ?? 'Unknown error';
        const msg = String(raw).replace(/<[^>]+>/g, '').slice(0, 300);
        // Treat 404 as "not available" rather than a hard error
        if (msg.includes('404') || msg.includes('Not Found')) {
            historyNote.value = 'History data is not available for this device type.';
        } else {
            historyError.value = msg;
        }
        console.error('[DeviceHistory] error for', imei, e);
    } finally {
        historyLoading.value = false;
    }
}

// ── Export CSV ─────────────────────────────────────────────
function exportDevicesCSV() {
    const rows = filteredDevicesTable.value;
    const hdrs = ['IMEI', 'Type', 'Vehicle', 'Reg No', 'Status', 'State', 'Last Seen', 'Created By', 'Created At'];
    const esc  = (v: any) => `"${String(v ?? '').replace(/"/g, '""')}"`;
    const lines = [
        hdrs.join(','),
        ...rows.map(r => [r.imei, r.type_label, r.vehicle_label, r.vehicle_reg, r.status, r.lifecycle_state, r.last_seen, r.owner, r.creation].map(esc).join(','))
    ];
    const blob = new Blob([lines.join('\n')], { type: 'text/csv' });
    const url  = URL.createObjectURL(blob);
    const a    = document.createElement('a');
    a.href = url; a.download = `fleet-devices-${new Date().toISOString().slice(0, 10)}.csv`; a.click();
    URL.revokeObjectURL(url);
}
const assigningDevice      = ref<string | null>(null);
const assignVehicleVal     = ref('');
// TPMS-only: a TPMS sensor attaches to a specific fitted tyre, not the vehicle
// directly — assignTirePosition holds the chosen Tire Master name.
const assignTirePosition   = ref('');
const tirePositionOptions  = ref<any[]>([]);
const tirePositionsLoading = ref(false);
const certPolicyModal      = ref({ visible: false, certificate_arn: '', certificate_id: '', imei: '', policies: [] as any[], selectedPolicy: '', loading: false, attaching: false, certData: null as any });

// ── Helpers ────────────────────────────────────────────────
// AWS shadow API returns `timestamp` in inconsistent formats depending on the
// ingest path — either a raw epoch-ms value serialized as a string
// ("1784530331605") or a formatted "yyyy-mm-dd HH:mm:ss" string. `new Date()`
// only parses the latter; a bare-digit string gets misread as Invalid Date,
// which silently made devices on the epoch-string path show as Offline.
function parseShadowTimestamp(ts: unknown): number | null {
    if (ts == null || ts === '') return null;
    if (typeof ts === 'number') return ts;
    const s = String(ts).trim();
    if (/^\d+$/.test(s)) {
        const n = Number(s);
        return n > 1e12 ? n : n * 1000; // 13-digit = ms, 10-digit = seconds
    }
    const ms = new Date(s).getTime();
    return isNaN(ms) ? null : ms;
}

function formatShadowTime(ts: unknown): string {
    const ms = parseShadowTimestamp(ts);
    if (ms == null) return '';
    return new Date(ms).toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
}

function relativeTime(dt: string): string {
    if (!dt) return '—';
    const diffSec = Math.floor((Date.now() - new Date(dt).getTime()) / 1000);
    if (diffSec < 60)  return `${diffSec}s ago`;
    if (diffSec < 3600) return `${Math.floor(diffSec / 60)}m ago`;
    return `${Math.floor(diffSec / 3600)}h ago`;
}

function signalBars(strength: number | null): boolean[] {
    const s = strength ?? 0;
    return [s >= 1, s >= 2, s >= 3, s >= 4];
}

function connInfo(conn: any) {
    const sig = conn?.signal_strength ?? 0;
    const fallback = !!conn?.is_fallback;
    const proto = conn?.protocol ?? 'offline';
    const isWired = proto === 'wired' || proto === 'wired-to-gateway';
    const quality = (isWired || sig >= 3) ? 'strong' : sig >= 2 ? 'fair' : 'degraded';
    const label = fallback ? 'Fallback · GPRS' : isWired ? 'Wired · Sensor' : quality === 'strong' ? 'Strong' : quality === 'fair' ? 'Fair' : 'Degraded';
    return { quality: proto === 'offline' ? 'degraded' : quality, label, bars: isWired ? [true, true, true, true] : signalBars(sig) };
}

function configInfo(d: any) {
    const state = d.config?.shadow_push_status ?? d.connectivity?.config_sync_state ?? 'pending';
    if (state === 'idle' || state === 'synced') return { cls: 'ok',      text: '✓ Config up to date' };
    if (state === 'error')                       return { cls: 'fail',    text: '✗ Config error' };
    return                                              { cls: 'pending', text: '⏳ Updating…' };
}

function deviceStatus(d: any): string {
    if (d.lifecycle_state === 'faulty')    return 'Faulty';
    if (d.lifecycle_state === 'in_repair') return 'In Repair';
    if (d.lifecycle_state === 'decommissioned' || d.is_active === 0 || d.is_active === false) return 'Inactive';

    // Primary: TimescaleDB / AWS IoT shadow timestamp (most accurate — fetched on load)
    const cleanImei = String(d.imei || '').replace(/^0x/i, '').replace('FUEL-', '').replace('-T2', '').replace('-TANK2', '').replace('TPMS-', '').trim();
    let shadowTs = shadowTsMap.value[d.imei] ?? shadowTsMap.value[cleanImei];

    // For peripheral wired sensors (fuel, temp, tpms), fallback to gateway GPS shadow timestamp
    if (shadowTs == null && (d.device_type_key === 'fuel' || d.device_type_key === 'temp' || d.device_type_key === 'tpms')) {
        if (d.gateway_device) {
            const gwDev = allDevicesFlat.value.find(x => x.name === d.gateway_device || x.imei === d.gateway_device);
            if (gwDev && gwDev.imei) {
                shadowTs = shadowTsMap.value[gwDev.imei];
            }
        }
        if (shadowTs == null && d.vehicle) {
            const vGps = allDevicesFlat.value.find(x => x.device_type_key === 'gps' && x.vehicle === d.vehicle);
            if (vGps && vGps.imei) {
                shadowTs = shadowTsMap.value[vGps.imei];
            }
        }
        // If snapshot has live telemetry readings, it's definitely Online
        const snap = d.connectivity?.telemetry_snapshot;
        if (snap && (snap.fuel_level != null || snap.fuel_level_liters != null || snap.reefer_fuel_level_liters != null || snap.temp_c != null || snap.tire_pressure != null || snap.time != null)) {
            return 'Online';
        }
    }

    if (shadowTs != null) {
        const ageSec = (Date.now() - shadowTs) / 1000;
        // In fleet telemetry, active devices reporting within 24h are considered Online
        return ageSec <= 86400 ? 'Online' : 'Offline';
    }

    // Secondary: Frappe last_heartbeat_at (if shadow not yet loaded)
    const rawTs = d.connectivity?.last_heartbeat_at || d.last_heartbeat_at || null;
    if (rawTs) {
        const ageSec = (Date.now() - new Date(rawTs).getTime()) / 1000;
        return ageSec <= 86400 ? 'Online' : 'Offline';
    }

    // Final fallback: protocol field from Frappe
    const proto = d.connectivity?.protocol || d.protocol;
    return (proto === 'mqtt' || proto === 'gprs' || proto === 'ble' || proto === 'wired' || proto === 'wired-to-gateway') ? 'Online' : 'Offline';
}

function typeConfig(d: any): Record<string, any> {
    try {
        const raw = d.config?.type_config;
        return typeof raw === 'string' ? JSON.parse(raw) : (raw ?? {});
    } catch { return {}; }
}

// Whether an E-Lock's shackle is currently sealed, from the same telemetry
// snapshot / type_config fields buildDevice() uses for the lock's status row.
// Unknown (null) defaults to showing "Seal" — the safer action to offer.
function isSealed(d: any): boolean | null {
    const snap = d.connectivity?.telemetry_snapshot ?? {};
    const v = snap.sealed ?? typeConfig(d).sealed;
    return v == null ? null : !!v;
}

function buildDevice(d: any): any {
    const conn   = d.connectivity ?? {};
    const snap   = conn.telemetry_snapshot ?? {};  // live telemetry from webhook
    const tc     = typeConfig(d);                  // static device config
    const status = deviceStatus(d);
    const ci     = connInfo(conn);
    const cfg    = configInfo(d);
    const lastFix = relativeTime(conn.last_heartbeat_at);

    const isTank2 = d.device_type_key === 'fuel' && isDeviceTank2(d);
    const fuelTypeName = isTank2 ? 'Fuel Sensor (Tank 2 / Secondary)' : (d.vehicle ? 'Fuel Sensor (Tank 1 / Primary)' : 'Fuel Level Sensor');

    const typeMap: Record<string, { typeName: string; iconPath: string }> = {
        gps:  { typeName: 'GPS / GNSS Tracker',  iconPath: `<path d="M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5c-1.38 0-2.5-1.12-2.5-2.5s1.12-2.5 2.5-2.5 2.5 1.12 2.5 2.5-1.12 2.5-2.5 2.5z"/>` },
        obd:  { typeName: 'OBD-II Dongle',        iconPath: `<rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 7V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v2"/>` },
        lock: { typeName: 'Smart Lock',            iconPath: `<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>` },
        fuel: { typeName: fuelTypeName,           iconPath: `<line x1="3" y1="22" x2="21" y2="22"/><rect x="4" y="9" width="16" height="13" rx="1"/><path d="M8 9V5l4-3 4 3v4"/>` },
        cam:  { typeName: 'Camera',                iconPath: `<path d="M23 7l-7 5 7 5V7z"/><rect x="1" y="5" width="15" height="14" rx="2"/>` },
        can:  { typeName: 'CAN Bus Module',        iconPath: `<rect x="2" y="7" width="20" height="14" rx="2"/><polyline points="16 2 12 6 8 2"/>` },
        tpms: { typeName: 'TPMS',                  iconPath: `<path d="m12 14 4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/>` },
        temp: { typeName: 'Temperature Sensor',    iconPath: `<path d="M14 14.76V3.5a2.5 2.5 0 0 0-5 0v11.26a4.5 4.5 0 1 0 5 0z"/>` },
    };
    const { typeName, iconPath } = typeMap[d.device_type_key] ?? { typeName: (d.device_type_key ?? '').toUpperCase(), iconPath: `<rect x="2" y="7" width="20" height="14" rx="2"/>` };

    // Stats by type — live values from telemetry_snapshot, fallback to type_config
    let stats: any[] = [];
    if (d.device_type_key === 'gps') {
        const sats = snap.satellites ?? null;
        stats = [
            { label: 'Speed',      value: conn.last_speed_kmh != null ? `${conn.last_speed_kmh} km/h` : '—', cls: '' },
            { label: 'Satellites', value: sats != null ? String(sats) : '—',                                   cls: sats != null && sats >= 6 ? 'good' : sats != null ? 'warn' : '' },
            { label: 'Last Fix',   value: lastFix,                                                              cls: '' },
        ];
    } else if (d.device_type_key === 'obd') {
        const dtcCodes: string[] = snap.dtc_codes?.length ? snap.dtc_codes : (tc.dtc_code ? [tc.dtc_code] : []);
        const rpm     = snap.rpm        ?? tc.rpm;
        const voltage = snap.voltage_v  ?? tc.voltage;
        const coolant = snap.coolant_temp_c ?? tc.coolant_temp;
        stats = [
            { label: 'Active DTC', value: dtcCodes.length ? dtcCodes.join(', ') : 'None',                 cls: dtcCodes.length ? 'bad' : 'good' },
            { label: 'RPM',        value: rpm     != null ? Number(rpm).toLocaleString()  : '—',           cls: '' },
            { label: 'Voltage',    value: voltage != null ? `${voltage}V`                 : '—',           cls: voltage != null && voltage < 12 ? 'warn' : '' },
            { label: 'Coolant',    value: coolant != null ? `${coolant}°C`               : '—',           cls: '' },
        ];
    } else if (d.device_type_key === 'lock') {
        // Derive lock state from shadow sealed field (boolean) or legacy lock_state string
        const sealedBool = snap.sealed ?? tc.sealed;
        const lockState  = sealedBool != null
            ? (sealedBool ? 'sealed' : 'open')
            : (snap.lock_state ?? tc.lock_state);
        const battLevel  = snap.battery_level ?? snap.batteryLevel ?? tc.battery_pct;
        stats = [
            { label: 'State',      value: lockState ? lockState.charAt(0).toUpperCase() + lockState.slice(1) : '—', cls: lockState === 'sealed' || lockState === 'locked' ? 'good' : 'warn' },
            { label: 'Battery',    value: battLevel != null ? `${Math.round(battLevel)}%` : '—',                      cls: battLevel != null && battLevel < 20 ? 'bad' : 'good' },
            { label: 'Last Event', value: lastFix,                                                                     cls: '' },
        ];
    } else if (d.device_type_key === 'fuel') {
        const isTank2 = isDeviceTank2(d);
        const fuelLevel = isTank2
            ? (snap.reefer_fuel_level_liters ?? snap.lls2_fuel_level ?? snap.fuel_level_2 ?? snap.fuel_level_liters ?? snap.fuel_level ?? tc.fuel_pct)
            : (snap.fuel_level_liters ?? snap.fuel_level ?? tc.fuel_pct);
        const fuelPct = isTank2
            ? (snap.reefer_fuel_level_percent ?? snap.fuel_pct)
            : (snap.fuel_level_percent ?? snap.fuel_pct);
        stats = [
            { label: isTank2 ? 'Reefer Volume' : 'Fuel Volume', value: fuelLevel != null ? `${Number(fuelLevel).toFixed(1)} L` : '—', cls: '' },
            { label: 'Capacity',    value: fuelPct != null ? `${Math.round(fuelPct)}%` : '—', cls: fuelPct != null && fuelPct < 20 ? 'warn' : 'good' },
            { label: 'Health',      value: d.health_status || 'Healthy', cls: 'good' },
        ];
    } else if (d.device_type_key === 'tpms') {
        const tpmsList = Array.isArray(snap.tpms_data) ? snap.tpms_data : [];
        const count = tpmsList.length;
        const avgPressure = count > 0 ? (tpmsList.reduce((acc: number, x: any) => acc + (Number(x.pressure_psi) || 0), 0) / count).toFixed(1) : (snap.tire_pressure ?? snap.tyre_pressure ?? '—');
        stats = [
            { label: 'Tyres Monitored', value: count > 0 ? `${count} Sensors` : '—', cls: count > 0 ? 'good' : 'warn' },
            { label: 'Avg Pressure',    value: `${avgPressure} PSI`,                 cls: '' },
            { label: 'Health',          value: d.health_status || 'Healthy',         cls: 'good' },
        ];
    } else if (d.device_type_key === 'temp') {
        const tempVal = snap.temp_c ?? snap.temperature ?? snap.dallas_temperature_1 ?? tc.temp_c;
        const probeId = snap.probe_id || snap.dallas_probe_id || '—';
        stats = [
            { label: 'Temperature', value: tempVal != null ? `${tempVal}°C` : '—', cls: tempVal != null && (tempVal > 30 || tempVal < -10) ? 'warn' : 'good' },
            { label: 'Probe ID',    value: probeId,                                cls: '' },
            { label: 'Health',      value: d.health_status || 'Healthy',           cls: 'good' },
        ];
    } else {
        stats = [
            { label: 'Protocol', value: conn.protocol ?? '—',                       cls: '' },
            { label: 'Signal',   value: `${conn.signal_strength ?? 0}/4`,           cls: (conn.signal_strength ?? 0) >= 3 ? 'good' : 'warn' },
            { label: 'Last Fix', value: lastFix,                                     cls: '' },
        ];
    }

    // Actions by type
    let actions: any[];
    if (d.device_type_key === 'obd') {
        const dtc = tc.dtc_code;
        actions = [
            { label: dtc ? `What is ${dtc}?` : 'Diagnostics', cmd: `What is fault code ${dtc ?? ''} on ${d.imei}?`, icon: infoIcon },
            { label: 'Clear DTCs', cmd: `Clear DTCs on ${d.imei}`, icon: cmdIcon, imei: d.imei, commandKey: 'clear_dtcs' },
            { label: 'Full Scan',  cmd: `Full scan on ${d.imei}`,  icon: scanIcon, imei: d.imei, commandKey: 'full_scan' },
        ];
    } else if (d.device_type_key === 'lock') {
        const isLocked = tc.lock_state === 'locked';
        actions = [
            { label: 'Configure',              cmd: `Configure ${d.imei}`,                    icon: configIcon },
            { label: isLocked ? 'Unlock' : 'Lock', cmd: `${isLocked ? 'Unlock' : 'Lock'} ${d.imei}`, icon: cmdIcon, imei: d.imei, commandKey: isLocked ? 'unlock' : 'lock' },
            { label: 'History',                cmd: `Show access log for ${d.imei}`,           icon: historyIcon },
        ];
    } else {
        actions = [
            { label: 'Configure', cmd: `Configure ${d.imei}`,                          icon: configIcon },
            { label: 'Ping',      cmd: `Send location ping to ${d.imei}`,              icon: cmdIcon, imei: d.imei, commandKey: 'ping' },
            { label: 'History',   cmd: `Show history for ${d.imei}`,                   icon: historyIcon },
        ];
    }

    return {
        id: d.name, imei: d.imei, device_type_key: d.device_type_key,
        name: d.imei, type: typeName, iconClass: d.device_type_key, iconPath,
        status, connQuality: ci.quality, connLabel: ci.label, signalBars: ci.bars,
        configCls: cfg.cls, configStatus: cfg.text, stats, actions,
        lat: conn.telemetry_snapshot?.latitude ?? conn.last_latitude ?? null,
        lng: conn.telemetry_snapshot?.longitude ?? conn.last_longitude ?? null,
        connectivity: conn,
        lifecycle_state: d.lifecycle_state ?? null,
        tank: isTank2 ? 2 : 1,
        _isTank2: isTank2,
        _isTank1: !isTank2,
        notes: d.notes ?? null,
        // raw fields for Device Info tab
        vehicle:        d.vehicle ?? null,
        vehicle_label:  d.vehicle_label ?? null,
        aws_thing_name: d.aws_thing_name ?? null,
        owner:          d.owner ?? null,
        creation:       d.creation ?? null,
        model:          d.model ?? null,
        manufacturer:   d.manufacturer ?? null,
        purchase_date:  d.purchase_date ?? d.procurement_date ?? null,
        purchase_from:  d.purchase_from ?? d.vendor ?? null,
        vendor:         d.vendor ?? null,
        vendor_model:   d.vendor_model ?? null,
        health_status:  d.health_status ?? 'Healthy',
        warranty_expiry_date: d.warranty_expiry_date ?? d.warranty_expiry ?? null,
        lifespan_status: d.lifespan_status ?? 'Active',
        expected_lifespan_months: d.expected_lifespan_months ?? null,
        end_of_life_date: d.end_of_life_date ?? null,
    };
}

function mapVehicle(v: any): any {
    const colorMap: Record<string, string> = { online: '#12B76A', warning: '#F79009', offline: '#A8B4D0', no_device: '#A8B4D0' };
    const statusMap: Record<string, string> = { online: 'Active', warning: 'Warning', offline: 'Offline', no_device: 'No Device' };
    // Supports both Fleet Vehicle select keys (heavy_truck) and TMS Vehicle Master
    // Link field values (e.g. "Heavy Truck", "Truck") — normalise to lowercase slug
    const typeLabel: Record<string, string>  = {
        heavy_truck: 'Heavy', heavytruck: 'Heavy', 'heavy truck': 'Heavy',
        light_van: 'Light', lightvan: 'Light', 'light van': 'Light',
        passenger_bus: 'Passenger', passengerbus: 'Passenger', 'passenger bus': 'Passenger',
        pickup: 'Pickup',
        truck: 'Truck', other: '',
    };
    const vtKey = (v.vehicle_type || '').toLowerCase().replace(/[-\s]+/g, '_');
    const vtRaw = (v.vehicle_type || '').toLowerCase();
    const suffix = (typeLabel[vtKey] || typeLabel[vtRaw]) ? ` · ${typeLabel[vtKey] || typeLabel[vtRaw]}` : '';
    return {
        id: v.name,
        reg: v.registration_no,
        label: `${v.label}${suffix}`,
        dotColor: colorMap[v.worst_status] ?? '#A8B4D0',
        devCount: v.device_count ?? 0,
        status: statusMap[v.worst_status] ?? 'Unknown',
        onlineCount:  v.online_count  ?? 0,
        offlineCount: v.offline_count ?? 0,
    };
}

function mapAlert(a: any): any {
    const colorMap: Record<string, string> = {
        faulty:          '#F04438',
        in_repair:       '#F79009',
        decommissioned:  '#7A5AF8',
        offline:         '#A8B4D0',
        warning:         '#F79009',
    };
    const state = a.state ?? a.to_state ?? 'unknown';
    const label = state.replace(/_/g, ' ');
    return {
        id:    a.name ?? `${a.device}-${a.event_at}`,
        color: colorMap[a.severity ?? state] ?? '#F79009',
        title: `${formatDisplayImei(a.device)} ${a.type === 'offline' ? 'offline' : '→ ' + label}`,
        meta:  relativeTime(a.event_at),
    };
}

// ── Data Loading ───────────────────────────────────────────
async function loadShadowTimestamps(devices: any[]) {
    try {
        const batch = await deviceService.getLatestTelemetryBatch();
        const map: Record<string, number> = {};
        const ignMap: Record<string, string | null> = {};

        // Build GPS lookup by device_id (IMEI)
        const gpsByImei = new Map<string, any>();
        for (const row of (batch.gps || [])) {
            const imei = String(row.device_id || '').trim();
            if (imei) gpsByImei.set(imei, row);
        }

        // Also build GPS lookup by vehicle name
        const gpsByVeh = new Map<string, any>();
        devices.forEach(d => {
            if (d.device_type_key === 'gps' && d.vehicle) {
                const imei = String(d.imei || '').trim();
                const row = gpsByImei.get(imei);
                if (row) gpsByVeh.set(d.vehicle, row);
            }
        });

        // 1. Process GPS devices from TimescaleDB
        for (const row of (batch.gps || [])) {
            const imei = String(row.device_id || '').trim();
            if (!imei) continue;
            const ms = row.time ? new Date(row.time).getTime() : null;
            if (ms) map[imei] = ms;
            const metrics = row.metrics || {};
            ignMap[imei] = metrics.ignition === 1 ? 'on' : (metrics.ignition === 0 ? 'off' : null);

            const dev = devices.find(d => String(d.imei).trim() === imei);
            if (dev) {
                dev.lat = row.latitude;
                dev.lng = row.longitude;
                if (!dev.connectivity) dev.connectivity = {};
                dev.connectivity.last_latitude = row.latitude;
                dev.connectivity.last_longitude = row.longitude;
                dev.connectivity.telemetry_snapshot = {
                    ...dev.connectivity.telemetry_snapshot,
                    ...metrics,
                    latitude: row.latitude,
                    longitude: row.longitude,
                    device_model: row.device_model,
                    speed: metrics.speed ?? 0,
                    battery_voltage: metrics.battery_voltage,
                    battery_pct: metrics.battery_pct ?? (metrics.battery_voltage && metrics.battery_voltage > 3.8 ? 100 : null),
                    external_voltage: metrics.external_voltage,
                    total_odometer: metrics.total_odometer,
                    tpms: metrics.tpms,
                    time: row.time,
                };
            }
        }

        // 2. Process Temperature Sensors (matched by Dallas ID or vehicle GPS)
        devices.filter(d => d.device_type_key === 'temp').forEach(dev => {
            const devImei = String(dev.imei || '').trim().toUpperCase();
            let matchedRow: any = null;
            let probeTemp: number | null = null;

            for (const [_, row] of gpsByImei) {
                const m = row.metrics || {};
                for (let i = 1; i <= 4; i++) {
                    const dId = String(m[`dallas_temperature_id_${i}`] || '').toUpperCase();
                    if (dId && (devImei.includes(dId) || dId.includes(devImei))) {
                        matchedRow = row;
                        probeTemp = m[`dallas_temperature_${i}`] ?? null;
                        break;
                    }
                }
                if (matchedRow) break;
            }

            if (!matchedRow && dev.vehicle && gpsByVeh.has(dev.vehicle)) {
                matchedRow = gpsByVeh.get(dev.vehicle);
                const m = matchedRow.metrics || {};
                probeTemp = m.dallas_temperature_1 ?? null;
            }

            if (matchedRow) {
                const ms = matchedRow.time ? new Date(matchedRow.time).getTime() : null;
                if (ms) map[dev.imei] = ms;
                dev.lat = matchedRow.latitude;
                dev.lng = matchedRow.longitude;
                if (!dev.connectivity) dev.connectivity = {};
                dev.connectivity.last_latitude = matchedRow.latitude;
                dev.connectivity.last_longitude = matchedRow.longitude;
                dev.connectivity.telemetry_snapshot = {
                    ...dev.connectivity.telemetry_snapshot,
                    temp_c: probeTemp,
                    temperature: probeTemp,
                    latitude: matchedRow.latitude,
                    longitude: matchedRow.longitude,
                    time: matchedRow.time,
                };
            }
        });

        // 3. Process Fuel Level Sensors (matched by gateway, IMEI FUEL-<gps> or vehicle GPS)
        devices.filter(d => d.device_type_key === 'fuel').forEach(dev => {
            const isTank2 = isDeviceTank2(dev);
            dev.tank = isTank2 ? 2 : 1;
            dev._isTank2 = isTank2;
            dev._isTank1 = !isTank2;
            const devImei = String(dev.imei || '').trim();
            const parentGpsImei = devImei.replace('FUEL-', '').replace('-T2', '').replace('-TANK2', '');
            let matchedRow = gpsByImei.get(parentGpsImei);

            if (!matchedRow && dev.gateway_device) {
                const gwDev = devices.find(d => d.name === dev.gateway_device || d.imei === dev.gateway_device);
                if (gwDev && gpsByImei.has(gwDev.imei)) {
                    matchedRow = gpsByImei.get(gwDev.imei);
                }
            }

            if (!matchedRow && dev.vehicle && gpsByVeh.has(dev.vehicle)) {
                matchedRow = gpsByVeh.get(dev.vehicle);
            }

            if (matchedRow) {
                const ms = matchedRow.time ? new Date(matchedRow.time).getTime() : null;
                const m = matchedRow.metrics || {};
                const fVal = isTank2
                    ? (m.reefer_fuel_level_liters ?? m.lls2_fuel_level ?? m.fuel_level_2 ?? null)
                    : (m.fuel_level_liters ?? m.fuel_level ?? m.analog_input_1 ?? m.ul202_02_fuel_level ?? null);
                const fTemp = isTank2
                    ? (m.reefer_fuel_temp ?? m.lls2_temperature ?? m.fuel_temperature_2 ?? null)
                    : (m.fuel_temp ?? m.fuel_temperature ?? null);
                const fPct = isTank2
                    ? (m.reefer_fuel_level_percent ?? null)
                    : (m.fuel_level_percent ?? null);

                if (ms) {
                    map[dev.imei] = ms;
                }
                dev.lat = matchedRow.latitude;
                dev.lng = matchedRow.longitude;
                dev.protocol = 'wired';
                dev.health_status = 'Healthy';
                if (!dev.connectivity) dev.connectivity = {};
                dev.connectivity.protocol = 'wired';
                dev.connectivity.signal_strength = 5;
                dev.connectivity.last_heartbeat_at = matchedRow.time;
                dev.connectivity.last_latitude = matchedRow.latitude;
                dev.connectivity.last_longitude = matchedRow.longitude;

                const prevSnap = dev.connectivity.telemetry_snapshot || {};
                const effectiveFuel = (fVal !== null && fVal > 0) ? fVal : (prevSnap.fuel_level || prevSnap.fuel_level_liters || fVal);
                const effectiveTemp = fTemp !== null ? fTemp : (prevSnap.fuel_temp ?? null);
                const effectivePct = fPct !== null ? fPct : (prevSnap.fuel_pct ?? prevSnap.fuel_level_percent ?? null);

                dev.connectivity.telemetry_snapshot = {
                    ...dev.connectivity.telemetry_snapshot,
                    fuel_level: effectiveFuel,
                    fuel_level_liters: effectiveFuel,
                    fuel_pct: effectivePct,
                    fuel_level_percent: effectivePct,
                    fuel_temp: effectiveTemp,
                    latitude: matchedRow.latitude,
                    longitude: matchedRow.longitude,
                    time: matchedRow.time,
                    tank: isTank2 ? 2 : 1,
                };
            }
        });

        // 4. Process TPMS Sensors (matched by sensor_id or vehicle GPS)
        devices.filter(d => d.device_type_key === 'tpms').forEach(dev => {
            const devImei = String(dev.imei || '').trim();
            const cleanSensorId = devImei.replace('TPMS-', '').toUpperCase();
            let matchedRow: any = null;
            let tpmsItem: any = null;

            for (const [_, row] of gpsByImei) {
                const tpmsList = (row.metrics || {}).tpms || [];
                for (const item of tpmsList) {
                    if (String(item.sensor_id || '').toUpperCase() === cleanSensorId) {
                        matchedRow = row;
                        tpmsItem = item;
                        break;
                    }
                }
                if (matchedRow) break;
            }

            if (!matchedRow && dev.vehicle && gpsByVeh.has(dev.vehicle)) {
                matchedRow = gpsByVeh.get(dev.vehicle);
                const tpmsList = (matchedRow.metrics || {}).tpms || [];
                if (tpmsList.length > 0) {
                    tpmsItem = tpmsList[0];
                }
            }

            if (matchedRow) {
                const ms = matchedRow.time ? new Date(matchedRow.time).getTime() : null;
                if (ms) map[dev.imei] = ms;
                dev.lat = matchedRow.latitude;
                dev.lng = matchedRow.longitude;
                if (!dev.connectivity) dev.connectivity = {};
                dev.connectivity.last_latitude = matchedRow.latitude;
                dev.connectivity.last_longitude = matchedRow.longitude;
                dev.connectivity.telemetry_snapshot = {
                    ...dev.connectivity.telemetry_snapshot,
                    tire_pressure: tpmsItem?.pressure_psi ?? null,
                    temp_c: tpmsItem?.temperature_c ?? null,
                    tpms_data: (matchedRow.metrics || {}).tpms || (tpmsItem ? [tpmsItem] : []),
                    latitude: matchedRow.latitude,
                    longitude: matchedRow.longitude,
                    time: matchedRow.time,
                };
            }
        });

        // 5. Process E-Lock telemetry from TimescaleDB
        for (const row of (batch.elock || [])) {
            const imei = String(row.device_id || '').trim();
            if (!imei) continue;
            const ms = row.time ? new Date(row.time).getTime() : null;
            if (ms && !map[imei]) map[imei] = ms;
            const metrics = row.metrics || {};
            const dev = devices.find(d => String(d.imei).trim() === imei);
            if (dev) {
                dev.lat = row.latitude;
                dev.lng = row.longitude;
                if (!dev.connectivity) dev.connectivity = {};
                dev.connectivity.last_latitude = row.latitude;
                dev.connectivity.last_longitude = row.longitude;
                dev.connectivity.telemetry_snapshot = {
                    ...dev.connectivity.telemetry_snapshot,
                    ...metrics,
                    latitude: row.latitude,
                    longitude: row.longitude,
                    sealed: metrics.sealed,
                    shackle_closed: metrics.shackleClosed,
                    time: row.time,
                };
            }
        }

        shadowTsMap.value = { ...shadowTsMap.value, ...map };
        shadowIgnitionMap.value = { ...shadowIgnitionMap.value, ...ignMap };
        recomputeSummaryFromDevices(devices);
    } catch (err) {
        console.warn('[telemetry] getLatestTelemetryBatch failed, falling back to AWS shadows:', err);
        const withImei = devices.filter(d => d.imei);
        const results = await Promise.allSettled(
            withImei.map(d => deviceService.getDeviceShadow(d.imei))
        );
        const map: Record<string, number> = {};
        const ignMap: Record<string, string | null> = {};
        results.forEach((r, i) => {
            const imei = withImei[i]?.imei;
            if (!imei) return;
            if (r.status === 'fulfilled') {
                ignMap[imei] = r.value?.ignition ?? null;
                const ts = r.value?.timestamp;
                if (ts) {
                    const ms = parseShadowTimestamp(ts);
                    if (ms != null) map[imei] = ms;
                }
            }
        });
        shadowTsMap.value = { ...shadowTsMap.value, ...map };
        shadowIgnitionMap.value = { ...shadowIgnitionMap.value, ...ignMap };
        recomputeSummaryFromDevices(devices);
    }
}

// 'off' → show only Engine Allow; 'on' or unknown → show only Engine Cut
// (unknown defaults to Cut since that's the actionable state for a running vehicle).
function engineIgnition(dev: any): string | null {
    return shadowIgnitionMap.value[dev.imei] ?? null;
}

function recomputeSummaryFromDevices(devices: any[]) {
    const counts = { online: 0, warning: 0, offline: 0, faulty: 0, inactive: 0 };
    devices.forEach(d => {
        const s = deviceStatus(d).toLowerCase() as keyof typeof counts;
        if (s in counts) counts[s]++;
    });
    summary.value = {
        online:  counts.online,
        warning: counts.warning,
        offline: counts.offline,
        faulty:  counts.faulty,
    };
    fleetMeta.value = {
        ...fleetMeta.value,
        deviceCount: devices.length,
    };
}

async function loadDashboard() {
    isLoading.value = true;
    try {
        const [summaryRes, vehiclesRes, alertsRes] = await Promise.allSettled([
            deviceService.getFleetSummary(),
            deviceService.getVehiclesWithDevices(),
            deviceService.getRecentAlerts(5),
        ]);

        const summaryData = summaryRes.status === 'fulfilled' ? (summaryRes.value || {}) : {};
        const vehiclesData = vehiclesRes.status === 'fulfilled' ? (vehiclesRes.value || []) : [];
        const alertsData = alertsRes.status === 'fulfilled' ? (alertsRes.value || []) : [];

        summary.value = {
            online:  summaryData.online  ?? 0,
            warning: summaryData.warning ?? 0,
            offline: summaryData.offline ?? 0,
            faulty:  summaryData.faulty  ?? 0,
        };
        fleetMeta.value = {
            vehicleCount: summaryData.vehicle_count ?? vehiclesData.length,
            deviceCount:  summaryData.total ?? 0,
        };

        vehiclesRaw.value = vehiclesData;
        vehicles.value = vehiclesData.map(mapVehicle);
        // Backend returns the N most recent alerts with no age cutoff — filter to the
        // last 48h here since the panel is meant to surface what's actionable *now*.
        const cutoff48h = Date.now() - 48 * 60 * 60 * 1000;
        recentAlerts.value = alertsData
            .filter(a => a.event_at && new Date(a.event_at).getTime() >= cutoff48h)
            .map(mapAlert);
        lastRefreshed.value = new Date();

        // Ribbon only fires for truly critical states (faulty / decommissioned)
        // — NOT for simply offline, which is normal for provisioned-but-not-yet-connected devices
        const criticalRaw = alertsData.find(a =>
            a.severity === 'faulty' || a.state === 'faulty' || a.state === 'decommissioned'
        ) ?? null;
        if (criticalRaw) {
            ribbonAlert.value = mapAlert(criticalRaw);
            showRibbon.value  = true;
        } else {
            showRibbon.value = false;
        }

        // Load all devices as the primary view
        await switchToAllDevices();

        if (vehicles.value.length > 0) {
            selectedVehicle.value = vehicles.value[0];
        }
    } catch (err) {
        console.error('[FleetA] Dashboard load error:', err);
    } finally {
        isLoading.value = false;
    }
}

async function loadVehicleDevices(vehicle: any) {
    devicesLoading.value = true;
    topDevices.value = [];
    obdDevice.value  = null;
    try {
        const devicesData = await deviceService.getVehicleDevices(vehicle.id);
        const mapped = devicesData.map(buildDevice);
        topDevices.value = mapped.filter((d: any) => d.device_type_key !== 'obd').slice(0, 2);
        obdDevice.value  = mapped.find((d: any) => d.device_type_key === 'obd') ?? null;

        // Show ribbon if any device is offline
        showRibbon.value = mapped.some((d: any) => d.status === 'Offline');
    } catch (err) {
        console.error('[FleetA] Vehicle devices load error:', err);
    } finally {
        devicesLoading.value = false;
    }
}

async function selectVehicle(v: any) {
    selectedVehicle.value = v;
    await loadVehicleDevices(v);
}

// ── Action Button Handler ──────────────────────────────────
async function handleDeviceAction(btn: any) {
    sendQuick(btn.cmd);
    if (!btn.imei || !btn.commandKey) return;
    try {
        const result = await deviceService.dispatchCommand(btn.imei, btn.commandKey);
        if (result?.queued) {
            showInfo('Command queued', `${btn.label} queued for ${btn.imei}. Device offline — will execute when it reconnects.`);
        } else {
            showSuccess('Command sent', `${btn.label} dispatched to ${btn.imei}. Awaiting acknowledgement.`);
        }
    } catch (err: any) {
        const detail = err?.response?.data?.exc_type === 'ValidationError'
            ? 'Device is offline — command queued for when it reconnects.'
            : 'Command failed. Check device connectivity.';
        showError('Command failed', detail);
    }
}


// ── Layout escape-hatch: strip AppLayout padding so shell fills viewport ──
let _savedWrapper: { padding: string; overflow: string; height: string } | null = null;
let _savedContent: { padding: string; overflow: string; height: string } | null = null;

function applyFullScreen() {
    const wrapper = document.querySelector('.layout-content-wrapper') as HTMLElement | null;
    const content = document.querySelector('.layout-content') as HTMLElement | null;
    if (wrapper) {
        _savedWrapper = { padding: wrapper.style.padding, overflow: wrapper.style.overflow, height: wrapper.style.height };
        const wrapperTop = wrapper.getBoundingClientRect().top;
        const availableH = window.innerHeight - wrapperTop;
        wrapper.style.padding  = '0';
        wrapper.style.overflow = 'hidden';
        wrapper.style.height   = `${availableH}px`;
    }
    if (content) {
        _savedContent = { padding: content.style.padding, overflow: content.style.overflow, height: content.style.height };
        content.style.padding        = '0';
        content.style.overflow       = 'hidden';
        // Use pixel height from content's own top (below topbar+breadcrumb) to viewport bottom
        const contentH = window.innerHeight - content.getBoundingClientRect().top;
        content.style.height         = `${contentH}px`;
        content.style.display        = 'flex';
        content.style.flexDirection  = 'column';
    }
}

function restoreLayout() {
    const wrapper = document.querySelector('.layout-content-wrapper') as HTMLElement | null;
    const content = document.querySelector('.layout-content') as HTMLElement | null;
    if (wrapper && _savedWrapper) {
        wrapper.style.padding  = _savedWrapper.padding;
        wrapper.style.overflow = _savedWrapper.overflow;
        wrapper.style.height   = _savedWrapper.height;
    }
    if (content && _savedContent) {
        content.style.padding       = _savedContent.padding;
        content.style.overflow      = _savedContent.overflow;
        content.style.height        = _savedContent.height;
        content.style.display       = '';
        content.style.flexDirection = '';
    }
}

// ── Views & Modal Actions ──────────────────────────────────
function typeLabel(key: string): string {
    const m: Record<string, string> = { gps: 'GPS Tracker', obd: 'OBD-II', lock: 'Smart Lock', fuel: 'Fuel Sensor', cam: 'Camera', can: 'CAN Bus', tpms: 'TPMS', temp: 'Temperature Sensor' };
    return m[key] ?? (key ?? '').toUpperCase();
}

function hydrateFromLocalSnapshots(devices: any[]) {
    const map: Record<string, number> = {};
    const ignMap: Record<string, string | null> = {};

    const gpsTsByVeh: Record<string, number> = {};
    const gpsTsByDevName: Record<string, number> = {};
    devices.forEach(d => {
        const ts = d.connectivity?.last_heartbeat_at || d.last_heartbeat_at;
        if (ts) {
            const ms = new Date(ts).getTime();
            if (!isNaN(ms)) {
                if (d.device_type_key === 'gps') {
                    if (d.vehicle) gpsTsByVeh[d.vehicle] = ms;
                    gpsTsByDevName[d.name] = ms;
                }
            }
        }
    });

    devices.forEach(d => {
        if (d.device_type_key === 'fuel') {
            const isT2 = isDeviceTank2(d);
            d.tank = isT2 ? 2 : 1;
            d._isTank2 = isT2;
            d._isTank1 = !isT2;
        }
        if (d.connectivity?.telemetry_snapshot && typeof d.connectivity.telemetry_snapshot === 'string') {
            try { d.connectivity.telemetry_snapshot = JSON.parse(d.connectivity.telemetry_snapshot); } catch(e) {}
        }
        const snap = d.connectivity?.telemetry_snapshot ?? {};
        const imei = String(d.imei || '').trim();
        if (!imei) return;

        const lat = snap.latitude ?? d.connectivity?.last_latitude;
        const lng = snap.longitude ?? d.connectivity?.last_longitude;
        if (lat != null && lat !== 33.757728) d.lat = lat;
        if (lng != null && lng !== 74.856733) d.lng = lng;

        const ts = d.connectivity?.last_heartbeat_at || d.last_heartbeat_at;
        if (ts) {
            const ms = new Date(ts).getTime();
            if (!isNaN(ms)) map[imei] = ms;
        } else if (d.device_type_key === 'fuel' || d.device_type_key === 'temp' || d.device_type_key === 'tpms') {
            if (d.gateway_device && gpsTsByDevName[d.gateway_device]) {
                map[imei] = gpsTsByDevName[d.gateway_device];
            } else if (d.vehicle && gpsTsByVeh[d.vehicle]) {
                map[imei] = gpsTsByVeh[d.vehicle];
            }
        }
        if (snap.ignition === 1 || snap.ignition === 'on') ignMap[imei] = 'on';
        else if (snap.ignition === 0 || snap.ignition === 'off') ignMap[imei] = 'off';
    });

    if (Object.keys(map).length > 0) {
        shadowTsMap.value = { ...shadowTsMap.value, ...map };
    }
    if (Object.keys(ignMap).length > 0) {
        shadowIgnitionMap.value = { ...shadowIgnitionMap.value, ...ignMap };
    }
    recomputeSummaryFromDevices(devices);
}

async function switchToAllDevices() {
    centreView.value = 'all-devices';
    heroBannerCollapsed.value = false;
    allDevicesLoading.value = true;
    allDevicesFlat.value = [];
    try {
        // 1. Load devices immediately so the UI appears fast
        allDevicesFlat.value = await deviceService.getAllFleetDevices();
        // Instant telemetry hydration from database snapshot (< 1ms)
        hydrateFromLocalSnapshots(allDevicesFlat.value);
        // Fetch fresh batch in background (sub-10ms via Redis cache)
        loadShadowTimestamps(allDevicesFlat.value).catch(() => {});

        // 2. Sync E-Lock connectivity from AWS shadows in the background.
        //    When done, silently refresh the device list so updated online/offline status appears.
        deviceService.syncElockConnectivity()
            .then(() => deviceService.getAllFleetDevices())
            .then(fresh => {
                allDevicesFlat.value = fresh;
                recomputeSummaryFromDevices(fresh);
            })
            .catch(() => {});
    } catch (err: any) {
        showError('Load failed', 'Could not load fleet devices.');
    } finally {
        allDevicesLoading.value = false;
    }
}

async function confirmDeleteDevice(dev: any) {
    if (dev._synthetic) { showError('Not a real device', 'This is a Fuel/TPMS reading embedded in a GPS device — delete the GPS device instead.'); return; }
    if (deletingDevice.value === dev.name) {
        // Second click = confirmed
        try {
            await deviceService.deleteDevice(dev.name);
            allDevicesFlat.value = allDevicesFlat.value.filter(d => d.name !== dev.name);
            showInfo(`Device ${dev.imei} deleted from Frappe.`);
        } catch {
            showError('Delete failed', 'Could not delete device.');
        } finally {
            deletingDevice.value = null;
        }
    } else {
        deletingDevice.value = dev.name;
    }
}

async function provisionDevice(dev: any) {
    if (dev._synthetic) { showError('Not a real device', 'This is a Fuel/TPMS reading embedded in a GPS device — provision the GPS device instead.'); return; }
    if (provisioningDevice.value === dev.name) {
        // Second click = confirmed
        provisioningDevice.value = `${dev.name}__loading`;
        try {
            const result = await deviceService.provisionFleetDevice(dev.name);
            const thing = result.aws_thing ?? '';
            // Also activate the device if it's currently inactive
            try {
                await deviceService.changeLifecycleState(dev.name, 'active');
                showSuccess('Device provisioned & activated', `${dev.imei} is registered in AWS IoT${thing ? ` (${thing})` : ''} and set to Active.`);
            } catch {
                showSuccess('Device provisioned', `${dev.imei} is now registered in AWS IoT${thing ? ` (${thing})` : ''}. Use the Activate button to set it Active.`);
            }
            // Refresh the row in-place so table updates without full reload
            const refreshed = await deviceService.getAllFleetDevices();
            allDevicesFlat.value = refreshed;
        } catch (err: any) {
            const msg = err?.response?.data?.exception ?? err?.response?.data?._server_messages ?? 'AWS IoT provisioning failed.';
            showError('Provisioning failed', String(msg).replace(/<[^>]+>/g, '').slice(0, 200));
        } finally {
            provisioningDevice.value = null;
        }
    } else {
        // First click — show inline confirm, cancel any pending delete
        deletingDevice.value = null;
        provisioningDevice.value = dev.name;
    }
}

const deactivatingDevice = ref<string | null>(null);

async function confirmDeactivateDevice(dev: any) {
    if (dev._synthetic) { showError('Not a real device', 'Synthetic telemetry device cannot be deactivated.'); return; }
    try {
        await deviceService.deactivateDevice(dev.name, 'Manual deactivation from Device Dashboard');
        showSuccess('Device deactivated', `${dev.imei} is now deactivated and uncoupled from vehicle.`);
        const refreshed = await deviceService.getAllFleetDevices();
        allDevicesFlat.value = refreshed;
    } catch (err: any) {
        const msg = err?.response?.data?.exception ?? err?.message ?? 'Could not deactivate device.';
        showError('Deactivation failed', String(msg).replace(/<[^>]+>/g, '').slice(0, 200));
    } finally {
        deactivatingDevice.value = null;
    }
}

async function runHealthCheck(dev: any) {
    if (dev._synthetic) { showError('Not a real device', 'Synthetic telemetry device cannot be checked.'); return; }
    try {
        const res = await deviceService.triggerHealthCheck(dev.name);
        const status = res.health_status || 'Healthy';
        const diag = res.diagnostic_summary ?? 'Diagnostics updated';
        if (status === 'Healthy') {
            showSuccess(`Health Check: ${dev.imei}`, `Status: Healthy (${diag})`);
        } else {
            showInfo(`Health Check: ${dev.imei}`, `Status: ${status} (${diag})`);
        }
        const refreshed = await deviceService.getAllFleetDevices();
        allDevicesFlat.value = refreshed;
    } catch (err: any) {
        const msg = err?.response?.data?.exception ?? err?.message ?? 'Could not run diagnostic health check.';
        showError('Health Check failed', String(msg).replace(/<[^>]+>/g, '').slice(0, 200));
    }
}

const activatingDevice = ref<string | null>(null);

async function activateDevice(dev: any) {
    if (dev._synthetic) { showError('Not a real device', 'This is a Fuel/TPMS reading embedded in a GPS device — activate the GPS device instead.'); return; }
    activatingDevice.value = `${dev.name}__loading`;
    try {
        await deviceService.reactivateDevice(dev.name);
        showSuccess('Device activated', `${dev.imei} is now Active and ready to receive commands.`);
        const refreshed = await deviceService.getAllFleetDevices();
        allDevicesFlat.value = refreshed;
    } catch (err: any) {
        try {
            await deviceService.changeLifecycleState(dev.name, 'active');
            showSuccess('Device activated', `${dev.imei} is now Active.`);
            const refreshed = await deviceService.getAllFleetDevices();
            allDevicesFlat.value = refreshed;
        } catch (err2: any) {
            const msg = err2?.response?.data?.exception ?? err2?.message ?? 'Could not activate device.';
            showError('Activation failed', String(msg).replace(/<[^>]+>/g, '').slice(0, 200));
        }
    } finally {
        activatingDevice.value = null;
    }
}

async function switchToCertificates() {
    centreView.value = 'certificates';
    certLoading.value = true;
    awsDevices.value = [];
    try {
        awsDevices.value = await deviceService.getAwsDevices();
        // Also pre-load company options for the import dialog
        if (!addDeviceOptions.value.companies.length) {
            addDeviceOptions.value = await deviceService.getAddDeviceOptions();
        }
    } catch (err: any) {
        showError('AWS IoT', err?.response?.data?.exception ?? 'Could not load AWS IoT devices.');
    } finally {
        certLoading.value = false;
    }
}

async function bulkImportAll() {
    bulkImporting.value = true;
    try {
        const company = addDeviceOptions.value.companies[0]?.name;
        const result = await deviceService.bulkImportAwsDevices(company);
        const n = result.imported.length;
        const e = result.errors.length;
        if (n > 0) {
            showSuccess('Bulk Import Complete', `${n} device${n > 1 ? 's' : ''} imported to fleet.${e ? ` ${e} failed — check error log.` : ''}`);
        } else if (e > 0) {
            showError('Import Failed', `${e} error${e > 1 ? 's' : ''} occurred. Check Frappe error log.`);
        } else {
            showInfo('Nothing to import', 'All AWS IoT devices are already registered.');
        }
        await switchToCertificates();
        await loadDashboard();
    } catch (err: any) {
        showError('Bulk import failed', err?.response?.data?.exception ?? 'Unknown error.');
    } finally {
        bulkImporting.value = false;
    }
}

function _downloadBlob(content: string, filename: string, mime = 'application/octet-stream') {
    const blob = new Blob([content], { type: mime });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    a.click();
    URL.revokeObjectURL(a.href);
}

async function downloadCertificate(d: any) {
    certDownloading.value = d.imei;
    try {
        const r = await deviceService.getDeviceCertificate(d.imei);
        const imei = d.imei;

        if (!r.certificate_arn && !r.download_url && !r.certificate_pem) {
            showError('Unknown response', `Lambda returned: ${JSON.stringify(r._raw ?? r).slice(0, 300)}`);
            return;
        }

        // Open policy selection modal first — download happens after attach
        certPolicyModal.value = {
            visible:         true,
            certificate_arn: r.certificate_arn ?? '',
            certificate_id:  r.certificate_id  ?? '',
            imei,
            policies:        [],
            selectedPolicy:  '',
            loading:         true,
            attaching:       false,
            certData:        r,
        };
        try {
            certPolicyModal.value.policies = await deviceService.listIotPolicies();
        } catch {
            showError('Policies', 'Could not load IoT policies from AWS.');
        } finally {
            certPolicyModal.value.loading = false;
        }
    } catch (err: any) {
        showError('Certificate error', err?.response?.data?.exception ?? 'Could not fetch certificate from AWS IoT.');
    } finally {
        certDownloading.value = null;
    }
}

function _triggerCertDownload(imei: string, r: any) {
    if (r.download_url) {
        window.open(r.download_url, '_blank');
    } else if (r.certificate_pem) {
        _downloadBlob(r.certificate_pem, `${imei}-certificate.pem`, 'application/x-pem-file');
        if (r.private_key) _downloadBlob(r.private_key, `${imei}-private.key`, 'application/x-pem-file');
        if (r.public_key)  _downloadBlob(r.public_key,  `${imei}-public.key`,  'application/x-pem-file');
    }
}

async function attachPolicy() {
    const m = certPolicyModal.value;
    if (!m.selectedPolicy) { showError('Validation', 'Please select a policy version.'); return; }
    m.attaching = true;
    try {
        await deviceService.attachCertificatePolicy(m.certificate_arn, m.selectedPolicy, m.imei);
        showSuccess('Policy attached', `"${m.selectedPolicy}" attached to certificate for ${m.imei}. Downloading certificate…`);
        certPolicyModal.value.visible = false;
        // Now download the certificate
        if (m.certData) {
            _triggerCertDownload(m.imei, m.certData);
        }
    } catch (err: any) {
        showError('Attach failed', err?.response?.data?.exception ?? 'Could not attach policy. Check AWS IoT console.');
    } finally {
        m.attaching = false;
    }
}

function importAwsThing(d: any) {
    importDialog.value = {
        visible:         true,
        thing_name:      d.thing_name || d.imei || '',
        imei:            d.imei || '',
        device_type_key: d.device_type || 'gps',
        company:         addDeviceOptions.value.companies[0]?.name ?? '',
    };
}

async function confirmImport() {
    const dlg = importDialog.value;
    if (!dlg.company) { showError('Validation', 'Please select a company.'); return; }
    importingThing.value = dlg.thing_name || dlg.imei;
    importDialog.value.visible = false;
    try {
        await deviceService.importAwsDevice({
            thing_name:      dlg.thing_name || dlg.imei || '',
            imei:            dlg.imei || '',
            device_type_key: dlg.device_type_key,
            company:         dlg.company,
        });
        showSuccess('Imported', `${dlg.thing_name} is now registered in the fleet.`);
        await switchToCertificates();
        await loadDashboard();
    } catch (err: any) {
        const msg = err?.response?.data?.exception ?? 'Import failed.';
        showError('Import failed', String(msg).replace(/<[^>]+>/g, '').slice(0, 200));
    } finally {
        importingThing.value = null;
    }
}

function handleSensorCmd(cmdKey: string) {
    if (!selectedDeviceDetail.value) return;
    const d = selectedDeviceDetail.value;
    if (cmdKey === 'locate_now') {
        const pImei = d.parent_gps_imei || parentGpsImei.value;
        if (pImei) {
            deviceService.dispatchCommand(pImei, 'location_10s')
                .then(() => showSuccess('Location Ping Dispatched', `Ping dispatched to coupled GPS ${formatDisplayImei(pImei)} for vehicle ${d.vehicle_label || d.vehicle}.`))
                .catch(() => showInfo('Ping Queued', `Ping queued for coupled GPS ${formatDisplayImei(pImei)}.`));
        } else {
            showInfo('Sensor Location', `No coupled GPS gateway assigned to vehicle ${d.vehicle_label || d.vehicle || '—'}.`);
        }
    } else if (cmdKey === 'pair_ble') {
        showSuccess('BLE Pairing Mode', `Listening for advertising packets from BLE sensor ${formatDisplayImei(d.imei)}...`);
    } else if (cmdKey === 'set_psi_range') {
        showSuccess('PSI Threshold Updated', `Tyre pressure envelope configured for ${formatDisplayImei(d.imei)}.`);
    }
}

async function openDeviceDetail(d: any) {
    const snap = d.connectivity?.telemetry_snapshot ?? {};
    let liveLat = snap.latitude ?? (d.lat && d.lat !== 33.757728 ? d.lat : null) ?? (d.connectivity?.last_latitude && d.connectivity?.last_latitude !== 33.757728 ? d.connectivity?.last_latitude : null);
    let liveLng = snap.longitude ?? (d.lng && d.lng !== 74.856733 ? d.lng : null) ?? (d.connectivity?.last_longitude && d.connectivity?.last_longitude !== 74.856733 ? d.connectivity?.last_longitude : null);

    // Resolve parent GPS if device is a sensor (temp, fuel, tpms)
    let pGps: any = null;
    const isSensor = ['temp', 'fuel', 'tpms'].includes(d.device_type_key);
    if (isSensor) {
        if (d.vehicle) {
            pGps = allDevicesFlat.value.find(x => x.vehicle === d.vehicle && x.device_type_key === 'gps');
        }
        if (!pGps && d.imei && String(d.imei).startsWith('FUEL-')) {
            const rawGpsImei = String(d.imei).replace('FUEL-', '').replace(/-T\d+$/i, '').replace(/-TANK\d+$/i, '');
            pGps = allDevicesFlat.value.find(x => String(x.imei).trim() === rawGpsImei);
        }
        if (pGps) {
            parentGpsImei.value = pGps.imei;
            if (!liveLat || !liveLng) {
                liveLat = pGps.lat ?? pGps.connectivity?.last_latitude ?? pGps.connectivity?.telemetry_snapshot?.latitude;
                liveLng = pGps.lng ?? pGps.connectivity?.last_longitude ?? pGps.connectivity?.telemetry_snapshot?.longitude;
            }
        } else {
            parentGpsImei.value = null;
        }
    } else {
        parentGpsImei.value = null;
    }

    const isTank2 = d.device_type_key === 'fuel' && isDeviceTank2(d);
    const fuelTypeName = isTank2 ? 'Fuel Sensor (Tank 2 / Secondary)' : (d.vehicle ? 'Fuel Sensor (Tank 1 / Primary)' : 'Fuel Level Sensor');

    selectedDeviceDetail.value = {
        ...d,
        lat: liveLat,
        lng: liveLng,
        parent_gps_imei: parentGpsImei.value,
        tank: isTank2 ? 2 : 1,
        _isTank2: isTank2,
        _isTank1: !isTank2,
        type: d.type || fuelTypeName,
    };
    cmdDropdownId.value = null;
    shadowLoading.value = true;
    loadDeviceHistory(d.imei);

    // Populate deviceShadow immediately from live telemetry snapshot or parent GPS
    const pSnap = pGps?.connectivity?.telemetry_snapshot ?? {};
    const effectiveSnap = { ...pSnap, ...snap };
    const ignVal = effectiveSnap.ignition;
    const ign = ignVal === 1 || ignVal === 'on' ? 'on' : (ignVal === 0 || ignVal === 'off' ? 'off' : null);
    const batt = d.battery_health_percent ?? effectiveSnap.battery_pct ?? effectiveSnap.battery_level ?? (effectiveSnap.battery_voltage && effectiveSnap.battery_voltage > 3.8 ? 100 : null);
    const t2Fuel = snap.reefer_fuel_level_liters ?? snap.fuel_level_liters ?? snap.fuel_level ?? pSnap.reefer_fuel_level_liters ?? pSnap.lls2_fuel_level ?? pSnap.fuel_level_2 ?? null;
    const t2Temp = snap.reefer_fuel_temp ?? snap.fuel_temp ?? snap.fuel_temperature ?? pSnap.reefer_fuel_temp ?? pSnap.lls2_temperature ?? pSnap.fuel_temperature_2 ?? null;
    const t2Pct = snap.reefer_fuel_level_percent ?? snap.fuel_pct ?? pSnap.reefer_fuel_level_percent ?? null;
    const rawDallas = effectiveSnap.temp_c ?? effectiveSnap.temperature ?? effectiveSnap.dallas_temperature_1;
    const cleanDallas = rawDallas != null ? Number(Number(rawDallas).toFixed(1)) : null;

    deviceShadow.value = {
        speed: d.connectivity?.last_speed_kmh ?? effectiveSnap.speed ?? null,
        ignition: ign,
        movement: effectiveSnap.movement === 1 || effectiveSnap.movement === true || !!effectiveSnap.speed,
        battery_level: batt,
        battery_voltage: effectiveSnap.battery_voltage ?? null,
        external_voltage: effectiveSnap.external_voltage ?? null,
        gsm_signal: d.connectivity?.signal_strength ?? effectiveSnap.gsm_signal ?? null,
        satellites: effectiveSnap.satellites ?? null,
        latitude: liveLat,
        longitude: liveLng,
        timestamp: shadowTsMap.value[d.imei] ?? shadowTsMap.value[pGps?.imei] ?? effectiveSnap.time ?? d.connectivity?.last_heartbeat_at ?? null,
        fuel_level: isTank2 ? (t2Fuel != null ? Number(Number(t2Fuel).toFixed(1)) : null) : (effectiveSnap.fuel_level_liters != null ? Number(Number(effectiveSnap.fuel_level_liters).toFixed(1)) : (effectiveSnap.fuel_level != null ? Number(Number(effectiveSnap.fuel_level).toFixed(1)) : null)),
        fuel_level_liters: isTank2 ? (t2Fuel != null ? Number(Number(t2Fuel).toFixed(1)) : null) : (effectiveSnap.fuel_level_liters != null ? Number(Number(effectiveSnap.fuel_level_liters).toFixed(1)) : (effectiveSnap.fuel_level != null ? Number(Number(effectiveSnap.fuel_level).toFixed(1)) : null)),
        fuel_pct: isTank2 ? (t2Pct != null ? Math.round(t2Pct) : null) : (effectiveSnap.fuel_level_percent != null ? Math.round(effectiveSnap.fuel_level_percent) : (effectiveSnap.fuel_pct != null ? Math.round(effectiveSnap.fuel_pct) : null)),
        fuel_temp: isTank2 ? (t2Temp != null ? Number(Number(t2Temp).toFixed(1)) : null) : (effectiveSnap.fuel_temp != null ? Number(Number(effectiveSnap.fuel_temp).toFixed(1)) : (effectiveSnap.fuel_temperature != null ? Number(Number(effectiveSnap.fuel_temperature).toFixed(1)) : null)),
        temp_c: cleanDallas,
        tire_pressure: effectiveSnap.tire_pressure ?? effectiveSnap.tpms_data?.[0]?.pressure_psi ?? null,
        tpms_temp: effectiveSnap.temp_c ?? effectiveSnap.tpms_data?.[0]?.temperature_c ?? null,
        tpms_data: effectiveSnap.tpms_data ?? [],
        sealed: effectiveSnap.sealed ?? null,
        shackle_closed: effectiveSnap.shackle_closed ?? null,
    };

    try {
        const shadow = await deviceService.getDeviceShadow(d.imei);
        if (shadow && Object.keys(shadow).length > 0) {
            const sTank2 = shadow.is_tank2 || shadow.tank === 2 || isTank2;
            deviceShadow.value = {
                ...deviceShadow.value,
                ...shadow,
                tank: sTank2 ? 2 : 1,
            };
            selectedDeviceDetail.value = {
                ...selectedDeviceDetail.value,
                tank: sTank2 ? 2 : 1,
                _isTank2: sTank2,
                _isTank1: !sTank2,
                type: sTank2 ? 'Fuel Sensor (Tank 2 / Secondary)' : (selectedDeviceDetail.value.vehicle ? 'Fuel Sensor (Tank 1 / Primary)' : 'Fuel Level Sensor'),
                lat: shadow.latitude || selectedDeviceDetail.value.lat,
                lng: shadow.longitude || selectedDeviceDetail.value.lng,
            };
        }
    } catch (e) {
        console.warn('[openDeviceDetail] getDeviceShadow fallback to snapshot:', e);
    } finally {
        shadowLoading.value = false;
    }
}

function closeDeviceDetail() {
    selectedDeviceDetail.value = null;
    deviceShadow.value         = null;
    deviceHistory.value        = [];
    historyError.value         = null;
    historyNote.value          = null;
    historyNeverSeen.value     = false;
    historySource.value        = '';
    dpTab.value = 'overview';
    diagResults.value    = {};
    diagRunning.value    = null;
    diagActiveCmd.value  = null;
    diagParamValues.value = {};
}

// ── Diagnostics catalog ────────────────────────────────────
// HHD GPS E-Lock Troubleshooting Guide — sourced from HHD_ELock_Troubleshooting_Guide.pdf
const ELOCK_TROUBLESHOOT = [
    {
        title: 'Lock Won\'t Turn On',
        icon: '<path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/>',
        issues: [
            {
                sub: 'Screen is completely blank',
                steps: [
                    'Connect to USB charger — wait 10–15 minutes. Look for the charging lightning bolt icon on the screen.',
                    'Press and hold the power button for 3–5 seconds.',
                    'Ensure charging cable is firmly connected and port is clean and dry.',
                    'Try a different USB cable or charger to rule out a faulty cable.',
                ],
                tip: 'Screen may stay off to save power if battery is very low. Give it at least 15 minutes before concluding fault.',
                contact: 'Screen blank after full charge (1–2 hours) — lock may need replacement.',
            },
            {
                sub: 'Screen on but showing alarm or wrong icons',
                steps: [
                    'Check cover screws on the back — tighten firmly with a screwdriver.',
                    'After tightening, unlock and re-lock via app or platform to clear alarm.',
                    'Icon reference: padlock = locked, open padlock = unlocked, lightning bolt = charging, signal bars = network.',
                ],
                tip: 'If you recently installed a SIM card and alarm icon appeared, tighten all cover screws — solves it in most cases.',
                contact: 'Alarm persists after tightening screws and re-locking.',
            },
        ],
    },
    {
        title: 'Not Showing Online',
        icon: '<path d="M1 6s4-4 11-4 11 4 11 4"/><path d="M1 18s4-4 11-4 11 4 11 4"/><circle cx="12" cy="12" r="3"/><line x1="2" y1="2" x2="22" y2="22"/>',
        issues: [
            {
                sub: 'Lock shows offline on the platform',
                steps: [
                    'Check SIM card has an active data plan — call your SIM provider to confirm mobile data is enabled.',
                    'Open back cover, remove SIM card, re-insert firmly. A loose SIM stops the connection.',
                    'Confirm lock has enough battery. Charge it and try again.',
                    'Via HHDLINK app → Settings → Parameter — verify server address and port are correct.',
                    'Move lock outdoors to better mobile signal area. Indoors or underground can block connection.',
                ],
                tip: 'Lock connects via mobile data like a phone. If SIM has no data credit or APN setting is wrong, it cannot go online.',
                contact: 'Still offline after checking SIM and settings.',
            },
            {
                sub: 'Lock keeps connecting and disconnecting',
                steps: [
                    'Move lock to a location with stronger mobile signal — weak signal is the most common cause.',
                    'Check if battery is low — low battery causes unstable connections. Charge fully.',
                    'If you recently changed settings, restore defaults via app and re-enter only required settings.',
                ],
                tip: 'Repeated connect/disconnect is almost always caused by weak mobile signal at the lock\'s location.',
                contact: 'Problem continues in a location with good signal.',
            },
        ],
    },
    {
        title: 'Location Wrong or Missing',
        icon: '<circle cx="12" cy="12" r="3"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3"/>',
        issues: [
            {
                sub: 'Location on the map is wrong or not updating',
                steps: [
                    'Move lock to an open outdoor area with a clear sky view. GPS does not work indoors, underground, or near tall buildings.',
                    'Wait 5–10 minutes after moving outdoors — lock needs time to get a fresh GPS signal.',
                    'Check the lock is actually online — if offline, location will not update even if GPS is working.',
                    'If stationary for a long time, lock may be in power-save mode. Moving it will wake it up.',
                ],
                tip: 'GPS signals come from satellites in the sky. Any roof, building, or tunnel blocks the signal.',
                contact: 'Location consistently wrong outdoors after 10+ minutes — GPS antenna may be damaged.',
            },
            {
                sub: 'Location not updating during transport',
                steps: [
                    'Check the reporting interval in HHDLINK app. A long interval (e.g. every hour) means infrequent updates.',
                    'Ask administrator to reduce the reporting interval for more frequent position updates.',
                    'Ensure lock has mobile signal during transport — updates resume once signal is restored.',
                ],
                tip: 'Use "Set Interval" in Diagnostics tab to reduce the reporting interval. Shorter interval = more battery use.',
                contact: null,
            },
        ],
    },
    {
        title: 'Won\'t Lock or Unlock',
        icon: '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
        issues: [
            {
                sub: 'Lock won\'t unlock from the app or platform',
                steps: [
                    'Check that lock is showing online on the platform. If offline, commands cannot reach it.',
                    'Wait a moment and try again — if in power-save mode, lock may take a few seconds to wake up.',
                    'Try unlocking via HHDLINK app using Bluetooth — works even without mobile signal if you are close.',
                    'Check you have the correct permission to unlock — contact administrator if unsure.',
                    'As a backup, send SMS to the lock\'s SIM number: HL66556688:OPEN (replace password if changed).',
                ],
                tip: 'If the lock is offline, no remote command will work. Getting it back online is always the first step.',
                contact: 'Lock is online but still does not respond to unlock commands.',
            },
            {
                sub: 'Unlock confirmed but shackle won\'t come out',
                steps: [
                    'Press or pull the shackle firmly — some models require a push down before pulling up.',
                    'If screen shows open padlock icon, motor has released. Apply gentle upward pressure on shackle.',
                    'Check for dirt, rust, or damage around the shackle hole that may be obstructing it.',
                    'Try locking again then unlocking again — this can reset the motor position.',
                ],
                tip: 'Screen showing unlocked means the motor has released. If shackle is still stuck, the issue is a physical obstruction.',
                contact: 'Shackle will not come out despite successful unlock — do not force it.',
            },
            {
                sub: 'Lock won\'t seal after inserting shackle',
                steps: [
                    'Push shackle all the way down until you feel or hear it click into place.',
                    'Check screen for a motor-stuck alarm icon — means shackle was not correctly seated.',
                    'Remove shackle and re-insert firmly and squarely — do not insert at an angle.',
                    'If auto-seal is expected, confirm it is enabled in app settings.',
                ],
                tip: 'Always push the shackle all the way in before expecting the lock to seal. Partial insertion will not trigger the motor.',
                contact: 'Lock repeatedly fails to seal despite correct shackle insertion.',
            },
        ],
    },
    {
        title: 'Card or App Not Working',
        icon: '<rect x="2" y="5" width="20" height="14" rx="2"/><line x1="2" y1="10" x2="22" y2="10"/>',
        issues: [
            {
                sub: 'Swipe card not unlocking or locking',
                steps: [
                    'Hold card close to the card reader area (near the NFC symbol on the lock face).',
                    'Hold the card still for 1–2 seconds instead of swiping quickly.',
                    'Check if your card has been registered to this lock. Contact administrator to register it.',
                    'If lock uses geo-fence zones, your card may be restricted to certain locations or times.',
                    'Try a different registered card to confirm whether the issue is the card or the lock.',
                ],
                tip: 'Your card must be registered to the lock by your administrator before it will work.',
                contact: 'Registered card consistently fails.',
            },
            {
                sub: 'HHDLINK app not connecting via Bluetooth',
                steps: [
                    'Make sure Bluetooth is turned on on your phone.',
                    'Grant HHDLINK app location permission — Android and iOS require location access for Bluetooth scanning.',
                    'Stand within 1–2 metres of the lock.',
                    'Wake the lock by touching or moving it slightly — in power-save mode lock stops Bluetooth broadcasting.',
                    'Close and reopen HHDLINK app, then scan again.',
                    'If prompted for a password, the default is 12341234.',
                ],
                tip: 'You must be physically close to the lock for Bluetooth to work. Bluetooth has a short range by design.',
                contact: 'Lock never appears in app even after waking it and being close.',
            },
        ],
    },
    {
        title: 'Battery Problem',
        icon: '<rect x="2" y="7" width="16" height="10" rx="2"/><path d="M22 11v2"/><line x1="6" y1="11" x2="6" y2="13"/><line x1="10" y1="11" x2="10" y2="13"/>',
        issues: [
            {
                sub: 'Battery draining too fast',
                steps: [
                    'Check location update interval in app. Very short interval (e.g. every 10 s) drains battery quickly.',
                    'Avoid leaving lock in areas with very poor mobile signal — constantly searching for signal drains battery.',
                    'Ask administrator to enable static power-save mode — reduces reporting when no movement detected.',
                    'Charge the lock regularly. Do not let it fully drain before recharging.',
                ],
                tip: 'More frequent position reporting = faster battery drain. Balance update frequency with battery life.',
                contact: null,
            },
            {
                sub: 'Lock won\'t charge or charges very slowly',
                steps: [
                    'Try a different USB cable and charger — a damaged cable is the most common cause.',
                    'Clean the charging port gently with a dry cloth — dust or moisture can block charging.',
                    'Use a standard 5V/1A or higher USB adapter. Weak adapters may charge too slowly.',
                    'If battery is completely flat, wait up to 5 minutes before any icon appears — this is normal.',
                ],
                tip: 'A damaged USB cable is the most common cause of slow or failed charging. Always try a different cable first.',
                contact: 'Lock does not charge at all after trying different cables and adapters.',
            },
        ],
    },
    {
        title: 'Alarm Keeps Going Off',
        icon: '<path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/>',
        issues: [
            {
                sub: 'Tamper or shell alarm keeps triggering',
                steps: [
                    'Check cover screws on the back — even slightly loose screws trigger a tamper alarm.',
                    'Use a screwdriver to firmly tighten all cover screws.',
                    'After tightening, unlock and re-lock via app or platform to reset the alarm.',
                    'If SIM cover was recently opened, make sure it is fully closed and all screws are tight.',
                ],
                tip: 'Loose cover screws are the most common cause of false tamper alarms, especially after SIM card installation.',
                contact: 'Tamper alarm continues after confirming all screws are tight and lock is undamaged.',
            },
            {
                sub: 'Shackle cut or disconnection alarm',
                steps: [
                    'Physically inspect the shackle (U-shaped bar or wire rope) for any damage, cuts, or signs of tampering.',
                    'If shackle is intact, check it is fully and correctly seated in the lock body — partial insertion can trigger false alarm.',
                    'Re-insert shackle firmly and re-seal the lock, then check if alarm clears on the platform.',
                ],
                tip: 'A genuine shackle cut alarm means the lock may have been physically tampered with. Treat this alert seriously.',
                contact: 'Shackle appears intact but alarm persists, or shackle has actually been cut — contact support and security team immediately.',
            },
        ],
    },
    {
        title: 'First-Time Setup Issue',
        icon: '<circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>',
        issues: [
            {
                sub: 'Lock not appearing in the platform after setup',
                steps: [
                    'Confirm the lock\'s device ID (printed on label, usually 12 digits) matches what was registered in your account.',
                    'Make sure SIM card is inserted and active with a mobile data plan.',
                    'Connect via Bluetooth in HHDLINK app → Settings → Parameter — verify server address and port.',
                    'After confirming settings, wait 2–3 minutes for lock to come online, then check platform.',
                    'Log out and log back into the platform to refresh the device list.',
                ],
                tip: 'Device ID must be exactly 12 digits. If shorter, leading zeros must be added.',
                contact: 'Lock still does not appear after confirming all settings.',
            },
            {
                sub: 'SIM card not working after installation',
                steps: [
                    'Confirm SIM is data-enabled (not voice-only). Ask carrier to confirm mobile data is activated.',
                    'Disable the SIM PIN before inserting — the lock cannot enter a PIN code automatically.',
                    'Re-seat SIM card firmly. Gold contacts face down with the notch aligned correctly.',
                    'Close and tighten all cover screws after re-inserting. Wait 2–3 minutes for lock to register on network.',
                    'In HHDLINK app → Settings → Parameter → APN — enter the correct APN for your SIM carrier.',
                ],
                tip: 'The APN setting is essential. Without the correct APN, the lock cannot use mobile data even if the SIM is active.',
                contact: 'Lock still won\'t connect after setting correct APN and verifying SIM.',
            },
        ],
    },
];

/** True when the currently open device detail is an E-Lock */
const isLockDevice = computed(() =>
    (selectedDeviceDetail.value?.device_type_key ?? '').toLowerCase().includes('lock')
);

const diagCatalog = computed<DiagGroup[]>(() => {
    const d = selectedDeviceDetail.value;
    if (!d) return [];
    const isLock = (d.device_type_key ?? '').toLowerCase().includes('lock')
        || (d.iconClass ?? '') === 'lock';

    if (isLock) {
        // HHD GPS E-Lock — REST API + SMS
        return [
            {
                category: 'Lock Control',
                commands: [
                    { key: 'seal',   label: 'Seal (Lock)',   desc: 'Remotely lock/seal the shackle via AWS IoT Core → TCP server → device.', smsEquivalent: 'HL66556688: LOCK' },
                    { key: 'unseal', label: 'Unseal (Unlock)', desc: 'Remotely unlock/unseal the shackle via AWS IoT Core. If offline, try SMS backup.', smsEquivalent: 'HL66556688: OPEN' },
                ],
            },
            {
                category: 'Data & Reporting',
                commands: [
                    { key: 'trigger_upload', label: 'Force Data Upload', desc: 'Triggers an immediate GPS position upload from the device without waiting for the next scheduled interval.' },
                    { key: 'set_interval',   label: 'Set Report Interval', desc: 'Set how often (in seconds) the device sends GPS position updates. Shorter = more accurate but drains battery faster.', params: [{ name: 'interval', placeholder: 'seconds, e.g. 30', required: true }] },
                ],
            },
            {
                category: 'Configuration (SMS only)',
                commands: [
                    { key: 'sms_info', label: 'Query Device Info', desc: 'Device replies with current IP, APN, reporting interval and firmware version.', smsEquivalent: 'HL66556688: INFO' },
                    { key: 'sms_apn',  label: 'Set APN', desc: 'Configure SIM card APN for mobile data. Required if lock cannot connect after SIM change.', smsEquivalent: 'HL66556688: APN, <apn_name>, , ', params: [{ name: 'apn', placeholder: 'e.g. airtelgprs.com', required: true }] },
                    { key: 'sms_ip',   label: 'Set Server IP & Port', desc: 'Configure server IP, port and device ID. Use if lock is not connecting to platform.', smsEquivalent: 'HL66556688: IP, <server_ip>, <port>, <device_id>, <interval>', params: [{ name: 'server_ip', placeholder: '13.206.141.0' }, { name: 'port', placeholder: '3809' }] },
                    { key: 'factory_reset', label: 'Factory Reset', desc: 'Resets ALL settings to factory defaults. No password required. Re-configure APN and server after reset.', smsEquivalent: 'DEFAULT*HHD', danger: true },
                ],
            },
        ];
    }

    // FMC650 GPS Tracker — REST API (GPRS) with SMS equivalents
    return [
        {
            category: 'Status & Info',
            commands: [
                { key: 'getinfo',   label: 'Get Device Info',      desc: 'Returns firmware, IMEI, restart count, stored/sent record count and signal strength. Use first to confirm device is alive.',  smsEquivalent: 'getinfo' },
                { key: 'getver',    label: 'Get Firmware Version',  desc: 'Returns firmware version and modem module info. Compare against latest Teltonika RMS release.',                              smsEquivalent: 'getver' },
                { key: 'getstatus', label: 'Get I/O Status',        desc: 'Returns I/O states, supply voltage and ignition detection. Ignition must be ON for movement to trigger records.',             smsEquivalent: 'getstatus' },
                { key: 'getio',     label: 'Get I/O Values',        desc: 'Returns all current digital and analogue I/O values from the device.',                                                        smsEquivalent: 'getio' },
            ],
        },
        {
            category: 'GPS',
            commands: [
                { key: 'ggps',   label: 'Get GPS Fix',        desc: 'Returns lat/lon, fix type, satellite count and HDOP. 0 satellites = antenna fault or no sky view. Move to open area first.', smsEquivalent: 'ggps' },
                { key: 'getgps', label: 'Get GPS Position',   desc: 'Returns current GPS coordinates from device.',                                                                                   smsEquivalent: 'getgps' },
                { key: 'gpsrst', label: 'Reset GPS (Cold Start)', desc: 'Clears cached almanac and forces GPS cold start. Allow 2–10 min for fresh fix after sending.',                               smsEquivalent: 'gpsrst' },
            ],
        },
        {
            category: 'Network & SIM',
            commands: [
                { key: 'siminfo',       label: 'SIM Info',          desc: 'Returns ICCID, IMSI and registered operator. No reply = SIM dead or power issue. ICCID but no operator = not registered, network/roaming issue.', smsEquivalent: 'siminfo' },
                { key: 'gprsrst',       label: 'Reset GPRS Stack',  desc: 'Resets GPRS connection without full device reboot. Use after fixing APN. No reply to this command = SIM or power issue.',                          smsEquivalent: 'gprsrst' },
                { key: 'getparam 2000', label: 'Check APN',         desc: 'Returns configured APN name. Must match your SIM carrier\'s APN exactly. Fix with: setparam 2000:<APN_NAME>',              smsEquivalent: 'getparam 2000' },
                { key: 'getparam 2001', label: 'Check Server IP',   desc: 'Returns configured server IP. Must match your platform endpoint. Fix with: setparam 2001:<IP>',                            smsEquivalent: 'getparam 2001' },
                { key: 'getparam 2002', label: 'Check Server Port', desc: 'Returns configured server port. Default is 5027. Fix with: setparam 2002:<PORT>',                                          smsEquivalent: 'getparam 2002' },
                { key: 'getparam 2004', label: 'Check Ping Timeout', desc: 'Returns network ping timeout in seconds. Increase to 30 if device repeatedly connects and drops.',                        smsEquivalent: 'getparam 2004' },
            ],
        },
        {
            category: 'Records & Buffer',
            commands: [
                { key: 'getrec', label: 'Force Record Send',  desc: 'Forces immediate transmission of all buffered records to server. Use when getinfo shows stored > 0 but sent = 0.', smsEquivalent: 'getrec' },
                { key: 'flush',  label: 'Flush Buffer',       desc: 'Clears record buffer and retransmits all stored records. Use if buffer appears full or corrupted.',                smsEquivalent: 'flush' },
            ],
        },
        {
            category: 'Device Control',
            commands: [
                { key: 'cpureset',         label: 'Reboot Device',        desc: 'Fully restarts the FMC650. Device reconnects after ~30 seconds. Use after config changes.',                smsEquivalent: 'resetdev',        danger: true },
                { key: 'setdigout 1 0 0 0', label: 'Digital Output ON',   desc: 'Set digital output 1 ON. Used for engine relay or accessory control depending on wiring.',              smsEquivalent: 'setdigout 1 0 0 0', danger: true },
                { key: 'setdigout 0 0 0 0', label: 'Digital Output OFF',  desc: 'Set digital output 1 OFF. Disables engine relay or accessory.',                                          smsEquivalent: 'setdigout 0 0 0 0', danger: true },
            ],
        },
    ];
});

// GPS API (FMC650) — direct REST call
// All device commands route through Frappe backend (deviceService.dispatchCommand)
// to avoid CORS issues. Direct AWS API Gateway calls from the browser are blocked.

async function runDiagCmd(imei: string, cmd: DiagCmd) {
    // Toggle param inputs on first click when cmd has params
    if (cmd.params?.length) {
        diagActiveCmd.value = diagActiveCmd.value === cmd.key ? null : cmd.key;
        if (diagActiveCmd.value === cmd.key) return;
    }

    diagRunning.value = cmd.key;
    const next = { ...diagResults.value };
    delete next[cmd.key];
    diagResults.value = next;

    try {
        // ── SMS-only commands (no network call needed) ─────────────────
        if (cmd.key.startsWith('sms_') || cmd.key === 'factory_reset') {
            diagResults.value = { ...diagResults.value, [cmd.key]: {
                ok: true,
                message: `SMS command — send "${cmd.smsEquivalent}" directly to the device SIM number via your phone.`
            }};
            return;
        }

        // ── Build any extra parameters ─────────────────────────────────
        const parameters: Record<string, any> = {};
        if (cmd.key === 'set_interval') {
            const val = diagParamValues.value[cmd.key + '_interval'];
            if (!val) throw new Error('Interval value is required');
            parameters.interval = parseInt(val, 10);
        }

        // ── Route ALL commands through Frappe backend (no CORS) ────────
        // browser → Frappe → AWS API Gateway (server-side, no CORS restriction)
        const result = await deviceService.dispatchCommand(imei, cmd.key, parameters);

        const response = result?.response ?? result?.data ?? '';
        const status   = result?.status ?? '';

        if (status === 'queued' || status === 'pending' || result?.queued) {
            // Device is online (recent heartbeat) but in sleep/low-power mode between heartbeats.
            // Command has been accepted into the MQTT queue and will execute on next wake-up.
            diagResults.value = { ...diagResults.value, [cmd.key]: {
                ok: true,
                message: `✅ Command queued successfully via ${result?.protocol?.toUpperCase() ?? 'MQTT'}. `
                       + `The device is sleeping between heartbeats — this is normal for GPS trackers and E-Locks. `
                       + `The command will execute automatically when the device next wakes up (usually within 30–60 s). `
                       + `Refresh the diagnostics after a minute to see the result.`
            }};
        } else {
            const msg = typeof response === 'string' ? response.trim() : JSON.stringify(response);
            diagResults.value = { ...diagResults.value, [cmd.key]: {
                ok: true,
                message: msg || 'Command acknowledged by device.'
            }};
        }
    } catch (err: any) {
        const excType = (err?.response?.data?.exc_type ?? '') as string;
        const excMsg  = (err?.response?.data?.exception ?? err?.message ?? '') as string;
        const isTimeout = excType === 'ReadTimeout'
            || excMsg.includes('ReadTimeout')
            || excMsg.includes('read timed out')
            || excMsg.includes('timed out');

        if (isTimeout) {
            // Backend's 15 s window expired waiting for device reply.
            // The command WAS delivered to the AWS IoT queue — it will run on next wake-up.
            diagResults.value = { ...diagResults.value, [cmd.key]: {
                ok: true,
                message: '✅ Command delivered to AWS IoT queue. '
                       + 'The device did not reply within 15 s — it is likely sleeping between heartbeats. '
                       + 'This is normal behaviour; the command will execute when the device next wakes up. '
                       + 'Refresh diagnostics after ~60 s to see the result.'
            }};
        } else {
            const clean = excMsg.replace(/<[^>]+>/g, '').slice(0, 300);
            diagResults.value = { ...diagResults.value, [cmd.key]: {
                ok: false,
                message: clean || 'Command failed. Check device connectivity and try again.'
            }};
        }
    } finally {
        diagRunning.value = null;
    }
}

const dispatchingCmd = ref<string | null>(null); // "imei:commandKey" while in-flight

async function dispatchCmd(d: any, commandKey: string) {
    cmdDropdownId.value = null;
    // Block commands to non-active devices — they have no connectivity
    const lc = d.lifecycle_state ?? d.lifecycleState;
    if (lc !== 'active') {
        showInfo(
            'Device inactive',
            `${d.imei} is currently "${lc || 'inactive'}". Only active devices can receive commands. ` +
            `Use the Activate button in the table or Bulk Lifecycle Change to activate it first.`
        );
        return;
    }
    const cmdKey = `${d.imei}:${commandKey}`;
    if (dispatchingCmd.value === cmdKey) return; // prevent double-click
    dispatchingCmd.value = cmdKey;
    const label = commandKey.replace(/_/g, ' ');
    try {
        const result = await deviceService.dispatchCommand(d.imei, commandKey);
        if (result?.queued || result?.status === 'queued') {
            showInfo('Command queued', `${label} accepted into the MQTT queue for ${d.imei}. The device is sleeping — it will execute on next wake-up (usually within 30–60 s).`);
        } else {
            showSuccess('Command sent', `${label} dispatched to ${d.imei}. Awaiting acknowledgement.`);
        }
    } catch (err: any) {
        // Frappe backend propagates ReadTimeout from aws_client.py as an exception.
        // A timeout means the command WAS delivered to the IoT queue but the device
        // didn't reply within the backend's 15 s window — treat it as queued, not failed.
        const excType = (err?.response?.data?.exc_type ?? '') as string;
        const excMsg  = (err?.response?.data?.exception ?? err?.message ?? '') as string;
        const isBackendTimeout = excType === 'ReadTimeout'
            || excMsg.includes('ReadTimeout')
            || excMsg.includes('read timed out')
            || excMsg.includes('timed out');
        if (isBackendTimeout) {
            showInfo('Command queued', `${label} delivered to AWS IoT queue for ${d.imei}. Device is sleeping — command will execute on next wake-up (~30–60 s).`);
        } else {
            const clean = excMsg.replace(/<[^>]+>/g, '').slice(0, 200);
            showError('Command failed', clean || 'Command failed. Check device connectivity.');
        }
    } finally {
        dispatchingCmd.value = null;
    }
}

async function startAssign(dev: any) {
    assigningDevice.value = dev.name;
    assignVehicleVal.value = dev.vehicle || '';
    assignTirePosition.value = '';
    tirePositionOptions.value = [];
    if (!vehiclesList.value.length) {
        try {
            vehiclesList.value = await deviceService.getVehiclesList();
        } catch {
            showError('Load failed', 'Could not load vehicles list.');
        }
    }
    if (dev.device_type_key === 'tpms' && assignVehicleVal.value) {
        await onAssignVehicleChange(dev);
    }
}

// TPMS devices attach to a specific fitted tyre — once a vehicle is picked,
// load that vehicle's tyre positions (same backend call cargoa-web's vehicle
// form uses) and only offer positions that already have a tyre fitted, since
// there has to be a real Tire Master record to attach the sensor to.
async function onAssignVehicleChange(dev: any) {
    assignTirePosition.value = '';
    tirePositionOptions.value = [];
    if (dev.device_type_key !== 'tpms' || !assignVehicleVal.value) return;
    tirePositionsLoading.value = true;
    try {
        const map = await deviceService.getVehicleTirePositionMap(assignVehicleVal.value);
        tirePositionOptions.value = (map.positions || []).filter((p: any) => p.tire);
    } catch {
        showError('Load failed', 'Could not load tyre positions for this vehicle.');
    } finally {
        tirePositionsLoading.value = false;
    }
}

async function saveVehicleAssign(dev: any) {
    if (dev._synthetic) { showError('Not a real device', 'This is a Fuel/TPMS reading embedded in a GPS device — assign the GPS device instead.'); return; }
    const isTpms = dev.device_type_key === 'tpms';
    if (isTpms && assignVehicleVal.value && !assignTirePosition.value) {
        showError('Tyre required', 'TPMS sensors must be mapped to a fitted tyre before they can be attached to a vehicle.');
        return;
    }
    try {
        await deviceService.assignDeviceVehicle(dev.name, assignVehicleVal.value);

        if (isTpms) {
            // Detach from whatever tyre currently holds this sensor (if any) before
            // attaching to the newly chosen one, or when moving back to spare pool.
            const prevTire = await deviceService.findTireByAttachedDevice(dev.name).catch(() => null);
            if (prevTire && prevTire.name !== assignTirePosition.value) {
                await deviceService.setTireAttachedDevice(prevTire.name, '');
            }
            if (assignTirePosition.value) {
                await deviceService.setTireAttachedDevice(assignTirePosition.value, dev.name);
            }
        }

        const selectedPosition = isTpms
            ? tirePositionOptions.value.find(p => p.tire === assignTirePosition.value)
            : null;
        await deviceService.recordVehicleDeviceMapping(
            dev.name,
            assignVehicleVal.value,
            dev.device_type_key,
            selectedPosition?.position_code,
            isTpms ? assignTirePosition.value : undefined
        );

        const v = vehiclesList.value.find(x => x.name === assignVehicleVal.value);
        dev.vehicle_label = v ? `${v.label}` : '';
        dev.vehicle_reg   = v ? v.registration_no : '';
        dev.vehicle       = assignVehicleVal.value;
        showSuccess('Vehicle assigned', v
            ? `${dev.imei} assigned to ${v.registration_no}.`
            : `${dev.imei} moved to Spare Pool.`);
    } catch (err: any) {
        showError('Assign failed', err?.response?.data?.exception ?? 'Could not assign vehicle.');
    } finally {
        assigningDevice.value = null;
    }
}

function downloadCert(cert: any) {
    showInfo('Download', `Certificate ${cert.id} — download not yet available.`);
}

// ── Chat helpers ───────────────────────────────────────────

async function _extractFileContent(file: File): Promise<string | null> {
    const isBinary = /\.(pdf|docx|xlsx|xls)$/i.test(file.name) ||
        file.type === 'application/pdf' || file.type.includes('word') || file.type.includes('spreadsheet');
    if (isBinary) {
        showInfo(`Extracting text from ${file.name}…`);
        try {
            return await deviceService.extractFileText(file);
        } catch { return null; }
    }
    return new Promise<string | null>(resolve => {
        const reader = new FileReader();
        reader.onload = ev => resolve((ev.target?.result as string) ?? null);
        reader.onerror = () => resolve(null);
        reader.readAsText(file);
    });
}

// ── Chat intent parser — client-side action detection ─────
interface ChatIntent { action: () => void | Promise<void>; reply: string; }

function parseChatIntent(raw: string): ChatIntent | null {
    const t = raw.toLowerCase().trim();
    // Extract first IMEI (10+ digits)
    const imeiMatch = raw.match(/\b(\d{10,})\b/);
    const imei = imeiMatch?.[1] ?? null;

    // ── Shared status helper (used throughout this function) ──────
    const _ds = (d: any) => deviceStatus(d).toLowerCase();
    const _isOffline = (d: any) => { const s = _ds(d); return s === 'offline' || s === 'inactive'; };
    const _isOnline  = (d: any) => _ds(d) === 'online';

    // Guard: fleet not loaded yet
    if (allDevicesFlat.value.length === 0 && t.match(/\b(reboot|locate|filter|show|list|fleet|summary|offline|online)\b/)) {
        return { action: () => {}, reply: '⏳ Fleet data is still loading — please try again in a moment.' };
    }

    // ── Device-open / detail ─────────────────────────────
    if (imei && t.match(/\b(open|show|detail|info|view)\b/)) {
        const dev = allDevicesFlat.value.find(d => d.imei === imei);
        if (dev) return {
            action: () => { openDeviceDetail(buildDevice(dev)); },
            reply: `📱 Opening device detail for **${imei}** (${dev._typeName ?? 'device'}).`,
        };
        return { action: () => {}, reply: `⚠️ Device **${imei}** not found in fleet.` };
    }

    // ── Diagnostics tab ───────────────────────────────────
    if (imei && t.match(/\b(diagnostic|troubleshoot|diagnos)\b/)) {
        const dev = allDevicesFlat.value.find(d => d.imei === imei);
        if (dev) return {
            action: () => { openDeviceDetail(buildDevice(dev)); nextTick(() => { dpTab.value = 'diagnostics'; }); },
            reply: `🔧 Opening **Diagnostics** tab for **${imei}**.`,
        };
        return { action: () => {}, reply: `⚠️ Device **${imei}** not found.` };
    }

    // ── History tab ───────────────────────────────────────
    if (imei && t.match(/\b(history|log|record|event)\b/)) {
        const dev = allDevicesFlat.value.find(d => d.imei === imei);
        if (dev) return {
            action: () => { openDeviceDetail(buildDevice(dev)); nextTick(() => { dpTab.value = 'history'; }); },
            reply: `📋 Opening **History** tab for **${imei}**.`,
        };
        return { action: () => {}, reply: `⚠️ Device **${imei}** not found.` };
    }

    // ── Send command shortcuts ────────────────────────────
    if (imei && t.match(/\b(reboot|restart|reset device)\b/)) {
        const dev = allDevicesFlat.value.find(d => d.imei === imei);
        if (dev) return {
            action: () => dispatchCmd(buildDevice(dev), 'reboot'),
            reply: `⚡ Sending **reboot** command to **${imei}**…`,
        };
        return { action: () => {}, reply: `⚠️ Device **${imei}** not found.` };
    }
    if (imei && t.match(/\b(locat|gps fix|where is|find)\b/)) {
        const dev = allDevicesFlat.value.find(d => d.imei === imei);
        if (dev) return {
            action: () => dispatchCmd(buildDevice(dev), 'location_10s'),
            reply: `📍 Requesting **GPS location** from **${imei}**…`,
        };
        return { action: () => {}, reply: `⚠️ Device **${imei}** not found.` };
    }
    if (imei && t.match(/\b(getinfo|get info|device status)\b/)) {
        const dev = allDevicesFlat.value.find(d => d.imei === imei);
        if (dev) return {
            action: () => { openDeviceDetail(buildDevice(dev)); nextTick(() => { dpTab.value = 'diagnostics'; diagActiveCmd.value = null; }); },
            reply: `ℹ️ Opening **Diagnostics → Get Device Info** for **${imei}**. Click **Run** next to "Get Device Info".`,
        };
        return { action: () => {}, reply: `⚠️ Device **${imei}** not found.` };
    }

    // ── Multi-device orchestration (must be before status-filter) ────
    if (t.match(/\b(reboot|restart).*(all|every).*(offline|online|gps|lock)\b/) ||
        t.match(/\b(all|every).*(offline|online|gps|lock).*(reboot|restart)\b/)) {
        const wantOffline = t.includes('offline') || t.includes('inactive');
        const wantOnline  = t.includes('online');
        const typeMatch   = t.match(/\b(gps|lock)\b/)?.[1];
        let devs = allDevicesFlat.value;
        if (wantOffline) devs = devs.filter(_isOffline);
        else if (wantOnline) devs = devs.filter(_isOnline);
        if (typeMatch)   devs = devs.filter(d => d.device_type_key === typeMatch);
        if (!devs.length) return { action: ()=>{}, reply: `⚠️ No matching devices found to reboot.` };
        return {
            action: async () => { await orchCmd(devs, 'reboot'); },
            reply: `⚡ Rebooting **${devs.length}** device${devs.length>1?'s':''}…`,
        };
    }
    if (t.match(/\b(locate|find|gps).*(all|every).*(offline|online|gps|truck|lock|vehicle)\b/) ||
        t.match(/\b(all|every).*(gps|truck).*(locate|find|position)\b/)) {
        const devs = allDevicesFlat.value.filter(d => d.device_type_key === 'gps');
        if (!devs.length) return { action: ()=>{}, reply: '⚠️ No GPS devices found.' };
        return {
            action: async () => { await orchCmd(devs.slice(0,10), 'location_10s'); },
            reply: `📍 Sending locate to **${Math.min(devs.length,10)}** GPS device${devs.length>1?'s':''}…`,
        };
    }

    // ── Status filter ─────────────────────────────────────
    if (t.match(/\b(show|list|filter|find)\b.*\boffline\b/) || t === 'offline') {
        const count = allDevicesFlat.value.filter(d => _ds(d) === 'offline' || _ds(d) === 'inactive').length;
        return {
            action: () => { deviceStatusFilter.value = 'offline'; centreView.value = 'all-devices'; },
            reply: `🔍 Filtered to **offline** devices — **${count}** found.`,
        };
    }
    if (t.match(/\b(show|list|filter|find)\b.*\bonline\b/) || t === 'online') {
        const count = allDevicesFlat.value.filter(d => _ds(d) === 'online').length;
        return {
            action: () => { deviceStatusFilter.value = 'online'; centreView.value = 'all-devices'; },
            reply: `✅ Filtered to **online** devices — **${count}** online now.`,
        };
    }
    if (t.match(/\b(show|list|filter)\b.*(warn|warning)\b/) || t.match(/^warnings?$/)) {
        const count = allDevicesFlat.value.filter(d => _ds(d) === 'warning').length;
        return {
            action: () => { deviceStatusFilter.value = 'warning'; centreView.value = 'all-devices'; },
            reply: `⚠️ Filtered to **warning** devices — **${count}** with warnings.`,
        };
    }
    if (t.match(/\b(show|list|filter)\b.*(fault|faulty)\b/) || t.match(/^fault(y)?$/)) {
        const count = allDevicesFlat.value.filter(d => _ds(d) === 'faulty').length;
        return {
            action: () => { deviceStatusFilter.value = 'faulty'; centreView.value = 'all-devices'; },
            reply: `🚨 Filtered to **faulty** devices — **${count}** faulty.`,
        };
    }

    // ── Device type filter ────────────────────────────────
    if (t.match(/\b(filter|show|list).*(gps|tracker)\b/) || t.match(/^gps$/)) {
        const count = allDevicesFlat.value.filter(d => d.device_type_key === 'gps').length;
        return {
            action: () => { deviceTypeFilter.value = 'gps'; centreView.value = 'all-devices'; },
            reply: `📡 Filtered to **GPS Trackers** — **${count}** devices.`,
        };
    }
    if (t.match(/\b(filter|show|list).*(locks?|smart\s*locks?|elock)\b/) || t.match(/^locks?$/)) {
        const count = allDevicesFlat.value.filter(d => d.device_type_key === 'lock').length;
        return {
            action: () => { deviceTypeFilter.value = 'lock'; centreView.value = 'all-devices'; },
            reply: `🔒 Filtered to **Smart Locks** — **${count}** devices.`,
        };
    }

    // ── View switch ───────────────────────────────────────
    if (t.match(/\b(by vehicle|vehicle.?view|group.?by.?vehicle)\b/)) {
        return {
            action: () => { centreView.value = 'devices'; },
            reply: `🚛 Switched to **By Vehicle** view.`,
        };
    }
    if (t.match(/\b(aws.?iot|certificates?|cert.?view)\b/)) {
        return {
            action: () => { switchToCertificates(); },
            reply: `☁️ Switched to **AWS IoT** view.`,
        };
    }
    if (t.match(/\b(all.?devices?|device.?list)\b/) && !imei) {
        return {
            action: () => { switchToAllDevices(); },
            reply: `📋 Showing **All Devices** — **${allDevicesFlat.value.length}** total.`,
        };
    }

    // ── Clear filters ─────────────────────────────────────
    if (t.match(/\b(clear|reset|remove).*(filter|search)\b/) || t.match(/^(clear filters?|reset filters?|show everything|no filter)$/)) {
        return {
            action: () => clearDeviceFilters(),
            reply: `✨ All filters cleared — showing **${allDevicesFlat.value.length}** devices.`,
        };
    }

    // ── Bulk select all ───────────────────────────────────
    if (t.match(/\bselect all\b/)) {
        return {
            action: () => { if (!bulkMode.value) toggleBulkMode(); nextTick(() => toggleSelectAll()); },
            reply: `☑️ Selected all **${filteredDevices.value.length}** visible devices.`,
        };
    }
    if (t.match(/\bdeselect|cancel.?select\b/)) {
        return {
            action: () => { selectedNames.value = new Set(); if (bulkMode.value) toggleBulkMode(); },
            reply: `✖️ Selection cleared.`,
        };
    }

    // ── Fleet summary ─────────────────────────────────────
    if (t.match(/\b(summary|overview|fleet.?stats?|how many)\b/) && !imei) {
        const total = allDevicesFlat.value.length;
        const online  = allDevicesFlat.value.filter(d => _ds(d) === 'online').length;
        const offline = allDevicesFlat.value.filter(d => _ds(d) === 'offline' || _ds(d) === 'inactive').length;
        const faulty  = allDevicesFlat.value.filter(d => _ds(d) === 'faulty').length;
        const warn    = allDevicesFlat.value.filter(d => _ds(d) === 'warning').length;
        return {
            action: () => {
                // Push a chart of online count trend
                const labels = ['Now'];
                chatMessages.value.push(_mkMsg('assistant', '', {
                    type: 'chart',
                    avatarState: 'success',
                    data: {
                        title: 'Fleet status snapshot',
                        values: [offline, warn, faulty, online],
                        labels: ['Offline','Warning','Faulty','Online'],
                    },
                }));
            },
            reply: `📊 **Fleet Summary**\n\n🟢 Online: **${online}**  🔴 Offline: **${offline}**  ⚠️ Warning: **${warn}**  🚨 Faulty: **${faulty}**  📦 Total: **${total}**\n\nHealth score: **${fleetHealthScore.value}%**`,
        };
    }

    // ── Open device and show card ─────────────────────────
    if (imei && !t.match(/\b(open|show|detail|info|view|reboot|restart|locat|gps|diagnostic|troubleshoot|history|log|getinfo)\b/)) {
        // bare IMEI typed alone
        const dev = allDevicesFlat.value.find(d => d.imei === imei);
        if (dev) return {
            action: () => {
                chatMessages.value.push(_mkMsg('assistant', '', {
                    type: 'device-card',
                    avatarState: 'success',
                    data: buildDeviceCardData(dev),
                }));
            },
            reply: '',
        };
    }

    // ── Troubleshooting wizard ────────────────────────────
    if (t.match(/\b(troubleshoot|my.*(device|lock|gps).*(offline|offline|not|won.t)|fix|help.*(device|lock))\b/)) {
        const isLock = t.match(/\b(locks?|elock|smart.locks?)\b/);
        return {
            action: () => {
                const wizMsg = _mkMsg('assistant', isLock
                    ? '🔧 **E-Lock Troubleshooter**\n\nIs the lock currently showing as **online** on the platform?'
                    : '🔧 **GPS Device Troubleshooter**\n\nIs the device currently **online** (showing in dashboard)?', {
                    type: 'wizard',
                    avatarState: 'thinking',
                    data: {
                        active: true,
                        options: [
                            {
                                label: '✅ Yes, it\'s online',
                                reply: isLock
                                    ? '**Lock is online.** Try sending an **Unseal** command from Diagnostics. If it fails, check if shackle is fully inserted.'
                                    : '**Device is online but not sending data.** Check: 1) GPS fix with `ggps` 2) Record buffer with `getinfo` 3) Run `getrec` to flush buffered records.',
                            },
                            {
                                label: '❌ No, it\'s offline',
                                action: () => {
                                    const nextMsg = _mkMsg('assistant', isLock
                                        ? '**Lock offline.** Check:\n1. SIM card active with data plan?\n2. Battery sufficient (>20%)?\n3. Cover screws tight? (Loose screws cause tamper alarm + disconnect)\n\nTry SMS backup: **HL66556688: INFO** to get current config.'
                                        : '**Device offline.** Step-by-step:\n1. Send **getinfo** via SMS to device SIM — got a reply? → GPRS issue\n2. No reply? → Check fuse (3A), supply voltage (9–30V DC), STATUS LED\n3. If LED off → no power. Check wiring.\n4. If LED blinking red → GPRS down. Check APN with `getparam 2000`', {
                                        type: 'wizard',
                                        avatarState: 'thinking',
                                        data: {
                                            active: true,
                                            options: [
                                                { label: 'Got SMS reply → GPRS issue', reply: isLock ? 'APN issue. Send: **HL66556688: APN, <your_apn>, ,** then wait 2–3 min.' : 'Run `gprsrst` to reset GPRS stack. Then check `getparam 2001` server IP and `getparam 2002` port.' },
                                                { label: 'No SMS reply → Power/SIM issue', reply: isLock ? 'Check battery charge level. If battery OK, re-seat SIM card, ensure cover screws tight, wait 3 min.' : 'Physically check: 3A inline fuse, supply voltage at connector, SIM card seated. Hard reset: disconnect power 30s.' },
                                                { label: 'Resolved ✓', reply: '✅ Great! Monitor the device for the next 5–10 minutes to confirm stable connection.' },
                                            ],
                                        },
                                    });
                                    chatMessages.value.push(nextMsg);
                                    scrollChatBottom();
                                },
                                reply: '',
                            },
                        ],
                    },
                });
                chatMessages.value.push(wizMsg);
                scrollChatBottom();
            },
            reply: '',
        };
    }

    // ── Lock / Unlock e-lock ──────────────────────────────────
    if (imei && t.match(/\b(unlock|open lock|release)\b/)) {
        const dev = allDevicesFlat.value.find(d => d.imei === imei);
        if (dev) return {
            action: () => dispatchCmd(buildDevice(dev), 'unlock'),
            reply: `🔓 Sending **Unlock** command to **${imei}**…`,
        };
        return { action: () => {}, reply: `⚠️ Device **${imei}** not found.` };
    }
    if (imei && t.match(/\b(lock|close lock|secure)\b/)) {
        const dev = allDevicesFlat.value.find(d => d.imei === imei);
        if (dev) return {
            action: () => dispatchCmd(buildDevice(dev), 'lock'),
            reply: `🔒 Sending **Lock** command to **${imei}**…`,
        };
        return { action: () => {}, reply: `⚠️ Device **${imei}** not found.` };
    }

    // ── Arbitrary command dispatch ────────────────────────────
    // "send heartbeat to 1234…" / "run getinfo on 1234…"
    const cmdMatch = t.match(/\b(?:send|run|execute|dispatch)\s+([a-z_0-9]+)\s+(?:to|on|for)\s+(\d{10,15})\b/);
    if (cmdMatch) {
        const [, cmdKey, cmdImei] = cmdMatch;
        const dev = allDevicesFlat.value.find(d => d.imei === cmdImei);
        if (dev) return {
            action: () => dispatchCmd(buildDevice(dev), cmdKey),
            reply: `⚡ Sending **${cmdKey}** to **${cmdImei}**…`,
        };
        return { action: () => {}, reply: `⚠️ Device **${cmdImei}** not found.` };
    }

    // ── Filter by vehicle type ────────────────────────────────
    if (t.match(/\b(filter|show|list).*(heavy|truck|lorry|heavy\s*vehicle)\b/) || t.match(/^heavy$/)) {
        const count = allDevicesFlat.value.filter(d => d.vehicle && vehicleTypeMap.value[d.vehicle] === 'heavy_truck').length;
        return {
            action: () => { vehicleTypeFilter.value = 'heavy_truck'; centreView.value = 'all-devices'; },
            reply: `🚛 Filtered to **Heavy vehicles** — **${count}** devices.`,
        };
    }
    if (t.match(/\b(filter|show|list).*(light\s*van|light\s*vehicle|van|car)\b/) || t.match(/^light$/)) {
        const count = allDevicesFlat.value.filter(d => d.vehicle && vehicleTypeMap.value[d.vehicle] === 'light_van').length;
        return {
            action: () => { vehicleTypeFilter.value = 'light_van'; centreView.value = 'all-devices'; },
            reply: `🚗 Filtered to **Light vehicles** — **${count}** devices.`,
        };
    }
    if (t.match(/\b(filter|show|list).*(bus|passenger\s*bus|coach)\b/) || t.match(/^bus$/)) {
        const count = allDevicesFlat.value.filter(d => d.vehicle && vehicleTypeMap.value[d.vehicle] === 'passenger_bus').length;
        return {
            action: () => { vehicleTypeFilter.value = 'passenger_bus'; centreView.value = 'all-devices'; },
            reply: `🚌 Filtered to **Buses** — **${count}** devices.`,
        };
    }
    if (t.match(/\b(filter|show|list).*(pickup)\b/) || t.match(/^pickup$/)) {
        const count = allDevicesFlat.value.filter(d => d.vehicle && vehicleTypeMap.value[d.vehicle] === 'pickup').length;
        return {
            action: () => { vehicleTypeFilter.value = 'pickup'; centreView.value = 'all-devices'; },
            reply: `🛻 Filtered to **Pickups** — **${count}** devices.`,
        };
    }

    // ── Search by IMEI / vehicle ──────────────────────────────
    const searchMatch = t.match(/\b(?:search|find|look.?up|filter)\s+(?:for\s+)?["""']?([a-z0-9\s-]{3,})["""']?\b/);
    if (searchMatch && !imei) {
        const q = searchMatch[1].trim();
        return {
            action: () => { deviceSearch.value = q; centreView.value = 'all-devices'; },
            reply: `🔍 Searching for **"${q}"** across IMEI and vehicle names.`,
        };
    }

    // ── Add Device ────────────────────────────────────────────
    if (t.match(/\b(add|register|provision|new)\s+(a\s+)?(device|tracker|lock|gps)\b/)) {
        return {
            action: () => { goToAddDevice(); },
            reply: `➕ Opening **Add Device** — fill in the IMEI, device type, and company to register a new device.`,
        };
    }

    // ── Assign device to vehicle ──────────────────────────────
    if (imei && t.match(/\b(assign|attach|link|connect).*(vehicle|truck|car)\b/)) {
        const dev = allDevicesFlat.value.find(d => d.imei === imei);
        if (dev) return {
            action: () => { openDeviceDetail(buildDevice(dev)); nextTick(() => { dpTab.value = 'devinfo'; }); },
            reply: `🚛 Opened **${imei}** — go to **Device Info** tab and click **Change** next to Vehicle to assign it.`,
        };
        return { action: () => {}, reply: `⚠️ Device **${imei}** not found.` };
    }

    // ── Close device panel ────────────────────────────────────
    if (t.match(/\b(close|hide|dismiss)\s*(device|panel|detail|info)?\b/) && showDeviceDetail.value) {
        return {
            action: () => closeDeviceDetail(),
            reply: `✖️ Device panel closed.`,
        };
    }

    // ── Grid / list view toggle ───────────────────────────────
    if (t.match(/\b(grid|card|tile)\s*view\b/) || t === 'grid') {
        return {
            action: () => { deviceViewMode.value = 'grid'; },
            reply: `⊞ Switched to **Grid view**.`,
        };
    }
    if (t.match(/\b(list|table|row)\s*view\b/) || t === 'list') {
        return {
            action: () => { deviceViewMode.value = 'list'; },
            reply: `☰ Switched to **List view**.`,
        };
    }

    // ── Refresh / reload ──────────────────────────────────────
    if (t.match(/\b(refresh|reload|update|sync)\b/) && !imei) {
        return {
            action: async () => { await loadDashboard(); },
            reply: `🔄 Dashboard refreshed — data is up to date.`,
        };
    }

    // ── System health ─────────────────────────────────────────
    if (t.match(/\b(health|system.*status|api.*status|service.*status|check.*system)\b/)) {
        return {
            action: async () => { showHealthPanel.value = true; await checkSystemHealth(); },
            reply: `🩺 Running **system health check**… results will appear in the status panel (bottom-left).`,
        };
    }

    // ── Theme toggle ──────────────────────────────────────────
    if (t.match(/\b(dark|light)\s*mode\b/) || t.match(/\bswitch.*theme\b/) || t.match(/\btoggle.*theme\b/)) {
        const wantDark = t.includes('dark');
        return {
            action: () => { if ((wantDark && themeMode.value !== 'dark') || (!wantDark && themeMode.value !== 'light')) toggleTheme(); },
            reply: `🎨 Switched to **${wantDark ? 'Dark' : 'Light'} Mode**.`,
        };
    }

    // ── Bulk CSV import ───────────────────────────────────────
    if (t.match(/\b(bulk|csv|import|upload)\s*(device|import|upload)?\b/)) {
        return {
            action: () => { bulkImportModal.value = true; },
            reply: `📂 Opening **Bulk Import** — upload a CSV file with IMEI, device type, and company columns to register multiple devices at once.`,
        };
    }

    // ── Delete device (with caution) ──────────────────────────
    if (imei && t.match(/\b(delete|remove)\s*(device|tracker)?\b/)) {
        const dev = allDevicesFlat.value.find(d => d.imei === imei);
        if (dev) {
            const builtDev = buildDevice(dev);
            return {
                action: () => {
                    chatMessages.value.push(_mkMsg('assistant',
                        `⚠️ You are about to **delete device ${imei}**. This cannot be undone.`, {
                        type: 'action-buttons',
                        avatarState: 'alert',
                        data: {
                            buttons: [
                                { label: '🗑 Yes, delete it', variant: 'danger', action: () => confirmDeleteDevice(builtDev) },
                                { label: 'Cancel', variant: 'ghost', action: () => {} },
                            ],
                        },
                    }));
                    scrollChatBottom();
                },
                reply: '',
            };
        }
        return { action: () => {}, reply: `⚠️ Device **${imei}** not found.` };
    }

    return null;
}

// ── Markdown renderer ─────────────────────────────────────
function renderMd(text: string): string {
    return (text ?? '')
        .replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')
        .replace(/\*\*(.+?)\*\*/g,'<strong>$1</strong>')
        .replace(/\*(.+?)\*/g,'<em>$1</em>')
        .replace(/`([^`]+)`/g,'<code class="cp-inline-code">$1</code>')
        .replace(/^#{1,3}\s+(.+)$/gm,'<strong>$1</strong>')
        .replace(/^[•\-\*]\s+(.+)$/gm,'<div class="cp-li">$1</div>')
        .replace(/\n/g,'<br>');
}

// ── SVG sparkline helpers ─────────────────────────────────
function sparkLine(vals: number[], w=200, h=40): string {
    if (!vals?.length) return '';
    const mn=Math.min(...vals), mx=Math.max(...vals), r=mx-mn||1, n=vals.length;
    const pts=vals.map((v,i)=>`${(i/(n-1))*w},${h-((v-mn)/r)*h}`);
    return 'M'+pts.join(' L');
}
function sparkArea(vals: number[], w=200, h=40): string {
    const ln=sparkLine(vals,w,h); if(!ln) return '';
    const n=vals.length;
    return ln+` L${w},${h} L0,${h} Z`;
}

// ── Scroll chat to bottom ─────────────────────────────────
function scrollChatBottom() {
    nextTick(() => { if (cpMsgsRef.value) cpMsgsRef.value.scrollTop = cpMsgsRef.value.scrollHeight; });
}

// ── Auto-resize textarea ──────────────────────────────────
function autoResizeChatInput() {
    const el = chatInputRef.value; if (!el) return;
    el.style.height = 'auto';
    el.style.height = Math.min(el.scrollHeight, 120) + 'px';
}

// ── Submit chat from textarea ─────────────────────────────
async function submitChatInput() {
    const text = chatInput.value.trim();
    if (!text || chatLoading.value) return;
    chatInput.value = '';
    if (chatInputRef.value) chatInputRef.value.style.height = 'auto';
    await sendChatMessage(text);
}

// ── Build device-card message data ────────────────────────
function buildDeviceCardData(d: any) {
    return {
        imei: d.imei, status: d._status, statusLabel: d._statusLabel,
        typeName: d._typeName, vehicle: d.vehicle_label,
        speed: d._speed, battery: d._battery, raw: d,
    };
}

// ── Push assistant message ────────────────────────────────
function pushBot(content: string, extra: Partial<ChatMsg> = {}) {
    chatMessages.value.push(_mkMsg('assistant', content, { avatarState: botState.value, ...extra }));
    scrollChatBottom();
}

// ── Wizard handler ────────────────────────────────────────
async function handleWizardStep(msg: ChatMsg, opt: { label: string; action?: () => void | Promise<void>; reply?: string; next?: WizardNextFn }) {
    // Deactivate the wizard card
    msg.data = { ...msg.data, active: false, chosen: opt.label };
    if (opt.action) await opt.action();
    if (opt.reply) pushBot(opt.reply, { avatarState: 'success' });
    setBotState('success');
}
type WizardNextFn = () => void | Promise<void>;

// ── Proactive alert system ────────────────────────────────
function startProactiveAlerts() {
    if (_proactiveTimer) return;
    // Seed initial state after first load
    setTimeout(() => {
        _prevOnlineSet = new Set(allDevicesFlat.value.filter(d => deviceStatus(d).toLowerCase() === 'online').map(d => d.imei));
    }, 5000);
    _proactiveTimer = setInterval(() => {
        const nowOnline = new Set(allDevicesFlat.value.filter(d => deviceStatus(d).toLowerCase() === 'online').map(d => d.imei));
        // Devices that went offline
        const wentOffline = [..._prevOnlineSet].filter(im => !nowOnline.has(im));
        wentOffline.forEach(imei => {
            const dev = allDevicesFlat.value.find(d => d.imei === imei);
            if (!dev) return;
            setBotState('alert', false);
            pushBot('', {
                type: 'alert',
                avatarState: 'alert',
                data: {
                    severity: 'error',
                    title: `Device went offline — ${imei}`,
                    subtitle: `${dev._typeName ?? 'Device'} · ${dev.vehicle_label || 'Unassigned'}`,
                    buttons: [
                        { label: 'View Device',   action: () => openDeviceDetail(buildDevice(dev)) },
                        { label: 'Run getinfo',   action: () => orchCmd([dev], 'getinfo'), variant: 'primary' as const },
                        { label: 'Dismiss',       action: () => {} },
                    ] as ChatMsgBtn[],
                },
            });
            setBotState('idle');
        });
        // Devices that came back online
        const cameOnline = [...nowOnline].filter(im => !_prevOnlineSet.has(im) && _prevOnlineSet.size > 0);
        cameOnline.forEach(imei => {
            const dev = allDevicesFlat.value.find(d => d.imei === imei);
            if (!dev) return;
            setBotState('success', false);
            pushBot('', {
                type: 'alert',
                avatarState: 'success',
                data: {
                    severity: 'success',
                    title: `Device back online — ${imei}`,
                    subtitle: `${dev._typeName ?? 'Device'} · ${dev.vehicle_label || 'Unassigned'}`,
                },
            });
            setBotState('idle');
        });
        _prevOnlineSet = nowOnline;
    }, 30_000);
}

// ── Multi-device orchestration ────────────────────────────
async function orchCmd(devs: any[], commandKey: string) {
    if (!devs.length) return;
    const label = commandKey.replace(/_/g,' ');
    const progId = `m${++_msgSeq}`;
    const progData = reactive({
        title: `Sending "${label}" to ${devs.length} device${devs.length>1?'s':''}…`,
        total: devs.length, done: 0, success: 0, failed: 0,
        items: devs.map(d => ({ imei: d.imei, status: 'pending', message: 'Waiting…' })),
    });
    chatMessages.value.push({ id: progId, role: 'assistant', content: '', time: _chatTime(), type: 'progress', data: progData, avatarState: 'executing' });
    setBotState('executing', false);
    scrollChatBottom();

    await Promise.all(devs.map(async (dev, i) => {
        try {
            const res = await deviceService.dispatchCommand(dev.imei, commandKey);
            progData.items[i] = { imei: dev.imei, status: 'ok', message: res?.queued ? 'Queued' : 'Sent ✓' };
            progData.success++;
        } catch (err: any) {
            const excType = err?.response?.data?.exc_type ?? '';
            const excMsg  = err?.response?.data?.exception ?? err?.message ?? '';
            const isTimeout = excType === 'ReadTimeout' || excMsg.includes('ReadTimeout') || excMsg.includes('timed out');
            progData.items[i] = { imei: dev.imei, status: isTimeout ? 'ok' : 'fail', message: isTimeout ? 'Queued (offline)' : 'Failed' };
            if (isTimeout) progData.success++; else progData.failed++;
        }
        progData.done++;
    }));
    progData.title = `"${label}" dispatched to ${devs.length} device${devs.length>1?'s':''}`;
    setBotState('success');
    scrollChatBottom();
}

// ── Fleet context injection ───────────────────────────────
function buildFleetContext(): string {
    const _s = (d: any) => deviceStatus(d).toLowerCase();
    const total   = allDevicesFlat.value.length;
    const online  = allDevicesFlat.value.filter(d => _s(d) === 'online').length;
    const offline = allDevicesFlat.value.filter(d => _s(d) === 'offline' || _s(d) === 'inactive').length;
    const faulty  = allDevicesFlat.value.filter(d => _s(d) === 'faulty').length;
    const warn    = allDevicesFlat.value.filter(d => _s(d) === 'warning').length;
    const cur = selectedDeviceDetail.value;
    const offlineImeis = allDevicesFlat.value.filter(d => _s(d) === 'offline' || _s(d) === 'inactive').slice(0,5).map(d=>d.imei).join(', ');
    return [
        `[Fleet context — ${new Date().toLocaleTimeString('en-GB')}]`,
        `Total devices: ${total} | Online: ${online} | Offline: ${offline} | Warning: ${warn} | Faulty: ${faulty}`,
        `Fleet health: ${fleetHealthScore.value}%`,
        offlineImeis ? `Offline IMEIs (first 5): ${offlineImeis}` : '',
        cur ? `User is viewing device: IMEI=${cur.imei}, type=${cur.device_type_key}, status=${cur.status}` : '',
        `Current filter: status=${deviceStatusFilter.value}, type=${deviceTypeFilter.value}`,
    ].filter(Boolean).join('\n');
}

// ── Role-based gating ─────────────────────────────────────
function checkRole(action: string): boolean {
    const roles: string[] = (_authStore.user as any)?.roles ?? [];
    const dangerous = ['factory_reset','engine_cut','bulk_reboot','resetdev','cpureset','setdigout'];
    if (dangerous.some(d => action.toLowerCase().includes(d))) {
        if (!roles.some(r => ['System Manager','Fleet Admin','Fleet Manager'].includes(r))) {
            pushBot(`⛔ **Permission denied** — "${action}" requires Fleet Manager or Admin role.`, { avatarState: 'alert' });
            return false;
        }
    }
    return true;
}

// ── Main sendChatMessage ──────────────────────────────────
async function sendChatMessage(text: string, file?: File) {
    if (chatLoading.value) return;

    let fileContent: string | null = chatFileContent.value;
    let fileName: string | null = chatFileName.value;
    if (file) {
        fileName = file.name;
        fileContent = await _extractFileContent(file);
        if (!fileContent) { showError(`Could not read ${file.name}`); return; }
    }
    if (!text.trim() && !fileContent) return;

    let apiContent = text;
    let displayContent = text;
    if (fileContent) {
        const injected = `📎 File: ${fileName}\n\`\`\`\n${fileContent}\n\`\`\``;
        apiContent = text ? `${injected}\n\n${text}` : injected;
        displayContent = text ? `📎 ${fileName} · ${text}` : `📎 ${fileName}`;
    }

    chatMessages.value.push(_mkMsg('user', displayContent));
    chatFileName.value = null; chatFileContent.value = null;
    scrollChatBottom();

    // ── Role gate ──────────────────────────────────────────
    if (!checkRole(text)) return;

    // ── Client-side intent ─────────────────────────────────
    if (!fileContent) {
        const intent = parseChatIntent(text);
        if (intent) {
            chatLoading.value = true;   // shows typing indicator + prevents concurrent sends
            setBotState('executing', false);
            // Push immediate acknowledgment BEFORE the async action
            if (intent.reply) {
                chatMessages.value.push(_mkMsg('assistant', intent.reply, { avatarState: 'executing' }));
                scrollChatBottom();
            }
            try {
                await intent.action();
            } catch (err: any) {
                pushBot(`⚠️ ${err?.message ?? 'Something went wrong. Please try again.'}`, { avatarState: 'alert' });
            } finally {
                chatLoading.value = false;
                setBotState('success');
                scrollChatBottom();
            }
            return;
        }
    }

    // ── AI backend with fleet context ──────────────────────
    setBotState('thinking', false);
    chatLoading.value = true;
    const context = buildFleetContext();
    const fullContent = fileContent ? apiContent : (context + '\n\n' + text);
    try {
        const payload = await deviceService.sendChatMessage(
            [{ role: 'user', content: fullContent }],
            chatSessionId.value || undefined
        );
        chatSessionId.value = payload.session_id ?? chatSessionId.value;
        const reply = payload.text ?? 'Sorry, no response.';
        setBotState('success');
        chatMessages.value.push(_mkMsg('assistant', reply, { avatarState: 'success' }));
    } catch {
        setBotState('alert');
        chatMessages.value.push(_mkMsg('assistant', 'Sorry, something went wrong. Please try again.', { avatarState: 'alert' }));
    } finally {
        chatLoading.value = false;
        scrollChatBottom();
    }
}

async function onCustomFileChange(e: Event) {
    const file = (e.target as HTMLInputElement).files?.[0];
    if (!file) return;
    (e.target as HTMLInputElement).value = '';
    await sendChatMessage('', file);
}

function sendChip(text: string) { sendChatMessage(text); }

async function onFetchMessages() {
    // legacy compat — no-op
}
function clearChat() {
    chatMessages.value = [_mkMsg('assistant', "Conversation cleared. How can I help you?\n\nTry: **show offline devices**, **fleet summary**, or **open <IMEI>**", { avatarState: 'idle' })];
    chatSessionId.value = null;
    localStorage.removeItem(_chatSessionKey());
    setBotState('idle');
}

async function startVoiceInput() {
    if (chatRecording.value) {
        chatMediaRecorder.value?.stop();
        return;
    }
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        chatAudioChunks.value = [];
        const recorder = new MediaRecorder(stream);
        chatMediaRecorder.value = recorder;
        recorder.ondataavailable = (e: BlobEvent) => {
            if (e.data.size > 0) chatAudioChunks.value.push(e.data);
        };
        recorder.onstop = async () => {
            stream.getTracks().forEach(t => t.stop());
            chatRecording.value = false;
            const blob = new Blob(chatAudioChunks.value, { type: 'audio/webm' });
            const fd = new FormData();
            fd.append('file', blob, 'voice.webm');
            try {
                showInfo('Transcribing voice…');
                const resp = await fetch(
                    '/api/method/cargoa_fleetm.fleeta.api.chat.transcribe_audio',
                    { method: 'POST', body: fd, credentials: 'include' }
                );
                if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
                const data = await resp.json();
                const text = ((data.message?.text ?? data.text) ?? '').trim();
                if (!text) throw new Error('Empty transcription');
                await sendChatMessage(text);
            } catch {
                showError('Transcription failed', 'Could not transcribe audio. Check API key in site_config.json.');
            }
        };
        recorder.start();
        chatRecording.value = true;
    } catch {
        showError('Microphone error', 'Could not access microphone. Allow microphone permission in the browser.');
    }
}

// ── Chat session persistence ───────────────────────────────
const _authStore = useAuthStore();
// Key by user so different accounts on the same browser never share history
function _chatSessionKey() {
    const email = _authStore.user?.email || 'guest';
    return `fleetaChatSessionId_${email}`;
}

watch(chatSessionId, (sid) => {
    if (sid) localStorage.setItem(_chatSessionKey(), sid);
    else      localStorage.removeItem(_chatSessionKey());
});

async function _restoreChatSession() {
    const saved = localStorage.getItem(_chatSessionKey());
    if (!saved) return;
    try {
        const payload = await deviceService.getOrCreateChatSession(saved);
        if (!payload.session_id || !payload.messages?.length) return;

        chatSessionId.value = payload.session_id;
        chatMessages.value = payload.messages.map((m: { role: string; content: string }) => {
            let content = m.content;
            // Strip injected fleet context from user messages before displaying
            if (m.role === 'user' && content.startsWith('[Fleet context')) {
                const sep = content.indexOf('\n\n');
                // Find the second double-newline (context block ends, user text begins)
                const sep2 = sep >= 0 ? content.indexOf('\n\n', sep + 2) : -1;
                content = sep2 >= 0 ? content.slice(sep2 + 2).trim() : content.slice(sep + 2).trim();
            }
            return _mkMsg(m.role as 'user' | 'assistant', content);
        });
    } catch { /* silently ignore — a fresh session starts on the next message */ }
}

// ── Lifecycle ──────────────────────────────────────────────
watch(chatOpen, (val) => {
    if (val) {
        scrollChatBottom();
        startProactiveAlerts();
    }
});

const deviceSearchRef = ref<HTMLInputElement | null>(null);

function _onKeydown(e: KeyboardEvent) {
    const inInput = e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement;

    if (e.key === 'Escape') {
        if (showDeviceDetail.value) { closeDeviceDetail(); return; }
        if (deviceSearch.value) { deviceSearch.value = ''; deviceSearchRef.value?.blur(); return; }
    }

    // ⌘K / Ctrl+K → focus search
    if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault();
        deviceSearchRef.value?.focus();
        deviceSearchRef.value?.select();
        return;
    }

    // / → focus search (when not already in an input)
    if (e.key === '/' && !inInput) {
        e.preventDefault();
        deviceSearchRef.value?.focus();
    }
}
const route = useRoute();
const router = useRouter();
function goToAddDevice() { router.push('/device-onboarding'); }

async function openDeviceByQuery(imei?: string, vehicle?: string) {
    const maxWait = 8000;
    const interval = 200;
    let elapsed = 0;
    while (allDevicesFlat.value.length === 0 && elapsed < maxWait) {
        await new Promise(r => setTimeout(r, interval));
        elapsed += interval;
    }
    const device = allDevicesFlat.value.find(d => {
        if (imei && d.imei === imei) return true;
        if (vehicle && (d.vehicle_label === vehicle || d.vehicle === vehicle)) return true;
        return false;
    });
    if (device) {
        await nextTick();
        openDeviceDetail(buildDevice(device));
    }
}

onMounted(async () => {
    applyFullScreen();
    updateClock();
    clockTimer = setInterval(updateClock, 1000);
    // Populate the Device Type filter chips from the backend's configured list
    deviceService.getAddDeviceOptions().then(r => { addDeviceOptions.value = r; }).catch(() => {});
    await loadDashboard();
    _restoreChatSession();
    window.addEventListener('keydown', _onKeydown);

    const imei = route.query.imei as string | undefined;
    const vehicle = route.query.vehicle as string | undefined;
    if (imei || vehicle) {
        openDeviceByQuery(imei, vehicle);
    }
});
onUnmounted(() => {
    clearInterval(clockTimer);
    if (autoRefreshTimer !== null) clearInterval(autoRefreshTimer);
    if (_proactiveTimer !== null) clearInterval(_proactiveTimer);
    if (_botStateTimer !== null) clearTimeout(_botStateTimer);
    restoreLayout();
    window.removeEventListener('keydown', _onKeydown);
});
</script>

<style scoped>
*,*::before,*::after { box-sizing: border-box; }

.shell {
    /* ── Dark glassmorphism palette ── */
    --ink: #04060f; --ink-2: #080d1a; --ink-3: #131c35;
    --surface: #0d1425; --surf-2: #080d1a; --surf-3: #1a2540;
    --border: rgba(255,255,255,.08); --border-2: rgba(255,255,255,.13);
    --text-1: #f8fafc; --text-2: #dce6ef; --text-3: #a8b8c8; --text-4: #7d92a8;
    --blue: #3b82f6; --blue-2: #2563eb; --blue-bg: rgba(59,130,246,.1); --blue-mid: rgba(59,130,246,.3);
    --green: #10b981; --green-bg: rgba(16,185,129,.1);
    --amber: #f59e0b; --amber-bg: rgba(245,158,11,.1);
    --red: #ef4444;   --red-bg:  rgba(239,68,68,.1);
    --purple: #8b5cf6;
    /* glow helpers */
    --glow-blue:   rgba(59,130,246,.35);
    --glow-green:  rgba(16,185,129,.3);
    --glow-amber:  rgba(245,158,11,.3);
    --glow-red:    rgba(239,68,68,.3);
    --glass:       rgba(255,255,255,.04);

    display: grid;
    grid-template-rows: 1fr;
    grid-template-columns: 280px 1fr;
    height: 100%;
    min-height: 0;
    font-family: 'DM Sans', sans-serif;
    background: var(--ink);
    overflow: hidden;
}

/* TOPBAR */
.topbar {
    grid-column: 1 / -1;
    background: linear-gradient(180deg, var(--ink-2), var(--ink-2) 60%, var(--ink));
    border-bottom: 1px solid rgba(255,255,255,.06);
    box-shadow: 0 2px 10px rgba(0,0,0,.25);
    display: flex; align-items: center;
    padding: 0 20px; gap: 16px; z-index: 50;
}
.logo { display: flex; align-items: center; gap: 10px; flex-shrink: 0; }
.logo-mark {
    width: 30px; height: 30px; border-radius: 8px;
    background: linear-gradient(135deg,#1A56DB,#7A5AF8);
    display: flex; align-items: center; justify-content: center;
}
.logo-mark svg { width: 16px; height: 16px; color: #fff; }
.logo-name { font-family: 'Syne', sans-serif; font-size: 17px; font-weight: 700; color: #fff; letter-spacing: -.02em; }
.logo-tag  { font-size: 15px; font-weight: 700; letter-spacing: -.01em; color: #f8fafc; margin-left: 2px; }
.topbar-divider { width: 1px; height: 24px; background: rgba(255,255,255,.08); }
.topbar-meta { font-size: 12.5px; color: rgba(255,255,255,.85); font-family: 'DM Mono', monospace; font-weight: 500; }
.topbar-right { margin-left: auto; display: flex; align-items: center; gap: 12px; position: relative; }
.status-pill {
    display: flex; align-items: center; gap: 6px;
    padding: 4px 10px; border-radius: 20px;
    background: rgba(18,183,106,.12); border: 1px solid rgba(18,183,106,.2);
    font-size: 11px; font-weight: 600; color: #34D399; font-family: 'DM Mono', monospace;
}
.status-pill-dot {
    width: 6px; height: 6px; border-radius: 50%; background: #34D399;
    animation: pulse 2s ease infinite;
}
@keyframes pulse { 0%,100%{opacity:1;transform:scale(1)} 50%{opacity:.5;transform:scale(.8)} }
.topbar-time   { font-family: 'DM Mono', monospace; font-size: 11px; color: rgba(255,255,255,.3); }
.topbar-avatar {
    width: 30px; height: 30px; border-radius: 50%;
    background: linear-gradient(135deg,#1A56DB,#7A5AF8);
    display: flex; align-items: center; justify-content: center;
    font-size: 11px; font-weight: 700; color: #fff; cursor: pointer;
}

/* LEFT RAIL */
.left-rail {
    background: var(--ink-2);
    border-right: 1px solid rgba(255,255,255,.05);
    display: flex; flex-direction: column; overflow: hidden;
    min-height: 0;
}
.metric-strip { padding: 14px; display: grid; grid-template-columns: 1fr 1fr; gap: 8px; flex-shrink: 0; }
.mini-metric {
    background: rgba(255,255,255,.04); border: 1px solid rgba(255,255,255,.06);
    border-radius: 8px; padding: 10px 12px;
}
.mini-metric-val { font-family: 'Syne', sans-serif; font-size: 22px; font-weight: 700; color: #fff; line-height: 1; }
.mini-metric-lbl { font-size: 10px; color: rgba(255,255,255,.35); margin-top: 3px; font-weight: 500; }
.mini-metric.green .mini-metric-val { color: #34D399; }
.mini-metric.amber .mini-metric-val { color: #FCD34D; }
.mini-metric.red   .mini-metric-val { color: #F87171; }

.rail-section { padding: 16px 14px 8px; border-bottom: 1px solid rgba(255,255,255,.04); }
.rail-label { font-size: 11px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: rgba(255,255,255,.88); margin-bottom: 10px; padding: 0 6px; }
.vehicle-item {
    display: flex; align-items: center; gap: 10px;
    padding: 8px 16px; border-radius: 8px; cursor: pointer;
    transition: background .15s; margin-bottom: 1px; border: 1px solid transparent;
}
.vehicle-item:hover  { background: rgba(255,255,255,.05); }
.vehicle-item.active { background: rgba(59,130,246,.1); border-color: rgba(59,130,246,.25); }
.veh-icon { width: 15px; height: 15px; color: var(--text-4); flex-shrink: 0; }
.vehicle-item.active .veh-icon { color: var(--blue); }
.veh-name { font-size: 14px; font-weight: 600; color: var(--text-1); flex: 1; }
.vehicle-item.active .veh-name { color: var(--blue); }
.veh-name--unassigned { color: var(--text-4); font-style: italic; }
.veh-count {
    font-size: 11px; font-weight: 600; color: var(--text-3);
    background: rgba(255,255,255,.08); border-radius: 999px;
    padding: 1px 8px; min-width: 22px; text-align: center; flex-shrink: 0;
}
.vehicle-item.veh-unassigned { opacity: .75; }
.vehicle-item.veh-unassigned:hover { opacity: 1; }

.alert-item-small {
    display: flex; align-items: flex-start; gap: 8px;
    padding: 8px 10px; border-radius: 8px; margin-bottom: 4px;
    background: rgba(255,255,255,.03); border: 1px solid rgba(255,255,255,.04);
    cursor: pointer; transition: border-color .15s;
}
.alert-item-small:hover { border-color: rgba(255,255,255,.1); }
.alert-dot-s   { width: 6px; height: 6px; border-radius: 50%; flex-shrink: 0; margin-top: 3px; }
.alert-title-s { font-size: 11.5px; font-weight: 500; color: rgba(255,255,255,.7); line-height: 1.3; }
.alert-meta-s  { font-size: 10.5px; color: rgba(255,255,255,.3); margin-top: 2px; font-family: 'DM Mono', monospace; }

/* CENTRE */
.centre {
    background:
        radial-gradient(ellipse 900px 420px at 15% 0%, rgba(194,14,26,.05), transparent 60%),
        var(--surf-2);
    display: flex; flex-direction: column;
    overflow: hidden;   /* outer panel never scrolls */
    min-height: 0;
}
/* devices area — scrolls inside centre, ribbon+header stay pinned */
.devices-area {
    flex: 1; overflow: auto; min-height: 0;
    padding: 16px 20px; display: flex; flex-direction: column; gap: 12px;
    transform: translateZ(0);           /* promote scroll container to compositor layer */
    -webkit-overflow-scrolling: touch;  /* smooth momentum scroll on webkit */
}
/* In list mode — keep outer scroll active so table + paginator are reachable */
.devices-area:has(.device-list-wrap) {
    padding-bottom: 16px;
}
.devices-area::-webkit-scrollbar { width: 4px; }
.devices-area::-webkit-scrollbar-thumb { background: var(--border-2); border-radius: 10px; }

.alert-ribbon {
    background: rgba(239,68,68,.07); border: 1px solid rgba(239,68,68,.25);
    border-radius: 8px; padding: 9px 14px;
    display: flex; align-items: center; gap: 10px;
    margin: 12px 20px 0; flex-shrink: 0;
    animation: ribbonIn .3s ease;
}
@keyframes ribbonIn { from { opacity:0; transform:translateY(-4px); } to { opacity:1; transform:translateY(0); } }
.alert-ribbon svg { width: 15px; height: 15px; color: var(--red); flex-shrink: 0; }
.alert-ribbon-text { font-size: 12px; color: #fca5a5; flex: 1; line-height: 1.4; }
.ribbon-dismiss { font-size: 11px; color: var(--red); font-weight: 600; cursor: pointer; background: none; border: 1px solid rgba(239,68,68,.3); border-radius: 5px; padding: 2px 10px; font-family: inherit; transition: background .15s; }
.ribbon-dismiss:hover { background: rgba(239,68,68,.1); }

.vehicle-header-bar {
    background: var(--ink-2);
    border-bottom: 1px solid var(--border);
    padding: 14px 20px; display: flex; align-items: center; gap: 16px;
    flex-shrink: 0;
    position: sticky; top: 0; z-index: 10;
}
.vhb-icon {
    width: 44px; height: 44px; border-radius: 12px;
    background: var(--blue-bg); display: flex; align-items: center; justify-content: center; flex-shrink: 0;
}
.vhb-icon svg { width: 22px; height: 22px; color: var(--blue); }
.vhb-reg  { font-family: 'Syne', sans-serif; font-size: 19px; font-weight: 700; color: var(--text-1); letter-spacing: -.01em; }
.vhb-sub  { font-size: 12px; color: var(--text-3); margin-top: 2px; display: flex; gap: 10px; }
.vhb-sub span { display: flex; align-items: center; gap: 4px; }
.vhb-stats { margin-left: auto; display: flex; gap: 20px; }
.vhb-stat  { text-align: center; }
.vhb-val   { font-family: 'Syne', sans-serif; font-size: 18px; font-weight: 700; color: var(--text-1); line-height: 1; }
.vhb-stat-lbl { font-size: 10px; color: var(--text-3); text-transform: uppercase; letter-spacing: .05em; margin-top: 2px; }
.vhb-divider  { width: 1px; background: var(--border); align-self: stretch; }
.vhb-tag { padding: 3px 8px; border-radius: 6px; font-size: 10.5px; font-weight: 600; display: inline-flex; align-items: center; gap: 4px; }
.vhb-tag.online  { background: rgba(16,185,129,.12); color: #34d399; border: 1px solid rgba(16,185,129,.25); }
.vhb-tag.warning { background: rgba(245,158,11,.12); color: #fcd34d; border: 1px solid rgba(245,158,11,.25); }
.vhb-tag.active  { background: rgba(16,185,129,.12); color: #34d399; border: 1px solid rgba(16,185,129,.25); }
.vhb-tag.offline { background: rgba(100,116,139,.1); color: var(--text-3); border: 1px solid rgba(100,116,139,.2); }

.devices-row  { display: grid; grid-template-columns: repeat(2,1fr); gap: 12px; }

.dev-card {
    background: var(--surface); border: 1px solid var(--border);
    border-radius: 14px; overflow: hidden;
    transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
    transition: transform .18s cubic-bezier(.4,0,.2,1), box-shadow .18s, border-color .18s;
    animation: cardIn .4s ease both;
    position: relative;
}
.dev-card::before {
    content: '';
    position: absolute; top: 0; left: 0; right: 0; height: 1px;
    background: linear-gradient(90deg, transparent, var(--_card-accent, var(--blue)), transparent);
    opacity: .7;
}
.dev-card::after {
    content: '';
    position: absolute; top: 0; right: 0;
    width: 120px; height: 120px;
    background: radial-gradient(circle at 100% 0%, var(--_card-accent, var(--blue)), transparent 65%);
    opacity: .05; pointer-events: none;
}
.dev-card:hover { transform: translateY(-2px); box-shadow: 0 12px 40px rgba(0,0,0,.5); border-color: var(--border-2); }
.dev-card.online  { --_card-accent: var(--green); border-left: 3px solid var(--green); }
.dev-card.warning { --_card-accent: var(--amber); border-left: 3px solid var(--amber); }
.dev-card.offline { --_card-accent: var(--text-4); border-left: 3px solid var(--text-4); opacity: .8; }
.dev-card.faulty  { --_card-accent: var(--red);   border-left: 3px solid var(--red); }
@keyframes cardIn { from{opacity:0;transform:translateY(10px)} to{opacity:1;transform:translateY(0)} }
@keyframes spin { to { transform: rotate(360deg); } }

.dc-head  { padding: 12px 14px 10px; display: flex; align-items: flex-start; gap: 10px; }
.dc-icon  { width: 36px; height: 36px; border-radius: 9px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.dc-icon svg { width: 17px; height: 17px; }
.dc-icon.gps  { background: var(--blue-bg); color: var(--blue); }
.dc-icon.obd  { background: #FFF6ED; color: #C4320A; }
.dc-icon.fuel { background: #FEF9C3; color: #A16207; }
.dc-icon.lock { background: #F0FDF4; color: #16A34A; }
.dc-icon.cam  { background: #FDF4FF; color: #9333EA; }
.dc-name { font-size: 14.5px; font-weight: 700; color: var(--text-1); }
.dc-type { font-size: 12.5px; color: var(--text-2); margin-top: 2px; }
.dc-badges { margin-left: auto; display: flex; flex-direction: column; gap: 4px; align-items: flex-end; }

.badge { display: inline-flex; align-items: center; gap: 4px; padding: 3px 9px; border-radius: 20px; font-size: 11.5px; font-weight: 600; }
.badge-dot { width: 5px; height: 5px; border-radius: 50%; }
.badge.online  { background: rgba(16,185,129,.12);  color: #34d399; border: 1px solid rgba(16,185,129,.3); }
.badge.online .badge-dot { background: var(--green); box-shadow: 0 0 6px var(--glow-green); }
.badge.warning { background: rgba(245,158,11,.12); color: #fcd34d; border: 1px solid rgba(245,158,11,.3); }
.badge.warning .badge-dot { background: var(--amber); box-shadow: 0 0 6px var(--glow-amber); }
.badge.offline { background: rgba(100,116,139,.1); color: var(--text-3); border: 1px solid rgba(100,116,139,.2); }
.badge.offline .badge-dot { background: var(--text-4); }
.badge.active  { background: rgba(59,130,246,.1);  color: #93c5fd; border: 1px solid rgba(59,130,246,.3); }
.badge.active .badge-dot { background: var(--blue); box-shadow: 0 0 6px var(--glow-blue); }
.badge.faulty  { background: rgba(239,68,68,.12);  color: #fca5a5; border: 1px solid rgba(239,68,68,.3); }
.badge.faulty .badge-dot { background: var(--red); box-shadow: 0 0 6px var(--glow-red); }

/* Light mode — the dark theme's pastel text (e.g. #93c5fd) has poor contrast on white */
.shell.light .badge.online  { background: rgba(16,185,129,.1);  color: #047857; border-color: rgba(16,185,129,.35); }
.shell.light .badge.warning { background: rgba(245,158,11,.1); color: #b45309; border-color: rgba(245,158,11,.35); }
.shell.light .badge.offline { background: #f1f5f9; color: #64748b; border-color: #e2e8f0; }
.shell.light .badge.active  { background: rgba(37,99,235,.08);  color: #1d4ed8; border-color: rgba(37,99,235,.3); }
.shell.light .badge.faulty  { background: rgba(239,68,68,.08);  color: #b91c1c; border-color: rgba(239,68,68,.3); }

.dc-stats { display: flex; gap: 6px; padding: 0 14px 10px; flex-wrap: wrap; }
.dc-stat  { flex: 1; min-width: 72px; background: var(--surf-2); border: 1px solid var(--border); border-radius: 7px; padding: 6px 9px; }
.dc-stat-lbl { font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: .05em; color: var(--text-3); }
.dc-stat-val { font-size: 13.5px; font-weight: 700; font-family: 'DM Mono', monospace; color: var(--text-1); margin-top: 2px; }
.dc-stat-val.good { color: var(--green); }
.dc-stat-val.warn { color: var(--amber); }
.dc-stat-val.bad  { color: var(--red); }

.conn-row { display: flex; align-items: center; justify-content: space-between; padding: 6px 14px 10px; }
.conn-quality { display: flex; align-items: center; gap: 6px; font-size: 13px; font-weight: 600; }
.conn-quality.strong   { color: var(--green); }
.conn-quality.degraded { color: var(--amber); }
.signal-bars { display: flex; align-items: flex-end; gap: 2px; }
.sb { width: 3px; border-radius: 1px; background: var(--border-2); }
.sb.on   { background: var(--green); }
.sb.on.w { background: var(--amber); }
.sb:nth-child(1){height:5px}.sb:nth-child(2){height:8px}.sb:nth-child(3){height:11px}.sb:nth-child(4){height:14px}
.config-status { font-size: 10.5px; font-family: 'DM Mono', monospace; }
.config-status.ok      { color: var(--green); }
.config-status.pending { color: var(--amber); }
.config-status.fail    { color: var(--red); }

.dc-footer { display: flex; border-top: 1px solid var(--border); background: var(--surf-2); }
.dc-action {
    flex: 1; display: flex; align-items: center; justify-content: center;
    gap: 5px; padding: 8px 4px; font-size: 11px; font-weight: 500;
    color: var(--text-3); cursor: pointer; border: none; background: none;
    font-family: 'DM Sans', sans-serif;
    border-right: 1px solid var(--border); transition: all .15s;
}
.dc-action:last-child { border-right: none; }
.dc-action:hover { background: var(--surf-3); color: var(--text-1); }
.dc-action svg   { width: 12px; height: 12px; }

/* ASSISTANT PANEL */
.assistant-panel {
    background: var(--surface);
    border-left: 1px solid var(--border);
    display: flex; flex-direction: column; overflow: hidden;
    min-height: 0;
}
.ap-header {
    padding: 14px 18px; border-bottom: 1px solid var(--border);
    display: flex; align-items: center; gap: 10px; flex-shrink: 0;
}
.ap-avatar {
    width: 34px; height: 34px; border-radius: 10px;
    background: linear-gradient(135deg, var(--ink), var(--ink-3));
    display: flex; align-items: center; justify-content: center; flex-shrink: 0;
    position: relative;
}
.ap-avatar svg { width: 17px; height: 17px; color: rgba(255,255,255,.9); }
.ap-avatar::after {
    content: ''; position: absolute; bottom: -1px; right: -1px;
    width: 9px; height: 9px; border-radius: 50%;
    background: #34D399; border: 2px solid var(--surface);
}
.ap-title { font-family: 'Syne', sans-serif; font-size: 14px; font-weight: 700; color: var(--text-1); }
.ap-sub   { font-size: 11px; color: var(--text-3); margin-top: 1px; }
.ap-header-actions { margin-left: auto; display: flex; gap: 6px; }
.ap-icon-btn {
    width: 28px; height: 28px; border-radius: 7px;
    border: 1px solid var(--border); background: var(--surf-2);
    display: flex; align-items: center; justify-content: center;
    cursor: pointer; transition: all .15s;
}
.ap-icon-btn:hover { background: var(--surf-3); border-color: var(--border-2); }
.ap-icon-btn svg   { width: 13px; height: 13px; color: var(--text-3); }


/* CENTRE TABS */
.centre-tabs {
    display: flex; align-items: center; gap: 4px;
    padding: 0 20px; background: var(--surface);
    border-bottom: 1px solid var(--border); flex-shrink: 0; height: 48px;
}
.c-tab-right {
    margin-left: auto; display: flex; align-items: center; gap: 8px;
}
.c-tab {
    display: inline-flex; align-items: center; gap: 6px;
    padding: 7px 12px; border-radius: 8px 8px 0 0; border: none;
    background: none; font-size: 12px; font-weight: 500;
    color: var(--text-3); cursor: pointer; font-family: 'DM Sans', sans-serif;
    border-bottom: 2px solid transparent; transition: all .15s;
}
.c-tab:hover { color: var(--text-1); background: var(--surf-2); }
.c-tab.active { color: var(--blue); border-bottom-color: var(--blue); font-weight: 600; }
.c-tab-add {
    display: inline-flex; align-items: center; gap: 6px;
    padding: 7px 14px; border-radius: 8px; border: 1px solid var(--blue);
    background: var(--blue-bg); font-size: 12px; font-weight: 600;
    color: var(--blue); cursor: pointer; font-family: 'DM Sans', sans-serif;
    transition: all .15s;
}
.c-tab-add:hover { background: var(--blue); color: #fff; }

/* COMMAND DROPDOWN */
.cmd-dropdown {
    position: absolute; bottom: calc(100% + 4px); left: 0; right: 0;
    background: var(--surface); border: 1px solid var(--border-2);
    border-radius: 10px; box-shadow: 0 8px 24px rgba(0,0,0,.12);
    z-index: 200; overflow: hidden; min-width: 160px;
}
.cmd-item {
    padding: 9px 14px; font-size: 12px; font-weight: 500; color: var(--text-2);
    cursor: pointer; transition: background .1s;
}
.cmd-item:hover { background: var(--blue-bg); color: var(--blue); }
.cmd-item--danger { color: #e53935; }
.cmd-item--danger:hover { background: #fdecea; color: #c62828; }
.cmd-item--success { color: #2e7d32; }
.cmd-item--success:hover { background: #e8f5e9; color: #1b5e20; }
.cmd-sep { height: 1px; background: var(--border); margin: 3px 0; }

/* ALL DEVICES TABLE */
.all-dev-header {
    display: flex; align-items: center; justify-content: space-between;
    margin-bottom: 14px;
}
.all-dev-title { font-family: 'Syne', sans-serif; font-size: 16px; font-weight: 700; color: var(--text-1); }
.all-dev-count { font-size: 13px; color: var(--text-2); font-family: 'DM Mono', monospace; }

.all-dev-table {
    width: 100%; border-collapse: collapse; font-size: 14px;
}
.all-dev-table th {
    text-align: left; font-size: 11px; font-weight: 700; letter-spacing: .06em;
    text-transform: uppercase; color: var(--text-2);
    padding: 8px 12px; border-bottom: 2px solid var(--border);
    white-space: nowrap;
}
.all-dev-table td { padding: 11px 12px; border-bottom: 1px solid var(--border); color: var(--text-1); }
.all-dev-row { transition: background .15s; cursor: pointer; }
.all-dev-row:hover { background: var(--surf-2); }
.all-dev-table .mono { font-family: 'DM Mono', monospace; font-size: 13px; }

.cert-empty {
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    padding: 60px 20px; gap: 12px; color: var(--text-3); font-size: 14px; font-weight: 500;
}
.cert-dl-btn {
    display: inline-flex; align-items: center; gap: 5px; padding: 5px 10px;
    border: 1px solid var(--border); border-radius: 6px; background: var(--surf-2);
    font-size: 11px; font-weight: 500; color: var(--text-2); cursor: pointer;
    font-family: 'DM Sans', sans-serif; transition: all .15s;
}
.cert-dl-btn:hover { background: var(--blue-bg); border-color: var(--blue-mid); color: var(--blue); }

.cert-import-btn {
    display: inline-flex; align-items: center; gap: 5px; padding: 5px 12px;
    border: 1px solid var(--blue-mid); border-radius: 6px; background: var(--blue-bg);
    font-size: 11px; font-weight: 600; color: var(--blue); cursor: pointer;
    font-family: 'DM Sans', sans-serif; transition: all .15s; white-space: nowrap;
}
.cert-import-btn:hover:not(:disabled) { background: var(--blue); color: #fff; }
.cert-import-btn:disabled { opacity: .6; cursor: not-allowed; }

.import-dialog-overlay {
    position: fixed; inset: 0; background: rgba(5,8,20,.7);
    z-index: 10000; display: flex; align-items: center; justify-content: center;
}
.import-dialog {
    background: #111827; border-radius: 14px; width: 380px; max-width: 95vw;
    padding: 24px; box-shadow: 0 24px 60px rgba(0,0,0,.5);
    border: 1px solid rgba(255,255,255,.1);
    animation: slideUp .2s ease;
}
/* Override hardcoded light-mode text inside the dialog */
.import-dialog > div { color: #e2eaf2 !important; }
.import-dialog strong { color: #f8fafc !important; }
.import-dialog label { color: #b8ccd8; }
/* Light mode: restore white background */
.shell.light .import-dialog {
    background: #fff;
    border-color: #e2e8f0;
    box-shadow: 0 24px 60px rgba(0,0,0,.15);
}
.shell.light .import-dialog > div { color: #0f172a !important; }
.shell.light .import-dialog strong { color: #0f172a !important; }
.shell.light .import-dialog label { color: #475569; }

/* ── DEVICE DETAIL SIDE PANEL ── */

/* Backdrop */
.dp-bd {
    position: fixed; inset: 0; z-index: 299;
    background: rgba(4,6,15,.55); backdrop-filter: blur(3px);
}
.dp-bd-enter-active { transition: opacity .3s ease; }
.dp-bd-leave-active { transition: opacity .2s ease; }
.dp-bd-enter-from, .dp-bd-leave-to { opacity: 0; }

/* Panel shell — 560px, full height, no scroll */
.dp {
    position: fixed; top: 0; right: 0; height: 100vh; z-index: 300;
    width: 560px; max-width: 98vw;
    background: #0a1120;
    border-left: 1px solid rgba(255,255,255,.07);
    box-shadow: -16px 0 60px rgba(0,0,0,.6);
    display: flex; flex-direction: column; overflow: hidden;
}
.dp-enter-active { transition: transform .38s cubic-bezier(.22,.68,0,1.15), opacity .25s ease; }
.dp-leave-active { transition: transform .2s ease, opacity .16s ease; }
.dp-enter-from, .dp-leave-to { transform: translateX(100%); opacity: 0; }
.dp.online  { border-left-color: rgba(16,185,129,.3);  box-shadow: -16px 0 60px rgba(0,0,0,.6), -1px 0 20px rgba(16,185,129,.08); }
.dp.offline { border-left-color: rgba(148,163,184,.15); }
.dp.faulty  { border-left-color: rgba(239,68,68,.3);   box-shadow: -16px 0 60px rgba(0,0,0,.6), -1px 0 20px rgba(239,68,68,.08); }

/* Scan bar */
.dp-bar {
    height: 2px; flex-shrink: 0;
    background: linear-gradient(90deg, transparent, rgba(16,185,129,.9), rgba(59,130,246,.8), transparent);
    background-size: 300% 100%; animation: dpScan 2.5s linear infinite;
}
.dp-bar.offline { background: linear-gradient(90deg, transparent, rgba(100,116,139,.5), transparent); background-size: 300%; }
.dp-bar.faulty  { background: linear-gradient(90deg, transparent, rgba(239,68,68,.9), transparent); background-size: 300%; }
@keyframes dpScan { 0%{background-position:200% 0} 100%{background-position:-200% 0} }

/* Header */
.dp-head { flex-shrink: 0; padding: 14px 16px 0; position: relative; overflow: hidden; }
.dp-head-glow {
    position: absolute; inset: 0; pointer-events: none; transition: background .4s;
    background: radial-gradient(ellipse 130% 200% at 50% -20%, rgba(16,185,129,.09) 0%, transparent 65%);
}
.dp-head-glow.offline { background: radial-gradient(ellipse 130% 200% at 50% -20%, rgba(100,116,139,.06) 0%, transparent 65%); }
.dp-head-glow.faulty  { background: radial-gradient(ellipse 130% 200% at 50% -20%, rgba(239,68,68,.09) 0%, transparent 65%); }
.dp-head-glow.inactive{ background: radial-gradient(ellipse 130% 200% at 50% -20%, rgba(245,158,11,.08) 0%, transparent 65%); }

/* Identity row */
.dp-identity { display: flex; align-items: center; gap: 13px; position: relative; }

/* Glowing ring */
.dp-ring { position: relative; width: 48px; height: 48px; flex-shrink: 0; }
.dp-ring-inner {
    width: 48px; height: 48px; border-radius: 50%;
    border: 1.5px solid rgba(16,185,129,.4);
    background: radial-gradient(circle, rgba(16,185,129,.13) 0%, transparent 70%);
    box-shadow: 0 0 16px rgba(16,185,129,.12), inset 0 0 10px rgba(16,185,129,.06);
    display: flex; align-items: center; justify-content: center;
    position: relative; z-index: 1; transition: all .3s;
}
.dp-ring-inner.offline { border-color: rgba(100,116,139,.25); background: rgba(100,116,139,.05); box-shadow: none; }
.dp-ring-inner.faulty  { border-color: rgba(239,68,68,.4); background: radial-gradient(circle, rgba(239,68,68,.12) 0%, transparent 70%); box-shadow: 0 0 16px rgba(239,68,68,.12); }
.dp-ring-inner.inactive{ border-color: rgba(245,158,11,.3); background: radial-gradient(circle, rgba(245,158,11,.08) 0%, transparent 70%); box-shadow: 0 0 12px rgba(245,158,11,.08); }
.dp-ping {
    position: absolute; inset: -5px; border-radius: 50%;
    border: 1px solid rgba(16,185,129,.22);
    animation: dpPing 2s ease-out infinite;
}
.dp-ping2 { animation-delay: .8s; }
.dp-ping--faulty { border-color: rgba(239,68,68,.22); animation-duration: 1.2s; }
@keyframes dpPing { 0%{transform:scale(1);opacity:.4} 100%{transform:scale(1.55);opacity:0} }

/* Text */
.dp-info { flex: 1; min-width: 0; }
.dp-imei { font-family: 'DM Mono', monospace; font-size: 16px; font-weight: 700; color: #f8fafc; letter-spacing: .02em; line-height: 1; }
.dp-sub  { font-size: 12.5px; color: #8daabb; margin-top: 5px; display: flex; align-items: center; gap: 7px; flex-wrap: wrap; }
.dp-type-lbl { color: #aabccc; }
.dp-veh-badge { background: rgba(59,130,246,.1) !important; color: #93c5fd !important; border-color: rgba(59,130,246,.18) !important; }

/* Close */
.dp-close {
    width: 30px; height: 30px; border-radius: 8px; flex-shrink: 0;
    border: 1px solid rgba(255,255,255,.08); background: rgba(255,255,255,.03);
    color: #64748b; cursor: pointer; display: flex; align-items: center; justify-content: center;
    transition: all .14s;
}
.dp-close:hover { background: rgba(239,68,68,.12); color: #ef4444; border-color: rgba(239,68,68,.28); }

/* Tabs */
.dp-tabs { display: flex; padding: 10px 16px 0; gap: 4px; flex-shrink: 0; border-bottom: 1px solid rgba(255,255,255,.06); margin-top: 12px; }
.dp-tab {
    padding: 7px 12px 9px; font-size: 12.5px; font-weight: 600; color: #8daabb;
    border: none; background: none; cursor: pointer; position: relative; transition: color .16s;
    font-family: 'DM Sans', sans-serif; display: flex; align-items: center; gap: 5px;
}
.dp-tab.act { color: #f8fafc; }
.dp-tab.act::after {
    content: ''; position: absolute; bottom: -1px; left: 0; right: 0; height: 2px;
    border-radius: 2px 2px 0 0;
    background: linear-gradient(90deg, #3b82f6, #10b981);
    animation: dpTabLine .18s ease both;
}
@keyframes dpTabLine { from{opacity:0;transform:scaleX(.4)} to{opacity:1;transform:scaleX(1)} }

/* Panels container */
.dp-panels { flex: 1; min-height: 0; position: relative; overflow: hidden; }
.dp-panel {
    position: absolute; inset: 0; display: none; flex-direction: column;
    animation: dpPanelIn .2s ease both;
}
.dp-panel.act { display: flex; }
@keyframes dpPanelIn { from{opacity:0;transform:translateY(8px)} to{opacity:1;transform:none} }

/* ── OVERVIEW panel layout ── */
.ov-body {
    flex: 1; min-height: 0; display: flex; flex-direction: column;
    padding: 10px 12px 10px; gap: 9px;
}
/* map + metrics row — flex fill with ~10% ceiling */
.ov-top { display: flex; gap: 10px; flex: 1; min-height: 0; max-height: calc(100vh - 360px); }
.ov-top.no-map { max-height: none; }

/* Map — wider, height = parent (matches metric grid) */
.ov-map {
    width: 260px; flex-shrink: 0;
    border-radius: 11px; overflow: hidden;
    border: 1px solid rgba(255,255,255,.08);
    position: relative;
}
.ov-map-overlay {
    position: absolute; inset: 0; pointer-events: none;
    background:
        linear-gradient(180deg, rgba(10,17,32,.5) 0%, transparent 22%, transparent 70%, rgba(10,17,32,.8) 100%),
        linear-gradient(90deg, rgba(10,17,32,.2) 0%, transparent 20%);
}
.ov-map-gateway-badge {
    position: absolute; top: 7px; left: 8px;
    font-size: 8.5px; font-weight: 500; color: #93c5fd;
    background: rgba(15,23,42,.85); backdrop-filter: blur(8px);
    padding: 3px 8px; border-radius: 5px; border: 1px solid rgba(59,130,246,.3);
    display: flex; align-items: center; gap: 4px; pointer-events: none; z-index: 2;
}
.ov-map-coords {
    position: absolute; bottom: 7px; left: 8px;
    font-family: 'DM Mono', monospace; font-size: 8px; color: rgba(255,255,255,.8);
    background: rgba(0,0,0,.6); backdrop-filter: blur(8px);
    padding: 3px 7px; border-radius: 5px; border: 1px solid rgba(255,255,255,.1); line-height: 1.6;
}
.ov-map-ts {
    position: absolute; top: 7px; right: 8px;
    font-size: 8.5px; color: rgba(255,255,255,.7);
    background: rgba(0,0,0,.55); backdrop-filter: blur(8px);
    padding: 3px 8px; border-radius: 5px; border: 1px solid rgba(255,255,255,.09);
    display: flex; align-items: center; gap: 5px;
}
.ts-dot { width: 5px; height: 5px; border-radius: 50%; background: #64748b; flex-shrink: 0; }
.ts-dot.active { background: #10b981; animation: tsDot 1.4s ease infinite; }
@keyframes tsDot { 0%,100%{opacity:1} 50%{opacity:.3} }
.ov-map-loading {
    position: absolute; inset: 0; display: flex; align-items: center; justify-content: center;
    background: rgba(10,17,32,.7); backdrop-filter: blur(4px);
}
.ov-map-no {
    width: 100%; height: 100%; display: flex; flex-direction: column;
    align-items: center; justify-content: center; gap: 8px;
    color: #2a3549; font-size: 11px; background: #060c1a;
}

/* 3×3 metric grid — fills remaining width, stretches to map height */
.ov-metrics {
    flex: 1; min-width: 0;
    display: grid; grid-template-columns: repeat(3, 1fr); grid-template-rows: repeat(3, 1fr);
    gap: 6px;
}
.ov-metrics.no-map {
    grid-template-columns: repeat(3, 1fr);
    grid-template-rows: auto;
    grid-auto-rows: minmax(78px, auto);
    width: 100%;
}
.ov-metrics.no-map .m {
    padding: 12px 14px;
}
.m {
    background: rgba(255,255,255,.03); border: 1px solid rgba(255,255,255,.07);
    border-radius: 9px; padding: 0 9px;
    display: flex; flex-direction: column; align-items: flex-start; justify-content: center; gap: 2px;
    transition: all .18s; position: relative; overflow: hidden;
}
.m::before {
    content: ''; position: absolute; inset: 0; opacity: 0;
    background: radial-gradient(circle at 50% 0, rgba(59,130,246,.1), transparent 70%);
    transition: opacity .18s; pointer-events: none;
}
.m:hover { border-color: rgba(255,255,255,.14); background: rgba(255,255,255,.055); }
.m:hover::before { opacity: 1; }
.m-icon {
    width: 22px; height: 22px; border-radius: 6px;
    background: rgba(255,255,255,.05); border: 1px solid rgba(255,255,255,.07);
    display: flex; align-items: center; justify-content: center;
    margin-bottom: 3px; flex-shrink: 0;
}
.m-val  { font-family: 'DM Mono', monospace; font-size: 14px; font-weight: 700; color: #f8fafc; line-height: 1; }
.m-unit { font-size: 10px; color: #7d92a8; font-weight: 500; }
.m-val.g { color: #34d399; } .m-val.a { color: #fcd34d; } .m-val.r { color: #f87171; } .m-val.b { color: #93c5fd; }
.m-lbl  { font-size: 10px; font-weight: 600; letter-spacing: .07em; text-transform: uppercase; color: #8daabb; }
.m-val  { transition: color .4s ease; }

/* ── Metric tile staggered entrance ── */
@keyframes mEnter { from { opacity: 0; transform: translateY(10px) scale(.95); } to { opacity: 1; transform: none; } }
.ov-metrics .m { animation: mEnter .4s cubic-bezier(.22,.68,0,1.2) both; }
.ov-metrics .m:nth-child(1) { animation-delay: 80ms; }
.ov-metrics .m:nth-child(2) { animation-delay: 115ms; }
.ov-metrics .m:nth-child(3) { animation-delay: 150ms; }
.ov-metrics .m:nth-child(4) { animation-delay: 185ms; }
.ov-metrics .m:nth-child(5) { animation-delay: 220ms; }
.ov-metrics .m:nth-child(6) { animation-delay: 255ms; }
.ov-metrics .m:nth-child(7) { animation-delay: 290ms; }
.ov-metrics .m:nth-child(8) { animation-delay: 325ms; }
.ov-metrics .m:nth-child(9) { animation-delay: 360ms; }

/* ── Map scale-in ── */
@keyframes mapIn { from { opacity: 0; transform: scale(.94); } to { opacity: 1; transform: scale(1); } }
.ov-map { animation: mapIn .5s cubic-bezier(.22,.68,0,1.1) both; animation-delay: 50ms; }

/* ── Command button stagger ── */
@keyframes cmdIn { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
.ov-cmds .dp-cmd { animation: cmdIn .28s ease both; }
.ov-cmds .dp-cmd:nth-child(1) { animation-delay: 380ms; }
.ov-cmds .dp-cmd:nth-child(2) { animation-delay: 415ms; }
.ov-cmds .dp-cmd:nth-child(3) { animation-delay: 450ms; }
.ov-cmds .dp-cmd:nth-child(4) { animation-delay: 485ms; }
.ov-cmds .dp-cmd:nth-child(5) { animation-delay: 520ms; }

/* ── Icon subtle breath & hover rotate ── */
@keyframes iconBreath { 0%,100% { box-shadow: 0 0 0 0 rgba(59,130,246,0); } 50% { box-shadow: 0 0 8px 2px rgba(59,130,246,.1); } }
.m-icon { animation: iconBreath 3.5s ease infinite; }
.m:nth-child(2) .m-icon { animation-delay: .4s; }
.m:nth-child(3) .m-icon { animation-delay: .8s; }
.m:nth-child(4) .m-icon { animation-delay: 1.2s; }
.m:nth-child(5) .m-icon { animation-delay: 1.6s; }
.m:nth-child(6) .m-icon { animation-delay: 2.0s; }
.m:nth-child(7) .m-icon { animation-delay: 2.4s; }
.m:nth-child(8) .m-icon { animation-delay: 2.8s; }
.m:nth-child(9) .m-icon { animation-delay: 3.2s; }
.m-icon svg { transition: transform .3s ease; }
.m:hover .m-icon svg { transform: rotate(12deg) scale(1.15); }

/* Bottom rows — small gap above to separate from map/metrics */
.ov-bottom { flex-shrink: 0; display: flex; flex-direction: column; gap: 16px; margin-top: 10px; }

/* section label */
.sec-lbl {
    font-size: 12px; font-weight: 800; letter-spacing: .08em; text-transform: uppercase;
    color: #7d92a8; display: flex; align-items: center; gap: 7px; margin-bottom: 6px;
}
.sec-lbl::after { content: ''; flex: 1; height: 1px; background: rgba(255,255,255,.05); }

/* Commands */
.ov-cmds { display: flex; gap: 6px; flex-wrap: wrap; }
.dp-cmd {
    padding: 7px 13px; border-radius: 8px; border: 1px solid rgba(255,255,255,.1);
    background: rgba(255,255,255,.05); font-size: 12px; font-weight: 600;
    color: #aabccc; cursor: pointer; font-family: 'DM Sans', sans-serif;
    transition: all .14s; display: flex; align-items: center; gap: 5px;
    letter-spacing: .01em;
}
.dp-cmd svg { opacity: .7; transition: opacity .14s; }
.dp-cmd:hover { background: rgba(59,130,246,.14); color: #93c5fd; border-color: rgba(59,130,246,.32); transform: translateY(-1px); box-shadow: 0 4px 12px rgba(59,130,246,.1); }
.dp-cmd:hover svg { opacity: 1; }
.dp-cmd--danger  { background: rgba(239,68,68,.05); border-color: rgba(239,68,68,.22); color: #f87171; }
.dp-cmd--danger svg { opacity: .65; }
.dp-cmd--danger:hover  { background: rgba(239,68,68,.12); border-color: rgba(239,68,68,.42); box-shadow: 0 4px 12px rgba(239,68,68,.1); transform: translateY(-1px); }
.dp-cmd--success { background: rgba(16,185,129,.05); border-color: rgba(16,185,129,.22); color: #34d399; }
.dp-cmd--success svg { opacity: .65; }
.dp-cmd--success:hover { background: rgba(16,185,129,.11); border-color: rgba(16,185,129,.42); box-shadow: 0 4px 12px rgba(16,185,129,.08); transform: translateY(-1px); }

/* Engine Cut/Allow — static "Engine Cut" / "Engine Allow" labels flank a
   sliding switch; the active side is highlighted and the knob parks toward
   it (right + green = Allow, left + red outline = Cut). One click flips. */
.dp-eng-row { display: inline-flex; align-items: center; gap: 9px; }
.dp-eng-side-label {
    font-size: 11px; font-weight: 700; letter-spacing: .02em; color: #4b5768;
    transition: color .2s ease; font-family: 'Inter', sans-serif;
}
.dp-eng-side-label--cut.active   { color: #f87171; }
.dp-eng-side-label--allow.active { color: #34d399; }

.dp-eng-switch {
    position: relative; display: inline-block; flex-shrink: 0;
    width: 52px; height: 28px; border-radius: 999px; padding: 0;
    border: 1.5px solid #ef4444; background: transparent;
    cursor: pointer; transition: background .2s ease, border-color .2s ease;
}
.dp-eng-switch:hover { filter: brightness(1.12); }
.dp-eng-switch.is-allow { border-color: #10b981; background: #10b981; }

.dp-eng-switch-knob {
    position: absolute; top: 3px; left: 3px;
    width: 20px; height: 20px; border-radius: 50%; background: #fff;
    box-shadow: 0 1px 3px rgba(0,0,0,.35); pointer-events: none;
    transition: transform .22s cubic-bezier(.34,1.56,.64,1);
}
.dp-eng-switch.is-allow .dp-eng-switch-knob { transform: translateX(24px); }

/* Troubleshoot section */
.ts-section { transition: opacity .25s; }
.ts-section--disabled { opacity: 0.28; pointer-events: none; }
.ts-online-badge {
    display: inline-flex; align-items: center; gap: 4px;
    font-size: 8.5px; font-weight: 600; letter-spacing: .04em; text-transform: none;
    color: #10b981; background: rgba(16,185,129,.1); border: 1px solid rgba(16,185,129,.2);
    border-radius: 20px; padding: 2px 7px; margin-left: 4px;
}
.ts-actions { display: flex; gap: 6px; margin-top: 7px; }

/* Troubleshoot chips — 2-column grid for consistent alignment */
.ov-trouble { display: grid; grid-template-columns: repeat(2, 1fr); gap: 5px; }
.t-chip {
    display: flex; align-items: center; gap: 6px;
    padding: 7px 11px; border-radius: 8px; font-size: 10px; font-weight: 600; border: 1px solid;
    transition: all .18s; letter-spacing: .01em;
}
.t-dot { width: 5px; height: 5px; border-radius: 50%; flex-shrink: 0; }
.t-chip.ok   { background: rgba(16,185,129,.05); border-color: rgba(16,185,129,.15); color: #4ade80; }
.t-chip.ok .t-dot { background: #10b981; }
.t-chip.warn { background: rgba(239,68,68,.08); border-color: rgba(239,68,68,.28); color: #fca5a5; }
.t-chip.warn .t-dot { background: #ef4444; animation: tsDot .9s ease infinite; }

/* Loading spinner */
.dp-spin {
    width: 18px; height: 18px; border: 2px solid rgba(255,255,255,.1);
    border-top-color: #3b82f6; border-radius: 50%; animation: spin .7s linear infinite;
}

/* ── DEVICE INFO panel ── */
.di-body { flex: 1; overflow-y: auto; padding: 14px; }
.di-body::-webkit-scrollbar { width: 3px; }
.di-body::-webkit-scrollbar-thumb { background: rgba(255,255,255,.08); border-radius: 3px; }

.di-img-card {
    border-radius: 12px; padding: 18px 16px;
    background: linear-gradient(135deg, rgba(59,130,246,.07), rgba(16,185,129,.05));
    border: 1px solid rgba(59,130,246,.14);
    display: flex; align-items: center; gap: 16px; margin-bottom: 14px;
    position: relative; overflow: hidden;
}
.di-img-card::before {
    content: ''; position: absolute; inset: 0; pointer-events: none;
    background: radial-gradient(ellipse 100% 150% at 0% 50%, rgba(59,130,246,.07), transparent 70%);
}
.di-img {
    width: 76px; height: 76px; border-radius: 12px;
    background: rgba(255,255,255,.05); border: 1px solid rgba(255,255,255,.1);
    display: flex; align-items: center; justify-content: center; flex-shrink: 0; position: relative; z-index: 1;
}
.di-text { position: relative; z-index: 1; }
.di-model { font-size: 16px; font-weight: 700; color: #f8fafc; }
.di-maker { font-size: 12.5px; color: #8daabb; margin-top: 3px; }
.di-aws {
    margin-top: 8px; font-family: 'DM Mono', monospace; font-size: 9px; color: #475569;
    background: rgba(255,255,255,.04); padding: 3px 8px; border-radius: 5px;
    border: 1px solid rgba(255,255,255,.07); display: inline-block; word-break: break-all;
}
.di-rows { display: flex; flex-direction: column; gap: 1px; }
.di-row {
    display: flex; align-items: center; justify-content: space-between;
    padding: 10px 12px; border-radius: 8px; transition: background .14s;
}
.di-row:hover { background: rgba(255,255,255,.03); }
.di-lbl { font-size: 12px; color: #8daabb; font-weight: 500; display: flex; align-items: center; gap: 7px; }
.di-lbl svg { opacity: .45; flex-shrink: 0; }
.di-val { font-size: 12.5px; color: #e2e8f0; font-weight: 600; font-family: 'DM Mono', monospace; text-align: right; }
.di-val.na { color: #4a617a; font-family: inherit; font-style: italic; font-weight: 400; font-size: 11.5px; }

/* ═══════════════════════════════════════════════
   UNIFIED MODAL DESIGN SYSTEM  (.md-*)
   ═══════════════════════════════════════════════ */

/* Overlay — blurred dark scrim, perfect centered flex */
.md-overlay {
    position: fixed; inset: 0; z-index: 9000;
    background: rgba(4,6,15,.72); backdrop-filter: blur(6px);
    display: flex; align-items: center; justify-content: center;
    padding: 20px;
}

/* Modal shell */
@keyframes mdIn {
    from { opacity: 0; transform: translateY(18px) scale(.96); }
    to   { opacity: 1; transform: none; }
}
.md {
    background: #080d1a; border: 1px solid rgba(255,255,255,.09);
    border-radius: 20px; width: 540px; max-width: 100%;
    max-height: calc(100vh - 48px); display: flex; flex-direction: column;
    box-shadow: 0 40px 100px rgba(0,0,0,.8), 0 0 0 1px rgba(255,255,255,.04) inset;
    animation: mdIn .22s cubic-bezier(.22,.68,0,1.2) both;
    overflow: hidden;
}
.md--bulk  { width: 520px; }
.md--wide  { width: 740px; }

/* Hero header band with gradient accent */
.md-hero {
    display: flex; align-items: center; gap: 14px;
    padding: 22px 24px 18px;
    position: relative; overflow: hidden; flex-shrink: 0;
    background: linear-gradient(135deg, rgba(59,130,246,.15) 0%, transparent 70%);
    border-bottom: 1px solid rgba(255,255,255,.07);
}
.md-hero::before {
    content: ''; position: absolute; inset: 0; pointer-events: none;
    background: radial-gradient(ellipse 120% 160% at 0% 0%, rgba(59,130,246,.18) 0%, transparent 60%);
}
.md-hero--amber  { background: linear-gradient(135deg,rgba(245,158,11,.12) 0%,transparent 70%); }
.md-hero--amber::before  { background: radial-gradient(ellipse 120% 160% at 0% 0%,rgba(245,158,11,.16) 0%,transparent 60%); }
.md-hero--purple { background: linear-gradient(135deg,rgba(139,92,246,.12) 0%,transparent 70%); }
.md-hero--purple::before { background: radial-gradient(ellipse 120% 160% at 0% 0%,rgba(139,92,246,.16) 0%,transparent 60%); }
.md-hero--green  { background: linear-gradient(135deg,rgba(16,185,129,.12) 0%,transparent 70%); }
.md-hero--green::before  { background: radial-gradient(ellipse 120% 160% at 0% 0%,rgba(16,185,129,.16) 0%,transparent 60%); }
.md-hero--blue   { background: linear-gradient(135deg,rgba(59,130,246,.14) 0%,transparent 70%); }

.md-hero-icon {
    width: 44px; height: 44px; border-radius: 12px; flex-shrink: 0;
    background: rgba(255,255,255,.07); border: 1px solid rgba(255,255,255,.1);
    display: flex; align-items: center; justify-content: center; position: relative; z-index: 1;
}
.md-hero-title { font-size: 15.5px; font-weight: 700; color: #f1f5f9; position: relative; z-index: 1; }
.md-hero-sub   { font-size: 11.5px; color: #475569; margin-top: 2px; position: relative; z-index: 1; }

.md-close {
    margin-left: auto; flex-shrink: 0; position: relative; z-index: 1;
    width: 30px; height: 30px; border-radius: 8px; border: 1px solid rgba(255,255,255,.1);
    background: rgba(255,255,255,.05); color: #64748b; cursor: pointer;
    display: flex; align-items: center; justify-content: center; transition: all .15s;
}
.md-close:hover { background: rgba(255,255,255,.1); color: #f1f5f9; border-color: rgba(255,255,255,.18); }

/* Body */
.md-body {
    flex: 1; overflow-y: auto; padding: 20px 24px;
    display: flex; flex-direction: column; gap: 12px;
}
.md-body::-webkit-scrollbar { width: 4px; }
.md-body::-webkit-scrollbar-thumb { background: rgba(255,255,255,.08); border-radius: 4px; }

/* Form primitives */
.md-grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.md-field  { display: flex; flex-direction: column; gap: 6px; }
.md-label  { font-size: 11px; font-weight: 700; color: #64748b; letter-spacing: .04em; text-transform: uppercase; }
.md-optional { font-size: 9.5px; font-weight: 400; color: #334155; margin-left: 4px; text-transform: none; letter-spacing: 0; }
.req { color: #ef4444; }

.md-input-wrap { position: relative; }
.md-input-icon {
    position: absolute; left: 12px; top: 50%; transform: translateY(-50%);
    color: #475569; pointer-events: none;
}
.md-input {
    width: 100%; padding: 10px 12px; border-radius: 10px;
    border: 1.5px solid rgba(255,255,255,.1); background: rgba(255,255,255,.04);
    font-size: 13px; font-family: 'DM Sans', sans-serif; color: #f8fafc;
    outline: none; transition: border-color .2s, background .2s, box-shadow .2s;
    appearance: none;
}
.md-input--icon { padding-left: 34px; }
.md-input:focus { border-color: #3b82f6; background: rgba(59,130,246,.06); box-shadow: 0 0 0 3px rgba(59,130,246,.14); }
.md-select { cursor: pointer; background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 24 24' fill='none' stroke='%2364748b' stroke-width='2'%3E%3Cpolyline points='6 9 12 15 18 9'/%3E%3C/svg%3E"); background-repeat: no-repeat; background-position: right 12px center; padding-right: 32px; }
.md-select option { background: #0d1425; color: #f8fafc; }

.md-info-strip {
    display: flex; align-items: flex-start; gap: 9px;
    padding: 11px 14px; border-radius: 10px;
    background: rgba(59,130,246,.07); border: 1px solid rgba(59,130,246,.18);
    font-size: 11.5px; color: #93c5fd; line-height: 1.55;
}

/* ── Add Device mode selector ──────────────────── */
.add-dev-mode-strip {
    display: grid; grid-template-columns: 1fr 1fr; gap: 8px;
}
.adm-opt {
    display: flex; align-items: flex-start; gap: 10px;
    padding: 12px 14px; border-radius: 12px; cursor: pointer; text-align: left;
    background: rgba(255,255,255,.03); border: 1.5px solid rgba(255,255,255,.08);
    transition: border-color .18s, background .18s; font-family: inherit;
}
.adm-opt:hover { border-color: rgba(255,255,255,.16); background: rgba(255,255,255,.05); }
.adm-opt.active { border-color: #3b82f6; background: rgba(59,130,246,.08); }
.adm-opt-dot {
    width: 14px; height: 14px; border-radius: 50%; flex-shrink: 0; margin-top: 2px;
    border: 2px solid rgba(255,255,255,.2); transition: border-color .18s, background .18s;
}
.adm-opt.active .adm-opt-dot {
    border-color: #3b82f6; background: #3b82f6;
    box-shadow: 0 0 0 3px rgba(59,130,246,.2);
}
.adm-opt-title { font-size: 12px; font-weight: 700; color: #cbd5e1; }
.adm-opt.active .adm-opt-title { color: #93c5fd; }
.adm-opt-desc  { font-size: 10.5px; color: #475569; margin-top: 2px; line-height: 1.4; }

.shell.light .adm-opt { background: #f8fafc; border-color: #e2e8f0; }
.shell.light .adm-opt:hover { border-color: #cbd5e1; background: #f1f5f9; }
.shell.light .adm-opt.active { border-color: #3b82f6; background: rgba(59,130,246,.06); }
.shell.light .adm-opt-dot { border-color: #cbd5e1; background: transparent; }
.shell.light .adm-opt.active .adm-opt-dot { border-color: #3b82f6; background: #3b82f6; }
.shell.light .adm-opt-title { color: #1e293b; }
.shell.light .adm-opt.active .adm-opt-title { color: #2563eb; }
.shell.light .adm-opt-desc  { color: #94a3b8; }

/* Section label */
.md-section-label {
    font-size: 10.5px; font-weight: 700; text-transform: uppercase; letter-spacing: .06em;
    color: #334155; padding-bottom: 4px; border-bottom: 1px solid rgba(255,255,255,.05);
}

/* Chip picker grid */
.md-chip-grid { display: flex; flex-wrap: wrap; gap: 6px; }
.md-chip {
    padding: 6px 14px; border-radius: 22px; font-size: 11.5px; font-weight: 600;
    background: rgba(255,255,255,.04); border: 1.5px solid rgba(255,255,255,.09);
    color: #64748b; cursor: pointer; transition: all .15s; font-family: inherit;
}
.md-chip:hover { border-color: rgba(59,130,246,.4); color: #60a5fa; background: rgba(59,130,246,.07); }
.md-chip.active { background: rgba(59,130,246,.16); border-color: rgba(59,130,246,.5); color: #93c5fd; box-shadow: 0 0 12px rgba(59,130,246,.15); }
.md-chip.danger { color: #f87171; border-color: rgba(239,68,68,.2); }
.md-chip.danger.active { background: rgba(239,68,68,.16); border-color: rgba(239,68,68,.5); color: #fca5a5; box-shadow: 0 0 12px rgba(239,68,68,.15); }
.md-chip.success { color: #34d399; border-color: rgba(16,185,129,.2); }
.md-chip.success.active { background: rgba(16,185,129,.14); border-color: rgba(16,185,129,.5); box-shadow: 0 0 12px rgba(16,185,129,.12); }

.md-empty-note { font-size: 11px; color: #334155; font-style: italic; }

/* Progress list */
.md-prog-list {
    display: flex; flex-direction: column; gap: 4px;
    max-height: 220px; overflow-y: auto; border-radius: 10px;
}
.md-prog-list::-webkit-scrollbar { width: 3px; }
.md-prog-list::-webkit-scrollbar-thumb { background: rgba(255,255,255,.07); border-radius: 3px; }
.md-prog-row {
    display: flex; align-items: center; justify-content: space-between;
    padding: 8px 12px; border-radius: 9px;
    background: rgba(255,255,255,.025); border: 1px solid rgba(255,255,255,.05);
    transition: background .12s;
}
.md-prog-row:hover { background: rgba(255,255,255,.04); }
.md-prog-imei { font-family: 'DM Mono', monospace; font-size: 11px; color: #94a3b8; }
.md-prog-status {
    display: flex; align-items: center; gap: 5px;
    font-size: 10.5px; font-weight: 600; color: #475569;
}
.md-prog-status.ok   { color: #10b981; }
.md-prog-status.fail { color: #ef4444; }
.md-prog-dot  { width: 6px; height: 6px; border-radius: 50%; background: rgba(255,255,255,.12); }
.md-micro-spin {
    width: 10px; height: 10px; border: 1.5px solid rgba(255,255,255,.12);
    border-top-color: #60a5fa; border-radius: 50%; animation: spin .7s linear infinite;
}

/* Done banner */
.md-done-banner {
    display: flex; align-items: center; gap: 8px;
    padding: 12px 16px; border-radius: 10px;
    background: rgba(16,185,129,.09); border: 1px solid rgba(16,185,129,.25);
    color: #34d399; font-size: 12px; font-weight: 600;
}

/* Footer */
.md-footer {
    display: flex; align-items: center; justify-content: flex-end; gap: 10px;
    padding: 16px 24px 18px; border-top: 1px solid rgba(255,255,255,.06); flex-shrink: 0;
}

/* Buttons */
.md-btn {
    display: inline-flex; align-items: center; gap: 7px;
    padding: 9px 20px; border-radius: 10px; font-size: 13px; font-weight: 600;
    font-family: 'DM Sans', sans-serif; cursor: pointer; transition: all .18s;
    border: 1.5px solid transparent; white-space: nowrap;
}
.md-btn--primary {
    background: linear-gradient(135deg, #3b82f6, #2563eb); color: #fff;
    box-shadow: 0 4px 14px rgba(59,130,246,.35);
}
.md-btn--primary:hover:not(:disabled) { background: linear-gradient(135deg,#60a5fa,#3b82f6); box-shadow: 0 6px 20px rgba(59,130,246,.5); transform: translateY(-1px); }
.md-btn--primary:disabled { opacity: .45; cursor: not-allowed; transform: none; box-shadow: none; }
.md-btn--ghost {
    background: rgba(255,255,255,.05); border-color: rgba(255,255,255,.1); color: #94a3b8;
}
.md-btn--ghost:hover { background: rgba(255,255,255,.09); color: #f1f5f9; border-color: rgba(255,255,255,.18); }
.md-btn--outline {
    background: transparent; border-color: rgba(59,130,246,.35); color: #60a5fa;
}
.md-btn--outline:hover { background: rgba(59,130,246,.09); border-color: rgba(59,130,246,.6); }

/* Keep legacy classes so old Policy modal still renders */
.add-dev-input {
    padding: 9px 12px; border: 1.5px solid rgba(255,255,255,.15); border-radius: 8px;
    font-size: 13px; font-family: 'DM Sans', sans-serif; color: #f8fafc;
    background: rgba(255,255,255,.07); outline: none; transition: border-color .2s, background .2s;
    width: 100%;
    color-scheme: dark;   /* tells browser to render <option> elements in dark mode */
}
.add-dev-input:focus { border-color: #3b82f6; background: rgba(59,130,246,.05); box-shadow: 0 0 0 3px rgba(59,130,246,.12); }
.add-dev-input option {
    background: #1e293b;
    color: #f1f5f9;
}
/* Light mode: restore native select appearance */
.shell.light .add-dev-input {
    background: #fff; border-color: #e2e8f0; color: #0f172a;
    color-scheme: light;
}
.shell.light .add-dev-input option { background: #fff; color: #0f172a; }
.add-dev-cancel {
    flex: 1; padding: 10px; border: 1px solid rgba(255,255,255,.1); border-radius: 8px;
    background: rgba(255,255,255,.05); font-size: 13px; font-weight: 500;
    color: #94a3b8; cursor: pointer; font-family: 'DM Sans', sans-serif; transition: all .15s;
}
.add-dev-cancel:hover { background: rgba(255,255,255,.08); color: #f8fafc; }
.add-dev-submit {
    flex: 2; padding: 10px; border: none; border-radius: 8px;
    background: #3b82f6; font-size: 13px; font-weight: 600;
    color: #fff; cursor: pointer; font-family: 'DM Sans', sans-serif;
    transition: all .15s; display: flex; align-items: center; justify-content: center; gap: 8px;
}
.add-dev-submit:hover:not(:disabled) { background: #2563eb; box-shadow: 0 4px 16px rgba(59,130,246,.4); }
.add-dev-submit:disabled { opacity: .55; cursor: not-allowed; }
.req { color: #ef4444; }

/* Assign Vehicle inline controls */
.assign-btn {
    display: inline-flex; align-items: center; gap: 4px;
    padding: 4px 9px; border-radius: 6px; border: 1px dashed rgba(59,130,246,.4);
    background: rgba(59,130,246,.08); color: #93c5fd; font-size: 11px; font-weight: 500;
    cursor: pointer; font-family: 'DM Sans', sans-serif; transition: all .15s;
}
.assign-btn:hover { background: rgba(59,130,246,.15); border-color: rgba(59,130,246,.6); }
.assign-row { display: flex; align-items: center; gap: 5px; }
.assign-select {
    padding: 4px 8px; border: 1.5px solid rgba(59,130,246,.4); border-radius: 6px;
    font-size: 12px; font-family: 'DM Sans', sans-serif; color: #f8fafc;
    background: #0d1425; outline: none; max-width: 200px;
}
.assign-select option { background: #0d1425; color: #f8fafc; }
.assign-save {
    padding: 4px 10px; border: none; border-radius: 6px;
    background: #3b82f6; color: #fff; font-size: 11px; font-weight: 600;
    cursor: pointer; font-family: 'DM Sans', sans-serif;
}
.assign-save:hover { background: #2563eb; }
.assign-save:disabled { background: #94a3b8; cursor: not-allowed; }
.assign-cancel {
    padding: 4px 7px; border: 1px solid rgba(255,255,255,.1); border-radius: 6px;
    background: rgba(255,255,255,.05); color: #94a3b8; font-size: 11px;
    cursor: pointer; font-family: 'DM Sans', sans-serif;
}
.assign-cancel:hover { background: rgba(255,255,255,.08); }

/* Light mode — same low-contrast-pastel-text problem as the badges above */
.shell.light .assign-btn {
    border-color: rgba(220,38,38,.35); background: rgba(220,38,38,.06); color: #b91c1c;
}
.shell.light .assign-btn:hover { background: rgba(220,38,38,.12); border-color: rgba(220,38,38,.6); }
.shell.light .assign-select {
    border-color: rgba(220,38,38,.35); color: #1e293b; background: #fff;
}
.shell.light .assign-select option { background: #fff; color: #1e293b; }
.shell.light .assign-cancel {
    border-color: #e2e8f0; background: #f8fafc; color: #64748b;
}
.shell.light .assign-cancel:hover { background: #f1f5f9; }


/* Policy Modal */
.policy-modal {
    background: #0d1425; border: 1px solid rgba(255,255,255,.08);
    border-radius: 16px; width: 480px; max-width: calc(100vw - 32px);
    box-shadow: 0 24px 64px rgba(0,0,0,.7);
    animation: modal-in .18s cubic-bezier(.34,1.56,.64,1);
    overflow: hidden;
}

/* ══════════════════════════════════════════════════════════
   ENTERPRISE CHAT PANEL
   ══════════════════════════════════════════════════════════ */
.shell.chat-open { grid-template-columns: 280px 1fr 420px; }

.chat-panel {
    background: #0f1322;
    border-left: 1px solid rgba(255,255,255,.07);
    display: flex; flex-direction: column;
    overflow: hidden; min-height: 0;
    grid-column: 3; grid-row: 1;
}

/* Slide-in transition */
.chat-slide-enter-active { transition: opacity .22s ease, transform .25s ease; }
.chat-slide-leave-active  { transition: opacity .18s ease, transform .2s ease; }
.chat-slide-enter-from, .chat-slide-leave-to { opacity: 0; transform: translateX(40px); }

/* FAB */
.chat-fab {
    position: fixed; bottom: 28px; right: 28px; z-index: 200;
    width: 54px; height: 54px; border-radius: 50%;
    background: linear-gradient(135deg,#1A56DB,#6366f1); border: none; color: #fff; cursor: pointer;
    display: flex; align-items: center; justify-content: center;
    box-shadow: 0 4px 24px rgba(26,86,219,.45), 0 2px 8px rgba(0,0,0,.2);
    transition: transform .2s ease, box-shadow .2s;
}
.chat-fab:hover { transform: scale(1.1); box-shadow: 0 6px 32px rgba(26,86,219,.6); }

/* ── Header ─────────────────────────────────────────────── */
.cp-header {
    display: flex; align-items: center; justify-content: space-between;
    padding: 12px 16px; background: #060c1a;
    border-bottom: 1px solid rgba(255,255,255,.06); flex-shrink: 0;
}
.cp-hd-left  { display: flex; align-items: center; gap: 10px; }
.cp-hd-right { display: flex; gap: 4px; }
.cp-av-ai {
    width: 32px; height: 32px; border-radius: 50%;
    background: linear-gradient(135deg,#1A56DB,#6366f1);
    display: flex; align-items: center; justify-content: center;
    color: #fff; flex-shrink: 0; position: relative;
}
.cp-title    { font-size: 13.5px; font-weight: 700; color: #fff; }
.cp-subtitle { font-size: 10.5px; color: rgba(255,255,255,.38); margin-top: 1px; }
.cp-icon-btn {
    width: 28px; height: 28px; border-radius: 7px;
    border: 1px solid rgba(255,255,255,.1); background: transparent;
    color: rgba(255,255,255,.4); display: flex; align-items: center;
    justify-content: center; cursor: pointer; transition: all .15s;
}
.cp-icon-btn:hover { background: rgba(255,255,255,.1); color: #fff; }

/* ── Quick chips ─────────────────────────────────────────── */
.cp-chips {
    display: flex; flex-wrap: nowrap; gap: 6px;
    padding: 8px 14px; overflow-x: auto; scrollbar-width: none;
    border-bottom: 1px solid rgba(255,255,255,.06); flex-shrink: 0;
    background: rgba(255,255,255,.02);
}
.cp-chips::-webkit-scrollbar { display: none; }
.cp-chip {
    padding: 4px 10px; border-radius: 20px;
    border: 1px solid rgba(255,255,255,.12); background: rgba(255,255,255,.05);
    font-size: 11px; color: rgba(255,255,255,.6); cursor: pointer; white-space: nowrap;
    transition: all .15s; font-family: inherit;
}
.cp-chip:hover { background: rgba(26,86,219,.25); border-color: rgba(26,86,219,.5); color: #93c5fd; }

/* ── Message list ────────────────────────────────────────── */
.cp-msgs {
    flex: 1; min-height: 0; overflow-y: auto; padding: 12px 14px 6px;
    display: flex; flex-direction: column; gap: 10px;
    scrollbar-width: thin; scrollbar-color: rgba(255,255,255,.1) transparent;
}
.cp-msgs::-webkit-scrollbar { width: 4px; }
.cp-msgs::-webkit-scrollbar-thumb { background: rgba(255,255,255,.1); border-radius: 2px; }
.cp-msgs-date { text-align: center; font-size: 10px; color: rgba(255,255,255,.25); margin-bottom: 4px; }

/* Message row */
.cp-msg-row { display: flex; align-items: flex-end; gap: 7px; max-width: 100%; }
.cp-msg-row--user  { flex-direction: row-reverse; }
.cp-msg-row--bot   { flex-direction: row; }

/* Bot avatar with persona states */
.cp-bot-av {
    width: 28px; height: 28px; border-radius: 50%; flex-shrink: 0;
    background: linear-gradient(135deg,#1A56DB,#6366f1);
    display: flex; align-items: center; justify-content: center;
    color: #fff; position: relative; align-self: flex-end;
    transition: box-shadow .3s;
}
.cp-bot-av-ring {
    position: absolute; inset: -3px; border-radius: 50%;
    border: 2px solid transparent; pointer-events: none;
}

/* Idle */
.cp-bot-av--idle { box-shadow: 0 0 0 0 transparent; }

/* Thinking — pulsing scan animation */
.cp-bot-av--thinking { animation: botThink 1.4s ease-in-out infinite; }
.cp-bot-av--thinking .cp-bot-av-ring {
    border-color: #f59e0b;
    animation: botRingSpin 1.4s linear infinite;
}
@keyframes botThink { 0%,100%{box-shadow:0 0 6px 0 rgba(245,158,11,.3)} 50%{box-shadow:0 0 16px 4px rgba(245,158,11,.6)} }
@keyframes botRingSpin {
    0%   { border-color: #f59e0b transparent transparent transparent; transform: rotate(0deg); }
    100% { border-color: #f59e0b transparent transparent transparent; transform: rotate(360deg); }
}

/* Success — green flash */
.cp-bot-av--success { animation: botSuccess .6s ease forwards; }
.cp-bot-av--success .cp-bot-av-ring { border-color: #34d399; animation: botRingFade .6s ease forwards; }
@keyframes botSuccess { 0%{box-shadow:0 0 0 0 rgba(52,211,153,.8)} 60%{box-shadow:0 0 20px 6px rgba(52,211,153,.4)} 100%{box-shadow:0 0 4px 1px rgba(52,211,153,.1)} }
@keyframes botRingFade { 0%{opacity:1;transform:scale(1)} 100%{opacity:0;transform:scale(1.6)} }

/* Alert — red pulse */
.cp-bot-av--alert { animation: botAlert 0.8s ease-in-out 3; }
.cp-bot-av--alert .cp-bot-av-ring { border-color: #f87171; animation: botRingAlert .8s ease 3; }
@keyframes botAlert { 0%,100%{box-shadow:0 0 4px rgba(248,113,113,.2)} 50%{box-shadow:0 0 18px 6px rgba(248,113,113,.7)} }
@keyframes botRingAlert { 0%,100%{opacity:0.6;transform:scale(1)} 50%{opacity:1;transform:scale(1.15)} }

/* Executing — lightning animation */
.cp-bot-av--executing { animation: botExec .5s steps(2) infinite; }
@keyframes botExec { 0%{filter:brightness(1)} 50%{filter:brightness(1.6) hue-rotate(20deg)} 100%{filter:brightness(1)} }

/* Bubble */
.cp-bubble { max-width: 86%; display: flex; flex-direction: column; gap: 6px; }
.cp-bubble--user {
    background: rgba(30, 58, 138, 0.28);
    border: 1px solid rgba(99, 102, 241, 0.28);
    color: #dce6f5;
    padding: 10px 14px;
    border-radius: 14px 14px 4px 14px;
    font-size: 13px; line-height: 1.55;
}
.cp-bubble--bot { background: transparent; }

/* Text */
.cp-text {
    background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.07);
    border-radius: 4px 14px 14px 14px; padding: 9px 13px;
    font-size: 12.5px; color: rgba(255,255,255,.88); line-height: 1.55;
}
.cp-text strong { color: #fff; }
.cp-text code.cp-inline-code {
    background: rgba(255,255,255,.1); border-radius: 4px;
    padding: 1px 5px; font-family: monospace; font-size: 11px; color: #93c5fd;
}
.cp-li { padding-left: 12px; position: relative; }
.cp-li::before { content: '•'; position: absolute; left: 0; color: #3b82f6; }

.cp-msg-time { font-size: 9.5px; color: rgba(255,255,255,.2); flex-shrink: 0; margin-bottom: 2px; }
.cp-msg-row--user .cp-msg-time { text-align: right; }

/* Message enter animation */
.cp-msg-anim-enter-active { transition: opacity .2s ease, transform .22s ease; }
.cp-msg-anim-leave-active  { transition: none; }
.cp-msg-anim-enter-from    { opacity: 0; transform: translateY(10px); }

/* ── Typing indicator ──────────────────────────────────── */
.cp-typing-dots {
    background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.07);
    border-radius: 4px 14px 14px 14px; padding: 10px 16px;
    display: flex; gap: 5px; align-items: center;
}
.cp-typing-dots span {
    width: 6px; height: 6px; border-radius: 50%; background: rgba(255,255,255,.4);
    animation: typingBounce 1.2s ease-in-out infinite;
}
.cp-typing-dots span:nth-child(2) { animation-delay: .18s; }
.cp-typing-dots span:nth-child(3) { animation-delay: .36s; }
@keyframes typingBounce { 0%,80%,100%{transform:scale(.8);opacity:.5} 40%{transform:scale(1.2);opacity:1} }
.cp-typing-fade-enter-active { transition: opacity .2s; }
.cp-typing-fade-leave-active { transition: opacity .15s; }
.cp-typing-fade-enter-from,.cp-typing-fade-leave-to { opacity: 0; }

/* ── Rich cards shared ──────────────────────────────────── */
.cp-card {
    background: rgba(255,255,255,.05); border: 1px solid rgba(255,255,255,.1);
    border-radius: 10px; padding: 12px; font-size: 12px; overflow: hidden;
}

/* Device card */
.cp-dc-head { display: flex; align-items: center; gap: 7px; margin-bottom: 9px; }
.cp-dc-dot { width: 7px; height: 7px; border-radius: 50%; flex-shrink: 0; }
.cp-dc-dot.online  { background:#34d399; box-shadow:0 0 6px #34d399; }
.cp-dc-dot.offline { background:#6b7280; }
.cp-dc-dot.warning { background:#f59e0b; }
.cp-dc-dot.faulty  { background:#f87171; }
.cp-dc-imei { font-family: monospace; font-size: 12px; color: #fff; font-weight: 600; flex: 1; }
.cp-dc-badge { font-size: 10px; background: rgba(59,130,246,.2); border: 1px solid rgba(59,130,246,.3); color: #93c5fd; padding: 2px 7px; border-radius: 20px; }
.cp-dc-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; margin-bottom: 10px; }
.cp-dc-f { display: flex; flex-direction: column; }
.cp-dc-k { font-size: 9.5px; color: rgba(255,255,255,.35); text-transform: uppercase; letter-spacing: .06em; }
.cp-dc-v { font-size: 12px; color: rgba(255,255,255,.8); font-weight: 500; }
.cp-dc-v.online  { color: #34d399; } .cp-dc-v.offline { color: #9ca3af; } .cp-dc-v.warning { color: #f59e0b; } .cp-dc-v.faulty  { color: #f87171; }
.cp-dc-acts { display: flex; gap: 6px; }
.cp-dc-btn { flex: 1; padding: 5px; border-radius: 6px; border: 1px solid rgba(255,255,255,.15); background: rgba(255,255,255,.05); color: rgba(255,255,255,.65); font-size: 11px; cursor: pointer; transition: all .15s; font-family: inherit; }
.cp-dc-btn:hover { background: rgba(59,130,246,.2); border-color: rgba(59,130,246,.4); color: #93c5fd; }
.cp-dc-btn--cmd { border-color: rgba(16,185,129,.25); color: #6ee7b7; }
.cp-dc-btn--cmd:hover { background: rgba(16,185,129,.15); border-color: rgba(16,185,129,.4); }
.cp-dc-btn--diag { border-color: rgba(139,92,246,.25); color: #c4b5fd; }
.cp-dc-btn--diag:hover { background: rgba(139,92,246,.15); border-color: rgba(139,92,246,.4); }

/* Command result card */
.cp-cr-head { display: flex; align-items: center; gap: 8px; margin-bottom: 7px; }
.cp-cr-icon { width: 24px; height: 24px; border-radius: 50%; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.cp-cr--ok   .cp-cr-icon { background: rgba(52,211,153,.15); }
.cp-cr--pending .cp-cr-icon { background: rgba(245,158,11,.15); }
.cp-cr-cmd  { font-size: 12.5px; font-weight: 600; color: #fff; font-family: monospace; }
.cp-cr-imei { font-size: 10.5px; color: rgba(255,255,255,.4); margin-top: 1px; }
.cp-cr-status { font-size: 10px; padding: 2px 7px; border-radius: 20px; margin-left: auto; flex-shrink: 0; }
.cp-cr--ok .cp-cr-status { background: rgba(52,211,153,.15); color: #34d399; }
.cp-cr--pending .cp-cr-status { background: rgba(245,158,11,.15); color: #f59e0b; }
.cp-cr-resp { font-size: 11.5px; color: rgba(255,255,255,.7); background: rgba(0,0,0,.25); border-radius: 6px; padding: 8px 10px; font-family: monospace; white-space: pre-wrap; word-break: break-all; line-height: 1.5; margin-top: 4px; }
.cp-cr-note { font-size: 10.5px; color: rgba(245,158,11,.7); margin-top: 5px; }

/* Radar rings on command dispatch */
.cp-radar-wrap { position: absolute; inset: 0; pointer-events: none; display: flex; align-items: center; justify-content: center; overflow: hidden; border-radius: 10px; }
.cp-radar-ring {
    position: absolute; width: 40px; height: 40px; border-radius: 50%;
    border: 2px solid #3b82f6; opacity: 0;
    animation: radarPulse 1.2s ease-out forwards;
}
@keyframes radarPulse { 0%{transform:scale(.5);opacity:.8} 100%{transform:scale(3.5);opacity:0} }

/* Action buttons */
.cp-act-btns { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 4px; }
.cp-act-btn {
    padding: 6px 13px; border-radius: 8px; font-size: 11.5px; cursor: pointer;
    border: 1px solid rgba(255,255,255,.15); background: rgba(255,255,255,.06);
    color: rgba(255,255,255,.75); font-family: inherit; transition: all .15s;
}
.cp-act-btn:hover { background: rgba(255,255,255,.12); color: #fff; }
.cp-act-btn--primary { background: rgba(26,86,219,.3); border-color: rgba(26,86,219,.5); color: #93c5fd; }
.cp-act-btn--primary:hover { background: rgba(26,86,219,.5); }
.cp-act-btn--danger { background: rgba(239,68,68,.15); border-color: rgba(239,68,68,.35); color: #fca5a5; }
.cp-act-btn--danger:hover { background: rgba(239,68,68,.3); }

/* Progress / orchestration card */
.cp-prog-title { font-size: 12px; font-weight: 600; color: #fff; margin-bottom: 8px; }
.cp-prog-track { height: 4px; background: rgba(255,255,255,.1); border-radius: 2px; margin-bottom: 6px; overflow: hidden; }
.cp-prog-fill  { height: 100%; background: linear-gradient(90deg,#1A56DB,#34d399); border-radius: 2px; transition: width .4s ease; }
.cp-prog-stats { font-size: 11px; color: rgba(255,255,255,.5); margin-bottom: 8px; }
.cp-prog-items { display: flex; flex-direction: column; gap: 5px; max-height: 140px; overflow-y: auto; }
.cp-prog-item  { display: flex; align-items: center; gap: 7px; font-size: 11px; }
.cp-prog-dot { width: 6px; height: 6px; border-radius: 50%; flex-shrink: 0; }
.cp-prog-dot.ok      { background: #34d399; }
.cp-prog-dot.fail    { background: #f87171; }
.cp-prog-dot.pending { background: rgba(255,255,255,.25); animation: typingBounce 1.2s infinite; }
.cp-prog-imei { font-family: monospace; color: rgba(255,255,255,.7); flex: 1; }
.cp-prog-msg  { color: rgba(255,255,255,.4); font-size: 10.5px; }

/* Chart card */
.cp-chart-title  { font-size: 11.5px; font-weight: 600; color: rgba(255,255,255,.8); margin-bottom: 6px; }
.cp-sparkline    { display: block; border-radius: 4px; overflow: hidden; }
.cp-chart-lbl    { display: flex; font-size: 9.5px; color: rgba(255,255,255,.3); margin-top: 4px; }

/* Wizard */
.cp-wiz-opts  { display: flex; flex-direction: column; gap: 6px; margin-top: 8px; }
.cp-wiz-btn {
    text-align: left; padding: 8px 12px; border-radius: 8px; cursor: pointer;
    border: 1px solid rgba(255,255,255,.15); background: rgba(255,255,255,.05);
    color: rgba(255,255,255,.8); font-size: 12px; font-family: inherit; transition: all .15s;
}
.cp-wiz-btn:hover { background: rgba(59,130,246,.2); border-color: rgba(59,130,246,.4); color: #93c5fd; }
.cp-wiz-chosen { font-size: 11px; color: #34d399; padding: 4px 0; }

/* Alert card */
.cp-alert-card { display: flex; align-items: flex-start; gap: 10px; padding: 10px 12px; border-radius: 10px; border: 1px solid; }
.cp-alert-card--error   { background: rgba(239,68,68,.1);  border-color: rgba(239,68,68,.3);  color: #fca5a5; }
.cp-alert-card--warn    { background: rgba(245,158,11,.1); border-color: rgba(245,158,11,.3); color: #fcd34d; }
.cp-alert-card--success { background: rgba(52,211,153,.08); border-color: rgba(52,211,153,.25); color: #6ee7b7; }
.cp-alert-icon { flex-shrink: 0; margin-top: 1px; }
.cp-alert-title { font-size: 12.5px; font-weight: 600; margin-bottom: 2px; }
.cp-alert-sub   { font-size: 11px; opacity: .75; }

/* ── Input row ───────────────────────────────────────────── */
.cp-input-row {
    padding: 10px 12px 12px; background: #060c1a;
    border-top: 1px solid rgba(255,255,255,.07); flex-shrink: 0;
}
.cp-input-wrap {
    display: flex; align-items: flex-end; gap: 6px;
    background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.12);
    border-radius: 12px; padding: 6px 8px;
    transition: border-color .15s;
}
.cp-input-wrap:focus-within { border-color: rgba(59,130,246,.5); }
.cp-toolbar-btn {
    width: 28px; height: 28px; border-radius: 8px; border: none;
    background: transparent; color: rgba(255,255,255,.4); cursor: pointer;
    display: flex; align-items: center; justify-content: center;
    transition: color .15s, background .15s; flex-shrink: 0; padding: 0;
}
.cp-toolbar-btn:hover { color: rgba(255,255,255,.8); background: rgba(255,255,255,.08); }
.cp-mic-active { color: #f87171 !important; animation: mic-pulse 1s ease-in-out infinite; }
@keyframes mic-pulse { 0%,100%{opacity:1} 50%{opacity:.5} }
.cp-textarea {
    flex: 1; background: transparent; border: none; outline: none; resize: none;
    color: rgba(255,255,255,.9); font-size: 13px; line-height: 1.5;
    font-family: inherit; min-height: 24px; max-height: 120px;
    scrollbar-width: thin; scrollbar-color: rgba(255,255,255,.1) transparent;
}
.cp-textarea::placeholder { color: rgba(255,255,255,.25); }
.cp-send-btn {
    width: 30px; height: 30px; border-radius: 9px; border: none; flex-shrink: 0;
    background: linear-gradient(135deg,#1A56DB,#6366f1); color: #fff;
    display: flex; align-items: center; justify-content: center; cursor: pointer;
    transition: opacity .15s, transform .15s;
}
.cp-send-btn:disabled { opacity: .35; cursor: not-allowed; }
.cp-send-btn:not(:disabled):hover { transform: scale(1.08); }

/* ── Light mode overrides ────────────────────────────────── */
.shell.light .chat-panel { background: #f8fafc; border-left-color: #e2e8f0; }
.shell.light .cp-header  { background: #fff; border-bottom-color: #e2e8f0; }
.shell.light .cp-title   { color: #0f172a; }
.shell.light .cp-subtitle{ color: #94a3b8; }
.shell.light .cp-icon-btn { border-color: #e2e8f0; color: #64748b; }
.shell.light .cp-icon-btn:hover { background: #f1f5f9; color: #0f172a; }
.shell.light .cp-chips   { background: #f1f5f9; border-bottom-color: #e2e8f0; }
.shell.light .cp-chip    { background: #fff; border-color: #e2e8f0; color: #475569; }
.shell.light .cp-chip:hover { background: #eff6ff; border-color: #93c5fd; color: #2563eb; }
.shell.light .cp-msgs    { scrollbar-color: #e2e8f0 transparent; }
.shell.light .cp-msgs-date { color: #94a3b8; }
.shell.light .cp-msg-time  { color: #94a3b8; }
.shell.light .cp-bot-av  { background: linear-gradient(135deg,#1A56DB,#6366f1); }
.shell.light .cp-bubble--user { background: rgba(37,99,235,.1); border-color: rgba(37,99,235,.25); color: #1e3a8a; }
.shell.light .cp-text    { background: #fff; border-color: #e2e8f0; color: #1e293b; }
.shell.light .cp-text strong { color: #0f172a; }
.shell.light .cp-text code.cp-inline-code { background: #eff6ff; color: #2563eb; }
.shell.light .cp-card    { background: #fff; border-color: #e2e8f0; }
.shell.light .cp-dc-imei { color: #0f172a; }
.shell.light .cp-dc-k    { color: #94a3b8; }
.shell.light .cp-dc-v    { color: #334155; }
.shell.light .cp-dc-btn  { background: #f8fafc; border-color: #e2e8f0; color: #475569; }
.shell.light .cp-cr-cmd  { color: #0f172a; }
.shell.light .cp-cr-imei { color: #94a3b8; }
.shell.light .cp-cr-resp { background: #f8fafc; color: #334155; }
.shell.light .cp-prog-title { color: #0f172a; }
.shell.light .cp-prog-imei  { color: #334155; }
.shell.light .cp-chart-title { color: #334155; }
.shell.light .cp-wiz-btn  { background: #f8fafc; border-color: #e2e8f0; color: #334155; }
.shell.light .cp-wiz-btn:hover { background: #eff6ff; border-color: #93c5fd; color: #2563eb; }
.shell.light .cp-act-btn  { background: #f8fafc; border-color: #e2e8f0; color: #334155; }
.shell.light .cp-act-btn:hover { background: #f1f5f9; color: #0f172a; }
.shell.light .cp-alert-card--error   { background: #fef2f2; border-color: #fca5a5; color: #dc2626; }
.shell.light .cp-alert-card--warn    { background: #fffbeb; border-color: #fcd34d; color: #d97706; }
.shell.light .cp-alert-card--success { background: #ecfdf5; border-color: #6ee7b7; color: #059669; }
.shell.light .cp-typing-dots span    { background: #cbd5e1; }
.shell.light .cp-input-row  { background: #fff; border-top-color: #e2e8f0; }
.shell.light .cp-input-wrap { background: #f8fafc; border-color: #e2e8f0; }
.shell.light .cp-input-wrap:focus-within { border-color: #93c5fd; }
.shell.light .cp-toolbar-btn { color: #94a3b8; }
.shell.light .cp-toolbar-btn:hover { background: #f1f5f9; color: #475569; }
.shell.light .cp-textarea   { color: #0f172a; }
.shell.light .cp-textarea::placeholder { color: #cbd5e1; }

/* ── KPI strip glows ─────────────────────────────────────── */
.mini-metric { position: relative; overflow: hidden; }
.mini-metric::before {
    content: ''; position: absolute; top: 0; left: 0; right: 0; height: 2px; border-radius: 2px 2px 0 0;
}
.mini-metric.green::before { background: var(--green); box-shadow: 0 0 8px var(--glow-green); }
.mini-metric.amber::before { background: var(--amber); box-shadow: 0 0 8px var(--glow-amber); }
.mini-metric.red::before   { background: var(--red);   box-shadow: 0 0 8px var(--glow-red); }
.mini-metric.green .mini-metric-val { text-shadow: 0 0 12px var(--glow-green); }
.mini-metric.amber .mini-metric-val { text-shadow: 0 0 12px var(--glow-amber); }
.mini-metric.red   .mini-metric-val { text-shadow: 0 0 12px var(--glow-red); }
.mini-metric:hover { transform: translateY(-1px); transition: transform .15s; }

/* ── Hero KPI Banner ─────────────────────────────────────── */
.hero-banner {
    flex-shrink: 0; padding: 18px 20px 16px;
    display: flex; gap: 14px;
    max-height: 200px; overflow: hidden;
    transition: max-height .35s ease, padding .35s ease, opacity .25s ease;
    opacity: 1;
}
.hero-banner.collapsed {
    max-height: 0;
    padding-top: 0;
    padding-bottom: 0;
    opacity: 0;
    pointer-events: none;
}
.hero-card {
    flex: 1; min-width: 0;
    border-radius: 14px; padding: 18px 20px;
    border: 1px solid var(--border);
    display: flex; flex-direction: column; gap: 4px;
    cursor: default;
    box-shadow: 0 1px 2px rgba(0,0,0,.2), inset 0 1px 0 rgba(255,255,255,.02);
    transition: transform .22s ease, box-shadow .22s ease, border-color .22s ease;
}
.hero-card:not(.hs-card):hover { transform: translateY(-3px); box-shadow: 0 10px 24px rgba(0,0,0,.28); }
.hero-card.total   { background: linear-gradient(160deg, rgba(194,14,26,.11),  rgba(194,14,26,.02) 65%);  border-color: rgba(194,14,26,.25); }
.hero-card.online  { background: linear-gradient(160deg, rgba(16,185,129,.11), rgba(16,185,129,.02) 65%); border-color: rgba(16,185,129,.25); }
.hero-card.warning { background: linear-gradient(160deg, rgba(245,158,11,.11), rgba(245,158,11,.02) 65%); border-color: rgba(245,158,11,.25); }
.hero-card.offline { background: linear-gradient(160deg, rgba(148,163,184,.08), rgba(148,163,184,.01) 65%); border-color: rgba(148,163,184,.2); }
.hero-card.faulty  { background: linear-gradient(160deg, rgba(239,68,68,.11),  rgba(239,68,68,.02) 65%);  border-color: rgba(239,68,68,.25); }
.hero-card.hs-card { background: linear-gradient(160deg, rgba(255,255,255,.05), rgba(255,255,255,.01) 65%); }

.hero-card-icon {
    width: 36px; height: 36px; border-radius: 10px;
    display: flex; align-items: center; justify-content: center; margin-bottom: 6px;
    box-shadow: inset 0 1px 0 rgba(255,255,255,.08);
}
.hero-card-icon svg { width: 16px; height: 16px; }
.hero-card.total   .hero-card-icon { background: linear-gradient(145deg, rgba(194,14,26,.28), rgba(194,14,26,.12)); color: var(--blue); }
.hero-card.online  .hero-card-icon { background: linear-gradient(145deg, rgba(16,185,129,.28), rgba(16,185,129,.12)); color: var(--green); }
.hero-card.warning .hero-card-icon { background: linear-gradient(145deg, rgba(245,158,11,.28), rgba(245,158,11,.12)); color: var(--amber); }
.hero-card.offline .hero-card-icon { background: linear-gradient(145deg, rgba(148,163,184,.22), rgba(148,163,184,.1)); color: var(--text-3); }
.hero-card.faulty  .hero-card-icon { background: linear-gradient(145deg, rgba(239,68,68,.28), rgba(239,68,68,.12)); color: var(--red); }

.hero-val {
    font-size: 30px; font-weight: 800; line-height: 1; letter-spacing: -.6px;
}
.hero-card.total   .hero-val { color: var(--blue); }
.hero-card.online  .hero-val { color: var(--green); }
.hero-card.warning .hero-val { color: var(--amber); }
.hero-card.offline .hero-val { color: var(--text-3); }
.hero-card.faulty  .hero-val { color: var(--red); }

.hero-lbl {
    font-size: 11.5px; font-weight: 700; color: var(--text-3);
    text-transform: uppercase; letter-spacing: .07em;
}
.hero-trend {
    font-size: 12px; color: var(--text-3); margin-top: 2px;
    display: flex; align-items: center; gap: 3px;
}
.hero-trend.up   { color: var(--green); }
.hero-trend.down { color: var(--red); }
.hero-trend svg  { width: 10px; height: 10px; }


/* ── Device filter rail ──────────────────────────────────── */
.rail-search-wrap {
    display: flex; align-items: center; gap: 7px;
    background: rgba(255,255,255,.05); border: 1px solid var(--border);
    border-radius: 8px; padding: 7px 10px; transition: border-color .15s;
}
.rail-search-wrap:focus-within { border-color: rgba(59,130,246,.4); }
.rail-search-wrap svg { color: var(--text-4); flex-shrink: 0; }
.rail-search {
    background: none; border: none; outline: none; flex: 1;
    font-size: 13px; color: var(--text-1); font-family: 'DM Sans', sans-serif;
    min-width: 0;
}
.rail-search::placeholder { color: var(--text-3); }
.rail-search-clear {
    background: none; border: none; color: var(--text-4); cursor: pointer;
    font-size: 12px; line-height: 1; padding: 0;
}
.rail-search-clear:hover { color: var(--text-2); }

.type-chip-wrap { display: flex; flex-wrap: wrap; gap: 6px; padding: 0 16px; }
.type-chip {
    display: inline-flex; align-items: center; gap: 5px;
    padding: 5px 12px; border-radius: 999px;
    border: 1px solid var(--border); background: rgba(255,255,255,.04);
    color: var(--text-2); font-size: 12.5px; font-weight: 500;
    cursor: pointer; font-family: 'DM Sans', sans-serif;
    transition: all .2s; white-space: nowrap;
}
.type-chip:hover { background: rgba(255,255,255,.08); color: var(--text-1); }
.type-chip.active { background: rgba(59,130,246,.12); border-color: var(--blue); color: #60a5fa; }
.type-chip-count {
    display: inline-flex; align-items: center; justify-content: center;
    min-width: 16px; height: 16px; padding: 0 4px;
    border-radius: 999px; font-size: 10px; font-weight: 700;
    background: rgba(255,255,255,.1); color: inherit; margin-left: 1px;
}
.type-chip.active .type-chip-count { background: rgba(59,130,246,.2); }

/* ── Rail footer (health + theme) ───────────────── */
.rail-footer {
    flex-shrink: 0; padding: 10px 14px;
    border-top: 1px solid rgba(255,255,255,.05);
    display: flex; flex-direction: column; gap: 6px;
}
.rail-health-wrap { position: relative; }
.rail-health-btn {
    display: flex; align-items: center; gap: 7px;
    width: 100%; padding: 7px 12px; border-radius: 10px;
    background: rgba(16,185,129,.07); border: 1px solid rgba(16,185,129,.2);
    color: #34d399; font-size: 11px; font-weight: 600; cursor: pointer;
    font-family: 'DM Mono', monospace; transition: all .18s;
}
.rail-health-btn:hover { background: rgba(16,185,129,.12); }
.rail-health-btn--warn { background: rgba(245,158,11,.08); border-color: rgba(245,158,11,.25); color: #fbbf24; }
.rail-health-btn--warn:hover { background: rgba(245,158,11,.14); }
/* health panel opens upward from rail footer */
.health-panel--rail {
    bottom: calc(100% + 8px); top: auto !important;
    left: 0; right: 0; width: auto;
}
.rail-theme-btn {
    display: flex; align-items: center; gap: 8px;
    width: 100%; padding: 7px 12px; border-radius: 10px;
    background: rgba(255,255,255,.04); border: 1px solid rgba(255,255,255,.07);
    color: #64748b; font-size: 12px; font-weight: 500; cursor: pointer;
    font-family: inherit; transition: all .18s;
}
.rail-theme-btn:hover { background: rgba(255,255,255,.08); color: #94a3b8; border-color: rgba(255,255,255,.12); }
.shell.light .rail-footer { border-top-color: #f1f5f9; }
.shell.light .rail-health-btn { background: rgba(16,185,129,.06); border-color: rgba(16,185,129,.2); color: #059669; }
.shell.light .rail-health-btn--warn { background: rgba(245,158,11,.07); border-color: rgba(245,158,11,.22); color: #d97706; }
.shell.light .rail-theme-btn { background: #f8fafc; border-color: #e2e8f0; color: #64748b; }
.shell.light .rail-theme-btn:hover { background: #f1f5f9; color: #475569; }

.mini-metric.filter-active { outline: 2px solid rgba(255,255,255,.25); outline-offset: 2px; }

.clear-filters-btn {
    display: flex; align-items: center; gap: 5px; width: 100%;
    padding: 7px 10px; border-radius: 7px;
    border: 1px dashed rgba(255,255,255,.12); background: none;
    color: var(--text-4); font-size: 11px; cursor: pointer;
    font-family: 'DM Sans', sans-serif; transition: all .15s;
}
.clear-filters-btn:hover { border-color: rgba(239,68,68,.3); color: #fca5a5; }

.c-tab-count {
    background: rgba(59,130,246,.2); color: #93c5fd;
    border-radius: 10px; font-size: 10px; font-weight: 700;
    padding: 1px 6px; margin-left: 2px;
}

/* ── import dialog dark override ─────────────────────────── */
.import-dialog { background: #0d1425; border: 1px solid rgba(255,255,255,.08); }
.import-dialog * { color: var(--text-1); }

/* ── KPI dot indicators ──────────────────────────────────── */
.kpi-dot-ind {
    width: 7px; height: 7px; border-radius: 50%; margin-bottom: 4px; flex-shrink: 0;
}
.kpi-dot-ind.g { background: var(--green); box-shadow: 0 0 6px var(--glow-green); animation: pulse 2s infinite; }
.kpi-dot-ind.a { background: var(--amber); box-shadow: 0 0 6px var(--glow-amber); }
.kpi-dot-ind.s { background: var(--text-4); }
.kpi-dot-ind.r { background: var(--red); box-shadow: 0 0 6px var(--glow-red); }

.mini-metric.all { border-color: rgba(59,130,246,.2); background: rgba(59,130,246,.06); }
.mini-metric.all.filter-active { outline: 2px solid var(--blue); outline-offset: 2px; }
.mini-metric.green.filter-active { outline: 2px solid var(--green); outline-offset: 2px; }
.mini-metric.amber.filter-active { outline: 2px solid var(--amber); outline-offset: 2px; }
.mini-metric.red.filter-active   { outline: 2px solid var(--red); outline-offset: 2px; }
.mini-metric.filter-active        { outline: 2px solid rgba(255,255,255,.25); outline-offset: 2px; }

/* ── View toggle (grid/list) ─────────────────────────────── */
.c-tab-view-toggle {
    display: flex; gap: 2px;
    background: rgba(255,255,255,.04); border: 1px solid var(--border);
    border-radius: 7px; padding: 3px;
}
.c-tab-vbtn {
    width: 26px; height: 26px; border-radius: 5px; border: none; background: none;
    display: flex; align-items: center; justify-content: center;
    cursor: pointer; color: var(--text-4); transition: all .15s;
}
.c-tab-vbtn:hover { background: rgba(255,255,255,.08); color: var(--text-1); }
.c-tab-vbtn.active { background: rgba(59,130,246,.15); color: var(--blue); }

/* ── Filter tag pills ────────────────────────────────────── */
.filter-tags-row {
    display: flex; align-items: center; gap: 6px; flex-wrap: wrap;
    padding: 8px 20px; border-bottom: 1px solid var(--border); flex-shrink: 0;
}
.ftag {
    display: inline-flex; align-items: center; gap: 5px;
    padding: 3px 10px; border-radius: 999px;
    background: rgba(59,130,246,.1); border: 1px solid rgba(59,130,246,.25);
    font-size: 11px; color: #93c5fd;
}
.ftag b { font-weight: 600; }
.ftag-x { cursor: pointer; opacity: .7; font-size: 13px; line-height: 1; }
.ftag-x:hover { opacity: 1; }
.ftag-clear {
    padding: 3px 10px; border-radius: 999px; border: 1px solid rgba(239,68,68,.3);
    background: rgba(239,68,68,.08); color: #fca5a5; font-size: 11px;
    cursor: pointer; font-family: 'DM Sans', sans-serif; transition: all .15s;
}
.ftag-clear:hover { background: rgba(239,68,68,.18); }

/* ── Device card grid ────────────────────────────────────── */
/* ═══════════════════════════════════════════════════════
   DEVICE CARD — new design
   ═══════════════════════════════════════════════════════ */

/* List view wrapper */
.device-list-wrap {
    width: 100%;
}
/* ── Table scroll: horizontal via wrapper, vertical via outer devices-area ── */
/* overflow-x:auto = horizontal scrollbar when content wider than container  */
/* height:auto = container expands vertically, outer container scrolls it     */
.device-list-wrap :deep(.p-datatable-table-container) {
    overflow-x: auto !important;
    max-height: none !important;
    height: auto !important;
}
.device-list-wrap :deep(.p-datatable-tbody-wrapper),
.device-list-wrap :deep(.p-datatable-wrapper) {
    overflow-x: auto !important;
    max-height: none !important;
    height: auto !important;
}
/* Since this table has no scroll boundary of its own (vertical scroll happens
   on the outer .devices-area instead — see comment above), PrimeVue's default
   "sticky header" behavior has nothing correct to stick to: it pins to the
   outer scroll container's top and overlaps the KPI cards/title above it.
   Disable it so the header just scrolls in flow with the rest of the page. */
.device-list-wrap :deep(.p-datatable-thead) {
    position: static !important;
}
/* Dark mode paginator — override !bg-white from CommonTable's pt classes */
.device-list-wrap :deep([data-pc-section="paginator"]),
.device-list-wrap :deep(.p-paginator) {
    background: #1a2535 !important;
    border-top: 1px solid rgba(255,255,255,.08) !important;
    color: #e2eaf2 !important;
}
.device-list-wrap :deep(.p-paginator .p-paginator-page),
.device-list-wrap :deep(.p-paginator button),
.device-list-wrap :deep(.p-paginator span) {
    color: #e2eaf2 !important;
}
.device-list-wrap :deep(.p-paginator .p-highlight),
.device-list-wrap :deep(.p-paginator [aria-current="page"]) {
    background: rgba(59,130,246,.2) !important;
    color: #60a5fa !important;
    border-color: rgba(59,130,246,.35) !important;
}
.shell.light .device-list-wrap :deep([data-pc-section="paginator"]),
.shell.light .device-list-wrap :deep(.p-paginator) {
    background: #ffffff !important;
    color: #334155 !important;
}
.shell.light .device-list-wrap :deep(.p-paginator button),
.shell.light .device-list-wrap :deep(.p-paginator span) {
    color: #334155 !important;
}

.dcard-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
    gap: 14px;
    padding-bottom: 8px;
}

/* Card shell */
.dcard {
    border-radius: 16px;
    background: #090f1f;
    border: 1px solid rgba(255,255,255,.08);
    cursor: pointer; overflow: hidden; position: relative;
    display: flex; flex-direction: column;
    transition: transform .25s ease, box-shadow .25s ease, border-color .25s;
    contain: layout style;              /* isolate card from parent reflow */
}
.dcard:hover {
    will-change: transform;             /* promote to GPU layer only during hover */
    transform: translateY(-4px);
    box-shadow: 0 20px 48px rgba(0,0,0,.6);
    border-color: rgba(255,255,255,.16);
}

/* Status border colours */
.dcard.online   { border-color: rgba(16,185,129,.3); }
.dcard.warning  { border-color: rgba(245,158,11,.28); }
.dcard.faulty   { border-color: rgba(239,68,68,.3); }
.dcard.offline  { border-color: rgba(148,163,184,.14); opacity: .88; }
.dcard.inactive { border-color: rgba(245,158,11,.2); }

/* Hover glow per status */
.dcard.online:hover  { box-shadow: 0 20px 48px rgba(0,0,0,.6), 0 0 36px rgba(16,185,129,.1); }
.dcard.faulty:hover  { box-shadow: 0 20px 48px rgba(0,0,0,.6), 0 0 36px rgba(239,68,68,.1); }
.dcard.warning:hover { box-shadow: 0 20px 48px rgba(0,0,0,.6), 0 0 36px rgba(245,158,11,.08); }

/* Status top line */
.dcard-topline {
    height: 3px; flex-shrink: 0;
    background: rgba(255,255,255,.1);
}
.dcard.online   .dcard-topline { background: var(--green); }
.dcard.warning  .dcard-topline { background: var(--amber); }
.dcard.faulty   .dcard-topline { background: var(--red); }
.dcard.inactive .dcard-topline { background: var(--amber); opacity:.6; }

/* Ambient radial glow in top-right corner */
.dcard-ambient {
    position: absolute; top: 0; right: 0; width: 140px; height: 100px;
    pointer-events: none; border-radius: 50%;
    background: radial-gradient(ellipse at 100% 0%, rgba(59,130,246,.09) 0%, transparent 70%);
}
.dcard.online   .dcard-ambient { background: radial-gradient(ellipse at 100% 0%, rgba(16,185,129,.14) 0%, transparent 70%); }
.dcard.warning  .dcard-ambient { background: radial-gradient(ellipse at 100% 0%, rgba(245,158,11,.12) 0%, transparent 70%); }
.dcard.faulty   .dcard-ambient { background: radial-gradient(ellipse at 100% 0%, rgba(239,68,68,.12) 0%, transparent 70%); }

/* ─── Main content row ─── */
.dcard-main {
    display: flex; align-items: flex-start; gap: 14px;
    padding: 16px 16px 12px; position: relative;
}

/* Device illustration */
.dcard-illus { position: relative; flex-shrink: 0; width: 72px; height: 72px; }

/* Pulse rings (online only) */
.dc-pulse {
    position: absolute; border-radius: 50%;
    border: 1px solid rgba(16,185,129,.45);
    animation: dcPulse 2s ease-out infinite;
    will-change: transform, opacity;    /* GPU layer for pulse animation */
}
.dc-p1 { inset: -6px; animation-delay: 0s; }
.dc-p2 { inset: -14px; animation-delay: .75s; }
@keyframes dcPulse {
    0%   { opacity:.7; transform:scale(.88); }
    100% { opacity:0;  transform:scale(1.08); }
}

/* Icon disc */
.dc-disc {
    width: 72px; height: 72px; border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    position: relative; z-index: 1;
    background: rgba(255,255,255,.04);
    border: 1.5px solid rgba(255,255,255,.1);
    transition: border-color .25s, background .25s;
}
.dcard.online   .dc-disc { border-color: rgba(16,185,129,.35);  background: rgba(16,185,129,.07);  color: var(--green); }
.dcard.warning  .dc-disc { border-color: rgba(245,158,11,.35);  background: rgba(245,158,11,.06);  color: var(--amber); }
.dcard.faulty   .dc-disc { border-color: rgba(239,68,68,.35);   background: rgba(239,68,68,.07);   color: var(--red); }
.dcard.offline  .dc-disc { border-color: rgba(148,163,184,.15); color: #475569; }
.dcard.inactive .dc-disc { border-color: rgba(245,158,11,.25);  color: var(--amber); }

.dc-disc:hover { background: rgba(255,255,255,.09); }
.dc-svg { width: 36px; height: 36px; }

/* Info column */
.dcard-info { flex: 1; min-width: 0; }
.dcard-imei {
    font-family: 'DM Mono', monospace; font-size: 12.5px; font-weight: 700;
    color: #f1f5f9; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
    letter-spacing: .01em;
}
.dcard-typename { font-size: 11px; color: #475569; margin-top: 2px; }

/* Vehicle tag */
.dcard-vtag-row { }
.dcard-vtag {
    display: inline-flex; align-items: center; gap: 5px;
    padding: 3px 9px; border-radius: 999px;
    background: rgba(139,92,246,.1); border: 1px solid rgba(139,92,246,.22);
    font-size: 10.5px; color: var(--purple); font-weight: 500;
    max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.dcard-vtag.unassigned { background: rgba(255,255,255,.04); border-color: rgba(255,255,255,.09); color: #334155; }

/* Status chip + age */
.dcard-status-row { display: flex; align-items: center; gap: 8px; margin-top: 7px; flex-wrap: wrap; }
.ds-chip {
    display: inline-flex; align-items: center; gap: 5px;
    padding: 3px 9px; border-radius: 999px; font-size: 10px; font-weight: 600;
    letter-spacing: .04em; text-transform: uppercase;
    background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.1); color: #475569;
}
.ds-chip.online   { background: rgba(16,185,129,.12);  border-color: rgba(16,185,129,.3);  color: var(--green); }
.ds-chip.warning  { background: rgba(245,158,11,.12);  border-color: rgba(245,158,11,.3);  color: var(--amber); }
.ds-chip.faulty   { background: rgba(239,68,68,.12);   border-color: rgba(239,68,68,.3);   color: var(--red); }
.ds-chip.offline  { background: rgba(148,163,184,.07); border-color: rgba(148,163,184,.18); color: #475569; }
.ds-chip.inactive { background: rgba(245,158,11,.08);  border-color: rgba(245,158,11,.2);  color: var(--amber); }
.ds-dot {
    width: 6px; height: 6px; border-radius: 50%; flex-shrink: 0;
    background: currentColor;
}
.ds-dot-pulse { animation: dsDotPulse 1.4s ease-in-out infinite; }
@keyframes dsDotPulse {
    0%,100% { opacity:1; transform:scale(1); }
    50%      { opacity:.5; transform:scale(.7); }
}
.dcard-age { font-size: 10px; color: #334155; font-family: 'DM Mono', monospace; }

/* Quick action buttons */
.dcard-acts { display: flex; flex-direction: column; gap: 5px; flex-shrink: 0; }
.dcard-icon-btn {
    width: 28px; height: 28px; border-radius: 7px; border: 1px solid rgba(255,255,255,.08);
    background: rgba(255,255,255,.04); display: flex; align-items: center; justify-content: center;
    cursor: pointer; color: #334155; transition: all .18s; position: relative;
}
.dcard-icon-btn:hover { background: rgba(255,255,255,.1); color: #f1f5f9; border-color: rgba(255,255,255,.18); }

/* ─── ECG heartbeat strip ─── */
.dcard-ecg-wrap {
    height: 32px; overflow: hidden; flex-shrink: 0;
    margin: 0 16px; border-radius: 6px;
    background: rgba(255,255,255,.02);
    display: flex; align-items: center;
}
.dcard-ecg { width: 100%; height: 28px; display: block; }
.dcard-ecg-path {
    stroke: var(--green); fill: none; stroke-width: 1.5; stroke-linecap: round; stroke-linejoin: round;
    stroke-dasharray: 600;
    stroke-dashoffset: 600;
    animation: ecgDraw 2.8s linear infinite;
    will-change: stroke-dashoffset, opacity;
}
@keyframes ecgDraw {
    0%   { stroke-dashoffset: 600; opacity: 0; }
    10%  { opacity: 1; }
    70%  { stroke-dashoffset: 0; opacity: 1; }
    85%  { stroke-dashoffset: -200; opacity: .4; }
    100% { stroke-dashoffset: -600; opacity: 0; }
}
.dcard-ecg-flat {
    width: 100%; height: 1px; background: rgba(255,255,255,.07); margin: 0 auto;
}
.dcard-ecg-flat.offline  { background: rgba(148,163,184,.1); }
.dcard-ecg-flat.faulty   { background: rgba(239,68,68,.2); animation: faultyFlash 1.5s ease-in-out infinite; }
.dcard-ecg-flat.inactive { background: rgba(245,158,11,.15); }
@keyframes faultyFlash { 0%,100%{opacity:.3} 50%{opacity:1} }

/* ─── Metrics footer ─── */
.dcard-metrics {
    display: flex; align-items: stretch;
    border-top: 1px solid rgba(255,255,255,.05);
    margin-top: 10px;
}
.dcm {
    flex: 1; padding: 10px 0; text-align: center;
    transition: background .15s;
}
.dcm:hover { background: rgba(255,255,255,.03); }
.dcm-val {
    font-size: 13px; font-weight: 700; color: #cbd5e1;
    font-family: 'DM Mono', monospace; line-height: 1;
}
.dcm-u { font-size: 9px; font-weight: 400; color: #334155; }
.dcm-key {
    font-size: 9px; text-transform: uppercase; letter-spacing: .07em;
    color: #334155; margin-top: 3px;
}
.dcm-sep { width: 1px; background: rgba(255,255,255,.05); flex-shrink: 0; margin: 8px 0; }

/* ── By Vehicle accordion ────────────────────────────────── */
.vsec { margin-bottom: 10px; }
.vsec-header {
    display: flex; align-items: center; justify-content: space-between;
    padding: 11px 16px; border-radius: 10px; cursor: pointer;
    background: rgba(255,255,255,.03); border: 1px solid var(--border);
    transition: background .15s; margin-bottom: 6px;
}
.vsec-header:hover { background: rgba(255,255,255,.06); }
.vsec-title { display: flex; align-items: center; gap: 8px; font-size: 13.5px; font-weight: 600; color: var(--text-1); }
.vsec-meta  { display: flex; align-items: center; gap: 10px; }
.vsec-count {
    padding: 2px 8px; border-radius: 999px; font-size: 11px;
    background: rgba(59,130,246,.15); color: #93c5fd;
}
.vsec-chevron { color: var(--text-4); transition: transform .2s; }

/* Gap cards — one per required device type with nothing assigned yet,
   styled after the Fleet app's Assign to Vehicle cards. Filled types don't
   get a card here; they already show as a full device card below. */
.vslot-grid {
    display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
    gap: 8px; padding: 0 4px 10px;
}
.vslot-card {
    border-radius: 10px; padding: 10px 12px;
    background: rgba(255,255,255,.03); border: 1px solid var(--border);
}
.vslot-card.missing { border-color: rgba(239,68,68,.3); }
.vslot-card-head { display: flex; align-items: center; gap: 7px; margin-bottom: 8px; }
.vslot-card-icon {
    width: 26px; height: 26px; border-radius: 7px; flex-shrink: 0;
    display: flex; align-items: center; justify-content: center;
    background: rgba(255,255,255,.06); color: var(--text-3);
}
.vslot-card-label { font-size: 12.5px; font-weight: 700; color: var(--text-1); flex: 1; }

.vslot-card-empty {
    display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 4px;
    padding: 12px 8px; border-radius: 7px; border: 1px dashed rgba(255,255,255,.16);
    color: var(--text-4); font-size: 11px; font-weight: 500;
}

.vsec-body {
    display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
    gap: 10px; padding: 0 4px 4px;
}

/* ── By Vehicle dcard inner elements ── */
.dcard-head { display: flex; align-items: center; gap: 12px; margin-bottom: 10px; }

.dcard-ring { position: relative; width: 56px; height: 56px; flex-shrink: 0; }
.dcard-ring svg { width: 56px; height: 56px; transform: rotate(-90deg); display: block; }
.dcard-ring-bg { fill: none; stroke: rgba(255,255,255,.07); stroke-width: 2.5; }
.dcard-ring-fg { fill: none; stroke-width: 2.5; stroke-linecap: round; transition: stroke-dashoffset .6s ease, stroke .4s ease; }
.dcard-ring-dot {
    position: absolute; inset: 0; display: flex; align-items: center; justify-content: center;
    font-size: 10px; font-weight: 700; font-family: 'DM Mono', monospace;
}

.dcard-type { font-size: 11px; color: #475569; margin-top: 2px; }

.dcard-tele { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; margin-bottom: 10px; }
.dcard-tele-box {
    background: rgba(255,255,255,.03); border: 1px solid rgba(255,255,255,.06);
    border-radius: 7px; padding: 7px 8px;
}
.dcard-tele-val { font-family: 'DM Mono', monospace; font-size: 13px; font-weight: 700; color: #f1f5f9; line-height: 1; }
.dcard-tele-unit { font-size: 8px; color: #475569; font-weight: 400; }
.dcard-tele-key { font-size: 9px; font-weight: 600; color: #475569; text-transform: uppercase; letter-spacing: .06em; margin-top: 3px; }

.dcard-foot { display: flex; align-items: center; gap: 8px; padding-top: 9px; border-top: 1px solid rgba(255,255,255,.06); }
.dcard-sig-bars { display: flex; align-items: flex-end; gap: 2px; height: 14px; }
.dcard-sb { width: 3px; border-radius: 1.5px; background: rgba(255,255,255,.1); }
.dcard-sb:nth-child(1) { height: 4px; }
.dcard-sb:nth-child(2) { height: 7px; }
.dcard-sb:nth-child(3) { height: 10px; }
.dcard-sb:nth-child(4) { height: 14px; }
.dcard-sb.on.online  { background: var(--green); }
.dcard-sb.on.warning { background: var(--amber); }
.dcard-sb.on.faulty  { background: var(--red); }
.dcard-sb.on.offline { background: #475569; }
.dcard-status-badge { flex: 1; font-size: 10px; font-weight: 600; color: #64748b; }
.dcard-status-badge.online  { color: var(--green); }
.dcard-status-badge.warning { color: var(--amber); }
.dcard-status-badge.faulty  { color: var(--red); }
.dcard-last-seen { font-size: 9.5px; color: #334155; font-family: 'DM Mono', monospace; }

/* ── Theme toggle button ─────────────────────────────────── */
.theme-toggle {
    width: 34px; height: 34px; border-radius: 8px;
    border: 1px solid rgba(255,255,255,.12);
    background: rgba(255,255,255,.06);
    display: flex; align-items: center; justify-content: center;
    cursor: pointer; color: rgba(255,255,255,.7);
    transition: all .2s; flex-shrink: 0;
}
.theme-toggle:hover { background: rgba(255,255,255,.14); color: #fff; border-color: rgba(255,255,255,.25); }
.shell.light .theme-toggle {
    border-color: rgba(0,0,0,.12); background: rgba(0,0,0,.05); color: #374151;
}
.shell.light .theme-toggle:hover { background: rgba(0,0,0,.1); color: #111; }

/* ══ LIGHT THEME OVERRIDES ══════════════════════════════════ */
.shell.light {
    --ink:     #f1f5f9; --ink-2:  #ffffff; --ink-3: #e2e8f0;
    --surface: #ffffff; --surf-2: #f8fafc; --surf-3: #f1f5f9;
    --border:  rgba(0,0,0,.08); --border-2: rgba(0,0,0,.14);
    --text-1:  #0f172a; --text-2: #1e293b; --text-3: #475569; --text-4: #94a3b8;
    --blue:    #2563eb; --blue-2: #1d4ed8; --blue-bg: rgba(37,99,235,.08); --blue-mid: rgba(37,99,235,.25);
    --green:   #059669; --green-bg: rgba(5,150,105,.08);
    --amber:   #d97706; --amber-bg: rgba(217,119,6,.08);
    --red:     #dc2626; --red-bg:  rgba(220,38,38,.08);
    --purple:  #7c3aed;
    --glow-blue:  rgba(37,99,235,.2);
    --glow-green: rgba(5,150,105,.18);
    --glow-amber: rgba(217,119,6,.18);
    --glow-red:   rgba(220,38,38,.18);
    --glass:   rgba(0,0,0,.03);
    background: var(--ink);
}

/* Light: topbar */
.shell.light .topbar { background: #fff; border-bottom-color: rgba(0,0,0,.08); box-shadow: 0 2px 10px rgba(0,0,0,.05); }
.shell.light .logo-tag { color: #0f172a; }
.shell.light .topbar-divider { background: rgba(0,0,0,.1); }
.shell.light .topbar-meta { color: rgba(0,0,0,.7); }
.shell.light .topbar-time { color: #475569; }
.shell.light .status-pill { background: rgba(5,150,105,.08); border-color: rgba(5,150,105,.2); color: #059669; }
.shell.light .status-pill-dot { background: #059669; }

/* Light: left rail */
.shell.light .left-rail { background: #fff; border-right-color: rgba(0,0,0,.08); }
.shell.light .rail-search-wrap { background: #f1f5f9; border-color: rgba(0,0,0,.1); }
.shell.light .rail-search { background: transparent; color: #0f172a; }
.shell.light .rail-search::placeholder { color: #94a3b8; }
.shell.light .rail-label { color: rgba(0,0,0,.7); }
.shell.light .type-chip { background: rgba(0,0,0,.04); border-color: rgba(0,0,0,.1); color: #334155; }
.shell.light .type-chip:hover { background: rgba(0,0,0,.08); color: #0f172a; }
.shell.light .type-chip.active { background: rgba(37,99,235,.1); border-color: var(--blue); color: var(--blue); }
.shell.light .vehicle-item:hover { background: rgba(0,0,0,.04); }
.shell.light .vehicle-item.active { background: rgba(37,99,235,.08); border-color: rgba(37,99,235,.2); }
.shell.light .veh-icon { color: #94a3b8; }
.shell.light .veh-name { color: #1e293b; }
.shell.light .veh-count { background: rgba(0,0,0,.06); color: #475569; }
.shell.light .alert-item-small { background: #f8fafc; border-color: rgba(0,0,0,.06); }
.shell.light .alert-title-s { color: #1e293b; }
.shell.light .alert-meta-s  { color: #94a3b8; }

/* Light: centre */
.shell.light .centre { background: radial-gradient(ellipse 900px 420px at 15% 0%, rgba(37,99,235,.05), transparent 60%), #f8fafc; }
.shell.light .hero-card { border-color: rgba(0,0,0,.1); box-shadow: 0 1px 2px rgba(0,0,0,.05), inset 0 1px 0 rgba(255,255,255,.6); }
.shell.light .hero-card:not(.hs-card):hover { box-shadow: 0 10px 22px rgba(0,0,0,.1); }
.shell.light .hero-card.total   { background: linear-gradient(160deg, rgba(37,99,235,.08),  rgba(37,99,235,.01) 65%);  border-color: rgba(37,99,235,.2); }
.shell.light .hero-card.online  { background: linear-gradient(160deg, rgba(5,150,105,.08),  rgba(5,150,105,.01) 65%);  border-color: rgba(5,150,105,.2); }
.shell.light .hero-card.warning { background: linear-gradient(160deg, rgba(217,119,6,.08),  rgba(217,119,6,.01) 65%);  border-color: rgba(217,119,6,.2); }
.shell.light .hero-card.offline { background: linear-gradient(160deg, rgba(148,163,184,.07), rgba(148,163,184,.01) 65%); border-color: rgba(148,163,184,.15); }
.shell.light .hero-card.faulty  { background: linear-gradient(160deg, rgba(220,38,38,.08),  rgba(220,38,38,.01) 65%);  border-color: rgba(220,38,38,.2); }
.shell.light .hero-card.hs-card { background: linear-gradient(160deg, rgba(0,0,0,.03), rgba(0,0,0,.005) 65%); }
.shell.light .hero-lbl { color: #64748b; }
.shell.light .centre-tabs { background: #fff; border-bottom-color: rgba(0,0,0,.08); }
.shell.light .c-tab { color: #64748b; }
.shell.light .c-tab:hover { color: #0f172a; background: #f1f5f9; }
.shell.light .c-tab.active { color: var(--blue); }
.shell.light .c-tab-view-toggle { background: rgba(0,0,0,.04); border-color: rgba(0,0,0,.1); }
.shell.light .c-tab-vbtn { color: #64748b; }
.shell.light .c-tab-vbtn:hover { background: rgba(0,0,0,.07); color: #0f172a; }
.shell.light .c-tab-vbtn.active { background: rgba(37,99,235,.1); color: var(--blue); }

/* Light: device cards */
.shell.light .dcard { background: #fff; border-color: rgba(0,0,0,.09); }
.shell.light .dcard::before { background: radial-gradient(ellipse at 50% 0%, rgba(37,99,235,.08), transparent 70%); }
.shell.light .dcard:hover { border-color: rgba(0,0,0,.18); box-shadow: 0 8px 24px rgba(0,0,0,.1); }
.shell.light .dcard.online  { background: rgba(5,150,105,.03);  border-left-color: var(--green); }
.shell.light .dcard.warning { background: rgba(217,119,6,.03);  border-left-color: var(--amber); }
.shell.light .dcard.offline { border-left-color: #94a3b8; }
.shell.light .dcard.faulty  { background: rgba(220,38,38,.03);  border-left-color: var(--red); }
.shell.light .dcard-ring-bg { stroke: rgba(0,0,0,.07); }
.shell.light .dcard-tele-box { background: #f8fafc; border-color: rgba(0,0,0,.07); }
.shell.light .dcard-foot { border-top-color: rgba(0,0,0,.07); }
.shell.light .dcard-sb { background: rgba(0,0,0,.1); }
.shell.light .dcard-icon-btn { background: rgba(0,0,0,.03); border-color: rgba(0,0,0,.1); color: #64748b; }
.shell.light .dcard-icon-btn:hover { background: rgba(0,0,0,.08); color: #0f172a; }

/* Light: all-devices area */
.shell.light .devices-area { background: #f8fafc; }
.shell.light .all-dev-header { border-bottom-color: rgba(0,0,0,.08); }
.shell.light .all-dev-title { color: #0f172a; }
.shell.light .all-dev-count { color: #64748b; }

/* Light: by-vehicle accordion */
.shell.light .vsec-header { background: rgba(0,0,0,.02); border-color: rgba(0,0,0,.08); }
.shell.light .vsec-header:hover { background: rgba(0,0,0,.05); }
.shell.light .vsec-title { color: #0f172a; }
.shell.light .vsec-chevron { color: #94a3b8; }
.shell.light .vslot-card { background: #fff; border-color: rgba(0,0,0,.1); }
.shell.light .vslot-card.missing { border-color: rgba(220,38,38,.3); }
.shell.light .vslot-card-icon { background: rgba(0,0,0,.04); color: #64748b; }
.shell.light .vslot-card-label { color: #0f172a; }
.shell.light .vslot-card-empty { border-color: rgba(0,0,0,.14); color: #94a3b8; }

/* ── List view bulk selection ──────────────────── */
/* Selected row highlight — applied via rowClass binding */
:deep(.dt-row-selected > td) {
    background: rgba(59,130,246,.08) !important;
    border-color: rgba(59,130,246,.15) !important;
}
:deep(.dt-row-selected:hover > td) {
    background: rgba(59,130,246,.12) !important;
}
.shell.light :deep(.dt-row-selected > td) {
    background: rgba(59,130,246,.07) !important;
    border-color: rgba(59,130,246,.18) !important;
}

/* ── Dark theme: CommonTable (PrimeVue DataTable) overrides ── */
/* Use .shell:not(.light) to target dark mode only with enough specificity to beat !important */

.shell:not(.light) :deep(.p-datatable) {
    border: 1px solid rgba(255,255,255,.07) !important;
    border-radius: 10px !important;
    overflow: hidden !important;
}
.shell:not(.light) :deep(.p-datatable-thead > tr > th) {
    background-color: #0d1425 !important;
    color: #94a3b8 !important;
    border-color: rgba(255,255,255,.06) !important;
}
.shell:not(.light) :deep(.p-datatable-tbody > tr > td) {
    color: #cbd5e1 !important;
    border-top-color: rgba(255,255,255,.05) !important;
    border-bottom-color: rgba(255,255,255,.05) !important;
}
.shell:not(.light) :deep(.p-datatable-tbody > tr:nth-child(odd)) {
    background-color: #080d1a !important;
}
.shell:not(.light) :deep(.p-datatable-tbody > tr:nth-child(even)) {
    background-color: #0a1120 !important;
}
.shell:not(.light) :deep(.p-datatable-tbody > tr:hover > td) {
    background-color: rgba(59,130,246,.07) !important;
}
.shell:not(.light) :deep(.p-datatable-table-container),
.shell:not(.light) :deep(.p-datatable-wrapper) {
    background: #080d1a !important;
}
/* ── Dark mode: PrimeVue Select/Dropdown option panel ── */
.shell:not(.light) :deep(.p-select-overlay),
.shell:not(.light) :deep(.p-dropdown-panel),
.shell:not(.light) :deep(.p-select-panel) {
    background: #1e293b !important;
    border: 1px solid rgba(255,255,255,.12) !important;
    color: #f1f5f9 !important;
}
.shell:not(.light) :deep(.p-select-option),
.shell:not(.light) :deep(.p-dropdown-item) {
    color: #e2eaf2 !important;
    background: transparent !important;
}
.shell:not(.light) :deep(.p-select-option:hover),
.shell:not(.light) :deep(.p-dropdown-item:hover),
.shell:not(.light) :deep(.p-select-option.p-focus),
.shell:not(.light) :deep(.p-select-option[data-p-focused="true"]) {
    background: rgba(59,130,246,.15) !important;
    color: #93c5fd !important;
}
.shell:not(.light) :deep(.p-select-option.p-highlight),
.shell:not(.light) :deep(.p-dropdown-item.p-highlight),
.shell:not(.light) :deep(.p-select-option[aria-selected="true"]) {
    background: rgba(59,130,246,.25) !important;
    color: #60a5fa !important;
}
/* The select trigger box itself */
.shell:not(.light) :deep(.p-select),
.shell:not(.light) :deep(.p-dropdown) {
    background: rgba(255,255,255,.05) !important;
    border-color: rgba(255,255,255,.12) !important;
    color: #e2eaf2 !important;
}
.shell:not(.light) :deep(.p-select-label),
.shell:not(.light) :deep(.p-dropdown-label) {
    color: #e2eaf2 !important;
}
.shell:not(.light) :deep(.p-datatable-table-container)::-webkit-scrollbar,
.shell:not(.light) :deep(.p-datatable-wrapper)::-webkit-scrollbar { width: 4px; height: 4px; }
.shell:not(.light) :deep(.p-datatable-table-container)::-webkit-scrollbar-track,
.shell:not(.light) :deep(.p-datatable-wrapper)::-webkit-scrollbar-track { background: #080d1a; }
.shell:not(.light) :deep(.p-datatable-table-container)::-webkit-scrollbar-thumb,
.shell:not(.light) :deep(.p-datatable-wrapper)::-webkit-scrollbar-thumb { background: rgba(255,255,255,.12); border-radius: 4px; }
.shell:not(.light) :deep(.p-datatable-table-container)::-webkit-scrollbar-thumb:hover,
.shell:not(.light) :deep(.p-datatable-wrapper)::-webkit-scrollbar-thumb:hover { background: rgba(255,255,255,.22); }
/* Toolbar / header area */
.shell:not(.light) :deep(.p-datatable > .p-datatable-header),
.shell:not(.light) :deep(.p-toolbar) {
    background: #0d1425 !important;
    border-color: rgba(255,255,255,.07) !important;
    color: #f8fafc !important;
}
/* Paginator */
.shell:not(.light) :deep(.p-paginator) {
    background: #080d1a !important;
    border-color: rgba(255,255,255,.07) !important;
    color: #94a3b8 !important;
}
.shell:not(.light) :deep(.p-paginator-page),
.shell:not(.light) :deep(.p-paginator-prev),
.shell:not(.light) :deep(.p-paginator-next),
.shell:not(.light) :deep(.p-paginator-first),
.shell:not(.light) :deep(.p-paginator-last) {
    color: #94a3b8 !important;
    background: transparent !important;
    border-color: transparent !important;
}
.shell:not(.light) :deep(.p-paginator-page.p-highlight),
.shell:not(.light) :deep(.p-paginator-page:hover),
.shell:not(.light) :deep(.p-paginator-prev:hover),
.shell:not(.light) :deep(.p-paginator-next:hover) {
    background: rgba(59,130,246,.15) !important;
    color: #93c5fd !important;
    border-color: transparent !important;
}
/* Search / filter inputs */
.shell:not(.light) :deep(.p-inputtext) {
    background: rgba(255,255,255,.05) !important;
    border-color: rgba(255,255,255,.1) !important;
    color: #f8fafc !important;
}
.shell:not(.light) :deep(.p-inputtext::placeholder) { color: #64748b !important; }
.shell:not(.light) :deep(.p-inputtext:focus) {
    border-color: #3b82f6 !important;
    box-shadow: none !important;
}
/* Buttons inside toolbar */
.shell:not(.light) :deep(.p-button.p-button-outlined),
.shell:not(.light) :deep(.p-button.p-button-text) {
    color: #94a3b8 !important;
    border-color: rgba(255,255,255,.1) !important;
}
.shell:not(.light) :deep(.p-button.p-button-outlined:hover),
.shell:not(.light) :deep(.p-button.p-button-text:hover) {
    background: rgba(255,255,255,.06) !important;
    color: #f8fafc !important;
}
/* Select / dropdown (rows-per-page) */
.shell:not(.light) :deep(.p-select),
.shell:not(.light) :deep(.p-dropdown) {
    background: rgba(255,255,255,.05) !important;
    border-color: rgba(255,255,255,.1) !important;
    color: #cbd5e1 !important;
}
.shell:not(.light) :deep(.p-select-label),
.shell:not(.light) :deep(.p-dropdown-label) { color: #cbd5e1 !important; }
/* Checkbox */
.shell:not(.light) :deep(.p-checkbox .p-checkbox-box) {
    background: rgba(255,255,255,.06) !important;
    border-color: rgba(255,255,255,.18) !important;
}
.shell:not(.light) :deep(.p-checkbox.p-highlight .p-checkbox-box) {
    background: #3b82f6 !important;
    border-color: #3b82f6 !important;
}
/* Tabs inside CommonTable (List tab label) */
.shell:not(.light) :deep(.p-tabs),
.shell:not(.light) :deep(.p-tablist) {
    background: #0d1425 !important;
    border-color: rgba(255,255,255,.07) !important;
}
.shell:not(.light) :deep(.p-tab) {
    color: #94a3b8 !important;
    border-color: transparent !important;
    background: transparent !important;
}
.shell:not(.light) :deep(.p-tab.p-tab-active),
.shell:not(.light) :deep(.p-tab[aria-selected="true"]) {
    color: #93c5fd !important;
    border-color: #3b82f6 !important;
}
.shell:not(.light) :deep(.p-tabpanels),
.shell:not(.light) :deep(.p-tabpanel) {
    background: #080d1a !important;
}
/* Sort icon */
.shell:not(.light) :deep(.p-sortable-column-icon),
.shell:not(.light) :deep(.p-datatable-sort-icon) { color: #475569 !important; }
.shell:not(.light) :deep(.p-sortable-column.p-highlight .p-sortable-column-icon) { color: #93c5fd !important; }
/* Frozen column background */
.shell:not(.light) :deep(.p-datatable-frozen-column) { background: #0d1425 !important; }
/* Empty message */
.shell:not(.light) :deep(.p-datatable-emptymessage td) {
    background: #080d1a !important; color: #64748b !important;
}

/* ── Light theme: CommonTable (PrimeVue DataTable) overrides ──
   Mirrors the dark block above, selector-for-selector — palette matches
   cargoa-web's own CommonTable so both apps' tables read the same. */
.shell.light :deep(.p-datatable) {
    border: 1px solid #e2e8f0 !important;
    border-radius: 10px !important;
    overflow: hidden !important;
}
.shell.light :deep(.p-datatable-thead > tr > th) {
    background-color: #f1f5f9 !important;
    color: #475569 !important;
    border-color: #e9eff6 !important;
}
.shell.light :deep(.p-datatable-tbody > tr > td) {
    color: #334155 !important;
    border-top-color: #f1f5f9 !important;
    border-bottom-color: #f1f5f9 !important;
}
.shell.light :deep(.p-datatable-tbody > tr:nth-child(odd)) {
    background-color: #ffffff !important;
}
.shell.light :deep(.p-datatable-tbody > tr:nth-child(even)) {
    background-color: #f8fafc !important;
}
.shell.light :deep(.p-datatable-tbody > tr:hover > td) {
    background-color: #eff6ff !important;
}
.shell.light :deep(.p-datatable-table-container),
.shell.light :deep(.p-datatable-wrapper) {
    background: #ffffff !important;
}
/* ── Light mode: PrimeVue Select/Dropdown option panel ── */
.shell.light :deep(.p-select-overlay),
.shell.light :deep(.p-dropdown-panel),
.shell.light :deep(.p-select-panel) {
    background: #ffffff !important;
    border: 1px solid #e2e8f0 !important;
    color: #1e293b !important;
}
.shell.light :deep(.p-select-option),
.shell.light :deep(.p-dropdown-item) {
    color: #334155 !important;
    background: transparent !important;
}
.shell.light :deep(.p-select-option:hover),
.shell.light :deep(.p-dropdown-item:hover),
.shell.light :deep(.p-select-option.p-focus),
.shell.light :deep(.p-select-option[data-p-focused="true"]) {
    background: #eff6ff !important;
    color: #1d4ed8 !important;
}
.shell.light :deep(.p-select-option.p-highlight),
.shell.light :deep(.p-dropdown-item.p-highlight),
.shell.light :deep(.p-select-option[aria-selected="true"]) {
    background: rgba(220,38,38,.08) !important;
    color: #b91c1c !important;
}
/* The select trigger box itself */
.shell.light :deep(.p-select),
.shell.light :deep(.p-dropdown) {
    background: #ffffff !important;
    border-color: #e2e8f0 !important;
    color: #334155 !important;
}
.shell.light :deep(.p-select-label),
.shell.light :deep(.p-dropdown-label) {
    color: #334155 !important;
}
.shell.light :deep(.p-datatable-table-container)::-webkit-scrollbar-track,
.shell.light :deep(.p-datatable-wrapper)::-webkit-scrollbar-track { background: #f8fafc; }
.shell.light :deep(.p-datatable-table-container)::-webkit-scrollbar-thumb,
.shell.light :deep(.p-datatable-wrapper)::-webkit-scrollbar-thumb { background: #cbd5e1; border-radius: 4px; }
.shell.light :deep(.p-datatable-table-container)::-webkit-scrollbar-thumb:hover,
.shell.light :deep(.p-datatable-wrapper)::-webkit-scrollbar-thumb:hover { background: #94a3b8; }
/* Toolbar / header area */
.shell.light :deep(.p-datatable > .p-datatable-header),
.shell.light :deep(.p-toolbar) {
    background: #f8fafc !important;
    border-color: #e2e8f0 !important;
    color: #1e293b !important;
}
/* Paginator */
.shell.light :deep(.p-paginator) {
    background: #ffffff !important;
    border-color: #e2e8f0 !important;
    color: #475569 !important;
}
.shell.light :deep(.p-paginator-page),
.shell.light :deep(.p-paginator-prev),
.shell.light :deep(.p-paginator-next),
.shell.light :deep(.p-paginator-first),
.shell.light :deep(.p-paginator-last) {
    color: #475569 !important;
    background: transparent !important;
    border-color: transparent !important;
}
.shell.light :deep(.p-paginator-page.p-highlight),
.shell.light :deep(.p-paginator-page:hover),
.shell.light :deep(.p-paginator-prev:hover),
.shell.light :deep(.p-paginator-next:hover) {
    background: rgba(220,38,38,.08) !important;
    color: #b91c1c !important;
    border-color: transparent !important;
}
/* Search / filter inputs */
.shell.light :deep(.p-inputtext) {
    background: #ffffff !important;
    border-color: #e2e8f0 !important;
    color: #1e293b !important;
}
.shell.light :deep(.p-inputtext::placeholder) { color: #94a3b8 !important; }
.shell.light :deep(.p-inputtext:focus) {
    border-color: #dc2626 !important;
    box-shadow: 0 0 0 3px rgba(220,38,38,.08) !important;
}
/* Buttons inside toolbar */
.shell.light :deep(.p-button.p-button-outlined),
.shell.light :deep(.p-button.p-button-text) {
    color: #475569 !important;
    border-color: #e2e8f0 !important;
}
.shell.light :deep(.p-button.p-button-outlined:hover),
.shell.light :deep(.p-button.p-button-text:hover) {
    background: #f1f5f9 !important;
    color: #1e293b !important;
}
/* Select / dropdown (rows-per-page) */
.shell.light :deep(.p-select),
.shell.light :deep(.p-dropdown) {
    background: #ffffff !important;
    border-color: #e2e8f0 !important;
    color: #334155 !important;
}
.shell.light :deep(.p-select-label),
.shell.light :deep(.p-dropdown-label) { color: #334155 !important; }
/* Checkbox */
.shell.light :deep(.p-checkbox .p-checkbox-box) {
    background: #ffffff !important;
    border-color: #cbd5e1 !important;
}
.shell.light :deep(.p-checkbox.p-highlight .p-checkbox-box) {
    background: #2563eb !important;
    border-color: #2563eb !important;
}
/* Tabs inside CommonTable (List tab label) */
.shell.light :deep(.p-tabs),
.shell.light :deep(.p-tablist) {
    background: #f8fafc !important;
    border-color: #e2e8f0 !important;
}
.shell.light :deep(.p-tab) {
    color: #64748b !important;
    border-color: transparent !important;
    background: transparent !important;
}
.shell.light :deep(.p-tab.p-tab-active),
.shell.light :deep(.p-tab[aria-selected="true"]) {
    color: #b91c1c !important;
    border-color: #dc2626 !important;
}
.shell.light :deep(.p-tabpanels),
.shell.light :deep(.p-tabpanel) {
    background: #ffffff !important;
}
/* Sort icon */
.shell.light :deep(.p-sortable-column-icon),
.shell.light :deep(.p-datatable-sort-icon) { color: #94a3b8 !important; }
.shell.light :deep(.p-sortable-column.p-highlight .p-sortable-column-icon) { color: #1d4ed8 !important; }
/* Frozen column background */
.shell.light :deep(.p-datatable-frozen-column) { background: #f8fafc !important; }
/* Empty message */
.shell.light :deep(.p-datatable-emptymessage td) {
    background: #ffffff !important; color: #94a3b8 !important;
}

/* ─── Device card enhancements ───────────────────────────────────────── */

/* Stagger entrance animation */
.dcard { animation: dcardIn .4s ease both; }
@keyframes dcardIn {
    from { opacity: 0; transform: translateY(14px); }
    to   { opacity: 1; transform: translateY(0); }
}

/* Online cards: ambient glow breathes */
@keyframes ambientBreath { 0%,100% { opacity: .7; } 50% { opacity: 1; } }
.dcard.online .dcard-ambient { animation: ambientBreath 3.5s ease-in-out infinite; }

/* Action buttons: reveal on hover */
.dcard-acts {
    opacity: 0;
    transform: translateX(4px);
    transition: opacity .2s ease, transform .2s ease;
}
.dcard:hover .dcard-acts {
    opacity: 1;
    transform: translateX(0);
}

/* IMEI copy behaviour */
.dcard-imei {
    display: flex; align-items: center; gap: 5px;
    cursor: copy;
    transition: color .2s;
}
.dcard-imei:hover { color: #93c5fd; }
.dcard-imei--copied { color: #10b981 !important; }
.dcard-copy-icon {
    opacity: 0;
    transition: opacity .15s;
    flex-shrink: 0;
    color: #64748b;
}
.dcard-imei:hover .dcard-copy-icon { opacity: 1; }

/* Hover quick-action bar over ECG */
.dcard-ecg-wrap { position: relative; }
.dcard-qbar {
    position: absolute; inset: 0;
    display: flex; align-items: center; justify-content: center; gap: 6px;
    padding: 0 12px;
    background: rgba(6,11,24,.88);
    backdrop-filter: blur(8px);
    opacity: 0;
    pointer-events: none;
    transform: translateY(3px);
    transition: opacity .2s ease, transform .2s ease;
}
.dcard:hover .dcard-qbar {
    opacity: 1;
    pointer-events: auto;
    transform: translateY(0);
}
.dqb-btn {
    display: inline-flex; align-items: center; gap: 4px;
    padding: 4px 9px; border-radius: 5px;
    border: 1px solid rgba(255,255,255,.1);
    background: rgba(255,255,255,.05);
    color: #94a3b8;
    font-size: 10.5px; font-weight: 500;
    cursor: pointer;
    transition: background .15s, color .15s, border-color .15s;
    white-space: nowrap;
    font-family: inherit;
}
.dqb-btn:hover { background: rgba(255,255,255,.13); color: #e2e8f0; border-color: rgba(255,255,255,.2); }
.dqb-btn--ok { color: #10b981 !important; border-color: rgba(16,185,129,.3) !important; background: rgba(16,185,129,.08) !important; }
.dqb-btn--cmd:hover { color: #a78bfa; border-color: rgba(167,139,250,.3); background: rgba(139,92,246,.08); }

/* Last-contact footer (replaces metrics when no live data) */
.dcard-last-contact {
    display: flex; align-items: center; gap: 5px;
    border-top: 1px solid rgba(255,255,255,.05);
    padding: 9px 16px;
    color: #334155;
    font-size: 11px;
}
.dlc-time {
    margin-left: auto;
    font-family: 'DM Mono', monospace;
    font-size: 10.5px;
    color: #475569;
}
.dcard.faulty .dcard-last-contact { color: #7f1d1d; }
.dcard.faulty .dlc-time { color: #ef4444; }

/* Battery mini-bar in metrics footer */
.dcm-bat-bar {
    height: 3px; border-radius: 2px;
    background: rgba(255,255,255,.06);
    margin: 4px auto 0;
    width: 80%; overflow: hidden;
}
.dcm-bat-fill {
    height: 100%; border-radius: 2px;
    transition: width .4s ease, background .4s ease;
}

/* ─── Feature 1: Hero card status filter tabs ─────────────────────────── */
.hero-card { cursor: pointer; position: relative; overflow: hidden; }
.hero-card--active {
    box-shadow: 0 0 0 1.5px currentColor, 0 10px 26px rgba(0,0,0,.35) !important;
    transform: translateY(-3px) !important;
}
.hero-card--active .hero-card-icon { box-shadow: inset 0 1px 0 rgba(255,255,255,.15), 0 0 0 1px rgba(255,255,255,.06); }
.hero-card.total.hero-card--active   { box-shadow: 0 0 0 1.5px #3b82f6, 0 8px 24px rgba(194,14,26,.2) !important; }
.hero-card.online.hero-card--active  { box-shadow: 0 0 0 1.5px #10b981, 0 8px 24px rgba(16,185,129,.2) !important; }
.hero-card.warning.hero-card--active { box-shadow: 0 0 0 1.5px #f59e0b, 0 8px 24px rgba(245,158,11,.2) !important; }
.hero-card.offline.hero-card--active { box-shadow: 0 0 0 1.5px #94a3b8, 0 8px 24px rgba(148,163,184,.15) !important; }
.hero-card.faulty.hero-card--active  { box-shadow: 0 0 0 1.5px #ef4444, 0 8px 24px rgba(239,68,68,.2) !important; }
.hero-active-bar {
    position: absolute;
    bottom: 0; left: 0; right: 0;
    height: 3px;
    border-radius: 0 0 2px 2px;
    animation: heroBarIn .25s ease both;
}
@keyframes heroBarIn { from { transform: scaleX(0); opacity: 0; } to { transform: scaleX(1); opacity: 1; } }
.hero-card.total   .hero-active-bar { background: #3b82f6; }
.hero-card.online  .hero-active-bar { background: #10b981; }
.hero-card.warning .hero-active-bar { background: #f59e0b; }
.hero-card.offline .hero-active-bar { background: #94a3b8; }
.hero-card.faulty  .hero-active-bar { background: #ef4444; }

/* ─── Feature 2: Detail panel metrics icon grid ───────────────────────── */
.dp-metrics-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;
    padding: 0 16px 4px;
}
.dp-metric {
    background: rgba(255,255,255,.04);
    border: 1px solid rgba(255,255,255,.07);
    border-radius: 10px;
    padding: 10px 8px 8px;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 4px;
    transition: background .2s;
}
.dp-metric:hover { background: rgba(255,255,255,.07); }
.dp-metric-icon {
    width: 30px; height: 30px;
    border-radius: 8px;
    background: rgba(255,255,255,.06);
    display: flex; align-items: center; justify-content: center;
    color: #94a3b8;
    flex-shrink: 0;
}
.dp-metric-val {
    font-size: 13px;
    font-weight: 600;
    color: #e2e8f0;
    text-align: center;
    line-height: 1.2;
}
.dp-metric-val.ok   { color: #10b981; }
.dp-metric-val.warn { color: #f59e0b; }
.dp-metric-val.err  { color: #ef4444; }
.dp-metric-key {
    font-size: 10px;
    color: #64748b;
    text-align: center;
    letter-spacing: .3px;
    text-transform: uppercase;
}
/* span-2 coordinates tile */
.dp-metric[style*="span 2"] { grid-column: span 2; }

/* ─── Feature 3: Enhanced alerts feed ────────────────────────────────── */
.ra-count {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-width: 18px;
    height: 16px;
    padding: 0 5px;
    border-radius: 8px;
    background: rgba(239,68,68,.18);
    color: #ef4444;
    font-size: 10px;
    font-weight: 700;
    margin-left: 6px;
    vertical-align: middle;
}
.ra-refresh {
    display: flex; align-items: center; justify-content: center;
    width: 24px; height: 24px;
    border-radius: 6px;
    border: 1px solid rgba(255,255,255,.1);
    background: rgba(255,255,255,.04);
    color: #64748b;
    cursor: pointer;
    transition: background .15s, color .15s;
    flex-shrink: 0;
}
.ra-refresh:hover { background: rgba(255,255,255,.1); color: #cbd5e1; }
.ra-empty {
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    gap: 5px; padding: 24px 14px; text-align: center;
}
.ra-empty-title { font-size: 13px; font-weight: 700; color: #c8d8e8; }
.ra-empty-sub   { font-size: 12px; color: #8daabb; line-height: 1.55; }
.ra-item {
    display: flex;
    align-items: flex-start;
    gap: 9px;
    padding: 8px 14px;
    border-left: 2px solid var(--ra-c, #64748b);
    margin: 0 0 2px;
    transition: background .15s;
}
.ra-item:hover { background: rgba(255,255,255,.03); }
.ra-icon-wrap {
    width: 28px; height: 28px;
    border-radius: 7px;
    display: flex; align-items: center; justify-content: center;
    flex-shrink: 0;
    margin-top: 1px;
}
.ra-title {
    font-size: 13px;
    font-weight: 600;
    color: #e2e8f0;
    line-height: 1.3;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.ra-meta {
    font-size: 11px;
    color: #8daabb;
    margin-top: 2px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
/* Light mode overrides for new features */
.shell.light .dp-metric { background: rgba(0,0,0,.03); border-color: rgba(0,0,0,.08); }
.shell.light .dp-metric:hover { background: rgba(0,0,0,.06); }
.shell.light .dp-metric-icon { background: rgba(0,0,0,.05); color: #64748b; }
.shell.light .dp-metric-val { color: #1e293b; }
.shell.light .dp-metric-key { color: #94a3b8; }
.shell.light .ra-item:hover { background: rgba(0,0,0,.03); }
.shell.light .ra-title      { color: #1e293b; }
.shell.light .ra-meta       { color: #475569; }
.shell.light .ra-empty-title { color: #334155; }
.shell.light .ra-empty-sub   { color: #64748b; }
.shell.light .ra-refresh { border-color: rgba(0,0,0,.12); background: rgba(0,0,0,.04); }
.shell.light .ra-refresh:hover { background: rgba(0,0,0,.1); color: #334155; }

/* ═══════════════════════════════════════════════════════
   CONCEPT B  –  Centered Neon device cards
   ═══════════════════════════════════════════════════════ */
.dcb {
    display: flex; flex-direction: column;
    align-items: stretch; text-align: center;
    background: linear-gradient(160deg, #0c1428 0%, #090f1f 100%);
}

/* ── Icon section ─────────────────────────────── */
.dcb-icon-section {
    padding: 24px 0 16px;
    display: flex; align-items: center; justify-content: center;
}
.dcb-ring-wrap {
    position: relative; width: 86px; height: 86px;
    display: flex; align-items: center; justify-content: center;
}

/* Ping rings */
.dcb-ping {
    position: absolute; border-radius: 50%;
    border: 1px solid rgba(16,185,129,.4);
    animation: dcbPing 2.2s ease-out infinite;
}
.dcb-p1 { inset: -10px; }
.dcb-p2 { inset: -20px; animation-delay: .7s; }
@keyframes dcbPing {
    0%   { opacity: .7; transform: scale(.88); }
    100% { opacity: 0;  transform: scale(1.12); }
}
.dcard.warning  .dcb-ping,
.dcard.inactive .dcb-ping { border-color: rgba(245,158,11,.4); }
.dcard.faulty   .dcb-ping { border-color: rgba(239,68,68,.5); }

/* Central ring disc */
.dcb-ring {
    width: 86px; height: 86px; border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    position: relative; z-index: 1;
    border: 2px solid rgba(16,185,129,.35);
    background: rgba(16,185,129,.07);
    animation: dcbGlow 3s ease-in-out infinite;
    transition: border-color .3s, background .3s;
}
@keyframes dcbGlow {
    0%,100% { box-shadow: 0 0 14px rgba(16,185,129,.18); }
    50%      { box-shadow: 0 0 32px rgba(16,185,129,.42); }
}
.dcard.offline  .dcb-ring { border-color: rgba(148,163,184,.2); background: rgba(148,163,184,.04); animation: none; box-shadow: none; }
.dcard.inactive .dcb-ring { border-color: rgba(245,158,11,.32); background: rgba(245,158,11,.07); animation: dcbGlowAmber 3s ease-in-out infinite; }
.dcard.warning  .dcb-ring { border-color: rgba(245,158,11,.38); background: rgba(245,158,11,.08); animation: dcbGlowAmber 3s ease-in-out infinite; }
.dcard.faulty   .dcb-ring { border-color: rgba(239,68,68,.4);   background: rgba(239,68,68,.08);  animation: dcbGlowRed 1.4s ease-in-out infinite; }
@keyframes dcbGlowAmber { 0%,100%{box-shadow:0 0 12px rgba(245,158,11,.15)} 50%{box-shadow:0 0 28px rgba(245,158,11,.38)} }
@keyframes dcbGlowRed   { 0%,100%{box-shadow:0 0 10px rgba(239,68,68,.2)}  50%{box-shadow:0 0 26px rgba(239,68,68,.5)} }

.dcb-svg { width: 36px; height: 36px; color: #10b981; }
.dcard.offline  .dcb-svg { color: #475569; }
.dcard.inactive .dcb-svg,
.dcard.warning  .dcb-svg { color: #f59e0b; }
.dcard.faulty   .dcb-svg { color: #ef4444; }

/* Hover: ring scales up slightly */
.dcb:hover .dcb-ring { transform: scale(1.06); transition: transform .25s ease, border-color .3s, background .3s; }

/* ── Info block ───────────────────────────────── */
.dcb-body {
    padding: 0 14px 14px;
    display: flex; flex-direction: column; align-items: center; gap: 5px;
}
.dcb-imei {
    font-family: 'DM Mono', monospace; font-size: 12px; font-weight: 700;
    color: #f1f5f9; cursor: copy; max-width: 100%;
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
    transition: color .18s;
    letter-spacing: .01em;
}
.dcb-imei:hover         { color: #93c5fd; }
.dcb-imei--copied       { color: #10b981 !important; }
.dcb-typename { font-size: 10.5px; color: #475569; }
.dcb-chips {
    display: flex; flex-wrap: wrap; justify-content: center; gap: 5px;
    margin-top: 4px;
}
.dcb-chip {
    display: inline-flex; align-items: center; gap: 4px;
    padding: 2px 9px; border-radius: 999px; font-size: 9.5px; font-weight: 500;
}
.dcb-chip--vehicle   { background: rgba(139,92,246,.1); border: 1px solid rgba(139,92,246,.22); color: #a78bfa; }
.dcb-chip--unassigned{ background: rgba(255,255,255,.04); border: 1px solid rgba(255,255,255,.08); color: #475569; }
.dcb-chip--status    { font-weight: 600; font-size: 9px; letter-spacing: .05em; text-transform: uppercase;
                       background: rgba(148,163,184,.07); border: 1px solid rgba(148,163,184,.18); color: #475569; }
.dcb-chip--status.online   { background: rgba(16,185,129,.1);  border-color: rgba(16,185,129,.3);  color: #10b981; }
.dcb-chip--status.warning  { background: rgba(245,158,11,.1);  border-color: rgba(245,158,11,.3);  color: #f59e0b; }
.dcb-chip--status.inactive { background: rgba(245,158,11,.08); border-color: rgba(245,158,11,.22); color: #f59e0b; }
.dcb-chip--status.faulty   { background: rgba(239,68,68,.1);   border-color: rgba(239,68,68,.3);   color: #ef4444; }
.dcb-dot {
    width: 5px; height: 5px; border-radius: 50%; background: currentColor; flex-shrink: 0;
}
.dcb-dot.pulse { animation: dsDotPulse 1.4s ease-in-out infinite; }

/* ── ECG strip ────────────────────────────────── */
.dcb-ecg-wrap {
    position: relative; height: 32px; flex-shrink: 0;
    margin: 0 14px 0; border-radius: 6px;
    background: rgba(255,255,255,.025);
    display: flex; align-items: center; overflow: hidden;
}
.dcb-ecg { width: 100%; height: 24px; display: block; }
.dcb-ecg-path {
    stroke: #10b981; fill: none; stroke-width: 1.5;
    stroke-linecap: round; stroke-linejoin: round;
    stroke-dasharray: 500; stroke-dashoffset: 500;
    animation: ecgDraw 2.8s linear infinite;
    will-change: stroke-dashoffset, opacity;
}
.dcb-ecg-flat { width: 100%; height: 1px; background: rgba(255,255,255,.06); margin: auto; }
.dcb-ecg-flat.offline  { background: rgba(148,163,184,.12); }
.dcb-ecg-flat.faulty   { background: rgba(239,68,68,.25); animation: faultyFlash 1.5s ease-in-out infinite; }
.dcb-ecg-flat.inactive { background: rgba(245,158,11,.2); }

/* Hover action bar over ECG */
.dcb-qbar {
    position: absolute; inset: 0;
    display: flex; align-items: center; justify-content: center; gap: 5px;
    padding: 0 10px;
    background: rgba(6,11,24,.92); backdrop-filter: blur(8px);
    opacity: 0; pointer-events: none;
    transform: translateY(4px);
    transition: opacity .2s, transform .2s;
}
.dcb:hover .dcb-qbar { opacity: 1; pointer-events: auto; transform: translateY(0); }

/* ── Footer ───────────────────────────────────── */
.dcb-footer {
    border-top: 1px solid rgba(255,255,255,.05);
    margin-top: 10px;
}
.dcb-footer--metrics {
    display: flex; align-items: stretch;
}
.dcbm {
    flex: 1; padding: 9px 0; text-align: center;
    transition: background .15s;
}
.dcbm:hover { background: rgba(255,255,255,.03); }
.dcbm-val { font-size: 12px; font-weight: 700; color: #cbd5e1; font-family: 'DM Mono', monospace; line-height: 1; }
.dcbm-u   { font-size: 9px; font-weight: 400; color: #334155; }
.dcbm-key { font-size: 9px; text-transform: uppercase; letter-spacing: .07em; color: #334155; margin-top: 3px; }
.dcbm-sep { width: 1px; background: rgba(255,255,255,.05); flex-shrink: 0; margin: 7px 0; }
.dcbm-bar { height: 3px; border-radius: 2px; background: rgba(255,255,255,.06); margin: 4px auto 0; width: 70%; overflow: hidden; }
.dcbm-bar-fill { height: 100%; border-radius: 2px; transition: width .4s ease; }

.dcb-footer--contact {
    display: flex; align-items: center; gap: 5px;
    padding: 9px 14px; font-size: 11px; color: #334155;
}
.dcb-lc-time { margin-left: auto; font-family: 'DM Mono', monospace; font-size: 10.5px; color: #475569; }
.dcard.faulty .dcb-footer--contact { color: #7f1d1d; }
.dcard.faulty .dcb-lc-time         { color: #ef4444; }

/* Light mode */
.shell.light .dcb { background: #fff; }
.shell.light .dcb-imei { color: #1e293b; }
.shell.light .dcb-typename { color: #94a3b8; }
.shell.light .dcbm-val { color: #1e293b; }
.shell.light .dcb-footer--contact { color: #94a3b8; }

/* ── Offline duration badge ────────────────────── */
.dcb-offline-dur {
    display: flex; align-items: center; gap: 5px;
    padding: 6px 14px; font-size: 10px; font-weight: 600;
    color: #f87171; background: rgba(239,68,68,.07);
    letter-spacing: .02em;
}
.dcb-offline-dur svg { opacity: .7; flex-shrink: 0; }

/* ── Fleet Health Score ring ───────────────────── */
.hs-card { align-items: center; }
.hs-ring-wrap { position: relative; display: flex; align-items: center; justify-content: center; }
.hs-ring-wrap svg { filter: drop-shadow(0 2px 6px rgba(0,0,0,.25)); }
.hs-pct {
    position: absolute; font-family: 'JetBrains Mono', 'Courier New', monospace;
    font-size: 12px; font-weight: 700; line-height: 1; text-align: center; letter-spacing: -.2px;
}

/* ── Last refresh + auto-refresh ──────────────── */
.refresh-meta { display: flex; align-items: center; gap: 6px; }
.refresh-ts { font-size: 10px; color: #475569; }
.ar-btn {
    display: inline-flex; align-items: center; gap: 4px;
    padding: 3px 9px; border-radius: 20px; font-size: 10px; font-weight: 600;
    background: rgba(255,255,255,.04); border: 1px solid rgba(255,255,255,.1);
    color: #64748b; cursor: pointer; transition: all .18s;
}
.ar-btn:hover { border-color: rgba(59,130,246,.35); color: #60a5fa; background: rgba(59,130,246,.08); }
.ar-btn.active { color: #10b981; border-color: rgba(16,185,129,.3); background: rgba(16,185,129,.06); }

/* ── Export CSV button ─────────────────────────── */
.export-btn {
    display: inline-flex; align-items: center; gap: 5px;
    padding: 4px 12px; border-radius: 8px; font-size: 10.5px; font-weight: 600;
    background: rgba(59,130,246,.08); border: 1px solid rgba(59,130,246,.22);
    color: #60a5fa; cursor: pointer; transition: all .18s;
}
.export-btn:hover { background: rgba(59,130,246,.15); border-color: rgba(59,130,246,.4); transform: translateY(-1px); }
.export-btn svg { opacity: .8; }

/* ── History panel ─────────────────────────────── */
.hist-body {
    flex: 1; overflow-y: auto; padding: 14px 12px;
    display: flex; flex-direction: column;
}
.hist-body::-webkit-scrollbar { width: 3px; }
.hist-body::-webkit-scrollbar-thumb { background: rgba(255,255,255,.08); border-radius: 3px; }

.hist-loading {
    flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center;
    gap: 10px; color: #475569; font-size: 11px;
}
.hist-empty {
    flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center;
    gap: 8px; color: #334155; font-size: 11px;
}
.hist-empty svg { opacity: .3; }
.hist-error svg { opacity: 1; }
.hist-err-title  { font-size: 12px; font-weight: 700; color: #f87171; }
.hist-err-msg    { font-size: 10px; color: #64748b; max-width: 220px; text-align: center; line-height: 1.5; word-break: break-word; }
.hist-note-title { font-size: 12px; font-weight: 700; color: var(--text-3); }
.hist-note-msg   { font-size: 10px; color: var(--text-4); max-width: 240px; text-align: center; line-height: 1.5; }
.hist-note svg   { opacity: .25; }
/* "Device never seen" empty state */
.hist-never { gap: 10px; padding: 24px 16px; }
.hist-never-title { font-size: 13px; font-weight: 700; color: var(--text-2); }
.hist-never-msg {
    font-size: 10.5px; color: var(--text-4); text-align: center;
    line-height: 1.6; max-width: 260px;
}
.hist-never-steps {
    display: flex; flex-direction: column; gap: 6px; width: 100%; max-width: 280px;
    margin-top: 4px;
}
.hist-step {
    display: flex; align-items: flex-start; gap: 8px;
    font-size: 10px; color: var(--text-4); line-height: 1.5;
    padding: 5px 8px; background: var(--bg-2); border-radius: 7px;
}
.hist-step-n {
    flex-shrink: 0; width: 16px; height: 16px;
    background: var(--accent); color: #fff;
    border-radius: 50%; font-size: 9px; font-weight: 700;
    display: flex; align-items: center; justify-content: center;
}
/* History info note (shown above timeline when source = connectivity) */
.hist-info-note {
    display: flex; align-items: flex-start; gap: 6px;
    margin: 0 0 8px; padding: 7px 10px;
    background: #fef9c3; border-radius: 7px;
    font-size: 10px; color: #92400e; line-height: 1.5;
}
.light .hist-info-note { background: #fef9c3; color: #78350f; }
/* History source bar */
.hist-source-bar {
    display: flex; align-items: center; gap: 8px;
    padding: 6px 12px; margin-bottom: 6px;
    background: var(--bg-2); border-radius: 8px;
    font-size: 10px;
}
.hist-src-badge {
    display: inline-flex; align-items: center; gap: 4px;
    padding: 2px 8px; border-radius: 6px; font-weight: 600; font-size: 10px;
}
.hist-src-badge.local { background: #dcfce7; color: #16a34a; }
.hist-src-badge.aws   { background: #dbeafe; color: #2563eb; }
.light .hist-src-badge.local { background: #dcfce7; color: #15803d; }
.light .hist-src-badge.aws   { background: #dbeafe; color: #1d4ed8; }
.hist-retry-btn {
    display: inline-flex; align-items: center; gap: 5px;
    margin-top: 4px; padding: 5px 14px; border-radius: 8px; font-size: 11px; font-weight: 600;
    background: rgba(255,255,255,.05); border: 1px solid rgba(255,255,255,.1);
    color: #94a3b8; cursor: pointer; font-family: inherit; transition: all .15s;
}
.hist-retry-btn:hover { border-color: rgba(59,130,246,.4); color: #60a5fa; background: rgba(59,130,246,.08); }

.hist-timeline { display: flex; flex-direction: column; gap: 0; }

/* ── GPS Trip Cards ────────────────────────────────────── */
.trip-card {
    margin: 0 0 10px;
    border-radius: 10px;
    background: rgba(255,255,255,.04);
    border: 1px solid rgba(255,255,255,.09);
    padding: 12px 14px;
    animation: histIn .25s ease both;
    transition: background .15s;
}
.trip-card:hover { background: rgba(255,255,255,.07); }
.trip-card-head {
    display: flex; align-items: center; justify-content: space-between;
    margin-bottom: 7px;
}
.trip-id {
    font-family: 'DM Mono', monospace;
    font-size: 11px; font-weight: 700;
    color: #e2eaf2; letter-spacing: .06em;
}
.trip-badge {
    font-size: 9px; font-weight: 700; letter-spacing: .08em;
    padding: 2px 7px; border-radius: 20px;
    background: rgba(16,185,129,.12);
    border: 1px solid rgba(16,185,129,.3);
    color: #34d399;
}
.trip-time-row {
    display: flex; align-items: center; gap: 6px;
    margin-bottom: 4px;
}
.trip-ts {
    font-size: 12px; font-weight: 600; color: #c8d8e4;
}
.trip-duration {
    display: flex; align-items: center; gap: 5px;
    font-size: 11px; color: #8baab8; margin-bottom: 9px;
}
.trip-stats-row {
    display: flex; gap: 10px; margin-bottom: 10px;
    flex-wrap: wrap;
}
.trip-stat {
    display: inline-flex; align-items: center; gap: 4px;
    font-size: 11px; font-weight: 600; color: #93c5fd;
}
.trip-loc {
    display: flex; align-items: flex-start; gap: 8px;
    font-size: 11px; line-height: 1.45; color: #b8ccd8;
    margin-bottom: 5px;
}
.trip-loc:last-child { margin-bottom: 0; }
.trip-loc-dot {
    width: 10px; height: 10px; border-radius: 50%;
    flex-shrink: 0; margin-top: 2px;
}
.trip-loc-dot.start { background: #22c55e; }
.trip-loc-dot.end   { background: #f87171; }
/* Light mode */
.shell.light .trip-card { background: #f8fafc; border-color: #e2e8f0; }
.shell.light .trip-card:hover { background: #f1f5f9; }
.shell.light .trip-id { color: #0f172a; }
.shell.light .trip-ts { color: #334155; }
.shell.light .trip-stat { color: #2563eb; }
.shell.light .trip-loc { color: #475569; }
.shell.light .trip-duration { color: #64748b; }

@keyframes histIn {
    from { opacity: 0; transform: translateX(-8px); }
    to   { opacity: 1; transform: translateX(0); }
}
.hist-item {
    display: flex; gap: 10px; animation: histIn .22s ease both;
}
.hist-line-col {
    display: flex; flex-direction: column; align-items: center; flex-shrink: 0; width: 14px;
    padding-top: 3px;
}
.hist-dot {
    width: 9px; height: 9px; border-radius: 50%;
    background: rgba(59,130,246,.35); border: 2px solid rgba(59,130,246,.6);
    flex-shrink: 0; transition: background .2s;
}
.hist-dot.first { background: #3b82f6; border-color: #60a5fa; box-shadow: 0 0 8px rgba(59,130,246,.45); }
.hist-connector { flex: 1; width: 1px; background: rgba(255,255,255,.07); margin: 3px 0; min-height: 18px; }

.hist-content {
    flex: 1; background: rgba(255,255,255,.03); border: 1px solid rgba(255,255,255,.06);
    border-radius: 10px; padding: 9px 12px; margin-bottom: 8px;
    transition: background .15s;
}
.hist-content:hover { background: rgba(255,255,255,.05); }

.hist-top-row { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 5px; }
.hist-coords {
    display: flex; align-items: center; gap: 5px;
    font-family: 'DM Mono', monospace; font-size: 10px; color: #b8ccd8;
}
.hist-coords svg { opacity: .8; flex-shrink: 0; }
.hist-time { font-family: 'DM Mono', monospace; font-size: 10px; color: #b8ccd8; flex-shrink: 0; }

.hist-meta-row { display: flex; flex-wrap: wrap; gap: 4px; margin-bottom: 4px; }
.hist-badge {
    display: inline-flex; align-items: center; gap: 3px;
    font-size: 9.5px; font-weight: 600; padding: 2px 7px; border-radius: 20px;
    border: 1px solid rgba(255,255,255,.08); color: #64748b; background: rgba(255,255,255,.04);
}
.hist-badge.speed   { color: #60a5fa; border-color: rgba(59,130,246,.2); background: rgba(59,130,246,.07); }
.hist-badge.ign-on  { color: #34d399; border-color: rgba(16,185,129,.2); background: rgba(16,185,129,.07); }
.hist-badge.ign-off { color: #f87171; border-color: rgba(239,68,68,.2); background: rgba(239,68,68,.06); }
.hist-badge.batt    { color: #fbbf24; border-color: rgba(245,158,11,.2); background: rgba(245,158,11,.06); }
.hist-badge.gsm     { color: #a78bfa; border-color: rgba(139,92,246,.2); background: rgba(139,92,246,.07); }

.hist-date { font-size: 9px; color: #8baab8; margin-top: 2px; }

/* Light mode overrides */
.shell.light .hist-content { background: #f8fafc; border-color: #e2e8f0; }
.shell.light .hist-content:hover { background: #f1f5f9; }
.shell.light .hist-coords { color: #64748b; }
.shell.light .hist-time { color: #94a3b8; }
.shell.light .hist-dot { background: rgba(59,130,246,.25); border-color: rgba(59,130,246,.5); }
.shell.light .hist-connector { background: #e2e8f0; }
.shell.light .hist-empty { color: #94a3b8; }
.shell.light .dcb-offline-dur { color: #dc2626; background: rgba(239,68,68,.05); }
.shell.light .ar-btn { color: #94a3b8; border-color: #e2e8f0; background: #fff; }
.shell.light .ar-btn.active { color: #059669; border-color: rgba(5,150,105,.3); }
.shell.light .export-btn { color: #2563eb; border-color: rgba(37,99,235,.3); background: rgba(37,99,235,.05); }

/* ── Empty state panels ────────────────────────── */
@keyframes espIn { from { opacity: 0; transform: translateY(14px); } to { opacity: 1; transform: none; } }
.empty-state-panel {
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    gap: 10px; padding: 60px 40px; text-align: center;
    animation: espIn .35s cubic-bezier(.22,.68,0,1.1) both;
}
.esp-title { font-size: 15px; font-weight: 700; color: #94a3b8; }
.esp-sub   { font-size: 12px; color: #475569; line-height: 1.6; max-width: 320px; }
.esp-actions { display: flex; gap: 8px; margin-top: 6px; flex-wrap: wrap; justify-content: center; }
.esp-btn {
    display: inline-flex; align-items: center; gap: 6px;
    padding: 7px 16px; border-radius: 10px; font-size: 12px; font-weight: 600; cursor: pointer;
    background: rgba(255,255,255,.04); border: 1px solid rgba(255,255,255,.12);
    color: #94a3b8; transition: all .18s; font-family: inherit;
}
.esp-btn:hover { background: rgba(255,255,255,.08); color: #cbd5e1; transform: translateY(-1px); }
.esp-btn--primary {
    background: rgba(59,130,246,.1); border-color: rgba(59,130,246,.3);
    color: #60a5fa;
}
.esp-btn--primary:hover { background: rgba(59,130,246,.18); border-color: rgba(59,130,246,.5); color: #93c5fd; }
.shell.light .esp-title { color: #475569; }
.shell.light .esp-sub   { color: #94a3b8; }
.shell.light .esp-btn   { background: #fff; border-color: #e2e8f0; color: #64748b; }
.shell.light .esp-btn--primary { background: rgba(37,99,235,.07); border-color: rgba(37,99,235,.25); color: #2563eb; }

/* ── System Health Panel ───────────────────────── */
.status-pill--warn {
    background: rgba(245,158,11,.12) !important; border-color: rgba(245,158,11,.3) !important;
    color: #fbbf24 !important;
}
.status-pill-dot--warn { background: #f59e0b !important; }

.health-panel {
    position: absolute; top: calc(100% + 8px); right: 0;
    width: 320px; z-index: 999;
    background: #0d1425; border: 1px solid rgba(255,255,255,.1);
    border-radius: 14px; box-shadow: 0 24px 60px rgba(0,0,0,.7);
    overflow: hidden;
}
.hp-enter-active, .hp-leave-active { transition: opacity .18s, transform .18s; }
.hp-enter-from, .hp-leave-to { opacity: 0; transform: translateY(-6px) scale(.97); }

.hp-header {
    display: flex; align-items: center; justify-content: space-between;
    padding: 12px 16px 10px;
    border-bottom: 1px solid rgba(255,255,255,.07);
}
.hp-title { font-size: 12px; font-weight: 700; color: #cbd5e1; letter-spacing: .02em; }
.hp-refresh {
    background: none; border: 1px solid rgba(255,255,255,.1); border-radius: 6px;
    padding: 3px 7px; cursor: pointer; color: #64748b; display: flex; align-items: center;
    transition: all .15s;
}
.hp-refresh:hover { border-color: rgba(59,130,246,.35); color: #60a5fa; }
.hp-refresh:disabled { opacity: .4; cursor: default; }

.hp-checking {
    display: flex; align-items: center; gap: 10px;
    padding: 20px 16px; font-size: 11.5px; color: #475569;
}
.hp-checks { padding: 8px 0; }
.hp-row {
    display: grid; grid-template-columns: 10px 1fr 1fr auto;
    align-items: center; gap: 8px;
    padding: 9px 16px; transition: background .14s;
}
.hp-row:hover { background: rgba(255,255,255,.03); }
.hp-dot { width: 7px; height: 7px; border-radius: 50%; flex-shrink: 0; }
.hp-dot.ok   { background: #10b981; box-shadow: 0 0 6px rgba(16,185,129,.5); }
.hp-dot.fail { background: #ef4444; box-shadow: 0 0 6px rgba(239,68,68,.5); animation: tsDot .9s ease infinite; }
.hp-svc  { font-size: 11.5px; font-weight: 600; color: #94a3b8; }
.hp-note { font-size: 10px; color: #475569; text-align: center; }
.hp-lat  { font-family: 'DM Mono', monospace; font-size: 11px; font-weight: 600; }
.hp-lat.ok   { color: #10b981; }
.hp-lat.fail { color: #ef4444; }
.hp-footer {
    padding: 8px 16px 10px; font-size: 9.5px; color: #1e293b;
    border-top: 1px solid rgba(255,255,255,.05); text-align: right;
}
.shell.light .health-panel { background: #fff; border-color: #e2e8f0; box-shadow: 0 20px 50px rgba(0,0,0,.15); }
.shell.light .hp-title { color: #1e293b; }
.shell.light .hp-svc   { color: #475569; }
.shell.light .hp-note  { color: #94a3b8; }
.shell.light .hp-footer { color: #94a3b8; border-top-color: #f1f5f9; }
.shell.light .hp-row:hover { background: #f8fafc; }
.shell.light .hp-refresh { border-color: #e2e8f0; color: #94a3b8; }
.shell.light .hp-refresh:hover { border-color: rgba(37,99,235,.3); color: #2563eb; }

/* ── Bulk Upload dropdown ──────────────────────── */
.bu-wrap { position: relative; }
.bu-trigger { display: inline-flex; align-items: center; }
.bu-dropdown {
    position: absolute; top: calc(100% + 6px); right: 0; z-index: 500;
    background: #0d1424; border: 1px solid rgba(255,255,255,.1);
    border-radius: 14px; padding: 6px; min-width: 220px;
    box-shadow: 0 20px 60px rgba(0,0,0,.6), 0 0 0 1px rgba(255,255,255,.03) inset;
    animation: bu-dd-in .16s cubic-bezier(.22,.68,0,1.15) both;
}
@keyframes bu-dd-in {
    from { opacity: 0; transform: translateY(-6px) scale(.97); }
    to   { opacity: 1; transform: none; }
}
.bu-dd-enter-active { animation: bu-dd-in .16s cubic-bezier(.22,.68,0,1.15) both; }
.bu-dd-leave-active { animation: bu-dd-in .12s cubic-bezier(.22,.68,0,1.15) reverse both; }
.bu-item {
    display: flex; align-items: center; gap: 11px;
    width: 100%; padding: 9px 10px; border-radius: 10px;
    background: none; border: none; cursor: pointer; text-align: left;
    transition: background .15s;
}
.bu-item:hover { background: rgba(255,255,255,.05); }
.bu-item-icon {
    width: 32px; height: 32px; border-radius: 9px; flex-shrink: 0;
    display: flex; align-items: center; justify-content: center;
}
.bu-item-icon--blue   { background: rgba(59,130,246,.15); color: #60a5fa; }
.bu-item-icon--green  { background: rgba(16,185,129,.15); color: #34d399; }
.bu-item-icon--amber  { background: rgba(245,158,11,.15); color: #fbbf24; }
.bu-item-label { font-size: 12px; font-weight: 600; color: #e2e8f0; }
.bu-item-desc  { font-size: 10.5px; color: #475569; margin-top: 1px; }
.bu-divider { height: 1px; background: rgba(255,255,255,.06); margin: 4px 4px; }

/* ── Import History Modal ──────────────────────── */
.ih-empty {
    display: flex; flex-direction: column; align-items: center;
    padding: 40px 24px; gap: 8px; text-align: center;
}
.ih-empty-title { font-size: 14px; font-weight: 700; color: #94a3b8; }
.ih-empty-sub   { font-size: 12px; color: #475569; max-width: 260px; }
.ih-list { display: flex; flex-direction: column; gap: 0; max-height: 400px; overflow-y: auto; padding: 8px 16px 16px; }
.ih-row {
    display: flex; align-items: center; justify-content: space-between; gap: 12px;
    padding: 12px 14px; border-radius: 12px; transition: background .14s;
}
.ih-row:hover { background: rgba(255,255,255,.03); }
.ih-row + .ih-row { border-top: 1px solid rgba(255,255,255,.05); border-radius: 0; }
.ih-row + .ih-row:hover { border-radius: 12px; }
.ih-row-left { display: flex; align-items: center; gap: 10px; min-width: 0; }
.ih-icon {
    width: 30px; height: 30px; border-radius: 8px; flex-shrink: 0;
    display: flex; align-items: center; justify-content: center;
}
.ih-icon--ok   { background: rgba(16,185,129,.15); color: #34d399; }
.ih-icon--fail { background: rgba(239,68,68,.12); color: #f87171; }
.ih-icon--warn { background: rgba(245,158,11,.12); color: #fbbf24; }
.ih-row-info   { min-width: 0; }
.ih-row-filename { font-size: 12px; font-weight: 600; color: #cbd5e1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 200px; }
.ih-row-date     { font-size: 10.5px; color: #475569; margin-top: 2px; }
.ih-row-right    { display: flex; align-items: center; gap: 5px; flex-shrink: 0; }
.ih-badge {
    display: inline-block; padding: 2px 8px; border-radius: 20px; font-size: 9.5px; font-weight: 600;
}
.ih-badge--ok    { background: rgba(16,185,129,.14); color: #34d399; }
.ih-badge--fail  { background: rgba(239,68,68,.12); color: #f87171; }
.ih-badge--total { background: rgba(255,255,255,.07); color: #64748b; }

/* light mode */
.shell.light .bu-dropdown { background: #fff; border-color: #e2e8f0; box-shadow: 0 20px 50px rgba(0,0,0,.15); }
.shell.light .bu-item:hover { background: #f8fafc; }
.shell.light .bu-item-label { color: #0f172a; }
.shell.light .bu-item-desc  { color: #94a3b8; }
.shell.light .bu-divider    { background: #f1f5f9; }
.shell.light .ih-row:hover  { background: #f8fafc; }
.shell.light .ih-row + .ih-row { border-top-color: #f1f5f9; }
.shell.light .ih-row-filename { color: #1e293b; }
.shell.light .ih-row-date     { color: #94a3b8; }
.shell.light .ih-empty-title  { color: #475569; }
.shell.light .ih-empty-sub    { color: #94a3b8; }

/* ── Bulk Select toolbar button ────────────────── */
.bulk-sel-btn {
    display: inline-flex; align-items: center; gap: 5px;
    padding: 4px 11px; border-radius: 8px; font-size: 10.5px; font-weight: 600;
    background: rgba(255,255,255,.04); border: 1px solid rgba(255,255,255,.1);
    color: #64748b; cursor: pointer; transition: all .18s; font-family: inherit;
}
.bulk-sel-btn:hover { border-color: rgba(59,130,246,.35); color: #60a5fa; background: rgba(59,130,246,.07); }
.bulk-sel-btn.active { color: #f59e0b; border-color: rgba(245,158,11,.35); background: rgba(245,158,11,.08); }

/* ── Bulk action bar ───────────────────────────── */
.bulk-bar {
    display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px;
    padding: 10px 20px;
    background: rgba(245,158,11,.07); border-bottom: 1px solid rgba(245,158,11,.2);
    flex-shrink: 0;
}
.bulk-bar-enter-active, .bulk-bar-leave-active { transition: max-height .22s ease, opacity .18s; overflow: hidden; max-height: 60px; }
.bulk-bar-enter-from, .bulk-bar-leave-to { max-height: 0; opacity: 0; }
.bulk-bar-left  { display: flex; align-items: center; gap: 10px; }
.bulk-bar-actions { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.bulk-count { font-size: 12px; font-weight: 700; color: #fbbf24; }
.bulk-action-btn {
    display: inline-flex; align-items: center; gap: 5px;
    padding: 5px 13px; border-radius: 8px; font-size: 11px; font-weight: 600;
    background: rgba(59,130,246,.1); border: 1px solid rgba(59,130,246,.3);
    color: #60a5fa; cursor: pointer; transition: all .18s; font-family: inherit;
}
.bulk-action-btn:hover { background: rgba(59,130,246,.18); border-color: rgba(59,130,246,.5); transform: translateY(-1px); }
.bulk-action-btn--ghost { background: transparent; border-color: rgba(255,255,255,.12); color: #475569; }
.bulk-action-btn--ghost:hover { background: rgba(255,255,255,.06); color: #94a3b8; }

/* Bulk checkbox */
.bchk {
    width: 16px; height: 16px; border-radius: 5px; border: 2px solid rgba(255,255,255,.25);
    background: rgba(255,255,255,.04); display: flex; align-items: center; justify-content: center;
    transition: all .14s; flex-shrink: 0; cursor: pointer;
}
.bchk.checked  { background: #3b82f6; border-color: #3b82f6; }
.bchk.partial  { background: rgba(245,158,11,.15); border-color: #f59e0b; }
.bchk-dash { width: 8px; height: 2px; background: #f59e0b; border-radius: 1px; }
.bulk-sel-all { cursor: pointer; display: flex; align-items: center; }

/* Card selected state */
.dcard--selected { border-color: rgba(59,130,246,.6) !important; box-shadow: 0 0 0 2px rgba(59,130,246,.2), 0 8px 24px rgba(0,0,0,.4); }
.dcard-sel-cb {
    position: absolute; top: 8px; left: 8px; z-index: 10;
}

/* ── Bulk Modals ───────────────────────────────── */
.bulk-modal {
    background: var(--ink-2, #080d1a); border: 1px solid rgba(255,255,255,.1);
    border-radius: 16px; width: 520px; max-height: 80vh;
    display: flex; flex-direction: column; box-shadow: 0 32px 80px rgba(0,0,0,.7);
    animation: modal-in .18s cubic-bezier(.34,1.56,.64,1);
}
.bulk-modal--wide { width: 720px; }
.bm-header {
    display: flex; align-items: flex-start; justify-content: space-between;
    padding: 20px 24px 14px; border-bottom: 1px solid rgba(255,255,255,.07);
}
.bm-title { font-size: 15px; font-weight: 700; color: #f1f5f9; }
.bm-sub   { font-size: 11.5px; color: #475569; margin-top: 3px; }
.bm-body  { flex: 1; overflow-y: auto; padding: 16px 24px; display: flex; flex-direction: column; gap: 14px; }
.bm-body::-webkit-scrollbar { width: 4px; }
.bm-body::-webkit-scrollbar-thumb { background: rgba(255,255,255,.08); border-radius: 4px; }
.bm-footer {
    padding: 14px 24px 18px; display: flex; justify-content: flex-end; gap: 10px;
    border-top: 1px solid rgba(255,255,255,.07);
}
.bm-label { font-size: 11px; font-weight: 600; color: #64748b; letter-spacing: .04em; text-transform: uppercase; margin-bottom: 8px; display: block; }
.bm-cmd-grid { display: flex; flex-wrap: wrap; gap: 6px; }
.bm-cmd-chip {
    padding: 5px 14px; border-radius: 20px; font-size: 11.5px; font-weight: 600;
    background: rgba(255,255,255,.04); border: 1px solid rgba(255,255,255,.1);
    color: #64748b; cursor: pointer; transition: all .15s; font-family: inherit;
}
.bm-cmd-chip:hover { border-color: rgba(59,130,246,.35); color: #60a5fa; }
.bm-cmd-chip.active { background: rgba(59,130,246,.14); border-color: rgba(59,130,246,.45); color: #93c5fd; }
.bm-cmd-chip.danger { color: #f87171; border-color: rgba(239,68,68,.2); background: rgba(239,68,68,.05); }
.bm-cmd-chip.danger.active { background: rgba(239,68,68,.14); border-color: rgba(239,68,68,.5); }
.bm-cmd-chip.success { color: #34d399; border-color: rgba(16,185,129,.2); background: rgba(16,185,129,.05); }
.bm-cmd-chip.success.active { background: rgba(16,185,129,.14); border-color: rgba(16,185,129,.5); }

.bm-progress-list { display: flex; flex-direction: column; gap: 3px; max-height: 260px; overflow-y: auto; }
.bm-progress-list::-webkit-scrollbar { width: 3px; }
.bm-progress-list::-webkit-scrollbar-thumb { background: rgba(255,255,255,.08); border-radius: 3px; }
.bm-row {
    display: flex; align-items: center; justify-content: space-between;
    padding: 7px 10px; border-radius: 8px; background: rgba(255,255,255,.02);
    border: 1px solid rgba(255,255,255,.05);
}
.bm-row-imei { font-family: 'DM Mono', monospace; font-size: 11px; color: #94a3b8; }
.bm-row-status {
    display: flex; align-items: center; gap: 5px;
    font-size: 10.5px; font-weight: 600;
    color: #475569;
}
.bm-row-status.ok   { color: #10b981; }
.bm-row-status.fail { color: #ef4444; }
.bm-row-dot { width: 6px; height: 6px; border-radius: 50%; background: rgba(255,255,255,.15); }
.bm-spin {
    width: 10px; height: 10px; border: 1.5px solid rgba(255,255,255,.15);
    border-top-color: #60a5fa; border-radius: 50%; animation: spin .7s linear infinite;
}
.bm-done-banner {
    padding: 12px 16px; border-radius: 10px;
    background: rgba(16,185,129,.09); border: 1px solid rgba(16,185,129,.25);
    color: #34d399; font-size: 12px; font-weight: 600;
}

/* ── CSV Import ────────────────────────────────── */
.csv-upload-zone {
    border: 2px dashed rgba(255,255,255,.1); border-radius: 14px;
    padding: 40px 24px; text-align: center; cursor: pointer;
    display: flex; flex-direction: column; align-items: center; gap: 8px;
    transition: border-color .18s, background .18s;
}
.csv-upload-zone:hover { border-color: rgba(59,130,246,.4); background: rgba(59,130,246,.04); }
.csv-upload-title { font-size: 13.5px; font-weight: 700; color: #94a3b8; }
.csv-upload-hint  { font-size: 11px; color: #475569; }
.csv-upload-hint code { background: rgba(255,255,255,.06); padding: 1px 6px; border-radius: 4px; font-family: 'DM Mono', monospace; font-size: 10.5px; }
.csv-upload-actions { margin-top: 4px; }
.csv-parse-error { color: #f87171; font-size: 11px; margin-top: 6px; }

.csv-preview { display: flex; flex-direction: column; gap: 8px; }
.csv-preview-head {
    display: flex; align-items: center; justify-content: space-between;
    font-size: 11.5px; color: #64748b;
}
.csv-table-wrap { overflow-x: auto; border-radius: 10px; border: 1px solid rgba(255,255,255,.07); }
.csv-table { width: 100%; border-collapse: collapse; font-size: 11px; }
.csv-table th {
    padding: 8px 12px; text-align: left; font-size: 10px; font-weight: 600;
    text-transform: uppercase; letter-spacing: .06em; color: #475569;
    background: rgba(255,255,255,.03); border-bottom: 1px solid rgba(255,255,255,.07);
}
.csv-table td { padding: 7px 12px; border-bottom: 1px solid rgba(255,255,255,.04); color: #94a3b8; vertical-align: middle; }
.csv-row-err td { background: rgba(239,68,68,.04); }
.csv-row-ok  td { background: rgba(16,185,129,.04); }
.csv-row-fail td { background: rgba(239,68,68,.06); }
.csv-badge {
    display: inline-block; padding: 2px 8px; border-radius: 20px; font-size: 9.5px; font-weight: 600;
}
.csv-badge.ok      { background: rgba(16,185,129,.14); color: #34d399; }
.csv-badge.err     { background: rgba(239,68,68,.12); color: #f87171; }
.csv-badge.pending { background: rgba(255,255,255,.06); color: #64748b; }

/* Light mode */
.shell.light .bulk-bar { background: rgba(245,158,11,.06); border-color: rgba(245,158,11,.25); }
.shell.light .bulk-modal { background: #fff; border-color: #e2e8f0; }
.shell.light .bm-title { color: #0f172a; }
.shell.light .bm-row { background: #f8fafc; border-color: #e2e8f0; }
.shell.light .bm-row-imei { color: #475569; }
.shell.light .csv-table th { background: #f1f5f9; color: #64748b; border-color: #e2e8f0; }
.shell.light .csv-table td { color: #475569; border-color: #f1f5f9; }
.shell.light .csv-upload-zone { border-color: #e2e8f0; }
.shell.light .csv-upload-zone:hover { border-color: rgba(37,99,235,.4); background: rgba(37,99,235,.03); }
.shell.light .csv-upload-title { color: #475569; }
.shell.light .bulk-sel-btn { background: #fff; border-color: #e2e8f0; color: #64748b; }
.shell.light .bchk { border-color: #cbd5e1; background: #fff; }
.shell.light .dcard--selected { box-shadow: 0 0 0 2px rgba(37,99,235,.25), 0 8px 24px rgba(0,0,0,.1); }

/* ── Light mode — unified modal system ─────────────────────────────── */
.shell.light .md-overlay { background: rgba(15,23,42,.55); }
.shell.light .md {
    background: #fff;
    border-color: #e2e8f0;
    box-shadow: 0 24px 80px rgba(0,0,0,.18), 0 0 0 1px rgba(0,0,0,.04) inset;
}
.shell.light .md-hero {
    background: linear-gradient(135deg, rgba(59,130,246,.08) 0%, transparent 70%);
    border-bottom-color: #e2e8f0;
}
.shell.light .md-hero--amber {
    background: linear-gradient(135deg, rgba(245,158,11,.08) 0%, transparent 70%);
}
.shell.light .md-hero--purple {
    background: linear-gradient(135deg, rgba(139,92,246,.08) 0%, transparent 70%);
}
.shell.light .md-hero--green {
    background: linear-gradient(135deg, rgba(16,185,129,.08) 0%, transparent 70%);
}
.shell.light .md-hero--blue {
    background: linear-gradient(135deg, rgba(59,130,246,.08) 0%, transparent 70%);
}
.shell.light .md-hero-icon {
    background: rgba(59,130,246,.1);
    border-color: rgba(59,130,246,.2);
}
.shell.light .md-hero--amber .md-hero-icon { background: rgba(245,158,11,.1); border-color: rgba(245,158,11,.2); }
.shell.light .md-hero--purple .md-hero-icon { background: rgba(139,92,246,.1); border-color: rgba(139,92,246,.2); }
.shell.light .md-hero--green .md-hero-icon { background: rgba(16,185,129,.1); border-color: rgba(16,185,129,.2); }
.shell.light .md-hero-title { color: #0f172a; }
.shell.light .md-hero-sub   { color: #64748b; }
.shell.light .md-close { color: #94a3b8; }
.shell.light .md-close:hover { background: #f1f5f9; color: #475569; }
.shell.light .md-body { border-bottom-color: #e2e8f0; }
.shell.light .md-label { color: #475569; }
.shell.light .req { color: #ef4444; }
.shell.light .md-input-icon { color: #94a3b8; }
.shell.light .md-input,
.shell.light .md-select {
    background: #f8fafc;
    border-color: #e2e8f0;
    color: #0f172a;
}
.shell.light .md-input:focus,
.shell.light .md-select:focus {
    border-color: #3b82f6;
    background: #fff;
    box-shadow: 0 0 0 3px rgba(59,130,246,.12);
}
.shell.light .md-input::placeholder { color: #94a3b8; }
.shell.light .md-select option { background: #fff; color: #0f172a; }
.shell.light .md-info-strip {
    background: rgba(59,130,246,.06);
    border-color: rgba(59,130,246,.2);
    color: #2563eb;
}
.shell.light .md-section-label { color: #475569; }
.shell.light .md-chip {
    background: #f1f5f9;
    border-color: #e2e8f0;
    color: #475569;
}
.shell.light .md-chip:hover { border-color: #3b82f6; color: #2563eb; background: rgba(59,130,246,.06); }
.shell.light .md-chip.active { background: rgba(59,130,246,.1); border-color: rgba(59,130,246,.35); color: #2563eb; }
.shell.light .md-prog-row {
    background: #f8fafc;
    border-color: #e2e8f0;
}
.shell.light .md-prog-imei { color: #475569; }
.shell.light .md-prog-vehicle { color: #94a3b8; }
.shell.light .md-done-banner {
    background: rgba(16,185,129,.08);
    border-color: rgba(16,185,129,.25);
    color: #059669;
}
.shell.light .md-footer { background: #f8fafc; }
.shell.light .md-btn--ghost {
    background: #fff;
    border-color: #e2e8f0;
    color: #475569;
}
.shell.light .md-btn--ghost:hover { border-color: #3b82f6; color: #2563eb; }
.shell.light .md-btn--primary { /* keep gradient, just tweak shadow */ box-shadow: 0 4px 14px rgba(37,99,235,.3); }
/* CSV upload zone light */
.shell.light .csv-table-wrap { border-color: #e2e8f0; }

/* ═══════════════════════════════════════════════════════════
   DIAGNOSTICS PANEL
   ═══════════════════════════════════════════════════════════ */
.diag-panel { padding: 0; }
.diag-body {
    display: flex;
    flex-direction: column;
    gap: 0;
    padding: 8px 0 24px;
    overflow-y: auto;
    height: 100%;
}

/* ── Group label ── */
.diag-group { margin-bottom: 4px; }
.diag-group-label {
    font-size: 10px;
    font-weight: 800;
    letter-spacing: .1em;
    text-transform: uppercase;
    color: #60a5fa;                /* blue accent — clearly a section header */
    padding: 16px 18px 6px;
    border-top: 1px solid rgba(255,255,255,.1);
}
.diag-group:first-child .diag-group-label { border-top: none; padding-top: 8px; }

/* ── Command row ── */
.diag-cmd-row {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    padding: 10px 18px 10px 18px;
    border-bottom: 1px solid var(--border);
    transition: background .15s;
}
.diag-cmd-row:hover { background: rgba(255,255,255,.05); }
.diag-cmd-row--danger { border-left: 2px solid rgba(239,68,68,.5); }
.diag-cmd-row--danger:hover { background: rgba(239,68,68,.06); }

.diag-cmd-info { flex: 1; min-width: 0; }

.diag-cmd-label {
    font-size: 13px;
    font-weight: 700;
    color: #ffffff;               /* pure white — maximum contrast */
    margin-bottom: 4px;
    line-height: 1.3;
}
.diag-cmd-row--danger .diag-cmd-label { color: #fca5a5; }

.diag-cmd-desc {
    font-size: 11.5px;
    font-weight: 400;
    color: #8baab8;               /* clearly dimmer than the white label */
    line-height: 1.55;
    margin-bottom: 4px;
}

.diag-cmd-sms {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    font-size: 10.5px;
    color: #6b8ea6;               /* dimmest — tertiary info */
    margin-top: 4px;
    margin-bottom: 2px;
}
.diag-cmd-sms code {
    background: rgba(255,255,255,.07);
    border: 1px solid var(--border);
    border-radius: 4px;
    padding: 1px 5px;
    font-size: 10px;
    font-family: 'JetBrains Mono', 'Fira Code', monospace;
    color: var(--blue-light, #93c5fd);
    letter-spacing: .02em;
}
.shell.light .diag-cmd-sms code {
    background: #f0f4ff;
    border-color: #c7d7f8;
    color: #2563eb;
}

/* ── Param inputs (shown when Run clicked first time on cmd with params) ── */
.diag-params {
    margin-top: 8px;
    display: flex;
    flex-direction: column;
    gap: 6px;
    animation: diagParamsIn .15s ease both;
}
@keyframes diagParamsIn { from { opacity: 0; transform: translateY(-4px); } to { opacity: 1; transform: none; } }

.diag-param-row { display: flex; align-items: center; gap: 8px; }
.diag-param-label {
    font-size: 10.5px;
    color: #b8c8d8;
    min-width: 60px;
    text-transform: capitalize;
}
.diag-param-input {
    flex: 1;
    background: var(--input-bg, rgba(255,255,255,.06));
    border: 1px solid var(--border);
    border-radius: 6px;
    color: var(--text-1);
    font-size: 11.5px;
    padding: 5px 9px;
    outline: none;
    transition: border-color .15s;
    font-family: 'JetBrains Mono', monospace;
}
.diag-param-input:focus { border-color: var(--blue); }
.shell.light .diag-param-input { background: #f8fafc; border-color: #e2e8f0; }

/* ── Result row ── */
.diag-result {
    display: flex;
    align-items: flex-start;
    gap: 6px;
    margin-top: 7px;
    padding: 6px 10px;
    border-radius: 6px;
    font-size: 11px;
    line-height: 1.5;
    animation: diagResIn .2s ease both;
    word-break: break-all;
}
@keyframes diagResIn { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: none; } }

.diag-result--ok {
    background: rgba(16,185,129,.08);
    border: 1px solid rgba(16,185,129,.2);
    color: #34d399;
}
.diag-result--err {
    background: rgba(239,68,68,.08);
    border: 1px solid rgba(239,68,68,.22);
    color: #f87171;
}
.diag-result--waiting {
    background: rgba(59,130,246,.06);
    border: 1px solid rgba(59,130,246,.2);
    color: var(--blue);
}
.diag-result--waiting span { color: var(--text-3); }
.diag-result svg { flex-shrink: 0; margin-top: 1px; }
.diag-result span { color: var(--text-2); }
.diag-result--ok span { color: #a7f3d0; }
.diag-result--err span { color: #fca5a5; }
.shell.light .diag-result--ok { background: #ecfdf5; border-color: #6ee7b7; color: #059669; }
.shell.light .diag-result--ok span { color: #047857; }
.shell.light .diag-result--err { background: #fef2f2; border-color: #fca5a5; color: #dc2626; }
.shell.light .diag-result--err span { color: #b91c1c; }

/* ── Run button ── */
.diag-run-btn {
    flex-shrink: 0;
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 5px 12px;
    border-radius: 7px;
    border: 1px solid rgba(255,255,255,.18);
    background: rgba(255,255,255,.08);
    color: #e2eaf2;
    font-size: 11.5px;
    font-weight: 500;
    cursor: pointer;
    transition: background .15s, border-color .15s, color .15s, opacity .15s;
    white-space: nowrap;
    margin-top: 1px;
}
.diag-run-btn:hover:not(:disabled) {
    background: rgba(59,130,246,.15);
    border-color: rgba(59,130,246,.4);
    color: var(--blue);
}
.diag-run-btn:disabled { opacity: .45; cursor: not-allowed; }
.diag-run-btn--danger {
    border-color: rgba(239,68,68,.35);
    color: #f87171;
}
.diag-run-btn--danger:hover:not(:disabled) {
    background: rgba(239,68,68,.12);
    border-color: rgba(239,68,68,.5);
    color: #fca5a5;
}
.diag-run-btn--running {
    background: rgba(59,130,246,.1);
    border-color: rgba(59,130,246,.35);
    color: var(--blue);
}
.shell.light .diag-run-btn { background: #f8fafc; border-color: #e2e8f0; color: #475569; }
.shell.light .diag-run-btn:hover:not(:disabled) { background: #eff6ff; border-color: #93c5fd; color: #2563eb; }
.shell.light .diag-run-btn--danger { color: #dc2626; border-color: rgba(220,38,38,.3); }
.shell.light .diag-run-btn--danger:hover:not(:disabled) { background: #fef2f2; border-color: rgba(220,38,38,.5); }

/* ── Reference footer ── */
.diag-ref {
    margin: 12px 18px 0;
    padding: 10px 12px;
    border-radius: 8px;
    background: rgba(255,255,255,.03);
    border: 1px solid var(--border);
}
.diag-ref-title {
    display: flex;
    align-items: center;
    gap: 6px;
    font-size: 10.5px;
    color: #b8c8d8;
    line-height: 1.5;
}
.shell.light .diag-ref { background: #f8fafc; border-color: #e2e8f0; }
.shell.light .diag-group-label { color: #2563eb; }           /* blue in light too */
.shell.light .diag-cmd-label   { color: #0f172a; }           /* near-black heading */
.shell.light .diag-cmd-desc    { color: #475569; }           /* medium gray body */
.shell.light .diag-cmd-sms     { color: #64748b; }           /* dim tertiary */
.shell.light .diag-ref-title   { color: #64748b; }
.shell.light .diag-param-label { color: #475569; }
.shell.light .diag-run-btn     { background: #f1f5f9; border-color: #cbd5e1; color: #334155; }

/* ── HHD E-Lock Troubleshooting Guide ── */
.diag-ts-header {
    display: flex;
    align-items: center;
    gap: 7px;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: .08em;
    color: #60a5fa;               /* same blue as section headers */
    padding: 18px 18px 4px;
    text-transform: uppercase;
    border-top: 1px solid rgba(255,255,255,.1);
    margin-top: 8px;
}
.diag-ts-subtitle {
    font-size: 11px;
    color: #8baab8;
    padding: 0 18px 10px;
}
.diag-ts-section {
    border-top: 1px solid rgba(255,255,255,.07);
}
.diag-ts-toggle {
    width: 100%;
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 10px 18px;
    background: none;
    border: none;
    cursor: pointer;
    font-size: 12.5px;
    font-weight: 600;
    color: #e2eaf2;               /* explicit bright — not var() */
    text-align: left;
    transition: background .15s, color .15s;
}
.diag-ts-toggle:hover { background: rgba(99,102,241,.06); color: #ffffff; }
.diag-ts-toggle--open { color: #60a5fa; background: rgba(59,130,246,.06); }
.diag-ts-chevron {
    margin-left: auto;
    flex-shrink: 0;
    transition: transform .2s;
    opacity: .7;
}
.diag-ts-toggle--open .diag-ts-chevron { transform: rotate(180deg); opacity: 1; }
.diag-ts-body {
    padding: 0 18px 12px;
}
.diag-ts-issue { margin-bottom: 14px; }
.diag-ts-issue:last-child { margin-bottom: 0; }
.diag-ts-issue-title {
    font-size: 12px;
    font-weight: 700;
    color: #ffffff;               /* white — sub-heading */
    margin-bottom: 6px;
    border-left: 3px solid #60a5fa;
    padding-left: 8px;
}
.diag-ts-steps {
    margin: 0 0 6px 0;
    padding-left: 18px;
}
.diag-ts-steps li {
    font-size: 11.5px;
    color: #cdd8e3;               /* readable body text */
    line-height: 1.6;
    margin-bottom: 3px;
}
.diag-ts-tip {
    display: flex;
    align-items: flex-start;
    gap: 6px;
    font-size: 11px;
    color: #d97706;
    background: rgba(245,158,11,.08);
    border-radius: 6px;
    padding: 6px 8px;
    margin-top: 6px;
    line-height: 1.5;
}
.diag-ts-contact {
    display: flex;
    align-items: flex-start;
    gap: 6px;
    font-size: 11px;
    color: #e53935;
    background: rgba(229,57,53,.07);
    border-radius: 6px;
    padding: 6px 8px;
    margin-top: 4px;
    line-height: 1.5;
}
.shell.light .diag-ts-header       { color: #2563eb; border-top-color: #e2e8f0; }
.shell.light .diag-ts-section      { border-top-color: #e2e8f0; }
.shell.light .diag-ts-subtitle     { color: #64748b; }
.shell.light .diag-ts-toggle       { color: #1e293b; }
.shell.light .diag-ts-toggle:hover { background: #f1f5f9; color: #0f172a; }
.shell.light .diag-ts-toggle--open { background: #eff6ff; color: #2563eb; }
.shell.light .diag-ts-issue-title  { border-color: #2563eb; color: #0f172a; }
.shell.light .diag-ts-steps li     { color: #334155; }
.shell.light .diag-ts-tip          { color: #b45309; background: #fef3c7; }
.shell.light .diag-ts-contact      { color: #b91c1c; background: #fee2e2; }

/* ── Mobile Responsiveness ── */
@media (max-width: 767px) {
    .shell {
        grid-template-columns: 1fr;
    }

    /* Left rail: hidden off-screen, slides in as overlay */
    .left-rail {
        position: fixed;
        top: 0;
        left: 0;
        bottom: 0;
        width: 280px;
        z-index: 200;
        transform: translateX(-100%);
        transition: transform .25s ease;
        box-shadow: none;
    }
    .left-rail.mobile-open {
        transform: translateX(0);
        box-shadow: 4px 0 24px rgba(0,0,0,.5);
    }

    /* Semi-transparent backdrop behind the open rail */
    .mobile-rail-backdrop {
        position: fixed;
        inset: 0;
        z-index: 199;
        background: rgba(0,0,0,.5);
    }

    /* Show the filter toggle button only on mobile */
    .mobile-rail-toggle { display: inline-flex; }

    /* Hero banner: 3-column grid on mobile so all 6 cards fit in 2 rows
       without the max-height clipping that cuts off the 2nd/3rd row */
    .hero-banner {
        flex-wrap: wrap;
        gap: 6px !important;
        padding: 8px 12px !important;
        max-height: none !important;  /* remove the 200px desktop clip */
        overflow: visible !important;
    }
    .hero-card {
        flex: 1 1 calc(33.33% - 4px) !important;
        min-width: 0;
        padding: 10px 10px !important;
    }
    .hero-val { font-size: 20px !important; }
    .hero-lbl { font-size: 10px !important; }
    .hero-sub { font-size: 10px !important; }
    .hero-card-icon {
        width: 26px !important; height: 26px !important; margin-bottom: 2px !important;
    }
    .hero-card-icon svg { width: 12px !important; height: 12px !important; }

    /* Device grid: 1 column on mobile */
    .devices-row { grid-template-columns: 1fr !important; }

    /* Centre tabs: horizontal scroll, compact padding, hide scrollbar rail */
    .centre-tabs {
        overflow-x: auto;
        flex-wrap: nowrap;
        padding: 0 8px;
        scrollbar-width: none;      /* Firefox */
        -ms-overflow-style: none;   /* IE/Edge */
    }
    .centre-tabs::-webkit-scrollbar { display: none; }  /* Chrome/Safari */

    /* Compact tab buttons on mobile */
    .c-tab       { padding: 6px 8px !important; font-size: 11px !important; gap: 4px !important; }
    .c-tab-add   { padding: 5px 10px !important; font-size: 11px !important; }
    .bulk-sel-btn { padding: 5px 10px !important; font-size: 11px !important; }

    /* Reduce devices-area padding */
    .devices-area { padding: 10px 12px; }
}

/* Hide mobile-only elements on desktop */
.mobile-rail-toggle { display: none; }
.mobile-rail-backdrop { display: none; }
</style>


<style scoped src="./DeviceDashboard.reference.css"></style>
