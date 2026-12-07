<template>
  <div class="dob-page">
    <div class="dob-wrap">

      <!-- Header -->
      <div class="dob-header">
        <div class="dob-header-left">
          <span class="dob-header-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" width="20" height="20">
              <path d="M3 7V5a2 2 0 0 1 2-2h2"/><path d="M17 3h2a2 2 0 0 1 2 2v2"/>
              <path d="M21 17v2a2 2 0 0 1-2 2h-2"/><path d="M7 21H5a2 2 0 0 1-2-2v-2"/><path d="M7 12h10"/>
            </svg>
          </span>
          <div>
            <div class="dob-title">Add Devices</div>
            <div class="dob-subtitle">Register hardware into inventory, one at a time or by the batch.</div>
          </div>
        </div>

        <div class="dob-header-right">
          <button class="dob-back" @click="goBack">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" width="13" height="13"><line x1="19" y1="12" x2="5" y2="12"/><polyline points="12 19 5 12 12 5"/></svg>
            Back to Dashboard
          </button>

          <!-- Individual is the default view, so there's no need for a two-way tab
               pair — just one button to switch into Bulk Import (and back). -->
          <button class="dob-mode-toggle" @click="mode = mode === 'individual' ? 'bulk' : 'individual'">
            <template v-if="mode === 'individual'">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" width="14" height="14">
                <path d="M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2z"/>
                <path d="M14 2v5a1 1 0 0 0 1 1h5"/><path d="M8 13h2"/><path d="M14 13h2"/><path d="M8 17h2"/><path d="M14 17h2"/>
              </svg>
              Bulk Import
            </template>
            <template v-else>
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" width="14" height="14">
                <path d="M3 7V5a2 2 0 0 1 2-2h2"/><path d="M17 3h2a2 2 0 0 1 2 2v2"/>
                <path d="M21 17v2a2 2 0 0 1-2 2h-2"/><path d="M7 21H5a2 2 0 0 1-2-2v-2"/><path d="M7 12h10"/>
              </svg>
              Individual
            </template>
          </button>
        </div>
      </div>

      <!-- ============== Individual panel ============== -->
      <div v-show="mode === 'individual'" class="dob-panel">
        <div v-if="optionsLoading" class="dob-loading">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18" style="animation:dob-spin .8s linear infinite"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
          Loading form options…
        </div>

        <template v-else>
          <div class="dob-field-label" style="margin-bottom:9px">Device Model (M2)</div>
          <div class="dob-type-chips">
            <button
              v-for="dt in deviceTypes" :key="dt.name"
              class="dob-chip" :class="{ active: form.device_type === dt.name }"
              @click="selectType(dt)"
            >
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" width="13" height="13" v-html="deviceTypeIcon(dt.device_type_key)"></svg>
              <span>{{ dt.model || dt.device_type_name }}</span>
              <span v-if="dt.profile_code" style="font-size:10px;opacity:.75;font-family:monospace">({{ dt.profile_code }})</span>
            </button>
            <div v-if="!deviceTypes.length" class="dob-empty-note">No device models configured.</div>
          </div>

          <div class="dob-grid">
            <div class="dob-form-col">
              <div class="dob-row-2">
                <div>
                  <div class="dob-field-label">Company <span class="dob-req">*</span></div>
                  <select v-model="form.company" class="dob-input">
                    <option value="">— Select Company —</option>
                    <option v-for="c in companies" :key="c.name" :value="c.name">{{ c.name_field || c.name }}</option>
                  </select>
                </div>
                <div>
                  <div class="dob-field-label">Serial / IMEI <span class="dob-req">*</span></div>
                  <input v-model="form.imei" placeholder="15-digit IMEI" maxlength="15" class="dob-input" />
                </div>
              </div>

              <div
                class="dob-assign-row"
                @click="form.assignNow = !form.assignNow"
              >
                <div>
                  <div class="dob-assign-title">Assign to a vehicle now</div>
                  <div class="dob-assign-sub">Otherwise it lands in inventory as Unassigned</div>
                </div>
                <span class="dob-toggle-track" :class="{ on: form.assignNow }">
                  <span class="dob-toggle-thumb"></span>
                </span>
              </div>

              <div class="dob-vehicle-pick" :class="{ open: form.assignNow }">
                <div class="dob-field-label">Vehicle</div>
                <select v-model="form.vehicle" class="dob-input" @click.stop>
                  <option value="">— Spare Pool —</option>
                  <option v-for="v in vehicles" :key="v.name" :value="v.name">{{ v.registration_no }} · {{ v.label }}</option>
                </select>
              </div>

              <div class="dob-provision-strip">
                <button class="dob-provision-opt" :class="{ active: !form.provisionAws }" @click="form.provisionAws = false">
                  <div class="dob-provision-dot"></div>
                  <div>
                    <div class="dob-provision-title">Add to App only</div>
                    <div class="dob-provision-desc">Register in database · Provision to AWS later</div>
                  </div>
                </button>
                <button class="dob-provision-opt" :class="{ active: form.provisionAws }" @click="form.provisionAws = true">
                  <div class="dob-provision-dot"></div>
                  <div>
                    <div class="dob-provision-title">Add &amp; Provision to AWS</div>
                    <div class="dob-provision-desc">Register + generate X.509 cert in AWS IoT Core</div>
                  </div>
                </button>
              </div>
            </div>

            <div class="dob-preview-col">
              <div class="dob-preview-label">Inventory preview</div>
              <div class="dob-preview-card">
                <div class="dob-preview-top">
                  <span class="dob-preview-icon">
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" width="17" height="17" v-html="deviceTypeIcon(form.device_type_key)"></svg>
                  </span>
                  <div class="dob-preview-info">
                    <div class="dob-preview-name-row">
                      <span class="dob-preview-name">{{ previewTypeLabel }}</span>
                    </div>
                    <div v-if="selectedModel?.profile_code" style="font-size:11px;font-family:monospace;color:#64748b;margin-top:2px">
                      Profile: {{ selectedModel.profile_code }}
                    </div>
                    <div class="dob-preview-imei">{{ form.imei || 'Serial / IMEI' }}</div>
                  </div>
                </div>
                <div v-if="selectedModel?.capabilities?.length" style="display:flex;flex-wrap:wrap;gap:4px;margin-top:8px">
                  <span
                    v-for="cap in selectedModel.capabilities"
                    :key="cap"
                    style="font-size:10px;padding:2px 7px;border-radius:999px;background:#eef2ff;color:#3730a3;font-weight:600"
                  >{{ cap }}</span>
                </div>
                <div class="dob-preview-badge-row">
                  <span class="dob-preview-badge" :class="{ assigned: form.assignNow && form.vehicle }">
                    {{ form.assignNow && form.vehicle ? ('Assigned · ' + form.vehicle) : 'Unassigned' }}
                  </span>
                </div>
              </div>
              <div class="dob-preview-hint">Live preview — updates as you fill the form.</div>

              <div style="flex:1"></div>

              <button class="dob-register-btn" :disabled="!canRegister" @click="register">
                <svg v-if="submitting" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14" style="animation:dob-spin .8s linear infinite"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
                <template v-else>
                  <span style="font-size:16px;font-weight:700;line-height:1">+</span>
                  {{ form.provisionAws ? 'Add & Provision' : 'Register Device' }}
                </template>
              </button>
            </div>
          </div>
        </template>
      </div>

      <!-- ============== Bulk import panel ============== -->
      <div v-show="mode === 'bulk'" class="dob-panel dob-panel--bulk">
        <div v-if="!bulkDone" class="dob-bulk-body">
          <div
            class="dob-dropzone"
            :class="{ dragover: bulkDragging }"
            @click="fileInput?.click()"
            @dragover.prevent="bulkDragging = true"
            @dragleave.prevent="bulkDragging = false"
            @drop.prevent="onBulkDrop"
          >
            <span class="dob-dropzone-icon">CSV</span>
            <div class="dob-dropzone-title">{{ bulkFile ? bulkFile.name : 'Drop an Excel file here, or click to browse' }}</div>
            <div class="dob-dropzone-sub">
              Excel (.xlsx) only · <a href="#" @click.stop.prevent="downloadTemplate">download template</a>
            </div>
            <input ref="fileInput" type="file" accept=".xlsx" style="display:none" @change="onBulkFileChange" />
          </div>

          <div v-if="bulkFileError" class="dob-bulk-error">{{ bulkFileError }}</div>

          <div class="dob-bulk-actions">
            <button class="dob-register-btn" style="width:220px" :disabled="!bulkFile || bulkRunning" @click="runBulkImport">
              <svg v-if="bulkRunning" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14" style="animation:dob-spin .8s linear infinite"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-.02-7.5"/></svg>
              <template v-else>Import Devices</template>
            </button>
          </div>
        </div>

        <div v-else class="dob-bulk-done">
          <span class="dob-preview-icon" style="width:56px;height:56px;border-radius:14px">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" width="26" height="26"><polyline points="20 6 9 17 4 12"/></svg>
          </span>
          <div class="dob-dropzone-title">Import queued</div>
          <div class="dob-dropzone-sub">Batch {{ bulkBatchId }} is processing in the background.</div>
        </div>
      </div>

    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { deviceService } from '@/domains/fleeta/services/device.service';
