import { useEffect, useRef } from 'react'
import * as d3 from 'd3'

// Minimal D3 line chart used inside the sensor cards.
export default function Sparkline({ values = [], color = '#0D9488', width = 190, height = 48 }) {
  const ref = useRef(null)
  useEffect(() => {
    const svg = d3.select(ref.current)
    svg.selectAll('*').remove()
    if (!values.length) return
    const x = d3.scaleLinear([0, values.length - 1], [2, width - 2])
    const [lo, hi] = d3.extent(values)
    const y = d3.scaleLinear([lo, hi === lo ? lo + 1 : hi], [height - 5, 5])
    const line = d3.line().x((_, i) => x(i)).y((v) => y(v)).curve(d3.curveMonotoneX)
    const area = d3.area().x((_, i) => x(i)).y0(height).y1((v) => y(v)).curve(d3.curveMonotoneX)
    const gid = `g${Math.random().toString(36).slice(2, 8)}`
    const grad = svg.append('defs').append('linearGradient').attr('id', gid).attr('x1', 0).attr('x2', 0).attr('y1', 0).attr('y2', 1)
    grad.append('stop').attr('offset', '0%').attr('stop-color', color).attr('stop-opacity', 0.28)
    grad.append('stop').attr('offset', '100%').attr('stop-color', color).attr('stop-opacity', 0)
    svg.append('path').datum(values).attr('d', area).attr('fill', `url(#${gid})`)
    svg.append('path').datum(values).attr('d', line).attr('fill', 'none').attr('stroke', color).attr('stroke-width', 2)
  }, [values, color, width, height])
  return <svg ref={ref} viewBox={`0 0 ${width} ${height}`} width={width} height={height} role="img" aria-label="sensor trace" />
}
