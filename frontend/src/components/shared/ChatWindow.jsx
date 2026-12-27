import { useState, useRef, useEffect, useId } from 'react'
import { ArrowUp, ChevronDown, RotateCw } from 'lucide-react'
import Companion from './Companion.jsx'
import SourceCitation from './SourceCitation.jsx'
import ThinkingIndicator from './ThinkingIndicator.jsx'
import ReactMarkdown from 'react-markdown'

const EMPTY_MESSAGES = []

function AssistantMessage({ message, isLatest }) {
  const [sourcesOpen, setSourcesOpen] = useState(false)
  const [companionState, setCompanionState] = useState(message.companionState || 'idle')
  const sourcesId = useId()

  useEffect(() => {
    setSourcesOpen(false)
    setCompanionState(message.companionState || 'idle')
  }, [message])

  return (
    <article className="assistant-message">
      <div className="assistant-heading">
        <Companion
          state={isLatest ? companionState : 'idle'}
          animate={isLatest}
          onAnimationEnd={() => setCompanionState('idle')}
        />
        <span>Clarion</span>
      </div>
      <div className="markdown-answer">
        <ReactMarkdown>{message.answer}</ReactMarkdown>
      </div>
      {message.sources?.length > 0 && (
        <div className="citation-list">
          <button
            type="button"
            className="citation-toggle"
            aria-expanded={sourcesOpen}
            aria-controls={sourcesId}
            onClick={() => setSourcesOpen((open) => !open)}
          >
            Sources ({message.sources.length})
            <ChevronDown className="sources-chevron" size={14} aria-hidden="true" />
          </button>
          <div id={sourcesId} className="citation-rows" hidden={!sourcesOpen} aria-label="Answer sources">
            {message.sources.map((source, idx) => (
              <SourceCitation
                key={`${source.file}-${source.start_line}-${idx}`}
                index={idx + 1}
                source={source}
              />
            ))}
          </div>
        </div>
      )}
    </article>
  )
}

export default function ChatWindow({
  onAsk,
  initialMessages = EMPTY_MESSAGES,
  placeholder = 'Ask anything about your project…',
  disabled = false,
  disabledMessage = null,
  style = {},
}) {
  const [messages, setMessages] = useState(initialMessages)
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const inputRef = useRef(null)
  const bottomRef = useRef(null)
  const latestAssistantIndex = messages.reduce(
    (latest, message, index) => message.role === 'assistant' ? index : latest,
    -1
  )

  useEffect(() => {
    setMessages(initialMessages)
  }, [initialMessages])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ block: 'end' })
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
      const sources = result.sources || []
      setMessages((prev) => [...prev, {
        role: 'assistant',
        answer: result.answer,
        sources,
        companionState: sources.length ? 'cited' : 'nosource',
      }])
    } catch (err) {
      setError(err.message)
      setInput(question)
    } finally {
      setLoading(false)
      inputRef.current?.focus()
    }
  }

  return (
    <section className="chat-shell glass" style={style} aria-label="Codebase chat">
      <div className="chat-transcript" aria-live="polite">
        {messages.length === 0 ? (
          <div className="chat-empty">
            <h3>Ask a question</h3>
          </div>
        ) : (
          <div className="message-list">
            {messages.map((msg, i) => (
              msg.role === 'user' ? (
                <article className="user-message" key={`${i}-user`}>
                  <span className="message-role">You</span>
                  <p>{msg.question}</p>
                </article>
              ) : (
                <AssistantMessage
                  key={`${i}-assistant-${msg.companionState || 'history'}`}
                  message={msg}
                  isLatest={!loading && !error && i === latestAssistantIndex}
                />
              )
            ))}
          </div>
        )}
        {loading && !error && <ThinkingIndicator />}
        {error && (
          <div className="chat-error" role="alert">
            <Companion state="error" />
            <span>{error}</span>
            <button className="btn btn-ghost" type="button" onClick={() => {
              setError(null)
              inputRef.current?.focus()
            }}>
              <RotateCw size={14} /> Edit question
            </button>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {disabled ? (
        <div className="chat-disabled">{disabledMessage}</div>
      ) : (
        <form onSubmit={handleSubmit} className="composer">
          <label className="sr-only" htmlFor="chat-question">Ask a question</label>
          <textarea
            ref={inputRef}
            id="chat-question"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault()
                e.currentTarget.form?.requestSubmit()
              }
            }}
            placeholder={placeholder}
            disabled={loading}
            rows={2}
          />
          <div className="composer-footer">
            <span><kbd>↵</kbd> to ask <span className="composer-separator">·</span> <kbd>shift ↵</kbd> for a new line</span>
            <button
              type="submit"
              className="send-button"
              aria-label="Send question"
              disabled={loading || !input.trim()}
            >
              <ArrowUp size={18} />
            </button>
          </div>
        </form>
      )}
    </section>
  )
}
