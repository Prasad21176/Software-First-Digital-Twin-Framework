import { useState } from 'react'
import { api, setToken } from '../api'
import { Icon } from './Icons'

const HIGHLIGHTS = [
  {
    icon: 'activity',
    title: 'Multi-Sensor Fusion & Sham Detection',
    detail: '5-sensor fusion and label-free sham-event detection.',
  },
  {
    icon: 'capsule',
    title: 'GI Digital Twin & BLE Chip Budget',
    detail: '3-level GI-transit digital twin and virtual BLE chip budget.',
  },
  {
    icon: 'shield',
    title: 'Pharmacokinetics, Privacy & Audit',
    detail: 'LSTM pharmacokinetics, differential privacy metrics and tamper-evident audit.',
  },
]

export default function Login({ onLogin }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const handleAutofillAnim = (e) => {
    if (e.animationName === 'biscAutofillStart' || e.animationName === 'biscAutofillCancel') {
      e.currentTarget.style.backgroundColor = '#0B2235'
      e.currentTarget.style.color = '#FFFFFF'
    }
  }

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      const r = await api.login(username.trim(), password)
      setToken(r.access_token)
      onLogin({ username: r.username, role: r.role, patient_id: r.patient_id })
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="login-wrap">
      <div className="login-lab-layer" aria-hidden="true" />
      <div className="login-ambient-glow" aria-hidden="true" />

      <div className="login-shell">
        <section className="login-art" aria-label="BISC Research Platform Overview">
          <div className="login-brand-row">
            <div className="capsule" aria-hidden="true">
              <span />
              <span />
            </div>
            <span className="login-kicker">BISC · Pharmaceutical Research Platform</span>
          </div>

          <h1>
            Software-First
            <br />
            <span>Digital Twin Framework</span>
          </h1>

          <p className="login-art-sub">
            An in-silico research console for ingestible smart-capsule adherence verification, GI-transit modelling, and personalised pharmacokinetics.
          </p>

          <ul className="login-pillars">
            {HIGHLIGHTS.map((item) => (
              <li key={item.title} className="login-pillar-card">
                <span className="login-pillar-ico" aria-hidden="true">
                  <Icon name={item.icon} size={18} />
                </span>
                <span className="login-pillar-copy">
                  <strong>{item.title}</strong>
                  <span>{item.detail}</span>
                </span>
              </li>
            ))}
          </ul>
        </section>

        <div className="login-panel">
          <form className="login-card" onSubmit={submit} noValidate>
            <div className="login-card-head">
              <span className="login-card-tag">Research Access</span>
              <h2>Sign in to BISC</h2>
              <p>Pharmacist and patient consoles · synthetic data only</p>
            </div>

            <div className="lux-fields">
              <div className="lux-field">
                <label className="lux-field-label" htmlFor="login-username">
                  <span>Username</span>
                  <span className="lux-field-hint">Account ID</span>
                </label>
                <div className="lux-input-box">
                  <span className="lux-input-icon" aria-hidden="true">
                    <Icon name="user" size={17} />
                  </span>
                  <input
                    id="login-username"
                    className="lux-input"
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    onAnimationStart={handleAutofillAnim}
                    placeholder="Enter your username"
                    autoComplete="username"
                    required
                  />
                </div>
              </div>

              <div className="lux-field">
                <label className="lux-field-label" htmlFor="login-password">
                  <span>Password</span>
                  <span className="lux-field-hint">Credentials</span>
                </label>
                <div className="lux-input-box">
                  <span className="lux-input-icon" aria-hidden="true">
                    <Icon name="lock" size={17} />
                  </span>
                  <input
                    id="login-password"
                    className="lux-input"
                    type={showPassword ? 'text' : 'password'}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    onAnimationStart={handleAutofillAnim}
                    placeholder="Enter your password"
                    autoComplete="current-password"
                    required
                  />
                  <button
                    type="button"
                    className="lux-pw-toggle"
                    onClick={() => setShowPassword((v) => !v)}
                    aria-pressed={showPassword}
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                  >
                    {showPassword ? 'Hide' : 'Show'}
                  </button>
                </div>
              </div>
            </div>

            {error && (
              <div className="error" role="alert">
                {error}
              </div>
            )}

            <button type="submit" className="btn primary login-submit" disabled={busy}>
              {busy ? 'Signing in…' : 'Sign in'}
            </button>

            <p className="hint">
              Demo accounts created on first backend start: <code>pharmacist</code> and <code>patient01</code> (password = your <code>DEMO_PASSWORD</code>).
            </p>
          </form>
        </div>
      </div>

      <footer className="login-footer" aria-label="Platform Notice">
        BISC Research Platform | Academic Research Prototype | Synthetic Data Only
      </footer>
    </div>
  )
}