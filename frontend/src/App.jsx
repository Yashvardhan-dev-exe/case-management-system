import { useCallback, useEffect, useState } from 'react'
import './styles/global.css'
import { apiFetch, downloadFile, queryString } from './services/api.jsx'
import { clientPayload, validateClient } from './services/clientForm.jsx'
import DashboardLayout from './layouts/DashboardLayout.jsx'
import Login from './pages/Login.jsx'
import Dashboard from './pages/Dashboard.jsx'
import Clients from './pages/Clients.jsx'
import Cases from './pages/Cases.jsx'
import Doctors from './pages/Doctors.jsx'
import Employees from './pages/Employees.jsx'
import Reports from './pages/Reports.jsx'
import Settings from './pages/Settings.jsx'
import { Skeleton } from './components/ui.jsx'

export default function App() {
  const [checkingSession, setCheckingSession] = useState(true)
  const [user, setUser] = useState(null)
  const [submitting, setSubmitting] = useState(false)
  const [tab, setTabState] = useState('dashboard')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [loading, setLoading] = useState(false)
  const [dashboard, setDashboard] = useState(null)
  const [clients, setClients] = useState([])
  const [choices, setChoices] = useState({})
  const [clientFilters, setClientFilters] = useState({ search: '', priority: '', insurance: '', overall_status: '', stage: '' })
  const [selectedClient, setSelectedClient] = useState(null)
  const [workflowDrafts, setWorkflowDrafts] = useState({})
  const [clientForm, setClientForm] = useState(null)
  const [editingClientId, setEditingClientId] = useState(null)
  const [clientFieldErrors, setClientFieldErrors] = useState({})
  const [deleteTarget, setDeleteTarget] = useState(null)
  const [savingStepId, setSavingStepId] = useState(null)
  const [doctors, setDoctors] = useState([])
  const [doctorForm, setDoctorForm] = useState(null)
  const [employees, setEmployees] = useState([])
  const [employeeForm, setEmployeeForm] = useState(null)
  const [reports, setReports] = useState(null)
  const [reportFilters, setReportFilters] = useState({
    priority: '', insurance: '', overall_status: '',
    created_from: '', created_to: '', start_from: '', start_to: '',
  })
  const isAdmin = Boolean(user?.is_admin)
  const setTab = (next) => { setTabState(next); setError(''); setNotice('') }

  const load = useCallback(async (fn) => {
    setLoading(true); setError('')
    try { await fn() } catch (err) {
      if (err.status === 401) { setUser(null); setError('Session expired. Please login again.') }
      else setError(err.message)
    } finally { setLoading(false) }
  }, [])
  const loadDashboard = useCallback(() => load(async () => setDashboard(await apiFetch('/api/dashboard/'))), [load])
  const loadClients = useCallback((filters) => load(async () => {
    const data = await apiFetch(`/api/clients/${queryString(filters)}`)
    setClients(data.results || []); setChoices(data.choices || {})
  }), [load])
  const loadDoctors = useCallback(() => load(async () => {
    setDoctors((await apiFetch('/api/doctors/')).results || [])
  }), [load])
  const loadEmployees = useCallback(() => load(async () => {
    setEmployees((await apiFetch('/api/employees/')).results || [])
  }), [load])
  const loadReports = useCallback((filters) => load(async () => {
    const data = await apiFetch(`/api/reports/${queryString(filters)}`)
    setReports(data)
    if (data.choices) setChoices((old) => ({ ...old, ...data.choices }))
  }), [load])

  useEffect(() => {
    apiFetch('/api/auth/me/')
      .then((data) => setUser(data.user))
      .catch(() => setUser(null))
      .finally(() => setCheckingSession(false))
  }, [])
  useEffect(() => {
    if (!user) return
    if (tab === 'dashboard') loadDashboard()
    if (tab === 'clients' || tab === 'cases') loadClients(clientFilters)
    if (tab === 'doctors' && isAdmin) loadDoctors()
    if (tab === 'employees' && isAdmin) loadEmployees()
    if (tab === 'reports' && isAdmin) loadReports(reportFilters)
    // Filters apply explicitly via Apply buttons.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user, tab, isAdmin, loadDashboard, loadClients, loadDoctors, loadEmployees, loadReports])

  async function handleLogin(username, password) {
    setSubmitting(true); setError('')
    try {
      const data = await apiFetch('/api/auth/login/', {
        method: 'POST', body: JSON.stringify({ username, password }),
      })
      setUser(data.user); setTabState('dashboard')
    } catch (err) {
      setError(err.message || 'Login failed. Is Django running on port 8000?')
    } finally { setSubmitting(false) }
  }
  async function handleLogout() {
    try { await apiFetch('/api/auth/logout/', { method: 'POST', body: '{}' }) } catch { /* clear anyway */ }
    setUser(null); setDashboard(null); setClients([]); setSelectedClient(null); setTabState('dashboard')
  }
  async function changePassword(current, next, onDone) {
    setSubmitting(true); setError(''); setNotice('')
    try {
      const data = await apiFetch('/api/auth/change-password/', {
        method: 'POST', body: JSON.stringify({ current_password: current, new_password: next }),
      })
      setNotice(data.detail || 'Password changed successfully.'); onDone?.()
    } catch (err) { setError(err.message) } finally { setSubmitting(false) }
  }
  async function openClient(id) {
    setLoading(true); setError('')
    try {
      const data = await apiFetch(`/api/clients/${id}/`)
      setSelectedClient(data)
      const drafts = {}
      for (const step of data.workflow_steps || []) drafts[step.id] = { ...step }
      setWorkflowDrafts(drafts); setClientForm(null); setTabState('clients')
    } catch (err) { setError(err.message) } finally { setLoading(false) }
  }
  async function saveClient(event) {
    event.preventDefault()
    if (submitting || !clientForm) return
    const errors = validateClient(clientForm)
    setClientFieldErrors(errors)
    if (Object.keys(errors).length) { setError('Please fix the highlighted fields.'); return }
    setSubmitting(true); setError('')
    try {
      const payload = clientPayload(clientForm)
      const data = editingClientId
        ? await apiFetch(`/api/clients/${editingClientId}/`, { method: 'PUT', body: JSON.stringify(payload) })
        : await apiFetch('/api/clients/', { method: 'POST', body: JSON.stringify(payload) })
      setNotice(editingClientId ? 'Client updated successfully.' : 'Client created successfully with 27 workflow steps.')
      setClientForm(null); setEditingClientId(null); setClientFieldErrors({})
      await loadClients(clientFilters); await openClient(data.id)
    } catch (err) {
      if (err.fieldErrors && Object.keys(err.fieldErrors).length) setClientFieldErrors(err.fieldErrors)
      if (err.status === 401) setUser(null)
      setError(err.message)
    } finally { setSubmitting(false) }
  }
  function requestDeleteClient(client) { setDeleteTarget(client) }
  async function confirmDeleteClient() {
    if (!deleteTarget || submitting) return
    setSubmitting(true); setError('')
    try {
      await apiFetch(`/api/clients/${deleteTarget.id}/`, { method: 'DELETE' })
      setNotice('Client deleted.'); setDeleteTarget(null); setSelectedClient(null)
      await loadClients(clientFilters)
    } catch (err) {
      if (err.status === 401) setUser(null)
      setError(err.message)
    } finally { setSubmitting(false) }
  }
  async function saveWorkflowStep(stepId, draftOverride) {
    const draft = draftOverride || workflowDrafts[stepId]
    if (!draft || !selectedClient || savingStepId === stepId) return
    setSavingStepId(stepId); setError('')
    try {
      const updated = await apiFetch(`/api/clients/${selectedClient.id}/workflow/${stepId}/`, {
        method: 'PATCH',
        body: JSON.stringify({
          status: draft.status, completed_date: draft.completed_date || null,
          // Only BCBA steps send completed_by (the selected BCBA);
          // other steps are set server-side to the logged-in user.
          ...(draft.requires_bcba_selection
            ? { completed_by: draft.completed_by || '' } : {}),
          notes: draft.notes || '',
        }),
      })
      setWorkflowDrafts((old) => ({ ...old, [stepId]: updated }))
      setNotice(`Workflow step ${updated.step_number} saved.`)
      setSelectedClient(await apiFetch(`/api/clients/${selectedClient.id}/`))
    } catch (err) { if (err.status === 401) setUser(null); setError(err.message) } finally { setSavingStepId(null) }
  }
  async function saveDoctor(event) {
    event.preventDefault(); if (submitting) return; setSubmitting(true); setError('')
    try {
      const body = JSON.stringify({ name: doctorForm.name, is_active: doctorForm.is_active })
      if (doctorForm.id) await apiFetch(`/api/doctors/${doctorForm.id}/`, { method: 'PUT', body })
      else await apiFetch('/api/doctors/', { method: 'POST', body })
      setDoctorForm(null); setNotice('Doctor saved.'); await loadDoctors()
    } catch (err) { setError(err.message) } finally { setSubmitting(false) }
  }
  async function deleteDoctor(doctor) {
    if (!window.confirm(`Delete doctor "${doctor.name}"?`)) return
    try {
      await apiFetch(`/api/doctors/${doctor.id}/`, { method: 'DELETE' })
      setNotice('Doctor deleted.'); await loadDoctors()
    } catch (err) { setError(err.message) }
  }
  async function saveEmployee(event) {
    event.preventDefault(); if (submitting) return; setSubmitting(true); setError('')
    try {
      const payload = { ...employeeForm }; const id = payload.id; delete payload.id
      if (id) await apiFetch(`/api/employees/${id}/`, { method: 'PUT', body: JSON.stringify(payload) })
      else await apiFetch('/api/employees/', { method: 'POST', body: JSON.stringify(payload) })
      setEmployeeForm(null); setNotice('Employee saved.'); await loadEmployees()
    } catch (err) { setError(err.message) } finally { setSubmitting(false) }
  }
  async function deleteEmployee(employee) {
    if (!window.confirm(`Delete employee "${employee.full_name}"?`)) return
    try {
      await apiFetch(`/api/employees/${employee.id}/`, { method: 'DELETE' })
      setNotice('Employee deleted.'); await loadEmployees()
    } catch (err) { setError(err.message) }
  }
  async function downloadCsv() {
    setError('')
    try { await downloadFile(`/api/reports/csv/${queryString(reportFilters)}`, 'aba_client_report.csv') }
    catch (err) { setError(err.message) }
  }
  function navbarSearch(value) {
    const filters = { ...clientFilters, search: value }
    setClientFilters(filters); setTabState('clients'); loadClients(filters)
  }

  if (checkingSession) {
    return <main className="login-page"><section className="login-panel"><div className="login-form"><Skeleton /></div></section></main>
  }
  if (!user) return <Login onLogin={handleLogin} error={error} submitting={submitting} />

  const ctx = {
    user, isAdmin, loading, submitting, dashboard, clients, choices,
    clientFilters, setClientFilters, selectedClient, setSelectedClient,
    workflowDrafts, setWorkflowDrafts, clientForm, setClientForm,
    editingClientId, setEditingClientId, doctors, doctorForm, setDoctorForm,
    employees, employeeForm, setEmployeeForm, reports, reportFilters, setReportFilters,
    loadDashboard, loadClients, loadReports, openClient, saveClient,
    clientFieldErrors, setClientFieldErrors, deleteTarget, setDeleteTarget,
    requestDeleteClient, confirmDeleteClient, savingStepId,
    saveWorkflowStep, saveDoctor, deleteDoctor, saveEmployee, deleteEmployee,
    downloadCsv, changePassword, onLogout: handleLogout, setTab,
  }
  const pages = {
    dashboard: <Dashboard ctx={ctx} />, clients: <Clients ctx={ctx} />, cases: <Cases ctx={ctx} />,
    doctors: isAdmin ? <Doctors ctx={ctx} /> : null,
    employees: isAdmin ? <Employees ctx={ctx} /> : null,
    reports: isAdmin ? <Reports ctx={ctx} /> : null,
    settings: <Settings ctx={ctx} />,
  }
  return (
    <DashboardLayout tab={tab} setTab={setTab} user={user} isAdmin={isAdmin}
      onLogout={handleLogout} onSearch={navbarSearch} error={error} notice={notice}>
      {loading && tab !== 'dashboard' && <Skeleton />}
      {pages[tab] || pages.dashboard}
    </DashboardLayout>
  )
}
