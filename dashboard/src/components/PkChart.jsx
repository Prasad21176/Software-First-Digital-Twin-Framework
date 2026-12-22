import { useEffect, useRef, useState } from 'react'
import * as d3 from 'd3'
import { api } from '../api'
import { label } from '../format'

const PALETTE = ['#0D9488', '#DC2626', '#2563EB', '#D97706', '#7C3AED', '#0891B2']
const MEALS = [['fasted', 'Fasted'], ['light_meal', 'Light meal'], ['high_fat_meal', 'High-fat meal']]

export default function PkChart({ patient }) {
  const [meal, setMeal] = useState('fasted')
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const ref = useRef(null)

  useEffect(() => {
    if (!patient) return
    setError('')
    api.pk(patient.id, meal).then(setData).catch((e) => setError(e.message))
  }, [patient?.id, meal])

  useEffect(() => {
    const svg = d3.select(ref.current); svg.selectAll('*').remove()
    if (!data) return
    const W = 860, H = 380, m = { l: 58, r: 24, t: 28, b: 48 }
    const x = d3.scaleLinear([0, d3.max(data.t_hours)], [m.l, W - m.r])
    const y = d3.scaleLinear([0, 1.05], [H - m.b, m.t])
    svg.append('g')
      .attr('transform', `translate(0,${H - m.b})`)
      .call(d3.axisBottom(x).ticks(12))
      .call((g) => g.select('.domain').attr('stroke', '#CBD5E1'))
      .call((g) => g.selectAll('text').attr('fill', '#475569').attr('font-size', 11.5))
    svg.append('g')
      .attr('transform', `translate(${m.l},0)`)
      .call(d3.axisLeft(y).ticks(5).tickFormat(d3.format('.0%')))
      .call((g) => g.select('.domain').remove())
      .call((g) => g.selectAll('text').attr('fill', '#475569').attr('font-size', 11.5))
    svg.append('g')
      .attr('stroke', '#E2E8F0')
      .selectAll('line')
      .data(y.ticks(5))
      .join('line')
      .attr('x1', m.l).attr('x2', W - m.r).attr('y1', y).attr('y2', y)
    svg.append('text')
      .attr('x', (m.l + W - m.r) / 2).attr('y', H - 8)
      .attr('text-anchor', 'middle').attr('font-size', 12.5).attr('font-weight', 600).attr('fill', '#334155')
      .text('Hours after ingestion')
    svg.append('text')
      .attr('transform', `translate(16,${(m.t + H - m.b) / 2}) rotate(-90)`)
      .attr('text-anchor', 'middle').attr('font-size', 12.5).attr('font-weight', 600).attr('fill', '#334155')
      .text('Relative concentration (fraction of own peak)')

    const floor = data.therapeutic_floor
    svg.append('line')
      .attr('x1', m.l).attr('x2', W - m.r).attr('y1', y(floor)).attr('y2', y(floor))
      .attr('stroke', '#DC2626').attr('stroke-width', 1.8).attr('stroke-dasharray', '6 6')
    svg.append('text')
      .attr('x', W - m.r - 4).attr('y', y(floor) - 6)
      .attr('text-anchor', 'end').attr('font-size', 11.5).attr('font-weight', 700).attr('fill', '#DC2626')
      .text(`Warning threshold (${Math.round(floor * 100)}% of peak)`)

    const names = Object.keys(data.curves)
    names.forEach((n, i) => {
      const c = PALETTE[i % PALETTE.length]
      const pts = data.curves[n].map((v, k) => [data.t_hours[k], v])
      const gid = `pk${i}`
      const g = svg.append('defs').append('linearGradient').attr('id', gid).attr('x1', 0).attr('x2', 0).attr('y1', 0).attr('y2', 1)
      g.append('stop').attr('offset', '0%').attr('stop-color', c).attr('stop-opacity', 0.2)
      g.append('stop').attr('offset', '100%').attr('stop-color', c).attr('stop-opacity', 0)
      svg.append('path').datum(pts).attr('fill', `url(#${gid})`).attr('d', d3.area().x((d) => x(d[0])).y0(y(0)).y1((d) => y(d[1])).curve(d3.curveMonotoneX))
      svg.append('path').datum(pts).attr('fill', 'none').attr('stroke', c).attr('stroke-width', 2.8).attr('d', d3.line().x((d) => x(d[0])).y((d) => y(d[1])).curve(d3.curveMonotoneX))
      const top = pts.reduce((a, b) => (b[1] > a[1] ? b : a))
      svg.append('circle').attr('cx', x(top[0])).attr('cy', y(top[1])).attr('r', 5).attr('fill', c).attr('stroke', '#fff').attr('stroke-width', 2)
      svg.append('text').attr('x', x(top[0]) + 8).attr('y', y(top[1]) - 8).attr('font-size', 12).attr('font-weight', 600).attr('fill', '#0F172A').text(`Tmax ${top[0].toFixed(2)} h`)
    })
    names.forEach((n, i) => {
      svg.append('rect').attr('x', m.l + i * 190).attr('y', 4).attr('width', 14).attr('height', 6).attr('rx', 3).attr('fill', PALETTE[i % PALETTE.length])
      svg.append('text').attr('x', m.l + i * 190 + 20).attr('y', 11).attr('font-size', 12).attr('font-weight', 600).attr('fill', '#0F172A').text(label(n))
    })
  }, [data])

  if (!patient) return <p className="muted">Select a patient first.</p>

  const curveNames = data ? Object.keys(data.curves) : []

  return (
    <div>
      <section className="card">
        <div className="card-header">
          <div>
            <h3>Predicted concentration–time curves · {patient.name}</h3>
            <p className="card-sub">Simulated polypill absorption curves across meal conditions</p>
          </div>
          <div className="seg-group" role="group" aria-label="Meal condition">
            {MEALS.map(([k, l]) => (
              <button key={k} type="button" className={`btn small ${meal === k ? 'primary' : ''}`} onClick={() => setMeal(k)}>
                {l}
              </button>
            ))}
          </div>
        </div>

        {error && <div className="error" role="alert">{error}</div>}

        <div className="chart-frame">
          <svg ref={ref} width="100%" viewBox="0 0 860 380" role="img" aria-label="Predicted drug concentration curves" />
        </div>

        {data && (
          <>
            <div className="meta-strip">
              <div className="meta-item">
                <span>Inference Engine</span>
                <b>{data.engine === 'lstm-tflite' ? 'Quantised LSTM (TFLite)' : 'Analytic Bateman Prior'}</b>
              </div>
              <div className="meta-item">
                <span>Gastric pH</span>
                <b>{data.gastric_ph}</b>
              </div>
              <div className="meta-item">
                <span>Meal State</span>
                <b>{label(meal)}</b>
              </div>
              <div className="meta-item">
                <span>Decoupled Curves</span>
                <b>{curveNames.length} component{curveNames.length === 1 ? '' : 's'}</b>
              </div>
            </div>
            <p className="muted" style={{ marginTop: 12 }}>
              Engine: <b>{data.engine === 'lstm-tflite' ? 'quantised LSTM (TensorFlow Lite)' : 'analytic Bateman prior (train the LSTM to enable the model)'}</b> · gastric pH {data.gastric_ph} ·
              one ingestion event → {curveNames.length} independent absorption curve(s) (polypill decoupling, stretch objective).
              Illustrative archetypes, simulation-only — not dosing advice.
            </p>
          </>
        )}
      </section>
    </div>
  )
}
