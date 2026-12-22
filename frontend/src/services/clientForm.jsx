export const EMPTY_CLIENT = {
  client_name: '', date_of_birth: '', guardian_name: '', primary_phone: '', email: '', age: '',
  gender: 'Male', location: 'Princeton, TX', diagnosis: false, insurance: 'Cigna',
  secondary_insurance: '', insurance_plan: '', member_id: '', authorization_required: true,
  insurance_response: 3, communication_rating: 3, client_urgency: 3, intake_stage: 1,
  waiting_days: 0, therapy_expected_hours: 0, location_available: true, assigned_bcba: '',
  assigned_intake_coordinator: '', overall_status: 'Inquiry', expected_start_date: '',
  client_notes: '', admin_notes: '',
}
export function clientFormValues(client) {
  const values = { ...EMPTY_CLIENT }
  for (const key of Object.keys(EMPTY_CLIENT)) {
    if (client && client[key] !== null && client[key] !== undefined) values[key] = client[key]
  }
  return values
}
export function clientPayload(values) {
  const payload = { ...values }
  for (const key of ['age','insurance_response','communication_rating','client_urgency','intake_stage','waiting_days']) {
    payload[key] = payload[key] === '' ? null : Number(payload[key])
  }
  payload.therapy_expected_hours = Number(payload.therapy_expected_hours || 0)
  if (!payload.date_of_birth) payload.date_of_birth = null
  if (!payload.expected_start_date) payload.expected_start_date = null
  if (payload.age === null) delete payload.age
  return payload
}
export function validateClient(values) {
  const errors = {}
  if (!String(values.client_name || '').trim()) errors.client_name = 'Client name is required.'
  if (!values.date_of_birth) errors.date_of_birth = 'Date of birth is required.'
  else if (new Date(values.date_of_birth) > new Date()) errors.date_of_birth = 'Date of birth cannot be in the future.'
  if (values.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(values.email)) errors.email = 'Enter a valid email address.'
  if (values.primary_phone && !/^[+\d][\d\s()-]{6,}$/.test(values.primary_phone)) errors.primary_phone = 'Enter a valid phone number.'
  for (const key of ['insurance_response','communication_rating','client_urgency']) {
    const v = Number(values[key])
    if (!Number.isInteger(v) || v < 1 || v > 5) errors[key] = 'Enter a whole number between 1 and 5.'
  }
  const stage = Number(values.intake_stage)
  if (!Number.isInteger(stage) || stage < 1 || stage > 6) errors.intake_stage = 'Enter a stage between 1 and 6.'
  if (Number(values.waiting_days) < 0) errors.waiting_days = 'Waiting days cannot be negative.'
  if (Number(values.therapy_expected_hours) < 0) errors.therapy_expected_hours = 'Therapy hours cannot be negative.'
  if (values.expected_start_date && values.date_of_birth && values.expected_start_date < values.date_of_birth)
    errors.expected_start_date = 'Expected start cannot be before date of birth.'
  return errors
}
