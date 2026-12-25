import { Link } from 'react-router-dom'
import { Braces } from 'lucide-react'

export default function AuthCard({ children }) {
  return (
    <main className="auth-page">
      <section className="auth-card glass">
        <Link to="/" className="auth-brand" aria-label="Clarion home">
          <span className="brand-mark auth-brand-mark"><Braces size={19} /></span>
          <span>Clarion</span>
        </Link>
        {children}
      </section>
    </main>
  )
}
