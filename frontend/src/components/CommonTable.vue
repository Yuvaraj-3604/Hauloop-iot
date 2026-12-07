<template>
  <div class="ct-wrap">
    <div v-if="showRefresh" class="ct-toolbar">
      <span class="ct-title">{{ (title || '').replace(/_/g, ' ') }}</span>
      <button class="ct-refresh" @click="$emit('refresh')"><i class="pi pi-refresh" /></button>
    </div>
    <DataTable
      :value="data"
      :loading="loading"
      :dataKey="dataKey"
      :rowClass="rowClass"
      paginator
      :rows="15"
      :rowsPerPageOptions="[15, 30, 50]"
      scrollable
      scrollHeight="flex"
      size="small"
      stripedRows
      removableSort
      @row-click="(e) => $emit('row-click', e)"
    >
      <Column
        v-for="col in columns"
        :key="col.field"
        :field="col.field"
        :header="col.header"
        :sortable="col.sortable !== false"
        :style="col.style"
      >
        <template #body="slotProps">
          <slot :name="col.field" :data="slotProps.data">{{ fmt(slotProps.data[col.field]) }}</slot>
        </template>
      </Column>
      <template #empty><div class="ct-empty">No records</div></template>
    </DataTable>
  </div>
</template>

<script setup>
import DataTable from 'primevue/datatable';
import Column from 'primevue/column';

defineProps({
  data: { type: Array, default: () => [] },
  columns: { type: Array, default: () => [] },
  loading: Boolean,
  dataKey: { type: String, default: 'name' },
  title: String,
  showRefresh: Boolean,
  showAddAction: Boolean,
  hideTabs: Boolean,
  selectionMode: { default: null },
  rowClass: { type: Function, default: undefined },
});
defineEmits(['row-click', 'refresh']);

const fmt = (v) => (v === null || v === undefined || v === '' ? '—' : v);
</script>

<style scoped>
.ct-wrap { display: flex; flex-direction: column; height: 100%; min-height: 0; }
.ct-toolbar { display: flex; justify-content: space-between; align-items: center; padding: 6px 4px; }
.ct-title { font-size: 12px; font-weight: 600; color: #64748b; }
.ct-refresh { border: 1px solid #e2e8f0; background: #fff; border-radius: 6px; padding: 4px 8px; cursor: pointer; }
.ct-empty { padding: 20px; text-align: center; color: #94a3b8; font-size: 12px; }
</style>
