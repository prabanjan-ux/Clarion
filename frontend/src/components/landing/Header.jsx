import { Link } from 'react-router-dom'
import { ArrowUpRight, Braces } from 'lucide-react'
import ThemeToggle from '../shared/ThemeToggle.jsx'

export default function Header() {
  return (
    <header className="site-header glass">
      <Link to="/" className="brand-lockup" aria-label="Clarion home">
        <span className="brand-mark"><Braces size={19} strokeWidth={2.2} /></span>
        <span>clarion<span className="brand-period">.</span></span>
      </Link>
      <nav className="site-nav" aria-label="Main navigation">
        <a href="#features">Features</a>
        <a href="#how-it-works">How it works</a>
        <a href="#try-it">Demo</a>
      </nav>
      <div className="header-actions">
        <ThemeToggle />
        <Link to="/login" className="btn btn-ghost header-login">Log in</Link>
        <Link to="/register" className="btn btn-primary header-signup">
          Create account <ArrowUpRight size={15} />
        </Link>
      </div>
    </header>
  )
}
