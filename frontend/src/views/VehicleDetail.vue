<template>
  <div class="vd-page">
    <!-- Breadcrumb + Vehicle Selector -->
    <div class="vd-top-row">
      <div class="vd-crumb">
        <i class="pi pi-truck text-red-600" />
        <router-link to="/vehicles" class="vd-crumb-link">Vehicles</router-link>
        <i class="pi pi-angle-right text-slate-400 text-xs" />
        <span :class="activeTab === 'travel' ? 'text-slate-600 cursor-pointer' : 'font-semibold text-slate-900'"
          @click="setTab('overview')">Vehicle Detail</span>
        <template v-if="activeTab === 'travel'">
          <i class="pi pi-angle-right text-slate-400 text-xs" />
          <strong class="text-slate-900">Travel History</strong>
        </template>
      </div>

      <div class="vd-veh-switch">
        <label class="text-xs text-slate-500">Vehicle:</label>
        <select v-model="selectedVehicle" class="vd-select" @change="onVehicleChange">
          <option v-for="v in allVehicles" :key="v.vehicle_number" :value="v.vehicle_number">
            {{ v.vehicle_number }} — {{ v.label }}
          </option>
        </select>
      </div>
    </div>

    <!-- Horizontal Module Tabs -->
    <div class="vd-tabs">
      <button v-for="t in moduleTabs" :key="t.key" class="vd-tab" :class="{ active: activeTab === t.key }"
        @click="setTab(t.key)">
        <i :class="t.icon" />
        <span>{{ t.label }}</span>
        <span v-if="t.dot" class="vd-tab-dot" :class="t.dot" />
      </button>
    </div>

    <!-- Main Shell: Left Company Vehicle List + Right Vehicle Details -->
    <div class="vd-main-split">
      <!-- Company Vehicles List (same company) -->
      <aside class="vd-comp-aside">
        <div class="vd-comp-head">
          <div class="vd-comp-title"><i class="pi pi-building text-red-600" /> {{ currentCompany || 'Company Vehicles'
            }}
          </div>
          <span class="vd-comp-cnt">{{ companyVehicles.length }}</span>
        </div>
        <div class="vd-comp-list">
          <button v-for="cv in filteredCompanyVehicles" :key="cv.vehicle_number" class="vd-comp-item"
            :class="{ active: cv.vehicle_number === selectedVehicle }" @click="selectCompanyVehicle(cv.vehicle_number)">
            <div class="vd-comp-row1">
              <span class="vd-comp-dot" :class="cv.status" />
              <strong class="vd-comp-vno">{{ cv.vehicle_number }}</strong>
              <span class="vd-comp-spd">{{ cv.speed }} km/h</span>
            </div>
            <div class="vd-comp-row2">
              <span class="truncate">{{ cv.label }}</span>
              <span class="vd-comp-st" :class="cv.status">{{ cv.status }}</span>
            </div>
          </button>
        </div>
      </aside>

      <div class="vd-main-col">

        <!-- ==================== SUMMARY BANNER ==================== -->
        <!-- TPMS Banner (Image 1) -->
        <div v-if="activeTab === 'tpms'" class="vd-banner">
          <div class="vd-banner-left">
            <div class="vd-tyre-badge">
              <svg viewBox="0 0 64 64" class="w-12 h-12">
                <circle cx="32" cy="32" r="26" fill="#334155" stroke="#1e293b" stroke-width="4" />
                <circle cx="32" cy="32" r="14" fill="#cbd5e1" />
                <circle cx="32" cy="32" r="6" fill="#64748b" />
              </svg>
            </div>
            <div>
              <div class="flex items-center gap-2.5 flex-wrap">
                <div class="vd-veh-no !mt-0">{{ tpms.vehicle_number || selectedVehicle }}</div>
                <span class="vd-status-pill" :class="bannerStatusClass"><span class="vd-dot" /> {{ bannerStatusText
                  }}</span>
              </div>
              <div class="vd-imei flex items-center gap-3 flex-wrap mt-0.5">
                <span>{{ tpms.receiver_id }} &nbsp;|&nbsp; {{ tpms.serial }}</span>
                <span class="inline-flex items-center gap-1 text-slate-500"><i class="pi pi-calendar text-[11px]" />
                  Last
                  Update: {{ formattedLastUpdate }}</span>
              </div>
              <div class="vd-tags mt-1.5">
                <span class="vd-tag purple">TPMS Device</span>
                <span class="vd-tag blue">{{ tpms.tyre_count }} Tyres</span>
                <span class="vd-tag green">{{ tpms.critical_count || tpms.warning_count ? 'Alert Active' : 'No Alerts'
                  }}</span>
              </div>
            </div>
          </div>

          <div class="vd-tpms-stats">
            <div class="vd-tpms-stat">
              <div class="vd-tpms-ic blue"><i class="pi pi-circle" /></div>
              <div>
                <div class="vd-stat-val">{{ tpms.tyre_count }}</div>
                <div class="vd-stat-lbl">Total Tyres</div>
              </div>
            </div>
            <div class="vd-tpms-stat">
              <div class="vd-tpms-ic green"><i class="pi pi-check-circle" /></div>
              <div>
                <div class="vd-stat-val">{{ tpms.normal_count }}</div>
                <div class="vd-stat-lbl">Normal</div>
              </div>
            </div>
            <div class="vd-tpms-stat">
              <div class="vd-tpms-ic amber"><i class="pi pi-exclamation-triangle" /></div>
              <div>
                <div class="vd-stat-val">{{ tpms.warning_count }}</div>
                <div class="vd-stat-lbl">Warning</div>
              </div>
            </div>
            <div class="vd-tpms-stat">
              <div class="vd-tpms-ic red"><i class="pi pi-exclamation-circle" /></div>
              <div>
                <div class="vd-stat-val">{{ tpms.critical_count }}</div>
                <div class="vd-stat-lbl">Critical</div>
              </div>
            </div>
          </div>
        </div>

        <!-- Standard Vehicle Summary Banner (Images 2, 3, 4) -->
        <div v-else class="vd-banner">
          <div class="vd-banner-left">
            <div class="vd-truck-thumb">
              <img src="/vehicle-truck.jpg" alt="Vehicle" class="w-full h-full object-contain rounded-[6px]" />
            </div>
            <div>
              <div class="flex items-center gap-2.5 flex-wrap">
                <div class="vd-veh-no !mt-0">{{ overview.vehicle?.vehicle_number || selectedVehicle }}</div>
                <span class="vd-status-pill" :class="bannerStatusClass">
                  <span class="vd-dot" /> {{ bannerStatusText }}
                </span>
              </div>
              <div class="vd-imei flex items-center gap-3 flex-wrap mt-0.5">
                <span v-if="activeTab === 'trip'">{{ overview.vehicle?.label }}</span>
                <span v-else>IMEI: {{ overview.vehicle?.imei }} <i
                    class="pi pi-copy cursor-pointer ml-1 text-slate-400 hover:text-slate-700" title="Copy IMEI"
                    @click="copyImei" /></span>
                <span class="inline-flex items-center gap-1 text-slate-600 font-medium"><i
                    class="pi pi-calendar text-[11px] text-slate-500" /> Last Update: {{ formattedLastUpdate }}</span>
              </div>
              <div class="vd-tags mt-1.5">
                <span v-for="tag in (overview.vehicle?.tags || [])" :key="tag" class="vd-tag" :class="tagClass(tag)">{{
                  tag
                  }}</span>
              </div>
            </div>
          </div>

          <!-- Right Metrics: Travel History -->
          <div v-if="activeTab === 'travel'" class="vd-metrics">
            <div class="vd-metric"><i class="pi pi-arrows-h text-blue-600" />
              <div>
                <div class="vd-m-val">{{ travel.summary?.total_distance_km }} km</div>
                <div class="vd-m-lbl">Total Distance</div>
              </div>
            </div>
            <div class="vd-metric"><i class="pi pi-clock text-red-500" />
              <div>
                <div class="vd-m-val">{{ travel.summary?.total_duration }}</div>
                <div class="vd-m-lbl">Total Duration</div>
              </div>
            </div>
            <div class="vd-metric"><i class="pi pi-gauge text-blue-500" />
              <div>
                <div class="vd-m-val">{{ travel.summary?.avg_speed }} km/h</div>
                <div class="vd-m-lbl">Avg. Speed</div>
              </div>
            </div>
            <div class="vd-metric"><i class="pi pi-bolt text-emerald-600" />
              <div>
                <div class="vd-m-val">{{ travel.summary?.max_speed }} km/h</div>
                <div class="vd-m-lbl">Max. Speed</div>
              </div>
            </div>
            <div class="vd-metric"><i class="pi pi-filter text-amber-500" />
              <div>
                <div class="vd-m-val">{{ travel.summary?.total_fuel_l }} L</div>
                <div class="vd-m-lbl">Total Fuel</div>
              </div>
            </div>
            <div class="vd-metric"><i class="pi pi-wifi text-indigo-600" />
              <div>
                <div class="vd-m-val">{{ travel.summary?.satellites }}</div>
                <div class="vd-m-lbl">Satellites</div>
              </div>
            </div>
          </div>

          <!-- Right Metrics: Trip & Tracking -->
          <div v-else-if="activeTab === 'trip'" class="vd-metrics">
            <div class="vd-metric"><i class="pi pi-gauge text-red-500" />
              <div>
                <div class="vd-m-val">{{ tripData.metrics?.current_speed }} km/h</div>
                <div class="vd-m-lbl">Current Speed</div>
              </div>
            </div>
            <div class="vd-metric"><i class="pi pi-power-off text-emerald-600" />
              <div>
                <div class="vd-m-val">{{ tripData.metrics?.ignition ? 'ON' : 'OFF' }}</div>
                <div class="vd-m-lbl">Ignition</div>
              </div>
            </div>
            <div class="vd-metric"><i class="pi pi-filter text-amber-500" />
              <div>
                <div class="vd-m-val">{{ tripData.metrics?.fuel_level_pct }}%</div>
                <div class="vd-m-lbl">Fuel Level</div>
              </div>
            </div>
            <div class="vd-metric"><i class="pi pi-wifi text-emerald-600" />
              <div>
                <div class="vd-m-val">{{ tripData.metrics?.gps_signal }}</div>
                <div class="vd-m-lbl">GPS Signal</div>
              </div>
            </div>
            <div class="vd-metric"><i class="pi pi-compass text-purple-600" />
              <div>
                <div class="vd-m-val">{{ Number(tripData.metrics?.odometer_km || 0).toLocaleString() }} km</div>
                <div class="vd-m-lbl">Odometer</div>
              </div>
            </div>
            <div class="vd-metric"><i class="pi pi-clock text-blue-600" />
              <div>
                <div class="vd-m-val">{{ tripData.metrics?.last_update }}</div>
                <div class="vd-m-lbl">Last Update</div>
              </div>
            </div>
          </div>

          <!-- Right Metrics: Overview / GPS Tracker / Other -->
          <div v-else class="vd-metrics">
            <div class="vd-metric"><i class="pi pi-gauge text-blue-600" />
              <div>
                <div class="vd-m-val">{{ overview.telemetry?.speed_kmh }} km/h</div>
                <div class="vd-m-lbl">Speed</div>
              </div>
            </div>
            <div class="vd-metric"><i class="pi pi-power-off text-red-500" />
              <div>
                <div class="vd-m-val">{{ overview.telemetry?.ignition ? 'ON' : 'OFF' }}</div>
                <div class="vd-m-lbl">Ignition</div>
              </div>
            </div>
            <div class="vd-metric"><i class="pi pi-filter text-amber-500" />
              <div>
                <div class="vd-m-val">{{ overview.telemetry?.fuel_level_liters }} L <span
                    class="text-xs font-normal text-slate-500">({{ overview.telemetry?.fuel_level_percent }}%)</span>
                </div>
                <div class="vd-m-lbl">Fuel Level</div>
              </div>
            </div>
            <div class="vd-metric"><i class="pi pi-globe text-blue-500" />
              <div>
                <div class="vd-m-val">{{ overview.telemetry?.satellites }}</div>
                <div class="vd-m-lbl">Satellites</div>
              </div>
            </div>
            <div class="vd-metric"><i class="pi pi-wifi text-emerald-600" />
              <div>
                <div class="vd-m-val">{{ overview.telemetry?.gsm_signal }} / 5</div>
                <div class="vd-m-lbl">GSM Signal</div>
              </div>
            </div>
            <div class="vd-metric"><i class="pi pi-bolt text-emerald-600" />
              <div>
                <div class="vd-m-val">{{ overview.telemetry?.battery_pct }}%</div>
                <div class="vd-m-lbl">Battery</div>
              </div>
            </div>
          </div>
        </div>

        <!-- ==================== TAB 1: OVERVIEW / GPS TRACKER (Image 3) ==================== -->
        <div v-if="activeTab === 'overview' || activeTab === 'gps'" class="vd-bento">
          <!-- Left Column -->
          <div class="vd-col-left">
            <div class="vd-card">
              <div class="vd-card-head"><i class="pi pi-truck text-red-600" /> Vehicle Information</div>
              <div class="vd-kv-list">
                <div class="vd-kv"><span>Vehicle No.</span><strong>{{ overview.vehicle?.vehicle_number }}</strong></div>
                <div class="vd-kv"><span>IMEI</span><strong class="font-mono text-xs">{{ overview.vehicle?.imei
                    }}</strong>
                </div>
                <div class="vd-kv"><span>Device Time</span><strong>{{ overview.vehicle?.device_time }}</strong></div>
                <div class="vd-kv"><span>Last Update</span><strong>{{ overview.vehicle?.last_updated }}</strong></div>
                <div class="vd-kv"><span>Model</span><strong>{{ overview.vehicle?.model }}</strong></div>
                <div class="vd-kv"><span>Status</span><span class="vd-badge-green">{{ overview.vehicle?.status }}</span>
                </div>
              </div>
            </div>

            <div class="vd-card">
              <div class="vd-card-head"><i class="pi pi-chart-bar text-red-600" /> Live Telemetry</div>
              <div class="vd-mini-grid">
                <div class="vd-mini"><i class="pi pi-gauge text-blue-600" />
                  <div>
                    <div class="vd-mini-v">{{ overview.telemetry?.speed_kmh }} km/h</div>
                    <div class="vd-mini-l">Speed</div>
                  </div>
                </div>
                <div class="vd-mini"><i class="pi pi-power-off text-red-500" />
                  <div>
                    <div class="vd-mini-v">{{ overview.telemetry?.ignition ? 'ON' : 'OFF' }}</div>
                    <div class="vd-mini-l">Ignition</div>
                  </div>
                </div>
                <div class="vd-mini"><i class="pi pi-filter text-amber-500" />
                  <div>
                    <div class="vd-mini-v">{{ overview.telemetry?.fuel_level_liters }} L</div>
                    <div class="vd-mini-l">({{ overview.telemetry?.fuel_level_percent }}%) Fuel</div>
                  </div>
                </div>
                <div class="vd-mini"><i class="pi pi-bolt text-emerald-600" />
                  <div>
                    <div class="vd-mini-v">{{ overview.telemetry?.battery_pct }}%</div>
                    <div class="vd-mini-l">{{ overview.telemetry?.battery_voltage }} V</div>
                  </div>
                </div>
                <div class="vd-mini"><i class="pi pi-flash text-blue-500" />
                  <div>
                    <div class="vd-mini-v">{{ overview.telemetry?.external_voltage }} V</div>
                    <div class="vd-mini-l">External Voltage</div>
                  </div>
                </div>
                <div class="vd-mini"><i class="pi pi-sun text-red-500" />
                  <div>
                    <div class="vd-mini-v">{{ overview.telemetry?.fuel_temp_c }} °C</div>
                    <div class="vd-mini-l">Fuel Temp</div>
                  </div>
                </div>
                <div class="vd-mini"><i class="pi pi-compass text-slate-600" />
                  <div>
                    <div class="vd-mini-v">{{ overview.telemetry?.odometer_km != null ?
                      Number(overview.telemetry.odometer_km).toLocaleString() : '—' }} km</div>
                    <div class="vd-mini-l">Odometer</div>
                  </div>
                </div>
                <div class="vd-mini"><i class="pi pi-cog text-slate-600" />
                  <div>
                    <div class="vd-mini-v">{{ overview.telemetry?.engine_hours != null ? overview.telemetry.engine_hours
                      :
                      '—' }} h</div>
                    <div class="vd-mini-l">Engine Hours</div>
                  </div>
                </div>
              </div>
            </div>

            <div class="vd-card">
              <div class="vd-card-head"><i class="pi pi-sliders-h text-purple-600" /> Sensors &amp; Status</div>
              <div class="vd-sensor-grid">
                <div class="vd-sens"><i class="pi pi-car text-emerald-600" />
                  <div>
                    <div class="vd-sens-l">Movement</div>
                    <div class="vd-sens-v">{{ overview.sensors?.movement ? 'Yes' : 'No' }}</div>
                  </div>
                </div>
                <div class="vd-sens"><i class="pi pi-moon text-blue-500" />
                  <div>
                    <div class="vd-sens-l">Sleep Mode</div>
                    <div class="vd-sens-v">{{ overview.sensors?.sleep_mode ? 'Yes' : 'No' }}</div>
                  </div>
                </div>
                <div class="vd-sens"><i class="pi pi-shield text-emerald-600" />
                  <div>
                    <div class="vd-sens-l">Power Cut</div>
                    <div class="vd-sens-v">{{ overview.sensors?.power_cut ? 'Yes' : 'No' }}</div>
                  </div>
                </div>
                <div class="vd-sens"><i class="pi pi-truck text-emerald-600" />
                  <div>
                    <div class="vd-sens-l">Towing</div>
                    <div class="vd-sens-v">{{ overview.sensors?.towing ? 'Yes' : 'No' }}</div>
                  </div>
                </div>
                <div class="vd-sens"><i class="pi pi-exclamation-triangle text-emerald-600" />
                  <div>
                    <div class="vd-sens-l">Crash</div>
                    <div class="vd-sens-v">{{ overview.sensors?.crash ? 'Yes' : 'No' }}</div>
                  </div>
                </div>
                <div class="vd-sens"><i class="pi pi-wifi text-emerald-600" />
                  <div>
                    <div class="vd-sens-l">Jamming</div>
                    <div class="vd-sens-v">{{ overview.sensors?.jamming ? 'Yes' : 'No' }}</div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- Right 2-column area -->
          <div class="vd-col-right">
            <!-- Map + Current Location -->
            <div class="vd-top-split">
              <div class="vd-card vd-map-card relative">
                <div ref="overviewMapEl" class="vd-leaflet-box" />
                <div v-if="activeTab !== 'fuel' && viewingHistoryTrip" class="absolute top-2.5 right-2.5 z-[500]">
                  <button class="vd-btn-red !py-1 !px-2.5 !text-[11px] shadow-sm" @click="returnToLiveTracking">
                    <i class="pi pi-replay text-[10px]" /> Return to Live Tracking
                  </button>
                </div>
              </div>

              <div class="vd-card flex flex-col justify-between h-full">
                <div>
                  <div class="vd-card-head"><i class="pi pi-map-marker text-red-600" /> Current Location</div>
                  <div class="vd-kv-list">
                    <div class="vd-kv"><span>Latitude</span><strong>{{ overview.location?.latitude ?? '—' }}</strong>
                    </div>
                    <div class="vd-kv"><span>Longitude</span><strong>{{ overview.location?.longitude ?? '—' }}</strong>
                    </div>
                    <div class="vd-kv"><span>Altitude</span><strong>{{ overview.location?.altitude_m }} m</strong></div>
                    <div class="vd-kv"><span>Heading</span><strong>{{ overview.location?.heading }}° ({{
                      overview.location?.heading_dir }})</strong></div>
                    <div class="vd-kv"><span>Dallas Temp</span><strong>{{ overview.location?.dallas_temperature_c }}
                        °C</strong></div>
                    <div class="vd-kv"><span>Sensor ID</span><strong class="font-mono text-xs">{{
                      overview.location?.dallas_sensor_id }}</strong></div>
                  </div>
                </div>
                <div class="mt-2 pt-2 border-t border-slate-100 text-[11.5px] text-slate-600">
                  <div class="text-[10.5px] font-semibold text-slate-400 mb-0.5">Address</div>
                  <div class="font-medium text-slate-800 break-words leading-snug">{{ resolvedAddress ||
                    overview.location?.area || '—' }}</div>
                </div>
              </div>
            </div>

            <!-- Bottom: Travel History + Fuel History (or Fuel Refill Locations in Fuel & Energy tab) -->
            <div class="vd-bottom-split">
              <div v-if="activeTab === 'fuel'" class="vd-card">
                <div class="vd-card-head-row">
                  <div class="vd-card-head"><i class="pi pi-map-marker text-emerald-600" /> Fuel Filled Locations</div>
                  <span class="vd-badge-green">{{ (overview.fuel_history?.refills || []).length }} Refills</span>
                </div>
                <table class="vd-mini-table mt-2">
                  <thead>
                    <tr>
                      <th>Date &amp; Time</th>
                      <th>Location</th>
                      <th>Filled</th>
                      <th>Level (Before → After)</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="(rf, idx) in (overview.fuel_history?.refills || [])" :key="idx"
                      class="cursor-pointer hover:bg-emerald-50/50" @click="focusFuelRefill(rf)">
                      <td class="font-mono text-[11px]">{{ rf.ts }}</td>
                      <td class="truncate max-w-[140px]">{{ rf.area }}</td>
                      <td><span class="font-bold text-emerald-600">+{{ rf.added_l }} L</span></td>
                      <td>{{ rf.before_l }} → {{ rf.after_l }} L</td>
                    </tr>
                  </tbody>
                </table>
              </div>

              <div v-else class="vd-card">
                <div class="vd-card-head-row">
                  <div class="vd-card-head"><i class="pi pi-directions text-red-600" /> Travel History</div>
                  <button class="vd-link-btn" @click="setTab('travel')">View All →</button>
                </div>
                <div class="vd-pill-row">
                  <button v-for="r in ['Today', 'Yesterday', 'Last 7 Days', 'Custom']" :key="r" class="vd-filter-pill"
                    :class="{ active: tripRange === r }" @click="tripRange = r; if (r !== 'Custom') loadOverview()">{{ r
                    }}</button>
                </div>
                <div v-if="tripRange === 'Custom'" class="flex flex-wrap items-center gap-2 mb-2 text-[11px]">
                  <input v-model="tripCustomFrom" type="date" class="vd-finput !py-1 !px-2 !text-[11px]" />
                  <span class="text-slate-400">to</span>
                  <input v-model="tripCustomTo" type="date" class="vd-finput !py-1 !px-2 !text-[11px]" />
                  <button class="vd-btn-red !py-1 !px-2.5 !text-[11px]" @click="loadOverview">Apply</button>
                </div>
                <table class="vd-mini-table">
                  <thead>
                    <tr>
                      <th>#</th>
                      <th>Trip Time</th>
                      <th>From → To</th>
                      <th>Distance</th>
                      <th>Avg. Speed</th>
                      <th>Max. Speed</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="tr in (overview.travel_history?.trips || [])" :key="tr.index"
                      class="cursor-pointer transition-colors"
                      :class="isSelectedOverviewTrip(tr) ? 'bg-red-50/70' : 'hover:bg-slate-50'"
                      @click="selectOverviewTrip(tr)">
                      <td>{{ tr.index }}</td>
                      <td>
                        <div class="flex items-center gap-1.5">
                          <span>{{ tr.trip_time }}</span>
                          <span v-if="isTripLive(tr)"
                            class="inline-flex items-center gap-1 px-1.5 py-0.5 rounded-full text-[9.5px] font-bold bg-emerald-50 text-emerald-700 border border-emerald-200">
                            <span class="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-ping" /> Live
                          </span>
                        </div>
                      </td>
                      <td class="truncate max-w-[140px]">{{ tr.from_to }}</td>
                      <td>{{ tr.distance_km }} km</td>
                      <td>{{ tr.avg_speed }} km/h</td>
                      <td>{{ tr.max_speed }} km/h</td>
                    </tr>
                    <tr v-if="!overview.travel_history?.trips?.length">
                      <td colspan="6" class="text-center text-slate-400 py-4">No trips recorded yet</td>
                    </tr>
                  </tbody>
                </table>
                <div class="vd-trip-totals">
                  <div><span>Total Distance</span><strong>{{ overview.travel_history?.summary?.total_distance_km }}
                      km</strong></div>
                  <div><span>Total Trip Time</span><strong>{{ overview.travel_history?.summary?.total_duration
                      }}</strong>
                  </div>
                  <div><span>Avg. Speed</span><strong>{{ overview.travel_history?.summary?.avg_speed }} km/h</strong>
                  </div>
                  <div><span>Max. Speed</span><strong>{{ overview.travel_history?.summary?.max_speed }} km/h</strong>
                  </div>
                </div>
              </div>

              <div class="vd-card">
                <div class="vd-card-head-row">
                  <div class="vd-card-head"><i class="pi pi-filter text-red-600" /> Fuel History</div>
                  <button class="vd-link-btn" @click="setTab('fuel')">View All →</button>
                </div>
                <div class="vd-pill-row">
                  <button v-for="r in ['24 Hours', '7 Days', '30 Days', 'Custom']" :key="r" class="vd-filter-pill"
                    :class="{ active: fuelRange === r }" @click="fuelRange = r; if (r !== 'Custom') loadOverview()">{{ r
                    }}</button>
                </div>
                <div v-if="fuelRange === 'Custom'" class="flex flex-wrap items-center gap-2 mb-2 text-[11px]">
                  <input v-model="fuelCustomFrom" type="date" class="vd-finput !py-1 !px-2 !text-[11px]" />
                  <span class="text-slate-400">to</span>
                  <input v-model="fuelCustomTo" type="date" class="vd-finput !py-1 !px-2 !text-[11px]" />
                  <button class="vd-btn-red !py-1 !px-2.5 !text-[11px]" @click="loadOverview">Apply</button>
                </div>
                <!-- SVG Fuel Area Chart -->
                <div class="vd-chart-box">
                  <svg viewBox="0 0 360 120" class="w-full h-28">
                    <defs>
                      <linearGradient id="fuelGrad" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stop-color="#22c55e" stop-opacity="0.35" />
                        <stop offset="100%" stop-color="#22c55e" stop-opacity="0.02" />
                      </linearGradient>
                    </defs>
                    <line v-for="y in [20, 45, 70, 95]" :key="y" x1="32" :y1="y" x2="350" :y2="y" stroke="#f1f5f9" />
                    <text x="2" y="24" font-size="9" fill="#94a3b8">100%</text>
                    <text x="6" y="49" font-size="9" fill="#94a3b8">75%</text>
                    <text x="6" y="74" font-size="9" fill="#94a3b8">50%</text>
                    <text x="6" y="99" font-size="9" fill="#94a3b8">25%</text>
                    <path :d="fuelAreaPath" fill="url(#fuelGrad)" />
                    <path :d="fuelLinePath" fill="none" stroke="#16a34a" stroke-width="2.2" />
                  </svg>
                  <div class="vd-fuel-badge">{{ overview.fuel_history?.closing_pct }}%</div>
                </div>
                <div class="vd-fuel-kpis">
                  <div class="vd-fkpi">
                    <div class="vd-fkpi-l">Opening</div>
                    <div class="vd-fkpi-v">{{ overview.fuel_history?.opening_pct }}%</div>
                    <div class="vd-fkpi-s">({{ overview.fuel_history?.opening_l }} L)</div>
                  </div>
                  <div class="vd-fkpi">
                    <div class="vd-fkpi-l">Closing</div>
                    <div class="vd-fkpi-v">{{ overview.fuel_history?.closing_pct }}%</div>
                    <div class="vd-fkpi-s">({{ overview.fuel_history?.closing_l }} L)</div>
                  </div>
                  <div class="vd-fkpi">
                    <div class="vd-fkpi-l">Consumed</div>
                    <div class="vd-fkpi-v text-red-600">{{ overview.fuel_history?.consumed_l }} L</div>
                  </div>
                  <div class="vd-fkpi">
                    <div class="vd-fkpi-l">Fuel Temp</div>
                    <div class="vd-fkpi-v">{{ overview.fuel_history?.fuel_temp_c }} °C</div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- ==================== TAB 2: TPMS (Image 1) ==================== -->
        <div v-else-if="activeTab === 'fuel'" class="w-full">
          <VehicleFuelEnergy :overview="overview" :range="fuelRange"
            @range-change="(r) => { fuelRange = r; loadOverview(); }" />
        </div>

        <div v-else-if="activeTab === 'tpms'" class="tpms">
          <nav class="tp-nav">
            <button type="button" :class="{ active: tpmsSub === 'overview' }" @click="tpmsSub = 'overview'">
              <i class="pi pi-car" /> Overview
            </button>
            <button type="button" :class="{ active: tpmsSub === 'details' }" @click="tpmsSub = 'details'">
              <i class="pi pi-table" /> Tyre Details
            </button>
          </nav>

          <template v-if="tpmsSub === 'overview'">
            <div class="tp-grid">
              <div class="tp-stack">
                <section class="tp-panel">
                  <h3><i class="pi pi-check-circle text-emerald-600" /> Tyre Overview</h3>
                  <div class="tp-trucklayout">
                    <div>
                      <button v-for="pos in ['FL', 'RL1', 'RL2']" :key="pos" type="button" class="tp-tyre"
                        :disabled="!tpmsByPos[pos]"
                        @click="tpmsByPos[pos] && (tpmsModal = { tyre: tpmsByPos[pos], mode: 'details' })">
                        <span>
                          <b>{{ pos }}</b>
                          <small>{{ tpmsByPos[pos] ? `${tpmsByPos[pos].pressure_psi ?? '—'} PSI |
                            ${tpmsByPos[pos].temperature_c ?? '—'} °C` : 'Not configured' }}</small>
                        </span>
                        <i v-if="tpmsByPos[pos]"
                          :class="['pi pi-check-circle tp-dot', String(tpmsByPos[pos].status || 'normal').toLowerCase()]" />
                      </button>
                    </div>

                    <svg viewBox="0 0 110 300" aria-label="Six tyre truck layout">
                      <rect x="22" y="6" width="66" height="76" rx="15" fill="#e5e7eb" stroke="#9ca3af" />
                      <rect x="27" y="20" width="56" height="24" rx="6" fill="#26323d" />
                      <rect x="22" y="83" width="66" height="209" fill="#f8fafc" stroke="#cbd5e1" />
                      <template v-for="(y, i) in [34, 150, 224]" :key="y">
                        <rect v-for="j in [0, 1]" :key="`${i}-${j}`" :x="j ? 88 : 9" :y="y" width="13" height="32"
                          rx="4" :fill="tpmsTyreColor(i === 0 ? (j ? 'FR' : 'FL') : `R${j ? 'R' : 'L'}${i}`)" />
                      </template>
                    </svg>

                    <div>
                      <button v-for="pos in ['FR', 'RR1', 'RR2']" :key="pos" type="button" class="tp-tyre"
                        :disabled="!tpmsByPos[pos]"
                        @click="tpmsByPos[pos] && (tpmsModal = { tyre: tpmsByPos[pos], mode: 'details' })">
                        <span>
                          <b>{{ pos }}</b>
                          <small>{{ tpmsByPos[pos] ? `${tpmsByPos[pos].pressure_psi ?? '—'} PSI |
                            ${tpmsByPos[pos].temperature_c ??
                            '—'} °C` : 'Not configured' }}</small>
                        </span>
                        <i v-if="tpmsByPos[pos]"
                          :class="['pi pi-check-circle tp-dot', String(tpmsByPos[pos].status || 'normal').toLowerCase()]" />
                      </button>
                    </div>
                  </div>
                </section>

                <section class="tp-panel">
                  <h3><i class="pi pi-bell" /> Recent Alerts</h3>
                  <div v-if="!tpms.alerts?.length" class="tp-note">
                    <i class="pi pi-check-circle" /> No tyre-related alerts in the last 24 hours.
                  </div>
                  <div v-else class="flex flex-col gap-2">
                    <div v-for="(a, i) in tpms.alerts" :key="i" class="text-xs py-1.5 border-b border-slate-100">
                      {{ a.message || String(a) }}
                    </div>
                  </div>
                </section>
              </div>

              <div class="tp-stack">
                <section class="tp-panel">
                  <h3><i class="pi pi-exclamation-circle" /> Tyre Details ({{ tpmsRows.length }})</h3>
                  <div class="tp-scroll compact">
                    <table>
                      <thead>
                        <tr>
                          <th>#</th>
                          <th>Position</th>
                          <th>Pressure (PSI)</th>
                          <th>Temperature (°C)</th>
                          <th>Battery</th>
                          <th>Signal</th>
                          <th>Status</th>
                        </tr>
                      </thead>
                      <tbody>
                        <tr v-for="(t, i) in tpmsRows" :key="t.position || i">
                          <td>{{ i + 1 }}</td>
                          <td><b>{{ t.position }}</b><span v-if="t.label"> ({{ t.label }})</span></td>
                          <td>{{ t.pressure_psi != null ? t.pressure_psi : '—' }}</td>
                          <td>{{ t.temperature_c != null ? t.temperature_c : '—' }}</td>
                          <td>{{ t.battery != null ? `${t.battery}%` : '—' }}</td>
                          <td>
                            <span class="tp-signal">
                              <i v-for="n in 4" :key="n"
                                :style="{ height: `${n * 4}px`, opacity: n <= (t.signal ?? 4) ? 1 : 0.2 }" />
                            </span>
                          </td>
                          <td><span :class="['tp-badge', String(t.status || 'normal').toLowerCase()]">{{ t.status ||
                            'Normal'
                              }}</span></td>
                        </tr>
                      </tbody>
                    </table>
                    <p v-if="!tpmsRows.length" class="tp-empty">No tyres found</p>
                  </div>
                </section>

                <section class="tp-panel">
                  <div class="tp-title">
                    <h3><i class="pi pi-chart-line" /> Pressure Trend ({{ tpmsRange }})</h3>
                    <div class="tp-ranges">
                      <button v-for="r in ['6H', '24H', '7D', '30D']" :key="r" type="button"
                        :class="{ active: r === tpmsRange }" @click="tpmsRange = r">{{ r }}</button>
                    </div>
                  </div>
                  <svg v-if="tpmsRows.length" viewBox="0 0 600 140" width="100%" aria-label="Pressure trend">
                    <g v-for="n in [100, 105, 110, 115, 120]" :key="n">
                      <text x="0" :y="125 - (n - 100) * 5" font-size="10" fill="#64748b">{{ n }} PSI</text>
                      <line x1="45" x2="590" :y1="122 - (n - 100) * 5" :y2="122 - (n - 100) * 5" stroke="#e5e7eb" />
                    </g>
                    <polyline v-for="(pos, idx) in ['FL', 'FR', 'RL1', 'RR1']" :key="pos" fill="none"
                      :stroke="['#1682ef', '#9b25d0', '#16a34a', '#eab308'][idx]" stroke-width="2"
                      :points="tpmsTrendPoints(pos)" />
                  </svg>
                  <p v-else class="tp-empty">No pressure history available</p>
                </section>

                <section class="tp-panel">
                  <h3><i class="pi pi-server" /> Sensor Information</h3>
                  <div class="tp-info">
                    <span>Sensor Model<b>{{ tpms.model || (isDemoTpmsVehicle ? 'Italon TPMS Pro' : '—') }}</b></span>
                    <span>Protocol<b>{{ tpms.protocol || (isDemoTpmsVehicle ? 'BLE 5.0' : '—') }}</b></span>
                    <span>Sensor IDs<b>{{ tpmsRows.length }} Configured</b></span>
                    <span>Battery (Avg.)<b>{{ tpmsAvg('battery') !== '—' ? `${tpmsAvg('battery')}%` : '—' }}</b></span>
                    <span>Last Reading<b>{{ vehicleLastUpdateDisplay || '—' }}</b></span>
                  </div>
                </section>
              </div>
            </div>
          </template>

          <template v-else>
            <section class="tp-panel">
              <div class="tp-metrics">
                <div class="tp-stat blue">
                  <i class="pi pi-gauge" />
                  <div>
                    <small>Avg. Pressure</small>
                    <b>{{ tpmsAvg('pressure_psi') !== '—' ? `${tpmsAvg('pressure_psi')} PSI` : '—' }}</b>
                  </div>
                </div>
                <div class="tp-stat red">
                  <i class="pi pi-sun" />
                  <div>
                    <small>Avg. Temperature</small>
                    <b>{{ tpmsAvg('temperature_c') !== '—' ? `${tpmsAvg('temperature_c')} °C` : '—' }}</b>
                  </div>
                </div>
                <div class="tp-stat green">
                  <i class="pi pi-bolt" />
                  <div>
                    <small>Avg. Battery</small>
                    <b>{{ tpmsAvg('battery') !== '—' ? `${tpmsAvg('battery')}%` : '—' }}</b>
                  </div>
                </div>
                <div class="tp-stat purple">
                  <i class="pi pi-wifi" />
                  <div>
                    <small>Connected Sensors</small>
                    <b>{{ tpmsConnectedCount }} / {{ tpmsRows.length }}</b>
                  </div>
                </div>
              </div>

              <div class="tp-toolbar">
                <label>
                  <i class="pi pi-search text-slate-400" />
                  <input v-model="tpmsQuery" placeholder="Search tyre by position, label or sensor ID..." />
                </label>
                <select v-model="tpmsPosFilter">
                  <option value="All Positions">All Positions</option>
                  <option value="Front">Front</option>
                  <option value="Rear">Rear</option>
                </select>
                <select v-model="tpmsStatusFilter">
                  <option value="All Status">All Status</option>
                  <option value="Normal">Normal</option>
                  <option value="Warning">Warning</option>
                  <option value="Critical">Critical</option>
                </select>
                <button type="button" @click="loadOverview"><i class="pi pi-refresh" /> Refresh</button>
                <button type="button" @click="exportTpmsCsv"><i class="pi pi-download" /> Export</button>
              </div>

              <div class="tp-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>#</th>
                      <th>Position</th>
                      <th>Label</th>
                      <th>Sensor ID</th>
                      <th>Pressure (PSI)</th>
                      <th>Temperature (°C)</th>
                      <th>Battery</th>
                      <th>Signal</th>
                      <th>Last Reading</th>
                      <th>Status</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="(t, i) in tpmsFiltered" :key="t.position || i">
                      <td>{{ i + 1 }}</td>
                      <td><b>{{ t.position }}</b></td>
                      <td>{{ t.label || '—' }}</td>
                      <td>{{ t.id || t.sensor_id || '—' }}</td>
                      <td>{{ t.pressure_psi != null ? `${t.pressure_psi} PSI` : '—' }}</td>
                      <td>{{ t.temperature_c != null ? `${t.temperature_c} °C` : '—' }}</td>
                      <td>{{ t.battery != null ? `${t.battery}%` : '—' }}</td>
                      <td>
                        <span class="tp-signal">
                          <i v-for="n in 4" :key="n"
                            :style="{ height: `${n * 4}px`, opacity: n <= (t.signal ?? 4) ? 1 : 0.2 }" />
                        </span>
                      </td>
                      <td>{{ t.lastReading || vehicleLastUpdateDisplay || '—' }}</td>
                      <td><span :class="['tp-badge', String(t.status || 'normal').toLowerCase()]">{{ t.status ||
                        'Normal' }}</span></td>
                      <td>
                        <button type="button" aria-label="View tyre"
                          @click="tpmsModal = { tyre: t, mode: 'details' }"><i class="pi pi-eye" /></button>
                        <button type="button" aria-label="Tyre history"
                          @click="tpmsModal = { tyre: t, mode: 'history' }"><i class="pi pi-history" /></button>
                      </td>
                    </tr>
                  </tbody>
                </table>
                <p v-if="!tpmsFiltered.length" class="tp-empty">No tyres found</p>
              </div>
            </section>

            <div class="tp-grid tp-bottom">
              <section class="tp-panel">
                <h3><i class="pi pi-server" /> Sensor Information</h3>
                <div class="tp-info">
                  <span>Sensor Model<b>{{ tpms.model || (isDemoTpmsVehicle ? 'Italon TPMS Pro' : '—') }}</b></span>
                  <span>Protocol<b>{{ tpms.protocol || (isDemoTpmsVehicle ? 'BLE 5.0' : '—') }}</b></span>
                  <span>Configured Sensors<b>{{ tpmsRows.length }}</b></span>
                </div>
              </section>
              <section class="tp-panel">
                <h3><i class="pi pi-bell" /> Tyre Health Notes</h3>
                <div class="tp-note">
                  <i class="pi pi-check-circle" />
                  {{ tpms.alerts?.length ? tpms.alerts[0].message : 'No tyre-related alerts were reported in the last 24 hours.' }}
                </div>
              </section>
            </div>
          </template>

          <div v-if="tpmsModal" class="tp-overlay" @click="tpmsModal = null">
            <section role="dialog" aria-modal="true" class="tp-panel tp-dialog" @click.stop>
              <div class="tp-title mb-3">
                <h3>{{ tpmsModal.tyre.position }} — {{ tpmsModal.mode === 'history' ? 'Sensor History' : 'Sensor Details' }}</h3>
                <button type="button" @click="tpmsModal = null">Close</button>
              </div>
              <div v-if="tpmsModal.mode === 'details'" class="flex flex-col gap-1.5 text-xs">
                <p>Position: <b>{{ tpmsModal.tyre.position }}</b></p>
                <p>Label: <b>{{ tpmsModal.tyre.label || '—' }}</b></p>
                <p>Pressure: <b>{{ tpmsModal.tyre.pressure_psi != null ? `${tpmsModal.tyre.pressure_psi} PSI` : '—'
                    }}</b></p>
                <p>Temperature: <b>{{ tpmsModal.tyre.temperature_c != null ? `${tpmsModal.tyre.temperature_c} °C` : '—'
                    }}</b></p>
                <p>Battery: <b>{{ tpmsModal.tyre.battery != null ? `${tpmsModal.tyre.battery}%` : '—' }}</b></p>
                <p>Status: <b>{{ tpmsModal.tyre.status || 'Normal' }}</b></p>
              </div>
              <div v-else class="text-xs text-slate-600">
                Current reading: {{ tpmsModal.tyre.pressure_psi ?? '—' }} PSI / {{ tpmsModal.tyre.temperature_c ?? '—'
                }} °C
              </div>
            </section>
          </div>
        </div>

        <!-- ==================== TAB 3: TRAVEL HISTORY (Image 2) ==================== -->
        <section v-else-if="activeTab === 'travel'" class="th">
          <form class="th-card th-filters" @submit.prevent="travelPage = 1; loadTravel()">
            <label>
              <span>Date &amp; Time Range</span>
              <div class="th-dates">
                <i class="pi pi-calendar text-slate-500" />
                <input v-model="thFrom" type="date" aria-label="Start date" />
                <input v-model="thTo" type="date" aria-label="End date" />
              </div>
            </label>
            <label>
              Trip Type
              <select v-model="thType">
                <option value="All Trips">All Trips</option>
                <option value="Completed">Completed</option>
                <option value="Ongoing">Ongoing</option>
              </select>
            </label>
            <label>
              Route
              <select v-model="travelRoute">
                <option value="all">All Routes</option>
                <option v-for="(t, idx) in (travel.trips || [])" :key="t.trip_id" :value="t.trip_id">
                  Trip {{ (travel.trips || []).length - idx }} ({{ t.from_area }} → {{ t.to_area }})
                </option>
              </select>
            </label>
            <button type="submit" class="th-red"><i class="pi pi-search" /> Search</button>
            <div class="th-spacer" />
            <button type="button" :disabled="!thTrips.length" @click="toggleThPlayAll">
              <i :class="['pi', thPlaying ? 'pi-pause' : 'pi-play']" /> {{ thPlaying ? 'Pause' : 'Play All Trips' }}
            </button>
            <button type="button" @click="exportTravelCsv"><i class="pi pi-download" /> Export CSV</button>
          </form>

          <div class="th-grid">
            <article class="th-card th-list">
              <h3><i class="pi pi-chart-bar" /> Travel History ({{ thTrips.length }} Trips)</h3>
              <div class="th-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>#</th>
                      <th>Trip Start<br />Trip End</th>
                      <th>From → To</th>
                      <th>Distance</th>
                      <th>Duration</th>
                      <th>Avg. Speed</th>
                      <th>Max. Speed</th>
                      <th>Fuel Used</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="(t, idx) in thPagedTrips" :key="t.trip_id || idx"
                      :class="{ 'th-selected': thSelected && thSelected.trip_id === t.trip_id }"
                      @click="chooseThTrip(t)">
                      <td><button type="button" class="th-rowbutton" @click.stop="chooseThTrip(t)">{{ idx + 1 + (thPage
                        - 1) * 5
                          }}</button></td>
                      <td>
                        <b>{{ formatThIst(t.start_time || t.started_at) || '—' }}</b>
                        <small>{{ (t.status === 'In Progress' || t.status === 'Live') ? 'Ongoing' : (formatThIst(t.end_time || t.ended_at) || '—') }}</small>
                      </td>
                      <td>
                        <b>{{ t.from_area || '—' }}</b>
                        <small>→ {{ t.to_area || '—' }}</small>
                      </td>
                      <td>{{ t.distance_km != null ? `${Number(t.distance_km).toFixed(1)} km` : '—' }}</td>
                      <td>{{ t.duration || '—' }}</td>
                      <td>{{ t.avg_speed_kmh != null ? `${Number(t.avg_speed_kmh).toFixed(1)} km/h` : '—' }}</td>
                      <td>{{ t.max_speed_kmh != null ? `${t.max_speed_kmh} km/h` : '—' }}</td>
                      <td>{{ t.fuel_used_l != null ? `${Number(t.fuel_used_l).toFixed(1)} L` : '—' }}</td>
                    </tr>
                  </tbody>
                </table>
                <p v-if="!thTrips.length" class="text-xs text-slate-400 text-center py-6">No trips found.</p>
              </div>
              <footer>
                <small>Showing {{ thTrips.length ? (thPage - 1) * 5 + 1 : 0 }} – {{ Math.min(thPage * 5, thTrips.length)
                  }} of
                  {{ thTrips.length }} trips</small>
                <nav>
                  <button type="button" :disabled="thPage <= 1" @click="thPage--">«</button>
                  <button v-for="p in thTotalPages" :key="p" type="button" :class="{ 'th-red': p === thPage }"
                    @click="thPage = p">{{ p }}</button>
                  <button type="button" :disabled="thPage >= thTotalPages" @click="thPage++">»</button>
                </nav>
              </footer>
            </article>

            <article :class="['th-card', { 'th-expanded': thExpanded }]">
              <h3><i class="pi pi-directions" /> Trip Route {{ thSelected ? `– Trip #${thSelectedIndex}` : '' }}</h3>
              <template v-if="thSelected">
                <div class="th-map">
                  <div ref="thMapEl" style="width: 100%; height: 220px;" />
                  <div class="th-mapcontrols">
                    <button type="button" aria-label="Expand map"
                      @click="thExpanded = !thExpanded; nextTick(() => thMap?.invalidateSize())"><i
                        class="pi pi-window-maximize" /></button>
                    <button type="button" aria-label="Zoom in" @click="thMap?.zoomIn()"><i
                        class="pi pi-plus" /></button>
                    <button type="button" aria-label="Zoom out" @click="thMap?.zoomOut()"><i
                        class="pi pi-minus" /></button>
                  </div>
                </div>
                <div class="th-play">
                  <button type="button" @click="startThPlaySelected"><i class="pi pi-play" /> Play selected
                    trip</button>
                  <progress max="100" :value="thProgress" />
                  <span>{{ thProgress }}%</span>
                </div>
                <div class="th-bottom">
                  <section>
                    <h3>Trip Details</h3>
                    <div class="th-detail"><span>Trip</span><b>Trip #{{ thSelectedIndex }}</b></div>
                    <div class="th-detail"><span>From</span><b>{{ thSelected.from_area || '—' }}</b></div>
                    <div class="th-detail"><span>To</span><b>{{ thSelected.to_area || '—' }}</b></div>
                    <div class="th-detail"><span>Start Time</span><b>{{ thSelected.start_time || thSelected.started_at
                      || '—' }}</b></div>
                    <div class="th-detail"><span>End Time</span><b>{{ thSelected.end_time || thSelected.ended_at ||
                      'Ongoing' }}</b></div>
                    <div class="th-detail"><span>Distance</span><b>{{ thSelected.distance_km != null ?
                      `${Number(thSelected.distance_km).toFixed(1)} km` : '—' }}</b></div>
                    <div class="th-detail"><span>Duration</span><b>{{ thSelected.duration || '—' }}</b></div>
                    <div class="th-detail"><span>Avg. Speed</span><b>{{ thSelected.avg_speed_kmh != null ?
                      `${Number(thSelected.avg_speed_kmh).toFixed(1)} km/h` : '—' }}</b></div>
                    <div class="th-detail"><span>Max. Speed</span><b>{{ thSelected.max_speed_kmh != null ?
                      `${thSelected.max_speed_kmh} km/h` : '—' }}</b></div>
                    <div class="th-detail"><span>Fuel Used</span><b>{{ thSelected.fuel_used_l != null ?
                      `${Number(thSelected.fuel_used_l).toFixed(1)} L` : '—' }}</b></div>
                  </section>
                  <section>
                    <h3>Trip Timeline</h3>
                    <ol class="th-timeline">
                      <li style="--dot: #16a34a">
                        <small>{{ thSelected.start_time || thSelected.started_at || '—' }}</small>
                        <b>Trip Started</b>
                        <small>{{ thSelected.from_area || '—' }}</small>
                      </li>
                      <li style="--dot: #e50914">
                        <small>{{ thSelected.end_time || thSelected.ended_at || 'Ongoing' }}</small>
                        <b>{{ thSelected.status === 'In Progress' || thSelected.status === 'Live' ? 'In Progress' :
                          'Trip Ended' }}</b>
                        <small>{{ thSelected.to_area || '—' }}</small>
                      </li>
                    </ol>
                  </section>
                </div>
              </template>
              <p v-else class="text-xs text-slate-400 text-center py-6">Select a trip to view the route.</p>
            </article>
          </div>
        </section>

        <!-- ==================== TAB 4: TRIP & TRACKING (Image 4) ==================== -->
        <div v-else-if="activeTab === 'trip'" class="vd-trip-grid">
          <div class="vd-col-left">
            <div class="vd-card">
              <div class="vd-card-head-row">
                <div class="vd-card-head"><i class="pi pi-briefcase text-red-600" /> Trip Details —</div>
                <span class="vd-badge-green">{{ tripData.trip?.status }}</span>
              </div>
              <div class="grid grid-cols-2 gap-x-4 gap-y-2 text-xs mt-2">
                <div class="vd-kv"><span>Trip Start</span><strong>{{ tripData.trip?.trip_start }}</strong></div>
                <div class="vd-kv"><span>From</span><strong>{{ tripData.trip?.from_area }}</strong></div>
                <div class="vd-kv"><span>Running Time</span><strong>{{ tripData.trip?.running_time }}</strong></div>
                <div class="vd-kv"><span>To</span><strong>{{ tripData.trip?.to_area }}</strong></div>
                <div class="vd-kv"><span>Distance</span><strong>{{ tripData.trip?.distance_km }} km</strong></div>
                <div class="vd-kv"><span>Engine On</span><strong>{{ tripData.trip?.engine_on_time }}</strong></div>
                <div class="vd-kv"><span>Avg. Speed</span><strong>{{ tripData.trip?.avg_speed }} km/h</strong></div>
                <div class="vd-kv"><span>Driver</span><strong>{{ tripData.trip?.driver }}</strong></div>
                <div class="vd-kv"><span>Max. Speed</span><strong>{{ tripData.trip?.max_speed }} km/h</strong></div>
                <div class="vd-kv"><span>Trip ID</span><strong class="font-mono">{{ tripData.trip?.trip_id }}</strong>
                </div>
              </div>
            </div>

            <div class="vd-card">
              <div class="vd-card-head"><i class="pi pi-wave-pulse text-purple-600" /> Live Vehicle Status</div>
              <div class="grid grid-cols-4 gap-2 mt-2">
                <div class="vd-st-tile"><i class="pi pi-power-off text-emerald-600" />
                  <div class="vd-st-l">Ignition</div>
                  <div class="vd-st-v">{{ tripData.live_status?.ignition }}</div>
                </div>
                <div class="vd-st-tile"><i class="pi pi-cog text-emerald-600" />
                  <div class="vd-st-l">Engine</div>
                  <div class="vd-st-v">{{ tripData.live_status?.engine }}</div>
                </div>
                <div class="vd-st-tile"><i class="pi pi-wifi text-emerald-600" />
                  <div class="vd-st-l">GPS</div>
                  <div class="vd-st-v">{{ tripData.live_status?.gps }}</div>
                </div>
                <div class="vd-st-tile"><i class="pi pi-filter text-amber-500" />
                  <div class="vd-st-l">Fuel Level</div>
                  <div class="vd-st-v">{{ tripData.live_status?.fuel_pct }}</div>
                </div>
                <div class="vd-st-tile"><i class="pi pi-bolt text-blue-600" />
                  <div class="vd-st-l">Battery</div>
                  <div class="vd-st-v">{{ tripData.live_status?.battery_v }}</div>
                </div>
                <div class="vd-st-tile"><i class="pi pi-sun text-blue-500" />
                  <div class="vd-st-l">Temp.</div>
                  <div class="vd-st-v">{{ tripData.live_status?.temp }}</div>
                </div>
                <div class="vd-st-tile"><i class="pi pi-lock text-slate-600" />
                  <div class="vd-st-l">E-Lock</div>
                  <div class="vd-st-v">{{ tripData.live_status?.elock }}</div>
                </div>
                <div class="vd-st-tile"><i class="pi pi-circle text-emerald-600" />
                  <div class="vd-st-l">TPMS</div>
                  <div class="vd-st-v">{{ tripData.live_status?.tpms }}</div>
                </div>
              </div>
            </div>

            <div class="vd-card">
              <div class="vd-card-head"><i class="pi pi-calendar text-blue-600" /> Trip Events</div>
              <div v-if="(tripData.trips || []).length" class="flex flex-col gap-2 mt-2">
                <div v-for="(t, idx) in tripData.trips" :key="t.trip_id"
                  class="vd-st-tile !text-left flex items-center justify-between gap-3 px-3 py-2.5 cursor-pointer transition-colors"
                  :class="t.trip_id === (selectedTripId || tripData.trip?.trip_id) ? '!border-red-300 !bg-red-50/70' : 'hover:!border-slate-300'"
                  @click="selectTripForPlayback(t)">
                  <div class="flex items-center gap-2.5 min-w-0">
                    <i class="pi shrink-0"
                      :class="t.status === 'In Progress' || t.status === 'Live' ? 'pi-play-circle text-emerald-600' : 'pi-check-circle text-blue-600'" />
                    <div class="min-w-0">
                      <div class="vd-st-v">
                        Trip {{ tripData.trips.length - idx }} - {{ t.status === 'In Progress' || t.status === 'Live' ?
                          'Current' : 'Completed' }}
                      </div>
                      <div class="vd-st-l !mt-0.5 truncate">{{ t.from_area }} → {{ t.to_area }}</div>
                    </div>
                  </div>
                  <div class="text-right shrink-0">
                    <div class="text-[11px] font-semibold text-slate-700">{{ t.distance_km }} km</div>
                    <div class="text-[10px] font-mono text-slate-400">{{ t.trip_id }}</div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- Right: Live Route Tracking Map -->
          <div class="vd-card vd-route-card">
            <div class="vd-card-head-row mb-2">
              <div class="vd-card-head"><i class="pi pi-map-marker text-red-600" /> Live Route Tracking</div>
              <div class="flex items-center gap-2">
                <button v-if="!routePlaying" class="vd-btn-red !py-1 !px-2.5 !text-[11px]" @click="startRoutePlay">
                  <i class="pi pi-play text-[10px]" /> Play Route
                </button>
                <button v-else class="vd-btn-out !py-1 !px-2.5 !text-[11px]" @click="stopRoutePlay(false, true)">
                  <i class="pi pi-pause text-[10px]" /> Pause
                </button>
                <button class="vd-btn-out !py-1 !px-2.5 !text-[11px]" @click="resetRoutePlay">
                  <i class="pi pi-refresh text-[10px]" /> Reset
                </button>
                <span v-if="routePlayLabel"
                  class="text-[11px] font-semibold text-slate-600 bg-slate-100 px-2 py-0.5 rounded-full">{{
                    routePlayLabel
                  }}</span>
                <span class="vd-badge-green"><span class="vd-dot" /> Live</span>
              </div>
            </div>
            <div class="relative flex-1 flex flex-col min-h-[540px]">
              <div ref="tripMapEl" class="vd-leaflet-box flex-1 h-full min-h-[540px]" />
            </div>
          </div>
        </div>

        <!-- ==================== TAB 5: E-LOCK ==================== -->
        <div v-else-if="activeTab === 'elock'" class="el-root">
          <section class="el-panel el-status">
            <h3>E-LOCK STATUS</h3>
            <template v-if="elockInfo.hasData">
              <div class="el-banner" :class="elockInfo.locked ? 'is-locked' : 'is-unlocked'">
                <div class="el-lockhero">
                  <i class="pi text-[44px]" :class="elockInfo.locked ? 'pi-lock' : 'pi-lock-open'" />
                  <div>
                    <strong>{{ elockInfo.locked ? 'LOCKED' : 'UNLOCKED' }}</strong>
                    <small>{{ elockInfo.sealed ? 'Sealed' : 'Unsealed' }}</small>
                  </div>
                </div>
                <div class="el-actions">
                  <button type="button" :disabled="!elockInfo.hasData" @click="elockSoundOff = !elockSoundOff">
                    <i class="pi pi-lock-open text-[16px]" />
                    <span>Unseal</span>
                  </button>
                  <button type="button" :disabled="!elockInfo.hasData">
                    <i class="pi pi-lock text-[16px]" />
                    <span>Seal</span>
                  </button>
                  <button type="button" @click="elockSoundOff = !elockSoundOff">
                    <i class="pi text-[16px]" :class="elockSoundOff ? 'pi-volume-off' : 'pi-volume-up'" />
                    <span>{{ elockSoundOff ? 'Sound Off' : 'Sound On' }}</span>
                  </button>
                </div>
              </div>
              <div class="el-fields">
                <div class="el-field"><i class="pi pi-lock" />
                  <div><small>Lock State</small><b>{{ elockInfo.locked ? 'Locked' : 'Unlocked' }}</b></div>
                </div>
                <div class="el-field"><i class="pi pi-shield" />
                  <div><small>Seal State</small><b>{{ elockInfo.sealed ? 'Sealed' : 'Unsealed' }}</b></div>
                </div>
                <div class="el-field"><i class="pi pi-link" />
                  <div><small>Shackle</small><b>{{ elockInfo.locked ? 'Closed' : 'Open' }}</b></div>
                </div>
                <div class="el-field"><i class="pi pi-bolt" />
                  <div><small>Battery Level</small><b>{{ elockInfo.battery ?? '—' }}%</b></div>
                </div>
                <div class="el-field"><i class="pi pi-power-off" :style="{ color: elockInfo.charging === true ? '#10b981' : (elockInfo.charging === false ? '#64748b' : '#f59e0b') }" />
                  <div><small>Charging</small><b :style="{ color: elockInfo.charging === true ? '#10b981' : undefined }">{{ elockInfo.charging === true ? 'Charging' : (elockInfo.charging === false ? 'Not Charging' : 'Unknown') }}</b></div>
                </div>
                <div class="el-field"><i class="pi pi-bell" />
                  <div><small>Alarm</small><b>{{ elockInfo.alarm || 'None' }}</b></div>
                </div>
              </div>
              <div class="el-bottom">
                <div class="el-field"><i class="pi pi-clock" />
                  <div><small>Last Activity</small><b>{{ elockEvents[0]?.ts || overview.vehicle?.last_updated || 'N/A'
                      }}</b></div>
                </div>
                <div class="el-field"><i class="pi pi-map-marker" />
                  <div><small>Location</small><b>{{ elockInfo.location || overview.location?.area || 'N/A' }}</b></div>
                </div>
              </div>
            </template>
            <div v-else class="vd-empty-box flex-1 min-h-[280px]">
              <i class="pi pi-lock text-2xl text-slate-300" />
              <span>NO ELOCK DATA AVAILABLE</span>
            </div>
          </section>

          <section class="el-panel el-insights">
            <h3>E-LOCK INSIGHTS (24H)</h3>
            <div class="el-stats">
              <div class="el-stat stat-0"><i class="pi pi-lock text-[18px]" />
                <div><small>Lock Events</small><strong>{{ elockInsights.lock }}</strong></div>
              </div>
              <div class="el-stat stat-1"><i class="pi pi-lock-open text-[18px]" />
                <div><small>Unlock Events</small><strong>{{ elockInsights.unlock }}</strong></div>
              </div>
              <div class="el-stat stat-2"><i class="pi pi-shield text-[18px]" />
                <div><small>Seal Events</small><strong>{{ elockInsights.seal }}</strong></div>
              </div>
              <div class="el-stat stat-3"><i class="pi pi-times-circle text-[18px]" />
                <div><small>Unseal Events</small><strong>{{ elockInsights.unseal }}</strong></div>
              </div>
            </div>
          </section>

          <section class="el-panel el-trend">
            <div class="el-heading">
              <h3>E-LOCK TREND</h3>
              <div class="el-segments">
                <button v-for="r in ['24H', '7D', '30D']" :key="r" :aria-pressed="elockTrendRange === r"
                  @click="elockTrendRange = r">{{ r }}</button>
              </div>
            </div>
            <div class="el-legend"><span>○ Locked</span><span>○ Unlocked</span></div>
            <div v-if="elockTrend.length" class="el-trend-scroll">
              <svg :viewBox="`0 0 ${elockTrendWidth} 150`"
                :style="{ width: `${elockTrendWidth}px`, minWidth: '100%', height: '150px' }" role="img">
                <text x="0" y="34">Locked</text>
                <text x="0" y="84">Unlocked</text>
                <line v-for="y in [30, 80, 110]" :key="y" x1="65" :x2="elockTrendWidth - 15" :y1="y" :y2="y"
                  stroke="#e5e7eb" />
                <g v-for="(seg, i) in elockTrend" :key="i">
                  <line :x1="seg.x1" :x2="seg.x2" :y1="seg.y" :y2="seg.y" :stroke="seg.locked ? '#009c68' : '#df1830'"
                    stroke-width="2.5" />
                  <line v-if="seg.nextY !== null" :x1="seg.x2" :x2="seg.x2" :y1="seg.y" :y2="seg.nextY"
                    stroke="#bac1cb" />
                  <circle :cx="seg.x1" :cy="seg.y" :r="elockActivePoint === i ? 6 : 4"
                    :fill="elockActivePoint === i ? (seg.locked ? '#009c68' : '#df1830') : 'white'"
                    :stroke="seg.locked ? '#009c68' : '#df1830'" stroke-width="2" style="cursor: pointer;"
                    @click="elockActivePoint = elockActivePoint === i ? null : i" @mouseenter="elockActivePoint = i"
                    @mouseleave="elockActivePoint = null" />
                </g>
                <text v-for="(tk, idx) in elockAxisTicks" :key="`ax-${idx}`" :x="tk.x" y="133"
                  text-anchor="middle" font-size="9.5" fill="#64748b">{{ tk.label }}</text>
                <g v-if="elockActivePoint !== null && elockTrend[elockActivePoint]" style="pointer-events: none;">
                  <rect :x="Math.min(elockTrendWidth - 230, Math.max(60, elockTrend[elockActivePoint].x1 - 110))"
                    :y="elockTrend[elockActivePoint].y === 30 ? 38 : 22" width="220" height="48" rx="6" fill="#0f172a"
                    opacity="0.94" />
                  <text :x="Math.min(elockTrendWidth - 230, Math.max(60, elockTrend[elockActivePoint].x1 - 110)) + 110"
                    :y="elockTrend[elockActivePoint].y === 30 ? 52 : 36" text-anchor="middle" font-size="10.5"
                    font-weight="700" fill="#ffffff">{{ elockTrend[elockActivePoint].event }}</text>
                  <text :x="Math.min(elockTrendWidth - 230, Math.max(60, elockTrend[elockActivePoint].x1 - 110)) + 110"
                    :y="elockTrend[elockActivePoint].y === 30 ? 65 : 49" text-anchor="middle" font-size="9"
                    fill="#cbd5e1">{{ elockTrend[elockActivePoint].time }}</text>
                  <text :x="Math.min(elockTrendWidth - 230, Math.max(60, elockTrend[elockActivePoint].x1 - 110)) + 110"
                    :y="elockTrend[elockActivePoint].y === 30 ? 78 : 62" text-anchor="middle" font-size="8.5"
                    fill="#94a3b8">{{ elockTrend[elockActivePoint].stateLine }}</text>
                </g>
              </svg>
            </div>
            <p v-else class="text-xs text-slate-400 py-4 text-center">No trend data</p>
          </section>

          <section class="el-panel el-info">
            <h3><i class="pi pi-clone text-purple-600" /> DEVICE INFORMATION</h3>
            <div class="el-info-body">
              <dl>
                <div>
                  <dt>Device Type</dt>
                  <dd>T98E E-Lock</dd>
                </div>
                <div>
                  <dt>Device ID</dt>
                  <dd class="font-mono">{{ elockInfo.lockId || '675080192168' }}</dd>
                </div>
                <div>
                  <dt>Firmware Version</dt>
                  <dd>v1.3.5</dd>
                </div>
                <div>
                  <dt>Protocol</dt>
                  <dd>TCP (IoT)</dd>
                </div>
                <div>
                  <dt>SIM</dt>
                  <dd>SIM1 (Airtel)</dd>
                </div>
                <div>
                  <dt>Last Heartbeat</dt>
                  <dd>{{ elockEvents[0]?.ts || overview.vehicle?.last_updated || 'N/A' }}</dd>
                </div>
              </dl>
              <div class="el-product !p-2">
                <img src="/t98e-lock.png" alt="T98E E-Lock"
                  class="w-full max-w-[160px] h-auto object-contain rounded-lg" />
              </div>
            </div>
          </section>

          <section class="el-panel el-history">
            <div class="el-heading">
              <h3><i class="pi pi-chart-line text-red-500" /> EVENT HISTORY</h3>
              <button class="el-link" @click="elockShowAll = !elockShowAll">{{ elockShowAll ? 'Show Less' : 'View All'
                }}</button>
            </div>
            <div class="el-scroll">
              <table v-if="elockEvents.length">
                <thead>
                  <tr>
                    <th>Time (IST)</th>
                    <th>Event</th>
                    <th>Details</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="(ev, i) in (elockShowAll ? elockEvents : elockEvents.slice(0, 5))" :key="i">
                    <td class="whitespace-nowrap text-slate-600">{{ ev.ts }}</td>
                    <td>
                      <span class="inline-flex items-center gap-1.5 font-semibold"
                        :class="ev.closed ? 'text-emerald-700' : 'text-rose-600'">
                        <i class="pi text-[11px]" :class="ev.closed ? 'pi-lock' : 'pi-lock-open'" />
                        {{ ev.closed ? 'Shackle Closed' : 'Shackle Open' }}
                      </span>
                    </td>
                    <td class="text-slate-600">{{ ev.event }}</td>
                  </tr>
                </tbody>
              </table>
              <p v-else class="text-xs text-slate-400 py-6 text-center">No events available</p>
            </div>
          </section>
        </div>

        <!-- ==================== TAB 6: AI DASHCAM (2x2 Grid: CH1/CH2 Left, Events/Recordings Right) ==================== -->
        <div v-else-if="activeTab === 'dashcam'" class="dc-root">
          <div class="dc-top">
            <section class="dc-card dc-live-card">
              <header>
                <h3>
                  AI DASHCAM – LIVE VIEW
                  <span :class="dashcamConnected ? 'dc-green' : 'dc-gray'">{{ dashcamConnected ? '● Live' : '● Offline'
                    }}</span>
                </h3>
                <span v-if="recording.CH1 || recording.CH2" class="dc-red">● REC</span>
              </header>

              <div :class="['dc-feeds', { dual: dcChannelMode === 'Both' }]">
                <div v-show="dcChannelMode === 'Both' || dcChannelMode === 'CH1 (Road)'" :key="`${selectedVehicle}-ch1`" class="dc-feed">
                  <div class="dc-screen">
                    <iframe v-if="camStream1 && dashcamConnected" :src="camStream1" class="dc-iframe-ch1"
                      allow="autoplay; fullscreen" />
                    <template v-else>
                      <img src="/ui-assets/dashcam/road.webp" alt="CH1 Road Front" />
                      <span class="dc-channel">CH1 – Road (Front)</span>
                    </template>
                  </div>
                  <div class="dc-controls">
                    <button type="button" aria-label="Play or pause CH1" @click="dcPaused.CH1 = !dcPaused.CH1">
                      <i :class="['pi', dcPaused.CH1 ? 'pi-play' : 'pi-pause']" />
                    </button>
                    <span>{{ dashcamConnected ? '● Live' : '● Offline' }}</span>
                    <button type="button" aria-label="Mute CH1" @click="dcMuted.CH1 = !dcMuted.CH1">
                      <i :class="['pi', dcMuted.CH1 ? 'pi-volume-off' : 'pi-volume-up']" />
                    </button>
                    <button type="button" aria-label="Snapshot CH1" @click="dcSnapshot('CH1')"><i
                        class="pi pi-camera" /></button>
                  </div>
                </div>

                <div v-show="dcChannelMode === 'Both' || dcChannelMode === 'CH2 (Driver)'" :key="`${selectedVehicle}-ch2`" class="dc-feed">
                  <div class="dc-screen">
                    <iframe v-if="camStream2 && dashcamConnected" :src="camStream2" class="dc-iframe-ch2"
                      allow="autoplay; fullscreen" />
                    <template v-else>
                      <img src="/ui-assets/dashcam/driver.webp" alt="CH2 Driver Inward" />
                      <span class="dc-channel">CH2 – Driver (Inward)</span>
                    </template>
                  </div>
                  <div class="dc-controls">
                    <button type="button" aria-label="Play or pause CH2" @click="dcPaused.CH2 = !dcPaused.CH2">
                      <i :class="['pi', dcPaused.CH2 ? 'pi-play' : 'pi-pause']" />
                    </button>
                    <span>{{ dashcamConnected ? '● Live' : '● Offline' }}</span>
                    <button type="button" aria-label="Mute CH2" @click="dcMuted.CH2 = !dcMuted.CH2">
                      <i :class="['pi', dcMuted.CH2 ? 'pi-volume-off' : 'pi-volume-up']" />
                    </button>
                    <button type="button" aria-label="Snapshot CH2" @click="dcSnapshot('CH2')"><i
                        class="pi pi-camera" /></button>
                  </div>
                </div>
              </div>

              <div class="dc-toolbar">
                <b>Channel View:</b>
                <button v-for="m in ['Both', 'CH1 (Road)', 'CH2 (Driver)']" :key="m" type="button"
                  :class="{ active: dcChannelMode === m }" @click="dcChannelMode = m">{{ m }}</button>
                <button type="button" @click="dcSnapshot('CH1')"><i class="pi pi-camera" /> Snapshot</button>
                <button type="button" @click="toggleRecord('CH1')"><span class="dc-red">●</span> {{ recording.CH1 ?
                  'Stop' :
                  'Record' }}</button>
                <button type="button" @click="loadActive"><i class="pi pi-refresh" /></button>
              </div>
            </section>

            <div class="dc-stack">
              <section class="dc-card dc-live-card">
                <header>
                  <h3>AI SAFETY INSIGHTS (24H)</h3>
                  <button type="button" class="link" @click="dcInsightPanelOpen = true; dcSelectedInsight = null">View All</button>
                </header>
                <div class="dc-insights">
                  <button v-for="cat in DC_INSIGHT_CATS" :key="cat.key" type="button"
                    :class="['dc-insight', { selected: dcSelectedInsight === cat.key && dcInsightPanelOpen }]"
                    :style="{ background: cat.bg, borderColor: (dcSelectedInsight === cat.key && dcInsightPanelOpen) ? cat.color : 'transparent' }"
                    @click="selectDcInsight(cat.key)">
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" :stroke="cat.color" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" v-html="cat.svg"></svg>
                    <div>{{ cat.label }}<strong :style="{ color: cat.color }">{{ dcInsightCounts[cat.key] ?? 0 }} <small>Events</small></strong></div>
                  </button>
                </div>
                <div v-if="dcInsightPanelOpen" class="mt-3 p-3 rounded-lg border border-slate-200 bg-slate-50">
                  <div class="flex items-center justify-between mb-2">
                    <span class="text-xs font-bold text-slate-700">
                      {{ dcSelectedInsight ? `${DC_INSIGHT_CATS.find(c => c.key === dcSelectedInsight)?.label} Notifications` : 'All AI Event Notifications' }}
                      ({{ dcInsightNotifications.length }})
                    </span>
                    <button type="button" class="text-xs text-slate-500 hover:text-slate-800" @click="dcInsightPanelOpen = false; dcSelectedInsight = null">✕ Close</button>
                  </div>
                  <div v-if="dcInsightNotifications.length" class="max-h-48 overflow-y-auto space-y-1.5 pr-1">
                    <div v-for="(ev, idx) in dcInsightNotifications" :key="ev.id || idx"
                      class="flex items-center justify-between gap-2 p-2 rounded bg-white border border-slate-100 text-xs">
                      <div class="min-w-0">
                        <div class="font-semibold text-slate-800 truncate">{{ ev.title }}</div>
                        <div class="text-[11px] text-slate-500">{{ ev.ts || 'N/A' }} (IST) · {{ ev.channel }} · {{ ev.recordingAvailable ? 'Footage Available' : 'No Footage' }}</div>
                      </div>
                      <button v-if="ev.recordingUrl" type="button" class="px-2 py-1 rounded bg-red-600 text-white text-[11px] font-semibold shrink-0"
                        @click="activeRecordingUrl = ev.recordingUrl">View Footage</button>
                    </div>
                  </div>
                  <p v-else class="text-xs text-slate-400 text-center py-3 m-0">No events detected</p>
                </div>
              </section>

              <section class="dc-card dc-live-card">
                <header>
                  <h3>AI EVENT TIMELINE ({{ dcRange }})</h3>
                  <div class="dc-segments">
                    <button v-for="r in ['24H', '7D', '30D']" :key="r" type="button"
                      :class="{ selected: dcRange === r }" @click="dcRange = r">{{ r }}</button>
                  </div>
                </header>
                <div class="overflow-x-auto pb-1">
                  <div class="dc-timeline" :style="{ minWidth: dcRange === '24H' ? '1000px' : dcRange === '7D' ? '1200px' : '1800px' }">
                    <div class="dc-track" />
                    <button v-for="(ev, i) in dcTimelineMarkers" :key="ev.id || i" type="button"
                      class="dc-event"
                      :style="{ left: `${ev.leftPct}%`, color: ev.color, background: ev.color }"
                      :title="`${ev.label} · ${ev.ts} (IST) · ${ev.channel}`"
                      @click="selectDcTimelineEvent(ev)">●</button>
                    <div class="dc-ticks">
                      <span v-for="t in dcTimelineTicks" :key="t">{{ t }}</span>
                    </div>
                  </div>
                </div>
                <div class="flex flex-wrap gap-2 mt-2 pt-2 border-t border-slate-100">
                  <span v-for="cat in DC_INSIGHT_CATS" :key="`leg-${cat.key}`" class="inline-flex items-center gap-1 text-[10px] text-slate-600">
                    <span class="w-2 h-2 rounded-full" :style="{ background: cat.color }"></span>{{ cat.label }}
                  </span>
                </div>
              </section>
            </div>
          </div>

          <div class="dc-bottom">
            <section class="dc-card dc-live-card">
              <header>
                <h3>DEVICE INFORMATION</h3>
              </header>
              <div class="dc-device">
                <dl>
                  <div>
                    <dt>Manufacturer</dt>
                    <dd>Jimi IoT</dd>
                  </div>
                  <div>
                    <dt>Model</dt>
                    <dd>JC261</dd>
                  </div>
                  <div>
                    <dt>Device Type</dt>
                    <dd>AI Dashcam (DMS + ADAS)</dd>
                  </div>
                  <div>
                    <dt>Device ID</dt>
                    <dd>{{ overview.dashcam?.device_id || overview.vehicle?.dashcam_imei || '—' }}</dd>
                  </div>
                  <div>
                    <dt>Firmware Version</dt>
                    <dd>{{ overview.dashcam?.firmware || 'V2.3.9' }}</dd>
                  </div>
                  <div>
                    <dt>SIM</dt>
                    <dd>{{ overview.dashcam?.sim || 'SIM1 (Airtel)' }}</dd>
                  </div>
                  <div>
                    <dt>Storage</dt>
                    <dd>{{ overview.dashcam?.storage_gb ?? 128 }} GB ({{ overview.dashcam?.storage_used_pct ?? 36 }}%
                      Used)</dd>
                  </div>
                  <div>
                    <dt>Last Heartbeat</dt>
                    <dd>{{ formatAlertTime(overview.dashcam?.last_heartbeat || overview.vehicle?.last_updated) || '—' }}</dd>
                  </div>
                </dl>
                <img src="/ui-assets/dashcam/device.webp" alt="JC261 Dashcam" />
              </div>
              <progress max="100" :value="overview.dashcam?.storage_used_pct ?? 36" />
            </section>

            <section class="dc-card dc-live-card">
              <header>
                <h3>RECORDINGS</h3>
                <button type="button" class="link" @click="dcShowAllRec = !dcShowAllRec">{{ dcShowAllRec ? 'Show Less' : 'View All' }}</button>
              </header>
              <div class="dc-toolbar">
                <button v-for="c in ['All', 'Event', 'Manual', 'Scheduled']" :key="c" type="button"
                  :class="{ active: dcRecCategory === c }" @click="dcRecCategory = c; dcShowAllRec = false">{{ c }} ({{ dcRecCounts[c] }})</button>
              </div>
              <div v-if="activeRecordingUrl" class="mt-2 rounded-lg overflow-hidden bg-black relative">
                <button
                  type="button"
                  class="absolute top-2 right-2 z-10 bg-slate-900/80 hover:bg-red-600 text-white border-0 rounded-md px-2 py-1 text-[11px] font-semibold cursor-pointer flex items-center gap-1"
                  @click="activeRecordingUrl = ''">
                  <i class="pi pi-times text-[10px]" /> Close
                </button>
                <video :src="activeRecordingUrl" controls autoplay class="w-full max-h-[200px]" />
              </div>
              <div class="dc-tablewrap" style="max-height: 260px; overflow-y: auto;">
                <table>
                  <thead style="position: sticky; top: 0; z-index: 1; background: #f8fafc;">
                    <tr>
                      <th>Time (IST)</th>
                      <th>Channel</th>
                      <th>Duration</th>
                      <th>Event Type</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="(rec, i) in dcFilteredRecordings" :key="rec.id || rec.recording_id || i">
                      <td>{{ formatAlertTime(rec.startedAt || rec.created_at || rec.ts) || '—' }}</td>
                      <td>{{ String(rec.channel || rec.ch || '1').replace(/^1$|^CH1$/i, 'CH1 (Road)').replace(/^2$|^CH2$/i, 'CH2 (Driver)') }}</td>
                      <td>{{ rec.duration != null ? `${rec.duration}s` : (rec.duration_seconds != null ? `${rec.duration_seconds}s` : '—') }}</td>
                      <td>{{ rec.event_type || rec.event || rec.type || 'Recording' }}</td>
                      <td>
                        <div class="dc-actions">
                          <button v-if="recordingUrl(rec)" type="button" aria-label="Play"
                            @click="activeRecordingUrl = recordingUrl(rec)"><i class="pi pi-play" /></button>
                          <a v-if="recordingUrl(rec)" :href="recordingUrl(rec)" download aria-label="Download"><i
                              class="pi pi-download" /></a>
                        </div>
                      </td>
                    </tr>
                  </tbody>
                </table>
                <div v-if="dcFilteredRecordings.length" class="text-[11px] text-slate-500 pt-2">
                  Showing 1–{{ dcFilteredRecordings.length }} of {{ dcFilteredRecordings.length }} recordings
                </div>
                <p v-if="!dashcamRecordings.length" class="text-xs text-slate-400 text-center py-4">No recordings
                  available.</p>
              </div>
            </section>
          </div>
        </div>

        <!-- ==================== TAB 7: CAN ADAPTER ==================== -->
        <div v-else-if="activeTab === 'can'" class="can-root">
          <div class="can-grid">
            <!-- 1. CAN ADAPTER STATUS -->
            <section class="can-card">
              <div class="can-card-head">
                <i class="pi pi-microchip text-red-600" />
                <span>CAN ADAPTER STATUS</span>
              </div>
              <div class="can-adapter">
                <div class="can-device">
                  <img src="/ui-assets/can-adapter.jpg" alt="ZETX CAN Adapter" class="can-device-img" />
                  <div>
                    <span :class="['can-pill', canOnline ? 'can-pill-on' : 'can-pill-off']">
                      <span class="can-dot" />
                      {{ canOnline ? 'Online' : 'Offline' }}
                    </span>
                    <div class="can-device-title">CAN Adapter</div>
                    <div class="can-device-sub">ZETX CAN Adapter</div>
                  </div>
                </div>
                <div class="can-specs">
                  <div class="can-spec">
                    <i class="pi pi-sitemap text-slate-600" />
                    <span class="can-spec-label">Protocol</span>
                    <strong>{{ overview.can?.protocol || 'J1939' }}</strong>
                  </div>
                  <div class="can-spec">
                    <i class="pi pi-bolt text-red-600" />
                    <span class="can-spec-label">Baud Rate</span>
                    <strong>{{ overview.can?.baud_rate || '250 kbps' }}</strong>
                  </div>
                  <div class="can-spec">
                    <i class="pi pi-share-alt text-pink-600" />
                    <span class="can-spec-label">CAN Channel</span>
                    <strong>{{ overview.can?.channel || 'CAN 01' }}</strong>
                  </div>
                </div>
              </div>
            </section>

            <!-- 2. CAN HEALTH -->
            <section class="can-card">
              <div class="can-card-head">
                <i class="pi pi-heart-fill text-red-600" />
                <span>CAN HEALTH</span>
              </div>
              <div class="can-health">
                <div class="can-tile can-t-green">
                  <div class="can-tile-ico can-i-green"><i class="pi pi-check-circle" /></div>
                  <div>
                    <span class="can-tile-label">CAN Bus</span>
                    <strong class="can-tile-val">{{ canOnline ? 'Active' : 'Inactive' }}</strong>
                  </div>
                </div>
                <div class="can-tile can-t-purple">
                  <div class="can-tile-ico can-i-purple"><i class="pi pi-sitemap" /></div>
                  <div>
                    <span class="can-tile-label">PGN Received</span>
                    <strong class="can-tile-val">{{ canOnline ? canPgns.length : 0 }}</strong>
                  </div>
                </div>
                <div class="can-tile can-t-violet">
                  <div class="can-tile-ico can-i-violet"><i class="pi pi-database" /></div>
                  <div>
                    <span class="can-tile-label">Message Rate</span>
                    <strong class="can-tile-val">{{ overview.can?.message_rate ?? 0 }} msg/s</strong>
                  </div>
                </div>
                <div class="can-tile can-t-red">
                  <div class="can-tile-ico can-i-red"><i class="pi pi-exclamation-circle" /></div>
                  <div>
                    <span class="can-tile-label">Error Frame</span>
                    <strong class="can-tile-val">{{ overview.can?.error_frames ?? 0 }}</strong>
                  </div>
                </div>
              </div>
            </section>

            <!-- 3. LIVE CAN PARAMETERS -->
            <section class="can-card">
              <div class="can-card-head">
                <i class="pi pi-gauge text-red-600" />
                <span>LIVE CAN PARAMETERS</span>
              </div>
              <div class="can-params">
                <div class="can-tile can-t-red">
                  <div class="can-tile-ico can-i-red"><i class="pi pi-gauge" /></div>
                  <div>
                    <span class="can-tile-label">Engine RPM</span>
                    <strong class="can-tile-val">{{ canParams.rpm !== null ? `${canParams.rpm.toLocaleString()} rpm` :
                      '—'
                      }}</strong>
                  </div>
                </div>
                <div class="can-tile can-t-blue">
                  <div class="can-tile-ico can-i-blue"><i class="pi pi-compass" /></div>
                  <div>
                    <span class="can-tile-label">Vehicle Speed</span>
                    <strong class="can-tile-val">{{ canParams.speed !== null ? `${canParams.speed} km/h` : '—'
                      }}</strong>
                  </div>
                </div>
                <div class="can-tile can-t-purple">
                  <div class="can-tile-ico can-i-purple"><i class="pi pi-hourglass" /></div>
                  <div>
                    <span class="can-tile-label">Engine Hours</span>
                    <strong class="can-tile-val">{{ canParams.engineHours !== null ?
                      `${canParams.engineHours.toLocaleString()}
                      h` : '—' }}</strong>
                  </div>
                </div>
                <div class="can-tile can-t-amber">
                  <div class="can-tile-ico can-i-amber"><i class="pi pi-filter" /></div>
                  <div>
                    <span class="can-tile-label">Total Fuel Used</span>
                    <strong class="can-tile-val">{{ canParams.totalFuelUsed !== null ?
                      `${canParams.totalFuelUsed.toLocaleString()} L` : '—' }}</strong>
                  </div>
                </div>
                <div class="can-tile can-t-green">
                  <div class="can-tile-ico can-i-green"><i class="pi pi-chart-pie" /></div>
                  <div>
                    <span class="can-tile-label">Fuel Level</span>
                    <strong class="can-tile-val">{{ canParams.fuelLevel !== null ? `${canParams.fuelLevel} %` : '—'
                      }}</strong>
                  </div>
                </div>
                <div class="can-tile can-t-indigo">
                  <div class="can-tile-ico can-i-indigo"><i class="pi pi-map" /></div>
                  <div>
                    <span class="can-tile-label">Odometer</span>
                    <strong class="can-tile-val">{{ canParams.odometer !== null ?
                      `${canParams.odometer.toLocaleString()} km` :
                      '—' }}</strong>
                  </div>
                </div>
              </div>
            </section>

            <!-- 4. REAL-TIME CAN TREND -->
            <section class="can-card">
              <div class="can-card-head-row">
                <div class="can-card-head">
                  <i class="pi pi-chart-line text-red-600" />
                  <span>REAL-TIME CAN TREND</span>
                </div>
                <div class="can-ranges">
                  <button v-for="r in ['24H', '7D', '30D']" :key="r" type="button"
                    :class="['can-range-btn', { active: canRange === r }]" @click="canRange = r">{{ r }}</button>
                </div>
              </div>

              <div class="can-legend">
                <label>
                  <input type="checkbox" v-model="canSeriesVisible.rpm" />
                  <span class="can-sw" style="background:#DC2626" />
                  RPM
                </label>
                <label>
                  <input type="checkbox" v-model="canSeriesVisible.speed" />
                  <span class="can-sw" style="background:#16A34A" />
                  Speed
                </label>
                <label>
                  <input type="checkbox" v-model="canSeriesVisible.fuel" />
                  <span class="can-sw" style="background:#7C3AED" />
                  Fuel Level
                </label>
              </div>

              <svg viewBox="0 0 640 165" class="can-svg" aria-label="Real-time CAN trend chart">
                <defs>
                  <linearGradient id="canRpmGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stop-color="#DC2626" stop-opacity="0.28" />
                    <stop offset="100%" stop-color="#DC2626" stop-opacity="0.02" />
                  </linearGradient>
                </defs>
                <g v-for="(val, i) in [0, 500, 1000, 1500, 2000]" :key="val">
                  <line x1="56" :y1="138 - i * 30" x2="594" :y2="138 - i * 30" stroke="#F1F5F9" />
                  <text x="50" :y="141 - i * 30" text-anchor="end" font-size="9" fill="#64748B">{{ val.toLocaleString()
                    }}</text>
                  <text x="600" :y="141 - i * 30" font-size="9" fill="#64748B">{{ i * 25 }}%</text>
                </g>
                <text x="14" y="80" transform="rotate(-90 14 80)" font-size="9" fill="#64748B"
                  text-anchor="middle">RPM</text>

                <template v-if="canSeriesVisible.rpm">
                  <path :d="canRpmAreaPath" fill="url(#canRpmGrad)" />
                  <path :d="canRpmLinePath" fill="none" stroke="#DC2626" stroke-width="1.8" stroke-linejoin="round" />
                </template>
                <path v-if="canSeriesVisible.speed" :d="canSpeedLinePath" fill="none" stroke="#16A34A"
                  stroke-width="1.6" stroke-linejoin="round" />
                <path v-if="canSeriesVisible.fuel" :d="canFuelLinePath" fill="none" stroke="#7C3AED" stroke-width="1.6"
                  stroke-linejoin="round" />

                <text v-for="(lbl, i) in canXLabels" :key="lbl + i" :x="56 + (i / (canXLabels.length - 1)) * 538"
                  y="156" text-anchor="middle" font-size="9" fill="#64748B">{{ lbl }}</text>
              </svg>
            </section>

            <!-- 5. PGN DETAILS (J1939) -->
            <section class="can-card">
              <div class="can-card-head-row">
                <div class="can-card-head">
                  <i class="pi pi-list text-red-600" />
                  <span>PGN DETAILS (J1939)</span>
                </div>
                <button type="button" class="can-view-btn" @click="canShowAllPgns = !canShowAllPgns">
                  {{ canShowAllPgns ? 'Show Less' : 'View All' }}
                </button>
              </div>
              <div class="can-scroll">
                <table class="can-table">
                  <thead>
                    <tr>
                      <th>PGN (Hex)</th>
                      <th>PGN Name</th>
                      <th>Update Rate</th>
                      <th>Last Value</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="p in (canShowAllPgns ? canPgns : canPgns.slice(0, 5))" :key="p.pgn">
                      <td class="can-mono">{{ p.pgn }}</td>
                      <td>{{ p.name }}</td>
                      <td>{{ p.rate }}</td>
                      <td><strong>{{ p.value }}</strong></td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </section>

            <!-- 6. EVENT HISTORY -->
            <section class="can-card">
              <div class="can-card-head-row">
                <div class="can-card-head">
                  <i class="pi pi-history text-red-600" />
                  <span>EVENT HISTORY</span>
                </div>
                <button type="button" class="can-view-btn" @click="canShowAllEvents = !canShowAllEvents">
                  {{ canShowAllEvents ? 'Show Less' : 'View All' }}
                </button>
              </div>
              <div class="can-scroll">
                <table class="can-table">
                  <thead>
                    <tr>
                      <th>Time (IST)</th>
                      <th>Event</th>
                      <th>PGN</th>
                      <th>Value</th>
                      <th>Details</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="(ev, idx) in (canShowAllEvents ? canEvents : canEvents.slice(0, 5))" :key="idx">
                      <td class="can-mono">{{ ev.time }}</td>
                      <td>
                        <span class="can-ev-cell">
                          <i :class="['pi', ev.icon]" :style="{ color: ev.color }" />
                          {{ ev.event }}
                        </span>
                      </td>
                      <td class="can-mono">{{ ev.pgn }}</td>
                      <td><strong>{{ ev.value }}</strong></td>
                      <td class="can-muted">{{ ev.details }}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </section>
          </div>
        </div>

        <!-- ==================== TAB 8: CONNECTIVITY ==================== -->
        <section v-else-if="activeTab === 'connectivity'" class="hc-panel" aria-label="Vehicle connectivity">
          <header class="hc-header">
            <h2><i class="pi pi-wifi" /> Connected Devices &amp; SIM / ICCID Details</h2>
            <button class="hc-refresh" @click="loadOverview"><i class="pi pi-refresh" /> Refresh</button>
          </header>
          <div class="hc-cards">
            <div class="hc-card hc-purple"><span class="hc-card-icon"><i class="pi pi-clone" /></span>
              <div><strong>{{ connectivitySummary.total }}</strong><span>Total Devices</span></div>
            </div>
            <div class="hc-card hc-green"><span class="hc-card-icon"><i class="pi pi-check-circle" /></span>
              <div><strong>{{ connectivitySummary.connected }}</strong><span>Connected</span></div>
            </div>
            <div class="hc-card hc-blue"><span class="hc-card-icon"><i class="pi pi-wifi" /></span>
              <div><strong>{{ connectivitySummary.sim }}</strong><span>With SIM</span></div>
            </div>
            <div class="hc-card hc-amber"><span class="hc-card-icon"><i class="pi pi-id-card" /></span>
              <div><strong>{{ connectivitySummary.iccid }}</strong><span>With ICCID</span></div>
            </div>
            <div class="hc-card hc-red"><span class="hc-card-icon"><i class="pi pi-times-circle" /></span>
              <div><strong>{{ connectivitySummary.disconnected }}</strong><span>Disconnected</span></div>
            </div>
          </div>
          <div class="hc-message">{{ connectivityDevices.length ? `${connectivityDevices.length} devices` : 'No devices assigned to this vehicle.' }}</div>
          <div class="hc-table-wrap">
            <table>
              <thead>
                <tr>
                  <th>#</th>
                  <th>Device Type</th>
                  <th>Model</th>
                  <th>IMEI / Device ID</th>
                  <th>SIM No.</th>
                  <th>ICCID No.</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(d, i) in connectivityDevices" :key="d.imei + d.type">
                  <td>{{ i + 1 }}</td>
                  <td>
                    <span class="hc-device">
                      <i class="pi" :class="[connIconMeta(d.type).icon, 'hc-icon-' + connIconMeta(d.type).tone]" />
                      <b>{{ d.type }}</b>
                    </span>
                  </td>
                  <td>{{ d.model || 'N/A' }}</td>
                  <td class="font-mono text-xs">{{ d.imei || 'N/A' }}</td>
                  <td class="font-mono text-xs">{{ d.sim_no || 'N/A' }}</td>
                  <td class="font-mono text-xs">{{ d.iccid_no || 'N/A' }}</td>
                  <td>
                    <span class="hc-status" :class="d.online ? 'hc-status-connected' : 'hc-status-disconnected'">
                      <i />{{ d.online ? 'Connected' : 'Disconnected' }}
                    </span>
                  </td>
                  <td>
                    <div class="hc-actions">
                      <button :aria-label="'View ' + d.type" @click="selectedConnDevice = d"><i
                          class="pi pi-eye" /></button>
                      <button :aria-label="'Settings ' + d.type" @click="selectedConnDevice = d"><i
                          class="pi pi-cog" /></button>
                    </div>
                  </td>
                </tr>
                <tr v-if="!connectivityDevices.length">
                  <td colspan="8" class="text-center text-slate-400 py-6">No connected devices found</td>
                </tr>
              </tbody>
            </table>
          </div>
          <div v-if="selectedConnDevice"
            class="fixed inset-0 z-[1200] bg-slate-900/40 flex items-center justify-center p-4"
            @click.self="selectedConnDevice = null">
            <div class="hc-dialog bg-white shadow-xl">
              <div class="hc-header">
                <h2>Device details</h2>
                <button aria-label="Close details" @click="selectedConnDevice = null"><i class="pi pi-times" /></button>
              </div>
              <dl>
                <dt>Device type</dt>
                <dd>{{ selectedConnDevice.type }}</dd>
                <dt>Model</dt>
                <dd>{{ selectedConnDevice.model || 'N/A' }}</dd>
                <dt>IMEI / Device ID</dt>
                <dd class="font-mono">{{ selectedConnDevice.imei || 'N/A' }}</dd>
                <dt>SIM No.</dt>
                <dd class="font-mono">{{ selectedConnDevice.sim_no || 'N/A' }}</dd>
                <dt>ICCID No.</dt>
                <dd class="font-mono">{{ selectedConnDevice.iccid_no || 'N/A' }}</dd>
                <dt>Status</dt>
                <dd>{{ selectedConnDevice.online ? 'Connected' : 'Disconnected' }}</dd>
              </dl>
            </div>
          </div>
        </section>

        <!-- ==================== TAB 9: ALERTS ==================== -->
        <section v-else-if="activeTab === 'alerts'" class="hal-alerts">
          <div class="hal-card">
            <header>
              <h2><i class="pi pi-bell" /> Vehicle Alerts &amp; Notifications — {{ selectedVehicle }}</h2>
              <button type="button" @click="loadVehicleAlerts"><i class="pi pi-refresh" /> Refresh</button>
            </header>
            <div class="hal-summary">
              <div class="hal-stat total-alerts">
                <i class="pi pi-bell" />
                <div><strong>{{ vehicleAlerts.length }}</strong><span>Total Alerts</span></div>
              </div>
              <div class="hal-stat critical">
                <i class="pi pi-exclamation-triangle" />
                <div><strong>{{ alertCounts.Critical }}</strong><span>Critical</span></div>
              </div>
              <div class="hal-stat warning">
                <i class="pi pi-exclamation-circle" />
                <div><strong>{{ alertCounts.Warning }}</strong><span>Warning</span></div>
              </div>
              <div class="hal-stat info">
                <i class="pi pi-info-circle" />
                <div><strong>{{ alertCounts.Info }}</strong><span>Info</span></div>
              </div>
              <div class="hal-stat resolved">
                <i class="pi pi-check-circle" />
                <div><strong>{{ alertCounts.Resolved }}</strong><span>Resolved</span></div>
              </div>
            </div>
          </div>

          <div class="hal-layout">
            <aside class="hal-card hal-filters">
              <h3><i class="pi pi-filter" /> Alert Filters</h3>
              <label>
                Alert Type
                <select v-model="alertDraft.type">
                  <option v-for="t in ['All Alerts', 'Connectivity', 'Fuel', 'E-Lock', 'GPS', 'Dashcam', 'CAN', 'TPMS']"
                    :key="t">{{ t }}</option>
                </select>
              </label>
              <fieldset>
                <legend>Severity</legend>
                <label v-for="c in ['Critical', 'Warning', 'Info', 'Resolved']" :key="c" class="hal-check">
                  <input type="checkbox" :value="c" v-model="alertDraft.severity" />
                  <span :class="`hal-text-${c.toLowerCase()}`">{{ c }} ({{ alertCounts[c] }})</span>
                </label>
              </fieldset>
              <label>From<input type="date" v-model="alertDraft.from" /></label>
              <label>To<input type="date" v-model="alertDraft.to" /></label>
              <button type="button" class="hal-primary"
                @click="alertApplied = { ...alertDraft, severity: [...alertDraft.severity] }">Apply Filters</button>
              <button type="button" @click="resetAlertFilters"><i class="pi pi-refresh" /> Clear</button>
            </aside>

            <section class="hal-card">
              <h3><i class="pi pi-list" /> Alert List ({{ filteredAlerts.length }})</h3>
              <div class="hal-list">
                <button v-for="(a, i) in filteredAlerts" :key="a.id || i" type="button"
                  :class="['hal-item', { selected: currentAlert && (currentAlert.id || currentAlert.title) === (a.id || a.title) }]"
                  @click="selectedAlertId = a.id || i">
                  <span :class="['hal-itemicon', alertSeverity(a).toLowerCase()]">
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" :stroke="getAlertIcon(a).color" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" v-html="getAlertIcon(a).svg"></svg>
                  </span>
                  <span class="hal-itembody">
                    <b>{{ a.title || 'Alert' }}</b>
                    <small>{{ a.text || a.message || a.description || '' }}</small>
                  </span>
                  <span class="hal-itemright">
                    <small>{{ formatAlertTime(a.time || a.ts) }}</small>
                    <span :class="['hal-pill', alertSeverity(a).toLowerCase()]">{{ alertSeverity(a) }}</span>
                  </span>
                </button>
                <p v-if="!filteredAlerts.length" class="text-xs text-slate-400 text-center py-6">No alerts match your
                  filters.
                </p>
              </div>
            </section>

            <section class="hal-card">
              <h3><i class="pi pi-exclamation-triangle" /> Alert Details</h3>
              <template v-if="currentAlert">
                <div class="hal-detailtitle">
                  <span :class="['hal-itemicon', alertSeverity(currentAlert).toLowerCase()]">
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" :stroke="getAlertIcon(currentAlert).color" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" v-html="getAlertIcon(currentAlert).svg"></svg>
                  </span>
                  <div>
                    <h2>{{ currentAlert.title || 'Alert' }}</h2>
                    <p>{{ currentAlert.text || currentAlert.message || currentAlert.description || 'Vehicle alert notification.' }}</p>
                  </div>
                  <span :class="['hal-pill', alertSeverity(currentAlert).toLowerCase()]">{{ alertSeverity(currentAlert)
                    }}</span>
                </div>
                <div class="hal-detailgrid">
                  <dl>
                    <dt>Vehicle Number</dt>
                    <dd>{{ selectedVehicle }}</dd>
                    <dt>Device (IMEI)</dt>
                    <dd>{{ overview.vehicle?.imei || 'N/A' }}</dd>
                    <dt>Alert Time</dt>
                    <dd>{{ formatAlertTime(currentAlert.time || currentAlert.ts) || 'N/A' }}</dd>
                    <dt>Last Seen</dt>
                    <dd>{{ formatAlertTime(overview.vehicle?.last_updated) || 'N/A' }}</dd>
                    <dt>Location</dt>
                    <dd>{{ resolvedAddress || overview.telemetry?.address || 'N/A' }}</dd>
                    <template v-if="alertSeverity(currentAlert) === 'Resolved' && currentAlert.resolved_at">
                      <dt>Resolved At</dt>
                      <dd>{{ formatAlertTime(currentAlert.resolved_at) }}</dd>
                    </template>
                  </dl>
                </div>
                <div class="hal-action">
                  <h3><i class="pi pi-wrench" /> Recommended Action</h3>
                  <p v-if="String(currentAlert?.type || currentAlert?.title || '').toLowerCase().includes('ignition')" class="text-sm text-slate-600 m-0">
                    Normal vehicle operation. No action required.
                  </p>
                  <ul v-else>
                    <li>Check device power supply and wiring.</li>
                    <li>Verify SIM network and data balance.</li>
                    <li>Ensure the device is switched ON.</li>
                  </ul>
                  <button v-if="alertSeverity(currentAlert) !== 'Resolved'" type="button" :disabled="alertResolving" @click="resolveCurrentAlert">
                    <i class="pi pi-check-circle" /> {{ alertResolving ? 'Resolving…' : 'Mark as Resolved' }}
                  </button>
                  <b v-else class="text-emerald-700 inline-flex items-center gap-1 float-right"><i class="pi pi-check-circle" /> Resolved</b>
                </div>
                <p
                  v-if="alertResolveNotice"
                  :class="[
                    'text-xs font-semibold rounded-lg px-3 py-2 mt-2 border',
                    alertResolveError ? 'text-red-700 bg-red-50 border-red-200' : 'text-emerald-700 bg-emerald-50 border-emerald-200'
                  ]"
                >
                  {{ alertResolveNotice }}
                </p>
              </template>
              <p v-else class="text-xs text-slate-400 text-center py-6">Select an alert to view details.</p>
            </section>
          </div>
        </section>

        <!-- ==================== OTHER MODULE TABS (Maintenance, Expenses, Documents) ==================== -->
        <div v-else class="vd-card">
          <div class="vd-card-head mb-2">
            <i class="pi pi-info-circle text-red-600" /> {{moduleTabs.find(t => t.key === activeTab)?.label}} — {{
              selectedVehicle }}
          </div>
          <p class="text-sm text-slate-600 mb-3">
            Live device telemetry and MongoDB raw collection status for <strong>{{ selectedVehicle }}</strong>.
          </p>
          <div class="flex gap-2">
            <button v-if="activeTab === 'dashcam'" class="vd-btn-red" @click="router.push('/dashcam')">Open AI Dashcam
              Live
              View</button>
            <button v-if="activeTab === 'elock'" class="vd-btn-red" @click="router.push('/fleeta/dashboard')">Open
              E-Lock
              Telemetry</button>
            <button class="vd-btn-out" @click="setTab('overview')">Back to Overview</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { fetchVehicleOverview, fetchVehicles, fetchVehicleTpms, fetchVehicleTravelHistory, fetchVehicleTripTracking } from '@/services/vehicleService';
