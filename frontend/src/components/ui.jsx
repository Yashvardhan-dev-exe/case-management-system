import Icon from './Icon.jsx'
export const show = (v) => (v === null || v === undefined || v === '' ? '—' : v)
export const caseId = (id) => `CASE-${String(id).padStart(3, '0')}`
export function initials(name) {
  return String(name || '?').trim().split(/\s+/).slice(0, 2).map((w) => w[0]).join('').toUpperCase() || '?'
}
export function formatDate(value) {
  if (!value) return '—'
  const d = new Date(value)
  return Number.isNaN(d.getTime()) ? value : d.toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' })
}
export function formatDateTime(value) {
  if (!value) return '—'
  const d = new Date(value)
  return Number.isNaN(d.getTime()) ? value
    : d.toLocaleString(undefined, { day: 'numeric', month: 'short', year: 'numeric', hour: 'numeric', minute: '2-digit' })
}
export function timeAgo(value) {
  if (!value) return ''
  const seconds = Math.max(0, (Date.now() - new Date(value).getTime()) / 1000)
  if (seconds < 3600) return `${Math.max(1, Math.round(seconds / 60))} min ago`
  if (seconds < 86400) return `${Math.round(seconds / 3600)} hr ago`
  return `${Math.round(seconds / 86400)} day(s) ago`
}
export function countBy(rows, key) {
  const counts = new Map()
  for (const row of rows || []) {
    const label = row?.[key] || 'Unknown'
    counts.set(label, (counts.get(label) || 0) + 1)
  }
  return [...counts.entries()].map(([label, value]) => ({ label, value })).sort((a, b) => b.value - a.value)
}
export function Field({ label, children, error, required }) {
  return (
    <label className={`field${error ? ' field-invalid' : ''}`}>
      <span>{label}{required && <span className="required-mark" aria-hidden="true"> *</span>}</span>
      {children}
      {error && <span className="field-error" role="alert">{error}</span>}
    </label>
  )
}
export function Avatar({ name }) {
  return <span className="avatar" aria-hidden="true">{initials(name)}</span>
}
export function EmptyState({ title, detail }) {
  return (
    <div className="empty-state">
      <span className="empty-icon"><Icon name="empty" /></span>
      <strong>{title}</strong>
      {detail && <p>{detail}</p>}
    </div>
  )
}
export function Skeleton() {
  return (
    <div className="skeleton-wrap" aria-label="Loading" role="status">
      <div className="skeleton skeleton-title" />
      <div className="skeleton-grid">
        <div className="skeleton skeleton-card" /><div className="skeleton skeleton-card" />
        <div className="skeleton skeleton-card" /><div className="skeleton skeleton-card" />
      </div>
      <div className="skeleton skeleton-panel" />
    </div>
  )
}
export function PageHeader({ title, subtitle, children }) {
  return (
    <header className="page-header">
      <div><h2>{title}</h2>{subtitle && <p className="muted">{subtitle}</p>}</div>
      {children && <div className="header-actions">{children}</div>}
    </header>
  )
}
