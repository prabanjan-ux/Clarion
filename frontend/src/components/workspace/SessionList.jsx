import { formatRelative } from '../../utils/formatDate.js'

export default function SessionList({ sessions, onSelect }) {
  return (
    <div>
      <div style={{ fontSize: 12, fontWeight: 500, color: 'var(--color-text-dim)', marginBottom: 'var(--space-2)' }}>
        RECENT SESSIONS
      </div>

      {sessions.length === 0 && (
        <div style={{ fontSize: 13, color: 'var(--color-text-dim)' }}>
          No conversations yet.
        </div>
      )}

      {sessions.map((session) => (
        <div
          key={session.session_id}
          onClick={() => onSelect(session)}
          style={{
            padding: 'var(--space-2)',
            borderRadius: 'var(--radius-sm)',
            cursor: 'pointer',
            fontSize: 13,
          }}
        >
          <div>{session.repository_name}</div>
          <div style={{ color: 'var(--color-text-dim)', fontSize: 12 }}>
            {formatRelative(session.created_at)}
          </div>
        </div>
      ))}
    </div>
  )
}
