// Fetch-based API service (no axios dependency needed).
function getCookie(name) {
  const cookies = document.cookie ? document.cookie.split(';') : []
  for (const cookie of cookies) {
    const trimmed = cookie.trim()
    if (trimmed.startsWith(`${name}=`)) return decodeURIComponent(trimmed.slice(name.length + 1))
  }
  return ''
}
function errorMessage(data, fallback) {
  if (!data) return fallback
  if (data.detail) return data.detail
  const parts = []
  for (const [field, value] of Object.entries(data)) {
    parts.push(`${field}: ${Array.isArray(value) ? value.join(', ') : String(value)}`)
  }
  return parts.length ? parts.join(' | ') : fallback
}
export async function apiFetch(path, options = {}) {
  const method = options.method || 'GET'
  const headers = { ...(options.headers || {}) }
  if (method !== 'GET') {
    await fetch('/api/auth/csrf/', { credentials: 'same-origin' })
    headers['Content-Type'] = 'application/json'
    headers['X-CSRFToken'] = getCookie('csrftoken')
  }
  let response
  try {
    response = await fetch(path, { ...options, method, headers, credentials: 'same-origin' })
  } catch {
    throw new Error('Could not connect to Django API. Is Django running on port 8000?')
  }
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    const err = new Error(errorMessage(data, `Request failed (${response.status})`))
    err.status = response.status
    err.fieldErrors = data && typeof data === 'object'
      ? Object.fromEntries(Object.entries(data).filter(([k]) => k !== 'detail')
          .map(([k, v]) => [k, Array.isArray(v) ? v.join(', ') : String(v)]))
      : {}
    throw err
  }
  return data
}
export function queryString(params) {
  const query = new URLSearchParams()
  for (const [key, value] of Object.entries(params || {})) {
    if (value !== '' && value !== null && value !== undefined) query.set(key, value)
  }
  const text = query.toString()
  return text ? `?${text}` : ''
}
export async function downloadFile(path, filename) {
  const response = await fetch(path, { credentials: 'same-origin' })
  if (!response.ok) throw new Error(`Download failed (${response.status})`)
  const blob = await response.blob()
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
  URL.revokeObjectURL(url)
}