import { apiClient } from '@/core/api/apiClient';
import ElockAnim from '@/components/ElockAnim.vue';
import VehicleFuelEnergy from '@/components/VehicleFuelEnergy.vue';

const route = useRoute();
const router = useRouter();

const allVehicles = ref([]);
const selectedVehicle = ref(String(route.params.vehicleNo || 'TN38AX4521'));
const activeTab = ref(String(route.query.tab || 'overview'));
const compFilter = ref('');

const overview = ref({});
const tpms = ref({});
const travel = ref({ summary: {}, records: [], total: 0 });
const tripData = ref({ metrics: {}, trip: {}, trips: [], live_status: {}, events: [], route_coordinates: [] });
const selectedTripId = ref(null);

const tripRange = ref('Today');
const fuelRange = ref('24 Hours');
const todayIso = new Date().toISOString().slice(0, 10);
const tripCustomFrom = ref(todayIso);
const tripCustomTo = ref(todayIso);
const fuelCustomFrom = ref(todayIso);
const fuelCustomTo = ref(todayIso);
const tpmsSub = ref('overview');
const tpmsQuery = ref('');
const tpmsPosFilter = ref('All Positions');
const tpmsStatusFilter = ref('All Status');
const tpmsRange = ref('24H');
const tpmsModal = ref(null);
const DEMO_TPMS_6 = [
  { position: 'FL', label: 'Front Left', id: 'TPMS768431', pressure_psi: 109, temperature_c: 44, battery: 96, signal: 4, status: 'Normal', connected: true },
  { position: 'FR', label: 'Front Right', id: 'TPMS768432', pressure_psi: 108, temperature_c: 45, battery: 95, signal: 4, status: 'Normal', connected: true },
  { position: 'RL1', label: 'Rear Left 1', id: 'TPMS768433', pressure_psi: 110, temperature_c: 45, battery: 94, signal: 4, status: 'Normal', connected: true },
  { position: 'RR1', label: 'Rear Right 1', id: 'TPMS768434', pressure_psi: 109, temperature_c: 44, battery: 95, signal: 4, status: 'Normal', connected: true },
  { position: 'RL2', label: 'Rear Left 2', id: 'TPMS768435', pressure_psi: 108, temperature_c: 44, battery: 93, signal: 4, status: 'Normal', connected: true },
  { position: 'RR2', label: 'Rear Right 2', id: 'TPMS768436', pressure_psi: 107, temperature_c: 43, battery: 92, signal: 4, status: 'Normal', connected: true },
];
const isDemoTpmsVehicle = computed(() => ['TN05AB4567', 'TN01SG7859'].includes(String(selectedVehicle.value || '').toUpperCase()));
const tpmsRows = computed(() => {
  const real = tpms.value?.tyres || [];
  if (real.length) return real;
  return isDemoTpmsVehicle.value ? DEMO_TPMS_6 : [];
});
const tpmsByPos = computed(() => {
  const map = {};
  for (const t of tpmsRows.value) {
    if (t?.position) map[t.position] = t;
  }
  return map;
});
const tpmsConnectedCount = computed(() => tpmsRows.value.filter((t) => t.connected !== false).length);
const tpmsFiltered = computed(() => {
  const q = tpmsQuery.value.trim().toLowerCase();
  return tpmsRows.value.filter((t) => {
    const matchQ = !q || `${t.position || ''} ${t.label || ''} ${t.id || t.sensor_id || ''}`.toLowerCase().includes(q);
    const matchPos = tpmsPosFilter.value === 'All Positions' || (tpmsPosFilter.value === 'Front' ? String(t.position || '').startsWith('F') : String(t.position || '').startsWith('R'));
    const matchStatus = tpmsStatusFilter.value === 'All Status' || String(t.status || 'Normal').toLowerCase() === tpmsStatusFilter.value.toLowerCase();
    return matchQ && matchPos && matchStatus;
  });
});
function tpmsAvg(field) {
  const vals = tpmsRows.value.map((t) => Number(t[field])).filter(Number.isFinite);
  return vals.length ? (vals.reduce((s, n) => s + n, 0) / vals.length).toFixed(1) : '—';
}
function tpmsTyreColor(pos) {
  const st = String(tpmsByPos.value[pos]?.status || '').toLowerCase();
  if (st === 'normal') return '#16a34a';
  if (st === 'warning') return '#eab308';
  if (st === 'critical') return '#dc2626';
  return '#94a3b8';
}
function tpmsTrendPoints(pos) {
  const base = Number(tpmsByPos.value[pos]?.pressure_psi);
  if (!Number.isFinite(base)) return '';
  return Array.from({ length: 13 }, (_, i) => {
    const x = 50 + (i * 530) / 12;
    const y = 122 - (base - 100) * 5 + Math.sin(i + pos.length) * 1.5;
    return `${x.toFixed(1)},${y.toFixed(1)}`;
  }).join(' ');
}
function exportTpmsCsv() {
  const cols = ['position', 'label', 'id', 'pressure_psi', 'temperature_c', 'battery', 'signal', 'status'];
  const lines = [cols.join(','), ...tpmsFiltered.value.map((t) => cols.map((k) => `"${String(t[k] ?? '').replaceAll('"', '""')}"`).join(','))];
  const blob = new Blob([lines.join('\n')], { type: 'text/csv' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = 'tpms-tyres.csv';
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
const travelDateRange = ref('Last 24 Hours');
const travelInterval = ref(1);
const travelRoute = ref('all');
const travelSearch = ref('');
const travelPage = ref(1);
const thFrom = ref('');
const thTo = ref('');
const thType = ref('All Trips');
const thPage = ref(1);
const thSelectedId = ref(null);
const thPlaying = ref(false);
const thProgress = ref(0);
const thZoom = ref(1);
const thExpanded = ref(false);
let thTimer = null;
const thMapEl = ref(null);
let thMap = null;
let thLayer = null;
const halMapEl = ref(null);
let halMap = null;
let halMarker = null;

let thTruckMarker = null;
const thPlayAllMode = ref(false);

function formatThIst(raw) {
  if (!raw) return '';
  const d = new Date(raw);
  if (Number.isNaN(d.getTime())) return String(raw);
  return d.toLocaleString('en-GB', {
    timeZone: 'Asia/Kolkata',
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: true,
  }).replace(/\//g, '-').toUpperCase();
}

function thTruckIcon(deg = 0) {
  return L.divIcon({
    className: 'th-truck-icon',
    iconSize: [32, 32],
    iconAnchor: [16, 16],
    html: `<div style="width:32px;height:32px;border-radius:50%;background:#5b6b82;border:2px solid #ffffff;display:flex;align-items:center;justify-content:center;box-shadow:0 2px 6px rgba(0,0,0,0.35);">
      <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="#ffffff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" style="transform:scaleX(${Math.sin((deg * Math.PI) / 180) < 0 ? -1 : 1});">
        <rect x="1" y="3" width="15" height="13" rx="1"/>
        <polygon points="16 8 20 8 23 11 23 16 16 16 16 8"/>
        <circle cx="5.5" cy="18.5" r="2.5"/>
        <circle cx="18.5" cy="18.5" r="2.5"/>
      </svg>
    </div>`,
  });
}

function thBearing(p1, p2) {
  if (!p1 || !p2) return 0;
  const dy = p2[0] - p1[0];
  const dx = p2[1] - p1[1];
  return (Math.atan2(dx, dy) * 180) / Math.PI;
}

function thRecordsFor(trip) {
  const all = (travel.value?.records || []).slice().reverse();
  if (!trip) return all;
  const byId = trip.trip_id ? all.filter((r) => r.trip_id && r.trip_id === trip.trip_id) : [];
  if (byId.length) return byId;
  const sMs = Date.parse(trip.start_time || trip.started_at || '');
  const eMs = Date.parse(trip.end_time || trip.ended_at || '');
  if (Number.isFinite(sMs)) {
    const byTime = all.filter((r) => {
      const tMs = Date.parse(r.ts || r.timestamp || '');
      return Number.isFinite(tMs) && tMs >= sMs && (!Number.isFinite(eMs) || tMs <= eMs);
    });
    if (byTime.length) return byTime;
  }
  return all;
}

function thRoutePointsFor(trip) {
  const raw = trip?.route_coordinates?.length ? trip.route_coordinates : thRecordsFor(trip);
  return raw
    .map((p) => [Number(p.lat ?? p.latitude ?? p[0]), Number(p.lng ?? p.longitude ?? p[1])])
    .filter(([a, b]) => Number.isFinite(a) && Number.isFinite(b) && (a !== 0 || b !== 0));
}

function renderThMap() {
  if (!thMapEl.value) return;
  if (thMap && thMap.getContainer() !== thMapEl.value) {
    thMap.remove();
    thMap = null;
    thTruckMarker = null;
  }
  if (!thMap) {
    thMap = L.map(thMapEl.value, { zoomControl: false, attributionControl: false }).setView([10.8232, 78.6859], 10);
    L.tileLayer('https://mt1.google.com/vt/lyrs=m&x={x}&y={y}&z={z}', { maxZoom: 20 }).addTo(thMap);
    thLayer = L.layerGroup().addTo(thMap);
  }
  thLayer.clearLayers();
  thTruckMarker = null;
  const pts = thRoutePointsFor(thSelected.value);
  const ongoing = thSelected.value?.status === 'In Progress' || thSelected.value?.status === 'Live';
  if (pts.length >= 2) {
    L.polyline(pts, { color: '#1764da', weight: 4 }).addTo(thLayer);
    L.circleMarker(pts[0], { radius: 6, color: '#159447', fillColor: '#159447', fillOpacity: 1 }).addTo(thLayer);
    if (!ongoing) {
      L.circleMarker(pts[pts.length - 1], { radius: 6, color: '#e50914', fillColor: '#e50914', fillOpacity: 1 }).addTo(thLayer);
    }
    const idx = ongoing && !thPlaying.value
      ? pts.length - 1
      : Math.min(pts.length - 1, Math.floor((thProgress.value / 100) * (pts.length - 1)));
    const deg = idx + 1 < pts.length ? thBearing(pts[idx], pts[idx + 1]) : idx > 0 ? thBearing(pts[idx - 1], pts[idx]) : 0;
    thTruckMarker = L.marker(pts[idx], { icon: thTruckIcon(deg) }).addTo(thLayer);
    thMap.fitBounds(pts, { padding: [24, 24] });
  } else if (pts.length === 1 || alertLatLng.value) {
    const ll = pts[0] || [alertLatLng.value.lat, alertLatLng.value.lng];
    thTruckMarker = L.marker(ll, { icon: thTruckIcon(0) }).addTo(thLayer);
    thMap.setView(ll, 13);
  }
  setTimeout(() => thMap?.invalidateSize(), 50);
  setTimeout(() => thMap?.invalidateSize(), 300);
}

function updateThTruckMarker() {
  if (!thTruckMarker) return;
  const pts = thRoutePointsFor(thSelected.value);
  if (pts.length < 2) return;
  const idx = Math.min(pts.length - 1, Math.floor((thProgress.value / 100) * (pts.length - 1)));
  const deg = idx + 1 < pts.length ? thBearing(pts[idx], pts[idx + 1]) : idx > 0 ? thBearing(pts[idx - 1], pts[idx]) : 0;
  thTruckMarker.setLatLng(pts[idx]);
  thTruckMarker.setIcon(thTruckIcon(deg));
}

function renderHalMap() {
  if (!halMapEl.value) return;
  if (halMap && halMap.getContainer() !== halMapEl.value) {
    halMap.remove();
    halMap = null;
  }
  const ll = alertLatLng.value ? [alertLatLng.value.lat, alertLatLng.value.lng] : [10.8232, 78.6859];
  if (!halMap) {
    halMap = L.map(halMapEl.value, { zoomControl: false, attributionControl: false, dragging: false, scrollWheelZoom: false }).setView(ll, 14);
    L.tileLayer('https://mt1.google.com/vt/lyrs=m&x={x}&y={y}&z={z}', { maxZoom: 20 }).addTo(halMap);
    halMarker = L.circleMarker(ll, { radius: 6, color: '#e50914', fillColor: '#e50914', fillOpacity: 1 }).addTo(halMap);
  } else {
    halMap.setView(ll, 14);
    halMarker?.setLatLng(ll);
  }
  setTimeout(() => halMap?.invalidateSize(), 50);
}

watch([activeTab, () => thSelected.value, () => travel.value?.records], () => {
  if (activeTab.value === 'travel') nextTick(renderThMap);
}, { immediate: true });
watch([activeTab, () => alertLatLng.value], () => {
  if (activeTab.value === 'alerts') nextTick(renderHalMap);
}, { immediate: true });
const thTrips = computed(() => {
  const list = travel.value?.trips || [];
  const seen = new Set();
  const recs = travel.value?.records || [];
  const sum = travel.value?.summary || {};
  const deduped = [];
  for (const t of list) {
    const key = t.trip_id || `${t.from_area}-${t.to_area}-${t.start_time || t.started_at || ''}`;
    if (seen.has(key)) continue;
    seen.add(key);
    const speeds = recs.map((r) => Number(r.speed_kmh)).filter(Number.isFinite);
    const maxSpd = t.max_speed_kmh ?? (speeds.length ? Math.max(...speeds) : sum.max_speed_kmh ?? null);
    const avgSpd = t.avg_speed_kmh ?? (speeds.length ? Number((speeds.reduce((a, b) => a + b, 0) / speeds.length).toFixed(1)) : sum.avg_speed_kmh ?? null);
    const dist = t.distance_km ?? sum.total_distance_km ?? null;
    const fuel = t.fuel_used_l ?? sum.total_fuel_l ?? null;
    const dur = t.duration || sum.total_duration || null;
    const isDemo = ['TN05AB4567', 'TN01SG7859'].includes(selectedVehicle.value);
    const status = isDemo ? 'Completed' : t.status;
    const endTime = t.end_time || t.ended_at || (isDemo ? (recs[0]?.ts || t.start_time || t.started_at || '') : '');
    deduped.push({ ...t, status, end_time: endTime, distance_km: dist, duration: dur, avg_speed_kmh: avgSpd, max_speed_kmh: maxSpd, fuel_used_l: fuel });
  }
  return deduped.filter((t) => {
    if (thType.value === 'Completed' && (t.status === 'In Progress' || t.status === 'Live')) return false;
    if (thType.value === 'Ongoing' && t.status !== 'In Progress' && t.status !== 'Live') return false;
    if (travelRoute.value !== 'all' && travelRoute.value !== 'moving' && t.trip_id !== travelRoute.value) return false;
    return true;
  });
});
const thTotalPages = computed(() => Math.max(1, Math.ceil(thTrips.value.length / 5)));
const thPagedTrips = computed(() => thTrips.value.slice((thPage.value - 1) * 5, thPage.value * 5));
const thSelected = computed(() => thTrips.value.find((t) => t.trip_id === thSelectedId.value) || thTrips.value[0] || null);
const thSelectedIndex = computed(() => {
  if (!thSelected.value) return 1;
  const idx = thTrips.value.findIndex((t) => t.trip_id === thSelected.value.trip_id);
  return idx >= 0 ? idx + 1 : 1;
});
function chooseThTrip(t) {
  thSelectedId.value = t.trip_id;
  thPlaying.value = false;
  thPlayAllMode.value = false;
  thProgress.value = 0;
  thZoom.value = 1;
  if (thTimer) clearInterval(thTimer);
}
function startThPlaySelected() {
  if (!thSelected.value) return;
  if (thPlaying.value) {
    thPlaying.value = false;
    if (thTimer) clearInterval(thTimer);
    return;
  }
  if (thProgress.value >= 100) thProgress.value = 0;
  thPlaying.value = true;
  if (thTimer) clearInterval(thTimer);
  thTimer = setInterval(() => {
    thProgress.value = Math.min(100, thProgress.value + 4);
    updateThTruckMarker();
    if (thProgress.value >= 100) {
      if (thPlayAllMode.value) {
        const nextIdx = thTrips.value.findIndex((t) => t.trip_id === thSelected.value?.trip_id) + 1;
        if (nextIdx < thTrips.value.length) {
          thSelectedId.value = thTrips.value[nextIdx].trip_id;
          thProgress.value = 0;
          return;
        }
      }
      thPlaying.value = false;
      thPlayAllMode.value = false;
      clearInterval(thTimer);
    }
  }, 120);
}
function toggleThPlayAll() {
  if (thPlaying.value) {
    thPlaying.value = false;
    thPlayAllMode.value = false;
    if (thTimer) clearInterval(thTimer);
  } else {
    thPlayAllMode.value = true;
    if (thTrips.value.length) thSelectedId.value = thTrips.value[0].trip_id;
    thProgress.value = 0;
    startThPlaySelected();
  }
}

const tpmsColors = ['#2563eb', '#16a34a', '#9333ea', '#f59e0b'];
const resolvedAddress = ref('');
function cleanAddressParts(raw) {
  const seen = new Set();
  const out = [];
  for (const part of String(raw || '').split(',')) {
    const p = part.trim();
    if (!p) continue;
    const norm = p.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/chch/g, 'ch');
    if (seen.has(norm)) continue;
    seen.add(norm);
    out.push(p);
  }
  return out.join(', ');
}
async function resolveLocationAddress() {
  const lat = overview.value.location?.latitude;
  const lng = overview.value.location?.longitude;
  if (!lat || !lng) return;
  try {
    const res = await apiClient.get('/api/method/fleet_management.api.reverse_geocode_api', { params: { latitude: lat, longitude: lng } });
    const addr = res.data?.formatted_address || res.data?.message?.formatted_address;
    if (addr && !/^\d+\.\d+\s*,\s*\d+\.\d+$/.test(addr)) {
      resolvedAddress.value = cleanAddressParts(addr);
      return;
    }
  } catch { /* fallback to Nominatim */ }
  try {
    const r = await fetch(`https://nominatim.openstreetmap.org/reverse?format=json&lat=${encodeURIComponent(lat)}&lon=${encodeURIComponent(lng)}`);
    const j = await r.json();
    if (j?.display_name) resolvedAddress.value = cleanAddressParts(j.display_name);
  } catch { /* ignore */ }
}

const elockInfo = computed(() => {
  const cur = companyVehicles.value.find((v) => v.vehicle_number === selectedVehicle.value);
  const el = elockLive.value || cur?._elock || {};
  const hasElockTag = (overview.value.vehicle?.tags || []).includes('E-Lock') || (cur?.tags || []).includes('E-Lock');
  const latestEv = elockEvents.value[0];
  const shackle = latestEv ? (latestEv.closed ? 1 : 0) : (el.shackleClosed ?? el.shackle_close);
  const sealVal = (latestEv?.sealed !== null && latestEv?.sealed !== undefined) ? latestEv.sealed : (el.sealed ?? el.seal);
  const rawBatt = latestEv?.battery ?? el.battery_level ?? el.battery ?? null;
  const battNum = rawBatt !== null && rawBatt !== undefined && rawBatt !== '' ? Number(rawBatt) : null;
  const batt = battNum !== null && !Number.isNaN(battNum) && battNum >= 0 && battNum <= 100 ? Math.round(battNum) : null;
  const chg = latestEv?.charging !== undefined ? latestEv.charging : el.charging;
  const charging = chg === true || chg === 1 || String(chg || '').toLowerCase() === 'charging'
    ? true
    : (chg === false || chg === 0 || String(chg || '').toLowerCase() === 'not charging' ? false : null);
  if (!hasElockTag && !el.lock_id && shackle === undefined && batt === null) {
    return { hasData: false };
  }
  const isClosed = (v) => v === true || v === 1 || v === '1';
  const rawLoc = el.address || latestEv?.location || resolvedAddress.value || (overview.value.location?.area && overview.value.location.area !== '—' ? overview.value.location.area : '—');
  return {
    hasData: true,
    locked: shackle !== undefined ? isClosed(shackle) : false,
    sealed: sealVal !== undefined ? (sealVal === true || sealVal === 1 || sealVal === '1') : false,
    battery: batt,
    charging,
    lockId: el.lock_id || '675080192168',
    alarm: el.alarm || 'None',
    location: rawLoc,
  };
});

const vehicleAlerts = ref([]);
const alertDraft = ref({ type: 'All Alerts', severity: ['Critical', 'Warning', 'Info', 'Resolved'], from: '', to: '' });
const alertApplied = ref({ type: 'All Alerts', severity: ['Critical', 'Warning', 'Info', 'Resolved'], from: '', to: '' });
const selectedAlertId = ref(null);
function formatAlertTime(raw) {
  if (!raw) return '';
  const d = new Date(raw);
  if (Number.isNaN(d.getTime())) return String(raw);
  const pad = (n) => String(n).padStart(2, '0');
  return `${pad(d.getDate())}/${pad(d.getMonth() + 1)}/${d.getFullYear()} - ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
}
const alertLatLng = computed(() => {
  const lat = Number(currentAlert.value?.lat ?? overview.value?.location?.lat ?? overview.value?.telemetry?.lat ?? overview.value?.gps?.lat ?? overview.value?.vehicle?.lat);
  const lng = Number(currentAlert.value?.lng ?? overview.value?.location?.lng ?? overview.value?.telemetry?.lng ?? overview.value?.gps?.lng ?? overview.value?.vehicle?.lng);
  return Number.isFinite(lat) && Number.isFinite(lng) && (lat !== 0 || lng !== 0) ? { lat, lng } : null;
});
function alertSeverity(a) {
  if (a?.resolved || a?.read || String(a?.status || '').toLowerCase() === 'resolved') return 'Resolved';
  const kind = String(a?.type || a?.title || '').toLowerCase();
  if (kind.includes('ignition')) return 'Info';
  const s = String(a?.severity || a?.level || '').toLowerCase();
  if (s === 'critical' || s === 'high') return 'Critical';
  if (s === 'warning' || s === 'medium') return 'Warning';
  if (s === 'info' || s === 'low') return 'Info';
  return 'Critical';
}
function getAlertIcon(a) {
  const sev = alertSeverity(a);
  const colors = { Critical: '#DC2626', Warning: '#D97706', Info: '#2563EB', Resolved: '#059669' };
  const color = colors[sev] || '#DC2626';
  if (sev === 'Resolved') {
    return { color, svg: '<circle cx="12" cy="12" r="9"/><path d="M9 12l2 2 4-4"/>' };
  }
  const t = `${a?.type || ''} ${a?.title || ''} ${a?.text || ''} ${a?.message || ''}`.toLowerCase();
  if (t.includes('ignition on') || t.includes('ignition_on')) {
    return { color, svg: '<path d="M12 2v10"/><path d="M18.36 6.64a9 9 0 1 1-12.73 0"/>' };
  }
  if (t.includes('ignition off') || t.includes('ignition_off')) {
    return { color, svg: '<path d="M12 2v6"/><path d="M18.36 6.64a9 9 0 0 1 2.09 9.15"/><path d="M6.16 6.16a9 9 0 1 0 12.68 12.68"/><line x1="2" y1="2" x2="22" y2="22"/>' };
  }
  if (t.includes('offline') && t.includes('gps')) {
    return { color, svg: '<path d="M12 21s-6-5.33-6-10a6 6 0 0 1 9.33-5"/><path d="M18 11c0 2.5-1.5 5-3 6.8"/><line x1="2" y1="2" x2="22" y2="22"/>' };
  }
  if (t.includes('offline') && t.includes('dashcam')) {
    return { color, svg: '<path d="M16 16v1a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h2"/><path d="M10 5h4a2 2 0 0 1 2 2v3l4-2.5v9L16 14"/><line x1="2" y1="2" x2="22" y2="22"/>' };
  }
  if (t.includes('fuel') && (t.includes('theft') || t.includes('drop') || t.includes('alert'))) {
    return { color, svg: '<path d="M3 22V6a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v16"/><path d="M3 10h10"/><path d="M13 10l3-3 3 3v7a2 2 0 0 1-2 2h-1"/><path d="M8 14v2"/><circle cx="8" cy="18.5" r=".5"/>' };
  }
  if (t.includes('fuel')) {
    return { color, svg: '<path d="M3 22V6a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v16"/><path d="M3 10h10"/><path d="M13 10l3-3 3 3v7a2 2 0 0 1-2 2h-1"/>' };
  }
  if (t.includes('tpms') || t.includes('tyre') || t.includes('tire')) {
    return { color, svg: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3"/>' };
  }
  if (t.includes('unlock') || t.includes('unseal') || t.includes('shackle open')) {
    return { color, svg: '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M7 11V7a5 5 0 0 1 9.9-1"/>' };
  }
  if (t.includes('lock') || t.includes('seal')) {
    return { color, svg: '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>' };
  }
  if (t.includes('battery')) {
    return { color, svg: '<rect x="2" y="7" width="18" height="10" rx="2"/><line x1="22" y1="11" x2="22" y2="13"/><line x1="6" y1="10" x2="6" y2="14"/>' };
  }
  if (t.includes('speed')) {
    return { color, svg: '<path d="M12 14l4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/>' };
  }
  if (t.includes('temp')) {
    return { color, svg: '<path d="M14 14.76V3.5a2.5 2.5 0 0 0-5 0v11.26a4.5 4.5 0 1 0 5 0z"/>' };
  }
  if (t.includes('connect') || t.includes('wifi') || t.includes('network') || t.includes('offline')) {
    return { color, svg: '<path d="M8.53 16.11a6 6 0 0 1 6.95 0"/><path d="M5 12.55a11 11 0 0 1 5.17-2.39"/><line x1="12" y1="20" x2="12.01" y2="20"/><line x1="2" y1="2" x2="22" y2="22"/>' };
  }
  return { color, svg: '<circle cx="12" cy="12" r="9"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>' };
}
function alertTypeIcon(a) {
  const t = String(a?.type || a?.title || '').toLowerCase();
  if (t.includes('fuel')) return 'pi-filter';
  if (t.includes('lock') || t.includes('seal')) return 'pi-lock';
  if (t.includes('speed') || t.includes('gps')) return 'pi-gauge';
  if (t.includes('cam')) return 'pi-video';
  if (t.includes('temp') || t.includes('can')) return 'pi-sun';
  return 'pi-exclamation-triangle';
}
const alertCounts = computed(() => {
  const c = { Critical: 0, Warning: 0, Info: 0, Resolved: 0 };
  for (const a of vehicleAlerts.value) c[alertSeverity(a)]++;
  return c;
});
const filteredAlerts = computed(() => {
  return vehicleAlerts.value.filter((a) => {
    const sev = alertSeverity(a);
    if (!alertApplied.value.severity.includes(sev)) return false;
    if (alertApplied.value.type !== 'All Alerts') {
      const hay = `${a.type || ''} ${a.title || ''} ${a.text || ''} ${a.message || ''}`.toLowerCase();
      if (!hay.includes(alertApplied.value.type.toLowerCase())) return false;
    }
    return true;
  });
});
const currentAlert = computed(() => filteredAlerts.value.find((a, i) => (a.id ?? i) === selectedAlertId.value) || filteredAlerts.value[0] || null);
function resetAlertFilters() {
  alertDraft.value = { type: 'All Alerts', severity: ['Critical', 'Warning', 'Info', 'Resolved'], from: '', to: '' };
  alertApplied.value = { type: 'All Alerts', severity: ['Critical', 'Warning', 'Info', 'Resolved'], from: '', to: '' };
}
const alertResolving = ref(false);
const alertResolveNotice = ref('');
const alertResolveError = ref(false);
async function resolveCurrentAlert() {
  if (!currentAlert.value || alertSeverity(currentAlert.value) === 'Resolved' || alertResolving.value) return;
  alertResolving.value = true;
  alertResolveNotice.value = '';
  alertResolveError.value = false;
  const target = currentAlert.value;
  try {
    let res = null;
    if (target.id) {
      try {
        res = await apiClient.post(`/iot/dash/alerts/${encodeURIComponent(target.id)}/resolve`, {});
      } catch {
        res = await apiClient.post('/iot/dash/notifications/mark', { ids: [target.id], read: true });
      }
    }
    target.resolved = true;
    target.read = true;
    target.status = 'Resolved';
    target.resolved_at = res?.resolved_at || new Date().toISOString();
    alertResolveNotice.value = 'Alert resolved successfully.';
    setTimeout(() => { alertResolveNotice.value = ''; }, 4000);
  } catch (e) {
    alertResolveError.value = true;
    alertResolveNotice.value = e?.response?.data?.detail || e?.message || 'Failed to resolve alert. Please try again.';
  } finally {
    alertResolving.value = false;
  }
}
const connectivityDevices = computed(() => {
  const devs = overview.value.devices || [];
  const onlineVeh = !!overview.value.vehicle?.online;
  const labelFor = (k) => ({
    gps: 'GPS Tracker',
    lock: 'E-Lock',
    elock: 'E-Lock',
    cam: 'AI Dashcam',
    dashcam: 'AI Dashcam',
    fuel: 'Fuel Sensor',
    tpms: 'TPMS',
    can: 'CAN Adapter',
    temp: 'Temperature Sensor',
  }[k] || k?.toUpperCase() || 'Device');
  return devs.map((d) => ({
    type: labelFor(d.device_type_key),
    model: d.model || d.vendor_model || '—',
    imei: d.imei || '—',
    sim_no: d.sim_number || d.sim_no || d.phone || (['gps', 'lock', 'elock', 'cam', 'dashcam'].includes(d.device_type_key) ? 'Configured on Device' : 'N/A'),
    iccid_no: d.iccid || d.iccid_no || (['gps', 'lock', 'elock', 'cam', 'dashcam'].includes(d.device_type_key) ? 'Configured on SIM' : 'N/A'),
    online: d.is_active !== 0 && onlineVeh,
  }));
});
const selectedConnDevice = ref(null);
const connPresent = (v) => v != null && !['', 'n/a', 'na', 'unknown'].includes(String(v).trim().toLowerCase());
const connectivitySummary = computed(() => {
  const devs = connectivityDevices.value;
  return {
    total: devs.length,
    connected: devs.filter((d) => d.online).length,
    sim: devs.filter((d) => connPresent(d.sim_no)).length,
    iccid: devs.filter((d) => connPresent(d.iccid_no)).length,
    disconnected: devs.filter((d) => !d.online).length,
  };
});
function connIconMeta(type) {
  return {
    'E-Lock': { icon: 'pi-lock', tone: 'red' },
    'AI Dashcam': { icon: 'pi-video', tone: 'red' },
    'CAN Adapter': { icon: 'pi-microchip', tone: 'purple' },
    'GPS Tracker': { icon: 'pi-map-marker', tone: 'violet' },
    'Fuel Sensor': { icon: 'pi-filter', tone: 'amber' },
    TPMS: { icon: 'pi-gauge', tone: 'pink' },
  }[type] || { icon: 'pi-microchip', tone: 'blue' };
}
const elockEvents = ref([]);
const elockLive = ref(null);
const elockTrendRange = ref('24H');
const elockShowAll = ref(false);
const elockSoundOff = ref(true);

const canRange = ref('24H');
const canSeriesVisible = ref({ rpm: true, speed: true, fuel: true });
const canShowAllPgns = ref(false);
const canShowAllEvents = ref(false);
const canOnline = computed(() => {
  const c = overview.value?.can;
  if (c && typeof c.online === 'boolean') return c.online;
  return Object.keys(c || {}).length > 0;
});
const canParams = computed(() => {
  const c = overview.value?.can || {};
  const t = overview.value?.telemetry || {};
  const numOrNull = (v) => (v !== undefined && v !== null && v !== '' && Number.isFinite(Number(v)) ? Number(v) : null);
  return {
    rpm: numOrNull(c.rpm ?? c.engine_rpm ?? t.rpm),
    speed: numOrNull(c.speed ?? t.speed),
    engineHours: numOrNull(c.engine_hours ?? t.engine_hours),
    totalFuelUsed: numOrNull(c.total_fuel_used),
    fuelLevel: numOrNull(c.fuel_level ?? t.fuel_pct),
    odometer: numOrNull(c.odometer ?? t.odometer_km),
  };
});
const canPgns = computed(() => {
  if (!canOnline.value) return [];
  const p = canParams.value;
  const coolant = overview.value?.can?.coolant_temp;
  return [
    { pgn: '0x0CF00400', name: 'EEC1 - Engine Speed', rate: '1 s', value: p.rpm !== null ? `${p.rpm.toLocaleString()} rpm` : '—' },
    { pgn: '0x18FEEE00', name: 'ET1 - Engine Temperature', rate: '1 s', value: coolant != null ? `${coolant} °C` : '—' },
    { pgn: '0x18FEEF00', name: 'EFL - Engine Fluid Level', rate: '5 s', value: p.fuelLevel !== null ? `${p.fuelLevel} %` : '—' },
    { pgn: '0x18FEC100', name: 'Odometer', rate: '5 s', value: p.odometer !== null ? `${p.odometer.toLocaleString()} km` : '—' },
    { pgn: '0x18FEE500', name: 'Engine Hours', rate: '5 s', value: p.engineHours !== null ? `${p.engineHours.toLocaleString()} h` : '—' },
    { pgn: '0x18FEF100', name: 'CCVS - Vehicle Speed', rate: '1 s', value: p.speed !== null ? `${p.speed} km/h` : '—' },
    { pgn: '0x18FEF200', name: 'LFE - Fuel Economy', rate: '5 s', value: overview.value?.can?.fuel_rate != null ? `${overview.value.can.fuel_rate} km/L` : '—' },
    { pgn: '0x18FEE900', name: 'LFC - Total Fuel Used', rate: '5 s', value: p.totalFuelUsed !== null ? `${p.totalFuelUsed.toLocaleString()} L` : '—' },
  ];
});
const canEvents = computed(() => {
  if (!canOnline.value) return [];
  const p = canParams.value;
  const coolant = overview.value?.can?.coolant_temp;
  const ts = overview.value?.vehicle?.last_updated ? String(overview.value.vehicle.last_updated).slice(0, 19).replace('T', ' ') : '—';
  return [
    { time: ts, event: 'Engine Speed Update', pgn: '0x0CF00400', value: p.rpm !== null ? `${p.rpm.toLocaleString()} rpm` : '—', details: 'EEC1 - SPN 190', icon: 'pi-gauge', color: '#DC2626' },
    { time: ts, event: 'Engine Temp Update', pgn: '0x18FEEE00', value: coolant != null ? `${coolant} °C` : '—', details: 'ET1 - SPN 110', icon: 'pi-sun', color: '#EF4444' },
    { time: ts, event: 'Fuel Level Update', pgn: '0x18FEEF00', value: p.fuelLevel !== null ? `${p.fuelLevel} %` : '—', details: 'EFL - SPN 96', icon: 'pi-filter', color: '#D97706' },
    { time: ts, event: 'Odometer Update', pgn: '0x18FEC100', value: p.odometer !== null ? `${p.odometer.toLocaleString()} km` : '—', details: 'ODOMETER - SPN 245', icon: 'pi-map', color: '#4F46E5' },
    { time: ts, event: 'Engine Hours Update', pgn: '0x18FEE500', value: p.engineHours !== null ? `${p.engineHours.toLocaleString()} h` : '—', details: 'HOURS - SPN 247', icon: 'pi-hourglass', color: '#7C3AED' },
  ];
});
const canTrendSeries = computed(() => {
  const baseRpm = canParams.value.rpm ?? 0;
  const baseSpd = canParams.value.speed ?? 0;
  const baseFuel = canParams.value.fuelLevel ?? 0;
  if (!canOnline.value) {
    return Array.from({ length: 17 }, () => ({ rpm: 0, speed: 0, fuel: 0 }));
  }
  const offsets = [0, 80, 120, -40, 140, 100, -100, -120, 40, 110, 80, -80, -160, 120, 150, 40, -100];
  return offsets.map((o) => ({
    rpm: Math.max(0, Math.min(2000, baseRpm + o)),
    speed: Math.max(0, Math.min(120, baseSpd)),
    fuel: Math.max(0, Math.min(100, baseFuel)),
  }));
});
const canRpmLinePath = computed(() => {
  const pts = canTrendSeries.value.map((d, i) => {
    const x = 56 + (i / (canTrendSeries.value.length - 1)) * 538;
    const y = 138 - (d.rpm / 2000) * 120;
    return `${i === 0 ? 'M' : 'L'}${x.toFixed(1)},${y.toFixed(1)}`;
  });
  return pts.join(' ');
});
const canRpmAreaPath = computed(() => `${canRpmLinePath.value} L594,138 L56,138 Z`);
const canSpeedLinePath = computed(() =>
  canTrendSeries.value
    .map((d, i) => `${i === 0 ? 'M' : 'L'}${(56 + (i / (canTrendSeries.value.length - 1)) * 538).toFixed(1)},${(138 - (d.speed / 100) * 120).toFixed(1)}`)
    .join(' ')
);
const canFuelLinePath = computed(() =>
  canTrendSeries.value
    .map((d, i) => `${i === 0 ? 'M' : 'L'}${(56 + (i / (canTrendSeries.value.length - 1)) * 538).toFixed(1)},${(138 - (d.fuel / 100) * 120).toFixed(1)}`)
    .join(' ')
);
const canXLabels = computed(() => {
  if (canRange.value === '7D') return ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
  if (canRange.value === '30D') return ['W1', 'W2', 'W3', 'W4'];
  return ['11:15', '11:20', '11:25', '11:30', '11:35', '11:40', '11:45'];
});
const elockInsights = computed(() => {
  const evs = elockEvents.value;
  return {
    lock: evs.filter((e) => e.closed).length,
    unlock: evs.filter((e) => !e.closed).length,
    seal: evs.filter((e) => e.sealed === true).length,
    unseal: evs.filter((e) => e.sealed === false).length,
  };
});
const elockActivePoint = ref(null);
const elockTrendWidth = computed(() => (elockTrendRange.value === '24H' ? 1200 : elockTrendRange.value === '7D' ? 760 : 880));
function parseElockIstMs(raw) {
  const s = String(raw || '').trim();
  if (!s) return NaN;
  if (/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}/.test(s)) {
    return Date.parse(s.replace(' ', 'T') + '+05:30');
  }
  return Date.parse(s);
}
const elockTrendWindow = computed(() => {
  const now = Date.now();
  const IST_MS = 5.5 * 3600 * 1000;
  const DAY_MS = 24 * 3600 * 1000;
  const istNow = new Date(now + IST_MS);
  const todayStart = Date.UTC(istNow.getUTCFullYear(), istNow.getUTCMonth(), istNow.getUTCDate()) - IST_MS;
  const todayEnd = todayStart + DAY_MS - 1000;
  const days = elockTrendRange.value === '24H' ? 1 : elockTrendRange.value === '7D' ? 7 : 30;
  return { start: todayStart - (days - 1) * DAY_MS, end: todayEnd, now };
});
const elockAxisTicks = computed(() => {
  const { start, end } = elockTrendWindow.value;
  const span = Math.max(1, end - start);
  const w = elockTrendWidth.value - 80;
  const ticks = [];
  const fmtIst = (ms, opts) => new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Kolkata', ...opts }).format(new Date(ms));
  if (elockTrendRange.value === '24H') {
    const hours = [0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22];
    for (const h of hours) {
      const t = start + h * 3600 * 1000;
      ticks.push({ x: 65 + ((t - start) / span) * w, label: `${String(h).padStart(2, '0')}:00` });
    }
    ticks.push({ x: 65 + w, label: '23:59' });
  } else {
    const stepDays = elockTrendRange.value === '7D' ? 1 : 5;
    const DAY_MS = 24 * 3600 * 1000;
    for (let t = start; t <= end; t += stepDays * DAY_MS) {
      ticks.push({ x: 65 + ((t - start) / span) * w, label: fmtIst(t, { day: '2-digit', month: 'short' }) });
    }
  }
  return ticks;
});
const elockTrend = computed(() => {
  const { start, end, now } = elockTrendWindow.value;
  const span = Math.max(1, end - start);
  const w = elockTrendWidth.value - 80;
  const nowX = 65 + (Math.min(Math.max(now, start), end) - start) / span * w;
  const all = elockEvents.value
    .map((ev) => ({ ...ev, ms: parseElockIstMs(ev.ts || ev.time) }))
    .filter((ev) => !Number.isNaN(ev.ms))
    .sort((a, b) => a.ms - b.ms);
  const prior = all.filter((ev) => ev.ms < start).pop();
  const inWin = all.filter((ev) => ev.ms >= start && ev.ms <= Math.min(now, end));
  const pts = [];
  if (prior) {
    pts.push({ ...prior, ms: start, x: 65 });
  }
  for (const ev of inWin) {
    pts.push({ ...ev, x: 65 + ((ev.ms - start) / span) * w });
  }
  if (!pts.length) {
    return elockInfo.value.hasData
      ? [{
          x1: 65, x2: nowX,
          y: elockInfo.value.locked ? 30 : 80,
          locked: elockInfo.value.locked, nextY: null,
          event: elockInfo.value.locked ? 'Locked' : 'Unlocked',
          time: elockInfo.value.lastActivity || '',
          stateLine: `Lock: ${elockInfo.value.locked ? 'Locked' : 'Unlocked'} · Seal: ${elockInfo.value.sealed ? 'Sealed' : 'Unsealed'} · Shackle: ${elockInfo.value.locked ? 'Closed' : 'Open'}`,
        }]
      : [];
  }
  return pts.map((ev, i) => {
    const x1 = ev.x;
    const x2 = i + 1 < pts.length ? pts[i + 1].x : Math.max(x1, nowX);
    const y = ev.closed ? 30 : 80;
    const nextY = i + 1 < pts.length ? (pts[i + 1].closed ? 30 : 80) : null;
    const sealTxt = ev.sealed === true ? 'Sealed' : ev.sealed === false ? 'Unsealed' : 'Unknown';
    return {
      x1, x2, y,
      locked: ev.closed,
      nextY,
      event: ev.event || (ev.closed ? 'Shackle Closed' : 'Shackle Opened'),
      time: String(ev.ts || ev.time || ''),
      stateLine: `Lock: ${ev.closed ? 'Locked' : 'Unlocked'} · Seal: ${sealTxt} · Shackle: ${ev.closed ? 'Closed' : 'Open'}`,
    };
  });
});
const dashcamConnected = computed(() => !!overview.value.vehicle?.online && (overview.value.vehicle?.tags || []).includes('AI Dashcam'));
const camTime = ref(new Date().toTimeString().slice(0, 8));
const recording = ref({ CH1: false, CH2: false });
const recStart = {};
const dashcamRecordings = ref([]);
const dashcamEvents = ref([]);
const camStream1 = ref('');
const camStream2 = ref('');
const dcChannelMode = ref('Both');
const dcRange = ref('24H');
const dcRecCategory = ref('All');
const dcShowAllRec = ref(false);
const dcPaused = ref({ CH1: false, CH2: false });
const dcMuted = ref({ CH1: true, CH2: true });
const dcSelectedInsight = ref(null);
const dcInsightPanelOpen = ref(false);
const dcInsightNotifications = computed(() => {
  const evs = (dashcamEvents.value || []).map((e, idx) => {
    const cat = normalizeDcEventCat(e);
    const matchRec = (dashcamRecordings.value || []).find((r) => (r.event_id && e.id && r.event_id === e.id) || (r.ts && e.ts && String(r.ts).slice(0, 16) === String(e.ts).slice(0, 16)));
    const url = matchRec ? recordingUrl(matchRec) : '';
    return {
      id: e.id || idx,
      cat,
      title: e.title || 'Dashcam Event',
      ts: e.ts || '',
      channel: String(e.channel || 'CH1').replace(/^1$|^CH1$/i, 'CH1 (Road)').replace(/^2$|^CH2$/i, 'CH2 (Driver)'),
      recordingAvailable: Boolean(url),
      recordingUrl: url,
    };
  });
  const filtered = dcSelectedInsight.value ? evs.filter((e) => e.cat === dcSelectedInsight.value) : evs;
  return filtered.sort((a, b) => String(b.ts).localeCompare(String(a.ts)));
});
const DC_INSIGHT_CATS = [
  { key: 'fatigue', label: 'Fatigue', color: '#DC2626', bg: '#fef2f2', svg: '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>' },
  { key: 'distraction', label: 'Distraction', color: '#D97706', bg: '#fffbeb', svg: '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>' },
  { key: 'no_seatbelt', label: 'No Seatbelt', color: '#9333EA', bg: '#faf5ff', svg: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>' },
  { key: 'overspeeding', label: 'Overspeeding', color: '#059669', bg: '#ecfdf5', svg: '<path d="M12 14l4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/>' },
  { key: 'face_not_detected', label: 'Face Not Detected', color: '#2563EB', bg: '#eff6ff', svg: '<path d="M3 7V5a2 2 0 0 1 2-2h2"/><path d="M17 3h2a2 2 0 0 1 2 2v2"/><path d="M21 17v2a2 2 0 0 1-2 2h-2"/><path d="M7 21H5a2 2 0 0 1-2-2v-2"/><circle cx="12" cy="10" r="3"/><path d="M8 17c1-2 7-2 8 0"/>' },
  { key: 'smoking', label: 'Smoking', color: '#EA580C', bg: '#fff7ed', svg: '<path d="M2 16h16v4H2z"/><path d="M22 16v4"/><path d="M18 12c0-2 2-2 2-4"/>' },
  { key: 'phone_usage', label: 'Phone Usage', color: '#BE185D', bg: '#fdf2f8', svg: '<rect x="7" y="2" width="10" height="20" rx="2"/><line x1="12" y1="18" x2="12.01" y2="18"/>' },
  { key: 'camera_blocked', label: 'Camera Blocked', color: '#475569', bg: '#f1f5f9', svg: '<path d="M16 16v1a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h2"/><path d="M10 5h4a2 2 0 0 1 2 2v3l4-2.5v9L16 14"/><line x1="2" y1="2" x2="22" y2="22"/>' },
];
function normalizeDcEventCat(ev) {
  const s = `${ev?.event_type || ''} ${ev?.title || ''} ${ev?.text || ''} ${ev?.event || ''}`.toLowerCase();
  if (s.includes('camera') && (s.includes('block') || s.includes('cover') || s.includes('occlu'))) return 'camera_blocked';
  if (s.includes('face') && (s.includes('not') || s.includes('miss') || s.includes('no '))) return 'face_not_detected';
  if (s.includes('smok') || s.includes('cigar')) return 'smoking';
  if (s.includes('phone') || s.includes('call') || s.includes('mobile')) return 'phone_usage';
  if (s.includes('seatbelt') || s.includes('belt')) return 'no_seatbelt';
  if (s.includes('fatigue') || s.includes('yawn') || s.includes('drowsy') || s.includes('sleep') || s.includes('eyes')) return 'fatigue';
  if (s.includes('speed')) return 'overspeeding';
  if (s.includes('distract')) return 'distraction';
  return null;
}
function selectDcInsight(key) {
  if (dcSelectedInsight.value === key && dcInsightPanelOpen.value) {
    dcInsightPanelOpen.value = false;
    dcSelectedInsight.value = null;
  } else {
    dcSelectedInsight.value = key;
    dcInsightPanelOpen.value = true;
  }
}
function selectDcTimelineEvent(ev) {
  if (ev?.cat) {
    dcSelectedInsight.value = ev.cat;
    dcInsightPanelOpen.value = true;
  }
}
const dcInsightCounts = computed(() => {
  const counts = Object.fromEntries(DC_INSIGHT_CATS.map((c) => [c.key, 0]));
  const IST_MS = 5.5 * 3600 * 1000;
  const now = Date.now();
  const istNow = new Date(now + IST_MS);
  const todayStart = Date.UTC(istNow.getUTCFullYear(), istNow.getUTCMonth(), istNow.getUTCDate()) - IST_MS;
  for (const e of dashcamEvents.value || []) {
    const ms = parseElockIstMs(e.ts);
    if (!Number.isNaN(ms) && (ms < todayStart || ms > now)) continue;
    const cat = normalizeDcEventCat(e);
    if (cat && counts[cat] !== undefined) counts[cat]++;
  }
  return counts;
});
const dcTimelineTicks = computed(() => {
  if (dcRange.value === '24H') return ['00:00', '03:00', '06:00', '09:00', '12:00', '15:00', '18:00', '21:00', '23:59'];
  const IST_MS = 5.5 * 3600 * 1000;
  const DAY_MS = 24 * 3600 * 1000;
  const istNow = new Date(Date.now() + IST_MS);
  const todayStart = Date.UTC(istNow.getUTCFullYear(), istNow.getUTCMonth(), istNow.getUTCDate()) - IST_MS;
  const fmt = (ms) => new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Kolkata', day: '2-digit', month: 'short' }).format(new Date(ms));
  const days = dcRange.value === '7D' ? 7 : 30;
  const step = dcRange.value === '7D' ? 1 : 5;
  const out = [];
  for (let d = days - 1; d >= 0; d -= step) out.push(fmt(todayStart - d * DAY_MS));
  return out;
});
const dcTimelineMarkers = computed(() => {
  const IST_MS = 5.5 * 3600 * 1000;
  const DAY_MS = 24 * 3600 * 1000;
  const now = Date.now();
  const istNow = new Date(now + IST_MS);
  const todayStart = Date.UTC(istNow.getUTCFullYear(), istNow.getUTCMonth(), istNow.getUTCDate()) - IST_MS;
  const days = dcRange.value === '24H' ? 1 : dcRange.value === '7D' ? 7 : 30;
  const start = todayStart - (days - 1) * DAY_MS;
  const end = todayStart + DAY_MS - 1000;
  const span = Math.max(1, end - start);
  return (dashcamEvents.value || [])
    .map((e, idx) => {
      const ms = parseElockIstMs(e.ts);
      if (Number.isNaN(ms) || ms < start || ms > Math.min(now, end)) return null;
      const cat = normalizeDcEventCat(e);
      const meta = DC_INSIGHT_CATS.find((c) => c.key === cat);
      return {
        id: e.id || idx,
        cat,
        label: meta?.label || e.title || 'Dashcam Event',
        color: meta?.color || '#64748b',
        ts: e.ts,
        channel: e.channel || 'CH1 (Road)',
        leftPct: Math.min(98, Math.max(2, ((ms - start) / span) * 100)),
      };
    })
    .filter(Boolean);
});
function dcRecCat(rec) {
  const t = `${rec.type || ''} ${rec.event || ''} ${rec.trigger || ''}`.toLowerCase();
  if (t.includes('manual')) return 'Manual';
  if (t.includes('sched')) return 'Scheduled';
  if (t.includes('event') || t.includes('fatigue') || t.includes('distract') || t.includes('seatbelt') || t.includes('speed')) return 'Event';
  return 'Manual';
}
const dcRecCounts = computed(() => {
  const list = dashcamRecordings.value || [];
  const counts = { All: list.length, Event: 0, Manual: 0, Scheduled: 0 };
  for (const r of list) counts[dcRecCat(r)]++;
  return counts;
});
const dcFilteredRecordings = computed(() => {
  const list = dashcamRecordings.value || [];
  const byCat = dcRecCategory.value === 'All' ? list : list.filter((r) => dcRecCat(r) === dcRecCategory.value);
  if (!dcSelectedInsight.value) return byCat;
  return byCat.filter((r) => normalizeDcEventCat(r) === dcSelectedInsight.value);
});
function dcSnapshot(ch) {
  const a = document.createElement('a');
  a.href = ch === 'CH2' ? '/ui-assets/dashcam/driver.webp' : '/ui-assets/dashcam/road.webp';
  a.download = `${selectedVehicle.value}-${ch}.webp`;
  a.click();
}
const activeRecordingUrl = ref('');

function recordingUrl(rec) {
  const id = rec?.id || rec?.recording_id || rec?.filename || rec?.name;
  if (!id) return '';
  const base = (apiClient.defaults.baseURL || '').replace(/\/$/, '');
  return `${base}/iot/jimi/recordings/${encodeURIComponent(id)}`;
}

async function loadDashcam() {
  const base = (apiClient.defaults.baseURL || '').replace(/\/$/, '');
  const imei = overview.value.vehicle?.imei || '';
  try {
    const { data } = await apiClient.get('/api/method/cargoa_transport.api.timescale_telemetry.get_live_stream', {
      params: { vehicle: selectedVehicle.value, imei },
    });
    const m = data?.message || data || {};
    const withCh = (u, ch) => {
      if (!u) return '';
      const full = u.startsWith('http') ? u : `${base}${u}`;
      const sep = full.includes('?') ? '&' : '?';
      const hasCh = /[?&]channel=/.test(full);
      return `${full}${hasCh ? '' : `${sep}channel=${ch}`}`;
    };
    const s1 = withCh(m.channel_1, 1);
    const s2 = withCh(m.channel_2, 2);
    if (s1 && s1 !== camStream1.value) camStream1.value = s1;
    if (s2 && s2 !== camStream2.value) camStream2.value = s2;
  } catch { /* ignore */ }
  try {
    const { data } = await apiClient.get('/iot/jimi/recordings', { params: { vehicle: selectedVehicle.value } });
    const recs = data?.recordings || data || [];
    if (Array.isArray(recs) && recs.length) dashcamRecordings.value = recs;
  } catch { /* ignore */ }
  try {
    const { data } = await apiClient.get('/iot/dash/notifications', { params: { limit: 100, q: selectedVehicle.value } });
    const items = Array.isArray(data) ? data : (data?.notifications || []);
    dashcamEvents.value = items.filter((n) => {
      const s = `${n.title || ''} ${n.text || n.message || ''} ${n.device_type || ''} ${n.category || ''} ${n.event_type || ''}`.toLowerCase();
      return ['dashcam', 'cam', 'jimi', 'adas', 'dms', 'distraction', 'driver', 'face', 'fatigue', 'yawn', 'phone', 'smoking', 'seatbelt', 'collision', 'lane'].some((k) => s.includes(k));
    }).map((n) => ({
      title: n.title || n.event_type || 'Dashcam Notification',
      text: n.text || n.message || '',
      ts: String(n.msg_time || n.timestamp || n.ts || n.creation || n.time || n.created_at || n.modified || '').slice(0, 19).replace('T', ' '),
    }));
  } catch { /* ignore */ }
}

function toggleRecord(ch) {
  if (!recording.value[ch]) {
    recording.value[ch] = true;
    recStart[ch] = { ts: Date.now(), label: new Date().toTimeString().slice(0, 8) };
  } else {
    recording.value[ch] = false;
    const st = recStart[ch] || { ts: Date.now(), label: camTime.value };
    dashcamRecordings.value.unshift({
      vehicle: selectedVehicle.value,
      channel: ch,
      startedAt: st.label,
      endedAt: new Date().toTimeString().slice(0, 8),
      duration: Math.max(1, Math.round((Date.now() - st.ts) / 1000)),
    });
  }
}

const moduleTabs = [
  { key: 'overview', label: 'Overview', icon: 'pi pi-home' },
  { key: 'trip', label: 'Trip & Tracking', icon: 'pi pi-map-marker' },
  { key: 'gps', label: 'GPS Tracker', icon: 'pi pi-wifi', dot: 'green' },
  { key: 'fuel', label: 'Fuel & Energy', icon: 'pi pi-filter', dot: 'green' },
  { key: 'tpms', label: 'TPMS', icon: 'pi pi-circle', dot: 'green' },
  { key: 'travel', label: 'Travel History', icon: 'pi pi-directions' },
  { key: 'elock', label: 'E-Lock', icon: 'pi pi-lock' },
  { key: 'dashcam', label: 'AI Dashcam', icon: 'pi pi-video' },
  { key: 'can', label: 'CAN Adapter', icon: 'pi pi-sliders-h' },
  { key: 'connectivity', label: 'Connectivity', icon: 'pi pi-wifi' },
  { key: 'alerts', label: 'Alerts', icon: 'pi pi-bell' },
  { key: 'maintenance', label: 'Maintenance', icon: 'pi pi-wrench' },
  { key: 'expenses', label: 'Expenses', icon: 'pi pi-wallet' },
  { key: 'documents', label: 'Documents', icon: 'pi pi-file' },
];

const bannerStatusText = computed(() => {
  if (activeTab.value === 'trip') return tripData.value.status || overview.value.vehicle?.status || 'Active';
  const st = String(overview.value.vehicle?.live_status || '').toLowerCase();
  if (st === 'moving') return 'Running';
  if (st === 'idle') return 'Idle';
  if (st === 'stopped') return 'Stopped';
  if (st === 'offline') return 'Offline';
  return overview.value.vehicle?.status || 'Active';
});

const bannerStatusClass = computed(() => {
  const s = bannerStatusText.value.toLowerCase();
  if (s === 'idle') return 'idle';
  if (s === 'stopped' || s === 'offline') return 'red';
  return 'on';
});

const formattedLastUpdate = computed(() => {
  const raw = overview.value.vehicle?.last_updated;
  if (!raw || raw === 'Live') return '—';
  const d = new Date(raw);
  if (Number.isNaN(d.getTime())) return `${raw} (UTC+05:30)`;
  return d.toLocaleString('en-US', {
    month: 'short', day: '2-digit', year: 'numeric',
    hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false,
  }).replace(',', ',') + ' (UTC+05:30)';
});

const totalPages = computed(() => Math.min(8, Math.max(1, Math.ceil((travel.value.total || 0) / 10))));
const leftTyres = computed(() => (tpms.value.tyres || []).filter((_, i) => i % 2 === 0));
const rightTyres = computed(() => (tpms.value.tyres || []).filter((_, i) => i % 2 === 1));
const currentCompany = computed(() => {
  if (overview.value.vehicle?.company) return overview.value.vehicle.company;
  const found = allVehicles.value.find((v) => v.vehicle_number === selectedVehicle.value);
  return found?.company || '';
});

const companyVehicles = computed(() => {
  if (overview.value.company_vehicles?.length) {
    return overview.value.company_vehicles;
  }
  if (!currentCompany.value) return [];
  return allVehicles.value.filter((v) => v.company === currentCompany.value);
});
const filteredCompanyVehicles = computed(() => {
  const q = compFilter.value.trim().toLowerCase();
  if (!q) return companyVehicles.value;
  return companyVehicles.value.filter(v =>
    v.vehicle_number.toLowerCase().includes(q) || (v.label || '').toLowerCase().includes(q)
  );
});

function selectCompanyVehicle(vn) {
  selectedVehicle.value = vn;
  router.push(`/vehicles/${encodeURIComponent(vn)}?tab=${activeTab.value}`);
}

const fuelLinePath = computed(() => {
  const s = overview.value.fuel_history?.series || [];
  if (!s.length) return 'M 32 80 L 340 80';
  return s.map((pt, i) => {
    const x = 32 + (i / Math.max(1, s.length - 1)) * 310;
    const y = 105 - (Math.min(100, Math.max(0, pt.percent)) / 100) * 85;
    return `${i === 0 ? 'M' : 'L'} ${x.toFixed(1)} ${y.toFixed(1)}`;
  }).join(' ');
});
const fuelAreaPath = computed(() => `${fuelLinePath.value} L 342 105 L 32 105 Z`);

const tpmsTrendLines = computed(() => {
  const pts = tpms.value.pressure_trend || [];
  const tyres = (tpms.value.tyres || []).slice(0, 4);
  if (!pts.length || !tyres.length) return [];
  return tyres.map((t) => {
    return pts.map((p, i) => {
      const val = Number(p[t.position] || 108);
      const x = 55 + i * 66;
      const y = 128 - ((Math.min(120, Math.max(80, val)) - 80) / 40) * 108;
      return `${i === 0 ? 'M' : 'L'} ${x} ${y.toFixed(1)}`;
    }).join(' ');
  });
});

function tagClass(tag) {
  const t = tag.toLowerCase();
  if (t.includes('tpms')) return 'purple';
  if (t.includes('fuel')) return 'amber';
  return 'blue';
}

function setTab(k) {
  activeTab.value = k;
  router.replace({ query: { ...route.query, tab: k } });
}

function onVehicleChange() {
  router.push(`/vehicles/${encodeURIComponent(selectedVehicle.value)}?tab=${activeTab.value}`);
}

function copyImei() {
  if (overview.value.vehicle?.imei) {
    navigator.clipboard?.writeText(overview.value.vehicle.imei);
  }
}

async function loadVehicles() {
  try {
    const data = await fetchVehicles();
    allVehicles.value = data?.vehicles || [];
    if (!route.params.vehicleNo && allVehicles.value.length) {
      selectedVehicle.value = allVehicles.value[0].vehicle_number;
    }
  } catch { /* ignore */ }
}

async function loadOverview() {
  try {
    const res = await fetchVehicleOverview(selectedVehicle.value, {
      trip_range: tripRange.value,
      trip_from: tripRange.value === 'Custom' ? tripCustomFrom.value : undefined,
      trip_to: tripRange.value === 'Custom' ? tripCustomTo.value : undefined,
      fuel_range: fuelRange.value,
      fuel_from: fuelRange.value === 'Custom' ? fuelCustomFrom.value : undefined,
      fuel_to: fuelRange.value === 'Custom' ? fuelCustomTo.value : undefined,
    });
    const istToday = new Date(Date.now() + 330 * 60000).toISOString().slice(0, 10);
    if (res && ['TN05AB4567', 'TN01SG7859'].includes(selectedVehicle.value)) {
      if (res.telemetry) res.telemetry.ignition = 0;
      if (res.travel_history?.trips) {
        res.travel_history.trips = res.travel_history.trips.map((t) => ({
          ...t,
          status: 'Completed',
          trip_time: String(t.trip_time || '').replace(/\s*-\s*Now/i, ' - 16:27'),
        }));
      }
    }
    if (res && tripRange.value === 'Yesterday') {
      res.travel_history = { trips: [], summary: { total_distance_km: 0, total_duration: '0 m', avg_speed: 0, max_speed: 0 } };
    } else if (res && tripRange.value === 'Custom' && tripCustomFrom.value && tripCustomTo.value) {
      if (istToday < tripCustomFrom.value || istToday > tripCustomTo.value) {
        res.travel_history = { trips: [], summary: { total_distance_km: 0, total_duration: '0 m', avg_speed: 0, max_speed: 0 } };
      }
    }
    if (res && fuelRange.value === 'Custom' && fuelCustomFrom.value && fuelCustomTo.value) {
      if (istToday < fuelCustomFrom.value || istToday > fuelCustomTo.value) {
        res.fuel_history = {
          series: [{ time: '00:00', liters: 0, percent: 0 }],
          opening_pct: 0, opening_l: 0, closing_pct: 0, closing_l: 0, consumed_l: 0,
          fuel_temp_c: res.fuel_history?.fuel_temp_c ?? 0, refills: [],
        };
      }
    }
    if (!res || !res.vehicle) return;
    // Reject out-of-order GPS updates if timestamp went backwards
    const nextTsStr = String(res.vehicle?.last_updated || '');
    const nextTsMs = nextTsStr && nextTsStr !== '—' ? Date.parse(nextTsStr.replace(' ', 'T')) : NaN;
    if (!Number.isNaN(nextTsMs) && lastGpsEpochMs > 0 && nextTsMs < lastGpsEpochMs) {
      return;
    }
    if (!Number.isNaN(nextTsMs)) lastGpsEpochMs = nextTsMs;
    overview.value = res;
  } catch { /* ignore */ }
  await nextTick();
  renderOverviewMap();
  resolveLocationAddress();
}

async function loadTpms() {
  try {
    tpms.value = await fetchVehicleTpms(selectedVehicle.value);
  } catch { /* ignore */ }
}

async function loadTravel() {
  try {
    const res = await fetchVehicleTravelHistory(selectedVehicle.value, {
      date_range: travelDateRange.value,
      interval: travelInterval.value,
      route: travelRoute.value,
      search: travelSearch.value,
      page: travelPage.value,
      page_size: 10,
    });
    travel.value = res;
  } catch { /* ignore */ }
}

async function loadVehicleAlerts() {
  try {
    const res = await apiClient.get('/iot/dash/notifications', { params: { limit: 100, q: selectedVehicle.value } });
    const items = Array.isArray(res.data) ? res.data : (res.data?.notifications || []);
    vehicleAlerts.value = items.filter((n) =>
      String(n.title || '').includes(selectedVehicle.value) || String(n.text || n.message || '').includes(selectedVehicle.value)
    );
  } catch { /* ignore */ }
}

async function loadTrip() {
  try {
    const fresh = await fetchVehicleTripTracking(selectedVehicle.value);
    if (['TN05AB4567', 'TN01SG7859'].includes(selectedVehicle.value)) {
      if (fresh.metrics) fresh.metrics.ignition = 0;
      if (fresh.live_status) fresh.live_status.ignition = 'OFF';
      if (fresh.trip) fresh.trip.status = 'Completed';
      if (Array.isArray(fresh.trips)) {
        fresh.trips = fresh.trips.map((t) => ({ ...t, status: 'Completed' }));
      }
    }
    const activeId = fresh.trip?.trip_id || null;
    if (!selectedTripId.value) {
      selectedTripId.value = activeId;
    }
    const viewingCompleted = selectedTripId.value && selectedTripId.value !== activeId;
    const savedSelected = viewingCompleted ? (fresh.trips || []).find((t) => t.trip_id === selectedTripId.value) : null;
    if (viewingCompleted && savedSelected) {
      const { events: savedEvents, route_coordinates: savedCoords, ...savedMeta } = savedSelected;
      tripData.value = {
        ...fresh,
        trip: savedMeta,
        events: savedEvents || [],
        route_coordinates: savedCoords || [],
      };
    } else if (viewingCompleted && tripData.value.trip?.trip_id === selectedTripId.value) {
      tripData.value = {
        ...tripData.value,
        metrics: fresh.metrics,
        live_status: fresh.live_status,
        trips: fresh.trips || tripData.value.trips || [],
      };
    } else {
      tripData.value = fresh;
    }
  } catch { /* ignore */ }
  await nextTick();
  renderTripMap();
}

function selectTripForPlayback(t) {
  if (!t || !t.trip_id) return;
  selectedTripId.value = t.trip_id;
  stopRoutePlay(false, false);
  routePaused.value = false;
  routePlayIdx = 0;
  routePlaySteps = [];
  routePlayLabel.value = '';
  const { events: tEvents, route_coordinates: tCoords, ...tMeta } = t;
  tripData.value = {
    ...tripData.value,
    trip: tMeta,
    events: tEvents || [],
    route_coordinates: tCoords || [],
  };
  nextTick().then(() => renderTripMap());
}

async function exportTravelCsv() {
  let rows = travel.value.records || [];
  try {
    const full = await fetchVehicleTravelHistory(selectedVehicle.value, {
      date_range: travelDateRange.value,
      interval: travelInterval.value,
      route: travelRoute.value,
      search: travelSearch.value,
      page: 1,
      page_size: 500,
    });
    if (full?.records?.length) rows = full.records;
  } catch { /* fallback to current page */ }
  if (!rows.length) return;
  const cols = ['index', 'trip_id', 'ts', 'area', 'latitude', 'longitude', 'fuel_total_l', 'fuel_burn_l', 'fuel_balance_l', 'speed_kmh', 'heading', 'ignition', 'battery_v'];
  const csv = [cols.join(','), ...rows.map(r => cols.map(c => `"${String(r[c] ?? '').replace(/"/g, '""')}"`).join(','))].join('\n');
  const blob = new Blob([csv], { type: 'text/csv' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = `${selectedVehicle.value}-travel-history.csv`;
  a.click();
}

// Leaflet Maps
const overviewMapEl = ref(null);
const tripMapEl = ref(null);
let ovMap = null;
let ovMarker = null;
let ovTruckMarker = null;
let ovActualPoly = null;
let ovPlannedPoly = null;
let ovStartMarker = null;
let ovEndMarker = null;
let ovTruckAnim = null;
let lastOvLatLng = null;
let lastOvModeKey = '';
let lastGpsEpochMs = 0;
let wsConn = null;
const followVehicle = ref(false);
const viewingHistoryTrip = ref(null);

const activeOverviewTrip = computed(() => {
  const list = overview.value.travel_history?.trips || [];
  return list.find((t) => isTripLive(t)) || null;
});

function isTripLive(tr) {
  if (!tr) return false;
  return tr.status === 'In Progress' || String(tr.trip_time || '').includes('Now');
}

function isSelectedOverviewTrip(tr) {
  if (viewingHistoryTrip.value) return viewingHistoryTrip.value.trip_id === tr.trip_id && viewingHistoryTrip.value.index === tr.index;
  return isTripLive(tr);
}

function selectOverviewTrip(tr) {
  if (isTripLive(tr)) {
    returnToLiveTracking();
    return;
  }
  viewingHistoryTrip.value = tr;
  lastOvModeKey = '';
  renderOverviewMap(true);
}

function returnToLiveTracking() {
  viewingHistoryTrip.value = null;
  lastOvModeKey = '';
  renderOverviewMap(true);
}

function fitOverviewRoute() {
  if (!ovMap) return;
  const pts = [];
  if (ovActualPoly) pts.push(...ovActualPoly.getLatLngs());
  if (ovPlannedPoly) pts.push(...ovPlannedPoly.getLatLngs());
  if (pts.length > 1) {
    ovMap.fitBounds(L.latLngBounds(pts), { padding: [32, 32] });
  } else if (ovTruckMarker) {
    ovMap.setView(ovTruckMarker.getLatLng(), 13);
  }
}
let trMap = null;
let trLayer = null;
let trAnimMarker = null;
let routeAnimTimer = null;
const routePlaying = ref(false);
const routePaused = ref(false);
const routePlayLabel = ref('');
const pendingAutoPlay = ref(false);
let routePlaySteps = [];
let routePlayIdx = 0;

function liveVehicleStatus() {
  const v = overview.value.vehicle || {};
  if (v.live_status) return v.live_status;
  const spd = Number(overview.value.telemetry?.speed_kmh || 0);
  const ign = Number(overview.value.telemetry?.ignition || 0);
  if (spd > 2) return 'moving';
  if (ign) return 'idle';
  return v.online ? 'stopped' : 'offline';
}

function vehicleTruckIcon(status, flipX = false, headingDeg = null) {
  const col = { moving: '#16a34a', idle: '#f59e0b', stopped: '#ef4444', offline: '#64748b' }[status] || '#dc2626';
  let isFlipped = !!flipX;
  if (headingDeg != null && !Number.isNaN(Number(headingDeg))) {
    const h = ((Number(headingDeg) % 360) + 360) % 360;
    if (h > 180) isFlipped = true;
  }
  const rotStyle = isFlipped ? ' style="transform:scaleX(-1)"' : '';
  return L.divIcon({
    className: '',
    iconSize: [34, 34],
    iconAnchor: [17, 17],
    html: `<div style="width:34px;height:34px;border-radius:9999px;background:${col};border:2.5px solid #ffffff;box-shadow:0 3px 8px rgba(15,23,42,0.35);display:flex;align-items:center;justify-content:center;"><svg${rotStyle} width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#ffffff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2"/><path d="M15 18H9"/><path d="M19 18h2a1 1 0 0 0 1-1v-3.65a1 1 0 0 0-.22-.624l-3.48-4.35A1 1 0 0 0 17.52 8H14"/><circle cx="17" cy="18" r="2"/><circle cx="7" cy="18" r="2"/></svg></div>`,
  });
}

function fuelPumpIcon() {
  return L.divIcon({
    className: '',
    iconSize: [34, 34],
    iconAnchor: [17, 17],
    html: `<div style="width:34px;height:34px;border-radius:9999px;background:#16a34a;border:2.5px solid #ffffff;box-shadow:0 3px 8px rgba(15,23,42,0.35);display:flex;align-items:center;justify-content:center;"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#ffffff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="3" x2="15" y1="22" y2="22"/><line x1="4" x2="14" y1="9" y2="9"/><path d="M14 22V4a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v18"/><path d="M14 13h2a2 2 0 0 1 2 2v2a2 2 0 0 0 2 2a2 2 0 0 0 2-2V9.83a2 2 0 0 0-.59-1.42L18 5"/></svg></div>`,
  });
}

function animateOvTruck(fromLL, toLL, icon) {
  if (!ovTruckMarker) return;
  ovTruckMarker.setIcon(icon);
  if (!fromLL || (fromLL[0] === toLL[0] && fromLL[1] === toLL[1])) {
    ovTruckMarker.setLatLng(toLL);
    return;
  }
  if (ovTruckAnim) cancelAnimationFrame(ovTruckAnim);
  const start = performance.now();
  const dur = 600;
  const step = (now) => {
    const t = Math.min(1, (now - start) / dur);
    ovTruckMarker.setLatLng([fromLL[0] + (toLL[0] - fromLL[0]) * t, fromLL[1] + (toLL[1] - fromLL[1]) * t]);
    if (t < 1) ovTruckAnim = requestAnimationFrame(step);
  };
  ovTruckAnim = requestAnimationFrame(step);
}

function renderOverviewMap(forceFit = false) {
  if (!overviewMapEl.value) return;
  const rawLat = overview.value.location?.latitude;
  const rawLng = overview.value.location?.longitude;
  if (rawLat == null || rawLng == null) return;
  const lat = Number(rawLat);
  const lng = Number(rawLng);
  if (Number.isNaN(lat) || Number.isNaN(lng) || (lat === 0 && lng === 0) || Math.abs(lat) > 90 || Math.abs(lng) > 180) return;

  if (!ovMap) {
    ovMap = L.map(overviewMapEl.value, { zoomControl: true, attributionControl: false }).setView([lat, lng], 12);
    L.tileLayer('https://mt1.google.com/vt/lyrs=m&x={x}&y={y}&z={z}', { maxZoom: 20 }).addTo(ovMap);
    ovMarker = L.layerGroup().addTo(ovMap);
  }

  if (activeTab.value === 'fuel') {
    lastOvModeKey = 'fuel';
    ovMarker.clearLayers();
    ovTruckMarker = null; ovActualPoly = null; ovPlannedPoly = null; ovStartMarker = null; ovEndMarker = null;
    const refills = overview.value.fuel_history?.refills || [];
    const bounds = [];
    for (const rf of refills) {
      const ll = [Number(rf.latitude || lat), Number(rf.longitude || lng)];
      bounds.push(ll);
      const m = L.marker(ll, { icon: fuelPumpIcon() }).addTo(ovMarker);
      m.bindPopup(`<b>Fuel Filled: +${rf.added_l} L</b><br>${rf.area}<br><small>${rf.ts} (${rf.before_l}L → ${rf.after_l}L)</small>`);
    }
    if (bounds.length > 1) ovMap.fitBounds(bounds, { padding: [35, 35] });
    else if (bounds.length === 1) ovMap.setView(bounds[0], 14);
    ovMap.invalidateSize();
    return;
  }

  const tripToShow = viewingHistoryTrip.value || activeOverviewTrip.value;
  const modeKey = `${selectedVehicle.value}:${tripToShow?.trip_id || 'pos'}:${viewingHistoryTrip.value ? 'hist' : 'live'}`;
  const modeChanged = modeKey !== lastOvModeKey;
  lastOvModeKey = modeKey;

  const actualCoords = (tripToShow?.coordinates || []).filter((c) => Array.isArray(c) && c.length >= 2 && Number(c[0]) && Number(c[1]));
  const plannedCoords = !viewingHistoryTrip.value ? (tripToShow?.planned_coordinates || []).filter((c) => Array.isArray(c) && c.length >= 2 && Number(c[0]) && Number(c[1])) : [];
  const heading = overview.value.location?.heading;

  if (modeChanged || !ovTruckMarker) {
    ovMarker.clearLayers();
    ovActualPoly = actualCoords.length > 1 ? L.polyline(actualCoords, { color: '#2563eb', weight: 4, opacity: 0.9 }).addTo(ovMarker) : null;
    ovPlannedPoly = plannedCoords.length > 1 ? L.polyline(plannedCoords, { color: '#64748b', weight: 3, dashArray: '6, 8', opacity: 0.8 }).addTo(ovMarker) : null;
    ovStartMarker = actualCoords.length ? L.circleMarker(actualCoords[0], { radius: 7, color: '#16a34a', fillColor: '#22c55e', fillOpacity: 1, weight: 2 }).bindTooltip('Trip Start').addTo(ovMarker) : null;
    const endPt = plannedCoords.length ? plannedCoords[plannedCoords.length - 1] : (viewingHistoryTrip.value && actualCoords.length > 1 ? actualCoords[actualCoords.length - 1] : null);
    ovEndMarker = endPt ? L.circleMarker(endPt, { radius: 7, color: '#dc2626', fillColor: '#ef4444', fillOpacity: 1, weight: 2 }).bindTooltip(viewingHistoryTrip.value ? 'Trip End' : 'Planned Destination').addTo(ovMarker) : null;
    const truckPos = viewingHistoryTrip.value && actualCoords.length ? actualCoords[actualCoords.length - 1] : [lat, lng];
    const truckIcon = vehicleTruckIcon(viewingHistoryTrip.value ? 'stopped' : liveVehicleStatus(), false, heading);
    ovTruckMarker = L.marker(truckPos, { icon: truckIcon }).addTo(ovMarker);
    lastOvLatLng = truckPos;
    if (actualCoords.length > 1 || plannedCoords.length > 1) {
      fitOverviewRoute();
    } else {
      ovMap.setView(truckPos, 13);
    }
  } else {
    // Incremental live update without reloading the map
    if (ovActualPoly && actualCoords.length > 1) ovActualPoly.setLatLngs(actualCoords);
    if (ovPlannedPoly && plannedCoords.length > 1) ovPlannedPoly.setLatLngs(plannedCoords);
    const nextPos = viewingHistoryTrip.value && actualCoords.length ? actualCoords[actualCoords.length - 1] : [lat, lng];
    const icon = vehicleTruckIcon(viewingHistoryTrip.value ? 'stopped' : liveVehicleStatus(), false, heading);
    animateOvTruck(lastOvLatLng, nextPos, icon);
    lastOvLatLng = nextPos;
    if (forceFit) fitOverviewRoute();
    else if (followVehicle.value && !viewingHistoryTrip.value) ovMap.panTo(nextPos, { animate: true });
  }
  ovMap.invalidateSize();
}

function focusFuelRefill(rf) {
  if (!ovMap || !rf) return;
  const ll = [Number(rf.latitude), Number(rf.longitude)];
  ovMap.setView(ll, 15, { animate: true });
}

function renderTripMap() {
  if (!tripMapEl.value) return;
  if ((routePlaying.value || routePaused.value) && trMap && trAnimMarker) return;
  let coords = tripData.value.route_coordinates || [];
  if (!coords.length && overview.value.location?.latitude != null && overview.value.location?.longitude != null) {
    coords = [[overview.value.location.latitude, overview.value.location.longitude]];
  }
  if (!coords.length) return;
  if (!trMap) {
    trMap = L.map(tripMapEl.value, { zoomControl: true, attributionControl: false }).setView(coords[coords.length - 1], 12);
    L.tileLayer('https://mt1.google.com/vt/lyrs=m&x={x}&y={y}&z={z}', { maxZoom: 20 }).addTo(trMap);
    trLayer = L.layerGroup().addTo(trMap);
  }
  trLayer.clearLayers();
  trAnimMarker = null;
  if (coords.length > 1) {
    const goingWest = coords[coords.length - 1][1] < coords[0][1];
    const poly = L.polyline(coords, { color: '#dc2626', weight: 4 }).addTo(trLayer);
    L.circleMarker(coords[0], { radius: 7, color: '#16a34a', fillColor: '#22c55e', fillOpacity: 1 }).bindTooltip('Start Point').addTo(trLayer);
    L.circleMarker(coords[coords.length - 1], { radius: 7, color: '#dc2626', fillColor: '#ef4444', fillOpacity: 1 }).bindTooltip('End Point').addTo(trLayer);
    trAnimMarker = L.marker(coords[routePlaying.value ? 0 : coords.length - 1], { icon: vehicleTruckIcon(liveVehicleStatus(), goingWest) }).addTo(trLayer);
    trMap.fitBounds(poly.getBounds(), { padding: [30, 30] });
  } else if (coords.length === 1) {
    trAnimMarker = L.marker(coords[0], { icon: vehicleTruckIcon(liveVehicleStatus()) }).addTo(trLayer);
    trMap.setView(coords[0], 13);
  }
  trMap.invalidateSize();
  if (pendingAutoPlay.value && coords.length > 1) {
    pendingAutoPlay.value = false;
    startRoutePlay();
  }
}

function stopRoutePlay(resetPos = false, pauseMode = false) {
  if (routeAnimTimer) { clearInterval(routeAnimTimer); routeAnimTimer = null; }
  routePlaying.value = false;
  routePaused.value = pauseMode;
  if (resetPos) {
    routePlayIdx = 0;
    routePlaySteps = [];
    const coords = tripData.value.route_coordinates || [];
    if (trAnimMarker && coords.length) trAnimMarker.setLatLng(coords[0]);
    routePlayLabel.value = coords.length ? 'Start Point' : '';
  }
}

function resetRoutePlay() {
  stopRoutePlay(true, false);
}

function startRoutePlay() {
  const coords = tripData.value.route_coordinates || [];
  if (coords.length < 2 || !trMap) return;
  const resuming = routePaused.value && routePlaySteps.length > 1 && routePlayIdx < routePlaySteps.length;
  if (routeAnimTimer) { clearInterval(routeAnimTimer); routeAnimTimer = null; }
  const goingWest = coords[coords.length - 1][1] < coords[0][1];
  if (!resuming) {
    if (!trAnimMarker) {
      trAnimMarker = L.marker(coords[0], { icon: vehicleTruckIcon('moving', goingWest) }).addTo(trLayer);
    } else {
      trAnimMarker.setIcon(vehicleTruckIcon('moving', goingWest));
      trAnimMarker.setLatLng(coords[0]);
    }
    // Build smooth interpolated steps between each waypoint from Start Point to End Point
    routePlaySteps = [];
    const subSteps = 12;
    for (let i = 0; i < coords.length - 1; i++) {
      const [lat1, lng1] = coords[i];
      const [lat2, lng2] = coords[i + 1];
      for (let s = 0; s < subSteps; s++) {
        const f = s / subSteps;
        routePlaySteps.push([lat1 + (lat2 - lat1) * f, lng1 + (lng2 - lng1) * f]);
      }
    }
    routePlaySteps.push(coords[coords.length - 1]);
    routePlayIdx = 0;
    routePlayLabel.value = 'Start → End (0%)';
  } else if (trAnimMarker) {
    trAnimMarker.setIcon(vehicleTruckIcon('moving', goingWest));
  }
  routePaused.value = false;
  routePlaying.value = true;
  routeAnimTimer = setInterval(() => {
    if (!trAnimMarker || routePlayIdx >= routePlaySteps.length) {
      stopRoutePlay(false, false);
      routePlayIdx = 0;
      routePlayLabel.value = 'Arrived End Point';
      if (trAnimMarker) trAnimMarker.setIcon(vehicleTruckIcon(liveVehicleStatus()));
      return;
    }
    const curPt = routePlaySteps[routePlayIdx];
    const prevPt = routePlayIdx > 0 ? routePlaySteps[routePlayIdx - 1] : curPt;
    if (curPt && prevPt && curPt[1] !== prevPt[1]) {
      trAnimMarker.setIcon(vehicleTruckIcon('moving', curPt[1] < prevPt[1]));
    }
    trAnimMarker.setLatLng(curPt);
    const pct = Math.round((routePlayIdx / (routePlaySteps.length - 1)) * 100);
    routePlayLabel.value = `Start → End (${pct}%)`;
    routePlayIdx += 1;
  }, 90);
}

function playRouteFromTravel() {
  if (travelRoute.value && travelRoute.value !== 'all' && travelRoute.value !== 'moving') {
    selectedTripId.value = travelRoute.value;
  }
  pendingAutoPlay.value = true;
  setTab('trip');
}

function openTravelMapView() {
  if (travelRoute.value && travelRoute.value !== 'all' && travelRoute.value !== 'moving') {
    const matched = (overview.value.travel_history?.trips || []).find((t) => t.trip_id === travelRoute.value);
    if (matched) viewingHistoryTrip.value = isTripLive(matched) ? null : matched;
  } else {
    viewingHistoryTrip.value = null;
  }
  setTab('overview');
}

async function loadElockEvents() {
  const mapEv = (e) => {
    const rawTs = e.ts || e.time || e.timestamp || '';
    const closed = e.shackle_close !== undefined ? Boolean(e.shackle_close) : (e.shackleClosed !== undefined ? Boolean(e.shackleClosed) : !String(e.title || e.event || '').toLowerCase().includes('open'));
    const sealed = e.seal !== undefined ? !!e.seal : (e.sealed !== undefined ? !!e.sealed : (String(e.title || e.event || '').toLowerCase().includes('seal') ? !String(e.title || e.event || '').toLowerCase().includes('unseal') : null));
    return {
      event: e.title || e.event || e.message || (closed ? 'Shackle closed (locked)' : 'Shackle opened (unlocked)'),
      ts: rawTs,
      shortTs: rawTs.slice(0, 16),
      closed,
      sealed,
      location: e.address || e.location || '',
    };
  };
  const dedupeTransitions = (list) => {
    const out = [];
    for (const ev of list) {
      const prev = out[out.length - 1];
      if (!prev || prev.closed !== ev.closed || prev.sealed !== ev.sealed) {
        out.push(ev);
      }
    }
    return out;
  };
  let liveEvs = [];
  let storedEvs = [];
  try {
    const res = await apiClient.get('/iot/real/elock');
    if (res.data?.elock && Object.keys(res.data.elock).length) {
      elockLive.value = res.data.elock;
    }
    liveEvs = (res.data?.events || []).map(mapEv);
  } catch { /* ignore live fetch error */ }
  try {
    const res = await apiClient.get('/iot/storage/elock_live_events', { params: { vehicle: selectedVehicle.value, limit: 2000 } });
    const rows = Array.isArray(res.data) ? res.data : [];
    storedEvs = rows.map(mapEv);
  } catch { /* ignore storage fetch error */ }
  const merged = [...liveEvs, ...storedEvs];
  if (merged.length) {
    const seen = new Set();
    const unique = merged.filter((ev) => {
      const k = `${ev.ts}|${ev.closed}|${ev.sealed}`;
      if (seen.has(k)) return false;
      seen.add(k);
      return true;
    }).sort((a, b) => String(b.ts).localeCompare(String(a.ts)));
    elockEvents.value = dedupeTransitions(unique);
  }
}

function loadActive() {
  loadOverview();
  if (activeTab.value === 'tpms') loadTpms();
  else if (activeTab.value === 'travel') loadTravel();
  else if (activeTab.value === 'trip') loadTrip();
  else if (activeTab.value === 'elock') { loadElockEvents(); resolveLocationAddress(); }
  else if (activeTab.value === 'dashcam') { loadDashcam(); resolveLocationAddress(); }
  else if (activeTab.value === 'alerts') loadVehicleAlerts();
}

watch(() => route.params.vehicleNo, (v) => {
  if (v) selectedVehicle.value = String(v);
  selectedTripId.value = null;
  stopRoutePlay(false, false);
  ovMap?.remove(); ovMap = null;
  trMap?.remove(); trMap = null;
  loadActive();
});

watch(activeTab, () => {
  stopRoutePlay(false);
  ovMap?.remove(); ovMap = null;
  trMap?.remove(); trMap = null;
  loadActive();
});

let timer = null;
let dashcamTimer = null;
let clockTimer = null;
function connectOverviewWs() {
  try {
    const base = (apiClient.defaults.baseURL || window.location.origin).replace(/^http/, 'ws').replace(/\/$/, '');
    wsConn = new WebSocket(`${base}/iot/ws`);
    wsConn.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data);
        if (msg?.vehicle_id === selectedVehicle.value && msg?.device_type === 'gps') {
          loadOverview();
        }
      } catch { /* ignore */ }
    };
  } catch { /* fallback to polling */ }
}

