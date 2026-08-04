import request from './client.js'

export function askQuestion({ repository, question, sessionId }, token) {
  return request('/routes/chat', {
    method: 'POST',
    token,
    body: { repository, question, session_id: sessionId },
  })
}

export function listSessions(token) {
  return request('/routes/chat/sessions', { token })
}

export function getSessionHistory(sessionId, token) {
  return request(`/routes/chat/sessions/${sessionId}`, { token })
}
