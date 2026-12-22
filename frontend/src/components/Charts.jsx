import { AnimatedNumber } from './StatCard.jsx'
import { EmptyState } from './ui.jsx'
export const CHART_COLORS = ['#14b8a6', '#14213d', '#2563eb', '#f59e0b', '#db2777', '#7c3aed', '#0891b2', '#dc2626']
export function DonutChart({ title, items, centerLabel }) {
  const data = (items || []).filter((i) => Number(i.value) > 0)
  const total = data.reduce((s, i) => s + Number(i.value), 0)
  let offset = 0
  return (
    <section className="card chart-card">
      <div className="card-heading"><h3>{title}</h3><span className="chart-total">{total} total</span></div>
      {total === 0 ? <EmptyState title="No data yet" detail="Chart will appear when cases are added." /> : (
        <div className="donut-layout">
          <div className="donut-wrap">
            <svg className="donut" viewBox="0 0 120 120" role="img" aria-label={`${title}: ${data.map((d) => `${d.label} ${d.value}`).join(', ')}`}>
              <circle className="donut-track" cx="60" cy="60" r="46" pathLength="100" />
              {data.map((item, index) => {
                const share = (Number(item.value) / total) * 100
                const seg = (
                  <circle key={item.label} className="donut-segment" cx="60" cy="60" r="46" pathLength="100"
                    stroke={CHART_COLORS[index % CHART_COLORS.length]}
                    strokeDasharray={`${Math.max(0, share - 1.2)} ${100 - Math.max(0, share - 1.2)}`}
                    strokeDashoffset={-offset} style={{ animationDelay: `${index * 110}ms` }}>
                    <title>{item.label}: {item.value} ({Math.round(share)}%)</title>
                  </circle>
                )
                offset += share
                return seg
              })}
            </svg>
            <div className="donut-center"><strong><AnimatedNumber value={total} /></strong><span>{centerLabel || 'Cases'}</span></div>
          </div>
          <ul className="chart-legend">
            {data.map((item, index) => (
              <li key={item.label}>
                <span className="legend-dot" style={{ background: CHART_COLORS[index % CHART_COLORS.length] }} />
                <span className="legend-label">{item.label}</span><strong>{item.value}</strong>
                <span className="legend-share">{Math.round((Number(item.value) / total) * 100)}%</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  )
}
export function BarChart({ title, items }) {
  const data = items || []
  const max = Math.max(1, ...data.map((i) => Number(i.value) || 0))
  const total = data.reduce((s, i) => s + (Number(i.value) || 0), 0)
  return (
    <section className="card chart-card">
      <div className="card-heading"><h3>{title}</h3><span className="chart-total">{total} total</span></div>
      {total === 0 ? <EmptyState title="No data yet" detail="Chart will appear when records are available." /> : (
        <div className="bars" role="img" aria-label={`${title}: ${data.map((d) => `${d.label} ${d.value}`).join(', ')}`}>
          {data.map((item, index) => (
            <div className="bar-row" key={item.label} title={`${item.label}: ${item.value}`}>
              <span className="bar-label">{item.label}</span>
              <div className="bar-track"><div className="bar-fill" style={{
                width: `${item.value ? Math.max(4, (item.value / max) * 100) : 0}%`,
                background: CHART_COLORS[index % CHART_COLORS.length],
                animationDelay: `${index * 80}ms`,
              }} /></div>
              <strong>{item.value}</strong>
            </div>
          ))}
        </div>
      )}
    </section>
  )
}
export function RadialProgress({ value, label }) {
  const percent = Math.max(0, Math.min(100, Number(value) || 0))
  return (
    <div className="radial-wrap" role="img" aria-label={`${label}: ${percent}%`}>
      <svg className="radial" viewBox="0 0 120 120">
        <circle className="donut-track" cx="60" cy="60" r="46" pathLength="100" />
        <circle className="radial-segment" cx="60" cy="60" r="46" pathLength="100" strokeDasharray={`${percent} ${100 - percent}`}>
          <title>{label}: {percent}%</title>
        </circle>
      </svg>
      <div className="donut-center"><strong><AnimatedNumber value={percent} />%</strong><span>{label}</span></div>
    </div>
  )
}
export function ProgressBar({ value }) {
  const percent = Math.max(0, Math.min(100, Number(value) || 0))
  return (
    <div className="progress-cell" title={`Workflow progress ${percent}%`}>
      <div className="progress-track" role="progressbar" aria-valuenow={percent} aria-valuemin="0" aria-valuemax="100">
        <div className="progress-fill" style={{ width: `${percent}%` }} />
      </div>
      <span>{percent}%</span>
    </div>
  )
}
