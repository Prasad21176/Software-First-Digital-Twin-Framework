import { useCallback, useEffect, useState } from 'react'
import { api, setToken } from './api'
import { Icon } from './components/Icons'
import Login from './components/Login'
import PatientGrid from './components/PatientGrid'
import Simulator from './components/Simulator'
import PkChart from './components/PkChart'
import TwinView from './components/TwinView'
import AuditLog from './components/AuditLog'
import PrivacyModel from './components/PrivacyModel'
import About from './components/About'

const TABS = [
  { id: 'center', icon: 'grid', label: 'Command Center', kicker: 'Cohort & Adherence Overview', roles: ['pharmacist', 'patient'] },
  { id: 'sim', icon: 'activity', label: 'Ingestion Simulator', kicker: 'Multi-Sensor Fusion & Sham Detection', roles: ['pharmacist', 'patient'] },
  { id: 'pk', icon: 'chart', label: 'Pharmacokinetics', kicker: 'Polypill Absorption & Meal Effects', roles: ['pharmacist', 'patient'] },
  { id: 'twin', icon: 'capsule', label: 'GI Digital Twin', kicker: 'Level-2 Transit Physics & Level-3 Link Budget', roles: ['pharmacist', 'patient'] },
  { id: 'audit', icon: 'link', label: 'Audit Log', kicker: 'Tamper-Evident SHA-256 Chain', roles: ['pharmacist'] },
  { id: 'privacy', icon: 'shield', label: 'Privacy & Model', kicker: 'Differential Privacy & Benchmark Evidence', roles: ['pharmacist', 'patient'] },
  { id: 'about', icon: 'info', label: 'Scope & Method', kicker: 'Preclinical Research Architecture', roles: ['pharmacist', 'patient'] },
]

export default function App() {
  const [user, setUser] = useState(null)
  const [tab, setTab] = useState('center')
  const [patients, setPatients] = useState([])
  const [alerts, setAlerts] = useState([])
  const [selectedId, setSelectedId] = useState(null)
  const [error, setError] = useState('')
  const [menuOpen, setMenuOpen] = useState(false)

  const refresh = useCallback(async () => {
    try {
      const ps = await api.patients()
      setPatients(ps)
      setSelectedId((cur) => cur || ps[0]?.id || null)
      if (user?.role === 'pharmacist') setAlerts(await api.alerts())
    } catch (e) { setError(e.message) }
  }, [user])

  useEffect(() => { if (user) refresh() }, [user, refresh])

  const logout = () => {
    setToken(null)
    setUser(null)
    setPatients([])
    setSelectedId(null)
    setMenuOpen(false)
    setTab('center')
  }

  if (!user) return <Login onLogin={setUser} />

  const isPharmacist = user.role === 'pharmacist'
  const visible = TABS.filter((t) => t.roles.includes(user.role))
  const patient = patients.find((p) => p.id === selectedId)
  const current = visible.find((t) => t.id === tab) || visible[0]

  const selectTab = (id) => {
    setTab(id)
    setMenuOpen(false)
  }

  return (
    <div className="shell">
      <div className={`mobile-backdrop ${menuOpen ? 'open' : ''}`} onClick={() => setMenuOpen(false)} aria-hidden="true" />
      <aside className={`side ${menuOpen ? 'open' : ''}`}>
        <div className="side-head">
          <div className="brand">
            <span className="mini-caps"><i /><i /></span>
            <div>
              <b>BISC</b>
              <small>Digital Twin Console</small>
            </div>
          </div>
        </div>

        <div className="nav-wrap">
          <div className="nav-section-label">Research Workspace</div>
          <nav aria-label="Primary navigation">
            {visible.map((t) => (
              <button
                key={t.id}
                type="button"
                className={current.id === t.id ? 'active' : ''}
                onClick={() => selectTab(t.id)}
              >
                <span className="nav-ico"><Icon name={t.icon} size={17} /></span>
                <span className="nav-label">{t.label}</span>
              </button>
            ))}
          </nav>
        </div>

        <div className="side-foot">
          <div className="user-pill">
            <span className="avatar" aria-hidden="true">{user.username.slice(0, 2)}</span>
            <div className="user">
              <b>{user.username}</b>
              <small>{user.role}</small>
            </div>
          </div>
          <button type="button" className="btn small ghost side-signout" onClick={logout}>
            <Icon name="logout" size={14} />
            <span>Sign out</span>
          </button>
        </div>
      </aside>

      <main className="workspace">
        <div className="notice">
          <span>Preclinical in-silico prototype · synthetic data only · not a medical device</span>
          <span className="notice-badge">
            <span className="notice-dot" aria-hidden="true" />
            {isPharmacist ? 'Pharmacist Console' : 'Patient Portal'}
          </span>
        </div>

        <header className="top">
          <div className="top-left">
            <button
              type="button"
              className="mobile-menu-btn"
              onClick={() => setMenuOpen((o) => !o)}
              aria-label="Toggle navigation menu"
            >
              <Icon name="menu" size={19} />
            </button>
            <div>
              <div className="top-kicker">{current.kicker}</div>
              <h1>{current.label}</h1>
            </div>
          </div>

          <div className="top-controls">
            {isPharmacist && patients.length > 0 && ['sim', 'pk'].includes(current.id) && (
              <label className="patient-picker">
                <span>Active Patient</span>
                <select value={selectedId || ''} onChange={(e) => setSelectedId(e.target.value)} aria-label="Select patient">
                  {patients.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
                </select>
              </label>
            )}
            {!isPharmacist && patient && (
              <span className="chip info">{patient.name} · {patient.chip_uid}</span>
            )}
          </div>
        </header>

        <div className="content-wrap">
          {error && <div className="error" role="alert">{error}</div>}
          {current.id === 'center' && (
            <PatientGrid
              patients={patients}
              alerts={alerts}
              selectedId={selectedId}
              onSelect={setSelectedId}
              onOpenSim={() => setTab('sim')}
              isPharmacist={isPharmacist}
            />
          )}
          {current.id === 'sim' && <Simulator patient={patient} onDone={refresh} isPharmacist={isPharmacist} />}
          {current.id === 'pk' && <PkChart patient={patient} />}
          {current.id === 'twin' && <TwinView />}
          {current.id === 'audit' && <AuditLog />}
          {current.id === 'privacy' && <PrivacyModel isPharmacist={isPharmacist} />}
          {current.id === 'about' && <About />}
        </div>
      </main>
    </div>
  )
}
