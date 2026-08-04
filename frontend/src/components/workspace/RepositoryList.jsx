export default function RepositoryList({ repositories, activeRepositoryId, onSelect }) {
  return (
    <div style={{ marginBottom: 'var(--space-6)' }}>
      <div style={{ fontSize: 12, fontWeight: 500, color: 'var(--color-text-dim)', marginBottom: 'var(--space-2)' }}>
        YOUR REPOSITORIES
      </div>

      {repositories.length === 0 && (
        <div style={{ fontSize: 13, color: 'var(--color-text-dim)' }}>
          No repositories yet.
        </div>
      )}

      {repositories.map((repo) => {
        const isIndexing = repo.status !== 'indexed'
        const isActive = repo.repository_id === activeRepositoryId

        return (
          <div
            key={repo.repository_id}
            onClick={() => onSelect(repo)}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 'var(--space-2)',
              padding: 'var(--space-2)',
              borderRadius: 'var(--radius-sm)',
              cursor: 'pointer',
              background: isActive ? 'var(--color-surface-raised)' : 'transparent',
              fontSize: 14,
            }}
          >
            <span
              style={{
                width: 8,
                height: 8,
                borderRadius: '50%',
                background: isIndexing ? 'var(--color-signal)' : 'var(--color-moss)',
                position: 'relative',
                display: 'inline-block',
              }}
              className={isIndexing ? 'status-pulse' : ''}
            />
            {repo.name}
          </div>
        )
      })}

      <style>{`
        .status-pulse::after {
          content: '';
          position: absolute;
          inset: -4px;
          border-radius: 50%;
          border: 1px solid var(--color-signal);
          animation: radar 1.5s ease-out infinite;
        }
        @keyframes radar {
          0% { transform: scale(0.6); opacity: 1; }
          100% { transform: scale(1.8); opacity: 0; }
        }
      `}</style>
    </div>
  )
}
