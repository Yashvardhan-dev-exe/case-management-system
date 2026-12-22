import { useEffect, useRef, useState } from 'react'
import StatCard from '../components/StatCard.jsx'
import StatusBadge from '../components/StatusBadge.jsx'
import DataTable from '../components/DataTable.jsx'
import SearchBar from '../components/SearchBar.jsx'
import Icon from '../components/Icon.jsx'
import { DonutChart, BarChart, ProgressBar, RadialProgress } from '../components/Charts.jsx'
import { Avatar, EmptyState, Field, PageHeader, caseId, countBy, formatDate, formatDateTime, show } from '../components/ui.jsx'
import { EMPTY_CLIENT, clientFormValues } from '../services/clientForm.jsx'

const PHASES = [
  ['Intake & Eligibility', 1, 6],
  ['Prior Authorization & Setup', 7, 13],
  ['Assessment', 14, 18],
  ['Treatment & Therapy Start', 19, 27],
]

function ClientFormModal({ ctx }) {
  const { clientForm, setClientForm, editingClientId, saveClient, setEditingClientId,
    choices, submitting, clientFieldErrors, setClientFieldErrors } = ctx
  const initial = useRef(JSON.stringify(clientForm))
  const firstField = useRef(null)
  const dirty = JSON.stringify(clientForm) !== initial.current
  const set = (key, value) => {
    setClientForm({ ...clientForm, [key]: value })
    if (clientFieldErrors[key]) setClientFieldErrors({ ...clientFieldErrors, [key]: '' })
  }
  function close() {
    if (submitting) return
    if (dirty && !window.confirm('Discard unsaved changes?')) return
    setClientForm(null); setEditingClientId(null); setClientFieldErrors({})
  }
  useEffect(() => {
    firstField.current?.focus()
    const onKey = (e) => { if (e.key === 'Escape') close() }
    document.addEventListener('keydown', onKey)
    document.body.style.overflow = 'hidden'
    return () => { document.removeEventListener('keydown', onKey); document.body.style.overflow = '' }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dirty, submitting])
  const text = ([key, label, type = 'text', required = false]) => (
    <Field label={label} key={key} required={required} error={clientFieldErrors[key]}>
      <input ref={key === 'client_name' ? firstField : undefined} type={type}
        step={type === 'number' ? 'any' : undefined} min={type === 'number' ? '0' : undefined}
        value={clientForm[key] ?? ''} aria-invalid={Boolean(clientFieldErrors[key])}
        onChange={(e) => set(key, e.target.value)} />
    </Field>
  )
  const select = ([key, label, options, required = false]) => (
    <Field label={label} key={key} required={required} error={clientFieldErrors[key]}>
      <select value={clientForm[key]} onChange={(e) => set(key, e.target.value)}>
        {options.map((v) => <option key={v} value={v}>{v}</option>)}
      </select>
    </Field>
  )
  const rating = ([key, label, max]) => (
    <Field label={label} key={key} error={clientFieldErrors[key]}>
      <input type="number" min="1" max={max} value={clientForm[key]}
        aria-invalid={Boolean(clientFieldErrors[key])} onChange={(e) => set(key, e.target.value)} />
    </Field>
  )
  const check = ([key, label]) => (
    <label className="check-field" key={key}>
      <input type="checkbox" checked={Boolean(clientForm[key])} onChange={(e) => set(key, e.target.checked)} />{label}
    </label>
  )
  return (
    <div className="modal-overlay" onMouseDown={(e) => { if (e.target === e.currentTarget) close() }}>
      <form className="modal client-modal" role="dialog" aria-modal="true"
        aria-label={editingClientId ? 'Edit Client' : 'Add Client'} onSubmit={saveClient} noValidate>
        <header className="modal-header">
          <div>
            <h3>{editingClientId ? 'Edit Client' : 'Add Client'}</h3>
            <p className="muted"><span className="required-mark">*</span> Required fields</p>
          </div>
          <button type="button" className="icon-button" aria-label="Close" onClick={close} disabled={submitting}>
            <Icon name="close" />
          </button>
        </header>
        <div className="modal-body">
          <fieldset className="form-section">
            <legend>Personal Information</legend>
            <div className="form-grid">
              {text(['client_name', 'Client Name', 'text', true])}
              {text(['date_of_birth', 'Date of Birth', 'date', true])}
              {select(['gender', 'Gender', choices.gender || ['Male', 'Female', 'Other'], true])}
              {select(['location', 'Preferred Service Location',
                choices.location || ['Princeton, TX', 'Prosper, TX', 'Celina, TX', 'Frisco, TX'], true])}
              {check(['diagnosis', 'Diagnosis'])}
            </div>
          </fieldset>
          <fieldset className="form-section">
            <legend>Contact Information</legend>
            <div className="form-grid">
              {text(['guardian_name', 'Guardian Name'])}
              {text(['primary_phone', 'Primary Phone', 'tel'])}
              {text(['email', 'Email', 'email'])}
            </div>
          </fieldset>
          <fieldset className="form-section">
            <legend>Insurance</legend>
            <div className="form-grid">
              {select(['insurance', 'Primary Insurance',
                choices.insurance?.length ? choices.insurance : [clientForm.insurance], true])}
              {text(['secondary_insurance', 'Secondary Insurance'])}
              {text(['insurance_plan', 'Insurance Plan'])}
              {text(['member_id', 'Member ID'])}
              {check(['authorization_required', 'Pre-authorization Required'])}
              {check(['location_available', 'Location Available'])}
            </div>
          </fieldset>
          <fieldset className="form-section">
            <legend>Case Assessment</legend>
            <div className="form-grid">
              {rating(['insurance_response', 'Insurance Response (1-5)', 5])}
              {rating(['communication_rating', 'Communication Rating (1-5)', 5])}
              {rating(['client_urgency', 'Client Urgency (1-5)', 5])}
              {rating(['intake_stage', 'Intake Stage (1-6)', 6])}
              {text(['therapy_expected_hours', 'Therapy Expected Hours', 'number'])}
              {text(['waiting_days', 'Waiting Days', 'number'])}
              {select(['overall_status', 'Overall Status',
                choices.overall_status?.length ? choices.overall_status : [clientForm.overall_status]])}
              {text(['expected_start_date', 'Expected Start Date', 'date'])}
            </div>
          </fieldset>
          <fieldset className="form-section">
            <legend>Administration</legend>
            <div className="form-grid">
              <Field label="Assigned BCBA" error={clientFieldErrors.assigned_bcba}>
                <select value={clientForm.assigned_bcba || ''} onChange={(e) => set('assigned_bcba', e.target.value)}>
                  <option value="">Select BCBA</option>
                  {[...new Set([...(choices.bcba_names || []),
                    ...(clientForm.assigned_bcba ? [clientForm.assigned_bcba] : [])])]
                    .map((name) => <option key={name} value={name}>{name}</option>)}
                </select>
              </Field>
              {text(['assigned_intake_coordinator', 'Intake Coordinator'])}
            </div>
            <div className="form-grid notes-grid">
              <Field label="Client Notes">
                <textarea rows="4" value={clientForm.client_notes} onChange={(e) => set('client_notes', e.target.value)} />
              </Field>
              <Field label="Admin Notes (Administrator only)">
                <textarea rows="4" value={clientForm.admin_notes ?? ''} onChange={(e) => set('admin_notes', e.target.value)} />
              </Field>
            </div>
          </fieldset>
        </div>
        <footer className="modal-footer">
          <button type="button" className="secondary" onClick={close} disabled={submitting}>Cancel</button>
          <button type="submit" disabled={submitting}>{submitting ? 'Saving…' : 'Save Client'}</button>
        </footer>
      </form>
    </div>
  )
}

