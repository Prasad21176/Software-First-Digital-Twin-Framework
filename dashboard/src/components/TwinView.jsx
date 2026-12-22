import { useEffect, useRef, useState } from 'react'
import * as d3 from 'd3'
import { api } from '../api'
import { label } from '../format'
import { Icon } from './Icons'

const SEG = [
  { id: 'oesophagus', start: 0, len: 25, color: '#0284C7' },
  { id: 'stomach', start: 25, len: 20, color: '#DC2626' },
  { id: 'small_intestine', start: 45, len: 600, color: '#0D9488' },
  { id: 'colon', start: 645, len: 150, color: '#4F46E5' },
]
const MEALS = [['fasted', 'Fasted'], ['light_meal', 'Light meal'], ['high_fat_meal', 'High-fat meal']]
// Schematic widths (not to scale — real lengths differ by 30x).
const SW = [145, 185, 322, 180]
const GAP = 8, X0 = 24, Y0 = 64, SH = 74

function segGeom() {
  let x = X0
  return SW.map((w) => { const g = { x, w }; x += w + GAP; return g })
}

export default function TwinView() {
  const [meal, setMeal] = useState('fasted')
  const [seed, setSeed] = useState(1)
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [idx, setIdx] = useState(0)
  const [playing, setPlaying] = useState(true)
  const chart = useRef(null)

  useEffect(() => {
    setError('')
    setIdx(0)
    api.twin(meal, seed).then(setData).catch((e) => setError(e.message))
  }, [meal, seed])

  useEffect(() => {
    if (!data || !playing) return
    const id = setInterval(() => setIdx((i) => (i + 1 >= data.t_h.length ? 0 : i + 1)), 90)
    return () => clearInterval(id)
  }, [data, playing])

  useEffect(() => {
    const svg = d3.select(chart.current); svg.selectAll('*').remove()
    if (!data) return
    const W = 860, H = 175, m = { l: 52, r: 16, t: 10, b: 34 }
    const x = d3.scaleLinear([0, d3.max(data.t_h)], [m.l, W - m.r])
    const y = d3.scaleLinear([0, d3.max(data.pressure_pa) * 1.1], [H - m.b, m.t])
    svg.append('g').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).ticks(8)).call((g) => g.select('.domain').attr('stroke', '#CBD5E1'))
    svg.append('g').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(4)).call((g) => g.select('.domain').attr('stroke', '#CBD5E1'))
    svg.append('g').attr('stroke', '#E2E8F0').selectAll('line').data(y.ticks(4)).join('line').attr('x1', m.l).attr('x2', W - m.r).attr('y1', y).attr('y2', y)
    svg.append('path').datum(data.t_h.map((t, i) => [t, data.pressure_pa[i]])).attr('fill', 'none').attr('stroke', '#0D9488').attr('stroke-width', 1.8)
      .attr('d', d3.line().x((d) => x(d[0])).y((d) => y(d[1])).curve(d3.curveMonotoneX))
    svg.append('line').attr('class', 'cursor').attr('y1', m.t).attr('y2', H - m.b).attr('stroke', '#DC2626').attr('stroke-width', 2)
      .attr('x1', x(data.t_h[idx])).attr('x2', x(data.t_h[idx]))
    svg.append('text').attr('x', W / 2).attr('y', H - 4).attr('text-anchor', 'middle').attr('font-size', 12).attr('font-weight', 600).attr('fill', '#334155')
      .text('Hours after swallowing · capsule-contact pressure (Pa)')
  }, [data])

  useEffect(() => {
    if (!data) return
    const W = 860, m = { l: 52, r: 16 }
    const x = d3.scaleLinear([0, d3.max(data.t_h)], [m.l, W - m.r])
    d3.select(chart.current).select('line.cursor').attr('x1', x(data.t_h[idx])).attr('x2', x(data.t_h[idx]))
  }, [idx, data])

  const geom = segGeom()
  const cur = data ? SEG[data.segment_index[idx]] : null
  let capX = 0
  if (data && cur) {
    const si = data.segment_index[idx]
    const frac = Math.min(1, Math.max(0, (data.position_cm[idx] - cur.start) / cur.len))
    capX = geom[si].x + frac * geom[si].w
  }

  return (
    <div>
      <section className="card">
        <div className="card-header">
          <div>
            <h3>GI-transit digital twin</h3>
            <p className="card-sub">Level 2 motility &amp; pH physics → Level 3 virtual BLE chip telemetry</p>
          </div>
          <div className="btn-row">
            <div className="seg-group" role="group" aria-label="Meal condition">
              {MEALS.map(([k, l]) => (
                <button key={k} type="button" className={`btn small ${meal === k ? 'primary' : ''}`} onClick={() => setMeal(k)}>
                  {l}
                </button>
              ))}
            </div>
            <button type="button" className="btn small" onClick={() => setSeed((s) => s + 1)}>
              <Icon name="refresh" size={14} />
              <span>Resample</span>
            </button>
            <button type="button" className="btn small" onClick={() => setPlaying((p) => !p)}>
              <Icon name={playing ? 'pause' : 'play'} size={14} />
              <span>{playing ? 'Pause' : 'Play'}</span>
            </button>
          </div>
        </div>

        {error && <div className="error" role="alert">{error}</div>}

        {import.meta.env.VITE_UNITY_URL && (
          <iframe
            title="Unity WebGL digital twin"
            src={import.meta.env.VITE_UNITY_URL}
            width="100%"
            height="420"
            style={{ border: 0, borderRadius: 12, marginBottom: 14, background: '#071222' }}
          />
        )}

        <div className="twin-segs">
          {SEG.map((s) => (
            <div key={s.id} className={`twin-seg-pill ${cur?.id === s.id ? 'active' : ''}`}>
              <small>{s.len} cm segment</small>
              <b>{label(s.id)}</b>
            </div>
          ))}
        </div>

        <div className="chart-frame">
          <svg viewBox="0 0 900 190" width="100%" role="img" aria-label="Capsule moving through the GI tract">
            {SEG.map((s, i) => (
              <g key={s.id}>
                <rect x={geom[i].x} y={Y0} width={geom[i].w} height={SH} rx={36} fill={s.color} opacity={cur?.id === s.id ? 0.95 : 0.25} />
                <text x={geom[i].x + geom[i].w / 2} y={Y0 + SH / 2 + 5} textAnchor="middle" fill="#fff" fontSize="14.5" fontWeight="700">{label(s.id)}</text>
                <text x={geom[i].x + geom[i].w / 2} y={Y0 + SH + 22} textAnchor="middle" fill="#334155" fontSize="12" fontWeight="600">{s.len} cm</text>
              </g>
            ))}
            {data && (
              <g transform={`translate(${capX},${Y0 + SH / 2})`}>
                <circle r="18" fill="#fff" opacity="0.4" />
                <rect x="-13" y="-7" width="26" height="14" rx="7" fill="#0B1B32" />
                <rect x="0" y="-7" width="13" height="14" rx="7" fill="#F59E0B" />
              </g>
            )}
            <text x="24" y="28" fontSize="12.5" fontWeight="600" fill="#475569">Schematic (segment widths not to scale)</text>
            {data && (
              <text x="880" y="28" textAnchor="end" fontSize="13.5" fontWeight="700" fill="#0F172A">
                t = {data.t_h[idx].toFixed(2)} h · {label(cur.id)} · pH {data.ph[idx]} · {data.pressure_pa[idx]} Pa
              </text>
            )}
          </svg>
          <svg ref={chart} width="100%" viewBox="0 0 860 175" role="img" aria-label="Pressure over time" />
        </div>

        {data && (
          <p className="muted">
            Gastric Delay Factor for “{label(data.meal)}”: <b>×{data.gdf}</b>. {data.assumption_notice}
          </p>
        )}
      </section>

      {data && (
        <section className="card">
          <div className="card-header">
            <div>
              <h3>Level 3 — virtual chip link budget by segment</h3>
              <p className="card-sub">Tissue depth → path loss → RSSI → packet loss → projected battery life</p>
            </div>
            <span className="chip info">nRF52840 BLE Model</span>
          </div>
          <div className="scroll">
            <table className="table">
              <thead>
                <tr>
                  <th>Segment</th>
                  <th>Tissue depth</th>
                  <th>Path loss</th>
                  <th>Mean RSSI</th>
                  <th>Packet loss</th>
                  <th>Projected battery life</th>
                </tr>
              </thead>
              <tbody>
                {data.level3_by_segment.map((r) => (
                  <tr key={r.segment}>
                    <td><b>{label(r.segment)}</b></td>
                    <td>{r.depth_cm} cm</td>
                    <td>{r.path_loss_db} dB</td>
                    <td>{r.mean_rssi_dbm} dBm</td>
                    <td>
                      <span className={`chip ${r.packet_loss_rate > 0.3 ? 'bad' : r.packet_loss_rate > 0.05 ? 'wait' : 'ok'}`}>
                        {(r.packet_loss_rate * 100).toFixed(1)}%
                      </span>
                    </td>
                    <td><b>{r.projected_life_h} h</b></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  )
}
