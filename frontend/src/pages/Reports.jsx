import StatCard from '../components/StatCard.jsx'
import StatusBadge from '../components/StatusBadge.jsx'
import DataTable from '../components/DataTable.jsx'
import Icon from '../components/Icon.jsx'
import { DonutChart, BarChart, ProgressBar, RadialProgress } from '../components/Charts.jsx'
import { Avatar, EmptyState, Field, PageHeader, countBy, show } from '../components/ui.jsx'
export default function Reports({ ctx }) {
  const { reports, reportFilters, setReportFilters, loadReports, choices, downloadCsv, loading } = ctx
  const set = (key, value) => setReportFilters({ ...reportFilters, [key]: value })
  return (
    <div className="reports-page">
      <PageHeader title="Reports" subtitle="Performance, completion and employee workload · Administrator only">
        <button type="button" className="secondary" onClick={() => window.print()}><Icon name="print" /> Print / PDF</button>
        <button type="button" onClick={downloadCsv}><Icon name="download" /> Export CSV / Excel</button>
      </PageHeader>
      <form className="filter-bar no-print" onSubmit={(e) => { e.preventDefault(); loadReports(reportFilters) }}>
        {[['priority','All priorities',choices.priority || []],['insurance','All insurance',choices.insurance || []],
          ['overall_status','All statuses',choices.overall_status || []]].map(([key, label, options]) => (
          <select key={key} value={reportFilters[key]} onChange={(e) => set(key, e.target.value)}>
            <option value="">{label}</option>{options.map((v) => <option key={v} value={v}>{v}</option>)}
          </select>))}
        <Field label="Created from"><input type="date" value={reportFilters.created_from} onChange={(e) => set('created_from', e.target.value)} /></Field>
        <Field label="Created to"><input type="date" value={reportFilters.created_to} onChange={(e) => set('created_to', e.target.value)} /></Field>
        <Field label="Start from"><input type="date" value={reportFilters.start_from} onChange={(e) => set('start_from', e.target.value)} /></Field>
        <Field label="Start to"><input type="date" value={reportFilters.start_to} onChange={(e) => set('start_to', e.target.value)} /></Field>
        <button type="submit" className="secondary">Apply</button>
      </form>
      {!reports && !loading && (
        <section className="card"><EmptyState title="No report loaded"
          detail="Apply filters to load report metrics, charts and results together." /></section>
      )}
      {reports && (
        <>
          <section className="stat-grid stat-grid-4 reports-kpis">
            <StatCard index={0} label="Total Clients" value={reports.summary.total_clients} icon="clients" />
            <StatCard index={1} label="Active" value={reports.summary.active_count} icon="check" tone="green" />
            <StatCard index={2} label="Critical" value={reports.summary.critical_count} icon="alert" tone="red" />
            <StatCard index={3} label="Workflow Completion" value={reports.summary.workflow_completion} icon="check" tone="blue"
              hint={`${reports.summary.completed_count ?? 0} completed · avg progress ${reports.summary.average_progress ?? 0}%`} />
          </section>
          {reports.results.length > 0 && (
            <>
              <div className="two-col summary-charts">
                <DonutChart title="Clients by Priority" items={countBy(reports.results, 'priority_level')} centerLabel="Clients" />
                <BarChart title="Clients by Status" items={countBy(reports.results, 'overall_status')} />
              </div>
              <BarChart title="Clients by Insurance" items={countBy(reports.results, 'insurance')} />
            </>
          )}
          {(reports.employee_performance || []).length > 0 ? (
            <BarChart title="Employee Workload (Cases by Assignee)"
              items={reports.employee_performance.map((r) => ({ label: `${r.name} (${r.role})`, value: r.cases }))} />
          ) : (
            <section className="card"><EmptyState title="No employee assignment data"
              detail="Assign a BCBA or intake coordinator to clients to see the employee performance chart." /></section>
          )}
          <section className="card">
            <div className="card-heading"><h3>Employee Performance</h3>
              <span className="chart-total">From BCBA / coordinator assignments</span></div>
            <DataTable rows={(reports.employee_performance || []).map((r, i) => ({ ...r, id: i }))}
              emptyTitle="No assignments yet" emptyDetail="Assign a BCBA or intake coordinator to clients to see workload here."
              columns={[
                { key: 'name', label: 'Employee', render: (r) => (
                  <span className="person-cell"><Avatar name={r.name} /><span><strong>{r.name}</strong><small>{r.role}</small></span></span>) },
                { key: 'cases', label: 'Cases' }, { key: 'active', label: 'Active' },
                { key: 'critical', label: 'Critical' }, { key: 'completed', label: 'Completed' },
                { key: 'avg', label: 'Avg Progress', render: (r) => <ProgressBar value={r.average_progress} /> },
              ]} />
          </section>
          <section className="card">
            <div className="card-heading"><h3>Report Results</h3><span className="chart-total">{reports.count} client(s)</span></div>
            <DataTable rows={reports.results} emptyTitle="No matching clients" emptyDetail="Try different report filters."
              columns={[
                { key: 'client', label: 'Client', render: (r) => r.client_name },
                { key: 'insurance', label: 'Insurance', render: (r) => show(r.insurance) },
                { key: 'status', label: 'Status', render: (r) => <StatusBadge value={r.overall_status} /> },
                { key: 'step', label: 'Current Step', render: (r) => show(r.current_workflow_stage) },
                { key: 'progress', label: 'Progress', render: (r) => <ProgressBar value={r.workflow_progress} /> },
                { key: 'priority', label: 'Priority', render: (r) => <span className="priority-cell"><StatusBadge value={r.priority_level} /><strong>{r.priority_score}</strong></span> },
                { key: 'bcba', label: 'BCBA', render: (r) => show(r.assigned_bcba) },
                { key: 'coord', label: 'Coordinator', render: (r) => show(r.assigned_intake_coordinator) },
                { key: 'waiting', label: 'Waiting', render: (r) => r.waiting_days },
              ]} />
          </section>
        </>
      )}
    </div>
  )
}