import { useToastMessage } from '@/composables/useToastMessage';

const router = useRouter();
const { showSuccess, showError } = useToastMessage();

const mode = ref<'individual' | 'bulk'>('individual');

function goBack() {
  router.push('/fleeta/dashboard');
}

// ── Options ──────────────────────────────────────────────────
const companies = ref<any[]>([]);
const deviceTypes = ref<any[]>([]);
const vehicles = ref<any[]>([]);
const optionsLoading = ref(true);

onMounted(async () => {
  try {
    const [opts, vehicleList] = await Promise.all([
      deviceService.getAddDeviceOptions(),
      deviceService.getVehiclesList(),
    ]);
    companies.value = opts.companies || [];
    deviceTypes.value = opts.device_types || [];
    vehicles.value = vehicleList || [];
  } catch {
    showError('Load failed', 'Could not load form options. Check your connection.');
  } finally {
    optionsLoading.value = false;
  }
});

// ── Device type icons (inline, no external icon-library dependency) ──
const TYPE_ICON_SVG: Record<string, string> = {
  gps: '<path d="M4 10a7.31 7.31 0 0 0 10 10Z"/><path d="m9 15 3-3"/><path d="M17 13a6 6 0 0 0-6-6"/><path d="M21 13A10 10 0 0 0 11 3"/>',
  fuel: '<path d="M14 13h2a2 2 0 0 1 2 2v2a2 2 0 0 0 4 0v-6.998a2 2 0 0 0-.59-1.42L18 5"/><path d="M14 21V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v16"/><path d="M2 21h13"/><path d="M3 9h11"/>',
  obd: '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="8" y="8" width="8" height="8" rx="1"/>',
  can: '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="8" y="8" width="8" height="8" rx="1"/>',
  cam: '<path d="m16 13 5.223 3.482a.5.5 0 0 0 .777-.416V7.87a.5.5 0 0 0-.752-.432L16 10.5"/><rect x="2" y="6" width="14" height="12" rx="2"/>',
  lock: '<rect width="18" height="11" x="3" y="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
};
function deviceTypeIcon(key: string) {
  return TYPE_ICON_SVG[key] || TYPE_ICON_SVG.obd;
}