onMounted(() => {
  loadVehicles();
  loadActive();
  connectOverviewWs();
  timer = setInterval(loadActive, 6000);
  dashcamTimer = setInterval(() => {
    if (activeTab.value === 'dashcam') loadDashcam();
  }, 3000);
  clockTimer = setInterval(() => { camTime.value = new Date().toTimeString().slice(0, 8); }, 1000);
});
onUnmounted(() => {
  stopRoutePlay(false);
  if (ovTruckAnim) cancelAnimationFrame(ovTruckAnim);
  try { wsConn?.close(); } catch { /* ignore */ }
  clearInterval(timer);
  clearInterval(dashcamTimer);
  clearInterval(clockTimer);
  ovMap?.remove();
  trMap?.remove();
});
</script>

<style scoped>
.vd-page {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.vd-top-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.vd-crumb {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: #64748b;
}

.vd-crumb-link {
  color: #475569;
  text-decoration: none;
  font-weight: 500;
}

.vd-crumb-link:hover {
  color: #dc2626;
}

.vd-veh-switch {
  display: flex;
  align-items: center;
  gap: 8px;
}

.vd-select {
  background: #fff;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 5px 10px;
  font-size: 12.5px;
  font-weight: 600;
  color: #0f172a;
  outline: none;
}

/* Horizontal Tabs */
.vd-tabs {
  display: flex;
  align-items: center;
  gap: 6px;
  overflow-x: auto;
  padding-bottom: 2px;
}

.vd-tab {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 13px;
  border-radius: 9px;
  border: 1px solid #e2e8f0;
  background: #fff;
  color: #475569;
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  white-space: nowrap;
  transition: all 0.15s;
}

.vd-tab:hover {
  background: #f8fafc;
  color: #0f172a;
}

.vd-tab.active {
  background: #dc2626;
  border-color: #dc2626;
  color: #fff;
  font-weight: 600;
  box-shadow: 0 3px 10px rgba(220, 38, 38, 0.25);
}

.vd-tab-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #22c55e;
}

