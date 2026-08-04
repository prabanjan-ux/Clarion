import CloneIndexPanel from './CloneIndexPanel.jsx'
import RepositoryList from './RepositoryList.jsx'
import SessionList from './SessionList.jsx'

export default function Sidebar({
  repositories,
  sessions,
  activeRepositoryId,
  onSelectRepo,
  onSelectSession,
  onIndexed,
}) {
  return (
    <div
      style={{
        width: 260,
        borderRight: '1px solid var(--color-border)',
        padding: 'var(--space-4)',
        overflowY: 'auto',
      }}
    >
      <CloneIndexPanel onIndexed={onIndexed} />
      <RepositoryList
        repositories={repositories}
        activeRepositoryId={activeRepositoryId}
        onSelect={onSelectRepo}
      />
      <SessionList sessions={sessions} onSelect={onSelectSession} />
    </div>
  )
}
