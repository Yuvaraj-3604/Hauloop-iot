// Device service for the TCP mock platform.
// Calls ONLY the new Python endpoints under /iot/fleeta/* — no production APIs, no production data.
import { apiClient } from '@/core/api/apiClient';

const B = '/iot/fleeta';
const get = async (url: string, params?: any) => (await apiClient.get(B + url, { params })).data;
const post = async (url: string, body: any = {}) => (await apiClient.post(B + url, body)).data;

export const deviceService = {
  // ── Reads ────────────────────────────────────────────────
  getAllFleetDevices: () => get('/devices'),
  getFleetSummary: () => get('/summary'),
  getVehiclesWithDevices: () => get('/vehicles-with-devices'),
  getVehiclesList: () => get('/vehicles'),
  getVehicleDevices: (vehicle: string) => get(`/vehicles/${encodeURIComponent(vehicle)}/devices`),
  getRecentAlerts: (limit = 5) => get('/recent-alerts', { limit }),
  getLatestTelemetryBatch: () => get('/telemetry-batch'),
  getDeviceShadow: (imei: string) => get(`/shadow/${encodeURIComponent(imei)}`),
  getDeviceHistory: (imei: string, limit = 50, offset = 0, _force = false) =>
    get(`/history/${encodeURIComponent(imei)}`, { limit, offset }),
  getAddDeviceOptions: () => get('/options'),

  // ── Device writes ────────────────────────────────────────
  addFleetDevice: (payload: any) => post('/devices', payload),
  assignDeviceVehicle: (name: string, vehicle: string) => post(`/devices/${encodeURIComponent(name)}/assign`, { vehicle }),
  changeLifecycleState: (name: string, state: string) => post(`/devices/${encodeURIComponent(name)}/lifecycle`, { state }),
  deactivateDevice: (name: string, _reason?: string) => post(`/devices/${encodeURIComponent(name)}/deactivate`),
  reactivateDevice: (name: string) => post(`/devices/${encodeURIComponent(name)}/reactivate`),
  deleteDevice: async (name: string) => (await apiClient.delete(`${B}/devices/${encodeURIComponent(name)}`)).data,
  provisionFleetDevice: (name: string) => post(`/devices/${encodeURIComponent(name)}/provision`),
  triggerHealthCheck: (name: string) => post(`/devices/${encodeURIComponent(name)}/health-check`),
  dispatchCommand: (imei: string, command: string, params?: any) => post('/command', { imei, command, params }),
  syncElockConnectivity: async () => ({ ok: true }),
  recordVehicleDeviceMapping: async (..._args: any[]) => ({ ok: true }),

  // ── TPMS tyre mapping (mock) ─────────────────────────────
  getVehicleTirePositionMap: (vehicle: string) => get(`/vehicles/${encodeURIComponent(vehicle)}/tire-positions`),
  findTireByAttachedDevice: async (_name: string) => null,
  setTireAttachedDevice: async (_tire: string, _device: string) => ({ ok: true }),

  // ── Bulk import ──────────────────────────────────────────
  uploadFile: async (file: File) => {
    const fd = new FormData();
    fd.append('file', file);
    const res = await apiClient.post(`${B}/upload`, fd);
    return res.data.file_url as string;
  },
  createBulkUpload: async (fileUrl: string) => (await post('/bulk-upload', { file_url: fileUrl })).name as string,
  getBulkUploadHistory: () => get('/bulk-upload'),
  getBulkUploadDetails: async (_name: string) => [],
  downloadBulkTemplate: async () => {
    const XLSX = await import('xlsx');
    const ws = XLSX.utils.aoa_to_sheet([
      ['imei', 'device_type_key', 'company', 'vehicle'],
      ['352093081230001', 'gps', 'Demo Company', ''],
      ['868120300000201', 'lock', 'Demo Company', ''],
      ['862798050000301', 'cam', 'Demo Company', ''],
      ['357544370000401', 'can', 'Demo Company', ''],
    ]);
    const wb = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(wb, ws, 'Devices');
    XLSX.writeFile(wb, 'device_bulk_template.xlsx');
  },
  extractFileText: async (file: File) => await file.text(),

  // ── AWS IoT (not used in TCP mock — return empty/no-op) ──
  getAwsDevices: async () => [],
  importAwsDevice: async (_p: any) => ({ ok: true }),
  bulkImportAwsDevices: async (_company?: string) => ({ imported: [], errors: [] }),
  getDeviceCertificate: async (imei: string) => ({ certificate_arn: `arn:mock:cert/${imei}`, certificate_pem: '-----MOCK CERTIFICATE-----', _raw: {} }),
  listIotPolicies: async () => [{ policyName: 'MockFleetPolicy' }],
  attachCertificatePolicy: async (..._a: any[]) => ({ ok: true }),

  // ── Assistant chat (local mock reply) ────────────────────
  getOrCreateChatSession: async (_saved?: string) => ({ session_id: null, messages: [] }),
  sendChatMessage: async (messages: { role: string; content: string }[], sessionId?: string) => ({
    session_id: sessionId || 'mock-session',
    text: `Mock assistant (TCP demo): received "${messages[messages.length - 1]?.content ?? ''}". AI backend is not connected in this build.`,
  }),
};

export default deviceService;
