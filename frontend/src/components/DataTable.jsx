import { EmptyState } from './ui.jsx'
// columns: [{key,label,render?}] rows keyed by row.id
export default function DataTable({ columns, rows, emptyTitle = 'No records found', emptyDetail, onRowClick }) {
  if (!rows || rows.length === 0) return <EmptyState title={emptyTitle} detail={emptyDetail} />
  return (
    <div className="table-wrap">
      <table>
        <thead><tr>{columns.map((c) => <th key={c.key}>{c.label}</th>)}</tr></thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={row.id ?? i} className={onRowClick ? 'clickable' : ''} style={{ animationDelay: `${Math.min(i, 12) * 35}ms` }}
              onClick={onRowClick ? () => onRowClick(row) : undefined}>
              {columns.map((c) => <td key={c.key}>{c.render ? c.render(row) : row[c.key]}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
