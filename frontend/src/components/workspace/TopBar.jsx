import { Plus } from 'lucide-react'
import ThemeToggle from '../shared/ThemeToggle.jsx'

export default function TopBar({ activeRepoName, onNewSession, onLogout }) {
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
      <div style={{ fontWeight: 500 }}>{activeRepoName || 'Select a repository'}</div>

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
