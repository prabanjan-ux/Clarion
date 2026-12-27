import { useEffect } from 'react'
import { ArrowLeft, Braces } from 'lucide-react'
import { Link } from 'react-router-dom'
import CloneIndexPanel from './CloneIndexPanel.jsx'
import RepositoryList from './RepositoryList.jsx'
import SessionList from './SessionList.jsx'

export default function Sidebar({
  repositories,
  sessions,
  activeRepositoryId,
  activeSessionId,
  onSelectRepo,
  onSelectSession,
  onDeleteRepo,
  onIndexed,
  isOpen,
  onClose,
}) {
  useEffect(() => {
    if (!isOpen) return undefined
    function onKeyDown(event) {
      if (event.key === 'Escape') onClose()
    }
    document.addEventListener('keydown', onKeyDown)
    return () => document.removeEventListener('keydown', onKeyDown)
  }, [isOpen, onClose])

  return (
    <>
      {isOpen && (
        <button
          type="button"
          className="sidebar-scrim"
          onClick={onClose}
          aria-label="Close navigation"
        />
      )}
      <aside className={`workspace-sidebar glass ${isOpen ? 'sidebar-open' : ''}`} aria-label="Workspace navigation">
        <div className="workspace-brand">
          <Link to="/" className="brand-lockup">
            <span className="brand-mark"><Braces size={18} /></span>
            <span>clarion<span className="brand-period">.</span></span>
          </Link>
          <button className="btn btn-ghost mobile-only sidebar-close" type="button" onClick={onClose} aria-label="Close navigation">
            <ArrowLeft size={17} />
          </button>
        </div>
        <CloneIndexPanel onIndexed={onIndexed} />
        <RepositoryList
          repositories={repositories}
          activeRepositoryId={activeRepositoryId}
          onSelect={onSelectRepo}
          onDelete={onDeleteRepo}
        />
        <SessionList
          sessions={sessions}
          activeSessionId={activeSessionId}
          onSelect={onSelectSession}
        />
      </aside>
    </>
  )
}
