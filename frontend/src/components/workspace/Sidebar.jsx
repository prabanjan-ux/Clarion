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
  isOpen,
  onClose,
}) {
  return (
    <>
      {isOpen && (
        <div
          onClick={onClose}
          className="sidebar-backdrop"
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(0,0,0,0.4)',
            zIndex: 20,
          }}
        />
      )}

      <div
        className={`sidebar ${isOpen ? 'sidebar-open' : ''}`}
        style={{
          width: 260,
          borderRight: '1px solid var(--color-border)',
          padding: 'var(--space-4)',
          overflowY: 'auto',
          background: 'var(--color-bg)',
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

      <style>{`
        .sidebar-backdrop { display: none; }
        @media (max-width: 768px) {
          .sidebar {
            position: fixed;
            top: 0;
            left: 0;
            height: 100vh;
            z-index: 21;
            transform: translateX(-100%);
            transition: transform 0.25s ease;
          }
          .sidebar-open {
            transform: translateX(0);
          }
          .sidebar-backdrop { display: block; }
        }
        @media (prefers-reduced-motion: reduce) {
          .sidebar { transition: none; }
        }
      `}</style>
    </>
  )
}