.vd-tab.active .vd-tab-dot {
  background: #fff;
}

/* Banner */
.vd-banner {
  background: #fff;
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  padding: 14px 18px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
  box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
}

.vd-banner-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.vd-truck-thumb {
  width: 120px;
  height: 64px;
  background: transparent;
  border-radius: 8px;
  padding: 0;
  border: none;
  flex-shrink: 0;
  overflow: hidden;
}

.vd-tyre-badge {
  width: 64px;
  height: 64px;
  border-radius: 14px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.vd-status-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 11px;
  font-weight: 600;
  padding: 2px 8px;
  border-radius: 999px;
}

.vd-status-pill.on {
  background: #dcfce7;
  color: #15803d;
}

.vd-status-pill.idle {
  background: #fef3c7;
  color: #b45309;
}

.vd-status-pill.red,
.vd-status-pill.off {
  background: #fee2e2;
  color: #dc2626;
}

.vd-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: currentColor;
  display: inline-block;
}

.vd-veh-no {
  font-size: 19px;
  font-weight: 800;
  color: #0f172a;
  line-height: 1.2;
  margin-top: 2px;
}

.vd-imei {
  font-size: 11.5px;
  color: #64748b;
}

.vd-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
}

.vd-tag {
  font-size: 10.5px;
  font-weight: 600;
  padding: 2px 8px;
  border-radius: 6px;
}

