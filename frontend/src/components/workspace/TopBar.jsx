import { Menu, Plus, LogOut, GitBranch } from 'lucide-react'
import ThemeToggle from '../shared/ThemeToggle.jsx'

export default function TopBar({ activeRepoName, username, onNewSession, onLogout, onToggleSidebar }) {
  return (
    <header className="workspace-topbar glass">
      <div className="topbar-context">
        <button
          onClick={onToggleSidebar}
          className="btn btn-ghost mobile-only menu-trigger"
          aria-label="Open workspace navigation"
          type="button"
        >
          <Menu size={17} />
        </button>
        <span className="breadcrumb-muted">Workspace</span>
        <span className="breadcrumb-divider">/</span>
        {activeRepoName ? (
          <span className="topbar-repo" title={activeRepoName}><GitBranch size={15} /> {activeRepoName}</span>
        ) : <span className="breadcrumb-current">Overview</span>}
      </div>
      <div className="topbar-actions">
        {activeRepoName && (
          <button className="btn btn-ghost new-thread-button" onClick={onNewSession} type="button">
            <Plus size={15} /> <span>New thread</span>
          </button>
        )}
        <ThemeToggle />
        <span className="topbar-user" title={username}>{username?.slice(0, 1).toUpperCase() || 'U'}</span>
        <button className="btn btn-ghost logout-button" onClick={onLogout} type="button" aria-label="Log out">
          <LogOut size={15} /><span>Log out</span>
        </button>
      </div>
    </header>
  )
}
