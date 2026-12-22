import StatusBadge from '../components/StatusBadge.jsx'
import DataTable from '../components/DataTable.jsx'
import Icon from '../components/Icon.jsx'
import { Avatar, Field, PageHeader } from '../components/ui.jsx'
export default function Doctors({ ctx }) {
  const { doctors, doctorForm, setDoctorForm, saveDoctor, deleteDoctor } = ctx
  return (
    <>
      <PageHeader title="Doctors" subtitle="Doctor directory used in workflow steps">
        {!doctorForm && (
          <button type="button" onClick={() => setDoctorForm({ name: '', is_active: true })}>
            <Icon name="plus" /> Add Doctor
          </button>)}
      </PageHeader>
      {doctorForm && (
        <form className="card stack-form narrow form-enter" onSubmit={saveDoctor}>
          <Field label="Doctor Name">
            <input value={doctorForm.name} required onChange={(e) => setDoctorForm({ ...doctorForm, name: e.target.value })} />
          </Field>
          <label className="check-field">
            <input type="checkbox" checked={doctorForm.is_active}
              onChange={(e) => setDoctorForm({ ...doctorForm, is_active: e.target.checked })} /> Active
          </label>
          <div className="form-actions">
            <button type="submit">Save Doctor</button>
            <button type="button" className="secondary" onClick={() => setDoctorForm(null)}>Cancel</button>
          </div>
        </form>
      )}
      <section className="card">
        <DataTable rows={doctors} emptyTitle="No doctors found" emptyDetail="Add a doctor to get started."
          columns={[
            { key: 'name', label: 'Doctor', render: (r) => (
              <span className="person-cell"><Avatar name={r.name} /><strong>{r.name}</strong></span>) },
            { key: 'active', label: 'Status', render: (r) => <StatusBadge value={r.is_active ? 'Active' : 'Inactive'} /> },
            { key: 'actions', label: 'Actions', render: (r) => (
              <span className="row-actions">
                <button type="button" className="icon-button" title="Edit" aria-label={`Edit ${r.name}`}
                  onClick={() => setDoctorForm({ ...r })}><Icon name="edit" /></button>
                <button type="button" className="icon-button danger-icon" title="Delete" aria-label={`Delete ${r.name}`}
                  onClick={() => deleteDoctor(r)}><Icon name="trash" /></button>
              </span>) },
          ]} />
      </section>
    </>
  )
}