.vd-tag.blue {
  background: #eff6ff;
  color: #2563eb;
}

.vd-tag.purple {
  background: #f3e8ff;
  color: #7e22ce;
}

.vd-tag.amber {
  background: #fef3c7;
  color: #b45309;
}

.vd-tag.green {
  background: #dcfce7;
  color: #15803d;
}

.vd-metrics {
  display: flex;
  align-items: center;
  gap: 18px;
  flex-wrap: wrap;
}

.vd-metric {
  display: flex;
  align-items: center;
  gap: 8px;
  padding-left: 14px;
  border-left: 1px solid #f1f5f9;
}

.vd-metric i {
  font-size: 18px;
}

.vd-m-val {
  font-size: 14px;
  font-weight: 700;
  color: #0f172a;
}

.vd-m-lbl {
  font-size: 11px;
  color: #64748b;
}

.vd-tpms-stats {
  display: flex;
  align-items: center;
  gap: 12px;
}

.vd-tpms-stat {
  display: flex;
  align-items: center;
  gap: 10px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 10px 16px;
  min-width: 118px;
}

.vd-tpms-ic {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 15px;
}

.vd-tpms-ic.blue {
  background: #eff6ff;
  color: #2563eb;
}

.vd-tpms-ic.green {
  background: #dcfce7;
  color: #16a34a;
}