// ── Individual form ──────────────────────────────────────────
const form = ref({
  device_type: '',
  device_type_key: '',
  company: '',
  imei: '',
  vehicle: '',
  assignNow: false,
  provisionAws: false,
});

function selectType(dt: any) {
  form.value.device_type = dt.name;
  form.value.device_type_key = dt.device_type_key;
}

const selectedModel = computed(() =>
  deviceTypes.value.find(d => d.name === form.value.device_type) || null
);

const previewTypeLabel = computed(() =>
  selectedModel.value?.model || selectedModel.value?.device_type_name || 'Select a device model'
);

const canRegister = computed(() =>
  !!form.value.imei.trim() && !!form.value.device_type && !!form.value.company && !submitting.value
);

const submitting = ref(false);

async function register() {
  if (!canRegister.value) return;
  submitting.value = true;
  try {
    const result = await deviceService.addFleetDevice({
      imei: form.value.imei.trim(),
      device_type_key: form.value.device_type_key,
      device_type: form.value.device_type,
      company: form.value.company,
      vehicle: form.value.assignNow ? (form.value.vehicle || undefined) : undefined,
      skip_provision: !form.value.provisionAws,
    });
    if (form.value.provisionAws && result.provisioned) {
      showSuccess('Device provisioned', `${form.value.imei} registered & provisioned in AWS IoT (${result.aws_thing}).`);
    } else if (form.value.provisionAws) {
      showSuccess('Device registered', result.message ?? `${form.value.imei} registered. AWS provisioning may be pending.`);
    } else {
      showSuccess('Device added', `${form.value.imei} added to the application.`);
    }
    router.push('/fleeta/dashboard');
  } catch (err: any) {
    const msg = err?.response?.data?.exception ?? err?.response?.data?._server_messages ?? 'Check the IMEI and try again.';
    showError('Registration failed', String(msg).replace(/<[^>]+>/g, '').slice(0, 200));
  } finally {
    submitting.value = false;
  }
}

