import { useEffect, useState } from 'react'
import Icon from './Icon.jsx'
export function AnimatedNumber({ value }) {
  const numeric = Number(value)
  const [display, setDisplay] = useState(Number.isFinite(numeric) ? 0 : value)
  useEffect(() => {
    if (!Number.isFinite(numeric)) { setDisplay(value); return undefined }
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) { setDisplay(numeric); return undefined }
    let frame
    const start = performance.now()
    const tick = (now) => {
      const progress = Math.min(1, (now - start) / 700)
      setDisplay(Math.round(numeric * (1 - Math.pow(1 - progress, 3))))
      if (progress < 1) frame = requestAnimationFrame(tick)
    }
    frame = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(frame)
  }, [numeric, value])
  return <>{display}</>
}
export default function StatCard({ label, value, hint, icon, tone = 'teal', index = 0 }) {
  return (
    <article className="stat-card" style={{ animationDelay: `${index * 60}ms` }}>
      <div className="stat-top">
        <span className="stat-label">{label}</span>
        {icon && <span className={`stat-icon tone-${tone}`}><Icon name={icon} /></span>}
      </div>
      <strong className="stat-value"><AnimatedNumber value={value} /></strong>
      {hint && <span className="stat-hint">{hint}</span>}
    </article>
  )
}
