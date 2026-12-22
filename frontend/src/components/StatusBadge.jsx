import { show } from './ui.jsx'
export default function StatusBadge({ value }) {
  const slug = String(value || '').toLowerCase().replace(/[^a-z]+/g, '-')
  return <span className={`badge badge-${slug}`}><span className="badge-dot" />{show(value)}</span>
}
