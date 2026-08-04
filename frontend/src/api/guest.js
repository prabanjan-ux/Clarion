import request from './client.js'

export function getDemoRepo() {
  return request('/routes/guest/demo-repo', { credentials: true })
}

export function askGuestQuestion(question) {
  return request('/routes/guest/chat', {
    method: 'POST',
    body: { question },
    credentials: true,
  })
}
