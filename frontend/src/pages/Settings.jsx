import { useState } from 'react'
import StatusBadge from '../components/StatusBadge.jsx'
import Icon from '../components/Icon.jsx'
import { Avatar, Field, PageHeader } from '../components/ui.jsx'
const PREF_KEY = 'smartcase-notification-prefs'
export default function Settings({ ctx }) {
  const { user, changePassword, onLogout, submitting } = ctx
  const [form, setForm] = useState({ current: '', next: '', confirm: '' })
  const [localError, setLocalError] = useState('')
  const [prefs, setPrefs] = useState(() => {
    try { return { attention: true, upcoming: true, weekly: false, ...JSON.parse(localStorage.getItem(PREF_KEY) || '{}') } }
    catch { return { attention: true, upcoming: true, weekly: false } }
  })
  function savePrefs(next) { setPrefs(next); localStorage.setItem(PREF_KEY, JSON.stringify(next)) }
  function submit(event) {
    event.preventDefault()
    if (form.next.length < 8) { setLocalError('New password must be at least 8 characters.'); return }
    if (form.next !== form.confirm) { setLocalError('New passwords do not match.'); return }
    setLocalError('')
    changePassword(form.current, form.next, () => setForm({ current: '', next: '', confirm: '' }))
  }
  return (
    <>
      <PageHeader title="Settings" subtitle="Profile, password and preferences" />
      <div className="two-col">
        <section className="card">
          <h3>Profile</h3>
          <div className="person-cell large"><Avatar name={user.name || user.username} />
            <div><strong>{user.name || user.username}</strong><p className="muted">@{user.username}</p></div>
          </div>
          <dl className="detail-grid single">
            <div><dt>Role</dt><dd><StatusBadge value={user.role} /></dd></div>
            <div><dt>Account Type</dt><dd>{user.source === 'django' ? 'Django administrator' : 'Employee account'}</dd></div>
          </dl>
          <button type="button" className="danger" onClick={onLogout}><Icon name="logout" /> Logout</button>
        </section>
        <section className="card">
          <h3>Change Password</h3>
          <form className="stack-form" onSubmit={submit}>
            <Field label="Current Password">
              <input type="password" autoComplete="current-password" required value={form.current}
                onChange={(e) => setForm({ ...form, current: e.target.value })} />
            </Field>
            <Field label="New Password">
              <input type="password" autoComplete="new-password" required value={form.next}
                onChange={(e) => setForm({ ...form, next: e.target.value })} />
            </Field>
            <Field label="Confirm New Password">
              <input type="password" autoComplete="new-password" required value={form.confirm}
                onChange={(e) => setForm({ ...form, confirm: e.target.value })} />
            </Field>
            {localError && <p className="error" role="alert"><Icon name="alert" />{localError}</p>}
            <button type="submit" disabled={submitting}>{submitting ? 'Updating…' : 'Update Password'}</button>
          </form>
        </section>
      </div>
      <section className="card">
        <h3>Notification Preferences</h3>
        <p className="muted">Saved on this device only.</p>
        {[['attention','Needs-attention alerts'],['upcoming','Upcoming start reminders'],['weekly','Weekly summary']]
          .map(([key, label]) => (
            <label className="check-field block" key={key}>
              <input type="checkbox" checked={prefs[key]}
                onChange={(e) => savePrefs({ ...prefs, [key]: e.target.checked })} /> {label}
            </label>))}
      </section>
    </>
  )
}
