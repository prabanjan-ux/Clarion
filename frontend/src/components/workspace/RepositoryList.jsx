import { useState } from 'react'
import { Check, CircleDashed, Database, GitBranch, Trash2 } from 'lucide-react'

export default function RepositoryList({
  repositories,
  activeRepositoryId,
  onSelect,
  onDelete,
}) {
  const [deletingId, setDeletingId] = useState(null)
  const [deleteError, setDeleteError] = useState(null)

  async function handleDelete(repo) {
    if (!window.confirm(`Delete ${repo.name} and its chats?`)) return

    setDeletingId(repo.repository_id)
    setDeleteError(null)
    try {
      await onDelete(repo)
    } catch (error) {
      setDeleteError(error.message)
    } finally {
      setDeletingId(null)
    }
  }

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
              <div className="repo-row-container" key={repo.repository_id} role="listitem">
                <button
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
                <button
                  type="button"
                  className="repo-delete-button"
                  aria-label={`Delete ${repo.name}`}
                  title={`Delete ${repo.name}`}
                  disabled={deletingId !== null}
                  onClick={() => handleDelete(repo)}
                >
                  <Trash2 size={14} />
                </button>
              </div>
            )
          })}
        </div>
      )}
      {deleteError && <p className="repo-delete-error" role="alert">{deleteError}</p>}
    </section>
  )
}
