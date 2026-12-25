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

  let data
  try {
    data = await res.json()
  } catch {
    data = {
      success: false,
      error: res.statusText || 'The server returned an invalid response.',
    }
  }

  if (!res.ok || data.success === false) {
    const error = new Error(data.error || data.msg || 'Something went wrong.')
    error.status = res.status
    error.payload = data
    throw error
  }

  return data
}

export default request
