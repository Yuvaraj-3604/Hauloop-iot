// Loads dummy dashboard data from the mock backend (/iot/dash/<name>) and refreshes it.
import { onMounted, onUnmounted, ref } from 'vue';
import { apiClient } from '@/core/api/apiClient';

export function useDash(name, intervalMs = 30000) {
  const data = ref(null);
  const loading = ref(true);
  let t = null;
  const load = async () => {
    try { data.value = (await apiClient.get(`/iot/dash/${name}`)).data; } catch (e) { console.error(e); }
    loading.value = false;
  };
  onMounted(() => { load(); if (intervalMs) t = setInterval(load, intervalMs); });
  onUnmounted(() => t && clearInterval(t));
  return { data, loading, load };
}

// Amounts are intentionally hidden in the mock build (template only, no money values shown).
export const inr = (_v) => '₹ —';
