import { useState } from 'react'
import { api } from '../api'
import { label, pct, SENSOR_UNITS, timeOf } from '../format'
import { Icon } from './Icons'
import Sparkline from './Sparkline'
import XaiPanel from './XaiPanel'

const SHAM_KINDS = ['shake_dry', 'drop', 'warm_water_shake', 'hand_hold', 'finger_squeeze']
const TRACE_KEY = { accelerometer: 'accel', gyroscope: 'gyro', temperature: 'temp', pressure: 'pressure', humidity: 'humidity' }
const COLORS = { accelerometer: '#2563EB', gyroscope: '#0284C7', temperature: '#DC2626', pressure: '#0D9488', humidity: '#0891B2' }

function CalibrationCard({ result, patient, isPharmacist, onReset }) {
  const cal = result.calibration
  const [busy, setBusy] = useState(false)
  const st = result.static_detector
  const reset = async () => {
    setBusy(true)
    try { await api.resetDevice(patient.id); onReset?.() } finally { setBusy(false) }
  }
  return (
    <section className="card">
      <div className="card-header">
        <div>
          <h3>Self-calibrating detector</h3>
          <p className="card-sub">Bounded physical drift compensation · applied drift: {Math.round(result.drift_applied * 100)}%</p>
        </div>
        <span className="chip info">{cal.updates} adaptation steps</span>
      </div>
      <div className="cmp">
        <div>
          <span className="muted">Static detector (no compensation)</span>
          <b className={st.verdict === 'verified' ? 'ok-text' : 'bad-text'}>
            {st.verdict === 'verified' ? 'Verified' : 'Fraud suspected'} · {pct(st.confidence, 0)}
          </b>
        </div>
        <div>
          <span className="muted">Self-calibrating (production)</span>
          <b className={result.verdict === 'verified' ? 'ok-text' : 'bad-text'}>
            {result.verdict === 'verified' ? 'Verified' : 'Fraud suspected'} · {pct(result.confidence, 0)}
          </b>
        </div>
      </div>
      <p className="muted">
        Estimated sensor gain (accel, gyro, pressure): {[0, 1, 3].map((i) => cal.gain[i].toFixed(3)).join(' · ')} · offset (temp, humidity): {[2, 4].map((i) => cal.offset[i].toFixed(2)).join(' · ')}
      </p>
      {cal.alert && (
        <div className="banner bad">
          <span>
            Service alert — compensation reached its safety bound ({cal.alert_reasons.join(', ')}); adaptation is {cal.frozen ? 'frozen' : 'active'}.
          </span>
          {isPharmacist && <button type="button" className="btn small" disabled={busy} onClick={reset}>Re-anchor device</button>}
        </div>
      )}
      <p className="muted" style={{ marginTop: 8 }}>
        Tip: set drift to 60–100% and trigger ~10 normal ingestions — the static detector starts rejecting genuine swallows while the self-calibrating one adapts.
      </p>
    </section>
  )
}

