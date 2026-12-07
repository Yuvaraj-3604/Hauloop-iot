// Same contract as production apiClient: axios instance, responses keep Frappe's { message } shape.
// Requests go to the Python TCP platform (proxied by Vite to http://localhost:8000).
import axios from 'axios';

export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || '',
  timeout: 30000
});

export default apiClient;