function DeleteClientModal({ ctx }) {
  const { deleteTarget, setDeleteTarget, confirmDeleteClient, submitting } = ctx
  if (!deleteTarget) return null
  return (
    <div className="modal-overlay" onMouseDown={(e) => { if (e.target === e.currentTarget && !submitting) setDeleteTarget(null) }}>
      <section className="modal confirm-modal" role="alertdialog" aria-modal="true" aria-label="Confirm delete client">
        <header className="modal-header"><h3>Delete client?</h3></header>
        <div className="modal-body">
          <p>Delete <strong>{deleteTarget.client_name}</strong> ({caseId(deleteTarget.id)}) and its workflow?
            This cannot be undone.</p>
        </div>
        <footer className="modal-footer">
          <button type="button" className="secondary" disabled={submitting} onClick={() => setDeleteTarget(null)}>Cancel</button>
          <button type="button" className="danger" disabled={submitting} onClick={confirmDeleteClient}>
            {submitting ? 'Deleting…' : 'Delete Client'}
          </button>
        </footer>
      </section>
    </div>
  )
}

function todayLocal() {
  const now = new Date()
  const pad = (n) => String(n).padStart(2, '0')
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
}

function ClientDetail({ ctx }) {
  const { selectedClient: c, setSelectedClient, isAdmin, setEditingClientId, setClientForm,
    requestDeleteClient, workflowDrafts, setWorkflowDrafts, saveWorkflowStep, savingStepId,
    setClientFieldErrors, choices, user } = ctx
  const bcbaNames = choices?.bcba_names || []
  const editorLabel = user ? (user.name && user.name !== user.username
    ? `${user.name} (${user.username})` : (user.name || user.username)) : ''
  const steps = c.workflow_steps || []
  const completed = steps.filter((s) => s.status === 'completed')
    .sort((a, b) => String(b.completed_date || '').localeCompare(String(a.completed_date || '')))
  const firstOpenPhase = PHASES.findIndex(([, from, to]) =>
    steps.some((s) => s.step_number >= from && s.step_number <= to && s.status !== 'completed' && s.applicable))
  const [openPhases, setOpenPhases] = useState(() => new Set([Math.max(0, firstOpenPhase)]))
  const togglePhase = (i) => setOpenPhases((old) => {
    const next = new Set(old); if (next.has(i)) next.delete(i); else next.add(i); return next
  })
  const detailRows = [
    ['Date of Birth', formatDate(c.date_of_birth)], ['Age', c.age], ['Gender', c.gender],
    ['Guardian', c.guardian_name], ['Phone', c.primary_phone], ['Email', c.email],
    ['Location', c.location], ['Diagnosis', c.diagnosis ? 'Yes' : 'No'], ['Insurance', c.insurance],
    ['Secondary Insurance', c.secondary_insurance], ['Insurance Plan', c.insurance_plan],
    ['Member ID', c.member_id], ['Assigned BCBA', c.assigned_bcba],
    ['Intake Coordinator', c.assigned_intake_coordinator], ['Expected Start', formatDate(c.expected_start_date)],
    ['Waiting Days', c.waiting_days], ['Therapy Hours', c.therapy_expected_hours],
    ['Client Notes', c.client_notes],
    ...(isAdmin && 'admin_notes' in c ? [['Admin Notes', c.admin_notes]] : []),
    ['Last Edited By', c.profile_last_edited_by],
    ['Last Edited At', formatDateTime(c.profile_last_edited_at)],
  ]
  return (
    <section className="card">
      <header className="page-header">
        <div className="person-cell large"><Avatar name={c.client_name} />
          <div><h3>{c.client_name}</h3>
            <p className="muted">{caseId(c.id)} · {c.overall_status} · {c.current_workflow_stage}</p></div>
        </div>
        <div className="header-actions">
          {isAdmin && <>
            <button type="button" onClick={() => {
              setEditingClientId(c.id); setClientFieldErrors({}); setClientForm(clientFormValues(c))
            }}><Icon name="edit" /> Edit</button>
            <button type="button" className="danger" onClick={() => requestDeleteClient(c)}>
              <Icon name="trash" /> Delete</button>
          </>}
          <button type="button" className="secondary" onClick={() => setSelectedClient(null)}>Close</button>
        </div>
      </header>
      <div className="detail-summary">
        <RadialProgress value={c.workflow_progress} label="Workflow" />
        <div className="detail-summary-text">
          <h3>Workflow progress</h3><p className="muted">{c.current_workflow_stage}</p>
          <ProgressBar value={c.workflow_progress} />
          <p className="priority-cell"><StatusBadge value={c.priority_level} /><strong>Score {c.priority_score}</strong></p>
        </div>
      </div>
      <dl className="detail-grid">
        {detailRows.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{show(value)}</dd></div>)}
      </dl>
      <h3 className="section-title">Completed Timeline</h3>
      {completed.length === 0
        ? <EmptyState title="No completed steps yet" detail="Completed workflow steps will appear here with date and who updated them." />
        : (
          <ol className="timeline">
            {completed.map((s) => (
              <li key={s.id}>
                <span className="timeline-dot" />
                <div><strong>{s.step_number}. {s.name}</strong>
                  <p className="muted">{formatDate(s.completed_date)} · Completed by {show(s.completed_by)}
                    {s.last_edited_by ? ` · Last updated by ${s.last_edited_by}` : ''}
                    {s.last_edited_at ? ` · ${formatDateTime(s.last_edited_at)}` : ''}</p></div>
              </li>
            ))}
          </ol>
        )}
      <h3 className="section-title">ABA Workflow ({steps.length} steps)</h3>
      {PHASES.map(([title, from, to], phaseIndex) => {
        const phaseSteps = steps.filter((s) => s.step_number >= from && s.step_number <= to)
        const done = phaseSteps.filter((s) => s.status === 'completed').length
        const open = openPhases.has(phaseIndex)
        return (
          <section className="workflow-phase" key={title}>
            <button type="button" className="phase-toggle" aria-expanded={open} onClick={() => togglePhase(phaseIndex)}>
              <span>{title} <small className="muted">Steps {from}–{to}</small></span>
              <span className="muted">{done}/{phaseSteps.length} completed {open ? '▾' : '▸'}</span>
            </button>
            {open && (
              <div className="workflow-list">
                {phaseSteps.map((step) => {
                  const draft = workflowDrafts[step.id] || step
                  const setDraft = (patch) => setWorkflowDrafts({ ...workflowDrafts, [step.id]: { ...draft, ...patch } })
                  const autosaveDraft = (patch) => {
                    const next = { ...draft, ...patch }
                    setWorkflowDrafts({ ...workflowDrafts, [step.id]: next })
                    saveWorkflowStep(step.id, next)
                  }
                  const changeStatus = (value) => {
                    const patch = { status: value }
                    if (value === 'in_progress' || value === 'completed') {
                      // Stamp today's date immediately; a date picked
                      // manually afterwards is respected.
                      patch.completed_date = todayLocal()
                      if (step.requires_bcba_selection) {
                        if (!draft.completed_by && c.assigned_bcba
                            && bcbaNames.includes(c.assigned_bcba)) {
                          patch.completed_by = c.assigned_bcba
                        }
                      } else {
                        patch.completed_by = editorLabel
                      }
                    } else if (value === 'not_applicable') {
                      patch.completed_date = ''
                    }
                    autosaveDraft(patch)
                  }
                  return (
                    <article className="workflow-step" key={step.id}>
                      <div>
                        <strong>{step.step_number}. {step.name}</strong>
                        <p className="muted step-meta"><StatusBadge value={step.status_label || step.status} />
                          <span>{step.date_label}</span>{step.pcp_required ? ' · PCP required' : ''}
                          {!step.applicable ? ' · Not applicable for this insurance' : ''}</p>
                        <p className="muted step-meta">
                          {step.completed_date ? `Completed ${formatDate(step.completed_date)}` : 'Not completed'}
                          {step.completed_by ? ` · by ${step.completed_by}` : ''}
                          {step.last_edited_by ? ` · Last updated by ${step.last_edited_by}` : ''}
                          {step.last_edited_at ? ` · ${formatDateTime(step.last_edited_at)}` : ''}
                        </p>
                      </div>
                      {isAdmin ? (
                        <div className="workflow-edit">
                          <select value={draft.status} onChange={(e) => changeStatus(e.target.value)}>
                            <option value="not_started">Not Started</option><option value="in_progress">In Progress</option>
                            <option value="completed">Completed</option><option value="not_applicable">N/A</option>
                          </select>
                          <input type="date" value={draft.completed_date || ''} onChange={(e) => autosaveDraft({ completed_date: e.target.value })} />
                          {step.requires_bcba_selection ? (
                            <select aria-label="Select BCBA" value={draft.completed_by || ''}
                              onChange={(e) => autosaveDraft({ completed_by: e.target.value })}>
                              <option value="">Select BCBA</option>
                              {[...new Set([...bcbaNames,
                                ...(draft.completed_by ? [draft.completed_by] : [])])]
                                .map((name) => <option key={name} value={name}>{name}</option>)}
                            </select>
                          ) : (
                            <input placeholder="Completed by" disabled
                              title="Automatically set to the logged-in user when started"
                              value={draft.completed_by || step.completed_by || (['in_progress', 'completed'].includes(draft.status) ? editorLabel : '')} />
                          )}
                          <input placeholder="Notes" value={draft.notes || ''} onChange={(e) => setDraft({ notes: e.target.value })} onBlur={() => saveWorkflowStep(step.id, draft)} />
                          <button type="button" disabled={savingStepId === step.id} onClick={() => saveWorkflowStep(step.id)}>
                            {savingStepId === step.id ? 'Saving…' : 'Save'}</button>
                        </div>
                      ) : <p className="muted">{step.status_label} · {show(step.completed_date)} · {show(step.completed_by)} · {show(step.notes)}</p>}
                    </article>
                  )
                })}
              </div>
            )}
          </section>
        )
      })}
    </section>
  )
}

