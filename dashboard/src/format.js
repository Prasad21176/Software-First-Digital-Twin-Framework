export const pct = (v, d = 1) => (v == null ? '—' : `${(v * 100).toFixed(d)}%`)
export const short = (h) => (h ? `${h.slice(0, 8)}…${h.slice(-6)}` : '')
export const timeOf = (iso) => (iso ? new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' }) : '—')
export const label = (s) => s.replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase())
export const SENSOR_UNITS = {
  accelerometer: 'g', gyroscope: '°/s', temperature: '°C Δ', pressure: 'Pa', humidity: '% Δ',
}
