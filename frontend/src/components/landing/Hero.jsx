import { ArrowDown, ArrowUpRight } from 'lucide-react'
import { Link } from 'react-router-dom'

export default function Hero() {
  return (
    <section className="hero section-shell">
      <div className="hero-copy">
        <h1>Ask a codebase.<br /><span>Get cited answers.</span></h1>
        <p className="hero-lede">
          Index a public GitHub repository, ask questions, and trace answers to source lines.
        </p>
        <div className="hero-actions">
          <a className="btn btn-primary" href="#try-it">Try the demo <ArrowDown size={16} /></a>
          <Link className="hero-text-link" to="/register">Add a repository <ArrowUpRight size={16} /></Link>
        </div>
      </div>
    </section>
  )
}
