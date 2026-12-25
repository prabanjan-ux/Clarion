import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowRight, LoaderCircle } from 'lucide-react'
import { useAuth } from '../hooks/useAuth.js'
import AuthCard from '../components/auth/AuthCard.jsx'

export default function Register() {
  const { register } = useAuth()
  const navigate = useNavigate()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState(null)
  const [submitting, setSubmitting] = useState(false)

  async function handleSubmit(e) {
    e.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      await register(username, password)
      navigate('/app')
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthCard>
      <div className="auth-form-heading">
        <h1>Create account</h1>
      </div>
      <form onSubmit={handleSubmit} className="auth-form">
        <div>
          <label htmlFor="username">Username</label>
          <input
            id="username"
            type="text"
            autoComplete="username"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            required
          />
        </div>
        <div>
          <label htmlFor="password">Password</label>
          <input
            id="password"
            type="password"
            autoComplete="new-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </div>
        {error && <div className="auth-error" role="alert">{error}</div>}
        <button type="submit" className="btn btn-primary auth-submit" disabled={submitting}>
          {submitting ? <><LoaderCircle size={16} className="spin" /> Creating account…</> : <>Create account <ArrowRight size={16} /></>}
        </button>
      </form>
      <div className="auth-switch">Already have an account? <Link to="/login">Log in</Link></div>
    </AuthCard>
  )
}