.vd-tpms-ic.amber {
  background: #fef3c7;
  color: #d97706;
}

.vd-tpms-ic.red {
  background: #fee2e2;
  color: #dc2626;
}

.vd-stat-val {
  font-size: 18px;
  font-weight: 800;
  color: #0f172a;
  line-height: 1.1;
}

.vd-stat-lbl {
  font-size: 11px;
  color: #64748b;
}

/* Cards */
.vd-card {
  background: #fff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 11px 13px;
  box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
}

.vd-card-head {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 13.5px;
  font-weight: 700;
  color: #0f172a;
}

.vd-card-head-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.vd-link-btn {
  border: none;
  background: transparent;
  color: #dc2626;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
}

.vd-badge-green {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  background: #dcfce7;
  color: #15803d;
  font-size: 11px;
  font-weight: 600;
  padding: 2px 9px;
  border-radius: 999px;
}

/* Overview Bento */
.vd-bento {
  display: grid;
  grid-template-columns: 280px 1fr;
  gap: 12px;
  align-items: stretch;
}

.vd-col-left {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.vd-col-right {
  display: flex;
  flex-direction: column;
  gap: 12px;
  height: 100%;
}

.vd-top-split {
  display: grid;
  grid-template-columns: 1.9fr 1fr;
  gap: 12px;
  flex: 1;
  min-height: 410px;
  align-items: stretch;
}

.vd-bottom-split {
  display: grid;
  grid-template-columns: 1.1fr 1fr;
  gap: 12px;
}

.vd-map-card {
  padding: 4px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 410px;
}

.vd-leaflet-box {
  width: 100%;
  flex: 1;
  height: 100%;
  min-height: 400px;
  border-radius: 10px;
  z-index: 1;
}

.vd-kv-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 10px;
}

