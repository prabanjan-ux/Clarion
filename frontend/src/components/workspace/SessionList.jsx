import { MessageSquareText } from 'lucide-react'
import { formatRelative } from '../../utils/formatDate.js'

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
          {sessions.map((session) => (
            <button
              key={session.session_id}
              type="button"
              className={`sidebar-row session-row ${activeSessionId === session.session_id ? 'is-active' : ''}`}
              onClick={() => onSelect(session)}
              aria-current={activeSessionId === session.session_id ? 'page' : undefined}
              title={`${session.repository_name} · ${formatRelative(session.created_at)}`}
            >
              <MessageSquareText size={15} className="session-icon" />
              <span className="sidebar-row-copy">
                <span className="sidebar-row-title">{session.title || session.repository_name}</span>
                <span className="session-meta">{session.repository_name} <span>·</span> {formatRelative(session.created_at)}</span>
              </span>
            </button>
          ))}
        </div>
      )}
    </section>
  )
}
