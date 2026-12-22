import { useMemo, useState } from 'react'
import StatusBadge from '../components/StatusBadge.jsx'
import DataTable from '../components/DataTable.jsx'
import SearchBar from '../components/SearchBar.jsx'
import { ProgressBar } from '../components/Charts.jsx'
import { Avatar, PageHeader, caseId, formatDate, show } from '../components/ui.jsx'
// Cases are the same records as Clients, shown as a case-work queue.
// There is no separate Case model in the backend.
export default function Cases({ ctx }) {
  const { clients, openClient } = ctx
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('')
  const [priority, setPriority] = useState('')
  const [sort, setSort] = useState('priority')
  const statuses = useMemo(() => [...new Set(clients.map((c) => c.overall_status))], [clients])
  const rows = useMemo(() => {
    let out = clients.filter((c) =>
      (!search || `${c.client_name} ${caseId(c.id)} ${c.assigned_bcba || ''} ${c.assigned_intake_coordinator || ''}`.toLowerCase().includes(search.toLowerCase())) &&
      (!status || c.overall_status === status) &&
      (!priority || c.priority_level === priority))
    out = [...out].sort((a, b) =>
      sort === 'due' ? String(a.expected_start_date || '9999').localeCompare(String(b.expected_start_date || '9999'))
      : sort === 'progress' ? (a.workflow_progress || 0) - (b.workflow_progress || 0)
      : sort === 'name' ? a.client_name.localeCompare(b.client_name)
      : (b.priority_score || 0) - (a.priority_score || 0))
    return out
  }, [clients, search, status, priority, sort])
  return (
    <>
      <PageHeader title="Case Management" subtitle={`${rows.length} case(s) · click a case to open detail and workflow`} />
      <div className="filter-bar">
        <SearchBar value={search} onChange={setSearch} placeholder="Search case, client, assignee…" />
        <select value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">All statuses</option>{statuses.map((v) => <option key={v} value={v}>{v}</option>)}
        </select>
        <select value={priority} onChange={(e) => setPriority(e.target.value)}>
          <option value="">All priorities</option>
          {['Critical','High','Medium','Low'].map((v) => <option key={v} value={v}>{v}</option>)}
        </select>
        <select value={sort} onChange={(e) => setSort(e.target.value)} aria-label="Sort cases">
          <option value="priority">Sort: Priority score</option>
          <option value="due">Sort: Expected start</option>
          <option value="progress">Sort: Workflow progress</option>
          <option value="name">Sort: Client name</option>
        </select>
      </div>
      <section className="card">
        <DataTable rows={rows} emptyTitle="No cases match" emptyDetail="Try different search or filters."
          onRowClick={(row) => openClient(row.id)}
          columns={[
            { key: 'case', label: 'Case', render: (r) => (
              <span className="person-cell"><Avatar name={r.client_name} /><span><strong>{r.client_name}</strong><small>{caseId(r.id)}</small></span></span>) },
            { key: 'assignee', label: 'Assigned', render: (r) => show(r.assigned_bcba || r.assigned_intake_coordinator) },
            { key: 'priority', label: 'Priority', render: (r) => <span className="priority-cell"><StatusBadge value={r.priority_level} /><strong>{r.priority_score}</strong></span> },
            { key: 'status', label: 'Status', render: (r) => <StatusBadge value={r.overall_status} /> },
            { key: 'stage', label: 'Current Stage', render: (r) => show(r.current_workflow_stage) },
            { key: 'progress', label: 'Progress', render: (r) => <ProgressBar value={r.workflow_progress} /> },
            { key: 'due', label: 'Expected Start', render: (r) => formatDate(r.expected_start_date) },
          ]} />
      </section>
    </>
  )
}