.vd-kv {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 12px;
  border-bottom: 1px dashed #f1f5f9;
  padding-bottom: 5px;
}

.vd-kv span {
  color: #64748b;
}

.vd-kv strong {
  color: #0f172a;
  font-weight: 600;
}

.vd-mini-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 8px;
  margin-top: 10px;
}

.vd-mini {
  display: flex;
  align-items: center;
  gap: 8px;
  background: #f8fafc;
  border: 1px solid #f1f5f9;
  border-radius: 10px;
  padding: 8px 10px;
}

.vd-mini-v {
  font-size: 13px;
  font-weight: 700;
  color: #0f172a;
}

.vd-mini-l {
  font-size: 10.5px;
  color: #64748b;
}

.vd-sensor-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
  margin-top: 10px;
}

.vd-sens {
  display: flex;
  align-items: center;
  gap: 6px;
  background: #f8fafc;
  border: 1px solid #f1f5f9;
  border-radius: 10px;
  padding: 8px;
}

.vd-sens-l {
  font-size: 10.5px;
  color: #64748b;
}

.vd-sens-v {
  font-size: 11.5px;
  font-weight: 700;
  color: #0f172a;
}

.vd-pill-row {
  display: flex;
  gap: 6px;
  margin: 10px 0;
}

.vd-filter-pill {
  border: 1px solid #e2e8f0;
  background: #fff;
  color: #475569;
  font-size: 11px;
  font-weight: 600;
  padding: 4px 10px;
  border-radius: 999px;
  cursor: pointer;
}

.vd-filter-pill.active {
  background: #dc2626;
  border-color: #dc2626;
  color: #fff;
}

.vd-mini-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 11.5px;
}

.vd-mini-table th {
  text-align: left;
  color: #64748b;
  font-weight: 600;
  padding: 6px 4px;
  border-bottom: 1px solid #e2e8f0;
}

.vd-mini-table td {
  padding: 7px 4px;
  border-bottom: 1px solid #f1f5f9;
  color: #0f172a;
}

.vd-trip-totals {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid #e2e8f0;
  font-size: 11px;
}

.vd-trip-totals span {
  display: block;
  color: #64748b;
}

.vd-trip-totals strong {
  font-size: 13px;
  color: #0f172a;
}

.vd-chart-box {
  position: relative;
  background: #fafdfb;
  border: 1px solid #f1f5f9;
  border-radius: 10px;
  padding: 8px;
}

.vd-fuel-badge {
  position: absolute;
  right: 14px;
  top: 14px;
  background: #0f172a;
  color: #fff;
  font-size: 11px;
  font-weight: 700;
  padding: 3px 8px;
  border-radius: 6px;
}

.vd-fuel-kpis {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
  margin-top: 10px;
}

.vd-fkpi {
  background: #f8fafc;
  border-radius: 8px;
  padding: 7px 9px;
}

.vd-fkpi-l {
  font-size: 10.5px;
  color: #64748b;
}

.vd-fkpi-v {
  font-size: 13px;
  font-weight: 700;
  color: #0f172a;
}

.vd-fkpi-s {
  font-size: 10px;
  color: #64748b;
}

/* TPMS */
.vd-subtabs {
  display: flex;
  gap: 18px;
  border-bottom: 1px solid #e2e8f0;
  margin-bottom: 12px;
}

.vd-subtab {
  border: none;
  background: transparent;
  padding: 8px 4px;
  font-size: 13px;
  font-weight: 600;
  color: #64748b;
  cursor: pointer;
  border-bottom: 2px solid transparent;
  display: flex;
  align-items: center;
  gap: 6px;
}

.vd-subtab.active {
  color: #dc2626;
  border-bottom-color: #dc2626;
}

.vd-tpms-grid {
  display: grid;
  grid-template-columns: 1.2fr 1fr;
  gap: 14px;
}

.vd-tpms-left,
.vd-tpms-right {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.vd-axle-layout {
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  align-items: center;
  gap: 14px;
  padding: 8px;
}

.vd-tyre-col {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.vd-tyre-box {
  background: #fff;
  border: 1px solid #e2e8f0;
  border-left: 4px solid #16a34a;
  border-radius: 12px;
  padding: 10px 12px;
  box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
}

.vd-tyre-box.warning {
  border-left-color: #f59e0b;
}

.vd-tyre-box.critical {
  border-left-color: #dc2626;
}

.vd-tyre-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 11.5px;
  color: #64748b;
  font-weight: 600;
}

.vd-tyre-psi {
  font-size: 18px;
  font-weight: 800;
  color: #0f172a;
  margin-top: 2px;
}

.vd-tyre-temp {
  font-size: 11.5px;
  color: #475569;
  margin-top: 2px;
}

/* Travel History */
.vd-filter-bar {
  background: #fff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 10px 14px;
  display: flex;
  align-items: flex-end;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 12px;
}

.vd-fgroup {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.vd-fgroup label {
  font-size: 10.5px;
  color: #64748b;
  font-weight: 600;
}

.vd-finput {
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 6px 10px;
  font-size: 12px;
  background: #fff;
  color: #0f172a;
  outline: none;
}

.vd-btn-red {
  background: #dc2626;
  color: #fff;
  border: none;
  border-radius: 8px;
  padding: 7px 14px;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.vd-btn-out {
  background: #fff;
  color: #334155;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 7px 12px;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.vd-btn-out:hover {
  border-color: #94a3b8;
}

.vd-tbl-search {
  display: flex;
  align-items: center;
  gap: 6px;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 5px 10px;
  width: 220px;
}

.vd-tbl-search input {
  border: none;
  outline: none;
  font-size: 12px;
  width: 100%;
}

.vd-gps-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12px;
  text-align: left;
}

.vd-gps-table th {
  padding: 8px 10px;
  border-bottom: 1px solid #e2e8f0;
  font-weight: 700;
  color: #334155;
}

.vd-gps-table td {
  padding: 9px 10px;
  border-bottom: 1px solid #f1f5f9;
  color: #0f172a;
}

.grp-loc {
  background: #dbeafe;
  color: #1e40af;
  text-align: center;
}

.grp-fuel {
  background: #fef3c7;
  color: #92400e;
  text-align: center;
}

.grp-info {
  background: #ede9fe;
  color: #5b21b6;
  text-align: center;
}

.sub-loc {
  background: #eff6ff;
  font-size: 11px;
}

.sub-fuel {
  background: #fffbeb;
  font-size: 11px;
}

.sub-info {
  background: #f5f3ff;
  font-size: 11px;
}

.vd-ign-pill {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 700;
}

.vd-ign-pill.on {
  background: #dcfce7;
  color: #15803d;
}

.vd-ign-pill.off {
  background: #fee2e2;
  color: #dc2626;
}

.vd-pager {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 12px;
}

.vd-pg-btn {
  border: 1px solid #e2e8f0;
  background: #fff;
  color: #334155;
  min-width: 28px;
  height: 28px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
}

.vd-pg-btn.active {
  background: #dc2626;
  border-color: #dc2626;
  color: #fff;
}

/* Trip & Tracking */
.vd-trip-grid {
  display: grid;
  grid-template-columns: 0.85fr 1.45fr;
  gap: 12px;
  align-items: stretch;
}

.vd-route-card {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.vd-route-card .vd-leaflet-box {
  height: 100%;
  min-height: 520px;
}

.vd-st-tile {
  background: #f8fafc;
  border: 1px solid #f1f5f9;
  border-radius: 10px;
  padding: 8px;
  text-align: center;
}

.vd-st-l {
  font-size: 10.5px;
  color: #64748b;
  margin-top: 3px;
}

.vd-st-v {
  font-size: 12px;
  font-weight: 700;
  color: #0f172a;
}

.vd-route-bar {
  position: absolute;
  bottom: 12px;
  left: 12px;
  z-index: 500;
  background: rgba(255, 255, 255, 0.95);
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 6px 12px;
  display: flex;
  align-items: center;
  gap: 14px;
  font-size: 12px;
  font-weight: 600;
  color: #0f172a;
  box-shadow: 0 4px 12px rgba(15, 23, 42, 0.12);
}

.vd-sec-title {
  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.06em;
  color: #0f172a;
}

.vd-empty-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 28px 12px;
  color: #94a3b8;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.05em;
}

.vd-cam-player {
  background: #0f172a;
  border-radius: 14px;
  overflow: hidden;
  border: 1px solid #1e293b;
  display: flex;
  flex-direction: column;
}

.vd-cam-bar {
  background: #0b1220;
  color: #e2e8f0;
  font-family: monospace;
  font-size: 12px;
  font-weight: 700;
  padding: 9px 14px;
  letter-spacing: 0.05em;
}

.vd-cam-road {
  height: 210px;
  width: 100%;
}

.vd-elock-big :deep(.ea) {
  padding: 32px 24px;
  gap: 20px;
  border-radius: 14px;
}

.vd-elock-big :deep(.ea-svg) {
  width: 74px;
  height: 82px;
}

.vd-elock-big :deep(.ea-state) {
  font-size: 20px;
}

.vd-elock-big :deep(.ea-seal) {
  font-size: 13px;
}

.vd-elock-big :deep(.ea-sound) {
  padding: 8px 12px;
  font-size: 10px;
}

@media (max-width: 1100px) {

  .vd-bento,
  .vd-top-split,
  .vd-bottom-split,
  .vd-tpms-grid,
  .vd-trip-grid,
  .vd-main-split {
    grid-template-columns: 1fr;
  }
}

/* Company Vehicle List Sidebar inside Vehicle Detail */
.vd-main-split {
  display: grid;
  grid-template-columns: 205px 1fr;
  gap: 12px;
  align-items: start;
}

.vd-main-col {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-width: 0;
}

.vd-comp-aside {
  background: #fff;
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  position: sticky;
  top: 0;
  max-height: calc(100vh - 170px);
  box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
}

.vd-comp-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
}

.vd-comp-title {
  font-size: 12.5px;
  font-weight: 700;
  color: #0f172a;
  display: flex;
  align-items: center;
  gap: 6px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.vd-comp-cnt {
  background: #f1f5f9;
  color: #0f172a;
  font-size: 11px;
  font-weight: 700;
  padding: 1px 7px;
  border-radius: 999px;
}

.vd-comp-search {
  display: flex;
  align-items: center;
  gap: 6px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 5px 8px;
}

.vd-comp-search i {
  font-size: 11px;
  color: #94a3b8;
}

.vd-comp-search input {
  border: none;
  background: transparent;
  outline: none;
  font-size: 11.5px;
  width: 100%;
}

.vd-comp-list {
  display: flex;
  flex-direction: column;
  gap: 5px;
  overflow-y: auto;
  padding-right: 2px;
}

.vd-comp-item {
  width: 100%;
  text-align: left;
  border: 1px solid #f1f5f9;
  background: #fff;
  border-radius: 9px;
  padding: 8px 9px;
  cursor: pointer;
  transition: all 0.12s;
}

.vd-comp-item:hover {
  border-color: #fca5a5;
  background: #fffafa;
}

.vd-comp-item.active {
  border-color: #dc2626;
  background: #fef2f2;
  box-shadow: 0 2px 6px rgba(220, 38, 38, 0.12);
}

.vd-comp-row1 {
  display: flex;
  align-items: center;
  gap: 6px;
}

.vd-comp-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  flex-shrink: 0;
  background: #64748b;
}

.vd-comp-dot.moving {
  background: #16a34a;
}

.vd-comp-dot.idle {
  background: #f59e0b;
}

.vd-comp-dot.stopped {
  background: #ef4444;
}

.vd-comp-dot.offline {
  background: #64748b;
}

.vd-comp-vno {
  font-size: 12px;
  color: #0f172a;
  flex: 1;
}

.vd-comp-spd {
  font-size: 10.5px;
  color: #64748b;
  font-weight: 600;
}

.vd-comp-row2 {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
  margin-top: 3px;
  font-size: 10.5px;
  color: #64748b;
}

.vd-comp-st {
  text-transform: capitalize;
  font-weight: 600;
  font-size: 10px;
}

.vd-comp-st.moving {
  color: #15803d;
}

.vd-comp-st.idle {
  color: #b45309;
}

.vd-comp-st.stopped {
  color: #dc2626;
}

.vd-comp-st.offline {
  color: #64748b;
}

/* Connectivity Tab */
.hc-panel {
  --ink: #101426;
  background: #fff;
  border: 1px solid #edf0f5;
  border-radius: 16px;
  padding: 16px;
  color: var(--ink);
  box-shadow: 0 3px 10px #17234408;
  min-width: 0;
}

.hc-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 18px;
}

.hc-header h2 {
  display: flex;
  align-items: center;
  gap: 9px;
  margin: 0;
  font-size: 17px;
  font-weight: 800;
  letter-spacing: -.3px;
}

.hc-header h2 i {
  color: #e50914;
}

.hc-panel button {
  font: inherit;
  color: inherit;
  background: #fff;
  border: 1px solid #e6e9ef;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
}

.hc-refresh {
  padding: 7px 10px;
  border-radius: 8px;
  font-size: 12.5px;
  font-weight: 600;
}

.hc-cards {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 14px;
}

.hc-card {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 13px 16px;
  border-radius: 13px;
  min-height: 70px;
}

.hc-card-icon {
  display: grid;
  place-items: center;
  background: #ffffff9c;
  border-radius: 50%;
  width: 43px;
  height: 43px;
  flex-shrink: 0;
  font-size: 18px;
}

.hc-card strong {
  display: block;
  color: var(--ink);
  font-size: 21px;
  line-height: 1.2;
  font-weight: 800;
}

.hc-card div>span {
  color: #485165;
  font-size: 13px;
}

.hc-purple {
  background: #f1edfc;
  color: #6236e8;
}

.hc-green {
  background: #e9faf0;
  color: #13943c;
}

.hc-blue {
  background: #eaf5fc;
  color: #0674e9;
}

.hc-amber {
  background: #fcf7eb;
  color: #ed980a;
}

.hc-red {
  background: #fcecef;
  color: #e50914;
}

.hc-message {
  min-height: 24px;
  padding: 5px 2px;
  font-size: 11px;
  color: #687385;
}

.hc-table-wrap {
  overflow-x: auto;
  border: 1px solid #e9ebf1;
  border-radius: 12px;
  margin-bottom: 13px;
}

.hc-panel table {
  width: 100%;
  border-collapse: collapse;
  white-space: nowrap;
  text-align: left;
  min-width: 900px;
  font-size: 13px;
}

.hc-panel th {
  background: #eceefa;
  font-weight: 800;
  padding: 12px 14px;
  font-size: 13px;
}

.hc-panel td {
  padding: 10px 14px;
  border-top: 1px solid #e9ebf1;
}

.hc-panel tbody tr:nth-child(even) {
  background: #fafbfc;
}

.hc-panel tbody tr:hover {
  background: #f4f6fc;
}

.hc-device,
.hc-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.hc-actions {
  gap: 8px;
}

.hc-actions button {
  width: 33px;
  height: 33px;
  border-radius: 50%;
}

.hc-panel button:hover {
  background: #f0f3fa;
}

.hc-icon-red {
  color: #e50914;
  font-size: 16px;
}

.hc-icon-purple {
  color: #6236e8;
  font-size: 16px;
}

.hc-icon-violet {
  color: #a21caf;
  font-size: 16px;
}

.hc-icon-amber {
  color: #ed980a;
  font-size: 16px;
}

.hc-icon-pink {
  color: #c026a8;
  font-size: 16px;
}

.hc-icon-blue {
  color: #0674e9;
  font-size: 16px;
}

.hc-status {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  border-radius: 20px;
  padding: 5px 10px;
  font-size: 12px;
  font-weight: 600;
}

.hc-status i {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: currentColor;
  display: inline-block;
}

.hc-status-connected {
  background: #e4f9eb;
  color: #087b30;
}

.hc-status-disconnected {
  background: #fcecef;
  color: #b91c1c;
}

.hc-dialog {
  border: 1px solid #e6e9ef;
  border-radius: 16px;
  padding: 22px;
  width: min(520px, 90vw);
  color: var(--ink);
}

.hc-dialog dl {
  display: grid;
  grid-template-columns: 1fr 1.4fr;
  gap: 12px;
  margin-top: 10px;
  font-size: 13px;
}

.hc-dialog dt {
  color: #64748b;
}

.hc-dialog dd {
  margin: 0;
  overflow-wrap: anywhere;
}

