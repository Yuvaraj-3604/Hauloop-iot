import { useToast } from 'primevue/usetoast';

export function useToastMessage() {
  const toast = useToast();
  const add = (severity, summary, detail) =>
    toast.add({ severity, summary: detail === undefined ? (severity === 'info' ? 'Info' : summary) : summary, detail: detail === undefined ? summary : detail, life: 3500 });
  return {
    showSuccess: (summary, detail) => add('success', summary, detail),
    showError: (summary, detail) => add('error', summary, detail),
    showInfo: (summary, detail) => add('info', summary, detail),
    showWarn: (summary, detail) => add('warn', summary, detail),
  };
}

export default useToastMessage;
