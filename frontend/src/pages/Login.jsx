import { useState } from 'react'
import Icon from '../components/Icon.jsx'
export default function Login({ onLogin, error, submitting }) {
  const [username, setUsername] = useState(() => localStorage.getItem('smartcase-username') || '')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [remember, setRemember] = useState(Boolean(localStorage.getItem('smartcase-username')))
  const [localError, setLocalError] = useState('')
  function submit(event) {
    event.preventDefault()
    if (!username.trim()) { setLocalError('Username is required.'); return }
    if (!password) { setLocalError('Password is required.'); return }
    setLocalError('')
    if (remember) localStorage.setItem('smartcase-username', username.trim())
    else localStorage.removeItem('smartcase-username')
    onLogin(username.trim(), password)
  }
  return (
    <main className="login-page">
      <section className="login-brand">
        <div className="login-brand-top"><span className="brand-mark light">S</span><strong>SmartCase</strong></div>
        <div>
          <h1>Manage every case<br />with <span>clarity.</span></h1>
          <p>Centralised ABA case records, workflow tracking, employee management and reporting — in one secure workspace.</p>
          <ul className="login-features">
            <li><Icon name="dashboard" /> Live dashboard &amp; analytics</li>
            <li><Icon name="cases" /> 27-step workflow tracking</li>
            <li><Icon name="reports" /> Reports &amp; CSV export</li>
          </ul>
        </div>
        <p className="login-foot">Smart Case Management System</p>
      </section>
      <section className="login-panel">
        <form className="login-form" onSubmit={submit} noValidate>
          <h2>Welcome back</h2>
          <p className="muted">Sign in with your employee or administrator account.</p>
          <label className="field"><span>Username</span>
            <input value={username} autoComplete="username" placeholder="Enter username"
              onChange={(e) => setUsername(e.target.value)} required />
          </label>
          <label className="field"><span>Password</span>
            <span className="password-wrap">
              <input type={showPassword ? 'text' : 'password'} value={password} autoComplete="current-password"
                placeholder="Enter password" onChange={(e) => setPassword(e.target.value)} required />
              <button type="button" className="password-toggle" onClick={() => setShowPassword(!showPassword)}>
                {showPassword ? 'Hide' : 'Show'}
              </button>
            </span>
          </label>
          <label className="check-field">
            <input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)} />
            Remember my username
          </label>
          {(localError || error) && <p className="error" role="alert"><Icon name="alert" />{localError || error}</p>}
          <button type="submit" className="primary-large" disabled={submitting}>
            {submitting ? 'Signing in…' : 'Sign In'}
          </button>
        </form>
      </section>
    </main>
  )
}
