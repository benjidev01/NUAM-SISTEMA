let csrf = ''
function errorText(value) {
  if (typeof value === 'string') return value
  if (Array.isArray(value)) return value.map(errorText).join(' ')
  if (value && typeof value === 'object') return Object.entries(value).map(([key, val]) => `${key}: ${errorText(val)}`).join(' ')
  return 'No se pudo completar la solicitud.'
}
export async function api(path, options = {}) {
  const { body, ...rest } = options
  const headers = { ...(body instanceof FormData ? {} : { 'Content-Type': 'application/json' }), 'X-CSRFToken': csrf }
  const response = await fetch(`/api/${path}`, { credentials: 'same-origin', ...rest, headers, body: body instanceof FormData ? body : body === undefined ? undefined : JSON.stringify(body) })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(errorText(data))
  if (data.csrfToken) csrf = data.csrfToken
  return data
}
