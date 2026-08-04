const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:5000'

async function request(path, { method = 'GET', body, token, credentials } = {}) {
  const headers = { 'Content-Type': 'application/json' }
  if (token) headers['Authorization'] = `Bearer ${token}`

  const res = await fetch(`${BASE_URL}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
    credentials: credentials ? 'include' : 'same-origin',
  })

  const data = await res.json()

  if (!res.ok || data.success === false) {
    const error = new Error(data.error || 'Something went wrong.')
    error.status = res.status
    error.payload = data
    throw error
  }

  return data
}

export default request
