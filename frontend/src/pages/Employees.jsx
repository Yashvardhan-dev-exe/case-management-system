import StatusBadge from '../components/StatusBadge.jsx'
import DataTable from '../components/DataTable.jsx'
import Icon from '../components/Icon.jsx'
import { Avatar, Field, PageHeader } from '../components/ui.jsx'
export default function Employees({ ctx }) {
  const { employees, employeeForm, setEmployeeForm, saveEmployee, deleteEmployee } = ctx
  const set = (key, value) => setEmployeeForm({ ...employeeForm, [key]: value })
  return (
    <>
      <PageHeader title="Employee Management" subtitle="Administrator and Viewer accounts">
        {!employeeForm && (
          <button type="button" onClick={() => setEmployeeForm({ full_name: '', username: '', email: '', password: '', role: 'Viewer', is_active: true })}>
            <Icon name="plus" /> Add Employee
          </button>)}
      </PageHeader>
      {employeeForm && (
        <form className="card form-grid form-enter" onSubmit={saveEmployee}>
          {[['full_name','Full Name','text'],['username','Username','text'],['email','Email','email'],
            ['password', employeeForm.id ? 'New Password (leave blank to keep)' : 'Password', 'password']]
            .map(([key, label, type]) => (
              <Field label={label} key={key}>
                <input type={type} value={employeeForm[key] || ''} required={key !== 'password' || !employeeForm.id}
                  autoComplete={key === 'password' ? 'new-password' : undefined}
                  onChange={(e) => set(key, e.target.value)} />
              </Field>))}
          <Field label="Role">
            <select value={employeeForm.role} onChange={(e) => set('role', e.target.value)}>
              <option value="Administrator">Administrator</option><option value="Viewer">Viewer</option>
            </select>
          </Field>
          <label className="check-field">
            <input type="checkbox" checked={employeeForm.is_active} onChange={(e) => set('is_active', e.target.checked)} /> Active account
          </label>
          <div className="form-actions full">
            <button type="submit">Save Employee</button>
            <button type="button" className="secondary" onClick={() => setEmployeeForm(null)}>Cancel</button>
          </div>
        </form>
      )}
      <section className="card">
        <DataTable rows={employees} emptyTitle="No employees found" emptyDetail="Add an employee account to get started."
          columns={[
            { key: 'name', label: 'Employee', render: (r) => (
              <span className="person-cell"><Avatar name={r.full_name} /><span><strong>{r.full_name}</strong><small>{r.email}</small></span></span>) },
            { key: 'username', label: 'Username' },
            { key: 'role', label: 'Role', render: (r) => <StatusBadge value={r.role} /> },
            { key: 'active', label: 'Account Status', render: (r) => <StatusBadge value={r.is_active ? 'Active' : 'Inactive'} /> },
            { key: 'actions', label: 'Actions', render: (r) => (
              <span className="row-actions">
                <button type="button" className="icon-button" title="Edit" aria-label={`Edit ${r.full_name}`}
                  onClick={() => setEmployeeForm({ ...r, password: '' })}><Icon name="edit" /></button>
                <button type="button" className="icon-button danger-icon" title="Delete" aria-label={`Delete ${r.full_name}`}
                  onClick={() => deleteEmployee(r)}><Icon name="trash" /></button>
              </span>) },
          ]} />
      </section>
    </>
  )
}
