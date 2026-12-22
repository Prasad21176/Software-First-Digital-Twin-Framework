import { useEffect, useState } from 'react'
import { api } from '../api'
import { short, timeOf } from '../format'
import { Icon } from './Icons'

export default function AuditLog() {
  const [rows, setRows] = useState([])
  const [verify, setVerify] = useState(null)
  const [error, setError] = useState('')
  const load = () => api.audit().then(setRows).catch((e) => setError(e.message))
  useEffect(() => { load() }, [])
  const check = async () => {
    setVerify(null)
    try { setVerify(await api.auditVerify()) } catch (e) { setError(e.message) }
  }

  return (
    <section className="card">
      <div className="card-header">
        <div>
          <h3>Tamper-evident audit log</h3>
          <p className="card-sub">Read-only · cryptographic SHA-256 hash chain ({rows.length} recent entries)</p>
        </div>
        <div className="btn-row">
          <button type="button" className="btn small" onClick={load}>
            <Icon name="refresh" size={14} />
            <span>Refresh</span>
          </button>
          <button type="button" className="btn primary small" onClick={check}>
            <Icon name="shield" size={14} />
            <span>Verify chain integrity</span>
          </button>
        </div>
      </div>

      {error && <div className="error" role="alert">{error}</div>}
      {verify && (
        <div className={`banner ${verify.ok ? 'ok' : 'bad'}`} role="status">
          <Icon name={verify.ok ? 'check' : 'alert'} size={18} />
          <span>
            {verify.ok
              ? `✓ Chain intact — ${verify.checked} entries verified`
              : `✗ Tampering detected at entry #${verify.first_bad_index}`}
          </span>
        </div>
      )}

      <div className="scroll">
        <table className="table mono">
          <thead>
            <tr>
              <th>#</th>
              <th>Time</th>
              <th>Actor</th>
              <th>Verdict</th>
              <th>Hash</th>
              <th>Prev hash</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.index}>
                <td><b>{r.index}</b></td>
                <td>{timeOf(r.ts)}</td>
                <td>{r.payload.actor}</td>
                <td>
                  <span className={`chip ${r.payload.verdict === 'verified' ? 'ok' : 'bad'}`}>
                    {r.payload.verdict} · {Math.round(r.payload.confidence * 100)}%
                  </span>
                </td>
                <td title={r.hash}>{short(r.hash)}</td>
                <td title={r.prev_hash}>{short(r.prev_hash)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <p className="muted" style={{ marginTop: 12 }}>
        Each entry&apos;s hash covers its content and the previous entry&apos;s hash — editing or deleting any past row breaks every later link. This is tamper-<i>evident</i> logging (not a blockchain network).
      </p>
    </section>
  )
}