export default function Clients({ ctx }) {
  const { clients, choices, clientFilters, setClientFilters, loadClients, isAdmin, clientForm, setClientForm,
    setEditingClientId, selectedClient, setSelectedClient, openClient, requestDeleteClient,
    setClientFieldErrors } = ctx
  const setFilter = (key, value) => setClientFilters({ ...clientFilters, [key]: value })
  return (
    <>
      <PageHeader title="Client Management" subtitle={`${clients.length} client(s)${isAdmin ? '' : ' · View only'}`}>
        {isAdmin && (
          <button type="button" onClick={() => {
            setEditingClientId(null); setClientFieldErrors({}); setClientForm({ ...EMPTY_CLIENT })
          }}>
            <Icon name="plus" /> Add Client
          </button>)}
      </PageHeader>
      <section className="stat-grid stat-grid-4">
        <StatCard index={0} label="Loaded Clients" value={clients.length} icon="clients" />
        <StatCard index={1} label="Active" value={clients.filter((c) => c.overall_status === 'Active').length} icon="check" tone="green" />
        <StatCard index={2} label="Critical Priority" value={clients.filter((c) => c.priority_level === 'Critical').length} icon="alert" tone="red" />
        <StatCard index={3} label="Pending Intake" value={clients.filter((c) => ['Inquiry', 'Intake'].includes(c.overall_status)).length} icon="clock" tone="amber" />
      </section>
      <form className="filter-bar" onSubmit={(e) => { e.preventDefault(); loadClients(clientFilters) }}>
        <SearchBar value={clientFilters.search} placeholder="Search name, location, BCBA…"
          onChange={(v) => setFilter('search', v)} />
        {[['priority', 'All priorities', choices.priority || []], ['insurance', 'All insurance', choices.insurance || []],
          ['overall_status', 'All statuses', choices.overall_status || []]].map(([key, label, options]) => (
          <select key={key} value={clientFilters[key]} onChange={(e) => setFilter(key, e.target.value)}>
            <option value="">{label}</option>
            {options.map((v) => <option key={v} value={v}>{v}</option>)}
          </select>))}
        <select value={clientFilters.stage} onChange={(e) => setFilter('stage', e.target.value)}>
          <option value="">All stages</option>
          {(choices.stage || [1, 2, 3, 4, 5, 6]).map((v) => <option key={v} value={v}>Stage {v}</option>)}
        </select>
        <button type="submit" className="secondary">Apply</button>
      </form>
      {!selectedClient && clients.length > 0 && (
        <div className="two-col summary-charts">
          <DonutChart title="Loaded Clients by Priority" items={countBy(clients, 'priority_level')} centerLabel="Loaded" />
          <BarChart title="Loaded Clients by Status" items={countBy(clients, 'overall_status')} />
        </div>
      )}
      {selectedClient && <ClientDetail ctx={ctx} />}
      <section className="card">
        <div className="card-heading"><h3>Clients</h3><span className="chart-total">{clients.length} total</span></div>
        <DataTable rows={clients} emptyTitle="No clients found" emptyDetail="Try different filters or add a new client."
          columns={[
            { key: 'client', label: 'Client', render: (r) => (
              <span className="person-cell"><Avatar name={r.client_name} /><span><strong>{r.client_name}</strong><small>{caseId(r.id)} · Age {show(r.age)}</small></span></span>) },
            { key: 'location', label: 'Location', render: (r) => show(r.location) },
            { key: 'insurance', label: 'Insurance', render: (r) => show(r.insurance) },
            { key: 'status', label: 'Status', render: (r) => <StatusBadge value={r.overall_status} /> },
            { key: 'priority', label: 'Priority', render: (r) => <span className="priority-cell"><StatusBadge value={r.priority_level} /><strong>{r.priority_score}</strong></span> },
            { key: 'workflow', label: 'Workflow', render: (r) => <ProgressBar value={r.workflow_progress} /> },
            { key: 'bcba', label: 'BCBA', render: (r) => show(r.assigned_bcba) },
            { key: 'actions', label: 'Actions', render: (r) => (
              <span className="row-actions">
                <button type="button" className="icon-button" title="View" aria-label={`View ${r.client_name}`} onClick={() => openClient(r.id)}><Icon name="eye" /></button>
                {isAdmin && <button type="button" className="icon-button danger-icon" title="Delete" aria-label={`Delete ${r.client_name}`} onClick={() => requestDeleteClient(r)}><Icon name="trash" /></button>}
              </span>) },
          ]} />
      </section>
      {clientForm && <ClientFormModal ctx={ctx} />}
      <DeleteClientModal ctx={ctx} />
    </>
  )
}