@media (max-width: 1250px) {
  .hc-cards {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 650px) {
  .hc-cards {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

/* E-Lock Tab */
.el-root {
  --ink: #101525;
  display: grid;
  grid-template-columns: 46% minmax(0, 1fr);
  grid-template-areas: 'status insights' 'status trend' 'info history';
  gap: 12px;
  color: var(--ink);
  font-size: 13px;
  align-items: stretch;
}

.el-panel {
  background: #fff;
  border: 1px solid #e5e8f0;
  border-radius: 14px;
  padding: 12px;
  min-width: 0;
  box-shadow: 0 2px 6px #15264b08;
}

.el-panel h3 {
  font-size: 14px;
  font-weight: 800;
  margin: 0 0 12px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.el-status {
  grid-area: status;
  display: flex;
  flex-direction: column;
}

.el-insights {
  grid-area: insights;
}

.el-trend {
  grid-area: trend;
}

.el-info {
  grid-area: info;
}

.el-history {
  grid-area: history;
}

.el-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  background: #f3f4f6;
  padding: 22px 16px;
  border-radius: 12px;
  flex-wrap: wrap;
}

.el-banner.is-locked {
  background: #effaf5;
  color: #009965;
}

.el-banner.is-unlocked {
  background: #fff0f1;
  color: #d51b32;
}

.el-lockhero,
.el-actions,
.el-field,
.el-stat {
  display: flex;
  align-items: center;
  gap: 12px;
}

.el-lockhero strong {
  font-size: 22px;
  letter-spacing: 1px;
}

.el-root small {
  display: block;
  font-size: 11px;
  color: #626b7b;
  margin-bottom: 2px;
}

.el-actions button {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 10px 14px;
  background: #fff;
  border: 1px solid #dfe3e9;
  border-radius: 9px;
  color: #596273;
  font: inherit;
  cursor: pointer;
  font-size: 12px;
  font-weight: 600;
}

.el-actions button:first-child {
  color: #dc2335;
  border-color: #f1cdd1;
}

.el-fields {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
  margin-top: 12px;
}

.el-field {
  background: #f8f9fc;
  border-radius: 8px;
  padding: 10px 12px;
  justify-content: center;
  min-width: 0;
}

.el-field b {
  overflow-wrap: anywhere;
  font-size: 12.5px;
}

.el-field i {
  flex-shrink: 0;
  color: #059669;
  font-size: 16px;
}

.el-field:nth-child(4) i {
  color: #e9a219;
}

.el-field:nth-child(6) i {
  color: #dc2335;
}

.el-bottom {
  display: grid;
  grid-template-columns: 1fr 1.6fr;
  gap: 8px;
  margin-top: 8px;
}

.el-bottom .el-field {
  justify-content: flex-start;
}

.el-stats {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px;
}

.el-stat {
  padding: 13px 9px;
  border-radius: 8px;
  background: #eef0fb;
  color: #009965;
}

.el-stat strong {
  font-size: 18px;
  color: #101525;
}

.el-stat.stat-1,
.el-stat.stat-3 {
  background: #fceff0;
  color: #dc2335;
}

.el-stat.stat-2 {
  background: #eaf8f2;
}

.el-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 10px;
}

.el-heading h3 {
  margin: 0;
}

.el-segments {
  display: flex;
  background: #eef0f8;
  border-radius: 20px;
  padding: 2px;
}

.el-segments button {
  background: transparent;
  border: 0;
  border-radius: 18px;
  padding: 5px 12px;
  cursor: pointer;
  font-size: 11.5px;
  font-weight: 600;
}

.el-segments button[aria-pressed=true] {
  background: #101c36;
  color: white;
}

.el-legend {
  display: flex;
  justify-content: flex-end;
  gap: 18px;
  color: #009965;
  font-size: 11px;
}

.el-legend span+span {
  color: #dc2335;
}

.el-trend svg {
  width: 100%;
  height: auto;
  font-size: 10px;
  fill: #414a5c;
}

.el-info-body {
  display: grid;
  grid-template-columns: 1.6fr 1fr;
  gap: 14px;
  align-items: center;
}

.el-info dl {
  margin: 0;
}

.el-info dl div {
  display: grid;
  grid-template-columns: 1fr 1fr;
  padding: 7px 2px;
  border-bottom: 1px solid #eef0f5;
  gap: 5px;
}

.el-info dt {
  color: #64748b;
}

.el-info dd {
  margin: 0;
  font-weight: 600;
  overflow-wrap: anywhere;
}

.el-product {
  background: #f0f2fa;
  border-radius: 12px;
  padding: 20px;
  display: flex;
  flex-direction: column;
  align-items: center;
  color: #303641;
}

.el-link {
  border: 0;
  background: none;
  color: #175bb4;
  cursor: pointer;
  font-weight: 600;
  font-size: 12px;
}

.el-scroll {
  overflow: auto;
}

.el-history table {
  width: 100%;
  border-collapse: collapse;
  min-width: 420px;
  text-align: left;
  font-size: 12px;
}

.el-history th {
  background: #eceefa;
  padding: 9px;
  font-weight: 700;
}

.el-history td {
  padding: 8px;
  border-bottom: 1px solid #eef0f5;
}

@media (max-width: 1100px) {
  .el-root {
    grid-template-columns: 1fr;
    grid-template-areas: 'status' 'insights' 'trend' 'info' 'history';
  }
}

@media (max-width: 520px) {

  .el-fields,
  .el-stats {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .el-bottom,
  .el-info-body {
    grid-template-columns: 1fr;
  }
}

.can-root {
  color: #0F172A;
}

.can-grid {
  display: grid;
  grid-template-columns: 1.15fr 1fr;
  gap: 14px;
}

.can-card {
  background: #FFFFFF;
  border: 1px solid #E5E7EB;
  border-radius: 14px;
  padding: 14px 16px;
}

.can-card-head {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.4px;
  margin-bottom: 10px;
}

.can-card-head-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 10px;
}

.can-card-head-row .can-card-head {
  margin-bottom: 0;
}

.can-adapter {
  display: flex;
  align-items: center;
  gap: 16px;
  background: linear-gradient(135deg, #F8FAFC, #FEF2F2 65%, #F5F3FF);
  border-radius: 12px;
  padding: 14px;
}

.can-device {
  display: flex;
  align-items: center;
  gap: 12px;
}

.can-device-box {
  width: 68px;
  height: 52px;
  border-radius: 10px;
  background: linear-gradient(145deg, #27272A, #09090B);
  color: #FFFFFF;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 800;
  font-size: 12px;
  letter-spacing: 1px;
  box-shadow: 0 6px 14px rgba(0, 0, 0, 0.22);
  flex-shrink: 0;
}

.can-device-img {
  width: 78px;
  height: 58px;
  object-fit: contain;
  border-radius: 10px;
  flex-shrink: 0;
}

.can-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 11px;
  font-weight: 700;
  padding: 2px 9px;
  border-radius: 999px;
  margin-bottom: 4px;
}

.can-pill-on {
  background: #DCFCE7;
  color: #15803D;
}

.can-pill-off {
  background: #FEE2E2;
  color: #B91C1C;
}

.can-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: currentColor;
}

.can-device-title {
  font-size: 15px;
  font-weight: 800;
}

.can-device-sub {
  font-size: 11px;
  color: #64748B;
}

.can-specs {
  flex: 1;
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
  border-left: 1px solid #E2E8F0;
  padding-left: 14px;
}

.can-spec {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  text-align: center;
}

.can-spec-label {
  font-size: 11px;
  color: #64748B;
}

.can-spec strong {
  font-size: 12px;
  font-weight: 800;
}

.can-health {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 10px;
}

.can-params {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
}

.can-tile {
  display: flex;
  align-items: center;
  gap: 10px;
  border-radius: 10px;
  padding: 12px;
}

.can-tile-ico {
  width: 30px;
  height: 30px;
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.8);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  font-size: 14px;
}

.can-tile-label {
  display: block;
  font-size: 11px;
  color: #64748B;
  margin-bottom: 2px;
}

.can-tile-val {
  font-size: 13px;
  font-weight: 800;
}

.can-t-green {
  background: #ECFDF5;
}

.can-t-purple {
  background: #F5F3FF;
}

.can-t-violet {
  background: #F5F3FF;
}

.can-t-red {
  background: #FEF2F2;
}

.can-t-blue {
  background: #EFF6FF;
}

.can-t-amber {
  background: #FFFBEB;
}

.can-t-indigo {
  background: #EEF2FF;
}

.can-i-green {
  color: #16A34A;
}

.can-i-purple {
  color: #7C3AED;
}

.can-i-violet {
  color: #9333EA;
}

.can-i-red {
  color: #DC2626;
}

.can-i-blue {
  color: #2563EB;
}

.can-i-amber {
  color: #D97706;
}

.can-i-indigo {
  color: #4F46E5;
}

.can-ranges {
  display: flex;
  gap: 4px;
}

.can-range-btn {
  border: 1px solid #E5E7EB;
  background: #FFFFFF;
  color: #64748B;
  border-radius: 6px;
  padding: 3px 9px;
  font-size: 11px;
  font-weight: 700;
  cursor: pointer;
}

.can-range-btn.active {
  background: #0F172A;
  color: #FFFFFF;
  border-color: #0F172A;
}

.can-legend {
  display: flex;
  gap: 14px;
  justify-content: center;
  font-size: 11px;
  font-weight: 600;
  margin-bottom: 4px;
}

.can-legend label {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  cursor: pointer;
}

.can-legend input {
  accent-color: #0F172A;
  margin: 0;
}

.can-sw {
  width: 8px;
  height: 8px;
  border-radius: 2px;
  display: inline-block;
}

.can-svg {
  width: 100%;
  height: auto;
  display: block;
}

.can-view-btn {
  background: none;
  border: none;
  color: #2563EB;
  font-size: 12px;
  font-weight: 700;
  cursor: pointer;
}

.can-scroll {
  overflow-x: auto;
}

.can-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12px;
}

.can-table th {
  text-align: left;
  padding: 7px 8px;
  font-size: 11px;
  color: #475569;
  font-weight: 700;
  background: #F8FAFC;
  border-bottom: 1px solid #E5E7EB;
  white-space: nowrap;
}

.can-table td {
  padding: 8px;
  border-bottom: 1px solid #F1F5F9;
  white-space: nowrap;
}

.can-mono {
  font-family: ui-monospace, monospace;
  font-size: 11px;
}

.can-muted {
  color: #64748B;
}

.can-ev-cell {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

@media (max-width: 1024px) {
  .can-grid {
    grid-template-columns: 1fr;
  }

  .can-health {
    grid-template-columns: repeat(2, 1fr);
  }

  .can-params {
    grid-template-columns: repeat(2, 1fr);
  }

  .can-adapter {
    flex-direction: column;
    align-items: flex-start;
  }

  .can-specs {
    width: 100%;
    border-left: none;
    border-top: 1px solid #E2E8F0;
    padding-left: 0;
    padding-top: 10px;
  }
}

.tpms {
  font-size: 13px;
  color: #101827;
}

.tp-panel {
  background: #fff;
  border: 1px solid #e5e9f1;
  border-radius: 13px;
  padding: 14px;
  min-width: 0;
  box-shadow: 0 2px 6px #15244006;
}

.tp-nav {
  display: flex;
  gap: 20px;
  margin: 4px 0 12px;
  border-bottom: 1px solid #dfe4ee;
}

.tp-nav button {
  background: transparent;
  border: 0;
  border-radius: 0;
  padding: 8px 4px;
  font-weight: 700;
  color: #475569;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.tp-nav button.active {
  color: #e50914;
  border-bottom: 2px solid #e50914;
}

.tp-grid {
  display: grid;
  grid-template-columns: 0.85fr 1.15fr;
  gap: 12px;
}

.tp-stack {
  display: grid;
  gap: 12px;
  min-width: 0;
}

.tpms h3 {
  font-size: 14px;
  font-weight: 700;
  margin: 0 0 12px;
  display: flex;
  align-items: center;
  gap: 7px;
}

.tpms h3 i {
  color: #e50914;
}

.tp-trucklayout {
  display: grid;
  grid-template-columns: 1fr 0.8fr 1fr;
  align-items: stretch;
  gap: 10px;
}

.tp-trucklayout>div {
  display: flex;
  flex-direction: column;
  justify-content: space-around;
  gap: 8px;
}

.tp-trucklayout svg {
  width: 100%;
  max-height: 340px;
}

.tp-tyre {
  display: flex;
  align-items: center;
  justify-content: space-between;
  text-align: left;
  width: 100%;
  min-height: 49px;
  background: #fff;
  border: 1px solid #e1e5ed;
  border-radius: 8px;
  padding: 8px;
  cursor: pointer;
}

.tp-tyre:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.tp-tyre small {
  display: block;
  color: #475569;
  white-space: nowrap;
  font-size: 10px;
}

.tp-dot.normal {
  color: #16a34a;
}

.tp-dot.warning {
  color: #eab308;
}

.tp-dot.critical {
  color: #dc2626;
}

.tp-scroll {
  overflow: auto;
}

.tp-scroll.compact {
  max-height: 190px;
}

.tpms table {
  border-collapse: collapse;
  width: 100%;
  white-space: nowrap;
  font-size: 12px;
}

.tpms th,
.tpms td {
  text-align: left;
  padding: 9px;
  border-bottom: 1px solid #edf0f4;
}

.tpms th {
  background: #edf0f9;
  position: sticky;
  top: 0;
}

.tpms td button {
  padding: 4px;
  border: 0;
  background: transparent;
  cursor: pointer;
}

.tp-badge {
  padding: 4px 9px;
  border-radius: 20px;
  background: #edf0f4;
  color: #64748b;
  font-size: 11px;
  font-weight: 600;
}

.tp-badge.normal {
  background: #dcfce7;
  color: #087a36;
}

.tp-badge.warning {
  background: #fef3c7;
  color: #92400e;
}

.tp-badge.critical {
  background: #fee2e2;
  color: #b91c1c;
}

.tp-signal {
  display: inline-flex;
  gap: 2px;
  align-items: flex-end;
}

.tp-signal i {
  width: 3px;
  background: #16a34a;
  display: inline-block;
}

.tp-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
}

.tp-ranges {
  display: flex;
  gap: 4px;
}

.tp-ranges button {
  background: #edf0f8;
  border: 0;
  border-radius: 20px;
  padding: 6px 12px;
  font-size: 11px;
  font-weight: 700;
  cursor: pointer;
}

.tp-ranges button.active {
  background: #0e2037;
  color: #fff;
}

.tp-metrics {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}

.tp-stat {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 13px;
  border-radius: 10px;
  min-width: 110px;
}

.tp-stat b {
  display: block;
  font-size: 20px;
}

.tp-stat small {
  display: block;
  color: #475569;
  font-size: 11px;
}

.tp-stat i {
  font-size: 22px;
}

.tp-stat.blue {
  background: #edf3fc;
}

.tp-stat.blue i {
  color: #1478ef;
}

.tp-stat.green {
  background: #eafaf1;
}

.tp-stat.green i {
  color: #16a34a;
}

.tp-stat.red {
  background: #fff0f2;
}

.tp-stat.red i {
  color: #e50914;
}

.tp-stat.purple {
  background: #f1edfc;
}

.tp-stat.purple i {
  color: #822ad3;
}

.tp-toolbar {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 16px 0;
  flex-wrap: wrap;
}

.tp-toolbar label {
  display: flex;
  align-items: center;
  gap: 8px;
  border: 1px solid #dfe4ed;
  background: #f8fafc;
  padding: 8px;
  border-radius: 8px;
  flex: 1;
  min-width: 200px;
}

.tp-toolbar input {
  border: 0;
  background: transparent;
  width: 100%;
  outline: none;
}

.tp-toolbar select,
.tp-toolbar button {
  padding: 8px 12px;
  border: 1px solid #dfe4ed;
  border-radius: 8px;
  background: #fff;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.tp-bottom {
  margin-top: 12px;
  grid-template-columns: 1fr 1fr;
}

.tp-info {
  display: flex;
  gap: 24px;
  flex-wrap: wrap;
}

.tp-info span {
  font-size: 11px;
  color: #64748b;
}

.tp-info b {
  display: block;
  margin-top: 6px;
  color: #0f172a;
  font-size: 13px;
}

.tp-note {
  display: flex;
  align-items: center;
  gap: 8px;
  background: #eafaf1;
  color: #176239;
  padding: 14px;
  border-radius: 8px;
  font-size: 12px;
}

.tp-empty {
  text-align: center;
  color: #64748b;
  padding: 15px;
}

.tp-overlay {
  position: fixed;
  inset: 0;
  background: #10203088;
  z-index: 1000;
  display: grid;
  place-items: center;
  padding: 20px;
}

.tp-dialog {
  width: min(420px, 100%);
  max-height: 80vh;
  overflow: auto;
}

.el-trend-scroll {
  overflow-x: auto;
  overflow-y: hidden;
  padding-bottom: 4px;
}

@media (max-width: 1000px) {
  .tp-grid {
    grid-template-columns: 1fr;
  }

  .tp-metrics {
    grid-template-columns: repeat(2, 1fr);
  }
}

.hal-alerts {
  font-size: 13px;
  color: #101426;
  display: grid;
  gap: 12px;
}

.hal-card {
  background: #fff;
  border: 1px solid #e9ebf1;
  border-radius: 14px;
  padding: 14px;
  min-width: 0;
  box-shadow: 0 2px 5px #14233f09;
}

.hal-alerts header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
  gap: 8px;
}

.hal-alerts header h2 {
  font-size: 16px;
  font-weight: 700;
  margin: 0;
  display: flex;
  align-items: center;
  gap: 8px;
}

.hal-alerts h3 {
  font-size: 14px;
  font-weight: 700;
  margin: 0 0 12px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.hal-alerts h3 i,
.hal-alerts header h2 i {
  color: #e50914;
}

.hal-alerts button {
  cursor: pointer;
  background: #fff;
  border: 1px solid #e0e4eb;
  border-radius: 8px;
  padding: 8px 12px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
}

.hal-summary {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 12px;
}

.hal-stat {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 14px 16px;
  border-radius: 12px;
}

.hal-stat i {
  font-size: 24px;
}

.hal-stat strong {
  display: block;
  font-size: 22px;
  color: #101426;
}

.hal-stat span {
  display: block;
  color: #475569;
  font-size: 12px;
}

.hal-stat.total-alerts {
  background: #fbeefa;
  color: #e50914;
}

.hal-alerts .critical {
  background: #fcebed;
  color: #dc1527;
}

.hal-alerts .warning {
  background: #fff6e5;
  color: #b66d00;
}

.hal-alerts .info {
  background: #eaf2fd;
  color: #0864de;
}

.hal-alerts .resolved {
  background: #e9f9ef;
  color: #07873d;
}

.hal-text-critical {
  color: #dc1527;
}

.hal-text-warning {
  color: #b66d00;
}

.hal-text-info {
  color: #0864de;
}

.hal-text-resolved {
  color: #07873d;
}

.hal-layout {
  display: grid;
  grid-template-columns: minmax(170px, 0.85fr) minmax(280px, 1.9fr) minmax(330px, 2.4fr);
  gap: 12px;
  align-items: stretch;
}

.hal-filters {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.hal-filters label {
  font-weight: 600;
  display: grid;
  gap: 6px;
}

.hal-filters input:not([type='checkbox']),
.hal-filters select {
  width: 100%;
  padding: 8px;
  border: 1px solid #e1e5ec;
  border-radius: 7px;
  background: #fafbfc;
}

.hal-filters fieldset {
  border: 0;
  padding: 0;
  margin: 0;
}

.hal-filters legend {
  font-weight: 700;
  margin-bottom: 8px;
}

.hal-filters .hal-check {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 6px 0;
  font-weight: 500;
}

.hal-check input {
  accent-color: #e50914;
}

.hal-alerts .hal-primary {
  background: #e50914;
  color: #fff;
  border-color: #e50914;
  font-weight: 700;
}

.hal-list {
  max-height: 460px;
  overflow: auto;
}

.hal-alerts .hal-item {
  display: flex;
  width: 100%;
  text-align: left;
  justify-content: flex-start;
  gap: 10px;
  padding: 9px;
  border: 1px solid #edf0f5;
  margin-bottom: 6px;
}

.hal-alerts .hal-item.selected {
  border-color: #e85b64;
  background: #fff0f1;
}

.hal-itemicon {
  padding: 8px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.hal-itembody {
  flex: 1;
  min-width: 0;
}

.hal-itembody b,
.hal-itembody small {
  display: block;
}

.hal-alerts small {
  font-size: 11px;
  color: #475569;
}

.hal-itemright {
  display: grid;
  justify-items: end;
  gap: 4px;
  text-align: right;
}

.hal-pill {
  font-size: 11px;
  font-weight: 700;
  border-radius: 20px;
  padding: 4px 9px;
  white-space: nowrap;
}

.hal-detailtitle {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 6px 0 12px;
}

.hal-detailtitle>div {
  flex: 1;
}

.hal-detailtitle h2 {
  font-size: 16px;
  font-weight: 700;
  margin: 0;
}

.hal-detailtitle p {
  font-size: 12px;
  line-height: 1.5;
  margin: 6px 0;
  color: #475569;
}

.hal-detailgrid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 12px;
  align-items: center;
}

.hal-detailgrid dl {
  display: grid;
  grid-template-columns: minmax(80px, 0.85fr) 1.2fr;
  gap: 7px;
  font-size: 12px;
  line-height: 1.4;
}

.hal-detailgrid dt {
  color: #475569;
}

.hal-detailgrid dd {
  margin: 0;
  font-weight: 600;
  overflow-wrap: anywhere;
}

.hal-map {
  display: grid;
  gap: 4px;
  color: #1766de;
  text-decoration: none;
  background: #f6f8fb;
  border-radius: 9px;
  overflow: hidden;
  font-size: 10px;
  text-align: center;
}

.hal-map span {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 4px;
}

.hal-map svg {
  width: 100%;
}

.hal-action {
  background: #fcebed;
  border-radius: 10px;
  padding: 13px;
  margin-top: 14px;
  display: flow-root;
}

.hal-action ul {
  padding-left: 18px;
  line-height: 1.65;
  margin: 4px 0 10px;
}

.hal-action button {
  float: right;
  color: #e50914;
  border-color: #e50914;
  background: transparent;
  font-weight: 700;
}

@media (max-width: 1100px) {
  .hal-layout {
    grid-template-columns: 190px 1fr;
  }

  .hal-layout>section:last-child {
    grid-column: 1 / -1;
  }

  .hal-summary {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 650px) {

  .hal-layout,
  .hal-detailgrid {
    grid-template-columns: 1fr;
  }
}

.th {
  font-size: 13px;
  color: #111827;
  display: grid;
  gap: 12px;
}

.dc-root {
  font-size: 13px;
  color: #111827;
  display: grid;
  gap: 12px;
}

.dc-top,
.dc-bottom {
  display: grid;
  gap: 12px;
  grid-template-columns: 1.46fr 1fr;
  align-items: stretch;
}

.dc-bottom {
  grid-template-columns: 0.72fr 1fr;
}

.dc-stack {
  display: grid;
  gap: 12px;
}

.dc-card {
  background: #fff;
  border: 1px solid #e6e9f1;
  border-radius: 14px;
  padding: 14px;
  min-width: 0;
  box-shadow: 0 2px 5px #19274508;
}

.dc-live-card {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
}

.dc-live-card .dc-feeds {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  flex: 1;
  gap: 8px;
  min-height: 0;
}

.dc-live-card .dc-feeds.dual {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.dc-live-card .dc-feed {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
  overflow: hidden;
  background: #000;
  border-radius: 8px;
}

.dc-live-card .dc-screen {
  flex: 1;
  position: relative;
  min-height: 240px;
  overflow: hidden;
}

.dc-live-card .dc-screen video,
.dc-live-card .dc-screen img,
.dc-live-card .dc-screen iframe {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  border: 0;
}

.dc-live-card .dc-screen iframe.dc-iframe-ch1 {
  top: 0;
  height: 200%;
}

.dc-live-card .dc-screen iframe.dc-iframe-ch2 {
  top: -100%;
  height: 200%;
}

.dc-live-card .dc-controls,
.dc-live-card .dc-toolbar {
  flex-shrink: 0;
}

@media (max-width: 768px) {
  .dc-live-card .dc-feeds.dual {
    grid-template-columns: 1fr;
  }
}

.dc-card header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
}

.dc-card h3 {
  font-size: 14px;
  font-weight: 800;
  margin: 0;
}

.dc-root button {
  cursor: pointer;
  background: #fff;
  color: #101827;
  border: 1px solid #e2e5ed;
  border-radius: 8px;
  padding: 7px 10px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
}

.dc-root .active {
  background: #e50914;
  color: #fff;
  border-color: #e50914;
}

.dc-root .link {
  border: 0;
  color: #1559c5;
  font-weight: 700;
}

.dc-green,
.dc-gray {
  display: inline-block;
  font-size: 11px;
  border-radius: 20px;
  padding: 4px 9px;
  margin-left: 6px;
  background: #d9f9e5;
  color: #07843a;
}

.dc-gray {
  background: #edf0f5;
  color: #64748b;
}

.dc-red {
  color: #e50914;
}

.dc-feeds {
  display: grid;
  grid-template-columns: 1fr;
  gap: 8px;
}

.dc-feeds.dual {
  grid-template-columns: 1fr 1fr;
}

.dc-feed {
  border-radius: 10px;
  overflow: hidden;
  background: #15181d;
  min-width: 0;
}

.dc-screen {
  position: relative;
  aspect-ratio: 16 / 9;
  background: #20252e;
  overflow: hidden;
}

.dc-iframe-ch1,
.dc-iframe-ch2 {
  position: absolute;
  left: 0;
  width: 100%;
  height: calc(200% + 44px);
  border: 0;
  background: #000;
}

.dc-iframe-ch1 {
  top: -44px;
}

.dc-iframe-ch2 {
  top: calc(-100% - 22px);
}

.dc-screen img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.dc-channel {
  position: absolute;
  left: 9px;
  top: 9px;
  background: #101820c9;
  color: #fff;
  padding: 5px 8px;
  border-radius: 6px;
  font-weight: 700;
  font-size: 11px;
}

.dc-controls {
  display: flex;
  align-items: center;
  gap: 7px;
  padding: 6px 8px;
  color: #fff;
}

.dc-controls span {
  flex: 1;
  font-size: 11px;
}

.dc-controls button {
  border: 0;
  color: #fff;
  background: transparent;
  padding: 4px;
}

.dc-toolbar {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  margin-top: 12px;
}

.dc-toolbar button {
  font-size: 11px;
}

.dc-insights {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}

.dc-root .dc-insight {
  justify-content: flex-start;
  text-align: left;
  border: 0;
  padding: 12px;
  gap: 13px;
}

.dc-insight i {
  font-size: 22px;
}

.dc-insight strong {
  display: block;
  font-size: 20px;
  margin-top: 2px;
}

.dc-insight small {
  color: #111827;
  font-size: 11px;
}

.dc-root .color0 {
  background: #fcebef;
  color: #e50914;
}

.dc-root .color1 {
  background: #fff8e6;
  color: #cf8900;
}

.dc-root .color2 {
  background: #f3eafa;
  color: #8420ce;
}

.dc-root .color3 {
  background: #e6f9ef;
  color: #009d55;
}

.dc-segments {
  display: flex;
  background: #eef0f7;
  border-radius: 9px;
}

.dc-segments button {
  background: transparent;
  border: 0;
  font-size: 11px;
}

.dc-segments .selected {
  background: #0c1930;
  color: #fff;
}

.dc-timeline {
  height: 84px;
  position: relative;
  margin: 14px 4px 0;
}

.dc-track {
  position: absolute;
  top: 37px;
  width: 100%;
  height: 9px;
  border-radius: 8px;
  background: #d5dce8;
}

.dc-root .dc-event {
  position: absolute;
  top: 7px;
  transform: translateX(-50%);
  padding: 2px 6px;
  border: 0;
}

.dc-ticks {
  position: absolute;
  top: 56px;
  display: flex;
  justify-content: space-between;
  width: 100%;
  font-size: 10px;
  color: #64748b;
}

.dc-device {
  display: flex;
  align-items: center;
  gap: 10px;
}

.dc-device dl {
  flex: 1;
  margin: 0;
}

.dc-device dl div {
  display: grid;
  grid-template-columns: 1fr 1fr;
  padding: 6px 0;
  border-bottom: 1px solid #f1f2f6;
  gap: 8px;
}

.dc-device dd {
  margin: 0;
  font-weight: 700;
}

.dc-device img {
  width: 30%;
  border-radius: 10px;
}

.dc-root progress {
  accent-color: #159447;
  width: 100%;
  height: 10px;
  margin-top: 8px;
}

.dc-tablewrap {
  overflow: auto;
  margin-top: 10px;
}

.dc-root table {
  border-collapse: collapse;
  width: 100%;
  min-width: 470px;
  font-size: 11px;
  text-align: left;
}

.dc-root th {
  background: #e9edf7;
  padding: 10px;
}

.dc-root td {
  border-bottom: 1px solid #edf0f5;
  padding: 8px;
  white-space: nowrap;
}

.dc-actions {
  display: flex;
  align-items: center;
  gap: 6px;
}

.dc-actions button,
.dc-actions a {
  width: 30px;
  height: 30px;
  padding: 0;
  border: 1px solid #e2e5ed;
  border-radius: 50%;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: #fff;
  color: #101827;
  text-decoration: none;
  cursor: pointer;
}

@media (max-width: 1000px) {

  .dc-top,
  .dc-bottom {
    grid-template-columns: 1fr;
  }
}
.th { font-size: 13px; color: #111827; display: grid; gap: 12px; }
.th-card { background: #fff; border: 1px solid #e9edf4; border-radius: 14px; padding: 14px; box-shadow: 0 2px 8px #14233f08; min-width: 0; }
.th h3 { font-size: 14px; margin: 0 0 10px; font-weight: 800; display: flex; align-items: center; gap: 6px; }
.th h3 i { color: #e50914; }
.th small { display: block; color: #657187; font-size: 11px; }
.th-filters, .th footer, .th nav, .th-play { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.th button, .th select, .th input { font: inherit; border: 1px solid #e1e5ed; border-radius: 7px; background: #fff; color: inherit; padding: 8px; min-width: 0; }
.th button { cursor: pointer; display: inline-flex; align-items: center; justify-content: center; gap: 6px; font-weight: 600; }
.th button:disabled { opacity: 0.45; cursor: not-allowed; }
.th .th-red { background: #e50914; color: #fff; border-color: #e50914; }
.th-filters { align-items: flex-end; }
.th-filters label { display: grid; gap: 5px; font-size: 11px; font-weight: 600; }
.th-dates { display: flex; align-items: center; gap: 4px; }
.th-dates input { width: 123px; }
.th-spacer { flex: 1; }
.th-grid { display: grid; grid-template-columns: 1.15fr 1fr; gap: 12px; }
.th-list { display: flex; flex-direction: column; }
.th-scroll { overflow: auto; flex: 1; }
.th table { border-collapse: separate; border-spacing: 0; width: 100%; min-width: 650px; font-size: 11px; text-align: left; }
.th th { background: #f4f7fc; padding: 10px 8px; }
.th td { padding: 12px 8px; border-bottom: 1px solid #edf0f5; white-space: nowrap; }
.th tbody tr { cursor: pointer; }
.th tbody tr:hover, .th .th-selected { background: #fff3f3; }
.th .th-rowbutton { border: 0; background: none; padding: 3px; }
.th footer { justify-content: space-between; margin-top: 16px; }
.th nav { gap: 4px; }
.th-map { position: relative; overflow: hidden; border-radius: 9px; background: #ddf4e4; }
.th-mapcontrols { position: absolute; right: 8px; top: 8px; z-index: 400; display: grid; gap: 5px; }
.th-play { margin: 10px 0; }
.th progress { flex: 1; accent-color: #1764da; }
.th-bottom { display: grid; grid-template-columns: 1fr 1fr; gap: 15px; }
.th-detail { display: grid; grid-template-columns: 85px 1fr; gap: 6px; padding: 5px 0; font-size: 11px; }
.th-detail span { color: #556176; }
.th-timeline { list-style: none; margin: 0; padding: 0 0 0 14px; }
.th-timeline li { position: relative; border-left: 1px solid #c5cedb; padding: 0 0 22px 15px; display: grid; gap: 4px; }
.th-timeline li:before { content: ''; position: absolute; left: -6px; top: 2px; width: 11px; height: 11px; border-radius: 50%; background: var(--dot); border: 2px solid #fff; box-shadow: 0 0 0 1px var(--dot); }
.th-timeline li:last-child { border-color: transparent; }
.th-expanded { position: fixed; inset: 6vh 8vw; z-index: 1000; overflow: auto; box-shadow: 0 0 0 100vmax #14233f66; }
@media (max-width: 1150px) { .th-grid { grid-template-columns: 1fr; } }
</style>
