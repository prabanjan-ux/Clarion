import { MessageSquareText } from 'lucide-react'
import { formatDateTime, formatRelative } from '../../utils/formatDate.js'

export default function SessionList({ sessions, onSelect, activeSessionId }) {
  return (
    <section className="sidebar-section session-section">
      <div className="sidebar-section-heading">
        <span className="sidebar-section-title">Recent chats</span>
        <span className="sidebar-count">{sessions.length}</span>
      </div>
      {sessions.length === 0 ? (
        <p className="sidebar-empty">Chats appear here.</p>
      ) : (
        <div className="sidebar-list" role="list" aria-label="Recent conversations">
          {sessions.map((session) => {
            const relativeTime = formatRelative(session.created_at)
            const fullDateTime = formatDateTime(session.created_at)
            return (
              <button
                key={session.session_id}
                type="button"
                className={`sidebar-row session-row ${activeSessionId === session.session_id ? 'is-active' : ''}`}
                onClick={() => onSelect(session)}
                aria-current={activeSessionId === session.session_id ? 'page' : undefined}
                title={[session.repository_name, fullDateTime].filter(Boolean).join(' · ')}
              >
                <MessageSquareText size={15} className="session-icon" />
                <span className="sidebar-row-copy">
                  <span className="sidebar-row-title">{session.title || 'New chat'}</span>
                  <span className="session-meta">
                    {session.repository_name}
                    {relativeTime && <> <span>·</span> {relativeTime}</>}
                  </span>
                </span>
              </button>
            )
          })}
        </div>
      )}
    </section>
  )
}
