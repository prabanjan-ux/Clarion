import { ArrowUpRight, Braces } from 'lucide-react'
import { Link } from 'react-router-dom'

export default function Footer() {
  return (
    <footer className="site-footer section-shell">
      <Link to="/" className="brand-lockup"><span className="brand-mark"><Braces size={17} /></span>clarion<span className="brand-period">.</span></Link>
      <a href="https://github.com/prabanjan-ux/Clarion" target="_blank" rel="noreferrer">
        View on GitHub <ArrowUpRight size={14} />
      </a>
    </footer>
  )
}
