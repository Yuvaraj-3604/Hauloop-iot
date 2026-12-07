<script setup>
import { useToast } from 'primevue/usetoast';
import Toast from 'primevue/toast';
import DatePicker from 'primevue/datepicker';
import { ref, onMounted, onBeforeUnmount, nextTick, computed, watch } from 'vue';
import { useRouter, useRoute } from 'vue-router';
import axios from 'axios';
import 'leaflet/dist/leaflet.css';

// API Utilities
import { apiClient } from '@/core/api/apiClient';
import { getUrl } from '@/core/api/endpointBuilder';
import { API_ENDPOINTS, ResourceName } from '@/core/api/apiSchema';
import { envConfig } from '@/core/config/env.config';
import { transportApiService } from '@/domains/transport/services/transportApiService';
import frappeClient from '@/core/api/frappe-client';
import { useAuthStore } from '@/core/auth/stores/auth.store';
import ElockAnim from '@/components/ElockAnim.vue';

/* ---------------- STATE ---------------- */
const router = useRouter();
const route = useRoute();
const toast = useToast();
const authStore = useAuthStore();
const isSidebarCollapsed = ref(false); 
const activeSideTab = ref('vehicles'); 
const activeAlertTab = ref('All');
const activeDetailTab = ref('vehicle');
const mapContainer = ref(null);
const isLoading = ref(false);
const refreshInterval = ref(null);
const awsLiveInterval = ref(null);
let activeTelemetryRequestId = 0;
const lastUpdated = ref(new Date());
const mapMode = ref('street'); 
const hasInitialFit = ref(false);
const invalidateMapSize = () => {
  if (map) {
    setTimeout(() => map.invalidateSize(), 250);
  }
};
const zoomLevel = ref(5); 
const showGroupDropdown = ref(false);
const groupSearchQuery = ref('');
const orderDateFrom = ref(new Date(Date.now() - 30 * 86400000).toISOString().split('T')[0]); 
const orderDateTo = ref(new Date().toISOString().split('T')[0]);
const selectedVehicleOrders = ref([]);
const useWebfleetApiOrders = ref(true);

// *** Order Movement & Route Playback State (AC1, AC2, AC3, AC4) ***
const selectedPlaybackOrder = ref(null);
const playbackData = ref(null);
const isPlaybackLoading = ref(false);
const playbackError = ref('');
const isPlaybackPlaying = ref(false);
const playbackIndex = ref(0);
const playbackSpeed = ref(1);
const showPlaybackDetails = ref(false);
let playbackAnimationTimer = null;
let playbackVehicleMarker = null;
let playbackStopMarkers = [];

const currentPlaybackPoint = computed(() => {
  if (!playbackData.value?.points?.length) return null;
  const idx = Math.min(playbackIndex.value, playbackData.value.points.length - 1);
  return playbackData.value.points[idx] || null;
});

const isOrderPlaybackActive = (order) => {
  if (!selectedPlaybackOrder.value || !order) return false;
  if (selectedPlaybackOrder.value === order) return true;
  const selKey = String(selectedPlaybackOrder.value.orderid || selectedPlaybackOrder.value.name || selectedPlaybackOrder.value.trip_id || '').trim();
  const orderKey = String(order.orderid || order.name || order.trip_id || '').trim();
  return selKey !== '' && selKey === orderKey;
};

// *** Order Live Route Tracking State (Active / In-Transit Orders) ***
const activeLiveTrackOrder = ref(null);
const isLiveTrackLoading = ref(false);
let liveTrackVehicleMarker = null;

const isOrderLiveTrackActive = (order) => {
  if (selectedPlaybackOrder.value) return false;
  if (!activeLiveTrackOrder.value || !order) return false;
  if (activeLiveTrackOrder.value === order) return true;
  const selKey = String(activeLiveTrackOrder.value.orderid || activeLiveTrackOrder.value.name || activeLiveTrackOrder.value.trip_id || '').trim();
  const orderKey = String(order.orderid || order.name || order.trip_id || '').trim();
  return selKey !== '' && selKey === orderKey;
};

const fetchTransportSettings = async () => {
  try {
    const res = await apiClient.get(getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.map_settings.get_fleet_settings'));
    const msg = res.data?.message;
    if (msg?.use_webfleet_api_orders !== undefined && msg?.use_webfleet_api_orders !== null) {
      useWebfleetApiOrders.value = Boolean(msg.use_webfleet_api_orders);
    }
  } catch (e) {
    console.warn('Failed to fetch Transport Settings:', e);
  }
};

const vehicleGroups = ref([]); 
const selectedGroup = ref({ name: 'All groups', value: '' });
const selectedVehicleMasterDetails = ref(null);

// UI Controls
const selectedVehicle = ref(null); 
const selectedAsset = ref(null);
const showFullDetails = ref(false);
const showFullAssetDetails = ref(false);
const showFilters = ref(false);
const activeAssetTab = ref('details');

// Filter States
const searchQuery = ref(''); 
const selectedSource = ref('All'); 
const statusFilters = ref({ moving: true, idle: true, stopped: true, offline: true });
const availabilityFilters = ref({ available: true, busy: true, not_available: true }); 

// Map References 
let map = null;
let markersClusterGroup = null; 
let L = null; 
let streetLayer = null;
let satelliteLayer = null;
let activeRouteLayer = null; // Route polyline layer for ignition history

// Default country coordinates mapping for initial map positioning and empty-fleet centering
const DEFAULT_COUNTRY_COORDINATES = {
  // South Africa
  'ZA': { center: [-29.0, 24.0], zoom: 6 },
  'ZAF': { center: [-29.0, 24.0], zoom: 6 },
  'ZA-DEFAULT': { center: [-29.0, 24.0], zoom: 6 },
  'SOUTH AFRICA': { center: [-29.0, 24.0], zoom: 6 },
  // Australia
  'AU': { center: [-25.2744, 133.7751], zoom: 4 },
  'AUS': { center: [-25.2744, 133.7751], zoom: 4 },
  'AU-DEFAULT': { center: [-25.2744, 133.7751], zoom: 4 },
  'AUSTRALIA': { center: [-25.2744, 133.7751], zoom: 4 },
  // India
  'IN': { center: [20.5937, 78.9629], zoom: 5 },
  'IND': { center: [20.5937, 78.9629], zoom: 5 },
  'IN-DEFAULT': { center: [20.5937, 78.9629], zoom: 5 },
  'INDIA': { center: [20.5937, 78.9629], zoom: 5 },
  // United States
  'US': { center: [37.0902, -95.7129], zoom: 4 },
  'USA': { center: [37.0902, -95.7129], zoom: 4 },
  'UNITED STATES': { center: [37.0902, -95.7129], zoom: 4 },
  // United Kingdom
  'GB': { center: [55.3781, -3.4360], zoom: 6 },
  'UK': { center: [55.3781, -3.4360], zoom: 6 },
  'UNITED KINGDOM': { center: [55.3781, -3.4360], zoom: 6 },
  // United Arab Emirates
  'AE': { center: [23.4241, 53.8478], zoom: 7 },
  'UAE': { center: [23.4241, 53.8478], zoom: 7 },
  'UNITED ARAB EMIRATES': { center: [23.4241, 53.8478], zoom: 7 },
  // Germany
  'DE': { center: [51.1657, 10.4515], zoom: 6 },
  'GERMANY': { center: [51.1657, 10.4515], zoom: 6 },
  // France
  'FR': { center: [46.2276, 2.2137], zoom: 6 },
  'FRANCE': { center: [46.2276, 2.2137], zoom: 6 },
  // Singapore
  'SG': { center: [1.3521, 103.8198], zoom: 11 },
  'SINGAPORE': { center: [1.3521, 103.8198], zoom: 11 },
  // Kenya
  'KE': { center: [-0.0236, 37.9062], zoom: 6 },
  'KENYA': { center: [-0.0236, 37.9062], zoom: 6 },
  // Brazil
  'BR': { center: [-14.2350, -51.9253], zoom: 4 },
  'BRAZIL': { center: [-14.2350, -51.9253], zoom: 4 }
};

const getDefaultCountryCenter = () => {
  const countryRaw = String(authStore.activeCountry || authStore.activeContext?.country || '').trim().toUpperCase();
  if (!countryRaw) return null;
  if (DEFAULT_COUNTRY_COORDINATES[countryRaw]) return DEFAULT_COUNTRY_COORDINATES[countryRaw];
  const stripped = countryRaw.replace(/-DEFAULT$/i, '').trim();
  if (DEFAULT_COUNTRY_COORDINATES[stripped]) return DEFAULT_COUNTRY_COORDINATES[stripped];
  return null;
};

// Data Refs
const dashboardStats = ref({
  active_vehicles: 0, idle_vehicles: 0, total_vehicles: 0, 
  utilization_percentage: 0, critical_alerts: 0, warning_alerts: 0,
  total_assets: 0
});
const vehiclesList = ref([]);
const assetsList = ref([]); 
const eventsList = ref([]);
const driverDetailsMap = ref({}); 

// New Webfleet Integrated Data Refs
const selectedVehicleTrips = ref([]);
const selectedVehicleNotifications = ref([]);
const selectedAlert = ref(null);
const selectedVehicleCamera = ref(null);

// *** NEW: GPS Device Trip History Ref ***
const selectedVehicleGpsTrips = ref([]);
const activePositionSubTab = ref('aws'); // 'webfleet' | 'gps' | 'aws'
// Toggle to hide GPS Device Ignition History in fleetcmd as per user request (preserved for future use)
const showGpsDeviceHistory = ref(false);

// *** NEW: eLock Integration Refs ***
const selectedVehicleELockStatus = ref(null);
const selectedVehicleELockEvents = ref([]);
const selectedVehicleELockAddress = ref('Fetching address...');

// eLock / Webfleet Asset details & alerts state refs
const selectedAssetDetails = ref(null);
const selectedAssetNotifications = ref([]);
const selectedAssetELockEvents = ref([]);
const selectedAssetELockAddress = ref('Fetching address...');

// *** Dashcam Integration Refs ***
const camLiveStream = ref(null);         // { channel_1, channel_2, fetched_at }
const camLiveLoading = ref(false);
const camLiveError = ref(null);
const activeCamChannel = ref(1);         // 1 = front cam, 2 = cabin cam
const camAlerts = ref([]);               // list of camera alert records
const selectedCamAlert = ref(null);      // alert whose clip is playing
const camAlertClipUrl = ref(null);       // presigned S3 URL for .ts clip
const camAlertClipLoading = ref(false);
const camGpsStatus = ref(null);          // { lat, lng, speed, ignition, address, status, cam_gps_timestamp }
const camRecordings = ref([]);
const camRecLoading = ref(false);
const camAlertsRefreshing = ref(false);
const playingCamRec = ref(null);
const liveTelemetry = ref(null);         // live AWS telemetry for the dashboard
const selectedVehicleAwsAddress = ref('Fetching address...');
const awsTrips = ref([]);
const selectedAwsTripId = ref(null);
const tripHistoryDate = ref(new Date());
const isAwsTripsLoading = ref(false);
let hlsPlayerInstance = null;            // HLS.js player instance

const hasAwsCapability = computed(() => {
  if (!selectedVehicle.value) return false;
  if (isVehicleWebfleet(selectedVehicle.value)) return false;
  return resolveTrackingDataSource(selectedVehicle.value) === 'HAULOOP';
});

// ── Track History (US 4440): shared trip-card state for Webfleet and Hauloop/Vamosys trips ──
const isWebfleetTripsLoading = ref(false);
const historyVehicleId = ref(null);        // id the selected vehicle's details were fetched with
const selectedHistoryTripKey = ref(null);  // trip whose route is drawn on the map
const isTripRouteLoading = ref(false);
const tripRouteNotice = ref('');
const TRIP_NOT_AVAILABLE = 'Not Available';

const toTripDateKey = (value) => {
  let d = value instanceof Date ? value : new Date(value);
  if (isNaN(d.getTime())) d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
};

const toTripNumber = (v) => {
  if (v === null || v === undefined || v === '') return null;
  const n = Number(v);
  return Number.isFinite(n) ? n : null;
};

// Webfleet trip times come from Telemetry Trip *_ts_utc columns without a zone suffix.
const parseTripTime = (value, isUtc) => {
  if (!value) return null;
  if (value instanceof Date) return isNaN(value.getTime()) ? null : value;
  let s = String(value).trim();
  if (!s) return null;
  if (/^\d{4}-\d{2}-\d{2} \d/.test(s)) s = s.replace(' ', 'T');
  if (isUtc && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d+)?)?$/.test(s)) s += 'Z';
  const d = new Date(s);
  return isNaN(d.getTime()) ? null : d;
};

const formatTripDateTime = (date, raw) => {
  if (date) return date.toLocaleString([], { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
  return raw ? String(raw) : TRIP_NOT_AVAILABLE;
};

const formatTripDuration = (seconds) => {
  if (seconds === null || !Number.isFinite(seconds) || seconds < 0) return null;
  const totalMin = Math.round(seconds / 60);
  const h = Math.floor(totalMin / 60);
  const m = totalMin % 60;
  return h > 0 ? `${h}h ${m}m` : `${m}m`;
};

// Pure coordinates / numeric ids are not a readable place name.
const cleanTripLocation = (v) => {
  const s = String(v ?? '').trim();
  return s && !/^[\d.\-\s]+$/.test(s) ? s : null;
};

const normalizeHistoryTrip = (trip, provider, index) => {
  const isWf = provider === 'webfleet';
  const startRaw = isWf ? trip.start_time : (trip.trip_start || trip.start_time);
  const endRaw = isWf ? trip.end_time : (trip.trip_end || trip.end_time);
  const start = parseTripTime(startRaw, isWf);
  const end = parseTripTime(endRaw, isWf);

  let duration = !isWf && trip.trip_duration ? String(trip.trip_duration) : null;
  if (!duration && start && end && end > start) duration = formatTripDuration((end - start) / 1000);
  if (!duration) duration = formatTripDuration(toTripNumber(trip.duration));

  const distanceM = isWf ? toTripNumber(trip.distance) : null;
  const distanceKm = distanceM !== null
    ? distanceM / 1000
    : (toTripNumber(trip.total_distance_km) ?? toTripNumber(trip.distance_km));

  const tempStart = toTripNumber(trip.temperature_start_c);
  const tempEnd = toTripNumber(trip.temperature_end_c);
  let temperature = null;
  if (tempStart !== null && tempEnd !== null && tempStart !== tempEnd) temperature = `${tempStart}°C → ${tempEnd}°C`;
  else if (tempStart !== null || tempEnd !== null) temperature = `${tempStart ?? tempEnd}°C`;

  return {
    key: String(trip.name || trip.tripid || trip.trip_id || startRaw || index),
    provider,
    raw: trip,
    start,
    end,
    startText: formatTripDateTime(start, startRaw),
    endText: end ? formatTripDateTime(end, endRaw) : (endRaw ? String(endRaw) : 'In progress'),
    duration: duration || TRIP_NOT_AVAILABLE,
    source: cleanTripLocation(trip.start_location || trip.start_pos_text || trip.start_addr || trip.start_address || trip.start_postext),
    destination: cleanTripLocation(trip.end_location || trip.end_pos_text || trip.end_addr || trip.end_address || trip.end_postext),
    distanceKm,
    avgSpeed: toTripNumber(trip.avg_speed_kmh ?? trip.avg_speed),
    maxSpeed: toTripNumber(trip.max_speed_kmh ?? trip.max_speed),
    fuel: toTripNumber(trip.fuel_consumed_liters ?? trip.fuel_consumption ?? trip.fuel_used_l),
    temperature,
    startLat: toTripNumber(trip.start_lat ?? trip.start_latitude),
    startLng: toTripNumber(trip.start_lon ?? trip.start_lng ?? trip.start_longitude),
    endLat: toTripNumber(trip.end_lat ?? trip.end_latitude),
    endLng: toTripNumber(trip.end_lon ?? trip.end_lng ?? trip.end_longitude),
  };
};

const historyTripCards = computed(() => {
  if (activePositionSubTab.value === 'webfleet') {
    return selectedVehicleTrips.value.map((t, i) => normalizeHistoryTrip(t, 'webfleet', i));
  }
  if (activePositionSubTab.value === 'aws') {
    return awsTrips.value.map((t, i) => normalizeHistoryTrip(t, 'aws', i));
  }
  return [];
});

const isHistoryTripsLoading = computed(() =>
  activePositionSubTab.value === 'webfleet' ? isWebfleetTripsLoading.value : isAwsTripsLoading.value
);

watch(tripHistoryDate, (newDate, oldDate) => {
  if (!newDate || !selectedVehicle.value) return;
  if (oldDate && newDate instanceof Date && oldDate instanceof Date && newDate.toDateString() === oldDate.toDateString()) {
    return;
  }
  if (selectedHistoryTripKey.value) {
    selectedHistoryTripKey.value = null;
    tripRouteNotice.value = '';
    clearRouteLayer();
  }
  if (isVehicleWebfleet(selectedVehicle.value)) {
    loadWebfleetTripHistory(historyVehicleId.value || selectedVehicle.value.vehicle_id || selectedVehicle.value.name);
    return;
  }
  const vid = selectedVehicle.value.vehicle_id || selectedVehicle.value.name || selectedVehicle.value.vehicle_number;
  loadAwsTripHistoryFast(vid);
});

/* ---------------- UTILS ---------------- */
const formatELockHistoryDate = (event) => {
  if (!event.history_date || !event.history_time) return 'N/A';
  const d = new Date(`${event.history_date}T${event.history_time}`);
  if (isNaN(d.getTime())) return `${event.history_date} ${event.history_time}`;
  return d.toLocaleString([], { hour: '2-digit', minute: '2-digit', month: 'short', day: 'numeric', year: 'numeric' });
};

const formatEventType = (type) => {
  if (!type) return 'EVENT';
  return type.replace('NFC_CARD', '').replace(/^_|_$/g, '').replace(/_/g, ' ').trim() || 'EVENT';
};
const normalizeCoord = (val) => {
  const num = parseFloat(val);
  if (isNaN(num) || num === 0) return 0;
  return Math.abs(num) > 1000 ? num / 1000000 : num;
};

const getStatusColor = (vOrStatus) => {
  let status = '';
  let isAsset = false;
  
  if (typeof vOrStatus === 'object' && vOrStatus !== null) {
    status = getVehicleDetailedStatus(vOrStatus);
    isAsset = !!(vOrStatus.asset_id || vOrStatus.source?.toLowerCase().includes('asset'));
  } else {
    status = vOrStatus?.toLowerCase();
  }

  switch(status) {
    case 'moving': 
    case 'l': return '#10b981';
    case 'idle': 
    case 'a': return '#f59e0b'; 
    case 'stopped': 
    case 'offline': return '#ef4444';
    default: return '#64748b'; 
  }
};

const formatDate = (dateStr) => {
  if (!dateStr) return 'N/A';
  return new Date(dateStr).toLocaleString([], { hour: '2-digit', minute: '2-digit', month: 'short', day: 'numeric' });
};

const formatTripSpan = (startStr, endStr) => {
  if (!startStr) return { start: 'N/A', end: 'N/A' };
  const d1 = new Date(startStr);
  const d2 = endStr ? new Date(endStr) : null;
  if (isNaN(d1.getTime())) return { start: startStr, end: endStr || '' };

  const dateTimeOpts = { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' };

  return {
    start: d1.toLocaleString([], dateTimeOpts),
    end: d2 && !isNaN(d2.getTime()) ? d2.toLocaleString([], dateTimeOpts) : ''
  };
};

const isRawDatabaseId = (str) => {
  if (!str || typeof str !== 'string') return false;
  const s = str.trim();
  if (s.startsWith('ADR-') || s.startsWith('ORG-') || s.startsWith('HUB-')) return true;
  if (/^[a-z0-9]{10}$/i.test(s)) return true;
  return false;
};

const parseDestinationDisplay = (raw) => {
  if (!raw) return '';
  if (typeof raw !== 'string') return String(raw);

  const trimmed = raw.trim();
  if (isRawDatabaseId(trimmed)) return '';

  if (trimmed.startsWith('{') || trimmed.startsWith('[')) {
    try {
      const parsed = JSON.parse(trimmed);
      if (parsed.type === 'FeatureCollection' && Array.isArray(parsed.features) && parsed.features.length > 0) {
        const feat = parsed.features[0];
        const props = feat?.properties || {};
        const name = props.name || props.address || props.label || props.place_name || props.formatted_address || props.title;
        if (name && !isRawDatabaseId(name)) return name;
      }
      if (parsed.type === 'Feature' && parsed.properties) {
        const props = parsed.properties;
        const name = props.name || props.address || props.label || props.place_name || props.formatted_address || props.title;
        if (name && !isRawDatabaseId(name)) return name;
      }
      if (typeof parsed === 'object' && parsed !== null) {
        const name = parsed.name || parsed.address || parsed.label || parsed.display_name || parsed.location_name || parsed.city || parsed.title;
        if (name && !isRawDatabaseId(name)) return name;
      }
    } catch (e) {
      // Ignore JSON parse errors
    }
    return '';
  }
  if (trimmed.toUpperCase().startsWith('ROUTE ') && trimmed.includes(' to ')) {
    const parts = trimmed.split(/ to /i);
    if (parts.length > 1) {
      const dest = parts[1].trim();
      if (!isRawDatabaseId(dest)) return dest;
    }
  }

  return trimmed;
};

const handleImmobilizeClick = () => {
  // Webfleet vehicles never have GPS/eLock on our platform
  const isWebfleet = isVehicleWebfleet(selectedVehicle.value);
  if (isWebfleet) {
    toast.add({
      severity: 'error',
      summary: 'Action Restricted',
      detail: 'Immobilization is not available for Webfleet vehicles. Only HAULOOP vehicles with a GPS or eLock device can be immobilized.',
      life: 5000
    });
    return;
  }

  const hasDevice = selectedVehicle.value?.imei || selectedVehicleMasterDetails.value?.device;
  
  if (!hasDevice) {
    toast.add({
      severity: 'error',
      summary: 'Action Restricted',
      detail: 'No active GPS or eLock device is mapped to this vehicle.',
      life: 5000
    });
    return;
  }

  const query = {};
  if (selectedVehicle.value?.imei) query.imei = selectedVehicle.value.imei;
  if (selectedVehicle.value?.vehicle_id) query.vehicle = selectedVehicle.value.vehicle_id;
  
  if (Object.keys(query).length > 0) {
    router.push({ path: '/fleeta/dashboard', query });
  }
};

const resetSelectedVehicleState = (keepNotifications = false) => {
  selectedVehicleMasterDetails.value = null;
  selectedVehicleOrders.value = [];
  selectedPlaybackOrder.value = null;
  playbackData.value = null;
  playbackError.value = '';
  if (!keepNotifications) {
    selectedVehicleNotifications.value = [];
  }
  selectedVehicleCamera.value = null;
  selectedVehicleAwsAddress.value = 'Fetching address...';
  selectedVehicleELockStatus.value = null;
  selectedVehicleELockEvents.value = [];
  selectedVehicleELockAddress.value = 'Fetching address...';
  selectedVehicleGpsTrips.value = [];
  selectedVehicleTrips.value = [];
  awsTrips.value = [];
  selectedHistoryTripKey.value = null;
  tripRouteNotice.value = '';
  liveTelemetry.value = null;
  camGpsStatus.value = null;
  camAlerts.value = [];
  selectedCamAlert.value = null;
  camAlertClipUrl.value = null;
  camLiveStream.value = null;
  camRecordings.value = [];
  playingCamRec.value = null;
  clearRouteLayer();
};

const closeVehicleDetails = () => {
  showFullDetails.value = false;
  selectedVehicle.value = null;
  resetSelectedVehicleState();
  closeOrderPlayback();
  if (awsLiveInterval.value) {
    clearInterval(awsLiveInterval.value);
    awsLiveInterval.value = null;
  }
};

const formatAlertSource = (source) => {
  if (!source) return '';
  const s = String(source).toUpperCase();
  if (s.includes('HAULOOP')) return 'HAULOOP';
  if (s.includes('WEBFLEET')) return 'WEBFLEET';
  return s.replace('_IOT', '').replace('_', ' ');
};

const handleAlertClick = (evt) => {
  const vId = evt.vehicle_id || evt.objectno;
  if (vId) {
    selectedAlert.value = evt;
    handleExpandSpecs(vId, 'notifications');
  }
};

const handleExpandSpecs = (vId, targetTab = 'vehicle') => {
  const vehicle = vehiclesList.value.find(v => v.vehicle_id === vId || v.name === vId || v.vehicle_number === vId);
  if (vehicle) {
    closeOrderPlayback();
    activeDetailTab.value = targetTab;
    if (targetTab !== 'notifications') {
      selectedAlert.value = null;
    }
    if (awsLiveInterval.value) {
      clearInterval(awsLiveInterval.value);
      awsLiveInterval.value = null;
    }
    resetSelectedVehicleState();
    selectedVehicle.value = vehicle;

    // Fast-path: Pre-populate notifications immediately from debouncedAllEvents (0ms instant display)
    if (debouncedAllEvents.value && Array.isArray(debouncedAllEvents.value)) {
      const vKey = vehicle.vehicle_id || vehicle.name;
      const vNo = vehicle.vehicle_number || vehicle.license_plate;
      const vImei = vehicle.gps_device_id || vehicle.imei;
      const initialNotifs = debouncedAllEvents.value.filter(e =>
        (e.vehicle_id && (e.vehicle_id === vKey || e.vehicle_id === vNo || (vImei && e.vehicle_id === vImei))) ||
        (e.objectno && (e.objectno === vKey || e.objectno === vNo || (vImei && e.objectno === vImei))) ||
        (vImei && e.imei && e.imei === vImei)
      ).map(e => ({
        msgid: e.msgid || e.name || `evt-${e.timestamp}`,
        objectno: e.vehicle_id || e.objectno,
        imei: e.imei || vImei || '',
        driver: e.driver || e.driver_name,
        driver_name: e.driver_name || e.driver,
        msg_time: e.msg_time || e.timestamp,
        msg_text: (e.msg_text || e.message || 'Alert').replace(/^\[[^\]]+\]\s*/, '').replace(/_/g, ' ').trim().toUpperCase(),
        pos_text: (e.pos_text && typeof e.pos_text === 'string' && !e.pos_text.trim().startsWith('{') && e.pos_text !== 'Telemetry Event' && e.pos_text !== '{}' && e.pos_text !== 'None') ? e.pos_text : (vehicle.area || vehicle.address || 'Position not reported'),
        is_vehicle_event: true,
        icon: (e.type === 'critical' || e.category === 'alarm') ? 'pi-exclamation-triangle' : ((e.type === 'warning' || e.category === 'warning') ? 'pi-exclamation-circle' : 'pi-info-circle'),
        color: (e.type === 'critical' || e.category === 'alarm') ? 'text-rose-600 bg-rose-50' : ((e.type === 'warning' || e.category === 'warning') ? 'text-amber-500 bg-amber-50' : 'text-blue-500 bg-blue-50')
      }));

      if (selectedAlert.value) {
        const selId = selectedAlert.value.msgid || selectedAlert.value.name;
        const selTimeMin = String(selectedAlert.value.msg_time || selectedAlert.value.timestamp || '').replace('T', ' ').substring(0, 16);
        const selText = (selectedAlert.value.msg_text || selectedAlert.value.message || 'Alert').replace(/^\[[^\]]+\]\s*/, '').replace(/_/g, ' ').trim().toUpperCase();
        const exists = initialNotifs.some(n => {
          if (n.msgid && selId && n.msgid === selId) return true;
          const nTimeMin = String(n.msg_time || '').replace('T', ' ').substring(0, 16);
          const nText = (n.msg_text || '').replace(/^\[[^\]]+\]\s*/, '').replace(/_/g, ' ').trim().toUpperCase();
          return (nText === selText || nText.includes(selText) || selText.includes(nText)) && nTimeMin === selTimeMin;
        });
        if (!exists) {
          initialNotifs.unshift({
            msgid: selId || `sel-${Date.now()}`,
            objectno: selectedAlert.value.vehicle_id || selectedAlert.value.objectno,
            msg_time: selectedAlert.value.msg_time || selectedAlert.value.timestamp,
            msg_text: selText,
            pos_text: (selectedAlert.value.pos_text && typeof selectedAlert.value.pos_text === 'string' && !selectedAlert.value.pos_text.trim().startsWith('{') && selectedAlert.value.pos_text !== 'Telemetry Event' && selectedAlert.value.pos_text !== '{}' && selectedAlert.value.pos_text !== 'None') ? selectedAlert.value.pos_text : (vehicle.area || vehicle.address || 'Position not reported'),
            is_vehicle_event: true,
            is_selected_alert: true,
            icon: (selectedAlert.value.type === 'critical' || selectedAlert.value.category === 'alarm') ? 'pi-exclamation-triangle' : ((selectedAlert.value.type === 'warning' || selectedAlert.value.category === 'warning') ? 'pi-exclamation-circle' : 'pi-info-circle'),
            color: (selectedAlert.value.type === 'critical' || selectedAlert.value.category === 'alarm') ? 'text-rose-600 bg-rose-50' : ((selectedAlert.value.type === 'warning' || selectedAlert.value.category === 'warning') ? 'text-amber-500 bg-amber-50' : 'text-blue-500 bg-blue-50')
          });
        }
      }
      if (initialNotifs.length > 0) {
        selectedVehicleNotifications.value = initialNotifs;
      }
    }
    selectedAsset.value = null;
    showFullAssetDetails.value = false;
    showFullDetails.value = true;
    showFilters.value = false;
    fetchSelectedVehicleDetails(vId);
    const lat = normalizeCoord(vehicle.latitude);
    const lng = normalizeCoord(vehicle.longitude);
    if (lat !== 0 && map) {
      if (map.getZoom() < 14) {
        map.setView([lat, lng], 14, { animate: false });
      } else {
        map.panTo([lat, lng], { animate: true, duration: 0.35 });
      }
    }
  }
};

// Deep link from the FMS dashboard ("Track" / "View on map"): ?focus_vehicle=<number>.
// Runs once per page load, after the vehicle list and map are ready: opens that
// vehicle like a list click and zooms to it. Without the param, nothing changes.
// The URL is left as is: App.vue keys <router-view> on fullPath, so editing the
// query would remount this page and drop the selection.
let focusHandled = false;
const normVehicleKey = (x) => String(x || '').replace(/\s+/g, '').toUpperCase();
const focusVehicleFromRoute = () => {
  const wanted = normVehicleKey(route.query.focus_vehicle);
  if (focusHandled || !wanted || !map || !vehiclesList.value.length) return;
  focusHandled = true;
  const v = vehiclesList.value.find(x => [x.vehicle_id, x.name, x.vehicle_number].some(k => normVehicleKey(k) === wanted));
  if (v) {
    activeSideTab.value = 'vehicles';
    handleExpandSpecs(v.vehicle_id || v.name || v.vehicle_number);
  }
};
watch([() => route.query.focus_vehicle, () => vehiclesList.value.length], focusVehicleFromRoute);

const handleExpandAssetSpecs = (aId) => {
  const asset = assetsList.value.find(a => a.asset_id === aId || a.name === aId);
  if (asset) {
    if (awsLiveInterval.value) {
      clearInterval(awsLiveInterval.value);
      awsLiveInterval.value = null;
    }
    liveTelemetry.value = null;
    selectedAsset.value = asset;
    selectedVehicle.value = null;
    activeAssetTab.value = 'details'; 
    showFullDetails.value = false;
    showFullAssetDetails.value = true;
    fetchSelectedAssetDetails(aId);

    let lat = normalizeCoord(asset.latitude);
    let lng = normalizeCoord(asset.longitude);

    // If asset lat/lng is 0, find coupled vehicle in vehiclesList dynamically
    if (lat === 0 || lng === 0) {
      const coupledVeh = vehiclesList.value.find(v => 
        (v.assigned_trailer && (v.assigned_trailer === aId || (asset.name && asset.name.includes(v.assigned_trailer)))) ||
        (asset.assigned_vehicle && (asset.assigned_vehicle === v.vehicle_id || asset.assigned_vehicle.includes(v.vehicle_number || v.vehicle_id)))
      );
      
      if (coupledVeh && normalizeCoord(coupledVeh.latitude) !== 0) {
        lat = normalizeCoord(coupledVeh.latitude);
        lng = normalizeCoord(coupledVeh.longitude);
        asset.latitude = lat;
        asset.longitude = lng;
      }
    }

    if (lat !== 0 && map) {
      if (map.getZoom() < 14) {
        map.setView([lat, lng], 14, { animate: false });
      } else {
        map.panTo([lat, lng], { animate: true, duration: 0.35 });
      }
      setTimeout(() => {
        if (markersClusterGroup) {
          markersClusterGroup.eachLayer(layer => {
            if (layer.getLatLng && Math.abs(layer.getLatLng().lat - lat) < 0.002 && Math.abs(layer.getLatLng().lng - lng) < 0.002) {
              layer.openPopup();
            }
          });
        }
      }, 400);
    }
  }
};

const buildFleetScopeParams = () => {
  // When a specific company is active, scope the fleet to that company's vehicles.
  // When 'All' is selected (activeCompany is empty/null), show all permitable vehicles.
  let activeCompany = authStore.activeCompany || authStore.activeContext?.company;
  if (!activeCompany) {
    try {
      const stored = JSON.parse(localStorage.getItem('active_context') || '{}');
      activeCompany = stored?.company;
    } catch (e) {}
  }
  const sentinels = new Set(['all', 'undefined', 'null', 'none', '']);
  if (activeCompany && !sentinels.has(String(activeCompany).toLowerCase())) {
    return { company: activeCompany };
  }
  return {};
};

const updateZoom = (val) => {
  if (map) {
    map.setZoom(val);
    zoomLevel.value = val;
  }
};

const recenterMap = async () => {
  if (!map || !L) return;
  fitMapToFleet();
};

const handleGlobalClick = (e) => {
  const btnVehicle = e.target.closest('.btn-expand-specs');
  if (btnVehicle) {
    const vId = btnVehicle.getAttribute('data-vid');
    if (vId) handleExpandSpecs(vId);
  }

  const btnAsset = e.target.closest('.btn-expand-asset');
  if (btnAsset) {
    const aId = btnAsset.getAttribute('data-aid');
    if (aId) handleExpandAssetSpecs(aId);
  }
};

/* ------------- HELPERS --------- */
const formatCoupledTime = (val) => {
  if (!val) return '—';
  const str = String(val).trim();
  if (str.includes('/') && str.includes(',')) return str;
  try {
    const d = new Date(str);
    if (!isNaN(d.getTime())) {
      const month = String(d.getMonth() + 1).padStart(2, '0');
      const day = String(d.getDate()).padStart(2, '0');
      let hours = d.getHours();
      const minutes = String(d.getMinutes()).padStart(2, '0');
      const ampm = hours >= 12 ? 'PM' : 'AM';
      hours = hours % 12;
      hours = hours ? hours : 12;
      const strHours = String(hours).padStart(2, '0');
      return `${month}/${day}, ${strHours}:${minutes} ${ampm}`;
    }
  } catch (e) {}
  return str;
};

const formatVehicleDisplay = (val) => {
  if (!val) return '—';
  return String(val).trim();
};

const getVehicleLocationText = (v) => {
  if (!v) return '';
  const candidate = v.area || v.address || v.details?.address || v.details?.area || v.location || v.postext || '';
  if (!candidate || typeof candidate !== 'string') return '';
  const trimmed = candidate.trim();

  // Reject raw coordinates e.g. "17.00316, 78.19372" masquerading as geocoded address
  if (/^[-+]?\d+(\.\d+)?,\s*[-+]?\d+(\.\d+)?$/.test(trimmed)) {
    return '';
  }

  const lower = trimmed.toLowerCase();
  if (
    lower.includes('registry record') ||
    lower === 'data registry record' ||
    lower === 'asset location' ||
    lower === 'updating...' ||
    lower === 'fetching address...' ||
    lower === 'awaiting gps data...' ||
    lower === 'address not found' ||
    lower === 'no address' ||
    lower === '—' ||
    lower === '-'
  ) {
    return '';
  }
  return trimmed;
};

const currentVehicleLocationDisplay = computed(() => {
  const awsAddr = selectedVehicleAwsAddress.value?.trim();
  if (awsAddr && !awsAddr.toLowerCase().includes('registry record') && 
      awsAddr !== 'Address not found' && 
      awsAddr !== 'Fetching address...' && 
      awsAddr !== 'Awaiting GPS data...' && 
      awsAddr !== 'Updating...' && 
      awsAddr !== '—' && awsAddr !== '-' &&
      !/^[-+]?\d+(\.\d+)?,\s*[-+]?\d+(\.\d+)?$/.test(awsAddr)) {
    return awsAddr;
  }
  const vLoc = getVehicleLocationText(selectedVehicle.value);
  if (vLoc) return vLoc;
  if (camGpsStatus.value?.cam_gps_address && !/^[-+]?\d+(\.\d+)?,\s*[-+]?\d+(\.\d+)?$/.test(camGpsStatus.value.cam_gps_address)) return camGpsStatus.value.cam_gps_address;
  if (selectedVehicleMasterDetails.value?.postext && !/^[-+]?\d+(\.\d+)?,\s*[-+]?\d+(\.\d+)?$/.test(selectedVehicleMasterDetails.value.postext)) return selectedVehicleMasterDetails.value.postext;
  const sv = selectedVehicle.value || {};
  const la = normalizeCoord(liveTelemetry.value?.lat ?? sv.latitude), ln = normalizeCoord(liveTelemetry.value?.lng ?? sv.longitude);
  if (awsAddr === 'Fetching address...') return 'Resolving address...';
  if (la !== 0 && ln !== 0) return `${la.toFixed(5)}, ${ln.toFixed(5)}`;
  return 'Location not available (no GPS data yet)';
});

const getVehicleDetailedStatus = (v) => {
  if (!v) return 'offline';

  // 1. Explicitly inactive in TMS Vehicle Master (ACTIVE toggle switch is OFF)
  if (v.is_active === 0 || v.is_active === false || v.is_active === '0') {
    return 'offline';
  }

  const speed = parseFloat(v.speed || v.details?.speed || v.details?.status?.speed || 0);
  const details = v.details || {};
  const wfStatus = String(v.status || details.status_code || '').toLowerCase();
  const isWebfleet = resolveTrackingDataSource(v) === 'WEBFLEET';
  
  const ignitionOn = details.ignition === 1 || 
                     details.ignition === '1' ||
                     details.status?.ignition === 'on' || 
                     v.ignition === 1 || 
                     v.ignition === '1' ||
                     v.ignition === true ||
                     details.ignition === 'on' ||
                     details.ignition === true ||
                     details.status?.ignition === true;

  // PRIORITY 1: Active Moving Telemetry (live speed > 2 or status 'moving' or 'l')
  if (speed > 2 || (ignitionOn && speed > 1) || wfStatus === 'moving' || (isWebfleet && speed > 2) || wfStatus === 'l' || (details.status?.moving === 'yes')) {
    return 'moving';
  }

  // PRIORITY 2: Active Idle Telemetry (Ignition ON or status 'idle')
  if (ignitionOn || wfStatus === 'idle' || (isWebfleet && (wfStatus === 'a' || wfStatus === 'active'))) {
    return 'idle';
  }

  // 2. Explicitly Inactive or Offline in Webfleet status
  const rawStatus = String(v.webfleet_status || v.vehicle_status || '').toLowerCase();
  if (rawStatus === 'inactive' || rawStatus === 'offline') {
    return 'offline';
  }

  // 3. OFFLINE: No IMEI/gps_device_id set (no tracking device)
  // Webfleet vehicles don't use IMEI — they get data via API. Only check IMEI for Hauloop.
  const hasImei = !!(v.gps_device_id || v.imei || v.device_tracking_id);
  if (!isWebfleet && !hasImei) return 'offline';

  // STOPPED: Ignition OFF + not moving
  return 'stopped';
};

// Helper to extract just the asset's clean name (e.g. NUR99033 instead of long concatenated string)
const extractCleanAssetName = (str) => {
  if (!str) return '';
  const s = String(str).trim();
  const parts = s.split(' - ').map(p => p.trim());
  if (parts.length >= 3) {
    return parts[2] || parts[1] || parts[0];
  } else if (parts.length === 2) {
    return parts[1] || parts[0];
  }
  return s;
};

const isDefenlogOrDefblr = (val) => {
  if (!val) return false;
  const s = String(val).trim().toUpperCase();
  return s === 'DEFBLR' || s === 'DEFENLOG' || s.includes('DEFBLR') || s.includes('DEFENLOG');
};

const resolveTrackingDataSource = (vehicleOrCompany, optionalOrg) => {
  if (vehicleOrCompany && typeof vehicleOrCompany === 'object') {
    const v = vehicleOrCompany;
    if (v.data_source) {
      const ds = String(v.data_source).trim().toUpperCase();
      if (ds === 'WEBFLEET' || isDefenlogOrDefblr(ds)) return 'WEBFLEET';
      if (ds === 'HAULOOP') return 'HAULOOP';
    }
    if (v.source) {
      const s = String(v.source).trim().toUpperCase();
      if (s === 'WEBFLEET' || isDefenlogOrDefblr(s)) return 'WEBFLEET';
      if (s === 'HAULOOP') return 'HAULOOP';
    }
    if (isDefenlogOrDefblr(v.company) || isDefenlogOrDefblr(v.organization)) {
      return 'WEBFLEET';
    }
    if (v.company || v.organization) {
      return 'HAULOOP';
    }
  } else if (typeof vehicleOrCompany === 'string') {
    if (isDefenlogOrDefblr(vehicleOrCompany) || isDefenlogOrDefblr(optionalOrg)) {
      return 'WEBFLEET';
    }
  }

  // Fallback to active user permission / company mapping context
  const activeCompany = authStore.activeContext?.company;
  const activeOrg = authStore.activeContext?.org;
  const activeCompanyName = authStore.activeContext?.company_name;
  if (isDefenlogOrDefblr(activeCompany) || isDefenlogOrDefblr(activeOrg) || isDefenlogOrDefblr(activeCompanyName)) {
    return 'WEBFLEET';
  }

  return 'HAULOOP';
};

// Vamosys AIS 140 vehicles (Vehicle master Tracking Source = VAMOSYS). Fleet Command reads
// these live from the Vamosys API; they otherwise behave like any HAULOOP GPS vehicle.
const isVamosysVehicle = (v) => {
  if (!v) return false;
  return String(v.tracking_provider || v.data_source || '').toUpperCase() === 'VAMOSYS';
};

// Readings Vamosys devices may not send. The stored row holds 0 for these, so keep only
// what the live Vamosys record (_vamosys) carries; anything else shows as "—".
const VAMOSYS_OPTIONAL_READINGS = [
  'odometer', 'engine_hours', 'coolant_temp', 'fuel_level', 'fuel_level_percent', 'fuel_level_liters',
  'fuel_temp', 'reefer_fuel_level_liters', 'reefer_fuel_level_percent', 'reefer_fuel_temp',
  'dallas_temperature_c', 'battery_voltage'
];
const keepOnlyVamosysReadings = (row) => {
  const sent = row._vamosys || {};
  VAMOSYS_OPTIONAL_READINGS.forEach(k => { row[k] = sent[k] ?? null; });
  return row;
};

const isVehicleWebfleet = (v) => {
  if (!v) return false;
  return resolveTrackingDataSource(v) === 'WEBFLEET';
};

const userAllowedDataSources = computed(() => {
  let canWebfleet = false;
  let canHauloop = false;

  // 1. Check loaded vehicles first to see what actually exists
  if (Array.isArray(vehiclesList.value) && vehiclesList.value.length > 0) {
    for (const v of vehiclesList.value) {
      if (resolveTrackingDataSource(v) === 'WEBFLEET') {
        canWebfleet = true;
      } else {
        canHauloop = true;
      }
    }
  }

  // 2. Check active context
  const activeCo = authStore.activeContext?.company || authStore.activeCompany;
  const activeOrg = authStore.activeContext?.org || authStore.activeOrganization;
  const activeCoName = authStore.activeContext?.company_name;

  if (activeCo && activeCo !== 'All') {
    if (isDefenlogOrDefblr(activeCo) || isDefenlogOrDefblr(activeOrg) || isDefenlogOrDefblr(activeCoName)) {
      canWebfleet = true;
    } else {
      canHauloop = true;
    }
  }

  // 3. Check all available contexts from User Permission
  const contexts = authStore.availableContexts || authStore.user?.session_context?.available_contexts || [];
  for (const ctx of contexts) {
    if (isDefenlogOrDefblr(ctx.company || ctx.org || ctx.company_name)) {
      canWebfleet = true;
    } else if (ctx.company || ctx.org) {
      canHauloop = true;
    }
  }

  if (canWebfleet && canHauloop) {
    return ['All', 'HAULOOP', 'WEBFLEET'];
  } else if (canWebfleet) {
    return ['WEBFLEET'];
  } else {
    return ['HAULOOP'];
  }
});

watch(userAllowedDataSources, (newSources) => {
  if (newSources && newSources.length > 0) {
    if (!newSources.includes(selectedSource.value)) {
      // Current source is not in new allowed set — reset
      selectedSource.value = newSources.includes('All') ? 'All' : newSources[0];
    } else if (newSources.includes('All') && selectedSource.value !== 'All') {
      // Sources expanded to include All (e.g. vehicles loaded with mixed sources) — upgrade to All
      selectedSource.value = 'All';
    }
  }
}, { immediate: true });

const isHauloopTripActive = (v) => {
  if (!v) return false;
  const statusStr = (v.trip_status || v.manifest_status || '').toString().trim().toUpperCase();

  // Active trip/booking statuses from order booking through transit:
  const activeTripStatuses = [
    'TRANSPORT BOOKED', 'TRIP STARTED', 'IN TRANSIT', 'IN PROGRESS', 'DISPATCHED', 'TRS', 'DSP', 'OUT', 'START'
  ];
  if (activeTripStatuses.includes(statusStr)) {
    return true;
  }

  // Explicit terminal or completed statuses (trip has ended):
  const completedStatuses = [
    'TRIP COMPLETED', 'COMPLETED', 'POD', 'POD VERIFIED', 
    'MANIFEST COMPLETED', 'CANCELED', 'CANCELLED', 'CLOSED', 'END'
  ];
  if (completedStatuses.includes(statusStr)) {
    return false;
  }

  // If vehicle has an active manifest linked that is not completed:
  if (v.manifest_name && !completedStatuses.includes(statusStr)) {
    return true;
  }

  return false;
};

const isVehicleCoupled = (v) => {
  if (!v) return false;
  const hasTrailer = !!(v.assigned_trailer || v.coupled_trailer);
  if (!hasTrailer) return false;
  if (isVehicleWebfleet(v)) {
    // For Webfleet via API: show always, no trip logic needed
    return true;
  }
  // For Hauloop: show couple only when trip started, end when trip completed
  return isHauloopTripActive(v);
};

/* ------------- COMPUTED --------- */
const isImeiNumber = (id) => {
  if (!id) return false;
  return /^\d{15,}$/.test(id.toString().trim());
};

const filteredVehicles = computed(() => {
  if (!Array.isArray(vehiclesList.value)) return [];
  return vehiclesList.value.filter(v => {
    // Hide IMEI numbers from vehicle list
    if (isImeiNumber(v.vehicle_id)) return false;

    // ALWAYS INCLUDE IF SELECTED
    if (selectedVehicle.value && v.vehicle_id === selectedVehicle.value.vehicle_id) return true;

    const query = searchQuery.value.toLowerCase();
    const matchesSearch = !query || 
      v.vehicle_id?.toLowerCase().includes(query) || 
      v.driver_id?.toString().toLowerCase().includes(query) ||
      v.vehicle_name?.toLowerCase().includes(query);
    
    const status = getVehicleDetailedStatus(v);

    const matchesStatus = statusFilters.value[status] ?? true;
    const actualSource = resolveTrackingDataSource(v).toLowerCase();
    const filterSource = selectedSource.value.trim().toLowerCase();
    const matchesSource = filterSource === 'all' || actualSource === filterSource;
    return matchesSearch && matchesStatus && matchesSource;
  });
});

const filteredAssets = computed(() => {
  if (!Array.isArray(assetsList.value)) return [];

  return assetsList.value.filter(a => {
    if (!a.company && !a.organization) return false;

    // ALWAYS INCLUDE IF SELECTED
    if (selectedAsset.value && (
      (a.asset_id && a.asset_id === selectedAsset.value.asset_id) ||
      (a.name && a.name === selectedAsset.value.name)
    )) return true;

    const query = searchQuery.value.toLowerCase();
    const matchesSearch = !query || 
      a.asset_id?.toLowerCase().includes(query) || 
      a.name?.toLowerCase().includes(query) ||
      a.assigned_vehicle?.toLowerCase().includes(query) ||
      a.trailer_number?.toLowerCase().includes(query) ||
      a.webfleet_object_name?.toLowerCase().includes(query);

    const status = getVehicleDetailedStatus(a);
    const matchesStatus = statusFilters.value[status] ?? true;

    const actualSource = resolveTrackingDataSource(a).toLowerCase();
    const filterSource = selectedSource.value.trim().toLowerCase();
    const matchesSource = filterSource === 'all' || actualSource === filterSource;

    return matchesSearch && matchesStatus && matchesSource;
  });
});

const isWebfleetScope = computed(() => {
  if (selectedSource.value === 'WEBFLEET') return true;
  if (selectedSource.value === 'HAULOOP') return false;
  const activeCo = authStore.activeContext?.company || authStore.activeCompany;
  const activeOrg = authStore.activeContext?.org || authStore.activeOrganization;
  const activeCoName = authStore.activeContext?.company_name;
  if (isDefenlogOrDefblr(activeCo) || isDefenlogOrDefblr(activeOrg) || isDefenlogOrDefblr(activeCoName)) {
    return true;
  }
  return userAllowedDataSources.value.includes('WEBFLEET');
});

const debouncedAllEvents = computed(() => {
  if (!Array.isArray(eventsList.value)) return [];
  // Exclude raw CAN Data noise
  const events = eventsList.value.filter(e => {
    const txt = (e.msg_text || e.message || '').toUpperCase();
    return !txt.includes('CAN DATA');
  });

  const deduped = [];
  const seenKeys = new Set();
  for (const e of events) {
    let rawType = (e.msg_text || e.event_type || e.severity_raw || e.message || '').trim().replace(/_/g, ' ').toUpperCase();
    rawType = rawType.replace(/^\[[^\]]+\]\s*/, '').trim();
    if ((!rawType || rawType === 'OTHER') && e.severity_raw) {
      rawType = e.severity_raw.replace(/_/g, ' ').trim().toUpperCase();
    }

    const rawVId = (e.vehicle_id || e.objectno || e.vehicle || '').trim();
    const rawImei = (e.imei || '').trim();
    const matchedVeh = vehiclesList.value?.find(v => 
      v.vehicle_id === rawVId || v.name === rawVId || v.vehicle_number === rawVId || 
      (rawImei && (v.imei === rawImei || v.gps_device_id === rawImei)) ||
      v.imei === rawVId || v.gps_device_id === rawVId || v.webfleet_object_no === rawVId
    );
    const canonicalVId = matchedVeh ? (matchedVeh.vehicle_number || matchedVeh.name) : rawVId;

    const timeMinute = String(e.msg_time || e.timestamp || '').replace('T', ' ').substring(0, 16);
    const key = `${canonicalVId}_${rawType}_${timeMinute}`;
    if (!seenKeys.has(key)) {
      seenKeys.add(key);
      e.msg_text = rawType;
      if (e.pos_text && typeof e.pos_text === 'string' && e.pos_text.trim().startsWith('{')) {
        e.pos_text = 'Position not reported';
      }
      deduped.push(e);
    }
  }
  return deduped;
});

const alertCounts = computed(() => {
  const events = debouncedAllEvents.value;
  
  const alarms = events.filter(e => {
    const s = (e.category || e.severity || e.type || '').toLowerCase();
    return s === 'critical' || s === 'alarm';
  }).length;
  
  const warnings = events.filter(e => {
    const s = (e.category || e.severity || e.type || '').toLowerCase();
    return s === 'warn' || s === 'warning';
  }).length;
  
  const notices = events.filter(e => {
    const s = (e.category || e.severity || e.type || '').toLowerCase();
    return s === 'info' || s === 'notice';
  }).length;

  return {
    alarms,
    warnings,
    notices,
    // Hauloop scope has only Critical + Warnings tabs, so notices are not listed
    // anywhere and must not be counted in the Alerts total.
    total: isWebfleetScope.value ? alarms + warnings + notices : alarms + warnings
  };
});

const totalAlertsCount = computed(() => alertCounts.value.total);

const alertTabs = computed(() => {
  if (isWebfleetScope.value) {
    // 3 categories for Webfleet / DEFENLOG
    return [
      { key: 'alarms', label: 'Alarms', count: alertCounts.value.alarms, badgeClass: 'bg-rose-100 text-rose-700' },
      { key: 'warnings', label: 'Warnings', count: alertCounts.value.warnings, badgeClass: 'bg-amber-100 text-amber-700' },
      { key: 'notices', label: 'Notices', count: alertCounts.value.notices, badgeClass: 'bg-blue-100 text-blue-700' }
    ];
  } else {
    // 2 categories for Hauloop
    return [
      { key: 'critical', label: 'Critical', count: alertCounts.value.alarms, badgeClass: 'bg-rose-100 text-rose-700' },
      { key: 'warnings', label: 'Warnings', count: alertCounts.value.warnings, badgeClass: 'bg-amber-100 text-amber-700' }
    ];
  }
});

watch(isWebfleetScope, (isWf) => {
  if (isWf) {
    if (!['alarms', 'warnings', 'notices'].includes(activeAlertTab.value)) {
      activeAlertTab.value = 'alarms';
    }
  } else {
    if (!['critical', 'warnings'].includes(activeAlertTab.value)) {
      activeAlertTab.value = 'critical';
    }
  }
}, { immediate: true });

const filteredEvents = computed(() => {
  const events = debouncedAllEvents.value;
  const tab = (activeAlertTab.value || '').toLowerCase();

  if (tab === 'alarms' || tab === 'critical') {
    return events.filter(e => {
      const s = (e.category || e.severity || e.type || '').toLowerCase();
      return s === 'critical' || s === 'alarm';
    });
  } else if (tab === 'warnings' || tab === 'warning') {
    return events.filter(e => {
      const s = (e.category || e.severity || e.type || '').toLowerCase();
      return s === 'warn' || s === 'warning';
    });
  } else if (tab === 'notices' || tab === 'notice') {
    return events.filter(e => {
      const s = (e.category || e.severity || e.type || '').toLowerCase();
      return s === 'info' || s === 'notice';
    });
  }
  return events;
});

const getEventDriver = (evt) => {
  if (!evt) return '';
  const d = evt.driver_name || evt.driver;
  if (d && d !== 'Not Assigned' && d !== 'Unknown Driver') {
    return d;
  }
  const vId = evt.vehicle_id || evt.objectno;
  if (!vId) return d || '';
  const vehicle = vehiclesList.value?.find(v => 
    v.vehicle_id === vId || v.name === vId || v.vehicle_number === vId || v.webfleet_object_no === vId
  );
  if (vehicle) {
    if (vehicle.details?.drivername && vehicle.details.drivername !== 'Unknown') {
      return vehicle.details.drivername;
    }
    const dId = vehicle.current_driver || vehicle.driver_id;
    if (dId && driverDetailsMap.value?.[dId]?.driver_name) {
      return driverDetailsMap.value[dId].driver_name;
    }
    if (vehicle.current_driver_name) return vehicle.current_driver_name;
    if (vehicle.assigned_driver) return vehicle.assigned_driver;
    if (dId && dId !== 'N/A') return dId;
  }
  return d || '';
};

const handleStatCardClick = (statKey) => {
  isSidebarCollapsed.value = false;
  if (statKey === 'fleet') {
    activeSideTab.value = 'vehicles';
    statusFilters.value = { moving: true, idle: true, stopped: true, offline: true };
  } else if (statKey === 'active') {
    activeSideTab.value = 'vehicles';
    statusFilters.value = { moving: true, idle: false, stopped: false, offline: false };
  } else if (statKey === 'assets') {
    activeSideTab.value = 'assets';
  } else if (statKey === 'alerts') {
    activeSideTab.value = 'alerts';
  }
};

const totalVehiclesCount = computed(() => {
  if (Array.isArray(vehiclesList.value) && vehiclesList.value.length > 0) {
    return vehiclesList.value.filter(v => !isImeiNumber(v.vehicle_id)).length;
  }
  return dashboardStats.value.total_vehicles || 0;
});

const activeVehiclesCount = computed(() => {
  if (Array.isArray(vehiclesList.value) && vehiclesList.value.length > 0) {
    const activeList = vehiclesList.value.filter(v => {
      if (isImeiNumber(v.vehicle_id)) return false;
      const status = getVehicleDetailedStatus(v);
      const speed = parseFloat(v.speed || v.details?.speed || v.details?.status?.speed || 0);
      return status === 'moving' || speed > 2 || (v.status || '').toLowerCase() === 'moving' || v.status === 'L';
    });
    return activeList.length;
  }
  return dashboardStats.value.active_vehicles || 0;
});

const totalAssetsCount = computed(() => {
  if (Array.isArray(filteredAssets.value) && filteredAssets.value.length > 0) {
    return filteredAssets.value.length;
  }
  return dashboardStats.value.total_assets || assetsList.value.length || 0;
});

const statsCards = computed(() => [
  { key: 'fleet', label: 'Fleet', value: totalVehiclesCount.value, icon: 'pi pi-truck', bg: 'bg-blue-50', text: 'text-blue-600' },
  { key: 'active', label: 'Active', value: activeVehiclesCount.value, icon: 'pi pi-bolt', bg: 'bg-emerald-50', text: 'text-emerald-600' },
  { key: 'assets', label: 'Assets', value: totalAssetsCount.value, icon: 'pi pi-box', bg: 'bg-indigo-50', text: 'text-indigo-600' },
  { key: 'alerts', label: 'Alert', value: totalAlertsCount.value, icon: 'pi pi-bell', bg: 'bg-rose-50', text: 'text-rose-600' }
]);

const handleRefresh = async () => {
  try {
    await fetchDashboardData();
    if (selectedVehicle.value?.vehicle_id) {
      fetchSelectedVehicleDetails(selectedVehicle.value.vehicle_id);
    }
    if (selectedAsset.value?.asset_id) {
      fetchSelectedAssetDetails(selectedAsset.value.asset_id);
    }
    
  } catch (e) {
    console.warn('Refresh error:', e);
  }
};

const currentDriverInfo = computed(() => {
  if (!selectedVehicle.value) return null;
  const v = selectedVehicle.value;

  // Webfleet live driver telemetry
  const wfDriverName = v.details?.drivername;
  const wfDriverTel = v.details?.drivertelmobile;
  const wfDriverId = v.details?.driver || v.driver_id;

  // Assigned Driver from TMS Vehicle Master / get_vehicle_with_webfleet API
  const masterAssigned = selectedVehicleMasterDetails.value?.assigned_driver;
  const masterDoc = selectedVehicleMasterDetails.value?.vehicle_master;
  const masterDriverName = masterAssigned?.driver_name || v.current_driver_name || v.assigned_driver;
  const masterDriverPhone = masterAssigned?.phone || v.current_driver_phone;
  const masterDriverId = masterAssigned?.driver_id || masterDoc?.current_driver || v.current_driver;

  // Driver details map fallback
  const mapDriver = driverDetailsMap.value[masterDriverId || v.driver_id];
  const mapDriverName = mapDriver?.driver_name;
  const mapDriverPhone = mapDriver?.phone || mapDriver?.mobile_number;

  const finalName = (wfDriverName && wfDriverName !== 'Unknown') 
    ? wfDriverName 
    : (masterDriverName || mapDriverName || 'Unknown Driver');

  const finalPhone = (wfDriverTel && wfDriverTel !== 'N/A') 
    ? wfDriverTel 
    : (masterDriverPhone || mapDriverPhone || 'N/A');

  const finalId = (wfDriverId && wfDriverId !== 'N/A') 
    ? wfDriverId 
    : (masterDriverId || 'N/A');

  return {
    driver_id: finalId,
    driver_name: finalName,
    phone: finalPhone
  };
});

const isDriverAssigned = computed(() => {
  const info = currentDriverInfo.value;
  return !!(info && info.driver_name && info.driver_name !== 'Unknown Driver');
});

const filteredNotifications = computed(() => {
  const notifs = selectedVehicleNotifications.value || [];
  if (activeAlertTab.value === 'Critical') {
    return notifs.filter(n => n.is_elock_alarm || (n.msg_text || '').toUpperCase().includes('CRITICAL') || (n.msg_text || '').toUpperCase().includes('ALARM'));
  }
  return notifs;
});

const isSelectedVehicleWebfleet = computed(() => {
  if (!selectedVehicle.value) return false;
  return resolveTrackingDataSource(selectedVehicle.value) === 'WEBFLEET';
});

const isOrderCompleted = (order) => {
  if (!order) return false;
  if (order.orderstate !== undefined && order.orderstate !== null && order.orderstate !== '') {
    const code = Number(order.orderstate);
    if (!isNaN(code)) {
      if (code === 401 || code === 301 || code === 302) return true;
      if (code < 401 && code !== 301 && code !== 302) return false;
    }
  }

  const statusStr = String(order.orderstate_status || order.manifest_status || order.status || '').toUpperCase();
  if (
    statusStr.includes('FINISHED') ||
    statusStr.includes('COMPLETED') ||
    statusStr.includes('CANCEL') ||
    statusStr.includes('REJECT') ||
    statusStr.includes('CLOSED') ||
    statusStr.includes('POD') ||
    statusStr.includes('DELIVERED') ||
    statusStr === 'TRIP COMPLETED' ||
    statusStr === 'MANIFEST COMPLETED'
  ) {
    return true;
  }

  return false;
};

const activeWebfleetOrders = computed(() => {
  return (selectedVehicleOrders.value || []).filter(o => !isOrderCompleted(o));
});

const completedWebfleetOrders = computed(() => {
  return (selectedVehicleOrders.value || []).filter(o => isOrderCompleted(o));
});

const getOrderDestination = (order) => {
  if (!order) return 'N/A';
  const addressParts = [order.street, order.city, order.zip, order.country].filter(p => p && String(p).trim() !== '');
  if (addressParts.length > 0) return addressParts.join(', ');
  
  if (order.destination_address_display) {
    const parsed = parseDestinationDisplay(order.destination_address_display);
    if (parsed) return parsed;
  }
  if (order.destination_site) {
    const parsed = parseDestinationDisplay(order.destination_site);
    if (parsed) return parsed;
  }
  // Consignment delivery address (resolved from linked consignment)
  if (order.delivery_address_display) {
    const parsed = parseDestinationDisplay(order.delivery_address_display);
    if (parsed) return parsed;
  }
  if (order.receiver_site_name) {
    const parsed = parseDestinationDisplay(order.receiver_site_name);
    if (parsed) return parsed;
  }
  // Route Master destination (hub/city name)
  if (order.route_destination) {
    const parsed = parseDestinationDisplay(order.route_destination);
    if (parsed) return parsed;
  }
  if (order.destination) {
    const parsed = parseDestinationDisplay(order.destination);
    if (parsed) return parsed;
  }
  if (order.orderstate_postext) return order.orderstate_postext;
  // receiver_name is a client/org name, not an address — only use as last resort
  if (order.receiver_name) {
    const parsed = parseDestinationDisplay(order.receiver_name);
    if (parsed) return parsed;
  }
  return 'N/A';
};

const getOrderSource = (order) => {
  if (!order) return '';
  if (order.source_address_display) {
    const parsed = parseDestinationDisplay(order.source_address_display);
    if (parsed) return parsed;
  }
  if (order.source_site) {
    const parsed = parseDestinationDisplay(order.source_site);
    if (parsed) return parsed;
  }
  if (order.pickup_address_display) {
    const parsed = parseDestinationDisplay(order.pickup_address_display);
    if (parsed) return parsed;
  }
  if (order.sender_site_name) {
    const parsed = parseDestinationDisplay(order.sender_site_name);
    if (parsed) return parsed;
  }
  return '';
};

const getOrderText = (order) => {
  if (!order) return '';
  if (order.ordertext && typeof order.ordertext === 'string') {
    const trimmed = order.ordertext.trim();
    if (!trimmed.startsWith('{') && !trimmed.startsWith('[') && !isRawDatabaseId(trimmed)) {
      return trimmed;
    }
  }
  if (order.instructions && !isRawDatabaseId(order.instructions)) return order.instructions;
  if (order.remarks && !isRawDatabaseId(order.remarks)) return order.remarks;
  const idStr = String(order.trip_id || order.orderid || order.name || '').trim();
  if (idStr) {
    return idStr.startsWith('HAULOOP-') ? idStr : `HAULOOP-${idStr}`;
  }
  return '';
};

const getDisplayOrderTitle = (order) => {
  if (!order) return 'ORDER';
  let idStr = String(order.orderid || order.trip_id || order.name || '').trim();
  if (idStr.startsWith('QA-') || idStr.startsWith('DV-') || idStr.startsWith('PROD-')) {
    idStr = idStr.substring(idStr.indexOf('-') + 1);
  }
  if (!idStr) return 'ORDER';
  const upper = idStr.toUpperCase();
  if (upper.startsWith('HAULOOP-')) {
    idStr = idStr.substring(8);
  }
  return idStr;
};

const getWebfleetOrderStep = (order) => {
  if (!order) return 1;
  const code = Number(order.orderstate);
  const statusStr = String(order.orderstate_status || order.manifest_status || order.status || '').toUpperCase();
  
  if (code === 401 || statusStr.includes('FINISHED') || statusStr.includes('COMPLETED') || statusStr.includes('POD') || statusStr.includes('DELIVERED')) return 4;
  if ([203, 204, 205, 207, 223, 224, 225, 227, 243, 244, 245, 247].includes(code) || statusStr.includes('WORK') || statusStr.includes('DELIVERY STARTED')) return 3;
  if ([202, 222, 242].includes(code) || statusStr.includes('ARRIVED')) return 2;
  return 1;
};

const isWithinLast7Days = (dateStr) => {
  if (!dateStr) return false;
  try {
    const d = new Date(dateStr);
    if (isNaN(d.getTime())) return true;
    const sevenDaysAgo = new Date();
    sevenDaysAgo.setDate(sevenDaysAgo.getDate() - 7);
    sevenDaysAgo.setHours(0, 0, 0, 0);
    return d >= sevenDaysAgo;
  } catch (e) {
    return true;
  }
};

const hauloopLast7DaysOrders = computed(() => {
  return (selectedVehicleOrders.value || []).filter(order => {
    const timeStr = order.orderstate_time || order.modified || order.manifest_date || order.creation;
    return isWithinLast7Days(timeStr);
  });
});

const activeHauloopOrders = computed(() => {
  return (hauloopLast7DaysOrders.value || []).filter(o => !isOrderCompleted(o));
});

const completedHauloopOrders = computed(() => {
  return (hauloopLast7DaysOrders.value || []).filter(o => isOrderCompleted(o));
});

let updateMarkersTimer = null;
const debouncedUpdateMapMarkers = () => {
  if (updateMarkersTimer) clearTimeout(updateMarkersTimer);
  updateMarkersTimer = setTimeout(() => {
    if (map && markersClusterGroup) updateMapMarkers();
  }, 250);
};

watch([activeSideTab, filteredVehicles, filteredAssets], () => { 
  debouncedUpdateMapMarkers(); 
}, { deep: true });

// Keep Leaflet map aligned after responsive panels open/close
watch([isSidebarCollapsed, showFullDetails, showFullAssetDetails, showFilters], () => {
  invalidateMapSize();
});

const processManifestsToOrders = async (manifests) => {
  if (!Array.isArray(manifests) || !manifests.length) return [];

  const allManifestNames = manifests.map(m => m.name);
  const routeMasterNames = [...new Set(manifests.map(m => m.route_master).filter(Boolean))];

  // 1. Fetch Route Masters
  let routeMasterMap = {};
  if (routeMasterNames.length > 0) {
    try {
      const rmRes = await apiClient.get(getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'frappe.client.get_list'), {
        params: {
          doctype: 'TMS Route Master',
          filters: JSON.stringify([['name', 'in', routeMasterNames]]),
          fields: JSON.stringify(['name', 'route_name', 'source_hub', 'destination_hub', 'origin_city', 'destination_city']),
          limit_page_length: 100,
          _t: Date.now()
        },
        headers: { 'Cache-Control': 'no-cache', 'Pragma': 'no-cache' }
      });
      const rmList = Array.isArray(rmRes.data?.message) ? rmRes.data.message : [];
      rmList.forEach(rm => { routeMasterMap[rm.name] = rm; });
    } catch (e) {}
  }

  // 2. Fetch Manifest Items (child rows) for these manifests
  let manifestItemsMap = {};
  if (allManifestNames.length > 0) {
    try {
      const itemRes = await apiClient.get(getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'frappe.client.get_list'), {
        params: {
          doctype: 'TMS Manifest Item',
          filters: JSON.stringify([['parent', 'in', allManifestNames]]),
          fields: JSON.stringify(['parent', 'consignment', 'status']),
          limit_page_length: 500,
          _t: Date.now()
        },
        headers: { 'Cache-Control': 'no-cache', 'Pragma': 'no-cache' }
      });
      const itemList = Array.isArray(itemRes.data?.message) ? itemRes.data.message : [];
      itemList.forEach(it => {
        if (it.parent && it.consignment) {
          if (!manifestItemsMap[it.parent]) manifestItemsMap[it.parent] = [];
          manifestItemsMap[it.parent].push(it);
        }
      });
    } catch (e) {}
  }

  // 3. Batch-fetch Consignments (both by item reference and by manifest_fk)
  const itemConsignmentNames = Object.values(manifestItemsMap).flat().map(i => i.consignment).filter(Boolean);
  let consignmentMap = {}; // name -> consignment doc
  let manifestToConsignmentsMap = {}; // manifest_name -> array of consignment docs

  if (itemConsignmentNames.length > 0) {
    try {
      const consRes = await apiClient.get(getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'frappe.client.get_list'), {
        params: {
          doctype: 'TMS Consignment',
          filters: JSON.stringify([['name', 'in', [...new Set(itemConsignmentNames)]]]),
          fields: JSON.stringify(['name', 'order_id', 'consignment_number', 'status', 'pickup_address_display', 'pickup_latitude', 'pickup_longitude', 'delivery_address_display', 'delivery_latitude', 'delivery_longitude', 'site_deliveryto', 'delivery_address_ref', 'delivery_location', 'manifest_fk', 'modified', 'actual_delivery_datetime', 'creation']),
          limit_page_length: 500,
          _t: Date.now()
        },
        headers: { 'Cache-Control': 'no-cache', 'Pragma': 'no-cache' }
      });
      const consList = Array.isArray(consRes.data?.message) ? consRes.data.message : [];
      consList.forEach(c => {
        if (c.name) consignmentMap[c.name] = c;
      });
    } catch (e) {}
  }

  if (allManifestNames.length > 0) {
    try {
      const consFkRes = await apiClient.get(getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'frappe.client.get_list'), {
        params: {
          doctype: 'TMS Consignment',
          filters: JSON.stringify([['manifest_fk', 'in', allManifestNames]]),
          fields: JSON.stringify(['name', 'order_id', 'consignment_number', 'status', 'pickup_address_display', 'pickup_latitude', 'pickup_longitude', 'delivery_address_display', 'delivery_latitude', 'delivery_longitude', 'site_deliveryto', 'delivery_address_ref', 'delivery_location', 'manifest_fk', 'modified', 'actual_delivery_datetime', 'creation']),
          limit_page_length: 500,
          _t: Date.now()
        },
        headers: { 'Cache-Control': 'no-cache', 'Pragma': 'no-cache' }
      });
      const consFkList = Array.isArray(consFkRes.data?.message) ? consFkRes.data.message : [];
      consFkList.forEach(c => {
        if (c.name) {
          consignmentMap[c.name] = c;
          if (c.manifest_fk) {
            if (!manifestToConsignmentsMap[c.manifest_fk]) manifestToConsignmentsMap[c.manifest_fk] = [];
            if (!manifestToConsignmentsMap[c.manifest_fk].some(x => x.name === c.name)) {
              manifestToConsignmentsMap[c.manifest_fk].push(c);
            }
          }
        }
      });
    } catch (e) {}
  }

  let orderList = [];

  manifests.forEach(m => {
    // Gather all linked consignments for this manifest (combining items table and manifest_fk)
    const items = manifestItemsMap[m.name] || [];
    const itemConsignments = items.map(it => consignmentMap[it.consignment]).filter(Boolean);
    const fkConsignments = manifestToConsignmentsMap[m.name] || [];
    
    // Combine and deduplicate
    const combinedConsignmentsMap = {};
    [...itemConsignments, ...fkConsignments].forEach(c => {
      if (c && c.name) combinedConsignmentsMap[c.name] = c;
    });
    const consignments = Object.values(combinedConsignmentsMap);

    const isLTL = (
      m.service_type === 'LTL' ||
      m.manifest_type === 'LTL' ||
      String(m.trip_id || m.name || '').startsWith('LTL') ||
      consignments.length > 1
    );

    if (isLTL) {
      if (consignments.length > 0) {
        // LTL Manifest (Single or Multi Order): Emit 1 order card PER CONSIGNMENT
        consignments.forEach(consData => {
          const itemMatch = items.find(it => it.consignment === consData.name);
          const consDisplayId = consData.order_id || consData.consignment_number || consData.name;
          
          const consDeliveryAddr = consData.delivery_address_display
            || consData.site_deliveryto
            || consData.delivery_address_ref
            || consData.delivery_location
            || '';

          const consStatus = ((itemMatch && itemMatch.status) || consData.status || m.manifest_status || 'PENDING').toUpperCase();

          const destText = parseDestinationDisplay(consDeliveryAddr)
            || parseDestinationDisplay(m.destination_address_display)
            || parseDestinationDisplay(m.destination_site)
            || (m.route_master ? `Route ${m.route_master}` : '')
            || `Consignment ${consDisplayId}`;

          orderList.push({
            orderid: consDisplayId,
            manifest_name: m.name,
            trip_id: m.trip_id,
            consignment_name: consData.name,
            ordertext: (m.instructions || '').trim() || destText,
            source_address_display: m.source_address_display || consData.pickup_address_display || '',
            source_site: m.source_site || consData.pickup_address_display || '',
            source_latitude: m.source_latitude || consData.pickup_latitude || null,
            source_longitude: m.source_longitude || consData.pickup_longitude || null,
            destination_address_display: consDeliveryAddr || m.destination_address_display,
            destination_site: m.destination_site,
            destination_latitude: m.destination_latitude || consData.delivery_latitude || null,
            destination_longitude: m.destination_longitude || consData.delivery_longitude || null,
            delivery_address_display: consDeliveryAddr,
            receiver_site_name: m.receiver_site_name,
            receiver_name: m.receiver_name,
            route_master: m.route_master,
            instructions: m.instructions,
            remarks: m.remarks,
            orderstate_status: consStatus,
            orderstate_time: consData.actual_delivery_datetime || consData.modified || m.modified || m.creation || '',
            orderstate: null,
            objectno: m.vehicle_no,
            is_ltl: true,
            source: 'TMS Consignment'
          });
        });
      } else {
        // Fallback for LTL manifest if no consignment object linked yet
        const bookingNo = m.trip_id || m.name;
        if (!bookingNo) return;
        const destText = parseDestinationDisplay(m.destination_address_display)
          || parseDestinationDisplay(m.destination_site)
          || (m.route_master ? `Route ${m.route_master}` : '')
          || `Manifest ${m.name}`;

        orderList.push({
          orderid: bookingNo,
          manifest_name: m.name,
          trip_id: m.trip_id,
          ordertext: (m.instructions || '').trim() || destText,
          source_address_display: m.source_address_display || '',
          source_site: m.source_site || '',
          source_latitude: m.source_latitude || null,
          source_longitude: m.source_longitude || null,
          destination_address_display: m.destination_address_display,
          destination_site: m.destination_site,
          destination_latitude: m.destination_latitude || null,
          destination_longitude: m.destination_longitude || null,
          receiver_site_name: m.receiver_site_name,
          receiver_name: m.receiver_name,
          route_master: m.route_master,
          instructions: m.instructions,
          remarks: m.remarks,
          orderstate_status: (m.manifest_status || 'PENDING').toUpperCase(),
          orderstate_time: m.modified || m.manifest_date || m.creation || '',
          orderstate: null,
          objectno: m.vehicle_no,
          is_ltl: true,
          source: 'TMS Manifest'
        });
      }
    } else {
      // FTL / Standard Manifest (1 order per manifest - untouched)
      const bookingNo = m.trip_id || (consignments[0] ? (consignments[0].order_id || consignments[0].consignment_number || consignments[0].name) : m.name);
      if (!bookingNo) return;

      const rm = m.route_master ? routeMasterMap[m.route_master] : null;
      let routeDest = '';
      if (rm) {
        routeDest = rm.destination_hub || rm.destination_city || '';
        if (!routeDest && rm.route_name && rm.route_name.includes(' to ')) {
          routeDest = rm.route_name.split(/ to /i)[1].trim();
        }
      }

      const consData = consignments[0] || {};
      const consDeliveryAddr = consData.delivery_address_display || consData.site_deliveryto || consData.delivery_address_ref || '';

      const destText = parseDestinationDisplay(m.destination_address_display)
        || parseDestinationDisplay(m.destination_site)
        || parseDestinationDisplay(consDeliveryAddr)
        || routeDest
        || parseDestinationDisplay(m.receiver_site_name)
        || parseDestinationDisplay(m.destination_location)
        || (m.route_master ? `Route ${m.route_master}` : '')
        || `Manifest ${m.name}`;

      orderList.push({
        orderid: bookingNo,
        manifest_name: m.name,
        trip_id: m.trip_id,
        ordertext: (m.instructions || '').trim() || destText,
        source_address_display: m.source_address_display || consData.pickup_address_display || '',
        source_site: m.source_site || consData.pickup_address_display || '',
        source_latitude: m.source_latitude || consData.pickup_latitude || null,
        source_longitude: m.source_longitude || consData.pickup_longitude || null,
        destination_address_display: m.destination_address_display,
        destination_site: m.destination_site,
        destination_latitude: m.destination_latitude || consData.delivery_latitude || null,
        destination_longitude: m.destination_longitude || consData.delivery_longitude || null,
        delivery_address_display: consDeliveryAddr,
        receiver_site_name: m.receiver_site_name,
        receiver_name: m.receiver_name,
        route_master: m.route_master,
        route_destination: routeDest,
        instructions: m.instructions,
        remarks: m.remarks,
        orderstate_status: (m.manifest_status || 'PENDING').toUpperCase(),
        orderstate_time: m.modified || m.manifest_date || m.creation || '',
        orderstate: null,
        objectno: m.vehicle_no,
        is_ltl: false,
        source: 'TMS Manifest'
      });
    }
  });

  return orderList;
};

const getVehicleIdentifiers = (objectNo) => {
  if (!objectNo) return [];
  const targetVeh = (vehiclesList.value || []).find(v => (
    v.vehicle_id === objectNo ||
    v.name === objectNo ||
    v.vehicle_number === objectNo ||
    v.webfleet_object_no === objectNo
  )) || (
    selectedVehicle.value && (
      selectedVehicle.value.vehicle_id === objectNo ||
      selectedVehicle.value.name === objectNo ||
      selectedVehicle.value.vehicle_number === objectNo ||
      selectedVehicle.value.webfleet_object_no === objectNo
    ) ? selectedVehicle.value : null
  ) || {};

  const m = (selectedVehicleMasterDetails.value && (
    selectedVehicleMasterDetails.value.name === objectNo ||
    selectedVehicleMasterDetails.value.vehicle_number === objectNo ||
    selectedVehicleMasterDetails.value.webfleet_object_no === objectNo ||
    selectedVehicleMasterDetails.value.vehicle?.name === objectNo ||
    selectedVehicleMasterDetails.value.vehicle?.vehicle_number === objectNo ||
    selectedVehicleMasterDetails.value.vehicle?.vehicle_id === objectNo ||
    (targetVeh.name && (selectedVehicleMasterDetails.value.name === targetVeh.name || selectedVehicleMasterDetails.value.vehicle?.name === targetVeh.name)) ||
    (targetVeh.vehicle_number && (selectedVehicleMasterDetails.value.vehicle_number === targetVeh.vehicle_number || selectedVehicleMasterDetails.value.vehicle?.vehicle_number === targetVeh.vehicle_number))
  )) ? (selectedVehicleMasterDetails.value.vehicle || selectedVehicleMasterDetails.value) : {};

  const set = new Set();
  [
    objectNo,
    targetVeh.name,
    targetVeh.vehicle_number,
    targetVeh.vehicle_name,
    targetVeh.vehicle_id,
    targetVeh.webfleet_object_name,
    targetVeh.webfleet_object_no,
    m.name,
    m.vehicle_number,
    m.vehicle_name,
    m.webfleet_object_name,
    m.webfleet_object_no
  ].forEach(item => {
    if (item && String(item).trim()) {
      const str = String(item).trim();
      set.add(str);
      set.add(str.toLowerCase());
      set.add(str.toUpperCase());
    }
  });

  return [...set];
};

const loadAwsTelemetryFast = async (vehicleId, isBackgroundUpdate = false) => {
  if (!vehicleId) return;

  const thisRequestId = ++activeTelemetryRequestId;

  // Resolve target vehicle strictly matching vehicleId
  const targetVeh = vehiclesList.value.find(v => (v.vehicle_id === vehicleId || v.name === vehicleId || v.vehicle_number === vehicleId || v.webfleet_object_no === vehicleId)) || selectedVehicle.value;
  if (!targetVeh) return;

  // Initial fast preview from cached vehicle properties on first click
  if (!isBackgroundUpdate) {
    let cachedTpms = [];
    if (targetVeh.tpms_data_json) {
      try {
        const parsed = typeof targetVeh.tpms_data_json === 'string'
          ? JSON.parse(targetVeh.tpms_data_json)
          : targetVeh.tpms_data_json;
        cachedTpms = Array.isArray(parsed) ? parsed : (parsed?.tpms || []);
      } catch (e) {
        console.warn("Could not parse tpms_data_json:", e);
      }
    } else if (targetVeh.telemetry_data_json) {
      try {
        const parsed = typeof targetVeh.telemetry_data_json === 'string'
          ? JSON.parse(targetVeh.telemetry_data_json)
          : targetVeh.telemetry_data_json;
        cachedTpms = parsed?.tpms || parsed?.metrics?.tpms || [];
      } catch (e) {
        console.warn("Could not parse telemetry_data_json:", e);
      }
    }
    // Clean initial state strictly from targetVeh (never spread previous vehicle's liveTelemetry!)
    liveTelemetry.value = {
      lat: targetVeh.latitude,
      lng: targetVeh.longitude,
      speed: targetVeh.speed || 0,
      heading: targetVeh.bearing || targetVeh.heading || 0,
      ignition: targetVeh.ignition || 0,
      battery: targetVeh.device_battery,
      fuel_level_liters: targetVeh.fuel_level_liters ?? null,
      fuel_level_percent: targetVeh.fuel_level_percent ?? targetVeh.fuel_level ?? null,
      fuel_temp: targetVeh.fuel_temp ?? null,
      fuel_sensor_battery: targetVeh.fuel_sensor_battery ?? null,
      reefer_fuel_level_liters: targetVeh.reefer_fuel_level_liters ?? null,
      reefer_fuel_level_percent: targetVeh.reefer_fuel_level_percent ?? null,
      reefer_fuel_temp: targetVeh.reefer_fuel_temp ?? null,
      dallas_temperature_c: targetVeh.dallas_temperature_c ?? null,
      dallas_sensor_id: targetVeh.dallas_sensor_id ?? null,
      external_voltage: targetVeh.external_voltage ?? null,
      battery_voltage: targetVeh.battery_voltage ?? null,
      tpms: cachedTpms
    };
    selectedVehicleAwsAddress.value = targetVeh.area || targetVeh.address || getVehicleLocationText(targetVeh) || 'Fetching address...';
  }

  // Webfleet vehicles obtain telemetry directly from Webfleet sync/VMT; do not query AWS IoT
  if (isVehicleWebfleet(targetVeh)) {
    return;
  }

  const targetImei = targetVeh.gps_device_id || targetVeh.imei;

  try {
    const params = { vehicle_id: vehicleId, _t: Date.now() };
    if (targetImei) params.imei = targetImei;

    const liveMethod = isVamosysVehicle(targetVeh)
      ? 'cargoa_transport.api.vamosys_api.get_live_telemetry'
      : 'cargoa_transport.api.timescale_telemetry.get_live_telemetry';
    const awsRes = await apiClient.get(getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, liveMethod), {
      params,
      headers: { 'Cache-Control': 'no-cache', 'Pragma': 'no-cache' }
    });

    // ── GUARD 1: Discard stale out-of-order responses ──
    if (thisRequestId !== activeTelemetryRequestId) {
      return;
    }

    // ── GUARD 2: Discard if user switched to another vehicle or closed modal ──
    if (!selectedVehicle.value || (selectedVehicle.value.vehicle_id !== vehicleId && selectedVehicle.value.name !== vehicleId && selectedVehicle.value.vehicle_number !== vehicleId)) {
      return;
    }

    // ── GUARD 3: Validate response vehicle attribution against target ──
    const respVehicleId = awsRes.data?.message?.vehicle_id || awsRes.data?.vehicle_id;
    if (respVehicleId) {
      const vNorm = String(respVehicleId).toUpperCase();
      const tNorm1 = String(targetVeh.vehicle_number || '').toUpperCase();
      const tNorm2 = String(targetVeh.name || '').toUpperCase();
      const tNorm3 = String(targetVeh.vehicle_id || '').toUpperCase();
      if (vNorm !== tNorm1 && vNorm !== tNorm2 && vNorm !== tNorm3) {
        console.warn(`[Telemetry Guard] Discarded mismatched response for ${respVehicleId}, currently viewing ${vehicleId}`);
        return;
      }
    }

    if (awsRes.data?.message?.status === 'success' && awsRes.data.message.data?.data) {
      const incoming = awsRes.data.message.data.data;
      
      const lat = parseFloat(incoming.lat);
      const lng = parseFloat(incoming.lng);

      // Cleanly construct new telemetry — DO NOT spread old liveTelemetry to avoid cross-vehicle pollution
      liveTelemetry.value = {
        lat: (!isNaN(lat) && lat !== 0) ? lat : targetVeh.latitude,
        lng: (!isNaN(lng) && lng !== 0) ? lng : targetVeh.longitude,
        speed: incoming.speed !== undefined && incoming.speed !== null ? incoming.speed : (targetVeh.speed || 0),
        heading: incoming.heading !== undefined && incoming.heading !== null ? incoming.heading : (targetVeh.bearing || targetVeh.heading || 0),
        ignition: incoming.ignition !== undefined && incoming.ignition !== null ? incoming.ignition : (targetVeh.ignition || 0),
        battery: incoming.battery !== undefined && incoming.battery !== null ? incoming.battery : targetVeh.device_battery,
        fuel_level_liters: incoming.fuel_level_liters ?? null,
        fuel_level_percent: incoming.fuel_level_percent ?? null,
        fuel_temp: incoming.fuel_temp ?? null,
        fuel_sensor_battery: incoming.fuel_sensor_battery ?? null,
        reefer_fuel_level_liters: incoming.reefer_fuel_level_liters ?? null,
        reefer_fuel_level_percent: incoming.reefer_fuel_level_percent ?? null,
        reefer_fuel_temp: incoming.reefer_fuel_temp ?? null,
        dallas_temperature_c: incoming.dallas_temperature_c ?? null,
        dallas_sensor_id: incoming.dallas_sensor_id || null,
        external_voltage: incoming.external_voltage ?? null,
        battery_voltage: incoming.battery_voltage ?? null,
        tpms: (incoming.tpms && incoming.tpms.length > 0) ? incoming.tpms : (liveTelemetry.value?.tpms || [])
      };

      if (selectedVehicle.value) {
        selectedVehicle.value.tpms = liveTelemetry.value.tpms;
        if (!isNaN(lat) && !isNaN(lng) && lat !== 0 && lng !== 0) {
          selectedVehicle.value.latitude = lat;
          selectedVehicle.value.longitude = lng;
        }
        if (incoming.ignition !== undefined && incoming.ignition !== null) {
          selectedVehicle.value.ignition = incoming.ignition;
        }
        if (incoming.speed !== undefined && incoming.speed !== null) {
          selectedVehicle.value.speed = incoming.speed;
        }
        selectedVehicle.value.fuel_level_liters = incoming.fuel_level_liters ?? null;
        selectedVehicle.value.fuel_level = incoming.fuel_level_percent ?? null;
        selectedVehicle.value.fuel_level_percent = incoming.fuel_level_percent ?? null;
        selectedVehicle.value.fuel_temp = incoming.fuel_temp ?? null;
        selectedVehicle.value.reefer_fuel_level_liters = incoming.reefer_fuel_level_liters ?? null;
        selectedVehicle.value.reefer_fuel_level_percent = incoming.reefer_fuel_level_percent ?? null;
        selectedVehicle.value.reefer_fuel_temp = incoming.reefer_fuel_temp ?? null;
        selectedVehicle.value.dallas_temperature_c = incoming.dallas_temperature_c ?? null;
        selectedVehicle.value.dallas_sensor_id = incoming.dallas_sensor_id || null;
        if (incoming.external_voltage !== undefined && incoming.external_voltage !== null) {
          selectedVehicle.value.external_voltage = incoming.external_voltage;
        }
        if (incoming.battery_voltage !== undefined && incoming.battery_voltage !== null) {
          selectedVehicle.value.battery_voltage = incoming.battery_voltage;
        }
        if (isVamosysVehicle(selectedVehicle.value)) {
          selectedVehicle.value.odometer = incoming.odometer ?? null;
        }

        // Also apply to vehiclesList so background refresh doesn't overwrite it with stale DB data
        const vListInstance = vehiclesList.value.find(v => v.vehicle_id === selectedVehicle.value.vehicle_id);
        if (vListInstance && vListInstance !== selectedVehicle.value) {
          if (!isNaN(lat) && !isNaN(lng) && lat !== 0 && lng !== 0) {
            vListInstance.latitude = lat;
            vListInstance.longitude = lng;
          }
          if (incoming.ignition !== undefined && incoming.ignition !== null) vListInstance.ignition = incoming.ignition;
          if (incoming.speed !== undefined && incoming.speed !== null) vListInstance.speed = incoming.speed;
          vListInstance.fuel_level_liters = incoming.fuel_level_liters ?? null;
          vListInstance.fuel_level = incoming.fuel_level_percent ?? null;
          vListInstance.fuel_level_percent = incoming.fuel_level_percent ?? null;
          vListInstance.fuel_temp = incoming.fuel_temp ?? null;
          vListInstance.reefer_fuel_level_liters = incoming.reefer_fuel_level_liters ?? null;
          vListInstance.reefer_fuel_level_percent = incoming.reefer_fuel_level_percent ?? null;
          vListInstance.reefer_fuel_temp = incoming.reefer_fuel_temp ?? null;
          vListInstance.dallas_temperature_c = incoming.dallas_temperature_c ?? null;
          vListInstance.dallas_sensor_id = incoming.dallas_sensor_id || null;
        }
        const incomingAddr = incoming.area || incoming.address || 
                             awsRes.data?.message?.area || awsRes.data?.message?.address || 
                             awsRes.data?.area || awsRes.data?.address;
        if (incomingAddr && !incomingAddr.toLowerCase().includes('registry record') && !/^[-+]?\d+(\.\d+)?,\s*[-+]?\d+(\.\d+)?$/.test(incomingAddr.trim())) {
          selectedVehicleAwsAddress.value = incomingAddr;
          if (selectedVehicle.value) selectedVehicle.value.area = incomingAddr;
          if (vListInstance) vListInstance.area = incomingAddr;
        }
      }

      const isCoordOnly = selectedVehicleAwsAddress.value && /^[-+]?\d+(\.\d+)?,\s*[-+]?\d+(\.\d+)?$/.test(selectedVehicleAwsAddress.value.trim());
      if (!selectedVehicleAwsAddress.value || selectedVehicleAwsAddress.value === 'Fetching address...' || selectedVehicleAwsAddress.value === 'Address not found' || isCoordOnly) {
        const fallbackAddr = getVehicleLocationText(selectedVehicle.value) || '';
        if (fallbackAddr) {
          selectedVehicleAwsAddress.value = fallbackAddr;
        } else if (!isNaN(lat) && !isNaN(lng) && lat !== 0 && lng !== 0) {
          const geoUrl = getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.google_maps.reverse_geocode');
          apiClient.get(geoUrl, { params: { latitude: lat, longitude: lng } })
            .then(res => {
              if (thisRequestId !== activeTelemetryRequestId) return;
              const resolved = res.data?.message?.formatted_address;
              if (resolved && !/^[-+]?\d+(\.\d+)?,\s*[-+]?\d+(\.\d+)?$/.test(resolved.trim())) {
                selectedVehicleAwsAddress.value = resolved;
                if (selectedVehicle.value) selectedVehicle.value.area = resolved;
                if (vListInstance) vListInstance.area = resolved;
              }
            })
            .catch(() => {
              // Fail safely without overwriting with raw numbers
            });
        }
      }
    }
  } catch (e) {
    if (thisRequestId === activeTelemetryRequestId) {
      console.warn('Failed to load AWS telemetry fast path', e);
      const fallbackAddr = getVehicleLocationText(selectedVehicle.value) || targetVeh.area || targetVeh.address || '';
      if (fallbackAddr) {
        selectedVehicleAwsAddress.value = fallbackAddr;
      } else if (!selectedVehicleAwsAddress.value || selectedVehicleAwsAddress.value === 'Fetching address...') {
        selectedVehicleAwsAddress.value = '';
      }
    }
  }
};

let inFlightAwsTripKey = null;

const loadAwsTripHistoryFast = async (vehicleId) => {
  if (!vehicleId) return;
  if (isVehicleWebfleet(selectedVehicle.value)) {
    awsTrips.value = [];
    return;
  }
  
  if (!tripHistoryDate.value) {
    tripHistoryDate.value = new Date();
  }

  const targetVeh = vehiclesList.value.find(v => (v.vehicle_id === vehicleId || v.name === vehicleId || v.vehicle_number === vehicleId || v.webfleet_object_no === vehicleId)) || selectedVehicle.value;
  let imei = targetVeh?.gps_device_id || targetVeh?.imei || selectedVehicle.value?.gps_device_id || selectedVehicle.value?.imei || selectedVehicleMasterDetails.value?.vehicle?.gps_device_id;
  
  // Format date or date range as YYYY-MM-DD
  let dateFromStr = null;
  let dateToStr = null;
  let dateStr = null;

  if (Array.isArray(tripHistoryDate.value)) {
    const d1 = tripHistoryDate.value[0];
    const d2 = tripHistoryDate.value[1] || d1;
    if (d1) {
      const y1 = d1.getFullYear();
      const m1 = String(d1.getMonth() + 1).padStart(2, '0');
      const day1 = String(d1.getDate()).padStart(2, '0');
      dateFromStr = `${y1}-${m1}-${day1}`;
    }
    if (d2) {
      const y2 = d2.getFullYear();
      const m2 = String(d2.getMonth() + 1).padStart(2, '0');
      const day2 = String(d2.getDate()).padStart(2, '0');
      dateToStr = `${y2}-${m2}-${day2}`;
    }
    dateStr = dateFromStr;
  } else {
    let dateObj = tripHistoryDate.value instanceof Date ? tripHistoryDate.value : new Date(tripHistoryDate.value);
    if (isNaN(dateObj.getTime())) {
      dateObj = new Date();
      tripHistoryDate.value = dateObj;
    }
    const year = dateObj.getFullYear();
    const month = String(dateObj.getMonth() + 1).padStart(2, '0');
    const day = String(dateObj.getDate()).padStart(2, '0');
    dateStr = `${year}-${month}-${day}`;
  }

  const currentReqKey = `${imei || vehicleId}_${dateFromStr || dateStr}_${dateToStr || ''}`;
  if (inFlightAwsTripKey === currentReqKey) {
    return;
  }
  inFlightAwsTripKey = currentReqKey;
  
  try {
    isAwsTripsLoading.value = true;
    awsTrips.value = [];
    
    const params = { _t: Date.now() };
    if (imei) params.imei = imei;
    if (vehicleId) params.vehicle_id = vehicleId;
    if (dateFromStr && dateToStr) {
      params.date_from = dateFromStr;
      params.date_to = dateToStr;
    } else {
      params.date = dateStr;
    }

    const tripMethod = isVamosysVehicle(targetVeh)
      ? 'cargoa_transport.api.vamosys_api.get_trip_history'
      : 'cargoa_transport.api.timescale_telemetry.get_trip_history';

    const awsRes = await apiClient.get(getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, tripMethod), {
      params,
      headers: { 'Cache-Control': 'no-cache', 'Pragma': 'no-cache' }
    });
    if (awsRes.data?.message?.status === 'success' && Array.isArray(awsRes.data.message.data?.trips)) {
      awsTrips.value = awsRes.data.message.data.trips.filter(t => {
        const d = Number(t.total_distance_km || t.distance_km || 0);
        const maxS = Number(t.max_speed_kmh || 0);
        return d >= 0.15 && maxS >= 5.0 && (d >= 0.3 || maxS >= 10.0);
      });
    }
  } catch (e) {
    console.warn('Failed to load AWS trip history', e);
  } finally {
    isAwsTripsLoading.value = false;
    inFlightAwsTripKey = null;
  }
};

// Webfleet trips for the selected Track History date (Telemetry Trip rows filtered by trip end date).
let activeWebfleetTripsRequestId = 0;
const loadWebfleetTripHistory = async (vehicleId) => {
  if (!vehicleId || !isVehicleWebfleet(selectedVehicle.value)) return;
  if (!tripHistoryDate.value) tripHistoryDate.value = new Date();
  const picked = Array.isArray(tripHistoryDate.value) ? tripHistoryDate.value[0] : tripHistoryDate.value;
  const dateStr = toTripDateKey(picked);
  const reqId = ++activeWebfleetTripsRequestId;

  isWebfleetTripsLoading.value = true;
  selectedVehicleTrips.value = [];
  try {
    const res = await apiClient.get(getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.webfleet_trip.get_webfleet_trip_list'), {
      params: { objectno: vehicleId, fromdate: dateStr, todate: dateStr, _t: Date.now() },
      headers: { 'Cache-Control': 'no-cache', 'Pragma': 'no-cache' }
    });
    if (reqId !== activeWebfleetTripsRequestId) return;
    const msg = res.data?.message;
    let trips = [];
    if (Array.isArray(msg)) trips = msg;
    else if (msg?.success) trips = msg.data || msg.trips || [];
    selectedVehicleTrips.value = trips;
  } catch (e) {
    if (reqId === activeWebfleetTripsRequestId) {
      console.warn('Failed to load Webfleet trip history', e);
      selectedVehicleTrips.value = [];
    }
  } finally {
    if (reqId === activeWebfleetTripsRequestId) isWebfleetTripsLoading.value = false;
  }
};

let activeDbOrdersRequestId = 0;
let activeVehicleDetailsRequestId = 0;

const loadDbOrdersFast = async (vehicleId) => {
  if (!vehicleId) return;
  const thisOrdersReqId = ++activeDbOrdersRequestId;
  selectedVehicleOrders.value = [];
  try {
    const objectNo = vehicleId;
    const vehicleIds = getVehicleIdentifiers(objectNo);
    const res = await apiClient.get(getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'frappe.client.get_list'), {
      params: {
        doctype: 'TMS Manifest',
        filters: JSON.stringify([['vehicle_no', 'in', vehicleIds]]),
        fields: JSON.stringify(['name', 'trip_id', 'manifest_number', 'manifest_status', 'manifest_type', 'source_site', 'source_address_display', 'source_latitude', 'source_longitude', 'destination_address_display', 'destination_location', 'destination_site', 'destination_latitude', 'destination_longitude', 'receiver_site_name', 'receiver_name', 'route_master', 'instructions', 'remarks', 'modified', 'manifest_date', 'creation', 'vehicle_no']),
        order_by: 'creation desc',
        limit_page_length: 50,
        _t: Date.now()
      },
      headers: { 'Cache-Control': 'no-cache', 'Pragma': 'no-cache' }
    });

    if (thisOrdersReqId !== activeDbOrdersRequestId) return;

    // Guard against race condition: check if current vehicleId matches the selected vehicle
    const currentVehId = selectedVehicle.value?.vehicle_id || selectedVehicle.value?.name || selectedVehicle.value?.vehicle_number;
    if (currentVehId !== vehicleId && !vehicleIds.includes(currentVehId)) {
      return; // Discard stale response
    }

    const manifests = Array.isArray(res.data?.message) ? res.data.message : [];
    if (!manifests.length) {
      if (thisOrdersReqId === activeDbOrdersRequestId) {
        selectedVehicleOrders.value = [];
      }
      return;
    }

    const dbOrders = await processManifestsToOrders(manifests);

    if (thisOrdersReqId !== activeDbOrdersRequestId) return;

    // Again guard against race condition
    const currentVehIdAfter = selectedVehicle.value?.vehicle_id || selectedVehicle.value?.name || selectedVehicle.value?.vehicle_number;
    if (currentVehIdAfter !== vehicleId && !vehicleIds.includes(currentVehIdAfter)) {
      return; // Discard stale response
    }

    // Populate immediately (< 50ms)
    selectedVehicleOrders.value = dbOrders;

    if (manifests.length > 0 && selectedVehicle.value) {
      const activeM = manifests.find(m => ['TRIP STARTED', 'IN TRANSIT', 'DISPATCHED'].includes((m.manifest_status || '').toUpperCase())) || manifests[0];
      selectedVehicle.value.manifest_status = activeM.manifest_status;
      selectedVehicle.value.trip_status = activeM.manifest_status;
      selectedVehicle.value.manifest_name = activeM.name;
      selectedVehicle.value.trip_id = activeM.trip_id;
    }
  } catch (e) {
    console.warn("Fast DB orders load error:", e);
  }
};

/* ---------------- API ACTIONS ---------------- */

const fetchSelectedVehicleDetails = async (vehicleId) => {
  if (!vehicleId) return;
  const thisDetailsReqId = ++activeVehicleDetailsRequestId;
  historyVehicleId.value = vehicleId;
  
  clearRouteLayer();
  const hasExistingNotifs = selectedVehicleNotifications.value && selectedVehicleNotifications.value.length > 0;
  resetSelectedVehicleState(hasExistingNotifs);
  activePositionSubTab.value = isVehicleWebfleet(selectedVehicle.value) ? 'webfleet' : 'aws';

  // Fast-path: Load DB orders instantly (< 50ms) in parallel without waiting for slow Webfleet/S3 telemetry calls
  loadDbOrdersFast(vehicleId);
  
  // Fast-path: If Hauloop/GPS vehicle, load AWS Telemetry and trip history rapidly
  if (!isVehicleWebfleet(selectedVehicle.value)) {
    loadAwsTelemetryFast(vehicleId);
    loadAwsTripHistoryFast(vehicleId);

    if (awsLiveInterval.value) {
      clearInterval(awsLiveInterval.value);
      awsLiveInterval.value = null;
    }
    awsLiveInterval.value = setInterval(() => {
      if (selectedVehicle.value && (selectedVehicle.value.name === vehicleId || selectedVehicle.value.vehicle_number === vehicleId || selectedVehicle.value.vehicle_id === vehicleId || selectedVehicle.value.webfleet_object_no === vehicleId)) {
        loadAwsTelemetryFast(vehicleId, true);
      } else {
        if (awsLiveInterval.value) {
          clearInterval(awsLiveInterval.value);
          awsLiveInterval.value = null;
        }
      }
    }, 10000);
  } else {
    // If Webfleet vehicle selected, ensure any previous AWS interval is stopped
    if (awsLiveInterval.value) {
      clearInterval(awsLiveInterval.value);
      awsLiveInterval.value = null;
    }
    // Trip history for the selected Track History date
    loadWebfleetTripHistory(vehicleId);
  }

  try {
    const objectNo = vehicleId;
    const rangeFrom = `${orderDateFrom.value}T00:00:00`;
    const rangeTo = `${orderDateTo.value}T23:59:59`;

    const targetVeh = vehiclesList.value.find(v => (v.vehicle_id === vehicleId || v.name === vehicleId || v.vehicle_number === vehicleId || v.webfleet_object_no === vehicleId)) || selectedVehicle.value;
    const hasElock = !!(targetVeh?.elock_device_id || selectedVehicle.value?.elock_device_id || selectedVehicleMasterDetails.value?.vehicle?.elock_device_id);
    const hasCamera = !!(targetVeh?.has_camera || targetVeh?.camera_id || selectedVehicle.value?.has_camera || selectedVehicle.value?.camera_id || selectedVehicleMasterDetails.value?.vehicle?.camera_id);

    const results = await Promise.allSettled([
      // 0. Webfleet Trips — loaded separately by loadWebfleetTripHistory (date-filtered); slot kept so indexes below stay stable
      Promise.resolve(null),
      // 1. Notifications (unchanged)
      apiClient.post(getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.webfleet_trip.running_notification'), { msgclass: 0, objectno: objectNo }, {
        headers: { 'Cache-Control': 'no-cache', 'Pragma': 'no-cache' }
      }),
      // 2. Camera (unchanged)
      apiClient.get(getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.webfleet_trip.camera_status'), { 
        params: { msgclass: 0, objectno: objectNo, _t: Date.now() },
        headers: { 'Cache-Control': 'no-cache', 'Pragma': 'no-cache' }
      }),
      // 3. Orders (Webfleet API orders if toggle is ON, otherwise skip to load from DB)
      useWebfleetApiOrders.value 
        ? apiClient.get(getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.webfleet_order.get_webfleet_orders'), { 
            params: ((selectedVehicle.value?.source || '').toUpperCase() === 'WEBFLEET' || !!selectedVehicle.value?.webfleet_object_no)
              ? { objectno: objectNo, range_pattern: 'd-30', useISO8601: true, _t: Date.now() }
              : { objectno: objectNo, range_pattern: 'ud', rangefrom_string: rangeFrom, rangeto_string: rangeTo, useISO8601: true, _t: Date.now() },
            headers: { 'Cache-Control': 'no-cache', 'Pragma': 'no-cache' }
          })
        : Promise.resolve({ data: { message: { success: true, orders: [] } } }),
      // 4. Master Data (unchanged)
      apiClient.get(getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.vehicle.get_vehicle_with_webfleet'), { 
        params: { objectno: objectNo, _t: Date.now() },
        headers: { 'Cache-Control': 'no-cache', 'Pragma': 'no-cache' }
      }),
      // *** 5. GPS Device Trip History — fetching all recent trips securely ***
      apiClient.get(getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.timescale_telemetry.get_trip_list'), { 
        params: { 
          objectno: objectNo,
          _t: Date.now()
        },
        headers: { 'Cache-Control': 'no-cache', 'Pragma': 'no-cache' }
      }),
      // *** 6. eLock Live Status (skipped if vehicle has no eLock) ***
      hasElock
        ? apiClient.get(getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.timescale_telemetry.get_elock_status'), { 
            params: { 
              objectno: objectNo,
              _t: Date.now()
            },
            headers: { 'Cache-Control': 'no-cache', 'Pragma': 'no-cache' }
          })
        : Promise.resolve({ data: { message: { success: true, elock: null } } }),
      // *** 7. eLock Event History (skipped if vehicle has no eLock) ***
      hasElock
        ? apiClient.get(getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.timescale_telemetry.get_elock_events'), { 
            params: { 
              objectno: objectNo,
              limit: 10,
              _t: Date.now()
            },
            headers: { 'Cache-Control': 'no-cache', 'Pragma': 'no-cache' }
          })
        : Promise.resolve({ data: { message: { success: true, data: [] } } }),
      // *** 8. eLock Alarms (skipped if vehicle has no eLock) ***
      hasElock
        ? apiClient.get(getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.timescale_telemetry.get_elock_alarms'), { 
            params: { 
              objectno: objectNo,
              _t: Date.now()
            },
            headers: { 'Cache-Control': 'no-cache', 'Pragma': 'no-cache' }
          })
        : Promise.resolve({ data: { message: { success: true, data: [] } } }),
      // *** 9. Vehicle Events (fuel_theft, harsh_braking, overspeed, etc.) ***
      apiClient.get(getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.timescale_telemetry.get_vehicle_events'), { 
        params: { 
          objectno: objectNo,
          limit: 20,
          _t: Date.now()
        },
        headers: { 'Cache-Control': 'no-cache', 'Pragma': 'no-cache' }
      }),
      // *** 10. Live Odometer & Engine Hours ***
      apiClient.get(getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.vehicle_movement_tracking.sync_vehicle_odometer_engine_hours_from_webfleet'), {
        params: { objectno: objectNo, _t: Date.now() },
        headers: { 'Cache-Control': 'no-cache', 'Pragma': 'no-cache' }
      }),
      // *** 11. Camera Alerts (skipped if vehicle has no camera) ***
      hasCamera
        ? apiClient.get(getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.timescale_telemetry.get_cam_alerts'), {
            params: { objectno: objectNo, limit: 20, _t: Date.now() },
            headers: { 'Cache-Control': 'no-cache', 'Pragma': 'no-cache' }
          })
        : Promise.resolve({ data: { message: { success: true, data: [] } } }),
      // *** 12. CamGPS Telemetry (skipped if vehicle has no camera) ***
      hasCamera
        ? apiClient.get(getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.timescale_telemetry.get_cam_gps_status'), {
            params: { objectno: objectNo, _t: Date.now() },
            headers: { 'Cache-Control': 'no-cache', 'Pragma': 'no-cache' }
          })
        : Promise.resolve({ data: { message: { success: true, data: null } } }),
      // *** 13. Local TMS Manifest Orders (For HAULOOP and non-Webfleet orders) ***
      apiClient.get(getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'frappe.client.get_list'), {
        params: {
          doctype: 'TMS Manifest',
          filters: JSON.stringify([['vehicle_no', 'in', getVehicleIdentifiers(objectNo)]]),
          fields: JSON.stringify(['name', 'trip_id', 'manifest_number', 'manifest_status', 'manifest_type', 'source_site', 'source_address_display', 'source_latitude', 'source_longitude', 'destination_address_display', 'destination_location', 'destination_site', 'destination_latitude', 'destination_longitude', 'receiver_site_name', 'receiver_name', 'route_master', 'instructions', 'remarks', 'modified', 'manifest_date', 'creation', 'vehicle_no']),
          order_by: 'creation desc',
          limit_page_length: 50,
          _t: Date.now()
        },
        headers: { 'Cache-Control': 'no-cache', 'Pragma': 'no-cache' }
      })
    ]);

    // ── GUARD: Discard out-of-order responses if user switched vehicles ──
    if (thisDetailsReqId !== activeVehicleDetailsRequestId) {
      return;
    }
    const currentVeh = selectedVehicle.value;
    if (!currentVeh || (
      currentVeh.vehicle_id !== vehicleId &&
      currentVeh.name !== vehicleId &&
      currentVeh.vehicle_number !== vehicleId &&
      currentVeh.webfleet_object_no !== vehicleId
    )) {
      return;
    }

    // 1. Notifications
    let baseNotifications = [];
    try {
      if (results[1].status === 'fulfilled' && results[1].value.data?.message?.success) {
        baseNotifications = results[1].value.data.message.notifications || [];
      } else {
        baseNotifications = selectedVehicleNotifications.value.filter(n => !n.is_elock_alarm && !n.is_vehicle_event);
      }
    } catch (e) { 
      console.warn("Notifications parse error:", e);
      baseNotifications = selectedVehicleNotifications.value.filter(n => !n.is_elock_alarm && !n.is_vehicle_event);
    }

    // 2. Camera
    try {
      if (results[2].status === 'fulfilled' && results[2].value.data?.message?.success) {
        const msg = results[2].value.data.message;
        const camVehicles = Array.isArray(msg.vehicles) ? msg.vehicles : [];
        selectedVehicleCamera.value = camVehicles.find(v => v.objectno === objectNo) || camVehicles[0] || null;
      }
    } catch (e) { console.warn("Camera parse error:", e); }

    // 3. Orders (Merging Webfleet API orders and local TMS Manifest orders)
    let combinedOrders = [];
    const existingOrderIds = new Set();

    try {
      if (results[3].status === 'fulfilled' && results[3].value.data?.message?.success) {
        const wfOrders = results[3].value.data.message.orders || [];
        wfOrders.forEach(o => {
          if (o.orderid) existingOrderIds.add(String(o.orderid).trim());
          combinedOrders.push(o);
        });
      }
    } catch (e) { console.warn("Webfleet orders parse error:", e); }

    try {
      if (results[13]?.status === 'fulfilled') {
        const manifests = Array.isArray(results[13].value.data?.message) ? results[13].value.data.message : [];
        const manifestOrders = await processManifestsToOrders(manifests);

        // Build a map of order address and status data for enriching Webfleet orders
        const orderAddressMap = {};
        manifestOrders.forEach(o => {
          const entry = {
            orderstate_status: o.orderstate_status,
            destination_address_display: o.destination_address_display,
            destination_site: o.destination_site,
            delivery_address_display: o.delivery_address_display,
            receiver_site_name: o.receiver_site_name,
            receiver_name: o.receiver_name,
            route_destination: o.route_destination,
            orderstate_time: o.orderstate_time
          };
          const mainKey = String(o.orderid).trim();
          orderAddressMap[mainKey] = entry;
          if (o.manifest_name) orderAddressMap[String(o.manifest_name).trim()] = entry;
          if (o.trip_id) orderAddressMap[String(o.trip_id).trim()] = entry;
          if (o.consignment_name) orderAddressMap[String(o.consignment_name).trim()] = entry;
        });

        // Enrich existing Webfleet orders with TMS DB status and address data
        combinedOrders.forEach(o => {
          const key = String(o.orderid || '').trim();
          const mAddr = orderAddressMap[key];
          if (mAddr) {
            if (mAddr.orderstate_status) {
              o.orderstate_status = mAddr.orderstate_status;
              o.orderstate = null; // Clear raw Webfleet numeric code so DB status takes precedence
            }
            if (!o.destination_address_display) o.destination_address_display = mAddr.destination_address_display;
            if (!o.destination_site) o.destination_site = mAddr.destination_site;
            if (!o.delivery_address_display) o.delivery_address_display = mAddr.delivery_address_display;
            if (!o.receiver_site_name) o.receiver_site_name = mAddr.receiver_site_name;
            if (!o.receiver_name) o.receiver_name = mAddr.receiver_name;
            if (!o.route_destination) o.route_destination = mAddr.route_destination;
          }
        });

        manifestOrders.forEach(o => {
          const key = String(o.orderid).trim();
          if (!key || existingOrderIds.has(key)) return;
          existingOrderIds.add(key);
          if (o.manifest_name) existingOrderIds.add(String(o.manifest_name).trim());

          combinedOrders.push(o);
        });
      }
    } catch (e) { console.warn("TMS Manifest orders parse error:", e); }

    // Guard against race conditions when user switches vehicles rapidly
    const currentVehIdAtEnd = selectedVehicle.value?.vehicle_id || selectedVehicle.value?.name || selectedVehicle.value?.vehicle_number;
    const vehicleIds = getVehicleIdentifiers(objectNo);
    if (currentVehIdAtEnd === vehicleId || vehicleIds.includes(currentVehIdAtEnd)) {
      selectedVehicleOrders.value = combinedOrders;
    }

    // 4. Master Data
    try {
      if (results[4].status === 'fulfilled' && results[4].value.data?.message?.success) {
        selectedVehicleMasterDetails.value = results[4].value.data.message;
        const masterMsg = results[4].value.data.message;
        if (masterMsg.vehicle && selectedVehicle.value && (
          selectedVehicle.value.vehicle_id === vehicleId ||
          selectedVehicle.value.name === vehicleId ||
          selectedVehicle.value.vehicle_number === vehicleId
        )) {
          selectedVehicle.value = { ...selectedVehicle.value, ...masterMsg.vehicle };
        }
      }
    } catch (e) { console.warn("Master data parse error:", e); }

    // 5. GPS Device Trip History
    try {
      if (results[5].status === 'fulfilled' && results[5].value.data?.message?.success) {
        selectedVehicleGpsTrips.value = results[5].value.data.message.data || [];
      } else {
        selectedVehicleGpsTrips.value = [];
      }
    } catch (e) { 
      console.warn("GPS trip parse error:", e); 
      selectedVehicleGpsTrips.value = [];
    }

    // 6. eLock Live Status
    try {
      if (results[6].status === 'fulfilled' && results[6].value.data?.message?.success) {
        selectedVehicleELockStatus.value = results[6].value.data.message.elock || null;
        if (selectedVehicleELockStatus.value?.address) {
          selectedVehicleELockAddress.value = selectedVehicleELockStatus.value.address;
        } else if (selectedVehicleELockStatus.value && selectedVehicleELockStatus.value.latitude && selectedVehicleELockStatus.value.longitude) {
          const fallbackAddr = getVehicleLocationText(selectedVehicle.value) || targetVeh?.area || targetVeh?.address || '';
          if (fallbackAddr) {
            selectedVehicleELockAddress.value = fallbackAddr;
          } else {
            selectedVehicleELockAddress.value = 'Fetching address...';
          }
          const geoUrl = getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.google_maps.reverse_geocode');
          apiClient.get(geoUrl, {
            params: {
              latitude: selectedVehicleELockStatus.value.latitude,
              longitude: selectedVehicleELockStatus.value.longitude
            }
          }).then(res => {
            const addr = res.data?.message?.formatted_address;
            if (addr && !/^[-+]?\d+(\.\d+)?,\s*[-+]?\d+(\.\d+)?$/.test(addr.trim())) {
              selectedVehicleELockAddress.value = addr;
            } else if (!selectedVehicleELockAddress.value || selectedVehicleELockAddress.value === 'Fetching address...') {
              selectedVehicleELockAddress.value = fallbackAddr || '';
            }
          }).catch(() => {
            if (!selectedVehicleELockAddress.value || selectedVehicleELockAddress.value === 'Fetching address...') {
              selectedVehicleELockAddress.value = fallbackAddr || '';
            }
          });
        } else {
          selectedVehicleELockAddress.value = 'Coordinates not available';
        }
      }
    } catch (e) { console.warn("eLock status parse error:", e); }

    // 7. eLock Event History
    try {
      if (results[7].status === 'fulfilled' && results[7].value.data?.message?.success) {
        selectedVehicleELockEvents.value = results[7].value.data.message.data || [];
      }
    } catch (e) { console.warn("eLock events parse error:", e); }

    // 8. eLock Alarms -> merge into notifications
    try {
      if (results[8].status === 'fulfilled' && results[8].value.data?.message?.success) {
        const elockAlarms = results[8].value.data.message.data || [];
        const mappedAlarms = elockAlarms.map(alarm => ({
          msgid: alarm.name,
          objectno: alarm.vehicle || alarm.imei,
          msg_time: `${alarm.history_date}T${alarm.history_time}`,
          msg_text: `CRITICAL ALARM: ${alarm.event_name || alarm.event_description || alarm.event_type || 'Lock Tampered'}`,
          pos_text: `Lat: ${alarm.latitude}, Lng: ${alarm.longitude}`,
          is_elock_alarm: true,
          icon: 'pi-bell',
          color: 'text-rose-600 bg-rose-100'
        }));
        baseNotifications = [...mappedAlarms, ...baseNotifications];
      }
    } catch (e) { console.warn("eLock alarms parse error:", e); }

    // 9. Vehicle Events -> merge into notifications with clear formatting
    try {
      if (results[9].status === 'fulfilled' && results[9].value.data?.message?.success) {
        const vehicleEvents = results[9].value.data.message.data || [];
        const eventIcons = {
          'fuel theft': 'pi-filter', 'harsh acceleration': 'pi-bolt', 'harsh braking': 'pi-stop-circle',
          'idling alert': 'pi-pause-circle', 'idling': 'pi-pause-circle', 'overspeed': 'pi-forward',
          'power cut': 'pi-power-off', 'towing detected': 'pi-exclamation-triangle', 'towing': 'pi-exclamation-triangle',
          'webfleet_alarm': 'pi-exclamation-triangle', 'webfleet_warning': 'pi-exclamation-circle', 'webfleet_notice': 'pi-info-circle',
          // New Canonical Telemetry Event Types
          'speeding': 'pi-forward', 'harsh_braking': 'pi-stop-circle', 'harsh_steering': 'pi-sync',
          'idle_exception': 'pi-pause-circle', 'harsh_acceleration': 'pi-bolt',
          'crash_indicator': 'pi-times-circle', 'device_disconnect': 'pi-power-off', 'geofence_entry': 'pi-sign-in',
          'geofence_exit': 'pi-sign-out', 'route_deviation': 'pi-directions', 'other': 'pi-info-circle'
        };
        const eventColors = {
          'fuel theft': 'text-rose-500 bg-rose-50', 'harsh acceleration': 'text-amber-500 bg-amber-50', 'harsh braking': 'text-orange-500 bg-orange-50',
          'idling alert': 'text-slate-500 bg-slate-50', 'idling': 'text-slate-500 bg-slate-50', 'overspeed': 'text-rose-500 bg-rose-50',
          'power cut': 'text-rose-600 bg-rose-100', 'towing detected': 'text-rose-600 bg-rose-100', 'towing': 'text-rose-600 bg-rose-100',
          'webfleet_alarm': 'text-rose-600 bg-rose-50', 'webfleet_warning': 'text-amber-500 bg-amber-50', 'webfleet_notice': 'text-blue-500 bg-blue-50',
          // New Canonical Telemetry Event Types
          'speeding': 'text-rose-500 bg-rose-50', 'harsh_braking': 'text-orange-500 bg-orange-50', 'harsh_steering': 'text-orange-500 bg-orange-50',
          'idle_exception': 'text-slate-500 bg-slate-50', 'harsh_acceleration': 'text-amber-500 bg-amber-50',
          'crash_indicator': 'text-rose-600 bg-rose-100', 'device_disconnect': 'text-rose-600 bg-rose-100', 'geofence_entry': 'text-indigo-500 bg-indigo-50',
          'geofence_exit': 'text-indigo-500 bg-indigo-50', 'route_deviation': 'text-purple-500 bg-purple-50', 'other': 'text-slate-500 bg-slate-50'
        };

        const mappedEvents = vehicleEvents.map(evt => {
          // If it's a webfleet event, use its explicit event_type to get the correct icon/color, 
          // otherwise fallback to event_name like legacy events do.
          const baseType = (evt.event_type || '').toLowerCase();
          const type = baseType.startsWith('webfleet_') ? baseType : (evt.event_name || evt.event_type || '').toLowerCase();
          const vehLoc = targetVeh?.area || targetVeh?.address || selectedVehicle.value?.area || selectedVehicle.value?.address || '';
          let locText = (evt.address || evt.area || '').trim();
          if (!locText && evt.event_description && evt.event_description !== '{}' && evt.event_description !== 'Telemetry Event' && !evt.event_description.trim().startsWith('{') && !evt.event_description.trim().startsWith('[')) {
            locText = evt.event_description;
          }
          if (!locText) {
            if (evt.latitude && evt.longitude && evt.latitude !== 0 && (Math.abs(evt.latitude) > 0.001 || Math.abs(evt.longitude) > 0.001)) {
              locText = `${Number(evt.latitude).toFixed(5)}, ${Number(evt.longitude).toFixed(5)}`;
            } else {
              locText = vehLoc || 'Position not reported';
            }
          }
          return {
            msgid: evt.name,
            objectno: evt.vehicle || evt.imei,
            imei: evt.imei || '',
            msg_time: `${evt.history_date}T${evt.history_time}`,
            msg_text: (evt.event_name || evt.event_type || 'Event').toUpperCase(),
            pos_text: locText,
            latitude: evt.latitude,
            longitude: evt.longitude,
            details_list: [],
            is_vehicle_event: true,
            event_type: type,
            icon: eventIcons[type] || 'pi-info-circle',
            color: eventColors[type] || 'text-slate-500 bg-slate-50'
          };
        });
        
        mappedEvents.forEach(mEvt => {
          const mTimeMinute = String(mEvt.msg_time || '').replace('T', ' ').substring(0, 16);
          const mText = (mEvt.msg_text || '').trim().toUpperCase();
          const existing = baseNotifications.find(n => {
            const nTimeMinute = String(n.msg_time || '').replace('T', ' ').substring(0, 16);
            let nText = (n.msg_text || '').trim().toUpperCase();
            if ((!nText || nText === 'OTHER') && n.severity_raw) {
              nText = n.severity_raw.trim().toUpperCase();
            }
            return (nText === mText || nText.includes(mText) || mText.includes(nText)) && nTimeMinute === mTimeMinute;
          });
          if (existing) {
            existing.msg_text = mText;
            if (mEvt.icon) existing.icon = mEvt.icon;
            if (mEvt.color) existing.color = mEvt.color;
            if (mEvt.details_list && mEvt.details_list.length > 0) existing.details_list = mEvt.details_list;
            if (mEvt.pos_text && (!existing.pos_text || existing.pos_text === 'Telemetry Event' || existing.pos_text === '{}')) existing.pos_text = mEvt.pos_text;
          } else {
            baseNotifications.push(mEvt);
          }
        });
      }
    } catch (e) { console.warn("Vehicle events parse error:", e); }

    // 10. Live Odometer & Engine Hours (and extra telemetry)
    try {
      // Vamosys vehicles: odometer/fuel come only from Vamosys, not the stored 0 defaults
      if (results[10].status === 'fulfilled' && results[10].value.data?.message?.success && !isVamosysVehicle(selectedVehicle.value || {})) {
        const liveData = results[10].value.data.message;
        // capacity from API response (most reliable), fallback to local vehicle data
        const liveCapacity = liveData.fuel_capacity
          || selectedVehicleMasterDetails.value?.fuel_capacity
          || selectedVehicle.value?.fuel_capacity
          || 0;

        if (selectedVehicle.value) {
          if (liveData.current_odometer != null) selectedVehicle.value.odometer = liveData.current_odometer;
          if (liveData.engine_hours != null) selectedVehicle.value.engine_hours = liveData.engine_hours;
          if (liveData.coolant_temp != null) selectedVehicle.value.coolant_temp = liveData.coolant_temp;
          if (liveData.fuel_level_liters != null) selectedVehicle.value.fuel_level_liters = liveData.fuel_level_liters;
          if (liveData.fuel_level_percent != null) selectedVehicle.value.fuel_level = liveData.fuel_level_percent;
        }
        if (selectedVehicleMasterDetails.value) {
          if (liveData.current_odometer != null) selectedVehicleMasterDetails.value.odometer = liveData.current_odometer;
          if (liveData.engine_hours != null) selectedVehicleMasterDetails.value.engine_hours = liveData.engine_hours;
          if (liveData.coolant_temp != null) selectedVehicleMasterDetails.value.coolant_temp = liveData.coolant_temp;
          if (liveData.fuel_level_liters != null) selectedVehicleMasterDetails.value.fuel_level_liters = liveData.fuel_level_liters;
          if (liveData.fuel_level_percent != null) selectedVehicleMasterDetails.value.fuel_level = liveData.fuel_level_percent;
        }
      }
    } catch (e) { console.warn("Live telemetry parse error:", e); }

    // 11. Camera Alerts (Phase 2) → merge into notifications
    try {
      if (results[11].status === 'fulfilled' && results[11].value.data?.message?.success) {
        camAlerts.value = results[11].value.data.message.data || [];
        const alertIcons = {
          'distraction-alert': 'pi-eye', 'face-recognition-failed': 'pi-user-minus',
          'fatigue-driving-alert': 'pi-moon', 'no-face-alert': 'pi-user-edit'
        };
        const alertLabels = {
          'distraction-alert': 'DISTRACTION ALERT', 'face-recognition-failed': 'FACE RECOGNITION FAILED',
          'fatigue-driving-alert': 'FATIGUE DRIVING', 'no-face-alert': 'NO FACE ALERT'
        };
        const mappedCamAlerts = camAlerts.value.map(a => ({
          msgid: a.name, objectno: a.vehicle || a.imei,
          msg_time: a.cam_alert_timestamp, pos_text: "Dashcam Event",
          msg_text: alertLabels[a.cam_alert_type] || (a.cam_alert_type || 'CAMERA ALERT').toUpperCase().replace(/-/g, ' '),
          is_cam_alert: true, cam_alert_s3_key: a.cam_alert_s3_key || a.s3_key,
          cam_alert_type: a.cam_alert_type, icon: alertIcons[a.cam_alert_type] || 'pi-video',
          color: 'text-blue-600 bg-blue-50'
        }));
        baseNotifications = [...mappedCamAlerts, ...baseNotifications];
      } else { camAlerts.value = []; }
    } catch (e) { console.warn("Camera alerts parse error:", e); camAlerts.value = []; }

    // 12. CamGPS Telemetry (Phase 3)
    try {
      if (results[12].status === 'fulfilled' && results[12].value.data?.message?.success) {
        camGpsStatus.value = results[12].value.data.message.cam_gps || null;
      } else { camGpsStatus.value = null; }
    } catch (e) { console.warn("CamGPS parse error:", e); camGpsStatus.value = null; }

    // Merge matching events from global eventsList feed for this vehicle
    if (eventsList.value && Array.isArray(eventsList.value) && selectedVehicle.value) {
      const vId = selectedVehicle.value.vehicle_id || selectedVehicle.value.name || selectedVehicle.value.vehicle_number;
      const vNo = selectedVehicle.value.vehicle_number || selectedVehicle.value.license_plate;
      const vImei = selectedVehicle.value.gps_device_id || selectedVehicle.value.imei;

      const matchingEvents = eventsList.value.filter(e => 
        (e.vehicle_id && (e.vehicle_id === vId || e.vehicle_id === vNo || (vImei && e.vehicle_id === vImei))) ||
        (e.objectno && (e.objectno === vId || e.objectno === vNo || (vImei && e.objectno === vImei))) ||
        (vImei && e.imei && e.imei === vImei)
      ).map(e => ({
        msgid: e.msgid || e.name || `evt-${e.timestamp}`,
        objectno: e.vehicle_id || e.objectno,
        imei: e.imei || vImei || '',
        driver: e.driver || e.driver_name,
        driver_name: e.driver_name || e.driver,
        msg_time: e.msg_time || e.timestamp,
        msg_text: (e.msg_text || e.message || 'Alert').replace(/^\[[^\]]+\]\s*/, '').replace(/_/g, ' ').trim().toUpperCase(),
        pos_text: (e.pos_text && typeof e.pos_text === 'string' && !e.pos_text.trim().startsWith('{') && e.pos_text !== 'Telemetry Event' && e.pos_text !== '{}' && e.pos_text !== 'None') ? e.pos_text : "Telemetry Event",
        is_vehicle_event: true,
        icon: e.type === 'critical' ? 'pi-exclamation-triangle' : (e.type === 'warning' ? 'pi-exclamation-circle' : 'pi-info-circle'),
        color: e.type === 'critical' ? 'text-rose-600 bg-rose-50' : (e.type === 'warning' ? 'text-amber-500 bg-amber-50' : 'text-blue-500 bg-blue-50')
      }));

      matchingEvents.forEach(mEvt => {
        const mTimeMinute = String(mEvt.msg_time || '').replace('T', ' ').substring(0, 16);
        let mText = (mEvt.msg_text || '').replace(/^\[[^\]]+\]\s*/, '').trim().toUpperCase();
        const exists = baseNotifications.some(n => {
          if (n.msgid && mEvt.msgid && n.msgid === mEvt.msgid) return true;
          const nTimeMinute = String(n.msg_time || '').replace('T', ' ').substring(0, 16);
          let nText = (n.msg_text || '').replace(/^\[[^\]]+\]\s*/, '').trim().toUpperCase();
          if ((!nText || nText === 'OTHER') && n.severity_raw) {
            nText = n.severity_raw.trim().toUpperCase();
          }
          return (nText === mText || nText.includes(mText) || mText.includes(nText)) && nTimeMinute === mTimeMinute;
        });
        if (!exists) {
          baseNotifications.push(mEvt);
        }
      });
    }

    // Filter out CAN Data Messages from vehicle notifications
    baseNotifications = baseNotifications.filter(n => {
      const txt = (n.msg_text || n.message || '').toUpperCase();
      return !txt.includes('CAN DATA');
    });

    // First normalize all titles and addresses BEFORE deduplication
    baseNotifications.forEach(n => {
      let currentTitle = (n.msg_text || '').replace(/^\[[^\]]+\]\s*/, '').replace(/_/g, ' ').trim().toUpperCase();
      if ((!currentTitle || currentTitle === 'OTHER') && n.severity_raw) {
        currentTitle = n.severity_raw.replace(/_/g, ' ').trim().toUpperCase();
      }
      n.msg_text = currentTitle;
      const vLoc = targetVeh?.area || targetVeh?.address || selectedVehicle.value?.area || selectedVehicle.value?.address || '';
      if (!n.pos_text || n.pos_text === 'Telemetry Event' || n.pos_text === '{}' || n.pos_text === 'None' || (typeof n.pos_text === 'string' && n.pos_text.trim().startsWith('{'))) {
        n.pos_text = vLoc || 'Position not reported';
      }
    });

    // Deduplicate/debounce notifications across sources (same alert type, same minute for this vehicle)
    const uniqueNotifications = [];
    const seenEventKeys = new Set();
    baseNotifications.forEach(n => {
      const timeStr = String(n.msg_time || n.msg_date || '').replace('T', ' ').trim();
      const timeMinute = timeStr.substring(0, 16); // e.g. "2026-11-17 16:43"
      let eventText = (n.msg_text || n.event_type || '').replace(/^\[[^\]]+\]\s*/, '').trim().toUpperCase();
      if ((!eventText || eventText === 'OTHER') && n.severity_raw) {
        eventText = n.severity_raw.trim().toUpperCase();
      }
      const dedupKey = `${eventText}_${timeMinute}`;
      if (!seenEventKeys.has(dedupKey)) {
        seenEventKeys.add(dedupKey);
        uniqueNotifications.push(n);
      }
    });
    baseNotifications = uniqueNotifications;

    // Final sorting for notifications by time descending
    baseNotifications.sort((a, b) => new Date(b.msg_time || b.msg_date) - new Date(a.msg_time || a.msg_date));

    // If an alert was specifically clicked by the user, prioritize it at the VERY FIRST position (index 0)
    if (selectedAlert.value) {
      let selText = (selectedAlert.value.msg_text || selectedAlert.value.message || '').replace(/^\[[^\]]+\]\s*/, '').trim().toUpperCase();
      const selId = selectedAlert.value.msgid || selectedAlert.value.name;
      const selTime = selectedAlert.value.msg_time || selectedAlert.value.timestamp;
      const selTimeMin = String(selTime || '').replace('T', ' ').substring(0, 16);

      const idx = baseNotifications.findIndex(n => {
        if (selId && n.msgid === selId) return true;
        const nTimeMin = String(n.msg_time || n.msg_date || '').replace('T', ' ').substring(0, 16);
        let nText = (n.msg_text || n.event_type || '').replace(/^\[[^\]]+\]\s*/, '').trim().toUpperCase();
        return (nText === selText || nText.includes(selText) || selText.includes(nText)) && (!selTimeMin || !nTimeMin || nTimeMin === selTimeMin);
      });

      if (idx > -1) {
        const [prioritized] = baseNotifications.splice(idx, 1);
        prioritized.is_selected_alert = true;
        if (selText && (!prioritized.msg_text || prioritized.msg_text === 'OTHER')) {
          prioritized.msg_text = selText;
        }
        baseNotifications.unshift(prioritized);
      } else {
        const alreadyHasMinute = baseNotifications.some(n => {
          const nTimeMin = String(n.msg_time || n.msg_date || '').replace('T', ' ').substring(0, 16);
          let nText = (n.msg_text || n.event_type || '').replace(/^\[[^\]]+\]\s*/, '').trim().toUpperCase();
          return (nText === selText || nText.includes(selText) || selText.includes(nText)) && nTimeMin === selTimeMin;
        });
        if (!alreadyHasMinute) {
          baseNotifications.unshift({
            msgid: selId || `sel-${Date.now()}`,
            objectno: selectedAlert.value.vehicle_id || selectedAlert.value.objectno,
            msg_time: selTime,
            msg_text: selText,
            pos_text: (selectedAlert.value.pos_text && typeof selectedAlert.value.pos_text === 'string' && !selectedAlert.value.pos_text.trim().startsWith('{') && selectedAlert.value.pos_text !== 'Telemetry Event' && selectedAlert.value.pos_text !== '{}' && selectedAlert.value.pos_text !== 'None') ? selectedAlert.value.pos_text : (vehicle.area || vehicle.address || 'Position not reported'),
            is_vehicle_event: true,
            is_selected_alert: true,
            icon: (selectedAlert.value.type === 'critical' || selectedAlert.value.category === 'alarm') ? 'pi-exclamation-triangle' : ((selectedAlert.value.type === 'warning' || selectedAlert.value.category === 'warning') ? 'pi-exclamation-circle' : 'pi-info-circle'),
            color: (selectedAlert.value.type === 'critical' || selectedAlert.value.category === 'alarm') ? 'text-rose-600 bg-rose-50' : ((selectedAlert.value.type === 'warning' || selectedAlert.value.category === 'warning') ? 'text-amber-500 bg-amber-50' : 'text-blue-500 bg-blue-50')
          });
        }
      }
    }

    selectedVehicleNotifications.value = baseNotifications;

    // Auto-select sub-tab strictly by vehicle data source:
    // Webfleet vehicles ONLY show Webfleet trips.
    // Hauloop vehicles ONLY show AWS Telemetry trips (GPS Device Ignition History is hidden for future use).
    const isWebfleetVehicle = isVehicleWebfleet(targetVeh);
    
    if (isWebfleetVehicle) {
      activePositionSubTab.value = 'webfleet';
      awsTrips.value = [];
    } else {
      selectedVehicleTrips.value = [];
      activePositionSubTab.value = showGpsDeviceHistory.value && selectedVehicleGpsTrips.value.length > 0 ? 'gps' : 'aws';
    }

  } catch (err) {
    console.error("Deep fetch error:", err);
  }
};

const fetchSelectedAssetDetails = async (aId) => {
  if (!aId) return;
  
  clearRouteLayer();
  
  try {
    const isELock = selectedAsset.value?.source === 'eLock';

    // Instant pre-population from DB record so Fleet Command displays the exact second it opens
    if (!isELock && selectedAsset.value) {
      const a = selectedAsset.value;
      const d = a.details || {};
      selectedAssetDetails.value = {
        name: a.name,
        object_no: a.asset_id,
        assigned_vehicle: a.assigned_vehicle,
        coupling: {
          coupled_vehicle: a.assigned_vehicle,
          coupled_vehicle_number: d.assigned_vehicle || a.assigned_vehicle,
          coupling_time: d.coupling_time,
          auto_coupling_detection: d.auto_coupling_detection || 'Enabled',
          driver_name: d.drivername || d.current_driver || 'UNASSIGNED',
        },
        status: {
          odometer: d.odometer || a.odometer || 0,
          odometer_formatted: (d.odometer || a.odometer) ? `${Number(d.odometer || a.odometer).toLocaleString()} km` : '—',
          device_battery: d.device_battery || d.battery_level,
          battery_level: d.device_battery || d.battery_level,
          engine_hours: d.engine_hours || '— / —',
        },
        position: {
          latitude: a.latitude,
          longitude: a.longitude,
          address: a.area,
        }
      };
    } else {
      selectedAssetDetails.value = null;
    }

    selectedAssetNotifications.value = [];
    selectedAssetELockEvents.value = [];

    if (isELock) {
      const statusUrl = getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.timescale_telemetry.get_elock_status');
      const eventsUrl = getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.timescale_telemetry.get_elock_events');
      const alarmsUrl = getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.timescale_telemetry.get_elock_alarms');
      
      const results = await Promise.allSettled([
        apiClient.get(statusUrl, { params: { objectno: aId } }),
        apiClient.get(eventsUrl, { params: { objectno: aId, limit: 10 } }),
        apiClient.get(alarmsUrl, { params: { objectno: aId } })
      ]);

      if (results[0].status === 'fulfilled' && results[0].value.data?.message?.success) {
        selectedAssetDetails.value = results[0].value.data.message.elock;
        if (selectedAssetDetails.value?.address) {
          selectedAssetELockAddress.value = selectedAssetDetails.value.address;
        } else if (selectedAssetDetails.value?.latitude && selectedAssetDetails.value?.longitude) {
          selectedAssetELockAddress.value = 'Fetching address...';
          const geoUrl = getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.google_maps.reverse_geocode');
          apiClient.get(geoUrl, {
            params: {
              latitude: selectedAssetDetails.value.latitude,
              longitude: selectedAssetDetails.value.longitude
            }
          }).then(res => {
            const addr = res.data?.message?.formatted_address;
            if (addr && !/^[-+]?\d+(\.\d+)?,\s*[-+]?\d+(\.\d+)?$/.test(addr.trim())) {
              selectedAssetELockAddress.value = addr;
            } else {
              selectedAssetELockAddress.value = '';
            }
          }).catch(() => {
            selectedAssetELockAddress.value = '';
          });
        }
      }
      
      if (results[1].status === 'fulfilled' && results[1].value.data?.message?.success) {
        selectedAssetELockEvents.value = results[1].value.data.message.data || [];
      }
      
      if (results[2].status === 'fulfilled' && results[2].value.data?.message?.success) {
        const elockAlarms = results[2].value.data.message.data || [];
        selectedAssetNotifications.value = elockAlarms.map(alarm => ({
          msgid: alarm.name,
          objectno: alarm.imei,
          msg_time: `${alarm.history_date}T${alarm.history_time}`,
          msg_text: `CRITICAL ALARM: ${alarm.event_name || alarm.event_description || alarm.event_type || 'Lock Tampered'}`,
          pos_text: `Lat: ${alarm.latitude}, Lng: ${alarm.longitude}`,
          is_elock_alarm: true,
          type: 'Alarm',
          timestamp: `${alarm.history_date}T${alarm.history_time}`,
          message: alarm.event_name || alarm.event_type,
          location: `Lat: ${alarm.latitude}, Lng: ${alarm.longitude}`
        }));
      }
    } else {
      const detailsUrl = getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.webfleet_asset.get_asset_details');
      const notifsUrl = getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.webfleet_wrapper.asset_notifications');

      const results = await Promise.allSettled([
        apiClient.get(detailsUrl, { params: { objectno: aId } }),
        apiClient.post(notifsUrl, { objectno: aId }).catch(() => ({ data: { message: {} } }))
      ]);

      if (results[0].status === 'fulfilled' && results[0].value.data?.message?.success) {
        selectedAssetDetails.value = results[0].value.data.message;
      }
      
      if (results[1].status === 'fulfilled') {
        const resData = results[1].value.data;
        if (resData?.message?.success) {
          selectedAssetNotifications.value = resData.message.notifications || [];
        }
      }
    }
  } catch (err) {
    console.error("Asset fetch error:", err);
  }
};



// Only re-fetch vehicle details when the date range changes (user action).
// Vehicle selection is handled by handleExpandSpecs() directly — no need to watch selectedVehicle
// with deep:true, which caused re-fetches every time the dashboard refresh updated vehicle properties.
watch([orderDateFrom, orderDateTo], () => {
  if (selectedVehicle.value?.vehicle_id) {
    fetchSelectedVehicleDetails(selectedVehicle.value.vehicle_id);
  }
});

watch(selectedAsset, (newAsset) => {
  if (newAsset?.asset_id) {
    fetchSelectedAssetDetails(newAsset.asset_id);
  }
}, { deep: true });

watch(selectedGroup, () => {
  fetchDashboardData();
});

watch(
  [() => authStore.activeContext, () => authStore.activeCompany, () => authStore.activeOrganization],
  () => {
    hasInitialFit.value = false;
    // Reset data source filter to All so new company's vehicles aren't hidden by a stale source filter
    selectedSource.value = 'All';
    fetchDashboardData();
  },
  { deep: true }
);


const fetchObjectGroups = async () => {
  // Groups are served directly from DB masters (no external Webfleet HTTP blocking)
  vehicleGroups.value = [];
};

let isDashboardFetching = false;
let pendingDashboardFetch = false;
const fetchDashboardData = async () => {
  if (isDashboardFetching) {
    pendingDashboardFetch = true;
    return;
  }
  isDashboardFetching = true;
  pendingDashboardFetch = false;
  try {
    isLoading.value = true;

    const queryParams = {};
    if (selectedGroup.value && selectedGroup.value.name !== 'All groups') {
      queryParams.objectgroupname = selectedGroup.value.name;
    }

    const scopeParams = buildFleetScopeParams();

    const urls = {
      stats: getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.fleet.stats'),
      vehicles: getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.fleet.vehicles'),
      events: getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.fleet.events'),
      drivers: getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.fleet.drivers'),
      tmsVehicles: getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.fleet.vehicle_masters'),
      webfleetAssets: getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.webfleet_asset.get_asset_details'),
      elocks: getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.timescale_telemetry.get_all_elocks')
    };
    
    const noCacheHeaders = { 'Cache-Control': 'no-cache', 'Pragma': 'no-cache' };
    const queryScopeParams = { ...scopeParams, _t: Date.now() };

    // Execute fast database queries first so dashboard loads in ~50ms
    const [statsRes, vehiclesRes, eventsRes, driversRes, wvRes, elocksRes] = await Promise.all([
      apiClient.get(urls.stats, { params: queryScopeParams, headers: noCacheHeaders }).catch(e => { console.warn("Stats API failed"); return { data: { message: {} } }; }),
      apiClient.get(urls.vehicles, { params: queryScopeParams, headers: noCacheHeaders }).catch(e => { console.warn("Vehicles API failed"); return { data: { message: [] } }; }),
      apiClient.get(urls.events, { params: queryScopeParams, headers: noCacheHeaders }).catch(e => { console.warn("Events API failed"); return { data: { message: [] } }; }),
      apiClient.get(urls.drivers, { params: queryScopeParams, headers: noCacheHeaders }).catch(e => { console.warn("Drivers API failed"); return { data: { message: [] } }; }),
      apiClient.get(urls.tmsVehicles, { params: queryScopeParams, headers: noCacheHeaders }).catch(e => { console.warn("TMS Vehicles failed"); return { data: { message: [] } }; }),
      apiClient.get(urls.elocks, { params: { _t: Date.now() }, headers: noCacheHeaders }).catch(e => { console.warn("eLocks API failed"); return { data: { message: {} } }; })
    ]);
    
    if(statsRes.data?.message) dashboardStats.value = { ...dashboardStats.value, ...statsRes.data.message };
    if(eventsRes.data?.message) eventsList.value = Array.isArray(eventsRes.data.message) ? eventsRes.data.message : [];
    
    const dMap = {};
    const dList = Array.isArray(driversRes.data?.message) ? driversRes.data.message : [];
    dList.forEach(d => { 
      if (d.driver_id) dMap[d.driver_id] = d;
      if (d.name) dMap[d.name] = d;
    });
    driverDetailsMap.value = dMap;

    // Create a lookup map for live tracking data with normalized keys (spaces/case-insensitive)
    const normalizeKey = (k) => String(k || '').replace(/[\s\-_]/g, '').toUpperCase();
    const trackingMap = {};
    const trackingRaw = Array.isArray(vehiclesRes.data?.message) ? vehiclesRes.data.message : [];
    trackingRaw.forEach(v => {
      [v.vehicle_id, v.vehicle, v.device_tracking_id, v.imei, v.name, v.vehicle_number, v.webfleet_object_no].forEach(k => {
        if (k) {
          const s = String(k).trim();
          trackingMap[s] = v;
          trackingMap[normalizeKey(s)] = v;
        }
      });
    });

    const rawTmsList = Array.isArray(wvRes.data?.message) ? wvRes.data.message : [];

    // Vamosys vehicles: lay Vamosys's live data over the stored rows. If Vamosys does
    // not answer, the stored rows (10-minute scheduler) stay as they are.
    if (rawTmsList.some(v => isVamosysVehicle(v))) {
      try {
        const vamoRes = await apiClient.get(
          getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.vamosys_api.get_live_vehicles'),
          { params: queryScopeParams, headers: noCacheHeaders }
        );
        const vamoRows = Array.isArray(vamoRes.data?.message?.vehicles) ? vamoRes.data.message.vehicles : [];
        vamoRows.forEach(live => {
          const merged = { ...(trackingMap[live.vehicle] || {}), ...live, _vamosys: live };
          [live.vehicle, live.vehicle_id, live.imei, live.device_tracking_id].forEach(k => {
            if (k) {
              const s = String(k).trim();
              trackingMap[s] = merged;
              trackingMap[normalizeKey(s)] = merged;
            }
          });
        });
      } catch (e) {
        console.warn('Vamosys live API failed; showing stored positions', e);
      }
    }

    // Backend (vehicle_masters) already applies full User Permission scoping
    // via resolve_fleet_scope — same pattern as Transport Dashboard.
    // Only filter out records with no company/org set (orphan data).
    const permittedTmsList = rawTmsList.filter(v => {
      if (!v) return false;
      return Boolean((v.company && String(v.company).trim()) || (v.organization && String(v.organization).trim()));
    });
    
    // Split TMS Vehicle Master records into vehicles (is_asset=0) and assets (is_asset=1)
    const tmsVehicleRecords = permittedTmsList.filter(v => !v.is_asset);
    const tmsAssetRecords = permittedTmsList.filter(v => v.is_asset === 1);

    const masterListVehicles = tmsVehicleRecords.map(v => {
      const liveData = trackingMap[v.vehicle_number] ||
                       (v.vehicle_number ? trackingMap[normalizeKey(v.vehicle_number)] : null) ||
                       trackingMap[v.name] ||
                       (v.name ? trackingMap[normalizeKey(v.name)] : null) ||
                       (v.gps_device_id ? (trackingMap[v.gps_device_id] || trackingMap[normalizeKey(v.gps_device_id)]) : null) ||
                       (v.imei ? (trackingMap[v.imei] || trackingMap[normalizeKey(v.imei)]) : null) ||
                       (v.webfleet_object_no ? (trackingMap[v.webfleet_object_no] || trackingMap[normalizeKey(v.webfleet_object_no)]) : null);
      let assignedTrailer = v.assigned_trailer;
      if (!assignedTrailer) {
        const vNum = (v.vehicle_number || v.name || '').toLowerCase();
        const matchedAsset = tmsAssetRecords.find(a => {
          const av = (a.assigned_vehicle || '').toLowerCase();
          return av && (av === vNum || av.includes(vNum));
        });
        if (matchedAsset) {
          assignedTrailer = matchedAsset.trailer_number || matchedAsset.vehicle_number || matchedAsset.name;
        }
      }
      const trackingSrc = resolveTrackingDataSource(v);
      const isWf = trackingSrc === 'WEBFLEET';
      const row = {
        ...(liveData || {}),
        vehicle_id: v.vehicle_number || v.name,
        name: v.name,
        vehicle_name: v.name,
        vehicle_number: v.vehicle_number,
        company: v.company,
        organization: v.organization,
        assigned_trailer: assignedTrailer,
        data_source: trackingSrc,
        source: trackingSrc,
        tracking_provider: String(v.tracking_provider || v.data_source || '').toUpperCase(),
        is_active: (v.is_active !== undefined) ? (v.is_active ? 1 : 0) : ((liveData?.is_active !== undefined) ? (liveData.is_active ? 1 : 0) : 1),
        vehicle_status: liveData?.vehicle_status || v.vehicle_status || (liveData?.webfleet_status === 'Inactive' ? 'Inactive' : 'Available'),
        webfleet_status: liveData?.webfleet_status || v.webfleet_status || null,
        webfleet_object_no: isWf ? (v.webfleet_object_no || liveData?.webfleet_object_no) : null,
        webfleet_object_name: isWf ? (v.webfleet_object_name || liveData?.webfleet_object_name) : null,
        odometer: liveData?.odometer ?? v.current_odometer ?? 0,
        engine_hours: liveData?.engine_hours ?? v.engine_hours ?? 0,
        fuel_level: liveData?.fuel_level_percent ?? liveData?.fuel_level ?? v.fuel_level ?? 0,
        fuel_level_percent: liveData?.fuel_level_percent ?? null,
        fuel_level_liters: liveData?.fuel_level_liters ?? null,
        fuel_temp: liveData?.fuel_temp ?? null,
        reefer_fuel_level_liters: liveData?.reefer_fuel_level_liters ?? null,
        reefer_fuel_level_percent: liveData?.reefer_fuel_level_percent ?? null,
        reefer_fuel_temp: liveData?.reefer_fuel_temp ?? null,
        dallas_temperature_c: liveData?.dallas_temperature_c ?? null,
        dallas_sensor_id: liveData?.dallas_sensor_id ?? null,
        external_voltage: liveData?.external_voltage ?? null,
        battery_voltage: liveData?.battery_voltage ?? null,
        telemetry_data_json: liveData?.telemetry_data_json ?? null,
        status: liveData ? (liveData.status || 'stopped') : 'stopped',
        speed: liveData ? (parseFloat(liveData.speed) || 0) : 0,
        ignition: liveData ? (liveData.ignition ?? 0) : (v.ignition ?? 0),
        latitude: liveData ? (liveData.latitude || 0) : (v.latitude || 0),
        longitude: liveData ? (liveData.longitude || 0) : (v.longitude || 0),
        area: (liveData && liveData.area && !liveData.area.toLowerCase().includes('registry record') && !/^[-+]?\d+(\.\d+)?,\s*[-+]?\d+(\.\d+)?$/.test(liveData.area.trim())) ? liveData.area : ((v.area && !v.area.toLowerCase().includes('registry record') && !/^[-+]?\d+(\.\d+)?,\s*[-+]?\d+(\.\d+)?$/.test(v.area.trim())) ? v.area : ''),
        driver_id: liveData ? liveData.driver_id : v.current_driver,
        current_driver: v.current_driver,
        last_comm: liveData ? (liveData.last_updated || liveData.updated_time) : null,
        gps_device_id: v.gps_device_id || liveData?.device_tracking_id || liveData?.imei || null,
        imei: v.gps_device_id || liveData?.imei || liveData?.device_tracking_id || null,
        device_tracking_id: liveData?.device_tracking_id || v.gps_device_id || null,
        elock_device_id: v.elock_device_id,
        manifest_name: v.manifest_name || liveData?.manifest_name,
        manifest_status: v.manifest_status || liveData?.manifest_status,
        trip_status: v.trip_status || v.manifest_status || liveData?.trip_status,
        trip_id: v.trip_id || liveData?.trip_id
      };
      return isVamosysVehicle(row) ? keepOnlyVamosysReadings(row) : row;
    });
    
    let allVehicles = [];
    if (selectedGroup.value && selectedGroup.value.name !== 'All groups') {
      // If filtering by Webfleet groups, we should eventually filter the master list,
      // but for now we just show all vehicles from the master list (since Webfleet vehicles are now in it).
      allVehicles = [...masterListVehicles];
    } else {
      allVehicles = [...masterListVehicles];
    }
    
    const uniqueVehicles = [];
    const seenIds = new Set();
    allVehicles.forEach(v => {
      if (!seenIds.has(v.vehicle_id)) {
        uniqueVehicles.push(v);
        seenIds.add(v.vehicle_id);
      }
    });
    // ── FRONTEND RACE CONDITION FIX ──
    // The 30s DB refresh can return staler positions than what the 10s live
    // telemetry poll already applied.  Preserve fresher live data by merging.
    if (vehiclesList.value.length > 0) {
      const liveMap = new Map();
      vehiclesList.value.forEach(v => {
        if (v.vehicle_id && v.latitude && v.longitude) {
          liveMap.set(v.vehicle_id, {
            latitude: v.latitude,
            longitude: v.longitude,
            speed: v.speed,
            ignition: v.ignition,
            fuel_level_liters: v.fuel_level_liters,
            fuel_level_percent: v.fuel_level_percent,
            fuel_temp: v.fuel_temp,
            reefer_fuel_level_liters: v.reefer_fuel_level_liters,
            reefer_fuel_level_percent: v.reefer_fuel_level_percent,
            reefer_fuel_temp: v.reefer_fuel_temp,
            dallas_temperature_c: v.dallas_temperature_c,
            area: v.area,
          });
        }
      });
      uniqueVehicles.forEach(v => {
        const live = liveMap.get(v.vehicle_id);
        if (live && live.latitude && live.longitude) {
          // If DB returned zero coords but we have live data, keep live
          if (!v.latitude || !v.longitude || v.latitude === 0 || v.longitude === 0) {
            Object.assign(v, live);
          }
        }
      });
    }
    vehiclesList.value = uniqueVehicles;

    if (selectedVehicle.value) {
      const refreshedSel = uniqueVehicles.find(v => v.vehicle_id === selectedVehicle.value.vehicle_id);
      if (refreshedSel) {
        // Preserve live telemetry fields that may be fresher than DB
        const liveLat = selectedVehicle.value.latitude;
        const liveLng = selectedVehicle.value.longitude;
        const liveSpeed = selectedVehicle.value.speed;
        Object.assign(selectedVehicle.value, refreshedSel);
        // If the DB refresh returned zero/null coords, restore live values
        if (liveLat && liveLng && (!refreshedSel.latitude || !refreshedSel.longitude)) {
          selectedVehicle.value.latitude = liveLat;
          selectedVehicle.value.longitude = liveLng;
          selectedVehicle.value.speed = liveSpeed;
        }
        if (activeLiveTrackOrder.value && selectedVehicle.value.latitude && selectedVehicle.value.longitude) {
          updateLiveRouteVehiclePosition(selectedVehicle.value.latitude, selectedVehicle.value.longitude);
        }
      }
    }

    // Build assets from TMS Vehicle Master (is_asset=1) — served from DB, with live coupling motion
    const dbAssets = tmsAssetRecords.map(a => {
      const liveData = trackingMap[a.vehicle_number] || 
                       trackingMap[a.name] || 
                       trackingMap[a.trailer_number] || 
                       (a.webfleet_object_no ? trackingMap[a.webfleet_object_no] : null);

      let lat = liveData?.latitude || a.latitude || 0;
      let lng = liveData?.longitude || a.longitude || 0;
      let speed = liveData ? (liveData.speed || 0) : (a.speed || 0);
      let status = liveData ? (liveData.status || 'A') : (a.status || 'A');
      let area = liveData ? (liveData.area || '') : (a.area || '');
      let ignition = liveData ? liveData.ignition : (a.ignition || 0);

      // Find coupled vehicle dynamically either by trailer's assigned_vehicle OR by vehicle's assigned_trailer
      let coupledVeh = null;
      const aNo = (a.webfleet_object_no || a.vehicle_number || a.name || '').toLowerCase();
      const aName = (a.webfleet_object_name || a.name || '').toLowerCase();
      
      coupledVeh = uniqueVehicles.find(v => {
        const vTrailer = (v.assigned_trailer || '').toLowerCase();
        if (vTrailer && (vTrailer === aNo || aNo.includes(vTrailer) || vTrailer.includes(aNo) || (aName && (vTrailer === aName || aName.includes(vTrailer) || vTrailer.includes(aName))))) {
          return true;
        }
        const cVehNo = (a.assigned_vehicle || '').toLowerCase();
        if (cVehNo) {
          const vNum = (v.vehicle_number || v.vehicle_id || v.name || '').toLowerCase();
          if (cVehNo.includes(vNum)) return true;
        }
        return false;
      });

      let assignedVehicleDisplay = a.assigned_vehicle;
      if (coupledVeh) {
        // Webfleet coupling is persistent via API; Hauloop coupling requires active trip
        const isCouplingActive = isVehicleWebfleet(coupledVeh) || isHauloopTripActive(coupledVeh);
        if (isCouplingActive) {
          if ((!lat || !lng) && coupledVeh.latitude && coupledVeh.longitude) {
            lat = coupledVeh.latitude;
            lng = coupledVeh.longitude;
          }
          speed = coupledVeh.speed || speed;
          status = coupledVeh.status || status;
          if (coupledVeh.area && !coupledVeh.area.toLowerCase().includes('registry record')) {
            area = coupledVeh.area;
          }
          ignition = coupledVeh.ignition || ignition;
          assignedVehicleDisplay = coupledVeh.vehicle_name || coupledVeh.vehicle_number || coupledVeh.vehicle_id;
        } else {
          assignedVehicleDisplay = null;
        }
      }

      const trackingSrc = resolveTrackingDataSource(a);

      return {
        asset_id: a.webfleet_object_no || a.vehicle_number || a.name,
        name: a.webfleet_object_name || a.vehicle_number || a.name,
        trailer_number: a.trailer_number || a.vehicle_number || a.name,
        assigned_vehicle: assignedVehicleDisplay,
        company: a.company,
        organization: a.organization,
        gps_device_id: a.gps_device_id || liveData?.device_tracking_id || liveData?.imei || null,
        latitude: lat,
        longitude: lng,
        status: status,
        speed: speed,
        ignition: ignition,
        area: (area && !area.toLowerCase().includes('registry record') && area !== 'Asset Location') ? area : '',
        data_source: trackingSrc,
        source: trackingSrc,
        vehicle_type: a.vehicle_type,
        webfleet_object_type: a.webfleet_object_type,
        details: { ...a, ...(liveData || {}), drivername: coupledVeh?.driver_name || liveData?.drivername }
      };
    });

    // Assets must match what the Trailer Master screen shows the user. The fleet API
    // scopes by company OR organization, so it can return trailers the permission-scoped
    // Trailer Master list hides (e.g. another org's trailers tagged with this company).
    const trailerKey = (v) => String(v || '').trim().toUpperCase();
    const permittedTrailers = await frappeClient.getList('Trailer Mapping Master', {
      fields: ['name', 'trailer_number', 'webfleet_object_no'],
      limit_page_length: 1000
    }).catch(() => null);
    const trailerKeys = Array.isArray(permittedTrailers)
      ? new Set(permittedTrailers.flatMap(t => [t.name, t.trailer_number, t.webfleet_object_no]).filter(Boolean).map(trailerKey))
      : null;

    // Deduplicate assets
    const uniqueAssets = [];
    const seenAssetIds = new Set();
    dbAssets.forEach(a => {
      const id = a.asset_id || a.name;
      if (!id || seenAssetIds.has(id)) return;
      if (trailerKeys && ![a.asset_id, a.trailer_number, a.details?.name].some(k => k && trailerKeys.has(trailerKey(k)))) return;
      seenAssetIds.add(id);
      uniqueAssets.push(a);
    });

    // Preserve fresher live telemetry positions across 30s poll
    if (assetsList.value.length > 0) {
      const liveMap = new Map();
      assetsList.value.forEach(a => {
        const id = a.asset_id || a.name;
        if (id && a.latitude && a.longitude) {
          liveMap.set(id, {
            latitude: a.latitude,
            longitude: a.longitude,
            speed: a.speed,
            ignition: a.ignition,
            area: a.area,
          });
        }
      });
      uniqueAssets.forEach(a => {
        const id = a.asset_id || a.name;
        const live = liveMap.get(id);
        if (live && live.latitude && live.longitude) {
          if (!a.latitude || !a.longitude || a.latitude === 0 || a.longitude === 0) {
            Object.assign(a, live);
          }
        }
      });
    }
    assetsList.value = uniqueAssets;

    // Refresh selectedAsset in-place
    if (selectedAsset.value) {
      const refreshedSel = uniqueAssets.find(a => 
        (a.asset_id && a.asset_id === selectedAsset.value.asset_id) ||
        (a.name && a.name === selectedAsset.value.name)
      );
      if (refreshedSel) {
        const liveLat = selectedAsset.value.latitude;
        const liveLng = selectedAsset.value.longitude;
        const liveSpeed = selectedAsset.value.speed;
        Object.assign(selectedAsset.value, refreshedSel);
        if (liveLat && liveLng && (!refreshedSel.latitude || !refreshedSel.longitude)) {
          selectedAsset.value.latitude = liveLat;
          selectedAsset.value.longitude = liveLng;
          selectedAsset.value.speed = liveSpeed;
        }
      }
    }

    dashboardStats.value.total_vehicles = uniqueVehicles.length;
    dashboardStats.value.total_assets = assetsList.value.length;
    dashboardStats.value.active_vehicles = uniqueVehicles.filter(v => {
      const s = getVehicleDetailedStatus(v);
      const spd = parseFloat(v.speed || 0);
      return s === 'moving' || spd > 2 || (v.status || '').toLowerCase() === 'moving' || v.status === 'L';
    }).length;
    dashboardStats.value.idle_vehicles = uniqueVehicles.filter(v => {
      const s = getVehicleDetailedStatus(v);
      return s === 'idle' || (v.status || '').toLowerCase() === 'idle' || v.status === 'A';
    }).length;

    if (L && map && (vehiclesList.value.length > 0 || assetsList.value.length > 0)) {
      updateMapMarkers();
      if (!hasInitialFit.value) { 
        hasInitialFit.value = true; 
        fitMapToFleet();
      }
    }
    
    lastUpdated.value = new Date();
  } catch (error) { 
    console.error("Critical Sync Error:", error); 
  } finally { 
    isLoading.value = false; 
    isDashboardFetching = false;
    if (pendingDashboardFetch) {
      pendingDashboardFetch = false;
      fetchDashboardData();
    }
  }
};

// *** Dashcam Helper Functions ***
const hlsVideoRef = ref(null);

const fetchLiveStream = async () => {
  if (!selectedVehicle.value) return;
  camLiveLoading.value = true;
  camLiveError.value = null;
  camLiveStream.value = null;
  try {
    const res = await apiClient.get(
      getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.timescale_telemetry.get_live_stream'),
      { params: { objectno: selectedVehicle.value.vehicle_id } }
    );
    const msg = res.data?.message;
    if (msg?.success) {
      camLiveStream.value = msg;
      await nextTick();
      initHlsPlayer();
    } else {
      camLiveError.value = msg?.error || 'Camera offline or device unreachable';
    }
  } catch (e) {
    camLiveError.value = 'Failed to connect to dashcam';
    console.error('Live stream fetch error:', e);
  } finally {
    camLiveLoading.value = false;
  }
};

const initHlsPlayer = async () => {
  // We no longer use hls.js because the Tracksolid API returns a web player iframe URL
  if (!camLiveStream.value) return;
  const streamUrl = activeCamChannel.value === 1 ? camLiveStream.value.channel_1 : camLiveStream.value.channel_2;
  if (!streamUrl) { camLiveError.value = `Channel ${activeCamChannel.value} not available`; return; }
};

const handleCamAlertClick = async (notif) => {
  activeDetailTab.value = 'camera';
  selectedCamAlert.value = notif;
  camAlertClipUrl.value = null;
  camAlertClipLoading.value = true;
  try {
    const res = await apiClient.get(
      getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.timescale_telemetry.get_signed_clip_url'),
      { params: { s3_key: notif.cam_alert_s3_key } }
    );
    const msg = res.data?.message;
    if (msg?.success) { camAlertClipUrl.value = msg.url; }
    else { console.warn('Failed to get clip URL:', msg?.error); }
  } catch (e) { console.error('Clip URL fetch error:', e); }
  finally { camAlertClipLoading.value = false; }
};

// Watch for detail tab changes → close playback if leaving orders tab
watch(() => activeDetailTab.value, (newTab) => {
  if (newTab !== 'orders') {
    closeOrderPlayback();
  }
  if (newTab === 'camera' && !camLiveStream.value && !camLiveLoading.value) {
    fetchLiveStream();
  }
});

// Watch for side tab changes → close playback
watch(() => activeSideTab.value, () => {
  closeOrderPlayback();
});

const vehicleKey = (v) => String(v?.vehicle_id || v?.vehicle_number || v?.name || '').replace(/\s+/g, '').toUpperCase();

// Selected vehicle opened / closed -> redraw markers (only that one while open) and centre on it
const focusSelectedOnMap = () => {
  if (!map) return;
  updateMapMarkers();
  const v = showFullDetails.value ? selectedVehicle.value : null;
  if (!v) return;
  const live = vehiclesList.value.find(x => vehicleKey(x) === vehicleKey(v)) || v;
  const lat = normalizeCoord(live.latitude), lng = normalizeCoord(live.longitude);
  if (lat === 0 || lng === 0) return;
  map.setView([lat, lng], Math.max(map.getZoom(), 15), { animate: false });
  map.panBy([200, 0], { animate: false });     // keep the marker clear of the details panel on the right
};
watch([() => vehicleKey(selectedVehicle.value), () => showFullDetails.value], () => nextTick(focusSelectedOnMap));

// Watch for selected vehicle changes → close playback immediately
watch(() => selectedVehicle.value, (newVeh, oldVeh) => {
  if (!newVeh || (oldVeh && (newVeh.vehicle_id !== oldVeh.vehicle_id && newVeh.name !== oldVeh.name))) {
    closeOrderPlayback();
  }
});

const toggleMapMode = () => {
  if (mapMode.value === 'street') { map.removeLayer(streetLayer); satelliteLayer.addTo(map); mapMode.value = 'satellite'; } 
  else { map.removeLayer(satelliteLayer); streetLayer.addTo(map); mapMode.value = 'street'; }
};


// Self-contained Leaflet MarkerCluster plugin definition (zero-dependency & CSP-compliant)
const setupMarkerCluster = (L) => {
  if (!L || typeof L.markerClusterGroup === 'function') return L;
  (function(e) {
    "use strict";var t=L.MarkerClusterGroup=L.FeatureGroup.extend({options:{maxClusterRadius:80,iconCreateFunction:null,clusterPane:L.Marker.prototype.options.pane,spiderfyOnEveryZoom:!1,spiderfyOnMaxZoom:!0,showCoverageOnHover:!0,zoomToBoundsOnClick:!0,singleMarkerMode:!1,disableClusteringAtZoom:null,removeOutsideVisibleBounds:!0,animate:!0,animateAddingMarkers:!1,spiderfyShapePositions:null,spiderfyDistanceMultiplier:1,spiderLegPolylineOptions:{weight:1.5,color:"#222",opacity:.5},chunkedLoading:!1,chunkInterval:200,chunkDelay:50,chunkProgress:null,polygonOptions:{}},initialize:function(e){L.Util.setOptions(this,e),this.options.iconCreateFunction||(this.options.iconCreateFunction=this._defaultIconCreateFunction),this._featureGroup=L.featureGroup(),this._featureGroup.addEventParent(this),this._nonPointGroup=L.featureGroup(),this._nonPointGroup.addEventParent(this),this._inZoomAnimation=0,this._needsClustering=[],this._needsRemoving=[],this._currentShownBounds=null,this._queue=[],this._childMarkerEventHandlers={dragstart:this._childMarkerDragStart,move:this._childMarkerMoved,dragend:this._childMarkerDragEnd};var t=L.DomUtil.TRANSITION&&this.options.animate;L.extend(this,t?this._withAnimation:this._noAnimation),this._markerCluster=t?L.MarkerCluster:L.MarkerClusterNonAnimated},addLayer:function(e){if(e instanceof L.LayerGroup)return this.addLayers([e]);if(!e.getLatLng)return this._nonPointGroup.addLayer(e),this.fire("layeradd",{layer:e}),this;if(!this._map)return this._needsClustering.push(e),this.fire("layeradd",{layer:e}),this;if(this.hasLayer(e))return this;this._unspiderfy&&this._unspiderfy(),this._addLayer(e,this._maxZoom),this.fire("layeradd",{layer:e}),this._topClusterLevel._recalculateBounds(),this._refreshClustersIcons();var t=e,i=this._zoom;if(e.__parent)for(;t.__parent._zoom>=i;)t=t.__parent;return this._currentShownBounds.contains(t.getLatLng())&&(this.options.animateAddingMarkers?this._animationAddLayer(e,t):this._animationAddLayerNonAnimated(e,t)),this},removeLayer:function(e){return e instanceof L.LayerGroup?this.removeLayers([e]):(e.getLatLng?this._map?e.__parent&&(this._unspiderfy&&(this._unspiderfy(),this._unspiderfyLayer(e)),this._removeLayer(e,!0),this.fire("layerremove",{layer:e}),this._topClusterLevel._recalculateBounds(),this._refreshClustersIcons(),e.off(this._childMarkerEventHandlers,this),this._featureGroup.hasLayer(e)&&(this._featureGroup.removeLayer(e),e.clusterShow&&e.clusterShow())):(!this._arraySplice(this._needsClustering,e)&&this.hasLayer(e)&&this._needsRemoving.push({layer:e,latlng:e._latlng}),this.fire("layerremove",{layer:e})):(this._nonPointGroup.removeLayer(e),this.fire("layerremove",{layer:e})),this)},addLayers:function(n,s){if(!L.Util.isArray(n))return this.addLayer(n);var o,a=this._featureGroup,h=this._nonPointGroup,l=this.options.chunkedLoading,u=this.options.chunkInterval,_=this.options.chunkProgress,d=n.length,p=0,c=!0;if(this._map){var f=(new Date).getTime(),m=L.bind(function(){var e=(new Date).getTime();for(this._map&&this._unspiderfy&&this._unspiderfy();p<d;p++){if(l&&p%200==0){var t=(new Date).getTime()-e;if(u<t)break}if((o=n[p])instanceof L.LayerGroup)c&&(n=n.slice(),c=!1),this._extractNonGroupLayers(o,n),d=n.length;else if(o.getLatLng){if(!this.hasLayer(o)&&(this._addLayer(o,this._maxZoom),s||this.fire("layeradd",{layer:o}),o.__parent&&2===o.__parent.getChildCount())){var i=o.__parent.getAllChildMarkers(),r=i[0]===o?i[1]:i[0];a.removeLayer(r)}}else h.addLayer(o),s||this.fire("layeradd",{layer:o})}_&&_(p,d,(new Date).getTime()-f),p===d?(this._topClusterLevel._recalculateBounds(),this._refreshClustersIcons(),this._topClusterLevel._recursivelyAddChildrenToMap(null,this._zoom,this._currentShownBounds)):setTimeout(m,this.options.chunkDelay)},this);m()}else for(var e=this._needsClustering;p<d;p++)(o=n[p])instanceof L.LayerGroup?(c&&(n=n.slice(),c=!1),this._extractNonGroupLayers(o,n),d=n.length):o.getLatLng?this.hasLayer(o)||e.push(o):h.addLayer(o);return this},removeLayers:function(e){var t,i,r=e.length,n=this._featureGroup,s=this._nonPointGroup,o=!0;if(!this._map){for(t=0;t<r;t++)(i=e[t])instanceof L.LayerGroup?(o&&(e=e.slice(),o=!1),this._extractNonGroupLayers(i,e),r=e.length):(this._arraySplice(this._needsClustering,i),s.removeLayer(i),this.hasLayer(i)&&this._needsRemoving.push({layer:i,latlng:i._latlng}),this.fire("layerremove",{layer:i}));return this}if(this._unspiderfy){this._unspiderfy();var a=e.slice(),h=r;for(t=0;t<h;t++)(i=a[t])instanceof L.LayerGroup?(this._extractNonGroupLayers(i,a),h=a.length):this._unspiderfyLayer(i)}for(t=0;t<r;t++)(i=e[t])instanceof L.LayerGroup?(o&&(e=e.slice(),o=!1),this._extractNonGroupLayers(i,e),r=e.length):i.__parent?(this._removeLayer(i,!0,!0),this.fire("layerremove",{layer:i}),n.hasLayer(i)&&(n.removeLayer(i),i.clusterShow&&i.clusterShow())):(s.removeLayer(i),this.fire("layerremove",{layer:i}));return this._topClusterLevel._recalculateBounds(),this._refreshClustersIcons(),this._topClusterLevel._recursivelyAddChildrenToMap(null,this._zoom,this._currentShownBounds),this},clearLayers:function(){return this._map||(this._needsClustering=[],this._needsRemoving=[],delete this._gridClusters,delete this._gridUnclustered),this._noanimationUnspiderfy&&this._noanimationUnspiderfy(),this._featureGroup.clearLayers(),this._nonPointGroup.clearLayers(),this.eachLayer(function(e){e.off(this._childMarkerEventHandlers,this),delete e.__parent},this),this._map&&this._generateInitialClusters(),this},getBounds:function(){var e=new L.LatLngBounds;this._topClusterLevel&&e.extend(this._topClusterLevel._bounds);for(var t=this._needsClustering.length-1;0<=t;t--)e.extend(this._needsClustering[t].getLatLng());return e.extend(this._nonPointGroup.getBounds()),e},eachLayer:function(e,t){var i,r,n,s=this._needsClustering.slice(),o=this._needsRemoving;for(this._topClusterLevel&&this._topClusterLevel.getAllChildMarkers(s),r=s.length-1;0<=r;r--){for(i=!0,n=o.length-1;0<=n;n--)if(o[n].layer===s[r]){i=!1;break}i&&e.call(t,s[r])}this._nonPointGroup.eachLayer(e,t)},getLayers:function(){var t=[];return this.eachLayer(function(e){t.push(e)}),t},getLayer:function(t){var i=null;return t=parseInt(t,10),this.eachLayer(function(e){L.stamp(e)===t&&(i=e)}),i},hasLayer:function(e){if(!e)return!1;var t,i=this._needsClustering;for(t=i.length-1;0<=t;t--)if(i[t]===e)return!0;for(t=(i=this._needsRemoving).length-1;0<=t;t--)if(i[t].layer===e)return!1;return!(!e.__parent||e.__parent._group!==this)||this._nonPointGroup.hasLayer(e)},zoomToShowLayer:function(e,t){var i=this._map;"function"!=typeof t&&(t=function(){});var r=function(){!i.hasLayer(e)&&!i.hasLayer(e.__parent)||this._inZoomAnimation||(this._map.off("moveend",r,this),this.off("animationend",r,this),i.hasLayer(e)?t():e.__parent._icon&&(this.once("spiderfied",t,this),e.__parent.spiderfy()))};e._icon&&this._map.getBounds().contains(e.getLatLng())?t():e.__parent._zoom<Math.round(this._map._zoom)?(this._map.on("moveend",r,this),this._map.panTo(e.getLatLng())):(this._map.on("moveend",r,this),this.on("animationend",r,this),e.__parent.zoomToBounds())},onAdd:function(e){var t,i,r;if(this._map=e,!isFinite(this._map.getMaxZoom()))throw"Map has no maxZoom specified";for(this._featureGroup.addTo(e),this._nonPointGroup.addTo(e),this._gridClusters||this._generateInitialClusters(),this._maxLat=e.options.crs.projection.MAX_LATITUDE,t=0,i=this._needsRemoving.length;t<i;t++)(r=this._needsRemoving[t]).newlatlng=r.layer._latlng,r.layer._latlng=r.latlng;for(t=0,i=this._needsRemoving.length;t<i;t++)r=this._needsRemoving[t],this._removeLayer(r.layer,!0),r.layer._latlng=r.newlatlng;this._needsRemoving=[],this._zoom=Math.round(this._map._zoom),this._currentShownBounds=this._getExpandedVisibleBounds(),this._map.on("zoomend",this._zoomEnd,this),this._map.on("moveend",this._moveEnd,this),this._spiderfierOnAdd&&this._spiderfierOnAdd(),this._bindEvents(),i=this._needsClustering,this._needsClustering=[],this.addLayers(i,!0)},onRemove:function(e){e.off("zoomend",this._zoomEnd,this),e.off("moveend",this._moveEnd,this),this._unbindEvents(),this._map._mapPane.className=this._map._mapPane.className.replace(" leaflet-cluster-anim",""),this._spiderfierOnRemove&&this._spiderfierOnRemove(),delete this._maxLat,this._hideCoverage(),this._featureGroup.remove(),this._nonPointGroup.remove(),this._featureGroup.clearLayers(),this._map=null},getVisibleParent:function(e){for(var t=e;t&&!t._icon;)t=t.__parent;return t||null},_arraySplice:function(e,t){for(var i=e.length-1;0<=i;i--)if(e[i]===t)return e.splice(i,1),!0},_removeFromGridUnclustered:function(e,t){for(var i=this._map,r=this._gridUnclustered,n=Math.floor(this._map.getMinZoom());n<=t&&r[t].removeObject(e,i.project(e.getLatLng(),t));t--);},_childMarkerDragStart:function(e){e.target.__dragStart=e.target._latlng},_childMarkerMoved:function(e){if(!this._ignoreMove&&!e.target.__dragStart){var t=e.target._popup&&e.target._popup.isOpen();this._moveChild(e.target,e.oldLatLng,e.latlng),t&&e.target.openPopup()}},_moveChild:function(e,t,i){e._latlng=t,this.removeLayer(e),e._latlng=i,this.addLayer(e)},_childMarkerDragEnd:function(e){var t=e.target.__dragStart;delete e.target.__dragStart,t&&this._moveChild(e.target,t,e.target._latlng)},_removeLayer:function(e,t,i){var r=this._gridClusters,n=this._gridUnclustered,s=this._featureGroup,o=this._map,a=Math.floor(this._map.getMinZoom());t&&this._removeFromGridUnclustered(e,this._maxZoom);var h,l=e.__parent,u=l._markers;for(this._arraySplice(u,e);l&&(l._childCount--,l._boundsNeedUpdate=!0,!(l._zoom<a));)t&&l._childCount<=1?(h=l._markers[0]===e?l._markers[1]:l._markers[0],r[l._zoom].removeObject(l,o.project(l._cLatLng,l._zoom)),n[l._zoom].addObject(h,o.project(h.getLatLng(),l._zoom)),this._arraySplice(l.__parent._childClusters,l),l.__parent._markers.push(h),h.__parent=l.__parent,l._icon&&(s.removeLayer(l),i||s.addLayer(h))):l._iconNeedsUpdate=!0,l=l.__parent;delete e.__parent},_isOrIsParent:function(e,t){for(;t;){if(e===t)return!0;t=t.parentNode}return!1},fire:function(e,t,i){if(t&&t.layer instanceof L.MarkerCluster){if(t.originalEvent&&this._isOrIsParent(t.layer._icon,t.originalEvent.relatedTarget))return;e="cluster"+e}L.FeatureGroup.prototype.fire.call(this,e,t,i)},listens:function(e,t){return L.FeatureGroup.prototype.listens.call(this,e,t)||L.FeatureGroup.prototype.listens.call(this,"cluster"+e,t)},_defaultIconCreateFunction:function(e){var t=e.getChildCount(),i=" marker-cluster-";return i+=t<10?"small":t<100?"medium":"large",new L.DivIcon({html:"<div><span>"+t+"</span></div>",className:"marker-cluster"+i,iconSize:new L.Point(40,40)})},_bindEvents:function(){var e=this._map,t=this.options.spiderfyOnMaxZoom,i=this.options.showCoverageOnHover,r=this.options.zoomToBoundsOnClick,n=this.options.spiderfyOnEveryZoom;(t||r||n)&&this.on("clusterclick clusterkeypress",this._zoomOrSpiderfy,this),i&&(this.on("clustermouseover",this._showCoverage,this),this.on("clustermouseout",this._hideCoverage,this),e.on("zoomend",this._hideCoverage,this))},_zoomOrSpiderfy:function(e){var t=e.layer,i=t;if("clusterkeypress"!==e.type||!e.originalEvent||13===e.originalEvent.keyCode){for(;1===i._childClusters.length;)i=i._childClusters[0];i._zoom===this._maxZoom&&i._childCount===t._childCount&&this.options.spiderfyOnMaxZoom?t.spiderfy():this.options.zoomToBoundsOnClick&&t.zoomToBounds(),this.options.spiderfyOnEveryZoom&&t.spiderfy(),e.originalEvent&&13===e.originalEvent.keyCode&&this._map._container.focus()}},_showCoverage:function(e){var t=this._map;this._inZoomAnimation||(this._shownPolygon&&t.removeLayer(this._shownPolygon),2<e.layer.getChildCount()&&e.layer!==this._spiderfied&&(this._shownPolygon=new L.Polygon(e.layer.getConvexHull(),this.options.polygonOptions),t.addLayer(this._shownPolygon)))},_hideCoverage:function(){this._shownPolygon&&(this._map.removeLayer(this._shownPolygon),this._shownPolygon=null)},_unbindEvents:function(){var e=this.options.spiderfyOnMaxZoom,t=this.options.showCoverageOnHover,i=this.options.zoomToBoundsOnClick,r=this.options.spiderfyOnEveryZoom,n=this._map;(e||i||r)&&this.off("clusterclick clusterkeypress",this._zoomOrSpiderfy,this),t&&(this.off("clustermouseover",this._showCoverage,this),this.off("clustermouseout",this._hideCoverage,this),n.off("zoomend",this._hideCoverage,this))},_zoomEnd:function(){this._map&&(this._mergeSplitClusters(),this._zoom=Math.round(this._map._zoom),this._currentShownBounds=this._getExpandedVisibleBounds())},_moveEnd:function(){if(!this._inZoomAnimation){var e=this._getExpandedVisibleBounds();this._topClusterLevel._recursivelyRemoveChildrenFromMap(this._currentShownBounds,Math.floor(this._map.getMinZoom()),this._zoom,e),this._topClusterLevel._recursivelyAddChildrenToMap(null,Math.round(this._map._zoom),e),this._currentShownBounds=e}},_generateInitialClusters:function(){var e=Math.ceil(this._map.getMaxZoom()),t=Math.floor(this._map.getMinZoom()),i=this.options.maxClusterRadius,r=i;"function"!=typeof i&&(r=function(){return i}),null!==this.options.disableClusteringAtZoom&&(e=this.options.disableClusteringAtZoom-1),this._maxZoom=e,this._gridClusters={},this._gridUnclustered={};for(var n=e;t<=n;n--)this._gridClusters[n]=new L.DistanceGrid(r(n)),this._gridUnclustered[n]=new L.DistanceGrid(r(n));this._topClusterLevel=new this._markerCluster(this,t-1)},_addLayer:function(e,t){var i,r,n=this._gridClusters,s=this._gridUnclustered,o=Math.floor(this._map.getMinZoom());for(this.options.singleMarkerMode&&this._overrideMarkerIcon(e),e.on(this._childMarkerEventHandlers,this);o<=t;t--){i=this._map.project(e.getLatLng(),t);var a=n[t].getNearObject(i);if(a)return a._addChild(e),void(e.__parent=a);if(a=s[t].getNearObject(i)){var h=a.__parent;h&&this._removeLayer(a,!1);var l=new this._markerCluster(this,t,a,e);n[t].addObject(l,this._map.project(l._cLatLng,t)),a.__parent=l;var u=e.__parent=l;for(r=t-1;r>h._zoom;r--)u=new this._markerCluster(this,r,u),n[r].addObject(u,this._map.project(a.getLatLng(),r));return h._addChild(u),void this._removeFromGridUnclustered(a,t)}s[t].addObject(e,i)}this._topClusterLevel._addChild(e),e.__parent=this._topClusterLevel},_refreshClustersIcons:function(){this._featureGroup.eachLayer(function(e){e instanceof L.MarkerCluster&&e._iconNeedsUpdate&&e._updateIcon()})},_enqueue:function(e){this._queue.push(e),this._queueTimeout||(this._queueTimeout=setTimeout(L.bind(this._processQueue,this),300))},_processQueue:function(){for(var e=0;e<this._queue.length;e++)this._queue[e].call(this);this._queue.length=0,clearTimeout(this._queueTimeout),this._queueTimeout=null},_mergeSplitClusters:function(){var e=Math.round(this._map._zoom);this._processQueue(),this._zoom<e&&this._currentShownBounds.intersects(this._getExpandedVisibleBounds())?(this._animationStart(),this._topClusterLevel._recursivelyRemoveChildrenFromMap(this._currentShownBounds,Math.floor(this._map.getMinZoom()),this._zoom,this._getExpandedVisibleBounds()),this._animationZoomIn(this._zoom,e)):this._zoom>e?(this._animationStart(),this._animationZoomOut(this._zoom,e)):this._moveEnd()},_getExpandedVisibleBounds:function(){return this.options.removeOutsideVisibleBounds?L.Browser.mobile?this._checkBoundsMaxLat(this._map.getBounds()):this._checkBoundsMaxLat(this._map.getBounds().pad(1)):this._mapBoundsInfinite},_checkBoundsMaxLat:function(e){var t=this._maxLat;return void 0!==t&&(e.getNorth()>=t&&(e._northEast.lat=1/0),e.getSouth()<=-t&&(e._southWest.lat=-1/0)),e},_animationAddLayerNonAnimated:function(e,t){if(t===e)this._featureGroup.addLayer(e);else if(2===t._childCount){t._addToMap();var i=t.getAllChildMarkers();this._featureGroup.removeLayer(i[0]),this._featureGroup.removeLayer(i[1])}else t._updateIcon()},_extractNonGroupLayers:function(e,t){var i,r=e.getLayers(),n=0;for(t=t||[];n<r.length;n++)(i=r[n])instanceof L.LayerGroup?this._extractNonGroupLayers(i,t):t.push(i);return t},_overrideMarkerIcon:function(e){return e.options.icon=this.options.iconCreateFunction({getChildCount:function(){return 1},getAllChildMarkers:function(){return[e]}})}});L.MarkerClusterGroup.include({_mapBoundsInfinite:new L.LatLngBounds(new L.LatLng(-1/0,-1/0),new L.LatLng(1/0,1/0))}),L.MarkerClusterGroup.include({_noAnimation:{_animationStart:function(){},_animationZoomIn:function(e,t){this._topClusterLevel._recursivelyRemoveChildrenFromMap(this._currentShownBounds,Math.floor(this._map.getMinZoom()),e),this._topClusterLevel._recursivelyAddChildrenToMap(null,t,this._getExpandedVisibleBounds()),this.fire("animationend")},_animationZoomOut:function(e,t){this._topClusterLevel._recursivelyRemoveChildrenFromMap(this._currentShownBounds,Math.floor(this._map.getMinZoom()),e),this._topClusterLevel._recursivelyAddChildrenToMap(null,t,this._getExpandedVisibleBounds()),this.fire("animationend")},_animationAddLayer:function(e,t){this._animationAddLayerNonAnimated(e,t)}},_withAnimation:{_animationStart:function(){this._map._mapPane.className+=" leaflet-cluster-anim",this._inZoomAnimation++},_animationZoomIn:function(n,s){var o,a=this._getExpandedVisibleBounds(),h=this._featureGroup,e=Math.floor(this._map.getMinZoom());this._ignoreMove=!0,this._topClusterLevel._recursively(a,n,e,function(e){var t,i=e._latlng,r=e._markers;for(a.contains(i)||(i=null),e._isSingleParent()&&n+1===s?(h.removeLayer(e),e._recursivelyAddChildrenToMap(null,s,a)):(e.clusterHide(),e._recursivelyAddChildrenToMap(i,s,a)),o=r.length-1;0<=o;o--)t=r[o],a.contains(t._latlng)||h.removeLayer(t)}),this._forceLayout(),this._topClusterLevel._recursivelyBecomeVisible(a,s),h.eachLayer(function(e){e instanceof L.MarkerCluster||!e._icon||e.clusterShow()}),this._topClusterLevel._recursively(a,n,s,function(e){e._recursivelyRestoreChildPositions(s)}),this._ignoreMove=!1,this._enqueue(function(){this._topClusterLevel._recursively(a,n,e,function(e){h.removeLayer(e),e.clusterShow()}),this._animationEnd()})},_animationZoomOut:function(e,t){this._animationZoomOutSingle(this._topClusterLevel,e-1,t),this._topClusterLevel._recursivelyAddChildrenToMap(null,t,this._getExpandedVisibleBounds()),this._topClusterLevel._recursivelyRemoveChildrenFromMap(this._currentShownBounds,Math.floor(this._map.getMinZoom()),e,this._getExpandedVisibleBounds())},_animationAddLayer:function(e,t){var i=this,r=this._featureGroup;r.addLayer(e),t!==e&&(2<t._childCount?(t._updateIcon(),this._forceLayout(),this._animationStart(),e._setPos(this._map.latLngToLayerPoint(t.getLatLng())),e.clusterHide(),this._enqueue(function(){r.removeLayer(e),e.clusterShow(),i._animationEnd()})):(this._forceLayout(),i._animationStart(),i._animationZoomOutSingle(t,this._map.getMaxZoom(),this._zoom)))}},_animationZoomOutSingle:function(t,i,r){var n=this._getExpandedVisibleBounds(),s=Math.floor(this._map.getMinZoom());t._recursivelyAnimateChildrenInAndAddSelfToMap(n,s,i+1,r);var o=this;this._forceLayout(),t._recursivelyBecomeVisible(n,r),this._enqueue(function(){if(1===t._childCount){var e=t._markers[0];this._ignoreMove=!0,e.setLatLng(e.getLatLng()),this._ignoreMove=!1,e.clusterShow&&e.clusterShow()}else t._recursively(n,r,s,function(e){e._recursivelyRemoveChildrenFromMap(n,s,i+1)});o._animationEnd()})},_animationEnd:function(){this._map&&(this._map._mapPane.className=this._map._mapPane.className.replace(" leaflet-cluster-anim","")),this._inZoomAnimation--,this.fire("animationend")},_forceLayout:function(){L.Util.falseFn(document.body.offsetWidth)}}),L.markerClusterGroup=function(e){return new L.MarkerClusterGroup(e)};var i=L.MarkerCluster=L.Marker.extend({options:L.Icon.prototype.options,initialize:function(e,t,i,r){L.Marker.prototype.initialize.call(this,i?i._cLatLng||i.getLatLng():new L.LatLng(0,0),{icon:this,pane:e.options.clusterPane}),this._group=e,this._zoom=t,this._markers=[],this._childClusters=[],this._childCount=0,this._iconNeedsUpdate=!0,this._boundsNeedUpdate=!0,this._bounds=new L.LatLngBounds,i&&this._addChild(i),r&&this._addChild(r)},getAllChildMarkers:function(e,t){e=e||[];for(var i=this._childClusters.length-1;0<=i;i--)this._childClusters[i].getAllChildMarkers(e,t);for(var r=this._markers.length-1;0<=r;r--)t&&this._markers[r].__dragStart||e.push(this._markers[r]);return e},getChildCount:function(){return this._childCount},zoomToBounds:function(e){for(var t,i=this._childClusters.slice(),r=this._group._map,n=r.getBoundsZoom(this._bounds),s=this._zoom+1,o=r.getZoom();0<i.length&&s<n;){s++;var a=[];for(t=0;t<i.length;t++)a=a.concat(i[t]._childClusters);i=a}s<n?this._group._map.setView(this._latlng,s):n<=o?this._group._map.setView(this._latlng,o+1):this._group._map.fitBounds(this._bounds,e)},getBounds:function(){var e=new L.LatLngBounds;return e.extend(this._bounds),e},_updateIcon:function(){this._iconNeedsUpdate=!0,this._icon&&this.setIcon(this)},createIcon:function(){return this._iconNeedsUpdate&&(this._iconObj=this._group.options.iconCreateFunction(this),this._iconNeedsUpdate=!1),this._iconObj.createIcon()},createShadow:function(){return this._iconObj.createShadow()},_addChild:function(e,t){this._iconNeedsUpdate=!0,this._boundsNeedUpdate=!0,this._setClusterCenter(e),e instanceof L.MarkerCluster?(t||(this._childClusters.push(e),e.__parent=this),this._childCount+=e._childCount):(t||this._markers.push(e),this._childCount++),this.__parent&&this.__parent._addChild(e,!0)},_setClusterCenter:function(e){this._cLatLng||(this._cLatLng=e._cLatLng||e._latlng)},_resetBounds:function(){var e=this._bounds;e._southWest&&(e._southWest.lat=1/0,e._southWest.lng=1/0),e._northEast&&(e._northEast.lat=-1/0,e._northEast.lng=-1/0)},_recalculateBounds:function(){var e,t,i,r,n=this._markers,s=this._childClusters,o=0,a=0,h=this._childCount;if(0!==h){for(this._resetBounds(),e=0;e<n.length;e++)i=n[e]._latlng,this._bounds.extend(i),o+=i.lat,a+=i.lng;for(e=0;e<s.length;e++)(t=s[e])._boundsNeedUpdate&&t._recalculateBounds(),this._bounds.extend(t._bounds),i=t._wLatLng,r=t._childCount,o+=i.lat*r,a+=i.lng*r;this._latlng=this._wLatLng=new L.LatLng(o/h,a/h),this._boundsNeedUpdate=!1}},_addToMap:function(e){e&&(this._backupLatlng=this._latlng,this.setLatLng(e)),this._group._featureGroup.addLayer(this)},_recursivelyAnimateChildrenIn:function(e,n,t){this._recursively(e,this._group._map.getMinZoom(),t-1,function(e){var t,i,r=e._markers;for(t=r.length-1;0<=t;t--)(i=r[t])._icon&&(i._setPos(n),i.clusterHide())},function(e){var t,i,r=e._childClusters;for(t=r.length-1;0<=t;t--)(i=r[t])._icon&&(i._setPos(n),i.clusterHide())})},_recursivelyAnimateChildrenInAndAddSelfToMap:function(t,i,r,n){this._recursively(t,n,i,function(e){e._recursivelyAnimateChildrenIn(t,e._group._map.latLngToLayerPoint(e.getLatLng()).round(),r),e._isSingleParent()&&r-1===n?(e.clusterShow(),e._recursivelyRemoveChildrenFromMap(t,i,r)):e.clusterHide(),e._addToMap()})},_recursivelyBecomeVisible:function(e,t){this._recursively(e,this._group._map.getMinZoom(),t,null,function(e){e.clusterShow()})},_recursivelyAddChildrenToMap:function(r,n,s){this._recursively(s,this._group._map.getMinZoom()-1,n,function(e){if(n!==e._zoom)for(var t=e._markers.length-1;0<=t;t--){var i=e._markers[t];s.contains(i._latlng)&&(r&&(i._backupLatlng=i.getLatLng(),i.setLatLng(r),i.clusterHide&&i.clusterHide()),e._group._featureGroup.addLayer(i))}},function(e){e._addToMap(r)})},_recursivelyRestoreChildPositions:function(e){for(var t=this._markers.length-1;0<=t;t--){var i=this._markers[t];i._backupLatlng&&(i.setLatLng(i._backupLatlng),delete i._backupLatlng)}if(e-1===this._zoom)for(var r=this._childClusters.length-1;0<=r;r--)this._childClusters[r]._restorePosition();else for(var n=this._childClusters.length-1;0<=n;n--)this._childClusters[n]._recursivelyRestoreChildPositions(e)},_restorePosition:function(){this._backupLatlng&&(this.setLatLng(this._backupLatlng),delete this._backupLatlng)},_recursivelyRemoveChildrenFromMap:function(e,t,i,r){var n,s;this._recursively(e,t-1,i-1,function(e){for(s=e._markers.length-1;0<=s;s--)n=e._markers[s],r&&r.contains(n._latlng)||(e._group._featureGroup.removeLayer(n),n.clusterShow&&n.clusterShow())},function(e){for(s=e._childClusters.length-1;0<=s;s--)n=e._childClusters[s],r&&r.contains(n._latlng)||(e._group._featureGroup.removeLayer(n),n.clusterShow&&n.clusterShow())})},_recursively:function(e,t,i,r,n){var s,o,a=this._childClusters,h=this._zoom;if(t<=h&&(r&&r(this),n&&h===i&&n(this)),h<t||h<i)for(s=a.length-1;0<=s;s--)(o=a[s])._boundsNeedUpdate&&o._recalculateBounds(),e.intersects(o._bounds)&&o._recursively(e,t,i,r,n)},_isSingleParent:function(){return 0<this._childClusters.length&&this._childClusters[0]._childCount===this._childCount}});L.Marker.include({clusterHide:function(){var e=this.options.opacity;return this.setOpacity(0),this.options.opacity=e,this},clusterShow:function(){return this.setOpacity(this.options.opacity)}}),L.DistanceGrid=function(e){this._cellSize=e,this._sqCellSize=e*e,this._grid={},this._objectPoint={}},L.DistanceGrid.prototype={addObject:function(e,t){var i=this._getCoord(t.x),r=this._getCoord(t.y),n=this._grid,s=n[r]=n[r]||{},o=s[i]=s[i]||[],a=L.Util.stamp(e);this._objectPoint[a]=t,o.push(e)},updateObject:function(e,t){this.removeObject(e),this.addObject(e,t)},removeObject:function(e,t){var i,r,n=this._getCoord(t.x),s=this._getCoord(t.y),o=this._grid,a=o[s]=o[s]||{},h=a[n]=a[n]||[];for(delete this._objectPoint[L.Util.stamp(e)],i=0,r=h.length;i<r;i++)if(h[i]===e)return h.splice(i,1),1===r&&delete a[n],!0},eachObject:function(e,t){var i,r,n,s,o,a,h=this._grid;for(i in h)for(r in o=h[i])for(n=0,s=(a=o[r]).length;n<s;n++)e.call(t,a[n])&&(n--,s--)},getNearObject:function(e){var t,i,r,n,s,o,a,h,l=this._getCoord(e.x),u=this._getCoord(e.y),_=this._objectPoint,d=this._sqCellSize,p=null;for(t=u-1;t<=u+1;t++)if(n=this._grid[t])for(i=l-1;i<=l+1;i++)if(s=n[i])for(r=0,o=s.length;r<o;r++)a=s[r],((h=this._sqDist(_[L.Util.stamp(a)],e))<d||h<=d&&null===p)&&(d=h,p=a);return p},_getCoord:function(e){var t=Math.floor(e/this._cellSize);return isFinite(t)?t:e},_sqDist:function(e,t){var i=t.x-e.x,r=t.y-e.y;return i*i+r*r}},L.QuickHull={getDistant:function(e,t){var i=t[1].lat-t[0].lat;return(t[0].lng-t[1].lng)*(e.lat-t[0].lat)+i*(e.lng-t[0].lng)},findMostDistantPointFromBaseLine:function(e,t){var i,r,n,s=0,o=null,a=[];for(i=t.length-1;0<=i;i--)r=t[i],0<(n=this.getDistant(r,e))&&(a.push(r),s<n&&(s=n,o=r));return{maxPoint:o,newPoints:a}},buildConvexHull:function(e,t){var i=[],r=this.findMostDistantPointFromBaseLine(e,t);return r.maxPoint?i=(i=i.concat(this.buildConvexHull([e[0],r.maxPoint],r.newPoints))).concat(this.buildConvexHull([r.maxPoint,e[1]],r.newPoints)):[e[0]]},getConvexHull:function(e){var t,i=!1,r=!1,n=!1,s=!1,o=null,a=null,h=null,l=null,u=null,_=null;for(t=e.length-1;0<=t;t--){var d=e[t];(!1===i||d.lat>i)&&(i=(o=d).lat),(!1===r||d.lat<r)&&(r=(a=d).lat),(!1===n||d.lng>n)&&(n=(h=d).lng),(!1===s||d.lng<s)&&(s=(l=d).lng)}return u=r!==i?(_=a,o):(_=l,h),[].concat(this.buildConvexHull([_,u],e),this.buildConvexHull([u,_],e))}},L.MarkerCluster.include({getConvexHull:function(){var e,t,i=this.getAllChildMarkers(),r=[];for(t=i.length-1;0<=t;t--)e=i[t].getLatLng(),r.push(e);return L.QuickHull.getConvexHull(r)}}),L.MarkerCluster.include({_2PI:2*Math.PI,_circleFootSeparation:25,_circleStartAngle:0,_spiralFootSeparation:28,_spiralLengthStart:11,_spiralLengthFactor:5,_circleSpiralSwitchover:9,spiderfy:function(){if(this._group._spiderfied!==this&&!this._group._inZoomAnimation){var e,t=this.getAllChildMarkers(null,!0),i=this._group._map.latLngToLayerPoint(this._latlng);this._group._unspiderfy(),e=(this._group._spiderfied=this)._group.options.spiderfyShapePositions?this._group.options.spiderfyShapePositions(t.length,i):t.length>=this._circleSpiralSwitchover?this._generatePointsSpiral(t.length,i):(i.y+=10,this._generatePointsCircle(t.length,i)),this._animationSpiderfy(t,e)}},unspiderfy:function(e){this._group._inZoomAnimation||(this._animationUnspiderfy(e),this._group._spiderfied=null)},_generatePointsCircle:function(e,t){var i,r,n=this._group.options.spiderfyDistanceMultiplier*this._circleFootSeparation*(2+e)/this._2PI,s=this._2PI/e,o=[];for(n=Math.max(n,35),o.length=e,i=0;i<e;i++)r=this._circleStartAngle+i*s,o[i]=new L.Point(t.x+n*Math.cos(r),t.y+n*Math.sin(r))._round();return o},_generatePointsSpiral:function(e,t){var i,r=this._group.options.spiderfyDistanceMultiplier,n=r*this._spiralLengthStart,s=r*this._spiralFootSeparation,o=r*this._spiralLengthFactor*this._2PI,a=0,h=[];for(i=h.length=e;0<=i;i--)i<e&&(h[i]=new L.Point(t.x+n*Math.cos(a),t.y+n*Math.sin(a))._round()),n+=o/(a+=s/n+5e-4*i);return h},_noanimationUnspiderfy:function(){var e,t,i=this._group,r=i._map,n=i._featureGroup,s=this.getAllChildMarkers(null,!0);for(i._ignoreMove=!0,this.setOpacity(1),t=s.length-1;0<=t;t--)e=s[t],n.removeLayer(e),e._preSpiderfyLatlng&&(e.setLatLng(e._preSpiderfyLatlng),delete e._preSpiderfyLatlng),e.setZIndexOffset&&e.setZIndexOffset(0),e._spiderLeg&&(r.removeLayer(e._spiderLeg),delete e._spiderLeg);i.fire("unspiderfied",{cluster:this,markers:s}),i._ignoreMove=!1,i._spiderfied=null}}),L.MarkerClusterNonAnimated=L.MarkerCluster.extend({_animationSpiderfy:function(e,t){var i,r,n,s,o=this._group,a=o._map,h=o._featureGroup,l=this._group.options.spiderLegPolylineOptions;for(o._ignoreMove=!0,i=0;i<e.length;i++)s=a.layerPointToLatLng(t[i]),r=e[i],n=new L.Polyline([this._latlng,s],l),a.addLayer(n),r._spiderLeg=n,r._preSpiderfyLatlng=r._latlng,r.setLatLng(s),r.setZIndexOffset&&r.setZIndexOffset(1e6),h.addLayer(r);this.setOpacity(.3),o._ignoreMove=!1,o.fire("spiderfied",{cluster:this,markers:e})},_animationUnspiderfy:function(){this._noanimationUnspiderfy()}}),L.MarkerCluster.include({_animationSpiderfy:function(e,t){var i,r,n,s,o,a,h=this,l=this._group,u=l._map,_=l._featureGroup,d=this._latlng,p=u.latLngToLayerPoint(d),c=L.Path.SVG,f=L.extend({},this._group.options.spiderLegPolylineOptions),m=f.opacity;for(void 0===m&&(m=L.MarkerClusterGroup.prototype.options.spiderLegPolylineOptions.opacity),c?(f.opacity=0,f.className=(f.className||"")+" leaflet-cluster-spider-leg"):f.opacity=m,l._ignoreMove=!0,i=0;i<e.length;i++)r=e[i],a=u.layerPointToLatLng(t[i]),n=new L.Polyline([d,a],f),u.addLayer(n),r._spiderLeg=n,c&&(o=(s=n._path).getTotalLength()+.1,s.style.strokeDasharray=o,s.style.strokeDashoffset=o),r.setZIndexOffset&&r.setZIndexOffset(1e6),r.clusterHide&&r.clusterHide(),_.addLayer(r),r._setPos&&r._setPos(p);for(l._forceLayout(),l._animationStart(),i=e.length-1;0<=i;i--)a=u.layerPointToLatLng(t[i]),(r=e[i])._preSpiderfyLatlng=r._latlng,r.setLatLng(a),r.clusterShow&&r.clusterShow(),c&&((s=(n=r._spiderLeg)._path).style.strokeDashoffset=0,n.setStyle({opacity:m}));this.setOpacity(.3),l._ignoreMove=!1,setTimeout(function(){l._animationEnd(),l.fire("spiderfied",{cluster:h,markers:e})},200)},_animationUnspiderfy:function(e){var t,i,r,n,s,o,a=this,h=this._group,l=h._map,u=h._featureGroup,_=e?l._latLngToNewLayerPoint(this._latlng,e.zoom,e.center):l.latLngToLayerPoint(this._latlng),d=this.getAllChildMarkers(null,!0),p=L.Path.SVG;for(h._ignoreMove=!0,h._animationStart(),this.setOpacity(1),i=d.length-1;0<=i;i--)(t=d[i])._preSpiderfyLatlng&&(t.closePopup(),t.setLatLng(t._preSpiderfyLatlng),delete t._preSpiderfyLatlng,o=!0,t._setPos&&(t._setPos(_),o=!1),t.clusterHide&&(t.clusterHide(),o=!1),o&&u.removeLayer(t),p&&(s=(n=(r=t._spiderLeg)._path).getTotalLength()+.1,n.style.strokeDashoffset=s,r.setStyle({opacity:0})));h._ignoreMove=!1,setTimeout(function(){var e=0;for(i=d.length-1;0<=i;i--)(t=d[i])._spiderLeg&&e++;for(i=d.length-1;0<=i;i--)(t=d[i])._spiderLeg&&(t.clusterShow&&t.clusterShow(),t.setZIndexOffset&&t.setZIndexOffset(0),1<e&&u.removeLayer(t),l.removeLayer(t._spiderLeg),delete t._spiderLeg);h._animationEnd(),h.fire("unspiderfied",{cluster:a,markers:d})},200)}}),L.MarkerClusterGroup.include({_spiderfied:null,unspiderfy:function(){this._unspiderfy.apply(this,arguments)},_spiderfierOnAdd:function(){this._map.on("click",this._unspiderfyWrapper,this),this._map.options.zoomAnimation&&this._map.on("zoomstart",this._unspiderfyZoomStart,this),this._map.on("zoomend",this._noanimationUnspiderfy,this),L.Browser.touch||this._map.getRenderer(this)},_spiderfierOnRemove:function(){this._map.off("click",this._unspiderfyWrapper,this),this._map.off("zoomstart",this._unspiderfyZoomStart,this),this._map.off("zoomanim",this._unspiderfyZoomAnim,this),this._map.off("zoomend",this._noanimationUnspiderfy,this),this._noanimationUnspiderfy()},_unspiderfyZoomStart:function(){this._map&&this._map.on("zoomanim",this._unspiderfyZoomAnim,this)},_unspiderfyZoomAnim:function(e){L.DomUtil.hasClass(this._map._mapPane,"leaflet-touching")||(this._map.off("zoomanim",this._unspiderfyZoomAnim,this),this._unspiderfy(e))},_unspiderfyWrapper:function(){this._unspiderfy()},_unspiderfy:function(e){this._spiderfied&&this._spiderfied.unspiderfy(e)},_noanimationUnspiderfy:function(){this._spiderfied&&this._spiderfied._noanimationUnspiderfy()},_unspiderfyLayer:function(e){e._spiderLeg&&(this._featureGroup.removeLayer(e),e.clusterShow&&e.clusterShow(),e.setZIndexOffset&&e.setZIndexOffset(0),this._map.removeLayer(e._spiderLeg),delete e._spiderLeg)}}),L.MarkerClusterGroup.include({refreshClusters:function(e){return e?e instanceof L.MarkerClusterGroup?e=e._topClusterLevel.getAllChildMarkers():e instanceof L.LayerGroup?e=e._layers:e instanceof L.MarkerCluster?e=e.getAllChildMarkers():e instanceof L.Marker&&(e=[e]):e=this._topClusterLevel.getAllChildMarkers(),this._flagParentsIconsNeedUpdate(e),this._refreshClustersIcons(),this.options.singleMarkerMode&&this._refreshSingleMarkerModeMarkers(e),this},_flagParentsIconsNeedUpdate:function(e){var t,i;for(t in e)for(i=e[t].__parent;i;)i._iconNeedsUpdate=!0,i=i.__parent},_refreshSingleMarkerModeMarkers:function(e){var t,i;for(t in e)i=e[t],this.hasLayer(i)&&i.setIcon(this._overrideMarkerIcon(i))}}),L.Marker.include({refreshIconOptions:function(e,t){var i=this.options.icon;return L.setOptions(i,e),this.setIcon(i),t&&this.__parent&&this.__parent._group.refreshClusters(this),this}}),e.MarkerClusterGroup=t,e.MarkerCluster=i,Object.defineProperty(e,"__esModule",{value:!0})
  })(L);
  return L;
};

onMounted(async () => {
  window.addEventListener('click', handleGlobalClick);
  window.addEventListener('resize', invalidateMapSize);
  await nextTick();

  Promise.all([
    fetchTransportSettings(),
    fetchDashboardData()
  ]);

  const leafletModule = await import('leaflet');
  L = leafletModule.default || leafletModule;
  if (typeof window !== 'undefined') {
    window.L = L;
    window.Leaflet = L;
  }
  if (typeof globalThis !== 'undefined') {
    globalThis.L = L;
  }
  
  setupMarkerCluster(L);

  const countryCfg = getDefaultCountryCenter();
  const startLat = countryCfg ? countryCfg.center[0] : 20;
  const startLng = countryCfg ? countryCfg.center[1] : 0;
  const startZoom = countryCfg ? countryCfg.zoom : 2;

  map = L.map(mapContainer.value, { zoomControl: false, minZoom: 2 }).setView([startLat, startLng], startZoom);

  map.on('zoomend', () => { 
    zoomLevel.value = map.getZoom(); 
    updateMapMarkers();
  });
  streetLayer = L.tileLayer('https://{s}.google.com/vt/lyrs=m&hl=en&x={x}&y={y}&z={z}', { subdomains: ['mt0', 'mt1', 'mt2', 'mt3'] });
  satelliteLayer = L.tileLayer('https://{s}.google.com/vt/lyrs=s,h&hl=en&x={x}&y={y}&z={z}', { subdomains: ['mt0', 'mt1', 'mt2', 'mt3'] });
  streetLayer.addTo(map);
  focusVehicleFromRoute();

  if (typeof L.markerClusterGroup === 'function') {
    markersClusterGroup = L.markerClusterGroup({
      showCoverageOnHover: false, 
      maxClusterRadius: 30,
      zoomToBoundsOnClick: false,
      iconCreateFunction: (cluster) => L.divIcon({
        html: `<div class="w-8 h-8 bg-blue-600 border-2 border-white rounded-full flex items-center justify-center text-white font-bold text-[11px] shadow-lg">${cluster.getChildCount()}</div>`,
        className: 'custom-cluster-marker',
        iconSize: L.point(32, 32),
        iconAnchor: L.point(16, 16)
      })
    });

    markersClusterGroup.on('clustermouseover', (a) => {
      const clusterMarkers = a.layer.getAllChildMarkers();
      let listHtml = `<div class="cluster-hover-list custom-scrollbar">`;
      
      clusterMarkers.forEach(marker => {
        const tempDiv = document.createElement('div');
        tempDiv.innerHTML = marker.getPopup() ? marker.getPopup().getContent() : '';
        const vId = marker.vehicleData?.title || tempDiv.querySelector('.vehicle-title')?.innerText?.trim() || marker.options?.title || 'Unknown';
        const rawStatus = marker.vehicleData?.status || tempDiv.querySelector('.status-indicator')?.innerText?.trim() || 'STOPPED';
        const vStatus = rawStatus.toUpperCase();
        const vColor = marker.vehicleData?.color || tempDiv.querySelector('.pulse-dot')?.style?.backgroundColor || (marker.options?.icon?.options?.html?.match(/background:\s*(#[a-fA-F0-9]+)/i)?.[1]) || '#3b82f6';

        listHtml += `
          <div class="cluster-item" onclick="window.handleClusterVehicleClick('${vId}')">
            <span class="item-dot" style="background: ${vColor}"></span>
            <span class="item-name">${vId}</span>
            <span class="item-status">${vStatus}</span>
            <i class="pi pi-chevron-right text-[8px]"></i>
          </div>`;
      });
      listHtml += `</div>`;

      L.popup({ closeButton: false, className: 'cluster-list-popup', offset: [0, -10] })
        .setLatLng(a.latlng)
        .setContent(listHtml)
        .openOn(map);
    });

    window.handleClusterVehicleClick = (vId) => {
      handleExpandSpecs(vId);
      map.closePopup();
    };
  } else {
    markersClusterGroup = L.layerGroup();
  }

  map.addLayer(markersClusterGroup);
  refreshInterval.value = setInterval(fetchDashboardData, 30000);
});

onBeforeUnmount(() => { window.removeEventListener('click', handleGlobalClick); window.removeEventListener('resize', invalidateMapSize); if (map) map.remove(); clearInterval(refreshInterval.value); if (awsLiveInterval.value) clearInterval(awsLiveInterval.value); });

const mapMarkersCache = new Map();
const updateMapMarkers = () => {
  if (!markersClusterGroup) return;

  // Strict User Story Requirement: In playback mode, NO LIVE fleet markers should be shown on the map!
  if (selectedPlaybackOrder.value) {
    markersClusterGroup.clearLayers();
    mapMarkersCache.clear();
    if (map && map.hasLayer(markersClusterGroup)) {
      map.removeLayer(markersClusterGroup);
    }
    return;
  }

  // Clear previous layers to prevent multiple markers stacking up and creating dark black circles
  markersClusterGroup.clearLayers();
  mapMarkersCache.clear();

  const isAssetTab = activeSideTab.value === 'assets';
  let data = isAssetTab ? filteredAssets.value : filteredVehicles.value;
  // A vehicle is open in the side panel -> show only that vehicle on the map
  const focusKey = (!isAssetTab && showFullDetails.value && selectedVehicle.value) ? vehicleKey(selectedVehicle.value) : '';
  if (focusKey) data = data.filter(v => vehicleKey(v) === focusKey);

  data.forEach(v => {
    const detailedStatus = getVehicleDetailedStatus(v);

    const lat = normalizeCoord(v.latitude);
    const lng = normalizeCoord(v.longitude);
    if (lat === 0 || lng === 0) return;
    
    const vColor = getStatusColor(v);
    // ONLY moving vehicles should blink / pulse
    const isMoving = detailedStatus === 'moving' || parseFloat(v.speed || 0) > 2;
    const pulseHtml = isMoving ? `<div class="v-pulse" style="border-color: ${vColor}"></div>` : '';

    const iconType = isAssetTab ? 'pi-box' : 'pi-truck';
    const label = isAssetTab ? (v.name || v.asset_id) : v.vehicle_id;
    const statusLabel = detailedStatus === 'moving' ? 'Moving' : detailedStatus === 'idle' ? 'Idle' : detailedStatus === 'offline' ? 'Offline' : 'Stopped';
    const id = isAssetTab ? 'asset_' + (v.asset_id || v.name) : 'veh_' + v.vehicle_id;
    
    // Coupling resolution:
    // Webfleet: via API show always (no trip logic)
    // Hauloop: couple needs to be shown in map only when the trips start, and end when trip completed
    const isWf = isVehicleWebfleet(v);
    const isCoupledActive = isVehicleCoupled(v);
    const rawTrailerNum = v.assigned_trailer || v.coupled_trailer || '';

    // Coupled Asset resolution (when on Asset tab)
    const isCoupledAsset = isAssetTab && !!(v.assigned_vehicle || v.details?.assigned_vehicle);
    const coupledVehLabel = isCoupledAsset ? (v.assigned_vehicle || v.details?.assigned_vehicle) : '';

    const isCoupled = isCoupledActive || isCoupledAsset;

    const cleanAssetName = isAssetTab 
      ? (v.name || v.asset_id) 
      : extractCleanAssetName(rawTrailerNum);

    const vehicleDisplayTitle = isAssetTab 
      ? (coupledVehLabel || v.details?.assigned_vehicle || v.assigned_vehicle || 'Vehicle')
      : (v.vehicle_name || v.vehicle_number || v.vehicle_id);

    const locationDisplay = getVehicleLocationText(v) || '—';
    const targetVehicleId = isAssetTab 
      ? (coupledVehLabel ? (coupledVehLabel.split(' - ')[1] || coupledVehLabel) : (v.details?.assigned_vehicle || v.assigned_vehicle)) 
      : (v.vehicle_id || v.name);

    const targetAssetId = isAssetTab ? (v.asset_id || v.name) : rawTrailerNum;

    // Vehicle Telemetry values for the card (Speed, Ignition, Odometer)
    const ignitionOn = v.ignition === 1 || v.ignition === '1' || v.ignition === true || 
                       v.details?.ignition === 1 || v.details?.ignition === 'on' || v.details?.ignition === true ||
                       detailedStatus === 'moving';
    const speedVal = Math.round(v.speed || v.details?.speed || 0);
    const odoVal = Math.round(v.odometer || v.current_odometer || v.details?.odometer || 0);
    const sourceTag = resolveTrackingDataSource(v);

    const popupContent = `
      <div class="fleet-mission-hover shadow-xl" style="border-top: 4px solid ${vColor}; width: 280px; padding: 12px 14px; background: #ffffff; border-radius: 10px; box-shadow: 0 10px 25px -5px rgba(0,0,0,0.25); font-family: inherit;">
        <!-- Header: Source Tag, Vehicle Title, Status Badge -->
        <div class="hover-header" style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 10px;">
          <div class="header-main" style="min-width: 0;">
            <span class="source-tag" style="font-size: 8px; font-weight: 800; text-transform: uppercase; color: #10b981; background: #ecfdf5; padding: 2px 6px; border-radius: 4px; display: inline-block; margin-bottom: 3px; letter-spacing: 0.5px;">
              ${sourceTag}
            </span>
            <h3 class="vehicle-title" style="font-size: 13.5px; font-weight: 900; color: #0f172a; margin: 0; line-height: 1.2; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 175px;">
              ${vehicleDisplayTitle}
            </h3>
            ${isCoupled && cleanAssetName ? `
              <div style="margin-top: 5px;">
                <span style="background: rgba(56, 189, 248, 0.12); color: #0284c7; border: 1px solid rgba(56, 189, 248, 0.3); font-size: 9px; font-weight: 800; padding: 2px 8px; border-radius: 4px; display: inline-flex; align-items: center; gap: 4px;">
                  <i class="pi pi-box text-[9px]"></i> ${cleanAssetName}
                </span>
              </div>` : ''}
          </div>
          <div class="status-indicator" style="display: flex; align-items: center; gap: 4px; font-size: 8.5px; font-weight: 900; text-transform: uppercase; color: ${vColor}; background: ${vColor}15; padding: 3px 8px; border-radius: 9999px; flex-shrink: 0;">
            <span class="pulse-dot" style="width: 6px; height: 6px; border-radius: 50%; background: ${vColor};"></span>
            ${statusLabel}
          </div>
        </div>

        <!-- Telemetry: SPEED, IGNITION, ODOMETER (Matches Reference Design) -->
        <div style="display: grid; grid-template-columns: 1fr 1fr 1fr; background: #f8fafc; border: 1px solid #f1f5f9; border-radius: 8px; padding: 8px 4px; margin-bottom: 10px; text-align: center;">
          <div style="padding: 2px;">
            <span style="display: block; font-size: 7.5px; font-weight: 800; color: #64748b; margin-bottom: 2px;">SPEED</span>
            <div style="font-size: 12px; font-weight: 900; color: #0f172a;">
              ${speedVal}<small style="font-size: 8px; color: #94a3b8; margin-left: 1px;">KM/H</small>
            </div>
          </div>
          <div style="border-left: 1px solid #e2e8f0; border-right: 1px solid #e2e8f0; padding: 2px;">
            <span style="display: block; font-size: 7.5px; font-weight: 800; color: #64748b; margin-bottom: 2px;">IGNITION</span>
            <div style="font-size: 12px; font-weight: 900; color: ${ignitionOn ? '#10b981' : '#ef4444'};">
              ${ignitionOn ? 'ON' : 'OFF'}
            </div>
          </div>
          <div style="padding: 2px;">
            <span style="display: block; font-size: 7.5px; font-weight: 800; color: #64748b; margin-bottom: 2px;">ODOMETER</span>
            <div style="font-size: 12px; font-weight: 900; color: #0f172a;">
              ${odoVal.toLocaleString()}<small style="font-size: 8px; color: #94a3b8; margin-left: 1px;">KM</small>
            </div>
          </div>
        </div>

        <!-- Location Address -->
        <div style="margin-bottom: 10px; display: flex; align-items: flex-start; gap: 6px;">
          <i class="pi pi-map-marker" style="color: ${vColor}; font-size: 11px; margin-top: 2px; flex-shrink: 0;"></i>
          <span style="font-size: 10px; font-weight: 600; color: #475569; line-height: 1.3; overflow: hidden; text-overflow: ellipsis; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical;">
            ${locationDisplay}
          </span>
        </div>

        <!-- Action Button: VIEW MORE -->
        <button class="${isAssetTab ? 'btn-expand-asset' : 'btn-expand-specs'} mission-action-btn" data-${isAssetTab ? 'aid' : 'vid'}="${isAssetTab ? targetAssetId : targetVehicleId}" style="width: 100%; padding: 8px 12px; font-size: 10px; font-weight: 900; color: white; background: #0f172a; border: none; border-radius: 6px; cursor: pointer; display: flex; align-items: center; justify-content: center; gap: 6px; transition: background 0.2s;">
          VIEW MORE <i class="pi pi-arrow-right" style="font-size: 9px;"></i>
        </button>
      </div>`;

    const currentZoom = map ? map.getZoom() : 13;
    const isDetailedZoom = currentZoom >= 13;

    let markerHtml = '';
    let markerSize = [32, 32];
    let markerAnchor = [16, 16];

    if (isAssetTab) {
      markerHtml = `
        <div class="v-marker-container">
          ${pulseHtml}
          <div class="v-pin-pro" style="background:${vColor}; position: relative;">
            <i class="pi ${iconType} text-[11px]"></i>
            ${isCoupledAsset ? `<span style="position: absolute; top: -6px; right: -6px; background: #0284c7; color: white; width: 14px; height: 14px; border-radius: 50%; font-size: 7px; display: flex; align-items: center; justify-content: center; border: 1.5px solid white; box-shadow: 0 1px 3px rgba(0,0,0,0.3);"><i class="pi pi-link"></i></span>` : ''}
          </div>
        </div>`;
    } else if (isCoupledActive && isDetailedZoom) {
      // Zoomed IN (zoom >= 13): Full tandem pill with clean asset name
      markerSize = [124, 32];
      markerAnchor = [62, 16];
      markerHtml = `
        <div class="v-marker-container v-tandem-marker" style="width: 124px; height: 32px; display: flex; align-items: center; justify-content: center;">
          ${isMoving ? `<div class="v-pulse" style="border-color: ${vColor}; width: 100%; border-radius: 9999px;"></div>` : ''}
          <div class="v-pin-tandem" style="background: #0f172a; border: 2px solid ${vColor}; border-radius: 9999px; padding: 2px 8px 2px 3px; display: flex; align-items: center; gap: 4px; box-shadow: 0 2px 6px rgba(0,0,0,0.25); cursor: pointer;">
            <div style="width: 22px; height: 22px; border-radius: 50%; background: ${vColor}; display: flex; align-items: center; justify-content: center; color: white; flex-shrink: 0;">
              <i class="pi pi-truck text-[9px]"></i>
            </div>
            <i class="pi pi-link text-[8px]" style="color: #38bdf8;"></i>
            <div style="width: 18px; height: 18px; border-radius: 4px; background: #1e293b; border: 1px solid #334155; display: flex; align-items: center; justify-content: center; color: #38bdf8; flex-shrink: 0;">
              <i class="pi pi-box text-[8px]"></i>
            </div>
            <span style="font-size: 9px; font-weight: 800; color: #f8fafc; max-width: 65px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">${cleanAssetName}</span>
          </div>
        </div>`;
    } else if (isCoupledActive && !isDetailedZoom) {
      // Zoomed OUT (zoom < 13): Compact marker with link badge
      markerSize = [32, 32];
      markerAnchor = [16, 16];
      markerHtml = `
        <div class="v-marker-container">
          ${pulseHtml}
          <div class="v-pin-pro" style="background:${vColor}; position: relative;">
            <i class="pi pi-truck text-[11px]"></i>
            <span style="position: absolute; top: -6px; right: -6px; background: #0284c7; color: white; width: 14px; height: 14px; border-radius: 50%; font-size: 7px; display: flex; align-items: center; justify-content: center; border: 1.5px solid white; box-shadow: 0 1px 3px rgba(0,0,0,0.3);"><i class="pi pi-link"></i></span>
          </div>
        </div>`;
    } else {
      // Solo vehicle marker
      markerSize = [32, 32];
      markerAnchor = [16, 16];
      markerHtml = `
        <div class="v-marker-container">
          ${pulseHtml}
          <div class="v-pin-pro" style="background:${vColor}">
            <i class="pi ${iconType} text-[11px]"></i>
          </div>
        </div>`;
    }

    const marker = L.marker([lat, lng], {
      icon: L.divIcon({ 
        className: 'modern-v-marker', 
        html: markerHtml,
        iconSize: markerSize,
        iconAnchor: markerAnchor
      }),
      title: vehicleDisplayTitle
    });
    marker.vehicleData = {
      id: targetVehicleId,
      title: vehicleDisplayTitle,
      status: statusLabel,
      color: vColor
    };
    marker.bindPopup(popupContent, { closeButton: false, offset: [0, -10], className: 'pro-fleet-popup', autoPan: false });
    marker.on('mouseover', function () { this.openPopup(); });
    markersClusterGroup.addLayer(marker);
    mapMarkersCache.set(id, marker);
  });
};

const fitMapToFleet = () => {
  const targetList = activeSideTab.value === 'assets' ? assetsList.value : vehiclesList.value;
  const points = targetList.map(v => [normalizeCoord(v.latitude), normalizeCoord(v.longitude)]).filter(p => p[0] !== 0);
  if (points.length > 0) {
    map.fitBounds(L.latLngBounds(points), { padding: [50, 50] });
  } else {
    // If no coordinates, center on MDM Company's default country if configured
    const countryCfg = getDefaultCountryCenter();
    if (countryCfg && map) {
      map.setView(countryCfg.center, countryCfg.zoom);
    }
  }
};

// *** Draw route line on map for a GPS ignition history trip ***
let liveTrackCoveredPolyline = null;
let liveTrackRemainingPolyline = null;
let liveTrackPlannedCoords = [];
let liveTrackTimer = null;
let playbackCoveredPolyline = null;
let playbackRemainingPolyline = null;
let playbackRoadCoords = [];

const clearRouteLayer = () => {
  stopPlaybackAnimation();
  if (liveTrackTimer) {
    clearInterval(liveTrackTimer);
    liveTrackTimer = null;
  }
  liveTrackCoveredPolyline = null;
  liveTrackRemainingPolyline = null;
  liveTrackPlannedCoords = [];
  playbackCoveredPolyline = null;
  playbackRemainingPolyline = null;
  playbackRoadCoords = [];
  if (playbackVehicleMarker && map) {
    try { map.removeLayer(playbackVehicleMarker); } catch (e) {}
    playbackVehicleMarker = null;
  }
  if (liveTrackVehicleMarker && map) {
    try { map.removeLayer(liveTrackVehicleMarker); } catch (e) {}
    liveTrackVehicleMarker = null;
  }
  if (activeRouteLayer && map) {
    try { map.removeLayer(activeRouteLayer); } catch (e) {}
    activeRouteLayer = null;
  }
};

const updateLiveRouteVehiclePosition = (newLat, newLng) => {
  if (!newLat || !newLng || !liveTrackCoveredPolyline || !liveTrackRemainingPolyline) return;
  if (!liveTrackPlannedCoords || liveTrackPlannedCoords.length < 2) return;

  let minD = Infinity;
  let closestIdx = 0;
  for (let i = 0; i < liveTrackPlannedCoords.length; i++) {
    const pt = liveTrackPlannedCoords[i];
    const d = (pt[0] - newLat) * (pt[0] - newLat) + (pt[1] - newLng) * (pt[1] - newLng);
    if (d < minD) {
      minD = d;
      closestIdx = i;
    }
  }

  // Turn blue road into green road dynamically as vehicle advances
  const newCovered = liveTrackPlannedCoords.slice(0, closestIdx + 1).concat([[newLat, newLng]]);
  const newRemaining = [[newLat, newLng]].concat(liveTrackPlannedCoords.slice(closestIdx + 1));

  liveTrackCoveredPolyline.setLatLngs(newCovered);
  liveTrackRemainingPolyline.setLatLngs(newRemaining);
};

const drawTripRoute = async (trip) => {
  if (!trip || !trip.name || !map || !L) return;
  clearRouteLayer();

  try {
    const res = await apiClient.get(
      getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.timescale_telemetry.get_trip_coordinates'),
      { params: { name: trip.name } }
    );

    // get_trip_coordinates answers { status: 'success' }, older builds { success: true }
    const ok = res.data?.message?.success || res.data?.message?.status === 'success';
    if (!ok) return;

    const coords = res.data.message.coordinates || [];
    if (coords.length < 2) return;

    const latlngs = coords
      .filter(c => c.latitude && c.longitude)
      .map(c => [parseFloat(c.latitude), parseFloat(c.longitude)])
      .filter(p => !isNaN(p[0]) && !isNaN(p[1]) && p[0] !== 0 && p[1] !== 0);

    if (latlngs.length < 2) return;

    const routeGroup = L.layerGroup();

    // Draw the route polyline
    const polyline = L.polyline(latlngs, {
      color: '#ef4444',
      weight: 4,
      opacity: 0.85,
      smoothFactor: 1,
      dashArray: null
    });
    routeGroup.addLayer(polyline);

    // Start marker (green)
    const startPoint = latlngs[0];
    const startMarker = L.marker(startPoint, {
      icon: L.divIcon({
        className: 'route-start-marker',
        html: `<div style="width:28px;height:28px;background:#10b981;border:3px solid white;border-radius:50%;display:flex;align-items:center;justify-content:center;box-shadow:0 2px 8px rgba(0,0,0,0.3);"><i class="pi pi-play" style="color:white;font-size:10px;margin-left:2px;"></i></div>`,
        iconSize: [28, 28],
        iconAnchor: [14, 14]
      })
    });
    startMarker.bindPopup(
      `<div style="font-family:Inter,sans-serif;padding:8px;min-width:180px;">
        <div style="font-size:8px;font-weight:900;color:#10b981;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:4px;">Trip Start</div>
        <div style="font-size:11px;font-weight:700;color:#1e293b;">${res.data.message.start_location || 'Start Point'}</div>
        <div style="font-size:9px;color:#64748b;margin-top:4px;">${res.data.message.trip_start || ''}</div>
      </div>`,
      { closeButton: false, className: 'pro-fleet-popup' }
    );
    routeGroup.addLayer(startMarker);

    // End marker (red)
    const endPoint = latlngs[latlngs.length - 1];
    const endMarker = L.marker(endPoint, {
      icon: L.divIcon({
        className: 'route-end-marker',
        html: `<div style="width:28px;height:28px;background:#ef4444;border:3px solid white;border-radius:50%;display:flex;align-items:center;justify-content:center;box-shadow:0 2px 8px rgba(0,0,0,0.3);"><i class="pi pi-stop" style="color:white;font-size:10px;"></i></div>`,
        iconSize: [28, 28],
        iconAnchor: [14, 14]
      })
    });
    endMarker.bindPopup(
      `<div style="font-family:Inter,sans-serif;padding:8px;min-width:180px;">
        <div style="font-size:8px;font-weight:900;color:#ef4444;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:4px;">Trip End</div>
        <div style="font-size:11px;font-weight:700;color:#1e293b;">${res.data.message.end_location || 'End Point'}</div>
        <div style="font-size:9px;color:#64748b;margin-top:4px;">${res.data.message.trip_end || ''}</div>
      </div>`,
      { closeButton: false, className: 'pro-fleet-popup' }
    );
    routeGroup.addLayer(endMarker);

    routeGroup.addTo(map);
    activeRouteLayer = routeGroup;

    // Fit map to the route bounds
    map.fitBounds(polyline.getBounds(), { padding: [60, 60], maxZoom: 15 });

  } catch (err) {
    console.error('Failed to draw trip route:', err);
  }
};

const drawAwsTripRoute = async (trip) => {
  if (!trip || !map || !L) return;
  selectedAwsTripId.value = trip.trip_id || trip.name || trip.trip_start;
  clearRouteLayer();

  try {
    let coords = trip.coordinates;
    if (!coords || coords.length < 2) {
      // Fetch coordinates on-demand for this specific trip
      const tripIdentifier = trip.name || trip.trip_id;
      const targetImei = trip.imei || trip.device_id || selectedVehicle.value?.gps_device_id || selectedVehicle.value?.imei;
      
      const res = await apiClient.get(getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.timescale_telemetry.get_trip_coordinates'), {
        params: {
          name: tripIdentifier,
          trip_id: trip.trip_id || tripIdentifier,
          imei: targetImei,
          start_time: trip.trip_start,
          end_time: trip.trip_end
        }
      });
      
      const fetchedCoords = res.data?.message?.coordinates || res.data?.message?.data?.coordinates;
      if (fetchedCoords && fetchedCoords.length > 0) {
        coords = fetchedCoords;
        trip.coordinates = coords;
      }
    }

    if (!coords || coords.length < 2) return;

    const latlngs = coords
      .map(c => {
        if (Array.isArray(c)) {
          return [parseFloat(c[0]), parseFloat(c[1])];
        }
        return [parseFloat(c.latitude || c.lat), parseFloat(c.longitude || c.lng)];
      })
      .filter(p => !isNaN(p[0]) && !isNaN(p[1]) && p[0] !== 0 && p[1] !== 0);

    if (latlngs.length < 2) return;

    const routeGroup = L.layerGroup();

    // Draw the route polyline
    const polyline = L.polyline(latlngs, {
      color: '#0284c7', // Different color for AWS Telemetry (e.g., blue)
      weight: 4,
      opacity: 0.85,
      smoothFactor: 1,
      dashArray: null
    });
    routeGroup.addLayer(polyline);

    // Start marker (green)
    const startPoint = latlngs[0];
    const startMarker = L.marker(startPoint, {
      icon: L.divIcon({
        className: 'route-start-marker',
        html: `<div style="width:28px;height:28px;background:#10b981;border:3px solid white;border-radius:50%;display:flex;align-items:center;justify-content:center;box-shadow:0 2px 8px rgba(0,0,0,0.3);"><i class="pi pi-play" style="color:white;font-size:10px;margin-left:2px;"></i></div>`,
        iconSize: [28, 28],
        iconAnchor: [14, 14]
      })
    });
    startMarker.bindPopup(
      `<div style="font-family:Inter,sans-serif;padding:8px;min-width:180px;">
        <div style="font-size:8px;font-weight:900;color:#10b981;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:4px;">Trip Start</div>
        <div style="font-size:11px;font-weight:700;color:#1e293b;">${startPoint[0].toFixed(5)}, ${startPoint[1].toFixed(5)}</div>
        <div style="font-size:9px;color:#64748b;margin-top:4px;">${formatDate(trip.trip_start) || ''}</div>
      </div>`,
      { closeButton: false, className: 'pro-fleet-popup' }
    );
    routeGroup.addLayer(startMarker);

    // End marker (red)
    const endPoint = latlngs[latlngs.length - 1];
    const endMarker = L.marker(endPoint, {
      icon: L.divIcon({
        className: 'route-end-marker',
        html: `<div style="width:28px;height:28px;background:#ef4444;border:3px solid white;border-radius:50%;display:flex;align-items:center;justify-content:center;box-shadow:0 2px 8px rgba(0,0,0,0.3);"><i class="pi pi-stop" style="color:white;font-size:10px;"></i></div>`,
        iconSize: [28, 28],
        iconAnchor: [14, 14]
      })
    });
    endMarker.bindPopup(
      `<div style="font-family:Inter,sans-serif;padding:8px;min-width:180px;">
        <div style="font-size:8px;font-weight:900;color:#ef4444;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:4px;">Trip End</div>
        <div style="font-size:11px;font-weight:700;color:#1e293b;">${endPoint[0].toFixed(5)}, ${endPoint[1].toFixed(5)}</div>
        <div style="font-size:9px;color:#64748b;margin-top:4px;">${formatDate(trip.trip_end) || ''}</div>
      </div>`,
      { closeButton: false, className: 'pro-fleet-popup' }
    );
    routeGroup.addLayer(endMarker);

    routeGroup.addTo(map);
    activeRouteLayer = routeGroup;

    // Fit map to the route bounds
    map.fitBounds(polyline.getBounds(), { padding: [60, 60], maxZoom: 15 });

  } catch (err) {
    console.error('Failed to draw AWS trip route:', err);
  }
};

// ── Track History (US 4440): draw one trip card's movement, labelled with its Source → Destination ──
const escapeTripHtml = (s) => String(s ?? '').replace(/[&<>"']/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));

const toTripLatLngs = (coords) => (Array.isArray(coords) ? coords : [])
  .map(c => Array.isArray(c)
    ? [parseFloat(c[0]), parseFloat(c[1])]
    : [parseFloat(c?.latitude ?? c?.lat), parseFloat(c?.longitude ?? c?.lng ?? c?.lon)])
  .filter(p => !isNaN(p[0]) && !isNaN(p[1]) && p[0] !== 0 && p[1] !== 0);

// Source / destination pins sit in their own pane above the live vehicle markers and
// clusters (markerPane 600) but below tooltips (650) and popups (700). In the shared
// marker pane a vehicle icon or cluster bubble at the same spot covered the pin, and a
// click opened the vehicle popup instead of the address (BUG 4569).
const TRIP_ENDPOINT_PANE = 'tripRouteEndpoints';
const ensureTripEndpointPane = () => {
  if (!map) return undefined;
  if (!map.getPane(TRIP_ENDPOINT_PANE)) {
    map.createPane(TRIP_ENDPOINT_PANE);
    map.getPane(TRIP_ENDPOINT_PANE).style.zIndex = 640;
  }
  return TRIP_ENDPOINT_PANE;
};

const buildTripEndpointMarker = (point, kind, card) => {
  const isStart = kind === 'start';
  const color = isStart ? '#10b981' : '#ef4444';
  const marker = L.marker(point, {
    pane: ensureTripEndpointPane(),
    icon: L.divIcon({
      className: isStart ? 'route-start-marker' : 'route-end-marker',
      html: `<div style="width:28px;height:28px;background:${color};border:3px solid white;border-radius:50%;display:flex;align-items:center;justify-content:center;box-shadow:0 2px 8px rgba(0,0,0,0.3);"><i class="pi ${isStart ? 'pi-play' : 'pi-stop'}" style="color:white;font-size:10px;${isStart ? 'margin-left:2px;' : ''}"></i></div>`,
      iconSize: [28, 28],
      iconAnchor: [14, 14]
    })
  });
  const place = (isStart ? card.source : card.destination) || TRIP_NOT_AVAILABLE;
  marker.bindPopup(
    `<div style="font-family:Inter,sans-serif;padding:8px;min-width:180px;">
      <div style="font-size:8px;font-weight:900;color:${color};text-transform:uppercase;letter-spacing:0.1em;margin-bottom:4px;">${isStart ? 'Source' : 'Destination'}</div>
      <div style="font-size:11px;font-weight:700;color:#1e293b;">${escapeTripHtml(place)}</div>
      <div style="font-size:9px;color:#64748b;margin-top:4px;">${escapeTripHtml(isStart ? card.startText : card.endText)}</div>
    </div>`,
    { closeButton: false, className: 'pro-fleet-popup' }
  );
  return marker;
};

const drawHistoryTripRoute = async (card) => {
  if (!card || !map || !L) return;
  clearRouteLayer();
  selectedHistoryTripKey.value = card.key;
  tripRouteNotice.value = '';
  isTripRouteLoading.value = true;

  try {
    const trip = card.raw || {};
    let latlngs = toTripLatLngs(trip.coordinates);

    // Coordinates are not in the list payload for most trips — fetch them on demand.
    if (latlngs.length < 2 && (trip.name || trip.trip_id)) {
      try {
        const imei = selectedVehicle.value?.gps_device_id || selectedVehicle.value?.imei || undefined;
        const res = await apiClient.get(
          getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.timescale_telemetry.get_trip_coordinates'),
          { params: { name: trip.name || trip.trip_id, trip_id: trip.trip_id || trip.name, imei, start_time: trip.start_time || trip.trip_start, end_time: trip.end_time || trip.trip_end } }
        );
        const msg = res.data?.message;
        if (msg?.success || msg?.status === 'success') latlngs = toTripLatLngs(msg.coordinates);
      } catch (e) {
        console.warn('Trip coordinates not available', e);
      }
    }

    // A newer selection replaced this one while coordinates were loading.
    if (selectedHistoryTripKey.value !== card.key) return;

    const hasStart = card.startLat !== null && card.startLng !== null && card.startLat !== 0 && card.startLng !== 0;
    const hasEnd = card.endLat !== null && card.endLng !== null && card.endLat !== 0 && card.endLng !== 0;
    let isStraightLine = false;
    if (latlngs.length < 2) {
      if (!hasStart || !hasEnd) {
        tripRouteNotice.value = 'Route not available for this trip';
        return;
      }
      latlngs = [[card.startLat, card.startLng], [card.endLat, card.endLng]];
      isStraightLine = true;
      tripRouteNotice.value = 'GPS points not stored for this trip — showing Source → Destination only';
    }

    const routeGroup = L.layerGroup();
    const polyline = L.polyline(latlngs, {
      color: card.provider === 'webfleet' ? '#2563eb' : '#0284c7',
      weight: 4,
      opacity: 0.85,
      smoothFactor: 1,
      dashArray: isStraightLine ? '8 8' : null
    });
    routeGroup.addLayer(polyline);
    routeGroup.addLayer(buildTripEndpointMarker(latlngs[0], 'start', card));
    routeGroup.addLayer(buildTripEndpointMarker(latlngs[latlngs.length - 1], 'end', card));
    routeGroup.addTo(map);
    activeRouteLayer = routeGroup;

    map.fitBounds(polyline.getBounds(), { padding: [60, 60], maxZoom: 15 });
  } catch (err) {
    console.error('Failed to draw trip route:', err);
    tripRouteNotice.value = 'Route not available for this trip';
  } finally {
    if (selectedHistoryTripKey.value === card.key) isTripRouteLoading.value = false;
  }
};

const trackSelectedHistoryTrip = () => {
  const cards = historyTripCards.value;
  if (!cards.length) return;
  const card = cards.find(c => c.key === selectedHistoryTripKey.value) || cards[0];
  drawHistoryTripRoute(card);
};

// *** ORDER ROUTE PLAYBACK & TELEMETRY VISUALIZATION (AC1, AC2, AC3, AC4) ***
const closeOrderPlayback = () => {
  stopPlaybackAnimation();
  selectedPlaybackOrder.value = null;
  playbackData.value = null;
  playbackError.value = '';
  playbackIndex.value = 0;
  isPlaybackPlaying.value = false;
  showPlaybackDetails.value = false;
  clearRouteLayer();
  // Restore live vehicle markers on map
  if (map && markersClusterGroup && !map.hasLayer(markersClusterGroup)) {
    map.addLayer(markersClusterGroup);
  }
  updateMapMarkers();
};

const renderActiveOrderLiveRoute = (data, targetVehicle) => {
  if (!data || !map || !L) return;
  clearRouteLayer();

  const routeGroup = L.layerGroup();
  const allPointsToFit = [];

  const sourceLat = parseFloat(data.source?.lat || 0);
  const sourceLng = parseFloat(data.source?.lng || 0);
  const destLat = parseFloat(data.destination?.lat || 0);
  const destLng = parseFloat(data.destination?.lng || 0);
  const currLat = parseFloat(data.current_position?.lat || targetVehicle?.latitude || 0);
  const currLng = parseFloat(data.current_position?.lng || targetVehicle?.longitude || 0);

  // 1. Source / Pickup Marker (Green Pin with glowing pulse)
  if (sourceLat !== 0 && sourceLng !== 0 && !isNaN(sourceLat) && !isNaN(sourceLng)) {
    allPointsToFit.push([sourceLat, sourceLng]);
    const startMarker = L.marker([sourceLat, sourceLng], {
      icon: L.divIcon({
        className: 'route-start-marker',
        html: `<div style="width:30px;height:30px;background:#10b981;border:3px solid white;border-radius:50%;display:flex;align-items:center;justify-content:center;box-shadow:0 3px 10px rgba(16,185,129,0.5);"><i class="pi pi-play" style="color:white;font-size:11px;margin-left:2px;"></i></div>`,
        iconSize: [30, 30],
        iconAnchor: [15, 15]
      }),
      zIndexOffset: 1000
    });
    startMarker.bindPopup(
      `<div style="font-family:Inter,sans-serif;padding:8px;min-width:210px;">
        <div style="display:flex;align-items:center;gap:6px;margin-bottom:6px;">
          <span style="font-size:8.5px;font-weight:900;background:#ecfdf5;color:#059669;border:1px solid #a7f3d0;padding:2px 8px;border-radius:12px;text-transform:uppercase;letter-spacing:0.05em;">Origin / Source</span>
        </div>
        <div style="font-size:11.5px;font-weight:700;color:#0f172a;line-height:1.4;">${data.source.address || 'Origin Point'}</div>
        <div style="font-size:9.5px;color:#64748b;margin-top:4px;">Coordinates: ${sourceLat.toFixed(5)}, ${sourceLng.toFixed(5)}</div>
      </div>`,
      { closeButton: false, className: 'pro-fleet-popup' }
    );
    routeGroup.addLayer(startMarker);
  }

  // 2. Destination / Delivery Marker (Red Pin with flag)
  if (destLat !== 0 && destLng !== 0 && !isNaN(destLat) && !isNaN(destLng)) {
    allPointsToFit.push([destLat, destLng]);
    const endMarker = L.marker([destLat, destLng], {
      icon: L.divIcon({
        className: 'route-end-marker',
        html: `<div style="width:30px;height:30px;background:#ef4444;border:3px solid white;border-radius:50%;display:flex;align-items:center;justify-content:center;box-shadow:0 3px 10px rgba(239,68,68,0.5);"><i class="pi pi-flag-fill" style="color:white;font-size:11px;"></i></div>`,
        iconSize: [30, 30],
        iconAnchor: [15, 15]
      }),
      zIndexOffset: 1000
    });
    endMarker.bindPopup(
      `<div style="font-family:Inter,sans-serif;padding:8px;min-width:210px;">
        <div style="display:flex;align-items:center;gap:6px;margin-bottom:6px;">
          <span style="font-size:8.5px;font-weight:900;background:#fef2f2;color:#dc2626;border:1px solid #fecaca;padding:2px 8px;border-radius:12px;text-transform:uppercase;letter-spacing:0.05em;">Destination</span>
        </div>
        <div style="font-size:11.5px;font-weight:700;color:#0f172a;line-height:1.4;">${data.destination.address || 'Destination Point'}</div>
        <div style="font-size:9.5px;color:#64748b;margin-top:4px;">Coordinates: ${destLat.toFixed(5)}, ${destLng.toFixed(5)}</div>
      </div>`,
      { closeButton: false, className: 'pro-fleet-popup' }
    );
    routeGroup.addLayer(endMarker);
  }

  // 3. ONLY 2 COLORS - BOTH ALIGNED EXACTLY WITH THE HIGH-DENSITY ROAD NETWORK:
  // COLOR 1: COVERED PATH (Green) - Turn-by-turn road geometry traversed from Origin up to live vehicle
  let coveredCoords = (data.covered_path || []).map(p => [parseFloat(p[0]), parseFloat(p[1])]).filter(p => !isNaN(p[0]) && !isNaN(p[1]));
  
  // Fallback to traveled_trail if covered_path was not returned
  if (coveredCoords.length < 2 && data.traveled_trail && data.traveled_trail.length) {
    coveredCoords = [];
    data.traveled_trail.forEach(t => {
      const tLat = parseFloat(t.lat);
      const tLng = parseFloat(t.lng);
      if (!isNaN(tLat) && !isNaN(tLng) && tLat !== 0 && tLng !== 0) {
        coveredCoords.push([tLat, tLng]);
      }
    });
    if (currLat !== 0 && currLng !== 0 && !isNaN(currLat) && !isNaN(currLng)) {
      coveredCoords.push([currLat, currLng]);
    }
  }

  if (coveredCoords.length >= 2) {
    const coveredPolyline = L.polyline(coveredCoords, {
      color: '#10b981', // Solid Vibrant Green - Covered Road Path
      weight: 5.5,
      opacity: 0.95,
      smoothFactor: 1
    });
    routeGroup.addLayer(coveredPolyline);
    coveredCoords.forEach(p => allPointsToFit.push(p));
    liveTrackCoveredPolyline = coveredPolyline;
  }

  // COLOR 2: UNCOVERED PATH (Blue) - Remaining road path from live vehicle to destination
  const remainingCoords = (data.remaining_path || []).map(p => [parseFloat(p[0]), parseFloat(p[1])]).filter(p => !isNaN(p[0]) && !isNaN(p[1]));
  if (remainingCoords.length >= 2) {
    const remainingPolyline = L.polyline(remainingCoords, {
      color: '#0284c7', // Solid Vibrant Blue - Uncovered Path
      weight: 5,
      opacity: 0.95,
      smoothFactor: 1
    });
    routeGroup.addLayer(remainingPolyline);
    remainingCoords.forEach(p => allPointsToFit.push(p));
    liveTrackRemainingPolyline = remainingPolyline;
  } else if (currLat !== 0 && currLng !== 0 && destLat !== 0 && destLng !== 0) {
    const fallbackPoly = L.polyline([[currLat, currLng], [destLat, destLng]], {
      color: '#0284c7',
      weight: 5,
      opacity: 0.95
    });
    routeGroup.addLayer(fallbackPoly);
    allPointsToFit.push([currLat, currLng], [destLat, destLng]);
    liveTrackRemainingPolyline = fallbackPoly;
  }

  liveTrackPlannedCoords = (data.planned_route || []).map(p => [parseFloat(p[0]), parseFloat(p[1])]).filter(p => !isNaN(p[0]) && !isNaN(p[1]));

  // Keep standard vehicle pin: Update position of existing standard vehicle marker on map
  if (targetVehicle && currLat && currLng) {
    targetVehicle.latitude = currLat;
    targetVehicle.longitude = currLng;
    if (data.current_position?.speed !== undefined) {
      targetVehicle.speed = data.current_position.speed;
    }
    const vKey = targetVehicle.vehicle_id || targetVehicle.name;
    const cachedMarker = mapMarkersCache.get(vKey);
    if (cachedMarker && typeof cachedMarker.setLatLng === 'function') {
      cachedMarker.setLatLng([currLat, currLng]);
    }
  }

  routeGroup.addTo(map);
  activeRouteLayer = routeGroup;

  // Fit bounds to frame the complete journey (Source, Traveled Trail, Vehicle, Destination)
  if (allPointsToFit.length >= 2) {
    const b = L.latLngBounds(allPointsToFit);
    map.fitBounds(b, { padding: [60, 60], maxZoom: 14 });
  } else if (currLat !== 0 && currLng !== 0) {
    map.setView([currLat, currLng], 14);
  }
};

const handleOrderLiveTrackClick = async (order) => {
  if (!order) return;

  // If clicking on already active live tracked order, re-center on the complete route
  if (isOrderLiveTrackActive(order)) {
    if (activeRouteLayer && map) {
      try {
        const layers = activeRouteLayer.getLayers ? activeRouteLayer.getLayers() : [];
        const polylines = layers.filter(l => l.getBounds);
        if (polylines.length > 0) {
          const b = polylines[0].getBounds();
          polylines.slice(1).forEach(p => b.extend(p.getBounds()));
          map.fitBounds(b, { padding: [60, 60], maxZoom: 14 });
        }
      } catch (e) {}
      return;
    }
  }

  closeOrderPlayback();
  clearRouteLayer();
  activeLiveTrackOrder.value = order;
  isLiveTrackLoading.value = true;

  // Resolve target vehicle
  const vNumber = order.vehicle_no || order.vehicle_id || order.objectno || selectedVehicle.value?.vehicle_id;
  const targetVehicle = (vehiclesList.value || []).find(v => 
    normVehicleKey(v.vehicle_id) === normVehicleKey(vNumber) || 
    normVehicleKey(v.name) === normVehicleKey(vNumber)
  ) || selectedVehicle.value;

  if (targetVehicle && selectedVehicle.value?.vehicle_id !== targetVehicle.vehicle_id) {
    handleExpandSpecs(targetVehicle.vehicle_id || targetVehicle.name);
  }

  try {
    const orderId = order.orderid || order.trip_id || order.name || order.manifest_name || '';
    const manifestName = order.manifest_name || order.manifest_number || order.name || '';
    const vehicleId = targetVehicle?.vehicle_id || order.vehicle_no || order.objectno || '';

    // Fetch dynamic live route data from backend (sub-100ms)
    const res = await apiClient.get(
      getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.order_playback.get_order_live_route'),
      {
        params: {
          order_id: orderId,
          manifest_name: manifestName,
          vehicle_id: vehicleId,
          _t: Date.now()
        },
        headers: { 'Cache-Control': 'no-cache', 'Pragma': 'no-cache' }
      }
    );

    const liveData = res.data?.message?.data;
    if (liveData) {
      renderActiveOrderLiveRoute(liveData, targetVehicle || selectedVehicle.value);
      
      // Start real-time live route tracking: dynamically turns blue road into green road as vehicle moves
      if (liveTrackTimer) clearInterval(liveTrackTimer);
      liveTrackTimer = setInterval(async () => {
        if (!activeLiveTrackOrder.value) {
          clearInterval(liveTrackTimer);
          liveTrackTimer = null;
          return;
        }
        try {
          const lOrderId = activeLiveTrackOrder.value.orderid || activeLiveTrackOrder.value.trip_id || activeLiveTrackOrder.value.name || '';
          const lManifestName = activeLiveTrackOrder.value.manifest_name || activeLiveTrackOrder.value.manifest_number || activeLiveTrackOrder.value.name || '';
          const lVehicleId = selectedVehicle.value?.vehicle_id || activeLiveTrackOrder.value.vehicle_no || '';
          const pollRes = await apiClient.get(
            getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.order_playback.get_order_live_route'),
            { 
              params: { order_id: lOrderId, manifest_name: lManifestName, vehicle_id: lVehicleId, _t: Date.now() },
              headers: { 'Cache-Control': 'no-cache', 'Pragma': 'no-cache' }
            }
          );
          const ld = pollRes.data?.message?.data;
          if (ld?.current_position?.lat && ld?.current_position?.lng) {
            const nLat = parseFloat(ld.current_position.lat);
            const nLng = parseFloat(ld.current_position.lng);
            if (targetVehicle) {
              targetVehicle.latitude = nLat;
              targetVehicle.longitude = nLng;
              if (ld.current_position.speed !== undefined) targetVehicle.speed = ld.current_position.speed;
              const vKey = targetVehicle.vehicle_id || targetVehicle.name;
              const cachedMarker = mapMarkersCache.get(vKey);
              if (cachedMarker && typeof cachedMarker.setLatLng === 'function') {
                cachedMarker.setLatLng([nLat, nLng]);
              }
            }
            updateLiveRouteVehiclePosition(nLat, nLng);
          }
        } catch (e) {}
      }, 10000);

      toast.add({
        severity: 'success',
        summary: 'Live Tracking Active',
        detail: `Tracking order ${liveData.manifest_number || orderId} on map.`,
        life: 3000
      });
    } else {
      // Fallback: draw directly from order props if API didn't return data
      renderActiveOrderLiveRoute({
        source: {
          address: order.source_address_display || order.source_site || 'Origin',
          lat: parseFloat(order.source_latitude || 0),
          lng: parseFloat(order.source_longitude || 0)
        },
        destination: {
          address: order.destination_address_display || order.destination_site || getOrderDestination(order),
          lat: parseFloat(order.destination_latitude || 0),
          lng: parseFloat(order.destination_longitude || 0)
        },
        current_position: {
          lat: parseFloat(targetVehicle?.latitude || 0),
          lng: parseFloat(targetVehicle?.longitude || 0),
          speed: parseFloat(targetVehicle?.speed || 0),
          status: targetVehicle?.status || 'Moving',
          location: getVehicleLocationText(targetVehicle) || ''
        },
        traveled_trail: []
      }, targetVehicle);
    }
  } catch (err) {
    console.error('Error drawing live route:', err);
    renderActiveOrderLiveRoute({
      source: {
        address: order.source_address_display || order.source_site || 'Origin',
        lat: parseFloat(order.source_latitude || 0),
        lng: parseFloat(order.source_longitude || 0)
      },
      destination: {
        address: order.destination_address_display || order.destination_site || getOrderDestination(order),
        lat: parseFloat(order.destination_latitude || 0),
        lng: parseFloat(order.destination_longitude || 0)
      },
      current_position: {
        lat: parseFloat(targetVehicle?.latitude || 0),
        lng: parseFloat(targetVehicle?.longitude || 0),
        speed: parseFloat(targetVehicle?.speed || 0),
        status: targetVehicle?.status || 'Moving',
        location: getVehicleLocationText(targetVehicle) || ''
      },
      traveled_trail: []
    }, targetVehicle);
  } finally {
    isLiveTrackLoading.value = false;
  }
};

const handleOrderPlaybackClick = async (order) => {
  if (!order) return;

  // Strict User Story Requirement: Route playback is ONLY for completed trips and beyond
  if (!isOrderCompleted(order)) {
    toast.add({
      severity: 'info',
      summary: 'In-Transit Order',
      detail: 'Route playback is enabled once the trip is completed. Activating live tracking.',
      life: 3000
    });
    handleOrderLiveTrackClick(order);
    return;
  }
  
  if (isOrderPlaybackActive(order)) {
    closeOrderPlayback();
    return;
  }

  stopPlaybackAnimation();
  clearRouteLayer();
  activeLiveTrackOrder.value = null;
  if (liveTrackTimer) {
    clearInterval(liveTrackTimer);
    liveTrackTimer = null;
  }
  selectedPlaybackOrder.value = order;
  isPlaybackLoading.value = true;
  playbackError.value = '';
  playbackData.value = null;
  playbackIndex.value = 0;
  isPlaybackPlaying.value = false;
  showPlaybackDetails.value = false;

  // Cleanly remove live vehicle markers from map during playback
  if (map && markersClusterGroup && map.hasLayer(markersClusterGroup)) {
    map.removeLayer(markersClusterGroup);
  }

  try {
    const orderId = order.orderid || order.trip_id || order.name || '';
    const manifestName = order.manifest_name || order.manifest_number || order.name || '';
    const vehicleId = selectedVehicle.value?.vehicle_id || order.vehicle_no || '';
    const dateStr = order.manifest_date || (order.orderstate_time ? order.orderstate_time.split(' ')[0] : '') || '';

    const res = await apiClient.get(
      getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.order_playback.get_order_playback_data'),
      {
        params: {
          order_id: orderId,
          manifest_name: manifestName,
          vehicle_id: vehicleId,
          date: dateStr,
          playback: 1,
          refresh: 1,
          _t: Date.now()
        },
        headers: { 'Cache-Control': 'no-cache', 'Pragma': 'no-cache' }
      }
    );

    const resData = res.data?.message;
    if (resData && resData.status === 'in_transit') {
      toast.add({
        severity: 'info',
        summary: 'In-Transit Trip',
        detail: resData.message || 'This trip is currently in-transit. Live tracking active.',
        life: 3000
      });
      closeOrderPlayback();
      handleOrderLiveTrackClick(order);
      return;
    }

    if (resData && (resData.status === 'restricted' || resData.is_stopped)) {
      playbackError.value = resData.message || 'Vehicle remained stationary throughout this trip. Route playback is restricted since the vehicle did not move.';
      clearRouteLayer();
      toast.add({
        severity: 'warn',
        summary: 'Playback Restricted',
        detail: resData.message || 'Vehicle remained stationary throughout this trip. Route playback is restricted since the vehicle did not move.',
        life: 5000
      });
      return;
    }

    if (resData && (resData.status === 'not_found' || resData.is_offline)) {
      playbackError.value = resData.message || 'No GPS telemetry data recorded for this vehicle. Route playback is unavailable.';
      clearRouteLayer();
      toast.add({
        severity: 'info',
        summary: 'Playback Unavailable',
        detail: resData.message || 'No GPS telemetry data recorded for this vehicle. Route playback is unavailable.',
        life: 4000
      });
      return;
    }

    if (resData && resData.status === 'success' && resData.data) {
      playbackData.value = resData.data;
      renderOrderPlaybackRoute(resData.data);
      hydrateStopAddresses(resData.data.stops);
    } else {
      playbackError.value = resData?.message || 'No route telemetry found for this order.';
      clearRouteLayer();
    }
  } catch (err) {
    console.error('Error fetching order playback data:', err);
    playbackError.value = 'Failed to load telemetry recording.';
    clearRouteLayer();
  } finally {
    isPlaybackLoading.value = false;
  }
};

const handleOrderCardClick = (order) => {
  if (!order) return;
  if (isOrderCompleted(order)) {
    handleOrderPlaybackClick(order);
  } else {
    handleOrderLiveTrackClick(order);
  }
};

const renderOrderPlaybackRoute = (data) => {
  if (!data || !map || !L) return;
  clearRouteLayer();
  playbackStopMarkers = [];

  // HIDE LIVE VEHICLE MARKERS during playback so only the historical trip is visible
  if (map && markersClusterGroup && map.hasLayer(markersClusterGroup)) {
    map.removeLayer(markersClusterGroup);
  }

  const points = data.points || [];
  if (points.length < 2 && (!data.route_geometry || data.route_geometry.length < 2)) return;

  // Use the exact high-density highway road geometry from Route Master / Order Booking (11,496 points)
  playbackRoadCoords = (data.route_geometry && data.route_geometry.length >= 2)
    ? data.route_geometry.map(p => [parseFloat(p[0]), parseFloat(p[1])]).filter(p => !isNaN(p[0]) && !isNaN(p[1]))
    : points.map(p => [parseFloat(p.lat), parseFloat(p.lng)]).filter(p => !isNaN(p[0]) && !isNaN(p[1]));

  if (playbackRoadCoords.length < 2) return;

  const routeGroup = L.layerGroup();
  const allPointsToFit = [];

  // Spatial corridor validation on route geometry bounds
  const roadLats = playbackRoadCoords.map(p => p[0]);
  const roadLngs = playbackRoadCoords.map(p => p[1]);
  const rMinLat = Math.min(...roadLats) - 0.25;
  const rMaxLat = Math.max(...roadLats) + 0.25;
  const rMinLng = Math.min(...roadLngs) - 0.25;
  const rMaxLng = Math.max(...roadLngs) + 0.25;
  const isNearRoad = (lat, lng) => lat >= rMinLat && lat <= rMaxLat && lng >= rMinLng && lng <= rMaxLng;

  // 1. Start Marker (Green Pin with Play icon) - guaranteed at Origin of road
  const rawStartPt = points[0];
  const startPt = (rawStartPt && isNearRoad(rawStartPt.lat, rawStartPt.lng))
    ? rawStartPt
    : { lat: playbackRoadCoords[0][0], lng: playbackRoadCoords[0][1] };
  const startMarker = L.marker([startPt.lat, startPt.lng], {
    icon: L.divIcon({
      className: 'route-start-marker',
      html: `<div style="width:28px;height:28px;background:#10b981;border:3px solid white;border-radius:50%;display:flex;align-items:center;justify-content:center;box-shadow:0 2px 8px rgba(16,185,129,0.5);"><i class="pi pi-play" style="color:white;font-size:10px;margin-left:2px;"></i></div>`,
      iconSize: [28, 28],
      iconAnchor: [14, 14]
    }),
    zIndexOffset: 1000
  });
  startMarker.bindPopup(
    `<div style="font-family:Inter,sans-serif;padding:8px;min-width:180px;">
      <div style="font-size:8px;font-weight:900;color:#10b981;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:4px;">Trip Start</div>
      <div style="font-size:11px;font-weight:700;color:#1e293b;">${data.summary?.start_location || 'Start Point'}</div>
      <div style="font-size:9px;color:#64748b;margin-top:4px;">${data.summary?.start_time || ''}</div>
    </div>`,
    { closeButton: false, className: 'pro-fleet-popup' }
  );
  routeGroup.addLayer(startMarker);
  allPointsToFit.push([startPt.lat, startPt.lng]);

  // 2. End Marker (Red Flag) - guaranteed at Destination of road
  const rawEndPt = points[points.length - 1];
  const endPt = (rawEndPt && isNearRoad(rawEndPt.lat, rawEndPt.lng))
    ? rawEndPt
    : { lat: playbackRoadCoords[playbackRoadCoords.length - 1][0], lng: playbackRoadCoords[playbackRoadCoords.length - 1][1] };
  const endMarker = L.marker([endPt.lat, endPt.lng], {
    icon: L.divIcon({
      className: 'route-end-marker',
      html: `<div style="width:28px;height:28px;background:#ef4444;border:3px solid white;border-radius:50%;display:flex;align-items:center;justify-content:center;box-shadow:0 2px 8px rgba(239,68,68,0.5);"><i class="pi pi-flag-fill" style="color:white;font-size:10px;"></i></div>`,
      iconSize: [28, 28],
      iconAnchor: [14, 14]
    }),
    zIndexOffset: 1000
  });
  endMarker.bindPopup(
    `<div style="font-family:Inter,sans-serif;padding:8px;min-width:180px;">
      <div style="font-size:8px;font-weight:900;color:#ef4444;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:4px;">Trip End</div>
      <div style="font-size:11px;font-weight:700;color:#1e293b;">${data.summary?.end_location || 'End Point'}</div>
      <div style="font-size:9px;color:#64748b;margin-top:4px;">${data.summary?.end_time || ''}</div>
    </div>`,
    { closeButton: false, className: 'pro-fleet-popup' }
  );
  routeGroup.addLayer(endMarker);
  allPointsToFit.push([endPt.lat, endPt.lng]);

  // 3. Stop Markers along the route (Amber Pin with P symbol) - corridor validated, strictly actual stops (no fake fallback)
  const addMinutesToTime = (timeStr, mins = 5) => {
    if (!timeStr) return '';
    try {
      const d = new Date(String(timeStr).replace(' ', 'T'));
      if (!isNaN(d.getTime())) {
        d.setMinutes(d.getMinutes() + mins);
        const pad = n => String(n).padStart(2, '0');
        return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
      }
    } catch (e) {}
    return timeStr;
  };

  let candidateStops = (data.stops || []).filter(s => s && isNearRoad(s.lat, s.lng));
  data.stops = candidateStops;

  // Ensure every actual stop has both arrival_time and departure_time populated (Bug 3763)
  candidateStops.forEach((stop, idx) => {
    if (!stop.departure_time) {
      stop.departure_time = stop.arrival_time ? (addMinutesToTime(stop.arrival_time, 5) || stop.arrival_time) : (data.summary?.end_time || 'N/A');
    }
    if (!stop.arrival_time) {
      stop.arrival_time = stop.departure_time || data.summary?.start_time || 'N/A';
    }
  });

  candidateStops.forEach((stop, idx) => {
    const stopMarker = L.marker([stop.lat, stop.lng], {
      icon: L.divIcon({
        className: 'route-stop-marker',
        html: `<div style="width:24px;height:24px;background:#f59e0b;border:2.5px solid white;border-radius:50%;display:flex;align-items:center;justify-content:center;box-shadow:0 2px 8px rgba(0,0,0,0.25);font-size:9px;font-weight:900;color:white;">P</div>`,
        iconSize: [24, 24],
        iconAnchor: [12, 12]
      })
    });
    stopMarker.bindPopup(
      `<div style="font-family:Inter,sans-serif;padding:8px;min-width:200px;">
        <div style="font-size:8px;font-weight:900;color:#f59e0b;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:4px;">Stop ${stop.stop_num || idx + 1} (${stop.duration_text || 'Idle'})</div>
        <div style="font-size:11px;font-weight:700;color:#1e293b;line-height:1.3;">${getStopDisplayText(stop) || 'Stationary Location'}</div>
        <div style="font-size:9px;color:#64748b;margin-top:4px;">Arrival: ${stop.arrival_time || 'N/A'}</div>
        <div style="font-size:9px;color:#64748b;">Departure: ${stop.departure_time || stop.arrival_time || 'N/A'}</div>
        <div style="font-size:9px;font-weight:700;color:#d97706;margin-top:2px;">Duration: ${stop.duration_text} | Dist: ${stop.distance_from_start_km} km</div>
      </div>`,
      { closeButton: false, className: 'pro-fleet-popup' }
    );
    routeGroup.addLayer(stopMarker);
    playbackStopMarkers.push({ stop, marker: stopMarker });
  });

  // 4. EXACT SAME VISUAL AS ACTUAL ROUTE TAKEN (Consistent 2-color road identity):
  // Find current playback point position
  const rawCurrPt = points[playbackIndex.value] || startPt;
  const currPlaybackPt = (rawCurrPt && isNearRoad(rawCurrPt.lat, rawCurrPt.lng)) ? rawCurrPt : startPt;
  let closestRoadIdx = 0;
  let minD = Infinity;
  for (let i = 0; i < playbackRoadCoords.length; i++) {
    const rd = playbackRoadCoords[i];
    const d = (rd[0] - currPlaybackPt.lat) ** 2 + (rd[1] - currPlaybackPt.lng) ** 2;
    if (d < minD) {
      minD = d;
      closestRoadIdx = i;
    }
  }

  // COLOR 1: COVERED PATH (Green #10b981) - road traversed up to current playback position
  let coveredCoords = playbackRoadCoords.slice(0, closestRoadIdx + 1);
  if (coveredCoords.length < 2) {
    coveredCoords = [playbackRoadCoords[0], playbackRoadCoords[1] || playbackRoadCoords[0]];
  }
  playbackCoveredPolyline = L.polyline(coveredCoords, {
    color: '#10b981', // Solid Vibrant Green - Actual Route Covered
    weight: 5.5,
    opacity: 0.95,
    smoothFactor: 1
  });
  routeGroup.addLayer(playbackCoveredPolyline);

  // COLOR 2: UNCOVERED PATH (Blue #0284c7) - Road path remaining ahead
  const remainingCoords = playbackRoadCoords.slice(closestRoadIdx);
  if (remainingCoords.length >= 2) {
    playbackRemainingPolyline = L.polyline(remainingCoords, {
      color: '#0284c7', // Solid Vibrant Blue - Road Remaining
      weight: 5,
      opacity: 0.95,
      smoothFactor: 1
    });
    routeGroup.addLayer(playbackRemainingPolyline);
  }

  // 5. Standard Fleet Vehicle Marker (Same pin design as moving fleet vehicles)
  const vehicleHtml = `
    <div class="v-marker-container">
      <div class="v-pulse" style="border-color: #10b981"></div>
      <div class="v-pin-pro" style="background:#10b981;box-shadow:0 2px 10px rgba(16,185,129,0.5);">
        <i class="pi pi-truck text-[11px] text-white"></i>
      </div>
    </div>
  `;
  const initialVehPt = playbackRoadCoords[closestRoadIdx] || [startPt.lat, startPt.lng];
  playbackVehicleMarker = L.marker([initialVehPt[0], initialVehPt[1]], {
    icon: L.divIcon({
      className: 'modern-v-marker',
      html: vehicleHtml,
      iconSize: [32, 32],
      iconAnchor: [16, 16]
    }),
    zIndexOffset: 1200
  });
  routeGroup.addLayer(playbackVehicleMarker);

  routeGroup.addTo(map);
  activeRouteLayer = routeGroup;

  // Fit bounds to the entire route
  const b = L.latLngBounds(playbackRoadCoords);
  map.fitBounds(b, { padding: [70, 70], maxZoom: 14 });
};

const cleanAddress = (addr) => {
  if (!addr) return '';
  // Remove Google Plus Code / Geo Code (e.g., "C7MP+3Q7, ", "VH5C+XQH, ", "24XM+RX8, ")
  return String(addr).replace(/^[A-Z0-9]{2,8}\+[A-Z0-9]{2,5},?\s*/i, '').trim();
};

const getStopDisplayText = (stop) => {
  if (!stop) return '';
  let addr = stop.address || stop.location || '';
  // 1. Remove Google Plus Code / Geo Code
  addr = cleanAddress(addr);
  // 2. Strip any leading "Stop #X:" or "Stop X:" prefix
  const cleaned = addr.replace(new RegExp(`^Stop\\s*#?\\s*${stop.stop_num || '\\d+'}\\s*[:\\-]?\\s*`, 'i'), '').trim();
  const finalAddr = cleanAddress(cleaned || addr);
  return finalAddr || `Stop ${stop.stop_num || ''}`;
};

const currentPlaybackPositionText = computed(() => {
  if (!playbackData.value) return 'Start Point';
  const curr = currentPlaybackPoint.value;
  if (!curr) return cleanAddress(playbackData.value.summary?.start_location) || 'Start Point';

  // 1. If at start
  if (playbackIndex.value === 0 || (curr.dist || 0) <= 0.2) {
    const src = cleanAddress(playbackData.value.summary?.start_location || (activePlaybackOrder.value ? getOrderSource(activePlaybackOrder.value) : ''));
    if (src && src !== 'Origin') return `Origin: ${src}`;
    return 'Origin / Trip Start';
  }

  // 2. If at or near a stop
  const stops = playbackData.value.stops || [];
  for (const s of stops) {
    if (s.distance_from_start_km !== undefined) {
      const dKm = Math.abs((curr.dist || 0) - (s.distance_from_start_km || 0));
      if (dKm <= 0.4) {
        const stopName = getStopDisplayText(s);
        return `Stop ${s.stop_num}: ${stopName}`;
      }
    }
  }

  // 3. If at or near end
  const totalPts = playbackData.value.points?.length || 0;
  const totalDist = playbackData.value.summary?.total_distance_km || 0;
  if ((totalPts > 0 && playbackIndex.value >= totalPts - 1) || (totalDist > 0 && (curr.dist || 0) >= totalDist - 0.2)) {
    const dst = cleanAddress(playbackData.value.summary?.end_location || (activePlaybackOrder.value ? getOrderDestination(activePlaybackOrder.value) : ''));
    if (dst && dst !== 'Destination') return `Destination: ${dst}`;
    return 'Destination / Trip End';
  }

  // 4. In transit along route
  return `In Transit (${curr.speed || 0} km/h • ${curr.dist || 0} km traversed)`;
});

const hydrateStopAddresses = async (stops) => {
  if (!stops || !stops.length) return;
  const geoUrl = getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.google_maps.reverse_geocode');
  for (const stop of stops) {
    const loc = stop.address || stop.location || '';
    const needsReverseGeocode = !loc || /^-?\d+(\.\d+)?,\s*-?\d+(\.\d+)?$/.test(loc.trim()) || loc.includes('(') || loc.startsWith('Stop');
    if (needsReverseGeocode && stop.lat && stop.lng) {
      try {
        const res = await apiClient.get(geoUrl, {
          params: { latitude: stop.lat, longitude: stop.lng }
        });
        const rawAddr = res.data?.message?.formatted_address;
        const addr = cleanAddress(rawAddr);
        if (addr) {
          stop.address = addr;
          stop.location = addr;
          const entry = playbackStopMarkers.find(m => m.stop === stop);
          if (entry && entry.marker) {
            entry.marker.setPopupContent(
              `<div style="font-family:Inter,sans-serif;padding:8px;min-width:200px;">
                <div style="font-size:8px;font-weight:900;color:#f59e0b;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:4px;">Stop ${stop.stop_num} (${stop.duration_text || 'Idle'})</div>
                <div style="font-size:11px;font-weight:700;color:#1e293b;line-height:1.3;">${addr}</div>
                <div style="font-size:9px;color:#64748b;margin-top:4px;">Arrival: ${stop.arrival_time || 'N/A'}</div>
                <div style="font-size:9px;color:#64748b;">Departure: ${stop.departure_time || stop.arrival_time || 'N/A'}</div>
                <div style="font-size:9px;font-weight:700;color:#d97706;margin-top:2px;">Duration: ${stop.duration_text} | Dist: ${stop.distance_from_start_km} km</div>
              </div>`
            );
          }
        }
      } catch (e) {
        // Fallback silently if offline or geocode unavailable
      }
    }
  }
};

const flyToPlaybackStop = (stop) => {
  if (!map || !stop || !stop.lat || !stop.lng) return;
  map.flyTo([stop.lat, stop.lng], 16, { duration: 1.2 });
  const entry = playbackStopMarkers.find(m => m.stop === stop);
  if (entry && entry.marker) {
    entry.marker.openPopup();
  }
};

const handleFlyToStopsClick = () => {
  if (!playbackData.value?.stops?.length) return;
  if (playbackData.value.stops.length === 1) {
    flyToPlaybackStop(playbackData.value.stops[0]);
  } else if (map && L) {
    const validPts = playbackData.value.stops
      .filter(s => s && s.lat && s.lng)
      .map(s => [s.lat, s.lng]);
    if (validPts.length > 0) {
      map.fitBounds(L.latLngBounds(validPts), { padding: [60, 60], maxZoom: 15 });
    }
  }
};

const togglePlaybackPlay = () => {
  if (isPlaybackPlaying.value) {
    pausePlayback();
  } else {
    startPlayback();
  }
};

const startPlayback = () => {
  if (!playbackData.value?.points?.length) return;
  const points = playbackData.value.points;
  if (playbackIndex.value >= points.length - 1) {
    playbackIndex.value = 0;
  }
  isPlaybackPlaying.value = true;
  runPlaybackStep();
};

const pausePlayback = () => {
  isPlaybackPlaying.value = false;
  if (playbackAnimationTimer) {
    clearTimeout(playbackAnimationTimer);
    playbackAnimationTimer = null;
  }
};

const stopPlaybackAnimation = () => {
  pausePlayback();
};

const runPlaybackStep = () => {
  if (!isPlaybackPlaying.value) return;
  const points = playbackData.value?.points;
  if (!points || playbackIndex.value >= points.length - 1) {
    isPlaybackPlaying.value = false;
    return;
  }

  const step = Math.max(1, Math.round(playbackSpeed.value));
  playbackIndex.value = Math.min(points.length - 1, playbackIndex.value + step);
  updatePlaybackVehiclePosition();

  if (playbackIndex.value < points.length - 1) {
    const delay = Math.max(25, Math.round(180 / playbackSpeed.value));
    playbackAnimationTimer = setTimeout(runPlaybackStep, delay);
  } else {
    isPlaybackPlaying.value = false;
  }
};

const handlePlaybackSeek = (val) => {
  const points = playbackData.value?.points;
  if (!points || !points.length) return;
  playbackIndex.value = Math.max(0, Math.min(points.length - 1, val));
  updatePlaybackVehiclePosition();
};

const updatePlaybackVehiclePosition = () => {
  const points = playbackData.value?.points;
  if (!points || !playbackVehicleMarker) return;
  const pt = points[playbackIndex.value];
  if (!pt || !pt.lat || !pt.lng) return;

  // Dynamically update covered road (Green) and remaining road (Blue) along high-density road geometry
  if (playbackRoadCoords && playbackRoadCoords.length >= 2) {
    let closestRoadIdx = 0;
    let minD = Infinity;
    for (let i = 0; i < playbackRoadCoords.length; i++) {
      const rd = playbackRoadCoords[i];
      const d = (rd[0] - pt.lat) ** 2 + (rd[1] - pt.lng) ** 2;
      if (d < minD) {
        minD = d;
        closestRoadIdx = i;
      }
    }

    // Snap vehicle marker directly onto the road geometry
    const roadPt = playbackRoadCoords[closestRoadIdx];
    playbackVehicleMarker.setLatLng([roadPt[0], roadPt[1]]);

    if (playbackCoveredPolyline) {
      const newCovered = playbackRoadCoords.slice(0, closestRoadIdx + 1);
      if (newCovered.length >= 2) {
        playbackCoveredPolyline.setLatLngs(newCovered);
      }
    }
    if (playbackRemainingPolyline) {
      const newRemaining = playbackRoadCoords.slice(closestRoadIdx);
      if (newRemaining.length >= 2) {
        playbackRemainingPolyline.setLatLngs(newRemaining);
      }
    }
  } else {
    playbackVehicleMarker.setLatLng([pt.lat, pt.lng]);
  }
};

const setPlaybackSpeed = (speed) => {
  playbackSpeed.value = speed;
};

// [mock build — live device] Refresh the e-lock panel every 5 s while a vehicle is open, so the real T98E lock
// (reporting over Bluetooth) shows Open/Closed, Sealed/Unsealed and battery without pressing refresh.
const _elockLiveTimer = setInterval(async () => {
  const v = selectedVehicle.value;
  if (!v || document.hidden) return;
  const objectno = v.name || v.vehicle_number || v.vehicle_id;
  if (!objectno) return;
  try {
    const [s, e] = await Promise.all([
      apiClient.get(getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.timescale_telemetry.get_elock_status'), { params: { objectno, _t: Date.now() } }),
      apiClient.get(getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.timescale_telemetry.get_elock_events'), { params: { objectno, limit: 10, _t: Date.now() } }),
    ]);
    if (selectedVehicle.value !== v) return;
    const el = s.data?.message?.elock;
    if (s.data?.message?.success && el) {
      selectedVehicleELockStatus.value = { ...(selectedVehicleELockStatus.value || {}), ...el };
      if (el.address) selectedVehicleELockAddress.value = el.address + (el.location_source ? ` (${el.location_source})` : '');
      else if (el.latitude && el.longitude) selectedVehicleELockAddress.value = `${Number(el.latitude).toFixed(5)}, ${Number(el.longitude).toFixed(5)}`;
    }
    if (e.data?.message?.success) selectedVehicleELockEvents.value = e.data.message.data || [];
  } catch { /* backend offline — keep last values */ }
}, 5000);
onBeforeUnmount(() => clearInterval(_elockLiveTimer));

const _camRecUrl = (id) => `${(import.meta.env.VITE_API_BASE || '').replace(/\/$/, '')}/iot/jimi/recordings/${encodeURIComponent(id)}`;
const _formatCamBytes = (b) => { const n = Number(b || 0); return n < 1024 ? `${n} B` : n < 1048576 ? `${Math.round(n / 1024)} KB` : `${(n / 1048576).toFixed(1)} MB`; };
async function fetchCamRecordings() {
  const vn = selectedVehicle.value?.vehicle_number || selectedVehicle.value?.name;
  if (!vn) return;
  camRecLoading.value = true;
  try {
    const { data } = await apiClient.get('/iot/jimi/recordings', { params: { vehicle: vn } });
    camRecordings.value = data?.recordings || [];
  } catch { camRecordings.value = []; }
  finally { camRecLoading.value = false; }
}
async function refreshCamAlerts() {
  const vn = selectedVehicle.value?.vehicle_number || selectedVehicle.value?.name;
  if (!vn) return;
  camAlertsRefreshing.value = true;
  try {
    const { data } = await apiClient.get(getUrl(API_ENDPOINTS.frappe, ResourceName.METHOD, 'cargoa_transport.api.timescale_telemetry.get_cam_alerts', { vehicle_id: vn, limit: 20 }));
    if (data?.message?.success) camAlerts.value = data.message.data || [];
  } catch {}
  finally { camAlertsRefreshing.value = false; }
}
watch(activeDetailTab, (tab) => { if (tab === 'camera') fetchCamRecordings(); });

</script>

<template>
  <Toast position="top-right" />
  <div class="h-[100dvh] w-full flex flex-col overflow-hidden bg-slate-50 font-sans text-slate-900 relative">
    <header class="min-h-12 bg-white border-b border-slate-200 flex flex-wrap items-center justify-between gap-2 px-3 sm:px-4 py-2 z-50 shrink-0 shadow-sm">
      <div class="flex items-center gap-6">
        <div class="flex items-center gap-2">
          <h1 class="text-[12px] font-black text-blue-700 uppercase tracking-tighter">Fleet Command</h1>
          <span class="text-[9px] font-bold text-slate-400 bg-slate-100 px-1.5 py-0.5 rounded uppercase tracking-widest">Live</span>
        </div>
        <div class="hidden md:flex items-center gap-3">
          <div v-for="stat in statsCards" 
               :key="stat.key" 
               @click="handleStatCardClick(stat.key)"
               class="flex items-center gap-2 px-2.5 py-1 rounded-lg transition-all cursor-pointer hover:shadow-md hover:scale-105 active:scale-95 border border-transparent hover:border-slate-200" 
               :class="stat.bg">
            <i :class="[stat.icon, stat.text]" class="text-[10px]"></i>
            <span class="text-[11px] font-black text-slate-700">{{ stat.value }}</span>
            <span class="text-[11px] font-bold text-slate-600 uppercase tracking-tight">{{ stat.label }}</span>
          </div>
        </div>
      </div>
      <div class="flex items-center gap-4">
        <div class="text-right leading-none">
          <p class="text-[8px] font-bold text-slate-400 uppercase mb-0.5 tracking-widest">Last Update</p>
          <p class="text-[10px] font-black text-slate-600">{{ lastUpdated.toLocaleTimeString() }}</p>
        </div>
        <button @click="handleRefresh" title="Refresh Fleet Data" class="w-8 h-8 flex items-center justify-center rounded-lg bg-blue-600 text-white hover:bg-blue-700 shadow-md cursor-pointer transition-all active:scale-95">
          <i class="pi pi-refresh text-[10px]" :class="{'animate-spin': isLoading}"></i>
        </button>
      </div>
    </header>

    <div class="flex-1 min-h-0 flex overflow-hidden relative">
      <!-- Custom Zoom and Recenter Controls Overlay -->
      <div class="absolute left-3 sm:left-4 z-50 flex flex-col gap-2 transition-all duration-300" 
           :class="[
             isSidebarCollapsed ? 'top-4' : 'top-4 lg:left-[270px]',
             showFilters ? 'opacity-0 pointer-events-none' : 'opacity-100'
           ]" 
           style="transition: all 0.5s cubic-bezier(0.16, 1, 0.3, 1);">
        <button @click="recenterMap" title="Recenter" class="w-9 h-9 bg-white shadow-xl rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-50 transition-all flex items-center justify-center">
          <i class="pi pi-compass text-[15px]"></i>
        </button>
        <div class="flex flex-col bg-white shadow-xl rounded-lg border border-slate-200 overflow-hidden mt-1">
          <button @click="updateZoom(zoomLevel + 1)" title="Zoom In" class="w-9 h-9 text-slate-700 hover:bg-slate-50 transition-all flex items-center justify-center border-b border-slate-100">
            <i class="pi pi-plus text-[12px]"></i>
          </button>
          <button @click="updateZoom(zoomLevel - 1)" title="Zoom Out" class="w-9 h-9 text-slate-700 hover:bg-slate-50 transition-all flex items-center justify-center">
            <i class="pi pi-minus text-[12px]"></i>
          </button>
        </div>
      </div>

      <div class="absolute left-3 right-3 bottom-3 h-[42dvh] sm:top-4 sm:left-4 sm:right-auto sm:bottom-4 sm:h-auto z-40 transition-transform duration-500 cubic-bezier(0.16, 1, 0.3, 1)"
           :class="isSidebarCollapsed ? '-translate-x-[calc(100%+20px)]' : 'translate-x-0'">
       <aside class="w-full sm:w-[240px] h-full bg-white/95 backdrop-blur border border-slate-200 rounded-2xl flex flex-col shadow-2xl relative" style="overflow: visible !important;">
  <div class="p-3 border-b border-slate-100 flex items-center justify-between bg-slate-50/50">
    <div class="flex gap-4">
      <button @click="activeSideTab = 'vehicles'" :class="activeSideTab === 'vehicles' ? 'text-blue-700 font-black border-b border-blue-700' : 'text-slate-400'" class="text-[10px] uppercase py-1 tracking-wider">Vehicles ({{ filteredVehicles.length }})</button>
      <button @click="activeSideTab = 'assets'" :class="activeSideTab === 'assets' ? 'text-blue-700 font-black border-b border-blue-700' : 'text-slate-400'" class="text-[10px] uppercase py-1 tracking-wider">Assets ({{ filteredAssets.length }})</button>
      <button @click="activeSideTab = 'alerts'" :class="activeSideTab === 'alerts' ? 'text-blue-700 font-black border-b border-blue-700' : 'text-slate-400'" class="text-[10px] uppercase py-1 tracking-wider">Alerts ({{ totalAlertsCount }})</button>
    </div>
    <button @click="isSidebarCollapsed = true" class="w-6 h-6 flex items-center justify-center rounded bg-slate-100 hover:bg-slate-200"><i class="pi pi-chevron-left text-[10px]"></i></button>
  </div>

  <div v-if="activeSideTab !== 'alerts'" class="flex flex-col h-full overflow-hidden">


    <div class="p-3 bg-white space-y-2 border-b border-slate-100 shrink-0">
      <div class="relative flex items-center gap-2">
        <i class="pi pi-search absolute left-2.5 text-slate-400 text-[10px]"></i>
        <input v-model="searchQuery" :placeholder="'Search ' + activeSideTab + '...'" class="w-full pl-8 pr-3 py-2 text-[10px] border border-slate-100 rounded-lg bg-slate-50 outline-none" />
        <button @click="showFilters = !showFilters" :class="showFilters ? 'bg-slate-800 text-white' : 'bg-slate-100 text-slate-500'" class="w-9 h-9 flex items-center justify-center rounded-lg border transition-all shadow-sm"><i class="pi pi-filter text-[10px]"></i></button>
      </div>
    </div>

    <div class="flex-1 overflow-y-auto custom-scrollbar divide-y divide-slate-50">
      <template v-if="activeSideTab === 'vehicles'">
        <div v-for="v in filteredVehicles" :key="v.vehicle_id" @click="handleExpandSpecs(v.vehicle_id)" 
            :class="selectedVehicle?.vehicle_id === v.vehicle_id ? 'bg-blue-50 border-l-4 border-blue-600' : 'hover:bg-slate-50 border-l-4 border-transparent'"
            class="px-4 py-3.5 cursor-pointer flex items-center gap-3 transition-all group">
          <div class="w-2.5 h-2.5 rounded-full ring-2 ring-white shadow-sm shrink-0" :style="{background: getStatusColor(v)}"></div>
          <div class="flex-1 min-w-0">
            <div class="text-[11px] font-black truncate uppercase text-slate-800 tracking-wide">{{ v.vehicle_id }}</div>
            <div v-if="getVehicleLocationText(v)" class="text-[9px] font-bold text-slate-400 truncate uppercase mt-0.5 tracking-tighter">
              {{ getVehicleLocationText(v) }}
            </div>
          </div>
          <div class="flex flex-col items-end gap-1 shrink-0">
            <span class="text-[9px] font-bold px-2 py-0.5 rounded uppercase tracking-wider border"
                  :style="{ 
                    color: getStatusColor(v), 
                    borderColor: getStatusColor(v) + '30',
                    backgroundColor: getStatusColor(v) + '15'
                  }">
              {{ getVehicleDetailedStatus(v).toUpperCase() }}
            </span>
            <span class="text-[8px] font-bold px-2 py-0.5 rounded uppercase tracking-wider"
                  :class="resolveTrackingDataSource(v) === 'WEBFLEET' ? 'text-[#8b5cf6] bg-[#f5f3ff] border border-[#ddd6fe]' : 'text-blue-600 bg-blue-50 border border-blue-100'">
              {{ resolveTrackingDataSource(v) }}
            </span>
          </div>
        </div>
      </template>
      <template v-else-if="activeSideTab === 'assets'">
        <div v-for="a in filteredAssets" :key="a.asset_id || a.name" @click="handleExpandAssetSpecs(a.asset_id || a.name)"
            :class="selectedAsset?.asset_id === a.asset_id ? 'bg-indigo-50 border-l-4 border-indigo-600' : 'hover:bg-slate-50 border-l-4 border-transparent'"
            class="px-4 py-3.5 cursor-pointer flex items-center gap-3 transition-all group">
          <div class="w-2.5 h-2.5 rounded-full ring-2 ring-white shadow-sm shrink-0" :style="{background: getStatusColor(a)}"></div>
          <div class="flex-1 min-w-0">
            <div class="text-[11px] font-black truncate uppercase text-slate-800 tracking-wide">{{ a.name || a.asset_id }}</div>
            <div v-if="getVehicleLocationText(a)" class="text-[9px] font-bold text-slate-400 truncate uppercase mt-0.5 tracking-tighter">
              {{ getVehicleLocationText(a) }}
            </div>
          </div>
          <div class="flex flex-col items-end gap-1 shrink-0">
            <span class="text-[9px] font-bold px-2 py-0.5 rounded uppercase tracking-wider border"
                  :style="{ 
                    color: getStatusColor(a), 
                    borderColor: getStatusColor(a) + '30',
                    backgroundColor: getStatusColor(a) + '15'
                  }">
              {{ getVehicleDetailedStatus(a).toUpperCase() }}
            </span>
            <span class="text-[8px] font-bold px-2 py-0.5 rounded uppercase tracking-wider"
                  :class="resolveTrackingDataSource(a) === 'WEBFLEET' ? 'text-[#8b5cf6] bg-[#f5f3ff] border border-[#ddd6fe]' : 'text-blue-600 bg-blue-50 border border-blue-100'">
              {{ resolveTrackingDataSource(a) }}
            </span>
          </div>
        </div>
      </template>
    </div>
  </div>

  <div v-if="activeSideTab === 'alerts'" class="flex flex-col h-full overflow-hidden">
    <div class="flex bg-slate-100 p-1 shrink-0 m-2 rounded-lg gap-1">
      <button v-for="tab in alertTabs" :key="tab.key" @click="activeAlertTab = tab.key" 
              :class="activeAlertTab === tab.key ? 'bg-white text-blue-700 shadow-sm font-bold' : 'text-slate-400 font-semibold'" 
              class="flex-1 py-1.5 px-1 text-[8px] uppercase tracking-tight rounded-md transition-all flex items-center justify-center gap-1.5 min-w-0">
        <span class="truncate">{{ tab.label }}</span>
        <span v-if="tab.count > 0" class="text-[7.5px] px-1.5 py-0.5 rounded-full font-bold shrink-0 leading-none"
              :class="tab.badgeClass">
          {{ tab.count > 99 ? '99+' : tab.count }}
        </span>
      </button>
    </div>
    <div class="flex-1 overflow-y-auto p-2 space-y-2 custom-scrollbar">
      <template v-if="filteredEvents.length > 0">
        <div v-for="evt in filteredEvents" :key="evt.msgid || evt.timestamp" 
             @click="(evt.vehicle_id || evt.objectno) ? handleAlertClick(evt) : null"
             :title="`${evt.objectno || evt.vehicle_id || 'Alert'}\n👤 Driver: ${getEventDriver(evt) || 'Not Assigned'}\n⚠️ ${evt.msg_text || evt.message || ''}${evt.pos_text ? ' \n📍 ' + evt.pos_text : ''}`"
             class="h-[74px] p-2 rounded-lg border shadow-sm flex items-center gap-2 cursor-pointer transition-all hover:border-blue-300 hover:shadow select-none shrink-0"
             :class="(evt.type === 'critical' || evt.category === 'alarm') ? 'bg-rose-50/40 border-rose-200' : ((evt.type === 'warning' || evt.category === 'warning') ? 'bg-amber-50/40 border-amber-200' : 'bg-blue-50/30 border-blue-100')">
          <i class="pi text-[12px] shrink-0" 
             :class="(evt.type === 'critical' || evt.category === 'alarm') ? 'pi-exclamation-triangle text-rose-500' : ((evt.type === 'warning' || evt.category === 'warning') ? 'pi-exclamation-circle text-amber-500' : 'pi-info-circle text-blue-500')"></i>
          <div class="flex-1 min-w-0 h-full flex flex-col justify-between py-0.5">
            <div class="flex justify-between items-center gap-1 min-w-0">
              <span class="text-[11px] font-black uppercase text-slate-800 truncate leading-tight">
                {{ evt.objectno || evt.vehicle_id }}
              </span>
              <span style="font-size: 8px; line-height: 1.1;" class="font-medium text-slate-400 shrink-0 whitespace-nowrap opacity-80">
                {{ formatDate(evt.msg_time || evt.timestamp) }}
              </span>
            </div>
            <p class="text-[10px] font-semibold leading-tight truncate" 
               :class="(evt.type === 'critical' || evt.category === 'alarm') ? 'text-rose-700' : ((evt.type === 'warning' || evt.category === 'warning') ? 'text-amber-800' : 'text-slate-700')">
              {{ evt.msg_text || evt.message }}
            </p>
            <div class="flex justify-between items-center gap-1 min-w-0">
              <p class="text-[8px] text-slate-500 truncate flex-1 min-w-0 flex items-center gap-0.5">
                <i class="pi pi-map-marker text-[7px] shrink-0 text-rose-400"></i>
                <span class="truncate">{{ (evt.pos_text && typeof evt.pos_text === 'string' && !evt.pos_text.trim().startsWith('{') && evt.pos_text !== 'None') ? evt.pos_text : 'Position not reported' }}</span>
              </p>
              <span v-if="evt.source" 
                    class="text-[7px] font-bold px-1.5 py-0.5 rounded uppercase tracking-wider shrink-0"
                    :class="formatAlertSource(evt.source) === 'WEBFLEET' ? 'text-[#8b5cf6] bg-[#f5f3ff] border border-[#ddd6fe]' : 'text-blue-600 bg-blue-50 border border-blue-100'">
                {{ formatAlertSource(evt.source) }}
              </span>
            </div>
          </div>
        </div>
      </template>

      <template v-else>
        <div class="h-48 flex flex-col items-center justify-center text-slate-400 space-y-2">
          <i class="pi pi-bell-slash text-2xl text-slate-300"></i>
          <span class="text-[10px] font-medium uppercase tracking-wider">No {{ activeAlertTab }} alerts</span>
        </div>
      </template>
    </div>
  </div>
</aside>
      </div>

      <transition name="filter-pop">
        <div v-if="showFilters" 
             class="absolute left-3 right-3 bottom-3 h-[58dvh] sm:top-4 sm:bottom-4 sm:w-[280px] sm:h-auto sm:right-auto z-[90] transition-all duration-400 mobile-filter-panel"
             :style="{ left: isSidebarCollapsed ? '4px' : '255px' }">
          <div class="h-full bg-white/95 backdrop-blur border border-slate-200 rounded-2xl flex flex-col shadow-[20px_0_60px_rgba(0,0,0,0.1)] overflow-hidden">
            <div class="p-4 border-b bg-slate-800 text-white flex justify-between items-center shadow-lg">
              <div class="flex items-center gap-2"><i class="pi pi-filter text-sm"></i><span class="text-[10px] font-black uppercase tracking-widest">FILTER</span></div>
              <button @click="showFilters = false" class="text-white hover:text-rose-400"><i class="pi pi-times text-[10px]"></i></button>
            </div>
            <div class="flex-1 overflow-y-auto p-5 space-y-8 custom-scrollbar">
              <section class="space-y-4">
                <h3 class="text-[10px] font-black text-slate-800 uppercase tracking-widest border-b pb-2">Tracking Source</h3>
                <div class="space-y-2">
                  <template v-if="userAllowedDataSources.length > 1">
                    <label v-for="source in userAllowedDataSources" :key="source" 
                           class="flex items-center justify-between p-2.5 rounded-xl border border-slate-100 hover:bg-slate-50 cursor-pointer transition-all">
                      <span class="text-[10px] font-bold text-slate-600 capitalize">{{ source }}</span>
                      <input type="radio" :value="source" v-model="selectedSource" name="trackingSource" class="w-4 h-4 text-blue-600 border-slate-300" />
                    </label>
                  </template>
                  <template v-else>
                    <div class="flex items-center justify-between p-2.5 rounded-xl border border-slate-100 bg-slate-50">
                      <span class="text-[10px] font-bold text-slate-700 uppercase">{{ userAllowedDataSources[0] }}</span>
                      <span class="text-[8px] font-bold px-2 py-0.5 rounded uppercase tracking-wider"
                            :class="userAllowedDataSources[0] === 'WEBFLEET' ? 'text-[#8b5cf6] bg-[#f5f3ff] border border-[#ddd6fe]' : 'text-blue-600 bg-blue-50 border border-blue-100'">
                        {{ userAllowedDataSources[0] }}
                      </span>
                    </div>
                  </template>
                </div>
              </section>
              <section class="space-y-4">
                <h3 class="text-[10px] font-black text-slate-800 uppercase tracking-widest border-b pb-2">Vehicle Status</h3>
                <div class="space-y-3">
                  <label v-for="(val, key) in statusFilters" :key="key" class="flex items-center justify-between p-2.5 rounded-xl border border-slate-100 hover:bg-slate-50 cursor-pointer transition-all">
                    <div class="flex items-center gap-3"><div class="w-1.5 h-1.5 rounded-full" :style="{background: getStatusColor(key)}"></div><span class="text-[10px] font-bold text-slate-600 capitalize">{{ key }}</span></div>
                    <input type="checkbox" v-model="statusFilters[key]" class="w-4 h-4 rounded-md border-slate-300 text-blue-600" />
                  </label>
                </div>
              </section>
            </div>
            <div class="p-4 bg-slate-50 border-t flex justify-between">
              <button @click="statusFilters = { moving: true, idle: true, stopped: true, offline: true }; selectedSource = userAllowedDataSources.includes('All') ? 'All' : userAllowedDataSources[0];" class="text-[9px] font-black text-slate-400 hover:text-blue-600 uppercase">Reset</button>
              <button @click="showFilters = false" class="px-5 py-2 bg-slate-800 text-white text-[9px] font-black uppercase rounded-lg shadow-md active:scale-95 transition-all">Apply</button>
            </div>
          </div>
        </div>
      </transition>

      <main class="flex-1 min-w-0 min-h-0 relative bg-slate-200 overflow-hidden">
        <button v-if="isSidebarCollapsed" @click="isSidebarCollapsed = false" class="absolute top-4 left-4 z-50 w-10 h-10 bg-white shadow-xl rounded-lg border border-slate-200 flex items-center justify-center text-blue-600 hover:bg-slate-50 hover:scale-105 active:scale-95 transition-all">
          <i class="pi pi-chevron-right text-[12px] font-black"></i>
        </button>

        <div ref="mapContainer" class="w-full h-full min-h-[320px] z-10"></div>
        
        <!-- FLOATING ROUTE PLAYBACK CONTROLLER DOCK (AC2, AC3) -->
        <transition name="card-pop">
          <div v-if="selectedPlaybackOrder && playbackData && activeDetailTab === 'orders'" 
               class="absolute bottom-6 left-1/2 -translate-x-1/2 z-50 bg-white/95 backdrop-blur-md rounded-2xl shadow-2xl border border-slate-200 px-4 py-3 flex flex-col gap-2.5 max-w-[94vw] sm:max-w-[620px] w-full transition-all">
            
            <!-- Top Row: Order ID, Distance, Duration, Toggle Stops & Close -->
            <div class="flex items-center justify-between border-b border-slate-100 pb-2">
              <div class="flex items-center gap-2 min-w-0">
                <span class="w-2.5 h-2.5 rounded-full bg-blue-600 animate-pulse shrink-0"></span>
                <span class="text-[10px] font-black uppercase tracking-tight text-slate-800 truncate">
                  Playback: {{ getDisplayOrderTitle(selectedPlaybackOrder) }}
                </span>
                <span class="text-[8px] font-bold px-2 py-0.5 rounded-full bg-blue-50 text-blue-700 border border-blue-200 uppercase shrink-0">
                  {{ playbackData.summary?.total_distance_km }} km • {{ playbackData.summary?.total_duration }}
                </span>
              </div>
              <div class="flex items-center gap-1.5 shrink-0 ml-2">
                <button @click="showPlaybackDetails = !showPlaybackDetails" 
                        class="px-2 py-1 text-[8px] font-black uppercase tracking-wider rounded-lg border transition-all flex items-center gap-1"
                        :class="showPlaybackDetails ? 'bg-blue-600 text-white border-blue-600' : 'bg-slate-100 hover:bg-slate-200 text-slate-600 border-slate-200'">
                  <i :class="showPlaybackDetails ? 'pi pi-chevron-down' : 'pi pi-list'" class="text-[8px]"></i>
                  Stops ({{ playbackData.stops?.length || 0 }})
                </button>
                <button @click="closeOrderPlayback" title="Exit Route Playback" class="w-6 h-6 flex items-center justify-center rounded-full hover:bg-slate-100 text-slate-400 hover:text-slate-700 transition-colors">
                  <i class="pi pi-times text-[10px]"></i>
                </button>
              </div>
            </div>

            <!-- AC3 Real-Time Movement Coordinates & Distance at Scrubber Point -->
            <div class="flex items-center justify-between text-[8px] font-bold text-slate-500 bg-slate-50/90 px-2.5 py-1 rounded-lg border border-slate-100">
              <span class="truncate max-w-[300px] text-slate-700 font-bold flex items-center gap-1">
                <i class="pi pi-map-marker text-blue-600 text-[9px] shrink-0"></i>
                <span class="truncate">
                  {{ currentPlaybackPositionText }}
                </span>
              </span>
              <span class="shrink-0 text-slate-600 ml-2">
                <span class="text-blue-600 font-black">{{ currentPlaybackPoint?.dist || 0 }} km</span> / {{ playbackData.summary?.total_distance_km }} km
              </span>
            </div>

            <!-- Center Row: Play/Pause, Scrubber, Speed Pills -->
            <div class="flex items-center gap-3">
              <!-- Play/Pause Button -->
              <button @click="togglePlaybackPlay" 
                      class="w-9 h-9 rounded-xl bg-blue-600 hover:bg-blue-700 text-white flex items-center justify-center shadow-md active:scale-95 transition-all shrink-0">
                <i :class="isPlaybackPlaying ? 'pi pi-pause' : 'pi pi-play text-[11px] ml-0.5'" class="text-[12px]"></i>
              </button>

              <!-- Scrubber Bar -->
              <div class="flex-1 flex flex-col gap-1 min-w-0">
                <div class="relative flex items-center">
                  <input type="range" 
                         min="0" 
                         :max="Math.max(0, (playbackData?.points?.length || 1) - 1)" 
                         :value="playbackIndex" 
                         @input="handlePlaybackSeek(Number($event.target.value))"
                         class="w-full h-1.5 bg-slate-200 rounded-lg appearance-none cursor-pointer accent-blue-600 focus:outline-none" />
                </div>
                <div class="flex justify-between items-center text-[8.5px] font-bold text-slate-400">
                  <span class="truncate">{{ currentPlaybackPoint?.timestamp || currentPlaybackPoint?.time || playbackData.summary?.start_time }}</span>
                  <span class="font-black text-slate-700 shrink-0 ml-2">
                    {{ currentPlaybackPoint?.speed || 0 }} km/h
                  </span>
                  <span class="truncate ml-2">{{ playbackData.summary?.end_time }}</span>
                </div>
              </div>

              <!-- Speed Selector Pills -->
              <div class="flex items-center bg-slate-100 p-0.5 rounded-lg border border-slate-200/60 shrink-0">
                <button v-for="spd in [1, 2, 5]" 
                        :key="spd" 
                        @click="setPlaybackSpeed(spd)"
                        class="px-2 py-1 text-[8.5px] font-black rounded-md transition-all uppercase"
                        :class="playbackSpeed === spd ? 'bg-white text-blue-700 shadow-sm' : 'text-slate-500 hover:text-slate-800'">
                  {{ spd }}x
                </button>
              </div>
            </div>

            <!-- Expandable AC3 Stops & Journey Details Drawer -->
            <div v-if="showPlaybackDetails" class="border-t border-slate-100 pt-2.5 space-y-2 max-h-[190px] overflow-y-auto custom-scrollbar">
              <div class="grid grid-cols-4 gap-2 text-center text-[8px] bg-slate-50 p-2 rounded-xl border border-slate-100">
                <div>
                  <span class="text-slate-400 font-bold uppercase block">Moving Time</span>
                  <span class="font-black text-slate-700">{{ playbackData.summary?.moving_duration || 'N/A' }}</span>
                </div>
                <div>
                  <span class="text-slate-400 font-bold uppercase block">Idle Time</span>
                  <span class="font-black text-amber-600">{{ playbackData.summary?.total_idle_duration || '0m' }}</span>
                </div>
                <div>
                  <span class="text-slate-400 font-bold uppercase block">Avg Speed</span>
                  <span class="font-black text-slate-700">{{ playbackData.summary?.avg_speed_kmh || 0 }} km/h</span>
                </div>
                <div>
                  <span class="text-slate-400 font-bold uppercase block">Max Speed</span>
                  <span class="font-black text-slate-700">{{ playbackData.summary?.max_speed_kmh || 0 }} km/h</span>
                </div>
              </div>

              <!-- Stops List -->
              <div v-if="playbackData.stops && playbackData.stops.length" class="space-y-1">
                <div class="text-[7.5px] font-black text-slate-400 uppercase tracking-wider px-1">Detected Stops</div>
                <div v-for="stop in playbackData.stops" :key="stop.stop_num"
                     @click="flyToPlaybackStop(stop)"
                     class="p-2 rounded-lg bg-amber-50/50 hover:bg-amber-50 border border-amber-200/60 flex items-center justify-between text-[8px] cursor-pointer transition-all">
                  <div class="flex items-center gap-1.5 min-w-0">
                    <span class="w-4 h-4 rounded-full bg-amber-500 text-white font-black text-[8px] flex items-center justify-center shrink-0">P</span>
                    <div class="truncate">
                      <span class="font-black text-slate-800">Stop {{ stop.stop_num }}: {{ getStopDisplayText(stop) }}</span>
                      <span class="text-slate-400 block text-[7.5px]">Arr: {{ stop.arrival_time || 'N/A' }} • Dep: {{ stop.departure_time || stop.arrival_time || 'N/A' }}</span>
                    </div>
                  </div>
                  <div class="text-right shrink-0 ml-2">
                    <span class="font-black text-amber-700 block">{{ stop.duration_text }}</span>
                    <span class="text-slate-400 text-[7px]">{{ stop.distance_from_start_km }} km</span>
                  </div>
                </div>
              </div>
              <div v-else class="text-center py-2 text-[8px] font-bold text-slate-400 uppercase tracking-wider">
                No stationary stops detected (Continuous transit)
              </div>
            </div>
          </div>
        </transition>
        
  <!-- ASSET DETAILS PANEL -->
  <transition name="card-pop">
  <div v-if="showFullAssetDetails && selectedAsset" class="absolute inset-x-3 bottom-3 top-auto h-[72dvh] sm:top-4 sm:right-4 sm:left-auto sm:bottom-4 sm:h-auto w-auto sm:w-[380px] z-[60] flex flex-col pointer-events-none">
    <div class="h-full bg-white border border-slate-200 rounded-2xl flex flex-col overflow-hidden shadow-2xl pointer-events-auto">
      
      <div class="p-4 bg-[#0f172a] text-white shrink-0">
        <div class="flex justify-between items-start mb-4">
          <div class="flex items-center gap-3">
            <div class="w-10 h-10 bg-slate-800 rounded-xl flex items-center justify-center border border-slate-700">
              <i class="pi pi-box text-lg text-slate-300"></i>
            </div>
            <div>
              <h2 class="text-[15px] font-black tracking-tight leading-none uppercase">{{ selectedAsset.name || selectedAsset.asset_id }}</h2>
              <div class="flex items-center gap-2 mt-2">
                <span class="w-2 h-2 rounded-full animate-pulse" :style="{background: getStatusColor(selectedAsset)}"></span>
                <span class="text-[10px] font-bold uppercase tracking-widest text-slate-400">
                  {{ getVehicleDetailedStatus(selectedAsset) === 'stopped' ? 'Standstill' : 'Active' }}
                </span>
              </div>
            </div>
          </div>
          <button @click="showFullAssetDetails = false" class="text-slate-400 hover:text-white transition-colors">
            <i class="pi pi-times text-sm"></i>
          </button>
        </div>

        <div class="flex bg-slate-800/50 p-1 rounded-xl border border-slate-700/50">
          <button v-for="tab in ['details', 'notifications']" 
                  :key="tab" @click="activeAssetTab = tab"
                  class="flex-1 py-2.5 rounded-lg flex flex-col items-center justify-center transition-all group relative"
                  :class="activeAssetTab === tab ? 'bg-blue-600 text-white shadow-lg' : 'text-slate-400 hover:text-slate-200'">
            <span class="absolute -top-10 bg-slate-900 text-[8px] px-2 py-1 rounded opacity-0 group-hover:opacity-100 transition-opacity uppercase font-bold tracking-widest">
              {{ tab }}
            </span>
            <i :class="tab === 'details' ? 'pi pi-wifi' : 'pi pi-bell'" class="text-xs"></i>
          </button>
        </div>
      </div>

      <div class="flex-1 overflow-y-auto custom-scrollbar bg-[#f8fafc]">
        
        <div v-if="activeAssetTab === 'details'" class="p-4 space-y-3 animation-slide-up">
          <section class="bg-white rounded-xl border border-slate-100 shadow-sm overflow-hidden">
            <div class="px-3 py-2 bg-slate-50/80 border-b border-slate-100 flex justify-between items-center">
              <span class="text-[9px] font-black text-slate-500 uppercase tracking-widest">Position</span>
              <i class="pi pi-map-marker text-[9px] text-slate-300"></i>
            </div>
            <div class="p-4 flex gap-4 pr-6 relative">
               <div class="w-10 h-10 rounded-xl bg-blue-50 flex items-center justify-center shrink-0 border border-blue-100">
                  <i class="pi pi-map-marker text-blue-600 text-sm"></i>
               </div>
               <div class="min-w-0">
                  <span class="text-[8px] font-bold text-slate-400 uppercase block mb-1">Current Geo-Location</span>
                  <p class="text-[12px] font-black text-slate-700 leading-tight">
                     {{ selectedAssetDetails?.position?.address || getVehicleLocationText(selectedAsset) || 'Updating...' }}
                  </p>
                  <p v-if="selectedAssetDetails?.position?.latitude" class="text-[9px] font-bold text-slate-400 mt-1 uppercase">
                     LAT: {{ selectedAssetDetails.position.latitude }} • LNG: {{ selectedAssetDetails.position.longitude }}
                  </p>
               </div>
            </div>
          </section>

          <template v-if="selectedAsset.source === 'eLock'">
            <section class="bg-white rounded-xl border border-slate-100 shadow-sm overflow-hidden">
              <div class="px-3 py-2 bg-slate-50/80 border-b border-slate-100 flex justify-between items-center">
                <span class="text-[9px] font-black text-slate-500 uppercase tracking-widest">eLock Status</span>
                <i class="pi pi-lock text-[9px] text-slate-300"></i>
              </div>
              <div v-if="selectedAssetDetails" class="px-4 pt-3"><ElockAnim :closed="!!selectedAssetDetails.shackle_close" :sealed="!!selectedAssetDetails.seal" /></div>
              <div class="p-4 grid grid-cols-2 gap-2">
                <div class="bg-slate-50 p-2 rounded text-center">
                  <span class="text-[8px] font-bold text-slate-400 uppercase tracking-widest block mb-1">Battery</span>
                  <span class="text-[11px] font-black text-slate-700 flex items-center justify-center gap-1">
                    <i class="pi pi-bolt text-[10px] text-yellow-500"></i>
                    {{ selectedAssetDetails?.battery_level || 0 }}%
                  </span>
                </div>
                <div class="bg-slate-50 p-2 rounded text-center">
                  <span class="text-[8px] font-bold text-slate-400 uppercase tracking-widest block mb-1">Seal</span>
                  <span class="text-[11px] font-black flex items-center justify-center gap-1" :class="selectedAssetDetails?.seal ? 'text-emerald-500' : 'text-rose-500'">
                    <i class="pi text-[10px]" :class="selectedAssetDetails?.seal ? 'pi-shield' : 'pi-exclamation-triangle'"></i>
                    {{ selectedAssetDetails?.seal ? 'Sealed' : 'Unsealed' }}
                  </span>
                </div>
                <div class="bg-slate-50 p-2 rounded text-center">
                  <span class="text-[8px] font-bold text-slate-400 uppercase tracking-widest block mb-1">Shackle</span>
                  <span class="text-[11px] font-black flex items-center justify-center gap-1" :class="selectedAssetDetails?.shackle_close ? 'text-emerald-500' : 'text-rose-500'">
                    <i class="pi text-[10px]" :class="selectedAssetDetails?.shackle_close ? 'pi-lock' : 'pi-lock-open'"></i>
                    {{ selectedAssetDetails?.shackle_close ? 'Closed' : 'Open' }}
                  </span>
                </div>
                <div class="bg-slate-50 p-2 rounded text-center">
                  <span class="text-[8px] font-bold text-rose-400 uppercase tracking-widest block mb-1">Alarm</span>
                  <span class="text-[10px] font-black flex items-center justify-center gap-1 text-rose-500" v-if="selectedAssetDetails?.alarm_type">
                    <i class="pi pi-bell text-[9px] animate-pulse"></i>
                    <span class="truncate block max-w-[80px]" :title="selectedAssetDetails?.alarm_type">
                      {{ selectedAssetDetails?.alarm_type }}
                    </span>
                  </span>
                  <span class="text-[11px] font-black flex items-center justify-center gap-1 text-slate-400" v-else>
                    <i class="pi pi-check-circle text-[10px]"></i>
                    None
                  </span>
                </div>
              </div>
            </section>
            
            <section class="bg-white rounded-xl border border-slate-100 shadow-sm overflow-hidden">
              <div class="px-3 py-2 bg-slate-50/80 border-b border-slate-100 flex justify-between items-center">
                <span class="text-[9px] font-black text-slate-500 uppercase tracking-widest">Event History</span>
                <i class="pi pi-history text-[9px] text-slate-300"></i>
              </div>
              <div class="p-2 space-y-2 max-h-[300px] overflow-y-auto custom-scrollbar" v-if="selectedAssetELockEvents && selectedAssetELockEvents.length > 0">
                <div v-for="event in selectedAssetELockEvents" :key="event.name" class="p-2 border border-slate-100 rounded-lg hover:border-blue-200 transition-colors">
                  <div class="flex justify-end items-start mb-1">
                    <span class="text-[8px] font-bold text-slate-400">{{ formatELockHistoryDate(event) }}</span>
                  </div>
                  <div class="flex flex-wrap gap-1 mt-1.5">
                    <span v-if="event.seal" class="text-[7px] px-1.5 py-0.5 bg-emerald-100 text-emerald-700 rounded font-black uppercase tracking-widest flex items-center gap-1 w-max"><i class="pi pi-shield text-[7px]"></i> Sealed</span>
                    <span v-if="event.unseal" class="text-[7px] px-1.5 py-0.5 bg-rose-100 text-rose-700 rounded font-black uppercase tracking-widest flex items-center gap-1 w-max"><i class="pi pi-exclamation-triangle text-[7px]"></i> Unsealed</span>
                    <span v-if="event.shackle_close" class="text-[7px] px-1.5 py-0.5 bg-emerald-100 text-emerald-700 rounded font-black uppercase tracking-widest flex items-center gap-1 w-max"><i class="pi pi-lock text-[7px]"></i> Shackle Closed</span>
                    <span v-if="event.shackle_open" class="text-[7px] px-1.5 py-0.5 bg-rose-100 text-rose-700 rounded font-black uppercase tracking-widest flex items-center gap-1 w-max"><i class="pi pi-lock-open text-[7px]"></i> Shackle Open</span>
                  </div>
                  <div v-if="event.event_name" class="mt-1.5 text-[9px] font-medium text-slate-500">
                    {{ event.event_name }}
                  </div>
                  <div v-if="event.event_time" class="mt-1 text-[9px] text-slate-500 flex items-center gap-1"><i class="pi pi-clock text-[8px]"></i>{{ event.event_time }}</div>
                  <a v-if="event.address || event.latitude" :href="`https://www.google.com/maps?q=${event.latitude},${event.longitude}`" target="_blank" class="mt-0.5 text-[9px] text-blue-600 hover:underline flex items-start gap-1"><i class="pi pi-map-marker text-[8px] mt-[2px]"></i><span>{{ event.address || '' }}<span v-if="event.latitude" class="text-slate-400"> ({{ Number(event.latitude).toFixed(5) }}, {{ Number(event.longitude).toFixed(5) }})</span></span></a>
                </div>
              </div>
              <div v-else class="text-center py-4 text-slate-400">
                <span class="text-[9px] font-bold uppercase tracking-widest">No history found</span>
              </div>
            </section>
          </template>

          <template v-else>
            <!-- STATUS: Odometer, Device battery, Engine hours, Motion notification -->
            <section class="bg-white rounded-xl border border-slate-100 shadow-sm overflow-hidden">
              <div class="px-3 py-2 bg-slate-50/80 border-b border-slate-100 flex justify-between items-center">
                <span class="text-[9px] font-black text-slate-500 uppercase tracking-widest">Status</span>
                <i class="pi pi-gauge text-[9px] text-slate-300"></i>
              </div>
              <div class="p-4 space-y-3.5">
                 <!-- Odometer & Device Battery -->
                 <div class="grid grid-cols-2 gap-3">
                    <div class="bg-slate-50/70 p-2.5 rounded-xl border border-slate-100">
                       <span class="text-[8px] font-bold text-slate-400 uppercase tracking-wider block mb-1 flex items-center gap-1">
                          <i class="pi pi-compass text-[9px] text-slate-400"></i> Odometer
                       </span>
                       <p class="text-[13px] font-black text-slate-800 tracking-tight leading-tight">
                          {{ selectedAssetDetails?.status?.odometer_formatted || (selectedAssetDetails?.odometer ? `${Number(selectedAssetDetails.odometer).toLocaleString()} km` : '') || (selectedAsset?.details?.odometer ? `${Number(selectedAsset.details.odometer).toLocaleString()} km` : '—') }}
                       </p>
                    </div>
                    <div class="bg-slate-50/70 p-2.5 rounded-xl border border-slate-100">
                       <span class="text-[8px] font-bold text-slate-400 uppercase tracking-wider block mb-1 flex items-center gap-1">
                          <i class="pi pi-bolt text-[9px] text-emerald-500"></i> Device battery
                       </span>
                       <div class="flex items-center gap-2 mt-0.5">
                          <!-- Visual Battery Meter -->
                          <div class="w-7 h-3.5 border border-slate-400 rounded-[3px] p-[1.5px] flex items-center relative">
                             <div class="h-full bg-emerald-500 rounded-[1px] transition-all" :style="{ width: `${selectedAssetDetails?.status?.device_battery ?? selectedAssetDetails?.device_battery ?? selectedAsset?.details?.device_battery ?? 0}%` }"></div>
                             <div class="absolute -right-[3px] top-1/2 -translate-y-1/2 w-[2px] h-[5px] bg-slate-400 rounded-r-[1px]"></div>
                          </div>
                          <span class="text-[13px] font-black text-slate-800 tracking-tight">
                             {{ (selectedAssetDetails?.status?.device_battery ?? selectedAssetDetails?.device_battery ?? selectedAsset?.details?.device_battery) !== undefined ? `${selectedAssetDetails?.status?.device_battery ?? selectedAssetDetails?.device_battery ?? selectedAsset?.details?.device_battery}%` : '—' }}
                          </span>
                       </div>
                    </div>
                 </div>

                 <div class="pt-2 border-t border-slate-50 flex items-center justify-between">
                     <span class="text-[9px] font-bold text-slate-400 uppercase tracking-wider">Engine hours</span>
                     <span class="text-[11px] font-black text-slate-600">
                        {{ selectedAssetDetails?.status?.engine_hours || '— / —' }}
                     </span>
                  </div>
               </div>
            </section>
  
            <section class="bg-white rounded-xl border border-slate-100 shadow-sm overflow-hidden">
              <div class="px-3 py-2 bg-slate-50/80 border-b border-slate-100 flex justify-between items-center">
                <span class="text-[9px] font-black text-slate-500 uppercase tracking-widest">Coupling</span>
                <i class="pi pi-link text-[9px] text-slate-300"></i>
              </div>
              <div class="p-4 space-y-3">
                 <!-- Vehicle -->
                 <div>
                    <span class="text-[8px] font-bold text-slate-400 uppercase tracking-wider block mb-1">Vehicle</span>
                    <div v-if="selectedAssetDetails?.coupling?.coupled_vehicle || selectedAssetDetails?.assigned_vehicle || selectedAsset?.assigned_vehicle"
                         class="p-2.5 bg-indigo-50/70 border border-indigo-100 rounded-xl flex items-center justify-between">
                       <div class="flex items-center gap-2.5 min-w-0">
                          <div class="w-7 h-7 rounded-lg bg-indigo-600 text-white flex items-center justify-center shrink-0 shadow-sm">
                             <i class="pi pi-truck text-xs"></i>
                          </div>
                          <span class="text-[11px] font-black text-indigo-950 truncate">
                             {{ formatVehicleDisplay(selectedAssetDetails?.coupling?.coupled_vehicle || selectedAssetDetails?.assigned_vehicle || selectedAsset?.assigned_vehicle) }}
                          </span>
                       </div>
                       <button @click="handleExpandSpecs(selectedAssetDetails?.coupling?.coupled_vehicle_number || selectedAssetDetails?.assigned_vehicle || selectedAsset?.assigned_vehicle)"
                               class="text-[9px] font-bold text-indigo-600 hover:text-indigo-800 uppercase shrink-0 px-2 py-1 bg-white rounded border border-indigo-200">
                          View
                       </button>
                    </div>
                    <div v-else class="p-2 bg-slate-50 border border-slate-100 rounded-lg text-slate-400 text-[10px] font-bold uppercase tracking-wider">
                       Not coupled with vehicle
                    </div>
                 </div>

                 <!-- Coupled Timestamp -->
                 <div class="flex justify-between items-center pt-2 border-t border-slate-50">
                    <span class="text-[10px] font-bold text-slate-600">Coupled</span>
                    <span class="text-[10px] font-black text-slate-800">
                       {{ formatCoupledTime(selectedAssetDetails?.coupling?.coupling_time || selectedAsset?.details?.coupling_time) }}
                    </span>
                 </div>

                 <!-- Automatic coupling detection -->
                 <div class="flex justify-between items-center pt-2 border-t border-slate-50">
                    <span class="text-[10px] font-bold text-slate-600">Automatic coupling detection</span>
                    <span class="inline-flex items-center gap-1.5 text-[10px] font-black text-emerald-600 bg-emerald-50 px-2 py-0.5 rounded border border-emerald-100">
                       <span class="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse"></span>
                       {{ selectedAssetDetails?.coupling?.auto_coupling_detection || 'Enabled' }}
                    </span>
                 </div>

                 <!-- Driver Assignment -->
                 <div class="flex justify-between items-center pt-2 border-t border-slate-50">
                    <span class="text-[10px] font-bold text-slate-600">Driver Assignment</span>
                    <span class="text-[10px] font-black text-slate-800 uppercase">
                       {{ selectedAssetDetails?.coupling?.driver_name || selectedAsset?.details?.drivername || 'Unassigned' }}
                    </span>
                 </div>
              </div>
            </section>
          </template>
        </div>

        <div v-if="activeAssetTab === 'notifications'" class="p-4 space-y-3 animation-slide-up">
           <div v-if="!selectedAssetNotifications?.length" class="text-center p-4 text-slate-400 text-[11px] font-bold uppercase tracking-widest">
              No recent alerts for this asset
           </div>
           <div v-else class="space-y-2">
              <div v-for="notif in selectedAssetNotifications" :key="notif.timestamp" class="p-3 bg-white border border-slate-100 rounded-xl shadow-sm flex items-start gap-3">
                 <div class="w-8 h-8 rounded-full bg-blue-50 flex items-center justify-center shrink-0 border border-blue-100">
                    <i class="pi pi-info-circle text-blue-500 text-xs"></i>
                 </div>
                 <div class="flex-1 min-w-0">
                    <div class="flex justify-between items-start mb-1">
                       <span class="text-[10px] font-black text-slate-800 uppercase tracking-tight">{{ notif.type || 'Alert' }}</span>
                       <span class="text-[8px] font-bold text-slate-400">{{ formatDate(notif.timestamp) }}</span>
                    </div>
                    <p class="text-[11px] font-bold text-slate-600 leading-snug">{{ notif.message }}</p>
                    <p v-if="notif.location" class="text-[9px] font-bold text-slate-400 truncate mt-1">
                       <i class="pi pi-map-marker text-[8px] mr-0.5"></i> {{ notif.location }}
                    </p>
                 </div>
              </div>
           </div>
        </div>
      </div>
    </div>
  </div>
  </transition>



  <!-- VEHICLE DETAILS PANEL -->
  <transition name="card-pop">
  <div v-if="showFullDetails && selectedVehicle" class="absolute inset-x-3 bottom-3 top-auto h-[72dvh] sm:top-4 sm:right-4 sm:left-auto sm:bottom-4 sm:h-auto w-auto sm:w-[380px] z-[60] flex flex-col pointer-events-none">
    <div class="h-full bg-white border border-slate-200 rounded-2xl flex flex-col overflow-hidden shadow-2xl pointer-events-auto">
      
      <div class="p-4 bg-[#0f172a] text-white shrink-0">
        <div class="flex justify-between items-start mb-4">
          <div class="flex items-center gap-3">
            <div class="w-10 h-10 bg-slate-800 rounded-xl flex items-center justify-center border border-slate-700">
              <i class="pi pi-truck text-lg text-slate-300"></i>
            </div>
            <div>
              <h2 class="text-[15px] font-black tracking-tight leading-none uppercase">{{ selectedVehicle.vehicle_id }}</h2>
              <div class="flex items-center gap-2 mt-2">
                <span class="w-2 h-2 rounded-full animate-pulse" :style="{background: getStatusColor(selectedVehicle)}"></span>
                <span class="text-[10px] font-bold uppercase tracking-widest text-slate-400">
                  {{ getVehicleDetailedStatus(selectedVehicle) }}
                </span>
              </div>
            </div>
          </div>
          <button @click="closeVehicleDetails" class="text-slate-400 hover:text-white transition-colors">
            <i class="pi pi-times text-sm"></i>
          </button>
        </div>

        <div class="flex bg-slate-800/50 p-1 rounded-xl border border-slate-700/50">
          <button v-for="tab in ['vehicle', 'position', 'driver', 'elock', 'orders', 'notifications', 'camera'].filter(t => t !== 'elock' || (selectedVehicle.source || '').toUpperCase() !== 'WEBFLEET').filter(t => t !== 'camera' || (selectedVehicle.source || '').toUpperCase() !== 'WEBFLEET')" 
                  :key="tab" @click="activeDetailTab = tab"
                  class="flex-1 py-2.5 rounded-lg flex flex-col items-center justify-center transition-all group relative"
                  :class="activeDetailTab === tab ? 'bg-blue-600 text-white shadow-lg' : 'text-slate-400 hover:text-slate-200'">
            <span class="absolute -top-10 bg-slate-900 text-[8px] px-2 py-1 rounded opacity-0 group-hover:opacity-100 transition-opacity uppercase font-bold tracking-widest">
              {{ tab }}
            </span>
            <i :class="[
              tab === 'vehicle' ? 'pi pi-truck' : 
              tab === 'position' ? 'pi pi-map-marker' : 
              tab === 'driver' ? 'pi pi-user' : 
              tab === 'elock' ? 'pi pi-lock' : 
              tab === 'orders' ? 'pi pi-briefcase' : 
              tab === 'camera' ? 'pi pi-video' : 'pi pi-bell'
            ]" class="text-xs"></i>
          </button>
        </div>
      </div>

      <div class="flex-1 overflow-y-auto custom-scrollbar bg-[#f8fafc]">
        
        <!-- VEHICLE TAB: unchanged -->
        <div v-if="activeDetailTab === 'vehicle'" class="p-4 space-y-3 animation-slide-up">
          <section class="bg-white rounded-xl border border-slate-100 shadow-sm overflow-hidden">
            <div class="px-3 py-2 bg-slate-50/80 border-b border-slate-100 flex justify-between items-center">
              <span class="text-[9px] font-black text-slate-500 uppercase tracking-widest">Telemetry Info</span>
              <i class="pi pi-bolt text-[9px] text-slate-300"></i>
            </div>
            <div class="p-4 grid grid-cols-2 gap-0 border-b border-slate-50">
              <div class="flex items-center gap-3 pr-4 border-r border-slate-100">
                <i class="pi pi-bolt text-slate-300"></i>
                <div>
                  <span class="text-[8px] font-bold text-slate-400 uppercase block">Ignition</span>
                  <p class="text-[12px] font-black uppercase" :class="(liveTelemetry?.ignition === '1' || liveTelemetry?.ignition === 1 || (camGpsStatus?.cam_ignition ? camGpsStatus.cam_ignition === '1' : (selectedVehicle.ignition === 1 || selectedVehicle.ignition === '1' || selectedVehicle.ignition === true || getVehicleDetailedStatus(selectedVehicle) === 'moving'))) ? 'text-emerald-500' : 'text-rose-500'">
                    {{ (liveTelemetry?.ignition === '1' || liveTelemetry?.ignition === 1 || (camGpsStatus?.cam_ignition ? camGpsStatus.cam_ignition === '1' : (selectedVehicle.ignition === 1 || selectedVehicle.ignition === '1' || selectedVehicle.ignition === true || getVehicleDetailedStatus(selectedVehicle) === 'moving'))) ? 'ON' : 'OFF' }}
                  </p>
                </div>
              </div>
              <div class="flex items-center gap-3 pl-6">
                <i class="pi pi-box text-slate-300"></i>
                <div>
                  <span class="text-[8px] font-bold text-slate-400 uppercase block">Odometer</span>
                  <p v-if="isVamosysVehicle(selectedVehicle) && (selectedVehicle?.odometer === null || selectedVehicle?.odometer === undefined)" class="text-[12px] font-black text-slate-400">—</p>
                  <p v-else class="text-[12px] font-black text-slate-800">
                    {{ (selectedVehicleMasterDetails?.vehicle_master?.current_odometer || selectedVehicleMasterDetails?.current_odometer || selectedVehicleMasterDetails?.odometer || selectedVehicle?.odometer || 0).toLocaleString() }} <small class="text-[8px] opacity-50">KM</small>
                  </p>
                </div>
              </div>
            </div>
            <div class="p-4 grid grid-cols-2 gap-0 border-t border-slate-50">
              <div class="flex items-center gap-3 pr-4 border-r border-slate-100">
                <i class="pi pi-clock text-slate-300 text-lg"></i>
                <div>
                  <span class="text-[8px] font-bold text-slate-400 uppercase block">Engine Hours</span>
                  <p class="text-[12px] font-black text-slate-800">
                    <span v-if="selectedVehicle.engine_hours !== undefined && selectedVehicle.engine_hours !== null">
                      {{ selectedVehicle.engine_hours }} <small class="text-[8px] opacity-50">HR</small>
                    </span>
                    <span v-else class="text-slate-400">—</span>
                  </p>
                </div>
              </div>
              <div class="flex items-center gap-3 pl-6">
                <i class="pi pi-sun text-slate-300 text-lg"></i>
                <div>
                  <span class="text-[8px] font-bold text-slate-400 uppercase block">Coolant Temp</span>
                  <p class="text-[12px] font-black text-slate-800">
                    <span v-if="selectedVehicle.coolant_temp !== undefined && selectedVehicle.coolant_temp !== null">
                      {{ selectedVehicle.coolant_temp }} <small class="text-[8px] opacity-50">°C</small>
                    </span>
                    <span v-else class="text-slate-400">—</span>
                  </p>
                </div>
              </div>
            </div>
            
            <!-- Fuel Telemetry Data -->
            <template v-if="parseFloat(liveTelemetry?.reefer_fuel_level_liters || selectedVehicle?.reefer_fuel_level_liters || liveTelemetry?.reefer_fuel_level_percent || selectedVehicle?.reefer_fuel_level_percent || selectedVehicle?.secondary_fuel_level || liveTelemetry?.reefer_fuel_temp || selectedVehicle?.reefer_fuel_temp || 0) > 0">
              <!-- Dual Tank / AC Fuel Tank Layout -->
              <div class="p-4 grid grid-cols-2 gap-0 border-t border-slate-50">
                <!-- FUEL LEVEL TANK 1 -->
                <div class="flex items-center gap-3 pr-4 border-r border-slate-100">
                  <i class="pi pi-filter text-slate-300 text-lg"></i>
                  <div>
                    <span class="text-[8px] font-bold text-slate-400 uppercase block">FUEL LEVEL TANK</span>
                    <p class="text-[12px] font-black text-slate-800 flex items-baseline gap-1">
                      <template v-if="(liveTelemetry?.fuel_level_percent !== undefined && liveTelemetry?.fuel_level_percent !== null) || (liveTelemetry?.fuel_level_liters !== undefined && liveTelemetry?.fuel_level_liters !== null) || (selectedVehicle?.fuel_level !== undefined && selectedVehicle?.fuel_level !== null) || (selectedVehicle?.fuel_level_liters !== undefined && selectedVehicle?.fuel_level_liters !== null)">
                        <span v-if="liveTelemetry?.fuel_level_percent !== undefined && liveTelemetry?.fuel_level_percent !== null">
                          {{ liveTelemetry.fuel_level_percent }} <small class="text-[9px] opacity-60 font-bold">%</small>
                        </span>
                        <span v-else-if="selectedVehicle?.fuel_level !== undefined && selectedVehicle?.fuel_level !== null">
                          {{ selectedVehicle.fuel_level }} <small class="text-[9px] opacity-60 font-bold">%</small>
                        </span>
                        <span v-if="liveTelemetry?.fuel_level_liters !== undefined && liveTelemetry?.fuel_level_liters !== null" class="text-[11px] font-semibold text-slate-500 ml-1">
                          ({{ liveTelemetry.fuel_level_liters }} l)
                        </span>
                        <span v-else-if="selectedVehicle?.fuel_level_liters !== undefined && selectedVehicle?.fuel_level_liters !== null" class="text-[11px] font-semibold text-slate-500 ml-1">
                          ({{ selectedVehicle.fuel_level_liters }} l)
                        </span>
                      </template>
                      <span v-else class="text-slate-400">—</span>
                    </p>
                    <p v-if="selectedVehicle?.is_full_tank === 1 || selectedVehicle?.is_full_tank === true" class="text-[8px] font-bold text-blue-500 uppercase mt-0.5">FULL TANK</p>
                  </div>
                </div>
                <!-- AC FUEL LEVEL TANK -->
                <div class="flex items-center gap-3 pl-6">
                  <i class="pi pi-filter text-slate-300 text-lg"></i>
                  <div>
                    <span class="text-[8px] font-bold text-slate-400 uppercase block">AC FUEL LEVEL</span>
                    <p class="text-[12px] font-black text-slate-800 flex items-baseline gap-1">
                      <span v-if="(liveTelemetry?.reefer_fuel_level_percent ?? selectedVehicle?.reefer_fuel_level_percent ?? selectedVehicle?.secondary_fuel_level) !== null && (liveTelemetry?.reefer_fuel_level_percent ?? selectedVehicle?.reefer_fuel_level_percent ?? selectedVehicle?.secondary_fuel_level) !== undefined">
                        {{ liveTelemetry?.reefer_fuel_level_percent ?? selectedVehicle?.reefer_fuel_level_percent ?? selectedVehicle?.secondary_fuel_level }} <small class="text-[9px] opacity-60 font-bold">%</small>
                      </span>
                      <span v-if="(liveTelemetry?.reefer_fuel_level_liters ?? selectedVehicle?.reefer_fuel_level_liters) !== null && (liveTelemetry?.reefer_fuel_level_liters ?? selectedVehicle?.reefer_fuel_level_liters) !== undefined" class="text-[11px] font-semibold text-slate-500 ml-1">
                        ({{ liveTelemetry?.reefer_fuel_level_liters ?? selectedVehicle?.reefer_fuel_level_liters }} l)
                      </span>
                    </p>
                  </div>
                </div>
              </div>

              <!-- Row 2: Fuel Temperatures for Dual Tank -->
              <div class="p-4 grid grid-cols-2 gap-0 border-t border-slate-50">
                <!-- FUEL TEMPERATURE -->
                <div class="flex items-center gap-3 pr-4 border-r border-slate-100">
                  <i class="pi pi-sun text-slate-300 text-lg"></i>
                  <div>
                    <span class="text-[8px] font-bold text-slate-400 uppercase block">FUEL TEMPERATURE</span>
                    <p class="text-[12px] font-black text-slate-800">
                      <span v-if="liveTelemetry?.fuel_temp !== undefined && liveTelemetry?.fuel_temp !== null">
                        {{ liveTelemetry.fuel_temp }} <small class="text-[8px] opacity-50">°C</small>
                      </span>
                      <span v-else-if="selectedVehicle?.fuel_temp !== undefined && selectedVehicle?.fuel_temp !== null">
                        {{ selectedVehicle.fuel_temp }} <small class="text-[8px] opacity-50">°C</small>
                      </span>
                      <span v-else class="text-slate-400">—</span>
                    </p>
                  </div>
                </div>
                <!-- AC FUEL TEMPERATURE -->
                <div class="flex items-center gap-3 pl-6">
                  <i class="pi pi-sun text-slate-300 text-lg"></i>
                  <div>
                    <span class="text-[8px] font-bold text-slate-400 uppercase block">AC FUEL TEMPERATURE</span>
                    <p class="text-[12px] font-black text-slate-800">
                      <span v-if="(liveTelemetry?.reefer_fuel_temp ?? selectedVehicle?.reefer_fuel_temp) !== null && (liveTelemetry?.reefer_fuel_temp ?? selectedVehicle?.reefer_fuel_temp) !== undefined">
                        {{ liveTelemetry?.reefer_fuel_temp ?? selectedVehicle?.reefer_fuel_temp }} <small class="text-[8px] opacity-50">°C</small>
                      </span>
                      <span v-else class="text-slate-400">—</span>
                    </p>
                  </div>
                </div>
              </div>
            </template>
            <template v-else>
              <!-- Single Tank Layout -->
              <div class="p-4 grid grid-cols-2 gap-0 border-t border-slate-50">
                <div class="flex items-center gap-3 pr-4 border-r border-slate-100">
                  <i class="pi pi-filter text-slate-300 text-lg"></i>
                  <div>
                    <span class="text-[8px] font-bold text-slate-400 uppercase block">Fuel Level</span>
                    <p class="text-[12px] font-black text-slate-800 flex items-baseline gap-1">
                      <template v-if="(liveTelemetry?.fuel_level_percent !== undefined && liveTelemetry?.fuel_level_percent !== null) || (liveTelemetry?.fuel_level_liters !== undefined && liveTelemetry?.fuel_level_liters !== null) || (selectedVehicle?.fuel_level !== undefined && selectedVehicle?.fuel_level !== null) || (selectedVehicle?.fuel_level_liters !== undefined && selectedVehicle?.fuel_level_liters !== null)">
                        <span v-if="liveTelemetry?.fuel_level_percent !== undefined && liveTelemetry?.fuel_level_percent !== null">
                          {{ liveTelemetry.fuel_level_percent }} <small class="text-[9px] opacity-60 font-bold">%</small>
                        </span>
                        <span v-else-if="selectedVehicle?.fuel_level !== undefined && selectedVehicle?.fuel_level !== null">
                          {{ selectedVehicle.fuel_level }} <small class="text-[9px] opacity-60 font-bold">%</small>
                        </span>
                        <span v-if="liveTelemetry?.fuel_level_liters !== undefined && liveTelemetry?.fuel_level_liters !== null" class="text-[11px] font-semibold text-slate-500 ml-1">
                          ({{ liveTelemetry.fuel_level_liters }} l)
                        </span>
                        <span v-else-if="selectedVehicle?.fuel_level_liters !== undefined && selectedVehicle?.fuel_level_liters !== null" class="text-[11px] font-semibold text-slate-500 ml-1">
                          ({{ selectedVehicle.fuel_level_liters }} l)
                        </span>
                      </template>
                      <span v-else class="text-slate-400">—</span>
                    </p>
                    <p v-if="selectedVehicle?.is_full_tank === 1 || selectedVehicle?.is_full_tank === true" class="text-[8px] font-bold text-blue-500 uppercase mt-0.5">FULL TANK</p>
                  </div>
                </div>
                <div class="flex items-center gap-3 pl-6">
                  <i class="pi pi-sun text-slate-300 text-lg"></i>
                  <div>
                    <span class="text-[8px] font-bold text-slate-400 uppercase block">Fuel Temp</span>
                    <p class="text-[12px] font-black text-slate-800">
                      <span v-if="liveTelemetry?.fuel_temp !== undefined && liveTelemetry?.fuel_temp !== null">
                        {{ liveTelemetry.fuel_temp }} <small class="text-[8px] opacity-50">°C</small>
                      </span>
                      <span v-else-if="selectedVehicle?.fuel_temp !== undefined && selectedVehicle?.fuel_temp !== null">
                        {{ selectedVehicle.fuel_temp }} <small class="text-[8px] opacity-50">°C</small>
                      </span>
                      <span v-else class="text-slate-400">—</span>
                    </p>
                  </div>
                </div>
              </div>
            </template>

            <!-- Container Temperature & Speed -->
            <div class="p-4 grid grid-cols-2 gap-0 border-t border-slate-50">
              <div class="flex items-center gap-3 pr-4 border-r border-slate-100">
                <i class="pi pi-cloud text-slate-300 text-lg" title="Air conditioning / container climate"></i>
                <div>
                  <span class="text-[8px] font-bold text-slate-400 uppercase block">Container Temperature</span>
                  <p class="text-[12px] font-black text-slate-800">
                    <span v-if="liveTelemetry?.dallas_temperature_c !== undefined && liveTelemetry?.dallas_temperature_c !== null">
                      {{ liveTelemetry.dallas_temperature_c }} <small class="text-[8px] opacity-50">°C</small>
                    </span>
                    <span v-else-if="selectedVehicle?.dallas_temperature_c !== undefined && selectedVehicle?.dallas_temperature_c !== null">
                      {{ selectedVehicle.dallas_temperature_c }} <small class="text-[8px] opacity-50">°C</small>
                    </span>
                    <span v-else class="text-slate-400">—</span>
                  </p>
                </div>
              </div>
              <div class="flex items-center gap-3 pl-6" v-if="liveTelemetry || camGpsStatus || selectedVehicle?.speed !== undefined">
                <i class="pi pi-forward text-slate-300 text-lg"></i>
                <div>
                  <span class="text-[8px] font-bold text-slate-400 uppercase block">Speed</span>
                  <p class="text-[12px] font-black text-slate-800">
                    {{ liveTelemetry?.speed !== undefined ? liveTelemetry.speed : (camGpsStatus?.speed !== undefined ? camGpsStatus.speed : (selectedVehicle?.speed || 0)) }} <small class="text-[8px] opacity-50">KM/H</small>
                  </p>
                </div>
              </div>
              <div class="flex items-center gap-3 pl-6" v-else>
              </div>
            </div>
            
            <!-- TPMS Data -->
            <div v-if="liveTelemetry?.tpms && liveTelemetry.tpms.length > 0 && liveTelemetry.tpms[0].pressure_psi !== undefined && liveTelemetry.tpms[0].temperature_c !== undefined && liveTelemetry.tpms[0].sensor_id !== undefined" class="border-t border-slate-50">
              <div class="px-4 py-2 bg-slate-50/50 flex justify-between items-center">
                <span class="text-[8px] font-bold text-slate-400 uppercase block">Tyre Pressure (TPMS)</span>
                <i class="pi pi-circle text-[9px] text-slate-300"></i>
              </div>
              <div class="p-3 grid grid-cols-2 gap-2">
                <div v-for="sensor in liveTelemetry.tpms" :key="sensor.sensor_id" 
                  class="p-2 rounded-lg border transition-all"
                  :class="Number(sensor.pressure_psi) < 100 ? 'bg-amber-50/80 border-amber-300 shadow-sm' : 'bg-slate-50 border-slate-100'"
                >
                  <div class="flex justify-between items-center mb-1">
                    <span class="text-[8px] font-bold uppercase" :class="Number(sensor.pressure_psi) < 100 ? 'text-amber-700' : 'text-slate-500'">{{ sensor.sensor_id }}</span>
                    <i class="pi text-[9px]" :class="Number(sensor.pressure_psi) < 100 ? 'pi-exclamation-triangle text-amber-500 font-bold' : 'pi-compass text-blue-400'"></i>
                  </div>
                  <div class="flex justify-between mt-1">
                    <span class="text-[11px] font-black" :class="Number(sensor.pressure_psi) < 100 ? 'text-amber-800' : 'text-slate-700'">
                      {{ sensor.pressure_psi ?? '—' }} <small class="text-[7px] opacity-60">PSI</small>
                    </span>
                    <span class="text-[11px] font-black text-slate-700">{{ sensor.temperature_c ?? '—' }} <small class="text-[7px] opacity-50">°C</small></span>
                  </div>
                  <div v-if="sensor.signal_lost" class="text-[8px] font-bold text-slate-400 mt-0.5">
                    {{ sensor.last_seen ? 'Last seen ' + String(sensor.last_seen).slice(11, 16) : 'Sensor not seen yet' }}
                  </div>
                </div>
              </div>
            </div>
            
            <!-- Vehicle Immobilization Button -->
            <div class="p-4 border-t border-slate-50 bg-slate-50/30">
              <button @click="handleImmobilizeClick" class="w-full py-2.5 bg-rose-500 hover:bg-rose-600 active:bg-rose-700 text-white rounded-xl shadow-sm transition-all flex items-center justify-center gap-2 group">
                <i class="pi pi-power-off text-xs group-hover:scale-110 transition-transform"></i>
                <span class="text-[10px] font-black uppercase tracking-widest">Immobilize Vehicle</span>
              </button>
            </div>
          </section>

          <!-- Coupled Asset / Trailer Section -->
          <section v-if="(selectedVehicleMasterDetails?.assigned_trailer || selectedVehicle?.assigned_trailer) && isVehicleCoupled(selectedVehicle)" class="bg-white rounded-xl border border-indigo-100 shadow-sm overflow-hidden">
            <div class="px-3 py-2 bg-indigo-50/80 border-b border-indigo-100 flex justify-between items-center">
              <span class="text-[9px] font-black text-indigo-600 uppercase tracking-widest">Coupled Asset / Trailer</span>
              <i class="pi pi-link text-[9px] text-indigo-400"></i>
            </div>
            <div class="p-4 flex items-center justify-between">
              <div class="flex gap-4 items-center">
                <div class="w-10 h-10 rounded-xl bg-indigo-50 border border-indigo-100 flex items-center justify-center shrink-0">
                  <i class="pi pi-box text-indigo-600 text-sm"></i>
                </div>
                <div>
                  <span class="text-[8px] font-bold text-indigo-400 uppercase block mb-1">Attached Trailer</span>
                  <p class="text-[13px] font-black text-slate-800 leading-none">
                    {{ selectedVehicleMasterDetails?.assigned_trailer || selectedVehicle?.assigned_trailer }}
                  </p>
                </div>
              </div>
            </div>
          </section>

          <section v-if="isDriverAssigned" class="bg-white rounded-xl border border-slate-100 shadow-sm overflow-hidden">
            <div class="px-3 py-2 bg-slate-50/80 border-b border-slate-100 flex justify-between items-center">
              <span class="text-[9px] font-black text-slate-500 uppercase tracking-widest">Driver Details</span>
              <i class="pi pi-user text-[9px] text-slate-300"></i>
            </div>
            <div class="p-4 flex items-center justify-between">
              <div class="flex gap-4">
                <div class="w-12 h-12 rounded-full bg-slate-50 border-2 border-white shadow-sm flex items-center justify-center overflow-hidden shrink-0">
                  <i class="pi pi-user text-slate-300 text-xl"></i>
                </div>
                <div>
                  <span class="text-[8px] font-bold text-slate-400 uppercase block mb-1">Assigned Name</span>
                  <p class="text-[13px] font-black text-slate-800 leading-none">
                    {{ currentDriverInfo?.driver_name || 'Unassigned' }}
                  </p>
                  <p class="text-[10px] font-bold text-blue-600 mt-1 uppercase tracking-tighter">
                    ID: {{ currentDriverInfo?.driver_id || 'N/A' }}
                  </p>
                </div>
              </div>
              <div class="text-right">
                <span class="text-[8px] font-bold text-slate-400 uppercase block mb-1">Contact Cell</span>
                <p class="text-[11px] font-black text-slate-800 mb-2">
                  {{ currentDriverInfo?.phone || 'N/A' }}
                </p>
                <button @click="activeDetailTab = 'driver'" class="px-3 py-1.5 bg-blue-600 text-white text-[9px] font-black rounded-lg uppercase shadow-sm active:scale-95 transition-all">Details</button>
              </div>
            </div>
          </section>

          <section class="bg-white rounded-xl border border-slate-100 shadow-sm overflow-hidden">
            <div class="px-3 py-2 bg-slate-50/80 border-b border-slate-100 flex justify-between items-center">
              <span class="text-[9px] font-black text-slate-500 uppercase tracking-widest">Position</span>
              <i class="pi pi-map-marker text-[9px] text-slate-300"></i>
            </div>
            <div class="p-4 flex gap-4">
              <div class="w-10 h-10 rounded-xl bg-blue-50 flex items-center justify-center shrink-0 border border-blue-100">
                <i class="pi pi-map-marker text-blue-600 text-sm"></i>
              </div>
              <div class="min-w-0">
                <span class="text-[8px] font-bold text-slate-400 uppercase block mb-1">Current Location</span>
                <p class="text-[12px] font-black text-slate-700 leading-tight">
                  {{ currentVehicleLocationDisplay || 'Updating...' }}
                </p>
                <p v-if="liveTelemetry?.lat || (camGpsStatus?.latitude || selectedVehicle.latitude) && (camGpsStatus?.latitude !== 0 || selectedVehicle.latitude !== 0)" class="text-[9px] text-slate-400 mt-1">
                  <template v-if="liveTelemetry?.lat && liveTelemetry?.lng">
                    {{ liveTelemetry.lat }}°, {{ liveTelemetry.lng }}°
                  </template>
                  <template v-else>
                    {{ parseFloat(camGpsStatus?.latitude || selectedVehicle.latitude).toFixed(6) }}°, {{ parseFloat(camGpsStatus?.longitude || selectedVehicle.longitude).toFixed(6) }}°
                  </template>
                </p>
              </div>
            </div>
          </section>
        </div>

        <!-- *** POSITION TAB: Webfleet + GPS sub-tabs *** -->
        <div v-if="activeDetailTab === 'position'" class="p-4 space-y-4 animation-slide-up">
          
          <!-- Current location card -->
          <div class="bg-white p-4 rounded-xl border border-slate-100 shadow-sm">
            <h4 class="text-[8px] font-black text-slate-400 uppercase mb-2 tracking-widest">Current Location</h4>
            <p class="text-[12px] font-bold text-slate-700 flex items-start gap-2 leading-relaxed">
              <i class="pi pi-map-marker text-blue-600 mt-1"></i>
              {{ currentVehicleLocationDisplay || 'Awaiting GPS data...' }}
            </p>
            <div v-if="(liveTelemetry?.lat || camGpsStatus?.latitude || selectedVehicle.latitude) && (liveTelemetry?.lat !== 0 && camGpsStatus?.latitude !== 0 && selectedVehicle.latitude !== 0)" class="mt-2 flex items-center gap-4 text-[9px] text-slate-500">
              <span><strong>Lat:</strong> {{ parseFloat(liveTelemetry?.lat || camGpsStatus?.latitude || selectedVehicle.latitude).toFixed(6) }}°</span>
              <span><strong>Lng:</strong> {{ parseFloat(liveTelemetry?.lng || camGpsStatus?.longitude || selectedVehicle.longitude).toFixed(6) }}°</span>
              <span v-if="liveTelemetry?.speed || camGpsStatus?.speed || selectedVehicle.speed"><strong>Speed:</strong> {{ liveTelemetry?.speed || camGpsStatus?.speed || selectedVehicle.speed }} km/h</span>
            </div>
          </div>

          <!-- Sub-tab switcher: only shown if multiple sources are visible (GPS Device hidden for future use) -->
          <div v-if="showGpsDeviceHistory && (selectedVehicleTrips.length > 0 ? 1 : 0) + (selectedVehicleGpsTrips.length > 0 ? 1 : 0) + (hasAwsCapability ? 1 : 0) > 1"
               class="flex bg-slate-100 p-1 rounded-xl gap-1">
            <button 
              v-if="selectedVehicleTrips.length > 0 && isVehicleWebfleet(selectedVehicle)"
              @click="activePositionSubTab = 'webfleet'"
              :class="activePositionSubTab === 'webfleet' 
                ? 'bg-white text-blue-700 shadow-sm font-black' 
                : 'text-slate-500 hover:text-slate-700'"
              class="flex-1 py-2 rounded-lg text-[9px] font-bold uppercase tracking-wider flex items-center justify-center gap-1.5 transition-all">
              <i class="pi pi-globe text-[9px]"></i>
              Webfleet
              <span class="text-[8px] px-1.5 py-0.5 rounded-full font-black"
                    :class="activePositionSubTab === 'webfleet' ? 'bg-blue-100 text-blue-600' : 'bg-slate-200 text-slate-500'">
                {{ selectedVehicleTrips.length }}
              </span>
            </button>
            <button 
              v-if="showGpsDeviceHistory && selectedVehicleGpsTrips.length > 0"
              @click="activePositionSubTab = 'gps'"
              :class="activePositionSubTab === 'gps' 
                ? 'bg-white text-emerald-700 shadow-sm font-black' 
                : 'text-slate-500 hover:text-slate-700'"
              class="flex-1 py-2 rounded-lg text-[9px] font-bold uppercase tracking-wider flex items-center justify-center gap-1.5 transition-all">
              <i class="pi pi-wifi text-[9px]"></i>
              GPS Device
              <span class="text-[8px] px-1.5 py-0.5 rounded-full font-black"
                    :class="activePositionSubTab === 'gps' ? 'bg-emerald-100 text-emerald-600' : 'bg-slate-200 text-slate-500'">
                {{ selectedVehicleGpsTrips.length }}
              </span>
            </button>
            <button 
              v-if="hasAwsCapability && !isVehicleWebfleet(selectedVehicle)"
              @click="() => {
                activePositionSubTab = 'aws';
                if (awsTrips.length === 0 && !isAwsTripsLoading) loadAwsTripHistoryFast(selectedVehicle.vehicle_id || selectedVehicle.name || selectedVehicle.vehicle_number);
              }"
              :class="activePositionSubTab === 'aws' 
                ? 'bg-white text-sky-700 shadow-sm font-black' 
                : 'text-slate-500 hover:text-slate-700'"
              class="flex-1 py-2 rounded-lg text-[9px] font-bold uppercase tracking-wider flex items-center justify-center gap-1.5 transition-all">
              <i class="pi pi-server text-[9px]"></i>
              AWS Telemetry
              <span class="text-[8px] px-1.5 py-0.5 rounded-full font-black"
                    :class="activePositionSubTab === 'aws' ? 'bg-sky-100 text-sky-600' : 'bg-slate-200 text-slate-500'">
                {{ awsTrips.length }}
              </span>
            </button>
          </div>

          <!-- TRACK HISTORY (US 4440): Webfleet trips for Webfleet vehicles, AWS/Vamosys trips for Hauloop vehicles -->
          <template v-if="(activePositionSubTab === 'webfleet' && isVehicleWebfleet(selectedVehicle)) || (activePositionSubTab === 'aws' && !isVehicleWebfleet(selectedVehicle))">
            <div class="flex flex-col gap-2 px-1">
              <div class="flex justify-between items-center">
                <h4 class="text-[8px] font-black text-slate-400 uppercase tracking-widest">
                  <i class="pi mr-1 text-[8px]" :class="activePositionSubTab === 'webfleet' ? 'pi-globe' : 'pi-server'"></i>Trip History
                </h4>
                <span class="text-[8px] font-bold text-blue-600 bg-blue-50 px-2 py-0.5 rounded-full">{{ historyTripCards.length }} Trips</span>
              </div>
              <DatePicker
                v-model="tripHistoryDate"
                dateFormat="yy-mm-dd"
                class="w-full text-[10px]"
                :maxDate="new Date()"
                placeholder="Select Date"
                showIcon
                fluid
              />
            </div>

            <div v-if="tripRouteNotice" class="flex items-start gap-2 px-3 py-2 rounded-lg bg-amber-50 border border-amber-200 text-[9px] font-bold text-amber-700">
              <i class="pi pi-info-circle text-[10px] mt-0.5 shrink-0"></i>
              <span>{{ tripRouteNotice }}</span>
            </div>

            <div v-if="isHistoryTripsLoading" class="text-center py-6 text-slate-400">
              <i class="pi pi-spin pi-spinner text-2xl mb-2 block opacity-40"></i>
              <span class="text-[10px] font-bold uppercase tracking-widest">Loading trips...</span>
            </div>
            <div v-else-if="!tripHistoryDate" class="text-center py-6 text-slate-400">
              <i class="pi pi-calendar text-2xl mb-2 block opacity-40"></i>
              <span class="text-[10px] font-bold uppercase tracking-widest">Select a date to view trip history</span>
            </div>
            <div v-else-if="!historyTripCards.length" class="text-center py-6 text-slate-400">
              <i class="pi pi-inbox text-2xl mb-2 block opacity-40"></i>
              <span class="text-[10px] font-bold uppercase tracking-widest">No trips recorded on this date</span>
            </div>
            <div v-else class="space-y-2">
              <div v-for="card in historyTripCards" :key="card.key"
                   @click="drawHistoryTripRoute(card)"
                   class="bg-white p-3 rounded-xl border transition-colors cursor-pointer"
                   :class="selectedHistoryTripKey === card.key ? 'border-blue-400 ring-1 ring-blue-200' : 'border-slate-100 hover:border-blue-200'">
                <!-- Start / end time + duration -->
                <div class="flex justify-between items-start gap-2">
                  <div class="min-w-0 text-[9px] leading-snug">
                    <p><span class="font-bold text-slate-400 uppercase text-[8px]">Start</span> <span class="font-black text-slate-800">{{ card.startText }}</span></p>
                    <p><span class="font-bold text-slate-400 uppercase text-[8px]">End</span> <span class="font-black text-slate-800">{{ card.endText }}</span></p>
                  </div>
                  <span class="shrink-0 text-[9px] font-bold text-slate-500 bg-slate-50 px-1.5 py-0.5 rounded">
                    <i class="pi pi-clock text-[7px] mr-0.5"></i>{{ card.duration }}
                  </span>
                </div>

                <!-- Source → Destination -->
                <!-- Full address wraps onto the next lines; icon and label stay on the first line (BUG 4568) -->
                <div class="mt-2 pt-2 border-t border-slate-50 space-y-1.5 text-[9px] leading-snug">
                  <div class="flex items-start gap-1.5 min-w-0">
                    <i class="pi pi-play-circle text-[10px] leading-[inherit] text-emerald-500 shrink-0"></i>
                    <span class="font-bold text-emerald-600 shrink-0">Source:</span>
                    <span class="min-w-0 break-words [overflow-wrap:anywhere]" :class="card.source ? 'font-medium text-slate-700' : 'italic text-slate-400'">{{ card.source || 'Not Available' }}</span>
                  </div>
                  <div class="flex items-start gap-1.5 min-w-0">
                    <i class="pi pi-stop-circle text-[10px] leading-[inherit] text-rose-400 shrink-0"></i>
                    <span class="font-bold text-rose-500 shrink-0">Destination:</span>
                    <span class="min-w-0 break-words [overflow-wrap:anywhere]" :class="card.destination ? 'font-medium text-slate-700' : 'italic text-slate-400'">{{ card.destination || 'Not Available' }}</span>
                  </div>
                </div>

                <!-- Metrics -->
                <div class="flex flex-wrap items-center justify-between gap-x-2 gap-y-1 mt-2 pt-2 border-t border-slate-50 text-[8px] font-bold uppercase whitespace-nowrap">
                  <span class="text-slate-500"><i class="pi pi-map text-[7px] text-blue-500 mr-0.5"></i>{{ card.distanceKm !== null ? `${card.distanceKm.toFixed(1)} km` : 'Dist N/A' }}</span>
                  <span class="text-blue-600"><i class="pi pi-send text-[7px] mr-0.5"></i>Avg {{ card.avgSpeed !== null ? `${card.avgSpeed.toFixed(0)} km/h` : 'N/A' }}</span>
                  <span class="text-rose-500"><i class="pi pi-bolt text-[7px] mr-0.5"></i>Max {{ card.maxSpeed !== null ? `${card.maxSpeed.toFixed(0)} km/h` : 'N/A' }}</span>
                  <span class="text-slate-500"><i class="pi pi-filter text-[7px] text-amber-500 mr-0.5"></i>Fuel {{ card.fuel !== null ? `${card.fuel.toFixed(2)} L` : 'N/A' }}</span>
                  <span v-if="card.temperature" class="text-slate-500"><i class="pi pi-sun text-[7px] text-red-400 mr-0.5"></i>Temp {{ card.temperature }}</span>
                </div>

                <!-- Per-trip track action -->
                <button type="button"
                        @click.stop="drawHistoryTripRoute(card)"
                        class="mt-2 w-full py-1.5 rounded-lg text-[8px] font-black uppercase tracking-widest flex items-center justify-center gap-1.5 transition-colors"
                        :class="selectedHistoryTripKey === card.key ? 'bg-blue-600 text-white' : 'bg-blue-50 text-blue-600 hover:bg-blue-100'">
                  <i class="pi text-[8px]" :class="selectedHistoryTripKey === card.key && isTripRouteLoading ? 'pi-spin pi-spinner' : 'pi-directions'"></i>
                  {{ selectedHistoryTripKey === card.key ? 'Showing on map' : 'Track on map' }}
                </button>
              </div>
            </div>
          </template>

          <!-- GPS DEVICE TRIPS: only shown when gps tab is active and not hidden (preserved for future use) -->
          <template v-if="showGpsDeviceHistory && activePositionSubTab === 'gps'">
            <div class="flex justify-between items-center px-1">
              <h4 class="text-[8px] font-black text-slate-400 uppercase tracking-widest">
                <i class="pi pi-wifi mr-1 text-[8px]"></i>GPS Device Ignition History
              </h4>
              <span class="text-[8px] font-bold text-emerald-600 bg-emerald-50 px-2 py-0.5 rounded-full">{{ selectedVehicleGpsTrips.length }} Trips</span>
            </div>
            <div v-if="!selectedVehicleGpsTrips.length" class="text-center py-6 text-slate-400">
              <i class="pi pi-inbox text-2xl mb-2 block opacity-40"></i>
              <span class="text-[10px] font-bold uppercase tracking-widest">No GPS trips recorded</span>
            </div>
            <div v-else class="space-y-2">
              <div v-for="trip in selectedVehicleGpsTrips" :key="trip.name" 
                   @click="drawTripRoute(trip)"
                   class="bg-white p-3 rounded-xl border border-slate-100 hover:border-emerald-200 transition-colors cursor-pointer">
                <div class="flex items-start gap-3">
                  <div class="flex flex-col items-center gap-0.5 mt-0.5 shrink-0">
                    <i class="pi pi-play-circle text-[10px] text-emerald-500"></i>
                    <div class="w-[1px] h-4 bg-slate-200 border-dashed border-l"></div>
                    <i class="pi pi-stop-circle text-[10px] text-rose-400"></i>
                  </div>
                  <div class="flex-1 min-w-0">
                    <!-- Trip ID + Status badge -->
                    <div class="flex justify-between items-center mb-1.5">
                      <span class="text-[9px] font-black text-slate-500 uppercase tracking-tight">{{ trip.name }}</span>
                      <span class="text-[7px] font-black px-1.5 py-0.5 rounded uppercase tracking-widest"
                            :class="trip.status === 'Completed' 
                              ? 'bg-emerald-50 text-emerald-600 border border-emerald-200' 
                              : 'bg-amber-50 text-amber-600 border border-amber-200'">
                        {{ trip.status }}
                      </span>
                    </div>
                    <!-- Times -->
                    <div class="flex justify-between text-[9px] mb-1">
                      <span class="font-black text-slate-800">{{ formatDate(trip.trip_start) }}</span>
                      <span class="font-bold text-slate-400">→ {{ formatDate(trip.trip_end) }}</span>
                    </div>
                    <!-- Duration if available -->
                    <div v-if="trip.trip_duration" class="text-[8px] font-bold text-slate-400 mb-1">
                      <i class="pi pi-clock text-[7px] mr-0.5"></i>{{ trip.trip_duration }}
                    </div>
                    <!-- Metrics row -->
                    <div class="flex items-center gap-3 mt-1.5 pt-1.5 border-t border-slate-50 flex-wrap">
                      <div class="flex items-center gap-1 text-[8px] font-bold text-slate-500">
                        <i class="pi pi-map text-[8px] text-emerald-500"></i>
                        <span>{{ (trip.distance_km || 0).toFixed(1) }} KM</span>
                      </div>
                      <div v-if="trip.avg_speed_kmh" class="flex items-center gap-1 text-[8px] font-bold text-blue-600">
                        <i class="pi pi-send text-[7px]"></i>
                        <span>Avg {{ (trip.avg_speed_kmh || 0).toFixed(1) }}</span>
                      </div>
                      <div v-if="trip.max_speed_kmh" class="flex items-center gap-1 text-[8px] font-bold text-rose-500">
                        <i class="pi pi-bolt text-[7px]"></i>
                        <span>Max {{ (trip.max_speed_kmh || 0).toFixed(1) }}</span>
                      </div>
                      <!-- total_points hidden as per request -->
                    </div>
                    <!-- Start / End location -->
                    <div class="mt-2 space-y-1.5">
                      <div v-if="trip.start_location" class="flex items-start gap-1.5 text-[8px] font-bold text-slate-400">
                        <i class="pi pi-play-circle text-[8px] text-emerald-500 mt-0.5 shrink-0"></i>
                        <span class="leading-tight">{{ trip.start_location }}</span>
                      </div>
                      <div v-if="trip.end_location" class="flex items-start gap-1.5 text-[8px] font-bold text-slate-400">
                        <i class="pi pi-stop-circle text-[8px] text-rose-400 mt-0.5 shrink-0"></i>
                        <span class="leading-tight">{{ trip.end_location }}</span>
                      </div>
                    </div>
                    <!-- IMEI hidden as per request -->
                  </div>
                </div>
              </div>
            </div>
          </template>

          <!-- No data at all: shown only when all sources are empty and not loading -->
          <div v-if="activePositionSubTab !== 'webfleet' && activePositionSubTab !== 'aws' && selectedVehicleTrips.length === 0 && selectedVehicleGpsTrips.length === 0 && !hasAwsCapability"
               class="text-center py-6 text-slate-400">
            <i class="pi pi-inbox text-2xl mb-2 block opacity-40"></i>
            <span class="text-[10px] font-bold uppercase tracking-widest">No trip history found</span>
          </div>

        </div>

        <!-- DRIVER TAB: unchanged -->
        <div v-if="activeDetailTab === 'driver'" class="p-6 space-y-4 animation-slide-up">
          <div class="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm text-center">
            <div class="w-20 h-20 bg-slate-50 rounded-full border-4 border-white shadow-inner flex items-center justify-center mx-auto mb-4">
              <i class="pi pi-user text-4xl text-slate-300"></i>
            </div>
            <h3 class="text-[16px] font-black text-slate-800 uppercase tracking-tight">{{ currentDriverInfo?.driver_name }}</h3>
            <p class="text-[11px] font-bold text-blue-600 uppercase tracking-widest mt-1">ID Ref: {{ currentDriverInfo?.driver_id }}</p>
          </div>
        </div>

        <!-- eLOCK TAB -->
        <div v-if="activeDetailTab === 'elock'" class="p-4 space-y-4 animation-slide-up">
          <div class="bg-white p-4 rounded-xl border border-slate-100 shadow-sm">
            <h4 class="text-[10px] font-black text-slate-800 uppercase tracking-widest mb-3">eLock Status</h4>
            <div v-if="selectedVehicleELockStatus" class="space-y-3">
              <!-- [mock build — live device] animated lock -->
              <ElockAnim :closed="!!selectedVehicleELockStatus.shackle_close" :sealed="!!selectedVehicleELockStatus.seal" />
              <!-- Device ID hidden -->
              <div class="grid grid-cols-2 gap-2">
                <div class="bg-slate-50 p-2 rounded text-center">
                  <span class="text-[8px] font-bold text-slate-400 uppercase tracking-widest block mb-1">Battery</span>
                  <span class="text-[11px] font-black text-slate-700 flex items-center justify-center gap-1">
                    <i class="pi pi-bolt text-[10px] text-yellow-500"></i>
                    {{ selectedVehicleELockStatus.battery_level || 0 }}%
                  </span>
                </div>
                <div class="bg-slate-50 p-2 rounded text-center">
                  <span class="text-[8px] font-bold text-slate-400 uppercase tracking-widest block mb-1">Seal</span>
                  <span class="text-[11px] font-black flex items-center justify-center gap-1" :class="selectedVehicleELockStatus.seal ? 'text-emerald-500' : 'text-rose-500'">
                    <i class="pi text-[10px]" :class="selectedVehicleELockStatus.seal ? 'pi-shield' : 'pi-exclamation-triangle'"></i>
                    {{ selectedVehicleELockStatus.seal ? 'Sealed' : 'Unsealed' }}
                  </span>
                </div>
                <div class="bg-slate-50 p-2 rounded text-center">
                  <span class="text-[8px] font-bold text-slate-400 uppercase tracking-widest block mb-1">Shackle</span>
                  <span class="text-[11px] font-black flex items-center justify-center gap-1" :class="selectedVehicleELockStatus.shackle_close ? 'text-emerald-500' : 'text-rose-500'">
                    <i class="pi text-[10px]" :class="selectedVehicleELockStatus.shackle_close ? 'pi-lock' : 'pi-lock-open'"></i>
                    {{ selectedVehicleELockStatus.shackle_close ? 'Closed' : 'Open' }}
                  </span>
                </div>
                <div class="bg-slate-50 p-2 rounded text-center">
                  <span class="text-[8px] font-bold text-rose-400 uppercase tracking-widest block mb-1">Alarm</span>
                  <span class="text-[10px] font-black flex items-center justify-center gap-1 text-rose-500" v-if="selectedVehicleELockStatus.alarm_type">
                    <i class="pi pi-bell text-[9px] animate-pulse"></i>
                    <span class="truncate block max-w-[80px]" :title="selectedVehicleELockStatus.alarm_type">
                      {{ selectedVehicleELockStatus.alarm_type }}
                    </span>
                  </span>
                  <span class="text-[11px] font-black flex items-center justify-center gap-1 text-slate-400" v-else>
                    <i class="pi pi-check-circle text-[10px]"></i>
                    None
                  </span>
                </div>
                <div class="bg-slate-50 p-2 rounded text-center col-span-2">
                  <span class="text-[8px] font-bold text-slate-400 uppercase tracking-widest block mb-1">Location</span>
                  <span class="text-[9px] font-black text-slate-700 block truncate" :title="`${selectedVehicleELockStatus.latitude}, ${selectedVehicleELockStatus.longitude}`">
                    <i class="pi pi-map-marker text-[8px] text-blue-500 mr-1"></i>
                    {{ selectedVehicleELockAddress }}
                  </span>
                </div>
              </div>
            </div>
            <div v-else class="text-center py-4 text-slate-400">
              <i class="pi pi-lock text-xl mb-2 opacity-40"></i>
              <p class="text-[9px] font-bold uppercase tracking-widest">No eLock Data Available</p>
            </div>
          </div>

          <!-- History -->
          <div class="bg-white p-4 rounded-xl border border-slate-100 shadow-sm">
            <h4 class="text-[10px] font-black text-slate-800 uppercase tracking-widest mb-3">Event History</h4>
            <div v-if="selectedVehicleELockEvents && selectedVehicleELockEvents.length > 0" class="space-y-2 max-h-[300px] overflow-y-auto custom-scrollbar">
              <div v-for="event in selectedVehicleELockEvents" :key="event.name" class="p-2 border border-slate-100 rounded-lg hover:border-blue-200 transition-colors">
                <div class="flex justify-end items-start mb-1">
                  <span class="text-[8px] font-bold text-slate-400">{{ formatELockHistoryDate(event) }}</span>
                </div>
                <div class="flex flex-wrap gap-1 mt-1.5">
                  <span v-if="event.seal" class="text-[7px] px-1.5 py-0.5 bg-emerald-100 text-emerald-700 rounded font-black uppercase tracking-widest flex items-center gap-1 w-max"><i class="pi pi-shield text-[7px]"></i> Sealed</span>
                  <span v-if="event.unseal" class="text-[7px] px-1.5 py-0.5 bg-rose-100 text-rose-700 rounded font-black uppercase tracking-widest flex items-center gap-1 w-max"><i class="pi pi-exclamation-triangle text-[7px]"></i> Unsealed</span>
                  <span v-if="event.shackle_close" class="text-[7px] px-1.5 py-0.5 bg-emerald-100 text-emerald-700 rounded font-black uppercase tracking-widest flex items-center gap-1 w-max"><i class="pi pi-lock text-[7px]"></i> Shackle Closed</span>
                  <span v-if="event.shackle_open" class="text-[7px] px-1.5 py-0.5 bg-rose-100 text-rose-700 rounded font-black uppercase tracking-widest flex items-center gap-1 w-max"><i class="pi pi-lock-open text-[7px]"></i> Shackle Open</span>
                </div>
                <div v-if="event.event_name" class="mt-1.5 text-[9px] font-medium text-slate-500">
                  {{ event.event_name }}
                </div>
                <!-- [mock build — live device] exact time + location of the event -->
                <div v-if="event.event_time" class="mt-1 text-[9px] text-slate-500 flex items-center gap-1"><i class="pi pi-clock text-[8px]"></i>{{ event.event_time }}</div>
                <a v-if="event.address || event.latitude" :href="`https://www.google.com/maps?q=${event.latitude},${event.longitude}`" target="_blank"
                   class="mt-0.5 text-[9px] text-blue-600 hover:underline flex items-start gap-1">
                  <i class="pi pi-map-marker text-[8px] mt-[2px]"></i>
                  <span>{{ event.address || '' }}<span v-if="event.latitude" class="text-slate-400"> ({{ Number(event.latitude).toFixed(5) }}, {{ Number(event.longitude).toFixed(5) }})</span></span>
                </a>
              </div>
            </div>
            <div v-else class="text-center py-4 text-slate-400">
              <span class="text-[9px] font-bold uppercase tracking-widest">No history found</span>
            </div>
          </div>
        </div>

        <!-- ORDERS TAB -->
        <div v-if="activeDetailTab === 'orders'" class="p-4 space-y-4 animation-slide-up">
          
          <!-- Webfleet View: Active/Completed Orders -->
          <template v-if="isSelectedVehicleWebfleet">

            <!-- Overall Empty State for Last 30 Days -->
            <div v-if="!activeWebfleetOrders.length && !completedWebfleetOrders.length" 
                 class="bg-white p-6 rounded-xl border border-slate-100 text-center text-slate-400">
              <i class="pi pi-inbox text-2xl mb-2 block opacity-40"></i>
              <span class="text-[10px] font-black uppercase tracking-widest block text-slate-600">No orders in the last 30 days</span>
            </div>

            <template v-else>
              <!-- SECTION 1: ACTIVE ORDER -->
              <div class="space-y-2">
                <div class="flex items-center justify-between px-1">
                  <h4 class="text-[9px] font-black text-slate-500 uppercase tracking-widest flex items-center gap-1.5">
                    <i class="pi pi-play text-emerald-500 text-[9px]"></i> Active Order
                  </h4>
                  <span v-if="activeWebfleetOrders.length" class="text-[8px] font-black px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-600 border border-emerald-200">
                    {{ activeWebfleetOrders.length }} Active
                  </span>
                </div>

                <div v-if="!activeWebfleetOrders.length" class="bg-white p-4 rounded-xl border border-slate-100 text-center text-slate-400">
                  <i class="pi pi-inbox text-lg mb-1 block opacity-40"></i>
                  <span class="text-[9px] font-bold uppercase tracking-wider block">No active orders</span>
                </div>

                <div v-else class="space-y-3">
                  <div v-for="order in activeWebfleetOrders" :key="order.orderid || order.name" 
                       @click="handleOrderLiveTrackClick(order)"
                       class="bg-white border rounded-xl overflow-hidden shadow-sm transition-all cursor-pointer group"
                       :class="isOrderLiveTrackActive(order) ? 'border-emerald-500 ring-2 ring-emerald-100 shadow-md' : 'border-slate-100 hover:border-emerald-300'">
                    
                    <!-- Order Header -->
                    <div class="p-3 border-b border-slate-50 flex justify-between items-center"
                         :class="isOrderLiveTrackActive(order) ? 'bg-emerald-50/50' : 'bg-slate-50/50'">
                      <div class="flex items-center gap-2">
                        <i class="pi pi-briefcase text-[11px] text-emerald-600"></i>
                        <span class="text-[10px] font-black text-slate-800 uppercase tracking-tight">
                          {{ getDisplayOrderTitle(order) }}
                        </span>
                        <span v-if="isOrderLiveTrackActive(order)" class="text-[7px] font-black px-1.5 py-0.5 rounded uppercase tracking-widest bg-emerald-600 text-white shadow-2xs animate-pulse">
                          Live On Map
                        </span>
                      </div>
                      <span class="text-[7.5px] font-black px-2 py-0.5 rounded uppercase tracking-widest"
                            :class="isOrderLiveTrackActive(order) ? 'bg-emerald-100 text-emerald-700 border border-emerald-300' : 'bg-emerald-50 text-emerald-600 border border-emerald-200'">
                        {{ order.orderstate_status || order.manifest_status || 'ACTIVE' }}
                      </span>
                    </div>

                    <!-- Details Body -->
                    <div class="p-3 space-y-3 text-[10px]">
                      <div class="grid grid-cols-2 gap-2 text-[9px]">
                        <div>
                          <span class="text-[7.5px] font-bold text-slate-400 uppercase block mb-0.5">Status</span>
                          <span class="font-black text-slate-700">{{ order.orderstate_status || order.manifest_status || 'Started' }}</span>
                        </div>
                        <div class="text-right">
                          <span class="text-[7.5px] font-bold text-slate-400 uppercase block mb-0.5">Updated</span>
                          <span class="font-black text-slate-700">{{ formatDate(order.orderstate_time || order.modified || order.creation) }}</span>
                        </div>
                      </div>

                      <!-- Origin / Source -->
                      <div v-if="getOrderSource(order)" class="border-t border-slate-50 pt-2.5">
                        <span class="text-[7.5px] font-black text-slate-400 uppercase block mb-1">Origin / Pickup</span>
                        <p class="text-slate-700 font-bold flex items-start gap-1.5 leading-snug">
                          <i class="pi pi-circle-fill text-emerald-500 text-[8px] mt-1 shrink-0"></i>
                          <span>{{ getOrderSource(order) }}</span>
                        </p>
                      </div>

                      <!-- Destination -->
                      <div v-if="getOrderDestination(order)" class="border-t border-slate-50 pt-2.5">
                        <span class="text-[7.5px] font-black text-slate-400 uppercase block mb-1">Destination</span>
                        <p class="text-slate-700 font-bold flex items-start gap-1.5 leading-snug">
                          <i class="pi pi-map-marker text-rose-500 text-[10px] mt-0.5 shrink-0"></i>
                          <span>{{ getOrderDestination(order) }}</span>
                        </p>
                      </div>

                      </div>

                    <!-- ACTIVE IN-TRANSIT LIVE ROUTE LEGEND -->
                    <div v-if="isOrderLiveTrackActive(order)" class="border-t border-emerald-100 bg-emerald-50/40 p-2.5" @click.stop>
                      <div class="grid grid-cols-2 gap-2 bg-white p-2 rounded-lg border border-emerald-100 text-[8.5px]">
                        <div class="flex items-center gap-1.5">
                          <span class="w-3.5 h-1.5 rounded-full bg-emerald-500 shrink-0"></span>
                          <span class="text-slate-700 font-bold truncate">Covered Path</span>
                        </div>
                        <div class="flex items-center gap-1.5">
                          <span class="w-3.5 h-1.5 rounded-full bg-sky-500 shrink-0"></span>
                          <span class="text-slate-700 font-bold truncate">Uncovered Path</span>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              <!-- SECTION 2: COMPLETED ORDERS -->
              <div class="space-y-2 mt-4">
                <div class="flex items-center justify-between px-1">
                  <h4 class="text-[9px] font-black text-slate-500 uppercase tracking-widest flex items-center gap-1.5">
                    <i class="pi pi-check-circle text-slate-400 text-[9px]"></i> Completed Orders
                  </h4>
                  <span v-if="completedWebfleetOrders.length" class="text-[8px] font-black px-2 py-0.5 rounded-full bg-slate-100 text-slate-600">
                    {{ completedWebfleetOrders.length }} Completed
                  </span>
                </div>

                <div v-if="!completedWebfleetOrders.length" class="bg-white p-4 rounded-xl border border-slate-100 text-center text-slate-400">
                  <i class="pi pi-inbox text-lg mb-1 block opacity-40"></i>
                  <span class="text-[9px] font-bold uppercase tracking-wider block">No completed orders</span>
                </div>

                <div v-else class="space-y-3">
                  <div v-for="order in completedWebfleetOrders" :key="order.orderid || order.name" 
                       @click="handleOrderPlaybackClick(order)"
                       class="bg-white border rounded-xl overflow-hidden shadow-sm transition-all cursor-pointer"
                       :class="isOrderPlaybackActive(order) ? 'border-blue-500 ring-2 ring-blue-100 shadow-md' : 'border-slate-100 hover:border-slate-300'">
                    
                    <div class="p-3 border-b border-slate-50 flex justify-between items-center"
                         :class="isOrderPlaybackActive(order) ? 'bg-blue-50/50' : 'bg-slate-50/30'">
                      <div class="flex items-center gap-2">
                        <i class="pi pi-briefcase text-[11px]" :class="isOrderPlaybackActive(order) ? 'text-blue-600' : 'text-slate-400'"></i>
                        <span class="text-[10px] font-black text-slate-700 uppercase tracking-tight">
                          {{ getDisplayOrderTitle(order) }}
                        </span>
                        <span v-if="isOrderPlaybackActive(order)" class="text-[7px] font-black px-1.5 py-0.5 rounded uppercase tracking-widest bg-blue-600 text-white shadow-2xs animate-pulse">
                          Active
                        </span>
                      </div>
                      <span class="text-[7.5px] font-black px-2 py-0.5 rounded uppercase tracking-widest"
                            :class="isOrderPlaybackActive(order) ? 'bg-blue-100 text-blue-700 border border-blue-200' : 'bg-slate-100 text-slate-600 border border-slate-200'">
                        {{ order.orderstate_status || order.manifest_status || 'FINISHED' }}
                      </span>
                    </div>

                    <div class="p-3 space-y-3 text-[10px]">
                      <div v-if="getOrderSource(order)">
                        <span class="text-[7.5px] font-black text-slate-400 uppercase block mb-1">Origin / Pickup</span>
                        <p class="text-slate-700 font-bold flex items-start gap-1.5 leading-snug">
                          <i class="pi pi-circle-fill text-slate-400 text-[8px] mt-1 shrink-0"></i>
                          <span>{{ getOrderSource(order) }}</span>
                        </p>
                      </div>

                      <div v-if="getOrderDestination(order)" :class="getOrderSource(order) ? 'border-t border-slate-50 pt-2.5' : ''">
                        <span class="text-[7.5px] font-black text-slate-400 uppercase block mb-1">Destination</span>
                        <p class="text-slate-700 font-bold flex items-start gap-1.5 leading-snug">
                          <i class="pi pi-map-marker text-slate-400 text-[10px] mt-0.5 shrink-0"></i>
                          <span>{{ getOrderDestination(order) }}</span>
                        </p>
                      </div>

                      <!-- Route Playback Action Bar -->
                      <div class="pt-2.5 border-t border-slate-50 flex items-center justify-between">
                        <span class="text-[8px] font-bold text-slate-400 flex items-center gap-1">
                          <i class="pi pi-check text-slate-400 text-[8px]"></i>
                          Trip Completed
                        </span>
                        <button 
                          @click.stop="handleOrderPlaybackClick(order)"
                          class="px-2.5 py-1 text-[8.5px] font-black uppercase tracking-wider rounded-lg transition-all flex items-center gap-1.5 shadow-2xs active:scale-95"
                          :class="isOrderPlaybackActive(order) ? 'bg-blue-600 text-white border border-blue-600 shadow-sm' : 'bg-blue-50 hover:bg-blue-100 text-blue-700 border border-blue-200'"
                        >
                          <i :class="isOrderPlaybackActive(order) ? (isPlaybackPlaying ? 'pi pi-pause' : 'pi pi-play') : 'pi pi-history'" class="text-[9px]"></i>
                          <span>{{ isOrderPlaybackActive(order) ? (isPlaybackPlaying ? 'Playing Route' : 'Playback Active') : 'Route Playback' }}</span>
                        </button>
                      </div>
                    </div>

                    <!-- ACTIVE ROUTE PLAYBACK EXPANDED DRAWER CONTENT (AC1, AC3) -->
                    <div v-if="isOrderPlaybackActive(order)" class="border-t border-slate-100 bg-slate-50/60 p-3 space-y-3" @click.stop>
                      <div v-if="isPlaybackLoading" class="py-4 flex flex-col items-center justify-center text-slate-500 gap-2">
                        <i class="pi pi-spin pi-spinner text-lg text-blue-600"></i>
                        <span class="text-[9px] font-bold uppercase tracking-wider text-slate-400">Loading Route Playback...</span>
                      </div>
                      <div v-else-if="playbackError" class="p-2.5 rounded-lg bg-amber-50 border border-amber-200 text-amber-800 text-[9px] font-medium flex items-start gap-2">
                        <i class="pi pi-exclamation-triangle text-[11px] text-amber-600 mt-0.5 shrink-0"></i>
                        <span>{{ playbackError }}</span>
                      </div>
                      <div v-else-if="playbackData" class="space-y-3">
                        <div class="grid grid-cols-2 sm:grid-cols-4 gap-2 bg-white p-2.5 rounded-xl border border-slate-200/70 shadow-2xs">
                          <div>
                            <span class="text-[7.5px] font-bold text-slate-400 uppercase block mb-0.5">Total Dist</span>
                            <span class="text-[10px] font-black text-slate-800">{{ playbackData.summary?.total_distance_km }} km</span>
                          </div>
                          <div>
                            <span class="text-[7.5px] font-bold text-slate-400 uppercase block mb-0.5">Duration</span>
                            <span class="text-[10px] font-black text-slate-800">{{ playbackData.summary?.total_duration }}</span>
                          </div>
                          <div>
                            <span class="text-[7.5px] font-bold text-slate-400 uppercase block mb-0.5">Idle Time</span>
                            <span class="text-[10px] font-black text-amber-600">{{ playbackData.summary?.total_idle_duration || '0m' }}</span>
                          </div>
                          <div>
                            <span class="text-[7.5px] font-bold text-slate-400 uppercase block mb-0.5">Avg / Max</span>
                            <span class="text-[10px] font-black text-slate-800">{{ playbackData.summary?.avg_speed_kmh }} / {{ playbackData.summary?.max_speed_kmh }}</span>
                          </div>
                        </div>

                        <div class="space-y-2">
                          <div class="flex items-center justify-between">
                            <h5 class="text-[8.5px] font-black text-slate-600 uppercase tracking-wider flex items-center gap-1.5">
                              <i class="pi pi-map-marker text-amber-500 text-[9px]"></i>
                              Movement & Stops ({{ playbackData.stops?.length || 0 }})
                            </h5>
                            <button 
                              type="button" 
                              @click.stop="handleFlyToStopsClick" 
                              class="text-[7.5px] font-bold text-blue-600 hover:text-blue-800 hover:underline cursor-pointer transition-colors"
                              title="Click to Point on Map"
                            >
                              Click to Point on Map
                            </button>
                          </div>

                          <div v-if="!playbackData.stops || playbackData.stops.length === 0" class="p-2 text-center text-slate-400 text-[9px] font-medium bg-white rounded-lg border border-slate-100">
                            No stationary stops detected (&ge; 3 mins).
                          </div>

                          <div v-else class="space-y-1.5 max-h-48 overflow-y-auto custom-scrollbar pr-1">
                            <div v-for="stop in playbackData.stops" 
                                 :key="stop.stop_num"
                                 @click.stop="flyToPlaybackStop(stop)"
                                 class="p-2 rounded-lg bg-white border border-slate-100 hover:border-amber-300 hover:shadow-xs transition-all cursor-pointer flex items-start gap-2 group">
                              <div class="w-5 h-5 rounded-full bg-amber-500 text-white text-[8px] font-black flex items-center justify-center shrink-0 mt-0.5 shadow-2xs group-hover:scale-110 transition-transform">
                                {{ stop.stop_num }}
                              </div>
                              <div class="flex-1 min-w-0 text-[8.5px]">
                                <div class="font-bold text-slate-800 truncate" :title="getStopDisplayText(stop)">{{ getStopDisplayText(stop) }}</div>
                                <div class="flex items-center gap-2 text-slate-400 mt-0.5">
                                  <span>Arr: {{ stop.arrival_time || 'N/A' }}</span>
                                  <span>•</span>
                                  <span>Dep: {{ stop.departure_time || stop.arrival_time || 'N/A' }}</span>
                                </div>
                              </div>
                              <span class="text-[7.5px] font-black px-1.5 py-0.5 rounded bg-amber-50 text-amber-700 border border-amber-200 shrink-0">
                                {{ stop.duration_text }}
                              </span>
                            </div>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </template>
          </template>

          <!-- HAULOOP (Non-Webfleet) View: Only show orders from last 7 days split into Active & Completed -->
          <template v-else>
            <!-- Overall Empty State for Last 7 Days -->
            <div v-if="!activeHauloopOrders.length && !completedHauloopOrders.length" 
                 class="bg-white p-6 rounded-xl border border-slate-100 text-center text-slate-400">
              <i class="pi pi-inbox text-2xl mb-2 block opacity-40"></i>
              <span class="text-[10px] font-black uppercase tracking-widest block text-slate-600">No orders in the last 7 days</span>
            </div>

            <template v-else>
              <!-- SECTION 1: ACTIVE ORDER -->
              <div class="space-y-2">
                <div class="flex items-center justify-between px-1">
                  <h4 class="text-[9px] font-black text-slate-500 uppercase tracking-widest flex items-center gap-1.5">
                    <i class="pi pi-play text-emerald-500 text-[9px]"></i> Active Order
                  </h4>
                  <span v-if="activeHauloopOrders.length" class="text-[8px] font-black px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-600 border border-emerald-200">
                    {{ activeHauloopOrders.length }} Active
                  </span>
                </div>

                <div v-if="!activeHauloopOrders.length" class="bg-white p-4 rounded-xl border border-slate-100 text-center text-slate-400">
                  <i class="pi pi-inbox text-lg mb-1 block opacity-40"></i>
                  <span class="text-[9px] font-bold uppercase tracking-wider block">No active orders</span>
                </div>

                <div v-else class="space-y-3">
                  <div v-for="order in activeHauloopOrders" :key="order.orderid || order.name" 
                       @click="handleOrderLiveTrackClick(order)"
                       class="bg-white border rounded-xl overflow-hidden shadow-sm transition-all cursor-pointer group"
                       :class="isOrderLiveTrackActive(order) ? 'border-emerald-500 ring-2 ring-emerald-100 shadow-md' : 'border-slate-100 hover:border-emerald-300'">
                    
                    <div class="p-3 border-b border-slate-50 flex justify-between items-center"
                         :class="isOrderLiveTrackActive(order) ? 'bg-emerald-50/50' : 'bg-slate-50/50'">
                      <div class="flex items-center gap-2">
                        <i class="pi pi-briefcase text-[11px] text-emerald-600"></i>
                        <span class="text-[10px] font-black text-slate-800 uppercase tracking-tight">
                          {{ getDisplayOrderTitle(order) }}
                        </span>
                        <span v-if="isOrderLiveTrackActive(order)" class="text-[7px] font-black px-1.5 py-0.5 rounded uppercase tracking-widest bg-emerald-600 text-white shadow-2xs animate-pulse">
                          Live On Map
                        </span>
                      </div>
                      <span class="text-[7.5px] font-black px-2 py-0.5 rounded uppercase tracking-widest"
                            :class="isOrderLiveTrackActive(order) ? 'bg-emerald-100 text-emerald-700 border border-emerald-300' : 'bg-emerald-50 text-emerald-600 border border-emerald-200'">
                        {{ order.orderstate_status || order.manifest_status || 'ACTIVE' }}
                      </span>
                    </div>

                    <div class="p-3 space-y-3 text-[10px]">
                      <div class="grid grid-cols-2 gap-2 text-[9px]">
                        <div>
                          <span class="text-[7.5px] font-bold text-slate-400 uppercase block mb-0.5">Status</span>
                          <span class="font-black text-slate-700">{{ order.orderstate_status || order.manifest_status || 'In Progress' }}</span>
                        </div>
                        <div class="text-right">
                          <span class="text-[7.5px] font-bold text-slate-400 uppercase block mb-0.5">Updated</span>
                          <span class="font-black text-slate-700">{{ formatDate(order.orderstate_time || order.modified || order.creation) }}</span>
                        </div>
                      </div>

                      <!-- Origin / Source -->
                      <div v-if="getOrderSource(order)" class="border-t border-slate-50 pt-2.5">
                        <span class="text-[7.5px] font-black text-slate-400 uppercase block mb-1">Origin / Pickup</span>
                        <p class="text-slate-700 font-bold flex items-start gap-1.5 leading-snug">
                          <i class="pi pi-circle-fill text-emerald-500 text-[8px] mt-1 shrink-0"></i>
                          <span>{{ getOrderSource(order) }}</span>
                        </p>
                      </div>

                      <!-- Destination -->
                      <div v-if="getOrderDestination(order)" class="border-t border-slate-50 pt-2.5">
                        <span class="text-[7.5px] font-black text-slate-400 uppercase block mb-1">Destination</span>
                        <p class="text-slate-700 font-bold flex items-start gap-1.5 leading-snug">
                          <i class="pi pi-map-marker text-rose-500 text-[10px] mt-0.5 shrink-0"></i>
                          <span>{{ getOrderDestination(order) }}</span>
                        </p>
                      </div>

                      </div>

                    <!-- ACTIVE IN-TRANSIT LIVE ROUTE LEGEND -->
                    <div v-if="isOrderLiveTrackActive(order)" class="border-t border-emerald-100 bg-emerald-50/40 p-2.5" @click.stop>
                      <div class="grid grid-cols-2 gap-2 bg-white p-2 rounded-lg border border-emerald-100 text-[8.5px]">
                        <div class="flex items-center gap-1.5">
                          <span class="w-3.5 h-1.5 rounded-full bg-emerald-500 shrink-0"></span>
                          <span class="text-slate-700 font-bold truncate">Covered Path</span>
                        </div>
                        <div class="flex items-center gap-1.5">
                          <span class="w-3.5 h-1.5 rounded-full bg-sky-500 shrink-0"></span>
                          <span class="text-slate-700 font-bold truncate">Uncovered Path</span>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              <!-- SECTION 2: COMPLETED ORDERS -->
              <div class="space-y-2 mt-4">
                <div class="flex items-center justify-between px-1">
                  <h4 class="text-[9px] font-black text-slate-500 uppercase tracking-widest flex items-center gap-1.5">
                    <i class="pi pi-check-circle text-slate-400 text-[9px]"></i> Completed Orders
                  </h4>
                  <span v-if="completedHauloopOrders.length" class="text-[8px] font-black px-2 py-0.5 rounded-full bg-slate-100 text-slate-600">
                    {{ completedHauloopOrders.length }} Completed
                  </span>
                </div>

                <div v-if="!completedHauloopOrders.length" class="bg-white p-4 rounded-xl border border-slate-100 text-center text-slate-400">
                  <i class="pi pi-inbox text-lg mb-1 block opacity-40"></i>
                  <span class="text-[9px] font-bold uppercase tracking-wider block">No completed orders</span>
                </div>

                <div v-else class="space-y-3">
                  <div v-for="order in completedHauloopOrders" :key="order.orderid || order.name" 
                       @click="handleOrderPlaybackClick(order)"
                       class="bg-white border rounded-xl overflow-hidden shadow-sm transition-all cursor-pointer"
                       :class="isOrderPlaybackActive(order) ? 'border-blue-500 ring-2 ring-blue-100 shadow-md' : 'border-slate-100 hover:border-slate-300'">
                    
                    <div class="p-3 border-b border-slate-50 flex justify-between items-center"
                         :class="isOrderPlaybackActive(order) ? 'bg-blue-50/50' : 'bg-slate-50/30'">
                      <div class="flex items-center gap-2">
                        <i class="pi pi-briefcase text-[11px]" :class="isOrderPlaybackActive(order) ? 'text-blue-600' : 'text-slate-400'"></i>
                        <span class="text-[10px] font-black text-slate-700 uppercase tracking-tight">
                          {{ getDisplayOrderTitle(order) }}
                        </span>
                        <span v-if="isOrderPlaybackActive(order)" class="text-[7px] font-black px-1.5 py-0.5 rounded uppercase tracking-widest bg-blue-600 text-white shadow-2xs animate-pulse">
                          Active
                        </span>
                      </div>
                      <span class="text-[7.5px] font-black px-2 py-0.5 rounded uppercase tracking-widest"
                            :class="isOrderPlaybackActive(order) ? 'bg-blue-100 text-blue-700 border border-blue-200' : 'bg-slate-100 text-slate-600 border border-slate-200'">
                        {{ order.orderstate_status || order.manifest_status || 'FINISHED' }}
                      </span>
                    </div>

                    <div class="p-3 space-y-3 text-[10px]">
                      <div v-if="getOrderSource(order)">
                        <span class="text-[7.5px] font-black text-slate-400 uppercase block mb-1">Origin / Pickup</span>
                        <p class="text-slate-700 font-bold flex items-start gap-1.5 leading-snug">
                          <i class="pi pi-circle-fill text-slate-400 text-[8px] mt-1 shrink-0"></i>
                          <span>{{ getOrderSource(order) }}</span>
                        </p>
                      </div>

                      <div v-if="getOrderDestination(order)" :class="getOrderSource(order) ? 'border-t border-slate-50 pt-2.5' : ''">
                        <span class="text-[7.5px] font-black text-slate-400 uppercase block mb-1">Destination</span>
                        <p class="text-slate-700 font-bold flex items-start gap-1.5 leading-snug">
                          <i class="pi pi-map-marker text-slate-400 text-[10px] mt-0.5 shrink-0"></i>
                          <span>{{ getOrderDestination(order) }}</span>
                        </p>
                      </div>

                      <!-- Route Playback Action Bar -->
                      <div class="pt-2.5 border-t border-slate-50 flex items-center justify-between">
                        <span class="text-[8px] font-bold text-slate-400 flex items-center gap-1">
                          <i class="pi pi-check text-slate-400 text-[8px]"></i>
                          Trip Completed
                        </span>
                        <button 
                          @click.stop="handleOrderPlaybackClick(order)"
                          class="px-2.5 py-1 text-[8.5px] font-black uppercase tracking-wider rounded-lg transition-all flex items-center gap-1.5 shadow-2xs active:scale-95"
                          :class="isOrderPlaybackActive(order) ? 'bg-blue-600 text-white border border-blue-600 shadow-sm' : 'bg-blue-50 hover:bg-blue-100 text-blue-700 border border-blue-200'"
                        >
                          <i :class="isOrderPlaybackActive(order) ? (isPlaybackPlaying ? 'pi pi-pause' : 'pi pi-play') : 'pi pi-history'" class="text-[9px]"></i>
                          <span>{{ isOrderPlaybackActive(order) ? (isPlaybackPlaying ? 'Playing Route' : 'Playback Active') : 'Route Playback' }}</span>
                        </button>
                      </div>
                    </div>

                    <!-- ACTIVE ROUTE PLAYBACK EXPANDED DRAWER CONTENT (AC1, AC3) -->
                    <div v-if="isOrderPlaybackActive(order)" class="border-t border-slate-100 bg-slate-50/60 p-3 space-y-3" @click.stop>
                      <div v-if="isPlaybackLoading" class="py-4 flex flex-col items-center justify-center text-slate-500 gap-2">
                        <i class="pi pi-spin pi-spinner text-lg text-blue-600"></i>
                        <span class="text-[9px] font-bold uppercase tracking-wider text-slate-400">Loading Route Playback...</span>
                      </div>
                      <div v-else-if="playbackError" class="p-2.5 rounded-lg bg-amber-50 border border-amber-200 text-amber-800 text-[9px] font-medium flex items-start gap-2">
                        <i class="pi pi-exclamation-triangle text-[11px] text-amber-600 mt-0.5 shrink-0"></i>
                        <span>{{ playbackError }}</span>
                      </div>
                      <div v-else-if="playbackData" class="space-y-3">
                        <div class="grid grid-cols-2 sm:grid-cols-4 gap-2 bg-white p-2.5 rounded-xl border border-slate-200/70 shadow-2xs">
                          <div>
                            <span class="text-[7.5px] font-bold text-slate-400 uppercase block mb-0.5">Total Dist</span>
                            <span class="text-[10px] font-black text-slate-800">{{ playbackData.summary?.total_distance_km }} km</span>
                          </div>
                          <div>
                            <span class="text-[7.5px] font-bold text-slate-400 uppercase block mb-0.5">Duration</span>
                            <span class="text-[10px] font-black text-slate-800">{{ playbackData.summary?.total_duration }}</span>
                          </div>
                          <div>
                            <span class="text-[7.5px] font-bold text-slate-400 uppercase block mb-0.5">Idle Time</span>
                            <span class="text-[10px] font-black text-amber-600">{{ playbackData.summary?.total_idle_duration || '0m' }}</span>
                          </div>
                          <div>
                            <span class="text-[7.5px] font-bold text-slate-400 uppercase block mb-0.5">Avg / Max</span>
                            <span class="text-[10px] font-black text-slate-800">{{ playbackData.summary?.avg_speed_kmh }} / {{ playbackData.summary?.max_speed_kmh }}</span>
                          </div>
                        </div>

                        <div class="space-y-2">
                          <div class="flex items-center justify-between">
                            <h5 class="text-[8.5px] font-black text-slate-600 uppercase tracking-wider flex items-center gap-1.5">
                              <i class="pi pi-map-marker text-amber-500 text-[9px]"></i>
                              Movement & Stops ({{ playbackData.stops?.length || 0 }})
                            </h5>
                            <button 
                              type="button" 
                              @click.stop="handleFlyToStopsClick" 
                              class="text-[7.5px] font-bold text-blue-600 hover:text-blue-800 hover:underline cursor-pointer transition-colors"
                              title="Click to Point on Map"
                            >
                              Click to Point on Map
                            </button>
                          </div>

                          <div v-if="!playbackData.stops || playbackData.stops.length === 0" class="p-2 text-center text-slate-400 text-[9px] font-medium bg-white rounded-lg border border-slate-100">
                            No stationary stops detected (&ge; 3 mins).
                          </div>

                          <div v-else class="space-y-1.5 max-h-48 overflow-y-auto custom-scrollbar pr-1">
                            <div v-for="stop in playbackData.stops" 
                                 :key="stop.stop_num"
                                 @click.stop="flyToPlaybackStop(stop)"
                                 class="p-2 rounded-lg bg-white border border-slate-100 hover:border-amber-300 hover:shadow-xs transition-all cursor-pointer flex items-start gap-2 group">
                              <div class="w-5 h-5 rounded-full bg-amber-500 text-white text-[8px] font-black flex items-center justify-center shrink-0 mt-0.5 shadow-2xs group-hover:scale-110 transition-transform">
                                {{ stop.stop_num }}
                              </div>
                              <div class="flex-1 min-w-0 text-[8.5px]">
                                <div class="font-bold text-slate-800 truncate" :title="getStopDisplayText(stop)">{{ getStopDisplayText(stop) }}</div>
                                <div class="flex items-center gap-2 text-slate-400 mt-0.5">
                                  <span>Arr: {{ stop.arrival_time || 'N/A' }}</span>
                                  <span>•</span>
                                  <span>Dep: {{ stop.departure_time || stop.arrival_time || 'N/A' }}</span>
                                </div>
                              </div>
                              <span class="text-[7.5px] font-black px-1.5 py-0.5 rounded bg-amber-50 text-amber-700 border border-amber-200 shrink-0">
                                {{ stop.duration_text }}
                              </span>
                            </div>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </template>
          </template>
        </div>

        <!-- NOTIFICATIONS TAB -->
        <div v-if="activeDetailTab === 'notifications'" class="p-4 space-y-2 animation-slide-up">
          <template v-if="selectedVehicleNotifications && selectedVehicleNotifications.length > 0">
            <div v-for="notif in selectedVehicleNotifications" :key="notif.msgid || notif.msg_time" 
                 :title="`${notif.msg_text}\n👤 Driver: ${getEventDriver(notif) || 'Not Assigned'}${notif.pos_text ? ' \n📍 ' + notif.pos_text : ''}`"
                 class="min-h-[58px] p-2.5 rounded-xl border shadow-sm bg-white transition-all flex items-center gap-2.5 select-none shrink-0"
                 :class="notif.is_selected_alert ? 'border-blue-300 bg-blue-50/20' : 'border-slate-100'">
               <div v-if="notif.icon" class="w-6 h-6 rounded-md flex items-center justify-center shrink-0" :class="notif.color || 'bg-slate-100 text-slate-500'">
                 <i class="pi text-[10px]" :class="notif.icon"></i>
               </div>
               <div class="flex-1 min-w-0 flex flex-col justify-between gap-1 py-0.5">
                 <!-- Row 1: Title & Timestamp -->
                 <div class="flex justify-between items-center gap-1 min-w-0">
                   <span class="text-[10px] font-black uppercase leading-tight text-slate-800 truncate">{{ notif.msg_text }}</span>
                   <span class="text-[8px] font-bold whitespace-nowrap ml-2 text-slate-400 shrink-0">{{ formatDate(notif.msg_time) }}</span>
                 </div>

                 <!-- Cam Alert Clip Button (Only if camera alert has clip) -->
                 <div v-if="notif.is_cam_alert" class="flex items-center justify-between flex-1 min-w-0">
                   <button @click.stop="handleCamAlertClick(notif)" class="px-2 py-0.5 bg-blue-600 text-white text-[7.5px] font-black rounded uppercase tracking-wider hover:bg-blue-700 active:scale-95 transition-all flex items-center gap-1">
                     <i class="pi pi-play text-[6.5px]"></i> VIEW CLIP
                   </button>
                 </div>

                 <!-- Row 2: Location Text -->
                 <div class="flex items-center gap-1 min-w-0 text-slate-500">
                    <i class="pi pi-map-marker text-[8px] text-blue-500 shrink-0"></i>
                    <span class="text-[8.5px] font-medium truncate flex-1 min-w-0">{{ (notif.pos_text && notif.pos_text !== 'Telemetry Event' && notif.pos_text !== '{}' && notif.pos_text !== 'None' && typeof notif.pos_text === 'string' && !notif.pos_text.trim().startsWith('{')) ? notif.pos_text : (targetVeh?.area || selectedVehicle?.area || 'Position not reported') }}</span>
                 </div>
               </div>
            </div>
          </template>
          <template v-else>
            <div class="h-48 flex flex-col items-center justify-center text-slate-400 space-y-2">
              <i class="pi pi-bell-slash text-2xl text-slate-300"></i>
              <span class="text-[10px] font-medium uppercase tracking-wider">No notifications for this vehicle</span>
            </div>
          </template>
        </div>


        <!-- CAMERA TAB: Live Dashcam Stream (HAULOOP only) -->
        <div v-if="activeDetailTab === 'camera'" class="p-4 space-y-4 animation-slide-up">
          
          <!-- Live Stream Header -->
          <div class="bg-white p-4 rounded-xl border border-slate-100 shadow-sm">
            <div class="flex justify-between items-center mb-3">
               <h4 class="text-[10px] font-black text-slate-800 uppercase tracking-widest">Dashcam Live Feed</h4>
               <span v-if="!camLiveError && camLiveStream" class="text-[8px] font-bold text-emerald-500 uppercase flex items-center gap-1">
                 <span class="w-1.5 h-1.5 bg-emerald-500 rounded-full animate-pulse"></span> Connected
               </span>
               <span v-else-if="camLiveLoading" class="text-[8px] font-bold text-amber-500 uppercase flex items-center gap-1">
                 <i class="pi pi-spin pi-spinner text-[8px]"></i> Connecting...
               </span>
               <span v-else class="text-[8px] font-bold text-rose-500 uppercase flex items-center gap-1">
                 <span class="w-1.5 h-1.5 bg-rose-500 rounded-full"></span> Offline
               </span>
            </div>
          </div>

          <!-- HLS Video Player -->
          <div class="bg-slate-900 h-[450px] rounded-2xl overflow-hidden shadow-2xl relative group border border-slate-800">
            <!-- Loading state -->
            <div v-if="camLiveLoading" class="absolute inset-0 flex flex-col items-center justify-center">
              <div class="w-10 h-10 border-2 border-white/20 border-t-white rounded-full animate-spin mb-3"></div>
              <span class="text-[10px] font-black text-white/40 uppercase tracking-[0.3em]">Connecting Stream...</span>
            </div>

            <!-- Error / Offline state -->
            <div v-else-if="camLiveError || !camLiveStream" class="absolute inset-0 flex flex-col items-center justify-center text-white/20">
              <i class="pi pi-video text-3xl mb-2"></i>
              <span class="text-[10px] font-black uppercase tracking-[0.3em]">{{ camLiveError || 'No Stream Available' }}</span>
              <button @click="fetchLiveStream()" class="mt-3 px-4 py-1.5 bg-white/10 hover:bg-white/20 text-white/60 text-[9px] font-black uppercase rounded-lg transition-all">
                <i class="pi pi-refresh text-[8px] mr-1"></i> Retry
              </button>
            </div>

            <!-- Live stream iframe element -->
            <template v-else>
              <div class="absolute top-3 right-3 flex items-center justify-center bg-black/40 backdrop-blur-md p-1.5 rounded-full z-10 pointer-events-none">
                <span class="w-2.5 h-2.5 bg-rose-500 rounded-full animate-pulse shadow-[0_0_8px_#f43f5e]"></span>
              </div>
              <iframe 
                :src="activeCamChannel === 1 ? camLiveStream.channel_1 : camLiveStream.channel_2" 
                class="w-full h-full border-0" 
                allowfullscreen>
              </iframe>
            </template>
          </div>

          <!-- DASHCAM EVENT HISTORY -->
          <div class="bg-white p-4 rounded-xl border border-slate-100 shadow-sm space-y-3">
            <div class="flex items-center justify-between">
              <h4 class="text-[10px] font-black text-slate-800 uppercase tracking-widest">Dashcam Event History</h4>
              <button @click="refreshCamAlerts()" class="text-[9px] font-bold text-slate-400 hover:text-blue-600 flex items-center gap-1 transition-colors">
                <i class="pi pi-refresh text-[9px]" :class="{ 'pi-spin': camAlertsRefreshing }"></i> Refresh
              </button>
            </div>
            <div v-if="!camAlerts.length" class="text-[10px] text-slate-400 font-bold text-center py-4">No dashcam events recorded.</div>
            <div v-else class="space-y-2 max-h-[260px] overflow-y-auto pr-1 custom-scrollbar">
              <div v-for="(al, idx) in camAlerts" :key="al.name || idx" class="p-3 rounded-xl border border-slate-100 bg-slate-50/70 space-y-1.5">
                <div class="flex items-center justify-between gap-2">
                  <span class="px-2 py-0.5 rounded border border-amber-300 bg-amber-50 text-amber-800 text-[9px] font-black uppercase tracking-wide">
                    {{ (al.cam_alert_type || al.event_name || 'Alert').replace(/[-_]/g, ' ') }}
                  </span>
                  <span class="text-[9px] font-bold text-slate-500 whitespace-nowrap">{{ formatDate(al.msg_time || al.cam_alert_timestamp) }}</span>
                </div>
                <div class="flex items-center justify-between gap-2 text-[9px] text-slate-500">
                  <span class="flex items-center gap-1 truncate">
                    <i class="pi pi-map-marker text-blue-500 text-[9px] shrink-0"></i>
                    <span class="truncate">{{ al.pos_text || 'Location unavailable' }}</span>
                  </span>
                  <span class="font-bold text-slate-600 whitespace-nowrap">{{ Math.round(al.speed ?? 0) }} km/h</span>
                </div>
              </div>
            </div>
          </div>

          <!-- DASHCAM RECORDINGS -->
          <div class="bg-white p-4 rounded-xl border border-slate-100 shadow-sm space-y-3">
            <div class="flex items-center justify-between">
              <h4 class="text-[10px] font-black text-slate-800 uppercase tracking-widest">Dashcam Recordings</h4>
              <button @click="fetchCamRecordings()" class="text-[9px] font-bold text-slate-400 hover:text-blue-600 flex items-center gap-1 transition-colors">
                <i class="pi pi-refresh text-[9px]" :class="{ 'pi-spin': camRecLoading }"></i> Refresh
              </button>
            </div>
            <div v-if="playingCamRec" class="rounded-xl border border-blue-200 bg-slate-900 overflow-hidden">
              <div class="px-3 py-1.5 bg-slate-800 flex items-center justify-between text-white text-[9px] font-bold">
                <span>{{ Number(playingCamRec.channel) === 2 ? 'CH2 · DRIVER' : 'CH1 · FRONT' }} · {{ playingCamRec.started }}</span>
                <button @click="playingCamRec = null" class="text-slate-300 hover:text-white"><i class="pi pi-times text-[9px]"></i></button>
              </div>
              <video :src="_camRecUrl(playingCamRec.id)" class="w-full aspect-video bg-black" controls autoplay playsinline></video>
            </div>
            <div v-if="!camRecordings.length" class="text-[10px] text-slate-400 font-bold text-center py-4">No saved recordings yet.</div>
            <div v-else class="space-y-2 max-h-[260px] overflow-y-auto pr-1 custom-scrollbar">
              <div v-for="rec in camRecordings" :key="rec.id" class="p-3 rounded-xl border border-slate-100 bg-slate-50/70 flex items-center justify-between gap-2">
                <div class="min-w-0">
                  <div class="flex items-center gap-1.5 flex-wrap">
                    <span class="px-1.5 py-0.5 rounded bg-slate-200 text-slate-800 text-[9px] font-black uppercase">
                      {{ Number(rec.channel) === 2 ? 'CH2 · DRIVER' : 'CH1 · FRONT' }}
                    </span>
                    <span class="text-[9px] font-bold text-slate-700">{{ rec.seconds || 0 }}s</span>
                    <span class="text-[9px] text-slate-400">{{ _formatCamBytes(rec.bytes) }}</span>
                  </div>
                  <div class="text-[9px] font-semibold text-slate-500 mt-1">{{ rec.started }}</div>
                </div>
                <div class="flex items-center gap-1.5 shrink-0">
                  <button @click="playingCamRec = rec" class="px-2.5 py-1 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-[9px] font-black uppercase flex items-center gap-1">
                    <i class="pi pi-play text-[8px]"></i> Play
                  </button>
                  <a :href="_camRecUrl(rec.id)" target="_blank" rel="noopener" class="w-7 h-7 rounded-lg border border-slate-200 bg-white hover:bg-slate-100 text-slate-600 flex items-center justify-center">
                    <i class="pi pi-external-link text-[9px]"></i>
                  </a>
                </div>
              </div>
            </div>
          </div>

          <!-- Alert Clip Player (Phase 2 - shown when alert is selected) -->
          <div v-if="selectedCamAlert" class="bg-white rounded-xl border border-rose-200 shadow-sm overflow-hidden">
            <div class="px-4 py-2.5 bg-rose-50 border-b border-rose-100 flex justify-between items-center">
              <div class="flex items-center gap-2">
                <span class="w-2 h-2 bg-rose-500 rounded-full animate-pulse"></span>
                <span class="text-[9px] font-black text-rose-700 uppercase tracking-widest">Alert Clip</span>
                <span class="text-[8px] font-bold text-rose-500 bg-rose-100 px-2 py-0.5 rounded uppercase">
                  {{ (selectedCamAlert.cam_alert_type || '').replace(/-/g, ' ') }}
                </span>
              </div>
              <button @click="selectedCamAlert = null; camAlertClipUrl = null" class="text-rose-400 hover:text-rose-600 transition-colors">
                <i class="pi pi-times text-[10px]"></i>
              </button>
            </div>
            <div class="p-3">
              <div v-if="camAlertClipLoading" class="bg-slate-900 aspect-video rounded-xl flex items-center justify-center">
                <div class="w-8 h-8 border-2 border-white/20 border-t-white rounded-full animate-spin"></div>
              </div>
              <video v-else-if="camAlertClipUrl" :src="camAlertClipUrl" class="w-full aspect-video rounded-xl bg-slate-900" controls autoplay playsinline></video>
              <div class="mt-2 text-[8px] font-bold text-slate-400 flex justify-between items-center">
                <span>{{ formatDate(selectedCamAlert.msg_time || selectedCamAlert.cam_alert_timestamp) }}</span>
              </div>
              <div class="mt-1 text-[8px] font-bold text-slate-400">
                <span>{{ selectedCamAlert.pos_text }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
      <div v-if="isVehicleWebfleet(selectedVehicle) || (showGpsDeviceHistory && selectedVehicleGpsTrips.length > 0) || (hasAwsCapability && !isVehicleWebfleet(selectedVehicle)) || selectedVehicleELockEvents.length > 0" class="p-4 bg-white border-t border-slate-100 flex gap-3 shrink-0">
        <button v-if="!showFullSpecs" 
          :disabled="activeDetailTab === 'position' && (!tripHistoryDate || !historyTripCards.length)"
          @click="() => {
            if (activeDetailTab !== 'position') {
              activeDetailTab = (isVehicleWebfleet(selectedVehicle) || (showGpsDeviceHistory && selectedVehicleGpsTrips.length > 0) || (hasAwsCapability && !isVehicleWebfleet(selectedVehicle))) ? 'position' : 'elock';
            } else {
              trackSelectedHistoryTrip();
            }
          }"
          :class="[activeDetailTab === 'position' && (!tripHistoryDate || !historyTripCards.length) ? 'opacity-50 cursor-not-allowed' : 'hover:bg-blue-700 active:scale-[0.98]', 'flex-1 py-4 bg-blue-600 text-white rounded-xl text-[11px] font-black uppercase shadow-lg transition-all tracking-widest']"
        >
          Track History
        </button>
      </div>
    </div>
  </div>
</transition>

        <div class="absolute top-3 right-3 sm:top-4 sm:right-4 z-50 flex flex-col gap-3 items-end">
          <button @click="toggleMapMode" class="h-9 px-4 bg-white shadow-xl rounded-lg border border-slate-200 text-[9px] font-black uppercase text-slate-700 hover:bg-slate-50 transition-all flex items-center gap-2">
            <i class="pi" :class="mapMode === 'street' ? 'pi-images' : 'pi-map'"></i>
            <span>{{ mapMode === 'street' ? 'Satellite' : 'Standard' }}</span>
          </button>
        </div>
      </main>
    </div>
  </div>
</template>

<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800;900&display=swap');

/* Transitions */
.filter-pop-enter-active, .filter-pop-leave-active { transition: all 0.4s cubic-bezier(0.16, 1, 0.3, 1); }
.filter-pop-enter-from, .filter-pop-leave-to { opacity: 0; transform: translateX(-20px); }

.card-pop-enter-active, .card-pop-leave-active { transition: all 0.4s cubic-bezier(0.16, 1, 0.3, 1); }
.card-pop-enter-from, .card-pop-leave-to { opacity: 0; transform: translateX(30px) scale(0.98); }

.animation-slide-up { animation: slideUp 0.3s ease-out; }
@keyframes slideUp { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }

/* Map Markers Styling */
.modern-v-marker {
  background: transparent !important;
  border: none !important;
  box-shadow: none !important;
}

.v-marker-container {
  position: relative;
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.v-pin-pro {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  border: 2px solid #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #ffffff;
  z-index: 2;
  box-shadow: 0 2px 5px rgba(0, 0, 0, 0.2);
  transition: transform 0.2s ease;
}

.v-pin-pro:hover {
  transform: scale(1.12);
}

.v-pulse {
  position: absolute;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  border: 2px solid;
  animation: marker-pulse 1.8s cubic-bezier(0.24, 0, 0.38, 1) infinite;
  opacity: 0;
  pointer-events: none;
}

@keyframes marker-pulse {
  0% {
    transform: scale(0.9);
    opacity: 0.7;
  }
  70% {
    transform: scale(1.8);
    opacity: 0.15;
  }
  100% {
    transform: scale(2.0);
    opacity: 0;
  }
}

/* Shared Component Styles */
.fleet-hover-card { padding: 12px; font-family: 'Inter', sans-serif; background: white; width: 230px; border-radius: 8px; }
.lbl-mini { display: block; font-size: 7.5px; font-weight: 800; color: #94a3b8; letter-spacing: 0.05em; margin-bottom: 2px; text-transform: uppercase; }
.v-id-txt { font-size: 13px; font-weight: 900; color: #1e293b; }

.custom-scrollbar::-webkit-scrollbar { width: 3px; }
.custom-scrollbar::-webkit-scrollbar-thumb { background: #e2e8f0; border-radius: 10px; }
.leaflet-container { font-family: inherit !important; background: #f1f5f9 !important; }

/* MISSION CONTROL HOVER UI */
.fleet-mission-hover {
  width: 280px;
  padding: 16px;
  background: #fffffff4;
  border-radius: 12px;
  box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.1);
  font-family: 'Inter', sans-serif;
}

.hover-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 16px;
}

.source-tag {
  display: block;
  font-size: 8px;
  font-weight: 900;
  color: #8d9cb1;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  margin-bottom: 4px;
}

.vehicle-title {
  margin: 0;
  font-size: 16px;
  font-weight: 900;
  color: #0f172a;
  letter-spacing: -0.02em;
}

.status-indicator {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 4px 8px;
  border-radius: 6px;
  font-size: 9px;
  font-weight: 800;
  text-transform: uppercase;
}

.pulse-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
}

.metrics-dashboard {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 1px;
  background: #f1f5f9;
  border-radius: 8px;
  overflow: hidden;
  margin-bottom: 16px;
}

.metric-box {
  background: white;
  padding: 10px 4px;
  text-align: center;
}

.m-label {
  display: block;
  font-size: 7px;
  font-weight: 800;
  color: #64748b;
  margin-bottom: 4px;
}

.m-value {
  font-size: 12px;
  font-weight: 900;
  color: #1e293b;
}

.m-value small {
  font-size: 8px;
  margin-left: 2px;
  color: #94a3b8;
}

.location-footer {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 16px;
}

.geo-text {
  font-size: 10px;
  font-weight: 600;
  color: #475569;
  line-height: 1.4;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.mission-action-btn {
  width: 100%;
  padding: 10px;
  background: #1e293b;
  color: white;
  border: none;
  border-radius: 8px;
  font-size: 10px;
  font-weight: 900;
  letter-spacing: 0.05em;
  cursor: pointer;
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 8px;
  transition: all 0.2s ease;
}

.mission-action-btn:hover {
  background: #334155;
  transform: translateY(-2px);
}

/* Overriding Leaflet defaults for a clean look */
.leaflet-popup-content-wrapper {
  padding: 0 !important;
  overflow: hidden;
  border-radius: 12px !important;
}
.leaflet-popup-content {
  margin: 0 !important;
}
.leaflet-popup-tip-container {
  display: none;
}
/* LEAFLET MARKERCLUSTER CORE STYLES */
.leaflet-cluster-anim .leaflet-marker-icon, .leaflet-cluster-anim .leaflet-marker-shadow {
  -webkit-transition: -webkit-transform 0.3s ease-out, opacity 0.3s ease-in;
  -moz-transition: -moz-transform 0.3s ease-out, opacity 0.3s ease-in;
  -o-transition: -o-transform 0.3s ease-out, opacity 0.3s ease-in;
  transition: transform 0.3s ease-out, opacity 0.3s ease-in;
}

.leaflet-cluster-spider-leg {
  -webkit-transition: -webkit-stroke-dashoffset 0.3s ease-out, -webkit-stroke-opacity 0.3s ease-in;
  -moz-transition: -moz-stroke-dashoffset 0.3s ease-out, -moz-stroke-opacity 0.3s ease-in;
  -o-transition: -o-stroke-dashoffset 0.3s ease-out, -o-stroke-opacity 0.3s ease-in;
  transition: stroke-dashoffset 0.3s ease-out, stroke-opacity 0.3s ease-in;
}

/* CLUSTER HOVER LIST UI */
.cluster-list-popup .leaflet-popup-content-wrapper {
  background: #1e293b !important;
  padding: 4px !important;
  border-radius: 8px !important;
}

.cluster-hover-list {
  max-height: 220px;
  width: 240px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 1px;
}

.cluster-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 12px;
  background: rgba(255, 255, 255, 0.05);
  cursor: pointer;
  transition: all 0.2s ease;
}

.cluster-item:hover {
  background: rgba(255, 255, 255, 0.15);
}

.item-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}

.item-name {
  color: #f8fafc;
  font-size: 11px;
  font-weight: 800;
  flex-grow: 1;
}

.item-status {
  color: #94a3b8;
  font-size: 9px;
  font-weight: 600;
  text-transform: uppercase;
}

.cluster-item i {
  color: #e0e4e9;
}

.cluster-hover-list::-webkit-scrollbar {
  width: 4px;
}
.cluster-hover-list::-webkit-scrollbar-thumb {
  background: rgba(209, 197, 197, 0.2);
  border-radius: 10px;
}

.custom-cluster-marker {
  background: transparent !important;
  border: none !important;
}
.custom-cluster-marker div {
  width: 40px !important;
  height: 40px !important;
  font-size: 14px !important;
  font-weight: 900 !important;
  background-color: #2563eb !important;
  border: 2px solid #ffffff !important;
  border-radius: 9999px !important;
  display: flex !important;
  align-items: center !important;
  justify-content: center !important;
  color: #ffffff !important;
  box-shadow: 0 4px 12px rgba(37, 99, 235, 0.5) !important;
  cursor: pointer !important;
  transition: transform 0.2s ease, box-shadow 0.2s ease !important;
}
.custom-cluster-marker div:hover {
  transform: scale(1.1) !important;
  box-shadow: 0 6px 16px rgba(37, 99, 235, 0.7) !important;
}
.text-\[9px\].font-black {
  margin-top: 4px !important;
}
.text-\[11px\].font-black { font-size: 11px !important; }
.text-\[9px\].font-bold { font-size: 9px !important; }

.cluster-item .item-name {
  font-size: 12px !important;
}

.cluster-item .item-status {
  font-size: 10px !important;
}

.m-label {
  font-size: 9px !important;
  font-weight: 800;
  color: #64748b;
  text-transform: uppercase;
}

.geo-text {
  font-size: 12px !important;
  font-weight: 600 !important;
  color: #1e293b !important;
  white-space: normal !important;
}

button[class*="text-[8.5px]"] {
  font-size: 11px !important;
}

.text-\[8px\].font-black.text-slate-400.uppercase {
  font-size: 10px !important;
  letter-spacing: 0.1em !important;
}

.text-\[11px\].font-bold.text-slate-700.flex.items-start {
  font-size: 14px !important;
  line-height: 1.5 !important;
}

.font-black.text-slate-800, 
.font-bold.text-slate-400 {
  font-size: 12px !important;
}

.text-slate-500.truncate {
  font-size: 11px !important;
  white-space: normal !important;
}

.text-\[8px\].font-bold.uppercase.text-blue-500 {
  font-size: 10px !important;
  margin-top: 4px !important;
}

.custom-cluster-marker div {
  width: 40px !important;
  height: 40px !important;
  font-size: 14px !important;
  font-weight: 900 !important;
}

.text-\[11px\].font-black { font-size: 11px !important; }
.text-\[9px\].font-bold { font-size: 9px !important; }

section h4 {
  letter-spacing: 0.05em !important;
  color: #0f172a !important;
}

button.text-\[10px\].font-black.uppercase {
  font-size: 9.5px !important;
  color: #64748b;
}

button.text-blue-700 {
  color: #1d4ed8 !important;
}

.text-\[11\.5px\] { font-size: 11.5px !important; }
.text-\[10px\] { font-size: 10px !important; }
.text-\[9px\] { font-size: 9px !important; }

.bg-slate-50\/50 {
  background-color: rgba(248, 250, 252, 0.8) !important;
  border-bottom: 1px solid rgba(226, 232, 240, 0.5);
}

button.text-slate-400 { color: #64748b !important; }
button.text-blue-700 { color: #2563eb !important; border-bottom: 2px solid #2563eb; }

.animation-slide-up {
  animation: slideUp 0.4s cubic-bezier(0.16, 1, 0.3, 1);
}

@keyframes slideUp {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}

.custom-scrollbar::-webkit-scrollbar { width: 3px; }
.custom-scrollbar::-webkit-scrollbar-thumb { background: #e2e8f0; border-radius: 10px; }

.text-\[12px\].font-black { font-size: 12px !important; }
.text-\[9px\].font-bold { font-size: 9px !important; }

.bg-slate-50\/90 {
  background-color: rgba(248, 250, 252, 0.95) !important;
  border-bottom: 1px solid rgba(226, 232, 240, 1);
}

.border-l-2.border-slate-100 {
  border-left: 3px solid #f1f5f9 !important;
}

.group:hover .absolute {
  transform: translateY(-4px);
  box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
}

.animation-slide-up {
  animation: slideUp 0.4s ease-out;
  background-color: #f1f5f9;
}

@keyframes slideUp {
  from { opacity: 0; transform: translateY(12px); }
  to { opacity: 1; transform: translateY(0); }
}

.custom-scrollbar::-webkit-scrollbar { width: 4px; }
.custom-scrollbar::-webkit-scrollbar-thumb { 
  background: #cbd5e1; 
  border-radius: 12px; 
}

.fleet-mission-hover {
  width: 260px; 
  padding: 12px; 
  background: #ffffff;
  border-radius: 10px;
  box-shadow: 0 10px 20px -5px rgba(0, 0, 0, 0.15);
  font-family: 'Inter', sans-serif;
}

.hover-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.source-tag {
  display: block;
  font-size: 7px;
  font-weight: 900;
  color: #94a3b8;
  letter-spacing: 0.05em;
  text-transform: uppercase;
  margin-bottom: 2px;
}

.vehicle-title {
  margin: 0;
  font-weight: 900;
  color: #0f172a;
}

.status-indicator {
  display: flex;
  align-items: center;
  gap: 4px;
  border-radius: 4px;
  font-size: 8px;
  font-weight: 800;
  text-transform: uppercase;
}

.pulse-dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
}

.metrics-dashboard {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  background: #f8fafc;
  border-radius: 6px;
  border: 1px solid #f1f5f9;
}

.metric-box {
  padding: 8px 2px;
  text-align: center;
}

.m-label {
  display: block;
  font-size: 6.5px; 
  font-weight: 800;
  color: #697c96;
  margin-bottom: 2px;
}

.m-value {
  font-size: 11px; 
  font-weight: 900;
  color: #1e293b;
}

.m-value small {
  font-size: 7px;
  margin-left: 1px;
  color: #94a3b8;
}

.geo-text {
  font-weight: 600;
  color: #475569;
}

.mission-action-btn {
  width: 100%;
  background: #1e293b;
  color: white;
  border: none;
  font-weight: 900;
  cursor: pointer;
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 6px;
  transition: all 0.2s ease;
}

.mission-action-btn:hover {
  background: #0f172a;
  transform: translateY(-1px);
}

.v-tandem-marker {
  filter: drop-shadow(0 4px 6px rgba(0, 0, 0, 0.3));
}

.v-tandem-marker:hover .v-pin-tandem {
  box-shadow: 0 0 12px rgba(56, 189, 248, 0.5);
}

.wf-cluster-marker-wrap {
  background: transparent !important;
  border: none !important;
}

.wf-cluster-badge {
  transition: transform 0.2s cubic-bezier(0.34, 1.56, 0.64, 1);
}

.wf-cluster-badge:hover {
  transform: scale(1.12);
  box-shadow: 0 6px 16px rgba(0, 0, 0, 0.5) !important;
}

/* Mobile adaptability: map, side list, detail panels and table/list overflow */
@media (max-width: 640px) {
  .leaflet-container {
    width: 100% !important;
    height: 100% !important;
  }

  .mobile-filter-panel {
    left: 0.75rem !important;
  }

  .card-pop-enter-from,
  .card-pop-leave-to {
    opacity: 0;
    transform: translateY(30px) scale(0.98);
  }

  .filter-pop-enter-from,
  .filter-pop-leave-to {
    opacity: 0;
    transform: translateY(20px);
  }

  .fleet-mission-hover {
    width: min(260px, calc(100vw - 32px)) !important;
  }

  .cluster-hover-list {
    width: min(240px, calc(100vw - 40px));
  }

  table {
    min-width: 640px;
  }

  .overflow-x-auto,
  .custom-scrollbar {
    -webkit-overflow-scrolling: touch;
  }
}

</style>

