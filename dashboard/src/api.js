// Tiny API client. The JWT is kept in memory only (not localStorage) to limit XSS exposure;
// the trade-off is that a page reload signs you out.
const BASE = import.meta.env.VITE_API_URL || ''
let token = null

export const setToken = (t) => { token = t }

async function request(path, { method = 'GET', body, params } = {}) {
  const qs = params ? '?' + new URLSearchParams(params).toString() : ''
  const res = await fetch(`${BASE}/api${path}${qs}`, {
    method,
    headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(data.detail ? (typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail)) : `HTTP ${res.status}`)
  return data
}

export const api = {
  login: (username, password) => request('/auth/login', { method: 'POST', body: { username, password } }),
  patients: () => request('/patients'),
  simulate: (patient_id, kind, drift = 0) => request('/simulate', { method: 'POST', body: { patient_id, kind, drift } }),
  device: (patient_id) => request(`/device/${patient_id}`),
  resetDevice: (patient_id) => request(`/device/${patient_id}/reset`, { method: 'POST' }),
  events: (patient_id) => request('/events', { params: { patient_id, limit: 12 } }),
  pk: (patient_id, meal) => request(`/pk/${patient_id}`, { params: { meal } }),
  twin: (meal, seed) => request('/twin', { params: { meal, seed } }),
  alerts: () => request('/alerts'),
  audit: () => request('/audit', { params: { limit: 40 } }),
  auditVerify: () => request('/audit/verify'),
  privacy: () => request('/privacy'),
  stats: () => request('/stats/adherence'),
  modelInfo: () => request('/model/info'),
}
