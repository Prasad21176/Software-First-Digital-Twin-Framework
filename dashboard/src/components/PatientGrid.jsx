import { pct, timeOf } from '../format'
import { Icon } from './Icons'

const STATUS_CLASS = { 'Dose taken': 'ok', 'Missed dose': 'bad', 'Awaiting dose': 'wait' }

export default function PatientGrid({ patients, alerts, selectedId, onSelect, onOpenSim, isPharmacist }) {
  const counts = patients.reduce((a, p) => {
    a[p.adherence.status] = (a[p.adherence.status] || 0) + 1
    return a
  }, {})

  return (
    <div>
      <div className="stat-row">
        <div className="stat">
          <b>{patients.length}</b>
          <span>{isPharmacist ? 'Active synthetic patients' : 'Your profile'}</span>
        </div>
        <div className="stat ok">
          <b>{counts['Dose taken'] || 0}</b>
          <span>Dose taken</span>
        </div>
        <div className="stat wait">
          <b>{counts['Awaiting dose'] || 0}</b>
          <span>Awaiting dose</span>
        </div>
        <div className="stat bad">
          <b>{counts['Missed dose'] || 0}</b>
          <span>Missed dose</span>
        </div>
      </div>

      {alerts.length > 0 && (
        <div className="alert-banner" role="alert">
          <Icon name="alert" size={18} />
          <div>
            <strong>Missed-dose alerts:</strong>{' '}
            {alerts.map((a) => `${a.name} (${a.missed_times.join(', ')})`).join(' · ')}
          </div>
        </div>
      )}

      <div className="section-bar">
        <h2>{isPharmacist ? 'Monitored Patient Cohort' : 'Assigned Profile'}</h2>
        <span className="muted">Click any card to select active patient context</span>
      </div>

      <div className="grid">
        {patients.map((p) => (
          <article
            key={p.id}
            className={`card patient ${selectedId === p.id ? 'selected' : ''}`}
            onClick={() => onSelect(p.id)}
          >
            <header>
              <div>
                <h3>{p.name}</h3>
                <span className="muted"><code>{p.chip_uid}</code></span>
              </div>
              <div className="patient-badges">
                <span className={`chip ${STATUS_CLASS[p.adherence.status]}`}>{p.adherence.status}</span>
                {p.device?.alert && (
                  <span className="chip bad" title="Sensor calibration drift reached its safety bound — re-anchor this device">
                    Service alert
                  </span>
                )}
              </div>
            </header>

            <dl>
              <div><dt>Age / weight</dt><dd>{p.age} y · {p.weight_kg} kg</dd></div>
              <div><dt>Polypill</dt><dd>{p.components.length} component{p.components.length > 1 ? 's' : ''}</dd></div>
              <div><dt>Schedule</dt><dd>{p.dose_times.join(' · ')}</dd></div>
              <div><dt>Adherence today</dt><dd>{p.adherence.adherence_pct == null ? '—' : `${p.adherence.adherence_pct}%`}</dd></div>
              <div>
                <dt>Last event</dt>
                <dd>
                  {p.last_event
                    ? `${p.last_event.verdict === 'verified' ? '✓' : '⚠'} ${timeOf(p.last_event.ts)} · ${pct(p.last_event.confidence, 0)}`
                    : '—'}
                </dd>
              </div>
            </dl>

            <div className="patient-foot">
              <span className="muted">{selectedId === p.id ? 'Active selection' : 'Select patient'}</span>
              <button
                type="button"
                className="btn small"
                onClick={(e) => { e.stopPropagation(); onSelect(p.id); onOpenSim() }}
              >
                Open simulator →
              </button>
            </div>
          </article>
        ))}
      </div>
    </div>
  )
}
