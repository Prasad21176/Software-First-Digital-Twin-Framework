// Load test:  k6 run -e BASE=http://localhost:8000 -e USER=pharmacist -e PASS='YourDemoPassword' loadtest/k6.js
// Scale:      k6 run -e VUS=200 -e DURATION=2m ...      (100,000 concurrent users needs a distributed/cloud k6 run
//             against a horizontally-scaled backend + PostgreSQL/TimescaleDB — not a single laptop with SQLite.)
import http from 'k6/http'
import { check, sleep } from 'k6'

const BASE = __ENV.BASE || 'http://localhost:8000'
export const options = {
  stages: [
    { duration: '20s', target: Number(__ENV.VUS || 20) },
    { duration: __ENV.DURATION || '40s', target: Number(__ENV.VUS || 20) },
    { duration: '10s', target: 0 },
  ],
  thresholds: { http_req_failed: ['rate<0.01'], http_req_duration: ['p(95)<800'] },
}

export function setup() {
  const r = http.post(`${BASE}/api/auth/login`, JSON.stringify({ username: __ENV.USER || 'pharmacist', password: __ENV.PASS }), { headers: { 'Content-Type': 'application/json' } })
  check(r, { 'login ok': (x) => x.status === 200 })
  const token = r.json('access_token')
  const headers = { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' }
  const patients = http.get(`${BASE}/api/patients`, { headers }).json()
  return { headers, ids: patients.map((p) => p.id) }
}

export default function (d) {
  const id = d.ids[Math.floor(Math.random() * d.ids.length)]
  const kind = Math.random() < 0.8 ? 'swallow' : 'random_fraud'
  const sim = http.post(`${BASE}/api/simulate`, JSON.stringify({ patient_id: id, kind }), { headers: d.headers })
  check(sim, { 'simulate 200': (r) => r.status === 200 })
  const pk = http.get(`${BASE}/api/pk/${id}`, { headers: d.headers })
  check(pk, { 'pk 200': (r) => r.status === 200 })
  sleep(1)
}
