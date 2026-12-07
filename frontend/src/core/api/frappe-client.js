import { apiClient } from './apiClient';

const frappeClient = {
  async getList(doctype, { fields = ['name'], filters = [], limit_page_length = 20, order_by } = {}) {
    const res = await apiClient.get('/api/method/frappe.client.get_list', {
      params: { doctype, fields: JSON.stringify(fields), filters: JSON.stringify(filters), limit_page_length, order_by }
    });
    return res.data?.message || [];
  }
};

export default frappeClient;
