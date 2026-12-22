import StatCard from '../components/StatCard.jsx'
import StatusBadge from '../components/StatusBadge.jsx'
import DataTable from '../components/DataTable.jsx'
import Icon from '../components/Icon.jsx'
import { DonutChart, BarChart, ProgressBar } from '../components/Charts.jsx'
import { Avatar, EmptyState, PageHeader, Skeleton, caseId, formatDate, show, timeAgo } from '../components/ui.jsx'
export default function Dashboard({ ctx }) {
  const { dashboard, loading, loadDashboard, openClient, setTab, user, isAdmin } = ctx
  if (loading && !dashboard) return <Skeleton />
  if (!dashboard) return <EmptyState title="Dashboard unavailable" detail="Check that Django is running on port 8000, then refresh." />
  const s = dashboard.stats
  const recent = dashboard.recent_clients?.length ? dashboard.recent_clients : dashboard.priority_queue
  return (
    <>
      <PageHeader title={`Welcome back, ${(user.name || user.username || '').split(' ')[0]}`}
        subtitle="Here's what's happening with the cases today.">
        <button type="button" className="secondary" onClick={loadDashboard}><Icon name="refresh" /> Refresh</button>
      </PageHeader>
      <section className="stat-grid stat-grid-4">
        <StatCard index={0} label="Total Clients" value={s.total_cases} icon="clients" hint="All cases in the system" />
        <StatCard index={1} label="Active Cases" value={s.active_cases} icon="cases" tone="blue" hint={`${s.ready_to_start} ready to start`} />
        <StatCard index={2} label="Pending Intake" value={s.pending_intake} icon="clock" tone="amber" hint={`${s.assessment_scheduled} assessment scheduled`} />
        <StatCard index={3} label="Therapy Started" value={s.therapy_started} icon="check" tone="green" hint={`${s.upcoming_start_count} upcoming start(s)`} />
      </section>
      <div className="dashboard-grid">
        <div className="dashboard-main">
          <section className="card">
            <div className="card-heading"><h3>Recent Cases</h3>
              <button type="button" className="link" onClick={() => setTab('cases')}>View all</button></div>
            <DataTable rows={recent} emptyTitle="No cases yet" emptyDetail="Add a client to see cases here."
              onRowClick={(row) => openClient(row.id)}
              columns={[
                { key: 'client', label: 'Client', render: (r) => (
                  <span className="person-cell"><Avatar name={r.client_name} /><span><strong>{r.client_name}</strong><small>{caseId(r.id)}</small></span></span>) },
                { key: 'status', label: 'Status', render: (r) => <StatusBadge value={r.overall_status} /> },
                { key: 'priority', label: 'Priority', render: (r) => <StatusBadge value={r.priority_level} /> },
                { key: 'progress', label: 'Workflow', render: (r) => <ProgressBar value={r.workflow_progress} /> },
                { key: 'updated', label: 'Updated', render: (r) => timeAgo(r.updated_at) || formatDate(r.updated_at) },
              ]} />
          </section>
          <div className="two-col">
            <DonutChart title="Cases by Status" items={dashboard.status_chart} />
            <BarChart title="Cases by Insurance" items={dashboard.insurance_chart} />
          </div>
          <section className="card">
            <div className="card-heading"><h3>Needs Attention</h3><span className="chart-total">{dashboard.attention_items.length} item(s)</span></div>
            {dashboard.attention_items.length === 0
              ? <EmptyState title="All clear" detail="Nothing needs attention right now." />
              : <ul className="attention-list">{dashboard.attention_items.map((item, i) => (
                  <li key={`${item.client_id}-${i}`}>
                    <button type="button" className="link" onClick={() => openClient(item.client_id)}>{item.client_name}</button>
                    <strong>{item.title}</strong><span>{item.detail}</span>
                  </li>))}</ul>}
          </section>
        </div>
        <aside className="dashboard-side">
          <section className="card">
            <h3>Quick Actions</h3>
            <div className="quick-actions">
              <button type="button" onClick={() => setTab('clients')}><Icon name="clients" /><span><strong>Clients</strong><small>View and manage client records</small></span></button>
              <button type="button" onClick={() => setTab('cases')}><Icon name="cases" /><span><strong>Cases</strong><small>Track workflow and priority</small></span></button>
              {isAdmin && <button type="button" onClick={() => setTab('employees')}><Icon name="employees" /><span><strong>Employees</strong><small>Roles and account access</small></span></button>}
              {isAdmin && <button type="button" onClick={() => setTab('reports')}><Icon name="reports" /><span><strong>Reports</strong><small>Analytics and CSV export</small></span></button>}
            </div>
          </section>
          <section className="card">
            <h3>Upcoming Starts</h3>
            {dashboard.upcoming_starts.length === 0
              ? <EmptyState title="No upcoming starts" detail="Scheduled start dates will appear here." />
              : <ul className="simple-list">{dashboard.upcoming_starts.map((c) => (
                  <li key={c.id}>
                    <button type="button" className="link" onClick={() => openClient(c.id)}>{c.client_name}</button>
                    <span>{formatDate(c.expected_start_date)}</span>
                  </li>))}</ul>}
          </section>
          <section className="card">
            <h3>Recent Activity</h3>
            {!dashboard.recent_activity?.length
              ? <EmptyState title="No activity yet" detail="Case and workflow updates will appear here." />
              : <ul className="activity-list">{dashboard.recent_activity.map((item, i) => (
                  <li key={i}>
                    <span className="activity-dot" />
                    <div>
                      <button type="button" className="link" onClick={() => openClient(item.client_id)}>{item.client_name}</button>
                      <span> {item.title.toLowerCase()}{item.by ? ` by ${item.by}` : ''}</span>
                      <small>{timeAgo(item.at)}</small>
                    </div>
                  </li>))}</ul>}
          </section>
          <section className="card">
            <h3>Priority Queue</h3>
            {dashboard.priority_queue.length === 0
              ? <EmptyState title="No active clients" detail="Active cases will appear here." />
              : <ul className="simple-list">{dashboard.priority_queue.map((c) => (
                  <li key={c.id}>
                    <button type="button" className="link" onClick={() => openClient(c.id)}>{c.client_name}</button>
                    <span className="priority-cell"><StatusBadge value={c.priority_level} /><strong>{show(c.priority_score)}</strong></span>
                  </li>))}</ul>}
          </section>
        </aside>
      </div>
    </>
  )
}
