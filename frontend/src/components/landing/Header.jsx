import { Link } from 'react-router-dom'
import ThemeToggle from '../shared/ThemeToggle.jsx'

export default function Header() {
  return (
    <header
      style={{
        position: 'sticky',
        top: 0,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: 'var(--space-4) var(--space-8)',
        borderBottom: '1px solid var(--color-border)',
        background: 'var(--color-bg)',
        zIndex: 10,
      }}
    >
      <div style={{ fontWeight: 500, fontSize: 16 }}>Clarion</div>

      <nav style={{ display: 'flex', gap: 'var(--space-6)', fontSize: 14 }}>
        <a href="#features">Features</a>
        <a href="#how-it-works">How it works</a>
        <a href="#try-it">Try it</a>
      </nav>

      <div style={{ display: 'flex', gap: 'var(--space-2)', alignItems: 'center' }}>
        <ThemeToggle />
        <Link to="/login" className="btn btn-ghost">Log in</Link>
        <Link to="/register" className="btn btn-primary">Sign up</Link>
      </div>
    </header>
  )
}
