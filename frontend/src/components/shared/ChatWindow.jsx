// src/components/shared/ChatWindow.jsx
import { useState, useRef, useEffect } from 'react'
import { Send } from 'lucide-react'
import SourceCitation from './SourceCitation.jsx'
import ThinkingIndicator from './ThinkingIndicator.jsx'
import ReactMarkdown from 'react-markdown'

/**
 * Shared chat component used by both the guest landing page and the
 * authenticated Main App. The parent decides how to actually ask a
 * question (onAsk) and whether there's an attempts limit -- this
 * component only owns the message list and input.
 */
export default function ChatWindow({
  onAsk,
  initialMessages = [],
  placeholder = 'Ask a question...',
  disabled = false,
  disabledMessage = null,
  style = {},
}) {
  const [messages, setMessages] = useState(initialMessages)
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const bottomRef = useRef(null)

  useEffect(() => {
    setMessages(initialMessages)
  }, [initialMessages])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  async function handleSubmit(e) {
    e.preventDefault()
    const question = input.trim()
    if (!question || loading || disabled) return

    setMessages((prev) => [...prev, { role: 'user', question }])
    setInput('')
    setLoading(true)
    setError(null)

    try {
      const result = await onAsk(question)
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', answer: result.answer, sources: result.sources || [] },
      ])
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div
      className="card"
      style={{ display: 'flex', flexDirection: 'column', height: '100%', minHeight: 420, ...style }}
    >
      <div style={{ flex: 1, overflowY: 'auto', paddingRight: 'var(--space-2)' }}>
        {messages.length === 0 && (
          <div style={{ color: 'var(--color-text-dim)', fontSize: 14 }}>
            No messages yet. Ask something below.
          </div>
        )}

        {messages.map((msg, i) =>
          msg.role === 'user' ? (
            <div
              key={i}
              style={{
                alignSelf: 'flex-end',
                background: 'var(--color-surface-raised)',
                borderRadius: 'var(--radius-sm)',
                padding: 'var(--space-3)',
                marginBottom: 'var(--space-3)',
                marginLeft: '15%',
              }}
            >
              {msg.question}
            </div>
          ) : (
            <div key={i} style={{ marginBottom: 'var(--space-4)' }}>
              <div>
                <ReactMarkdown>{msg.answer}</ReactMarkdown>
                {msg.sources?.map((source, idx) => (
                  <SourceCitation key={idx} index={idx + 1} source={source} />
                ))}
              </div>
            </div>
          )
        )}

        {loading && <ThinkingIndicator />}

        {error && (
          <div style={{ color: 'var(--color-rust)', fontSize: 14 }}>{error}</div>
        )}

        <div ref={bottomRef} />
      </div>

      {disabled ? (
        <div
          style={{
            marginTop: 'var(--space-4)',
            padding: 'var(--space-4)',
            border: '1px solid var(--color-border)',
            borderRadius: 'var(--radius-sm)',
            textAlign: 'center',
          }}
        >
          {disabledMessage}
        </div>
      ) : (
        <form
          onSubmit={handleSubmit}
          style={{ display: 'flex', gap: 'var(--space-2)', marginTop: 'var(--space-4)' }}
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={placeholder}
            disabled={loading}
          />
          <button type="submit" className="btn btn-primary" disabled={loading || !input.trim()}>
            <Send size={16} />
          </button>
        </form>
      )}
    </div>
  )
}