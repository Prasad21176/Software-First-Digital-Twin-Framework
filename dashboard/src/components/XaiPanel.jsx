import { useEffect, useRef } from 'react'
import * as d3 from 'd3'
import { label } from '../format'

// Explainable-AI panel: how much each sensor contributed to the fused decision.
export default function XaiPanel({ explanation }) {
  const ref = useRef(null)
  useEffect(() => {
    const svg = d3.select(ref.current); svg.selectAll('*').remove()
    if (!explanation) return
    const W = 460, H = 190, m = { l: 112, r: 46, t: 8, b: 8 }
    const data = explanation.sensors.map((s, i) => ({ s, v: explanation.contribution_pct[i], failed: explanation.failed_sensors.includes(s) }))
    const y = d3.scaleBand(data.map((d) => d.s), [m.t, H - m.b]).padding(0.28)
    const x = d3.scaleLinear([0, Math.max(100, d3.max(data, (d) => d.v))], [m.l, W - m.r])
    svg.selectAll('rect.bg').data(data).join('rect').attr('x', m.l).attr('y', (d) => y(d.s)).attr('width', W - m.r - m.l).attr('height', y.bandwidth()).attr('rx', 6).attr('fill', '#F1F5F9')
    svg.selectAll('rect.v').data(data).join('rect').attr('x', m.l).attr('y', (d) => y(d.s)).attr('width', (d) => x(d.v) - m.l).attr('height', y.bandwidth()).attr('rx', 6)
      .attr('fill', (d) => (d.failed ? '#94A3B8' : '#0D9488'))
    svg.selectAll('text.n').data(data).join('text').attr('x', m.l - 10).attr('y', (d) => y(d.s) + y.bandwidth() / 2 + 4).attr('text-anchor', 'end').attr('font-size', 12.5).attr('font-weight', 500).attr('fill', '#334155').text((d) => label(d.s))
    svg.selectAll('text.p').data(data).join('text').attr('x', (d) => Math.min(x(d.v) + 8, W - m.r + 4)).attr('y', (d) => y(d.s) + y.bandwidth() / 2 + 4).attr('font-size', 12).attr('font-weight', 700).attr('fill', '#0F172A').text((d) => `${d.v}%`)
  }, [explanation])

  if (!explanation) return <p className="muted">Trigger an event to see which sensors drove the decision.</p>
  const c = explanation.humidity_pressure_consistency
  return (
    <div>
      <svg ref={ref} width="100%" viewBox="0 0 460 190" role="img" aria-label="Per-sensor contribution to the decision" />
      <ul className="xai-notes">
        <li>
          Humidity ↔ pressure consistency:{' '}
          <b className={c < 0.5 ? 'bad-text' : 'ok-text'}>{(c * 100).toFixed(0)}%</b>{' '}
          {c < 0.5 && '— humidity rose without a matching pressure squeeze (sham signature)'}
        </li>
        <li>
          Fused score <b>{explanation.fused_score}</b> · Isolation-Forest normality <b>{explanation.isolation_forest_normality}</b> · final <b>{explanation.final_score}</b> vs threshold <b>{explanation.threshold}</b>
        </li>
        {explanation.failed_sensors.length > 0 && (
          <li className="bad-text">Failed sensors re-weighted out: {explanation.failed_sensors.join(', ')}</li>
        )}
      </ul>
    </div>
  )
}
