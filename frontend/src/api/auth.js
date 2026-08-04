import request from './client.js'

export function registerRequest(username, password) {
  return request('/routes/auth/register', {
    method: 'POST',
    body: { username, password },
  })
}

export function loginRequest(username, password) {
  return request('/routes/auth/login', {
    method: 'POST',
    body: { username, password },
  })
}