// ── Bulk import ──────────────────────────────────────────────
const fileInput = ref<HTMLInputElement | null>(null);
const bulkFile = ref<File | null>(null);
const bulkFileError = ref('');
const bulkDragging = ref(false);
const bulkRunning = ref(false);
const bulkDone = ref(false);
const bulkBatchId = ref('');

function downloadTemplate() {
  deviceService.downloadBulkTemplate();
}

function pickBulkFile(file: File | undefined | null) {
  bulkFileError.value = '';
  bulkFile.value = null;
  if (!file) return;
  if (!file.name.toLowerCase().endsWith('.xlsx')) {
    bulkFileError.value = 'Please upload an Excel (.xlsx) file. Use "download template" to get the correct format.';
    return;
  }
  bulkFile.value = file;
}

function onBulkFileChange(e: Event) {
  pickBulkFile((e.target as HTMLInputElement).files?.[0]);
}

function onBulkDrop(e: DragEvent) {
  bulkDragging.value = false;
  pickBulkFile(e.dataTransfer?.files?.[0]);
}

async function runBulkImport() {
  if (!bulkFile.value) return;
  bulkRunning.value = true;
  bulkFileError.value = '';
  try {
    const XLSX = await import('xlsx');
    const buffer = await bulkFile.value.arrayBuffer();
    const wb = XLSX.read(buffer, { type: 'array' });
    const ws = wb.Sheets[wb.SheetNames[0]];
    const rows: any[][] = XLSX.utils.sheet_to_json(ws, { header: 1, defval: '' });
    if (!rows.length || !rows[0]?.length) {
      bulkFileError.value = 'The file has no data. Please use the template and fill in device rows.';
      return;
    }
    const headers = (rows[0] as string[]).map(h => String(h).trim().toLowerCase());
    const requiredCols = ['imei', 'device_type_key', 'company'];
    const missingCols = requiredCols.filter(c => !headers.includes(c));
    if (missingCols.length) {
      bulkFileError.value = `Missing required columns: ${missingCols.join(', ')}. Please download the template again.`;
      return;
    }
    const dataRows = rows.slice(1).filter((r: any[]) => r.some((c: any) => c !== '' && c != null));
    if (!dataRows.length) {
      bulkFileError.value = 'The file has no data rows. Please add at least one device.';
      return;
    }
    const imeiIdx = headers.indexOf('imei');
    const typeKeyIdx = headers.indexOf('device_type_key');
    const companyIdx = headers.indexOf('company');
    const validTypeKeys = ['gps', 'obd', 'can', 'cam', 'lock', 'fuel'];
    const rowErrors: string[] = [];
    dataRows.forEach((row: any[], i: number) => {
      const rowNum = i + 2;
      const imei = String(row[imeiIdx] ?? '').replace(/\.0$/, '').trim();
      const typeKey = String(row[typeKeyIdx] ?? '').trim().toLowerCase();
      const company = String(row[companyIdx] ?? '').trim();
      if (!imei) rowErrors.push(`Row ${rowNum}: IMEI is required`);
      else if (!/^\d{15}$/.test(imei)) rowErrors.push(`Row ${rowNum}: IMEI "${imei}" must be exactly 15 digits`);
      if (!typeKey) rowErrors.push(`Row ${rowNum}: device_type_key is required`);
      else if (!validTypeKeys.includes(typeKey)) rowErrors.push(`Row ${rowNum}: device_type_key "${typeKey}" must be one of: ${validTypeKeys.join(', ')}`);
      if (!company) rowErrors.push(`Row ${rowNum}: company is required`);
    });
    if (rowErrors.length) {
      bulkFileError.value = rowErrors.join('\n');
      return;
    }

    const fileUrl = await deviceService.uploadFile(bulkFile.value);
    const batchName = await deviceService.createBulkUpload(fileUrl);
    bulkBatchId.value = batchName;
    bulkDone.value = true;
    showSuccess('Bulk import started', `${dataRows.length} device row${dataRows.length === 1 ? '' : 's'} queued for import.`);
    setTimeout(() => router.push('/fleeta/dashboard'), 1600);
  } catch (e: any) {
    bulkFileError.value = e?.response?.data?.exception ?? e?.message ?? 'Upload failed. Please try again.';
  } finally {
    bulkRunning.value = false;
  }
}
</script>

