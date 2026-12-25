import { useEffect, useState } from 'react'
import ChatWindow from '../shared/ChatWindow.jsx'
import AttemptsBadge from './AttemptsBadge.jsx'
import { getDemoRepo, askGuestQuestion } from '../../api/guest.js'

const SUGGESTIONS = [
  'How does the Database class work?',
  'What does query_file do?',
  'How are results converted to a Record?',
]

export default function DemoChat() {
  const [demoRepo, setDemoRepo] = useState(null)
  const [attemptsRemaining, setAttemptsRemaining] = useState(5)
  const [limitReached, setLimitReached] = useState(false)

  useEffect(() => {
    getDemoRepo()
      .then((data) => {
        setDemoRepo(data.repository_name)
        setAttemptsRemaining(data.attempts_remaining)
      })
      .catch(() => {
        setDemoRepo(null)
      })
  }, [])

  async function handleAsk(question) {
    const result = await askGuestQuestion(question)
    setAttemptsRemaining(result.attempts_remaining)
    if (result.attempts_remaining <= 0) setLimitReached(true)
    return result
  }

  return (
    <section id="try-it" style={{ padding: 'var(--space-12) var(--space-8)' }}>
      <h2 style={{ fontSize: 22, fontWeight: 500, marginBottom: 'var(--space-4)' }}>
        Try the demo
      </h2>

      {demoRepo && <AttemptsBadge repositoryName={demoRepo} attemptsRemaining={attemptsRemaining} />}

      <div style={{ maxWidth: 640 }}>
        <ChatWindow
          onAsk={handleAsk}
          placeholder="Ask a question about the demo repo..."
          disabled={limitReached}
          style={{ height: 480 }}
          disabledMessage={
            <>
              You've used all 5 free questions. Create a free account to
              index your own repos and save your history.
              <div style={{ marginTop: 'var(--space-3)' }}>
                <a href="/register" className="btn btn-primary">Create free account</a>
              </div>
            </>
          }
        />

        {!limitReached && (
          <div style={{ marginTop: 'var(--space-4)', fontSize: 13, color: 'var(--color-text-dim)' }}>
            Try asking:
            <ul>
              {SUGGESTIONS.map((s) => (
                <li key={s}>{s}</li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </section>
  )
}
