import { useCallback, useEffect, useState } from 'react'
import { ArrowRight, LoaderCircle } from 'lucide-react'
import { Link } from 'react-router-dom'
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
  const [demoLoading, setDemoLoading] = useState(true)
  const [demoError, setDemoError] = useState(null)

  const loadDemoRepo = useCallback(async () => {
    setDemoLoading(true)
    setDemoError(null)
    try {
      const data = await getDemoRepo()
      setDemoRepo(data.repository_name)
      setAttemptsRemaining(data.attempts_remaining)
      setLimitReached(data.attempts_remaining <= 0)
    } catch (err) {
      setDemoError(err.message)
    } finally {
      setDemoLoading(false)
    }
  }, [])

  useEffect(() => {
    loadDemoRepo()
  }, [loadDemoRepo])

  async function handleAsk(question) {
    const result = await askGuestQuestion(question)
    setAttemptsRemaining(result.attempts_remaining)
    if (result.attempts_remaining <= 0) setLimitReached(true)
    return result
  }

  return (
    <section id="try-it" className="demo-section section-shell">
      <div className="demo-heading">
        <h2>Try the demo</h2>
        <p>Ask questions about the public repository and inspect cited files and lines.</p>
      </div>
      {demoRepo && <AttemptsBadge repositoryName={demoRepo} attemptsRemaining={attemptsRemaining} />}
      {demoError && (
        <div className="demo-load-error" role="alert">
          <span>The demo repository is unavailable: {demoError}</span>
          <button className="btn btn-ghost" type="button" onClick={loadDemoRepo}>Try again</button>
        </div>
      )}
      {demoLoading ? (
        <div className="demo-loading glass"><LoaderCircle size={18} className="spin" /> Connecting to the demo repository…</div>
      ) : demoRepo ? (
        <div className="demo-workbench">
          <ChatWindow
            onAsk={handleAsk}
            placeholder="Ask anything about your project…"
            disabled={limitReached}
            style={{ minHeight: 460 }}
            disabledMessage={
              <>
                <strong>No demo questions remaining.</strong>
                <Link to="/register" className="btn btn-primary">Create account <ArrowRight size={15} /></Link>
              </>
            }
          />
          {!limitReached && (
            <aside className="demo-suggestions">
              <span className="suggestion-label">Example questions</span>
              {SUGGESTIONS.map((suggestion) => (
                <div className="suggestion-row" key={suggestion}>
                  <span>{suggestion}</span>
                </div>
              ))}
            </aside>
          )}
        </div>
      ) : null}
    </section>
  )
}
