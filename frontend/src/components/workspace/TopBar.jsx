import { Plus, Menu } from 'lucide-react'
import ThemeToggle from '../shared/ThemeToggle.jsx'

export default function TopBar({ activeRepoName, onNewSession, onLogout, onToggleSidebar }) {
  return (
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: 'var(--space-4) var(--space-6)',
        borderBottom: '1px solid var(--color-border)',
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
        <button
          onClick={onToggleSidebar}
          className="btn btn-ghost mobile-only"
          aria-label="Toggle sidebar"
        >
          <Menu size={16} />
        </button>
        <div style={{ fontWeight: 500 }}>{activeRepoName || 'Select a repository'}</div>
      </div>

      <div style={{ display: 'flex', gap: 'var(--space-2)', alignItems: 'center' }}>
        {activeRepoName && (
          <button className="btn btn-ghost" onClick={onNewSession}>
            <Plus size={14} /> New
          </button>
        )}
        <ThemeToggle />
        <button className="btn btn-ghost" onClick={onLogout}>
          Log out
        </button>
      </div>
    </div>
  )
}