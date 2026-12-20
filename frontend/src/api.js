// All calls use relative URLs: the same domain in production, the Vite proxy in development.

async function request(path, { method = 'GET', body } = {}) {
  const options = { method, headers: {} }
  if (body instanceof FormData) {
    options.body = body
  } else if (body !== undefined) {
    options.headers['Content-Type'] = 'application/json'
    options.body = JSON.stringify(body)
  }
  const res = await fetch(path, options)
  if (res.status === 204) return null
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(errorText(data, res.status))
  return data
}

function errorText(data, status) {
  if (data && data.detail) return data.detail
  if (data && typeof data === 'object') {
    return Object.entries(data)
      .map(([field, msg]) => `${field}: ${[].concat(msg).join(' ')}`)
      .join('\n')
  }
  return `Request failed (${status})`
}

export const api = {
  meta: () => request('/api/meta/'),
  estimate: (input) => request('/api/estimate/', { method: 'POST', body: input }),
  quotations: () => request('/api/quotations/?page_size=500'),
  deleteQuotation: (id) => request(`/api/quotations/${id}/`, { method: 'DELETE' }),
  uploadQuotations: (file) => {
    const form = new FormData()
    form.append('file', file)
    return request('/api/quotations/upload/', { method: 'POST', body: form })
  },
  estimates: () => request('/api/estimates/?page_size=100'),
}
