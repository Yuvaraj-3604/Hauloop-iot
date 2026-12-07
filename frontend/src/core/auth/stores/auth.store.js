// Mock auth store. Login goes to the Python backend (/iot/auth/login) which reads backend/users.json.
// Keeps the fields Fleet Command reads (activeCompany, activeContext...) so production screens work unchanged.
import { defineStore } from 'pinia';
import { apiClient } from '@/core/api/apiClient';

const KEY = 'hauloop_mock_session';
const load = () => { try { return JSON.parse(localStorage.getItem(KEY) || 'null'); } catch { return null; } };

export const useAuthStore = defineStore('auth', {
  state: () => {
    const s = load();
    return { token: s?.token || null, user: s?.user || null };
  },
  getters: {
    isLoggedIn: (s) => !!s.token && !!s.user,
    activeCompany: (s) => s.user?.companies?.[0] || 'Demo Company',
    activeOrganization() { return this.activeCompany; },
    activeCountry: () => 'IN',
    activeContext() { return { company: this.activeCompany, org: this.activeCompany, company_name: this.activeCompany, country: 'IN' }; },
    availableContexts: (s) => (s.user?.companies || []).map(c => ({ company: c, org: c, company_name: c })),
  },
  actions: {
    _persist() { localStorage.setItem(KEY, JSON.stringify({ token: this.token, user: this.user })); },
    async login(username, password) {
      const { data } = await apiClient.post('/iot/auth/login', { username, password });
      this.token = data.token; this.user = data.user; this._persist();
    },
    async refresh() {
      if (!this.token) return;
      try { const { data } = await apiClient.get('/iot/auth/me', { headers: { 'x-token': this.token } }); this.user = data.user; this._persist(); }
      catch { this.logout(); } // backend restarted → session gone → login again
    },
    async updateProfile(p) {
      const { data } = await apiClient.post('/iot/auth/profile', p, { headers: { 'x-token': this.token } });
      this.user = data.user; this._persist();
    },
    async changePassword(current, next) {
      await apiClient.post('/iot/auth/change-password', { current, new: next }, { headers: { 'x-token': this.token } });
    },
    setActiveCompany(c) {
      if (!this.user) return;
      this.user = { ...this.user, companies: [c, ...this.user.companies.filter(x => x !== c)] }; this._persist();
    },
    logout() { this.token = null; this.user = null; localStorage.removeItem(KEY); },
  },
});