export default function Simulator({ patient, onDone, isPharmacist }) {
  const [result, setResult] = useState(null)
  const [history, setHistory] = useState([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [sham, setSham] = useState('random_fraud')
  const [drift, setDrift] = useState(0)

  if (!patient) return <p className="muted">Select a patient in the Command Center first.</p>

  const run = async (kind) => {
    setBusy(true); setError('')
    try {
      const r = await api.simulate(patient.id, kind, drift / 100)
      setResult(r); setHistory((h) => [r, ...h].slice(0, 8)); onDone?.()
    } catch (e) { setError(e.message) } finally { setBusy(false) }
  }

  const ok = result?.verdict === 'verified'
  const correct = result && ((result.simulated_kind === 'swallow') === ok)

  return (
    <div className="sim">
      <section className="card controls">
        <div className="card-header">
          <div>
            <h3>Ingestion event simulator · {patient.name}</h3>
            <p className="card-sub">
              Generates a synthetic 5-sensor event from <code>SwallowingSimulator</code> and evaluates it with the Genuine-Manifold Detector.
            </p>
          </div>
          <span className="chip">{patient.chip_uid}</span>
        </div>

        <div className="controls-bar">
          <button type="button" className="btn primary" disabled={busy} onClick={() => run('swallow')}>
            <Icon name="play" size={14} />
            <span>Trigger normal ingestion</span>
          </button>
          <span className="spacer" />
          <select value={sham} onChange={(e) => setSham(e.target.value)} aria-label="Sham event type">
            <option value="random_fraud">Random sham event</option>
            {SHAM_KINDS.map((k) => <option key={k} value={k}>{label(k)}</option>)}
          </select>
          <button type="button" className="btn danger" disabled={busy} onClick={() => run(sham)}>
            <Icon name="alert" size={14} />
            <span>Trigger sham event</span>
          </button>
        </div>

        <div className="drift-row">
          <label htmlFor="drift">
            Sensor calibration drift: <b>{drift}%</b>{' '}
            <span className="muted">(0 = factory-fresh · 100 = in-spec end of life)</span>
          </label>
          <input id="drift" type="range" min="0" max="100" step="5" value={drift} onChange={(e) => setDrift(Number(e.target.value))} />
        </div>
        {error && <div className="error" role="alert">{error}</div>}
      </section>

      {result && (
        <>
          <section className={`card verdict ${ok ? 'ok' : 'bad'}`}>
            <div className="ring" style={{ '--p': Math.round(result.confidence * 100) }}>
              <b>{pct(result.confidence, 0)}</b>
              <span>confidence</span>
            </div>
            <div>
              <h2>{ok ? 'Verified adherence' : 'Fraud / sham event suspected'}</h2>
              <p>{ok ? 'Sensor pattern is consistent with a genuine swallow.' : 'Sensor pattern is inconsistent with a genuine swallow — flagged for review.'}</p>
              <p className="muted">
                Simulated ground truth: <b>{label(result.simulated_kind)}</b> · detector{' '}
                <b className={correct ? 'ok-text' : 'bad-text'}>{correct ? 'was correct' : 'was wrong'}</b> · {timeOf(result.ts)}
              </p>
            </div>
          </section>

          <section className="sensor-row">
            {Object.entries(result.features).map(([name, v]) => (
              <div key={name} className="card sensor">
                <div className="sensor-top">
                  <span className="muted">{label(name)}</span>
                  <span className="sensor-dot" style={{ background: COLORS[name] }} aria-hidden="true" />
                </div>
                <b>{v}<small> {SENSOR_UNITS[name]}</small></b>
                <Sparkline values={result.trace[TRACE_KEY[name]]} color={COLORS[name]} />
              </div>
            ))}
          </section>

          <div className="sim-grid">
            <section className="card">
              <div className="card-header">
                <div>
                  <h3>Why this decision?</h3>
                  <p className="card-sub">Per-sensor explainable-AI contribution and score breakdown</p>
                </div>
              </div>
              <XaiPanel explanation={result.explanation} />
            </section>

            <CalibrationCard result={result} patient={patient} isPharmacist={isPharmacist} onReset={onDone} />
          </div>
        </>
      )}

      {history.length > 0 && (
        <section className="card">
          <div className="card-header">
            <div>
              <h3>Session event telemetry</h3>
              <p className="card-sub">Latest {history.length} simulated ingestion checks in this browser session</p>
            </div>
          </div>
          <div className="scroll">
            <table className="table">
              <thead><tr><th>Time</th><th>Simulated</th><th>Verdict</th><th>Confidence</th></tr></thead>
              <tbody>
                {history.map((h) => (
                  <tr key={h.event_id}>
                    <td>{timeOf(h.ts)}</td>
                    <td>{label(h.simulated_kind)}</td>
                    <td><span className={`chip ${h.verdict === 'verified' ? 'ok' : 'bad'}`}>{h.verdict === 'verified' ? 'Verified' : 'Fraud suspected'}</span></td>
                    <td><b>{pct(h.confidence, 0)}</b></td>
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