<style scoped>
@keyframes dob-spin { to { transform: rotate(360deg); } }

.dob-page {
  background: #eef1f5;
  min-height: 100vh;
  padding: 26px 30px 70px;
  color: #2a2f3a;
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
  overflow-y: auto;
  flex: 1;
}
.dob-wrap { max-width: 1180px; margin: 0 auto; }

/* Header */
.dob-header {
  display: flex; align-items: flex-end; justify-content: space-between;
  gap: 20px; margin-bottom: 20px; flex-wrap: wrap;
}
.dob-header-left { display: flex; align-items: center; gap: 12px; }
.dob-header-icon {
  display: inline-flex; align-items: center; justify-content: center;
  width: 38px; height: 38px; border-radius: 10px; background: #fdeceb; color: #e5342a; flex-shrink: 0;
}
.dob-title { font-size: 21px; font-weight: 700; color: #232833; line-height: 1.15; }
.dob-subtitle { font-size: 12.5px; color: #6b7482; margin-top: 2px; }

.dob-header-right { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.dob-back {
  display: inline-flex; align-items: center; gap: 6px;
  font-family: inherit; font-size: 12.5px; font-weight: 600; color: #6b7482;
  background: #fff; border: 1px solid #e0e4ea; border-radius: 10px; padding: 9px 13px; cursor: pointer;
  transition: .15s;
}
.dob-back:hover { color: #232833; border-color: #c8cdd6; }

.dob-mode-toggle {
  display: inline-flex; align-items: center; gap: 7px;
  font-family: inherit; font-size: 12.5px; font-weight: 700; color: #fff;
  background: #e5342a; border: none; border-radius: 10px; padding: 9px 16px; cursor: pointer;
  box-shadow: 0 3px 10px rgba(229,52,42,.28); transition: .15s;
}
.dob-mode-toggle:hover { background: #cc2e25; }

/* Panel — sized to its own content; Bulk Import gets a taller minimum via
   .dob-panel--bulk so the dropzone has room, without forcing the (usually
   shorter) Individual form to stretch and leave a big gap before the button. */
.dob-panel {
  background: #fff; border: 1px solid #e6e9ee; border-radius: 16px;
  padding: 22px 24px 20px; box-shadow: 0 1px 2px rgba(20,30,50,.04);
  display: flex; flex-direction: column;
}
.dob-panel--bulk { min-height: 420px; }
.dob-loading {
  display: flex; align-items: center; gap: 10px; color: #6b7482; font-size: 13px;
  padding: 40px 0; justify-content: center;
}

.dob-field-label { font-size: 11.5px; font-weight: 600; color: #3d4757; margin-bottom: 6px; }
.dob-req { color: #e5342a; }
.dob-empty-note { font-size: 12px; color: #9aa4b2; }

.dob-type-chips { display: flex; gap: 7px; flex-wrap: wrap; margin-bottom: 16px; }
.dob-chip {
  display: inline-flex; align-items: center; gap: 6px; font-family: inherit;
  font-size: 11.5px; font-weight: 600; padding: 7px 11px; border-radius: 20px; cursor: pointer;
  transition: .15s; white-space: nowrap; flex-shrink: 0;
  border: 1px solid #e0e4ea; background: #fff; color: #6b7482;
}
.dob-chip.active { border-color: #232833; background: #232833; color: #fff; }

.dob-grid { display: grid; grid-template-columns: 1fr 300px; gap: 22px; align-items: start; flex: 1; min-height: 0; }
.dob-form-col { overflow-y: auto; padding-right: 6px; }
.dob-row-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-bottom: 14px; }

.dob-input {
  width: 100%; font-family: inherit; font-size: 12.5px; color: #2a2f3a;
  padding: 9px 11px; border: 1px solid #dfe3ea; border-radius: 9px; background: #fff; outline: none;
  transition: border-color .15s;
}
.dob-input:focus { border-color: #e5342a; }

.dob-assign-row {
  display: flex; align-items: center; justify-content: space-between;
  padding: 12px 14px; background: #f8f9fb; border: 1px solid #ecEEf2; border-radius: 10px;
  margin-top: 6px; cursor: pointer;
}
.dob-assign-title { font-size: 12.5px; font-weight: 600; color: #232833; }
.dob-assign-sub { font-size: 10.5px; color: #9aa4b2; margin-top: 1px; }
.dob-toggle-track {
  width: 38px; height: 22px; border-radius: 20px; position: relative; display: inline-block;
  flex-shrink: 0; transition: background .2s; background: #dcdfe6;
}
.dob-toggle-track.on { background: #e5342a; }
.dob-toggle-thumb {
  position: absolute; top: 2px; left: 2px; width: 18px; height: 18px; border-radius: 50%;
  background: #fff; box-shadow: 0 1px 2px rgba(0,0,0,.2); transition: left .2s;
}
.dob-toggle-track.on .dob-toggle-thumb { left: 18px; }

.dob-vehicle-pick {
  margin-top: 0; max-height: 0; opacity: 0; overflow: hidden;
  transition: max-height .22s ease, opacity .2s ease, margin-top .22s ease;
}
.dob-vehicle-pick.open { margin-top: 10px; max-height: 90px; opacity: 1; }

.dob-provision-strip { display: flex; flex-direction: column; gap: 8px; margin-top: 16px; }
.dob-provision-opt {
  display: flex; align-items: center; gap: 10px; text-align: left;
  padding: 10px 12px; border: 1px solid #e6e9ee; border-radius: 10px; background: #fff; cursor: pointer;
  font-family: inherit; transition: .15s;
}
.dob-provision-opt.active { border-color: #e5342a; background: #fdf6f5; }
.dob-provision-dot {
  width: 10px; height: 10px; border-radius: 50%; border: 1.5px solid #cfd6e0; flex-shrink: 0;
}
.dob-provision-opt.active .dob-provision-dot { border-color: #e5342a; background: #e5342a; }
.dob-provision-title { font-size: 12px; font-weight: 600; color: #232833; }
.dob-provision-desc { font-size: 10.5px; color: #9aa4b2; margin-top: 1px; }

.dob-preview-col { display: flex; flex-direction: column; height: 100%; }
.dob-preview-label {
  font-size: 11px; font-weight: 700; letter-spacing: .4px; color: #9aa4b2;
  text-transform: uppercase; margin-bottom: 9px;
}
.dob-preview-card {
  border: 1.5px dashed #cfd6e0; border-radius: 11px; padding: 12px; background: #fafbfc; transition: border-color .2s;
}
.dob-preview-top { display: flex; align-items: center; gap: 11px; }
.dob-preview-icon {
  display: inline-flex; align-items: center; justify-content: center; width: 38px; height: 38px;
  border-radius: 10px; background: #eef1f6; color: #3d4757; flex-shrink: 0;
}
.dob-preview-info { min-width: 0; flex: 1; }
.dob-preview-name { font-size: 13px; font-weight: 600; color: #232833; white-space: nowrap; }
.dob-preview-imei { font-size: 11.5px; color: #6b7482; margin-top: 3px; font-variant-numeric: tabular-nums; }
.dob-preview-badge-row { display: flex; justify-content: flex-end; margin-top: 9px; }
.dob-preview-badge {
  font-size: 9.5px; font-weight: 600; padding: 3px 8px; border-radius: 20px;
  background: #e6effd; color: #2563eb;
}
.dob-preview-badge.assigned { background: #e7f6ee; color: #137a3d; }
.dob-preview-hint { font-size: 10.5px; color: #9aa4b2; margin-top: 9px; line-height: 1.5; }

.dob-register-btn {
  width: 100%; font-family: inherit; font-size: 13px; font-weight: 700; color: #fff;
  border: none; border-radius: 10px; padding: 12px 0; display: flex; align-items: center;
  justify-content: center; gap: 8px; transition: .15s; margin-top: 14px;
  background: #e5342a; cursor: pointer; box-shadow: 0 4px 12px rgba(229,52,42,.25);
}
.dob-register-btn:disabled { background: #e7c3c0; cursor: not-allowed; box-shadow: none; }

/* Bulk import */
.dob-bulk-body { flex: 1; display: flex; flex-direction: column; }
.dob-dropzone {
  flex: 1; border: 1.5px dashed #cfd6e0; border-radius: 14px; display: flex; flex-direction: column;
  align-items: center; justify-content: center; gap: 12px; color: #9aa4b2; cursor: pointer;
  transition: border-color .15s, background .15s; min-height: 260px;
}
.dob-dropzone.dragover, .dob-dropzone:hover { border-color: #e5342a; background: #fdf6f5; }
.dob-dropzone-icon {
  display: inline-flex; align-items: center; justify-content: center; width: 56px; height: 56px;
  border-radius: 14px; background: #fdeceb; color: #e5342a; font-size: 13px; font-weight: 800; letter-spacing: .3px;
}
.dob-dropzone-title { font-size: 14.5px; font-weight: 600; color: #232833; }
.dob-dropzone-sub { font-size: 11.5px; color: #9aa4b2; }
.dob-dropzone-sub a { color: #e5342a; font-weight: 600; }
.dob-bulk-error {
  margin-top: 12px; font-size: 12px; color: #c92018; background: #fdf1f0; border: 1px solid #f0a79f;
  border-radius: 8px; padding: 10px 12px; white-space: pre-wrap;
}
.dob-bulk-actions { display: flex; justify-content: flex-end; margin-top: 16px; }
.dob-bulk-done {
  flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 10px;
}
.dob-bulk-done .dob-preview-icon { background: #e7f6ee; color: #16a34a; }
</style>
