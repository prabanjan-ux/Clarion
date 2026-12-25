import { Check, CircleDashed, Database, GitBranch } from 'lucide-react'

export default function RepositoryList({ repositories, activeRepositoryId, onSelect }) {
  return (
    <section className="sidebar-section">
      <div className="sidebar-section-heading">
        <span className="sidebar-section-title">Repositories</span>
        <span className="sidebar-count">{repositories.length}</span>
      </div>
      {repositories.length === 0 ? (
        <p className="sidebar-empty">Cloned repositories appear here.</p>
      ) : (
        <div className="sidebar-list" role="list" aria-label="Your repositories">
          {repositories.map((repo) => {
            const isIndexed = repo.status === 'indexed'
            const isActive = repo.repository_id === activeRepositoryId
            return (
              <button
                key={repo.repository_id}
                type="button"
                className={`sidebar-row repo-row ${isActive ? 'is-active' : ''}`}
                onClick={() => onSelect(repo)}
                aria-current={isActive ? 'page' : undefined}
                title={repo.name}
              >
                <span className="repo-icon"><GitBranch size={15} /></span>
                <span className="sidebar-row-copy">
                  <span className="sidebar-row-title">{repo.name}</span>
                  <span className={`repo-status ${isIndexed ? 'status-ready' : ''}`}>
                    {isIndexed ? <><Check size={11} /> Ready</> : <><CircleDashed size={11} /> Needs indexing</>}
                  </span>
                </span>
                {isActive && <Database className="active-repo-mark" size={14} />}
              </button>
            )
          })}
        </div>
      )}
    </section>
  )
}
