import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth.js'
import AuthCard from '../components/auth/AuthCard.jsx'
import BotMascot from '../components/auth/BotMascot.jsx'

export default function Register() {
  const { register } = useAuth()
  const navigate = useNavigate()

  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [passwordFocused, setPasswordFocused] = useState(false)
  const [status, setStatus] = useState(null)
  const [error, setError] = useState(null)

  async function handleSubmit(e) {
    e.preventDefault()
    setError(null)
    try {
      await register(username, password)
      setStatus('success')
      setTimeout(() => navigate('/app'), 400)
    } catch (err) {
      setStatus('error')
      setError(err.message)
      setTimeout(() => setStatus(null), 500)
    }
  }

  return (
    <AuthCard>
      <BotMascot passwordFocused={passwordFocused} status={status} />

      <h1 style={{ fontSize: 20, fontWeight: 500, textAlign: 'center', marginTop: 0 }}>
        Create your account
      </h1>

      <form onSubmit={handleSubmit}>
        <label htmlFor="username">Username</label>
        <input
          id="username"
          type="text"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          required
        />

        <div style={{ marginTop: 'var(--space-4)' }}>
          <label htmlFor="password">Password</label>
          <input
            id="password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            onFocus={() => setPasswordFocused(true)}
            onBlur={() => setPasswordFocused(false)}
            required
          />
        </div>

        {error && (
          <div style={{ color: 'var(--color-rust)', fontSize: 13, marginTop: 'var(--space-2)' }}>
            {error}
          </div>
        )}

        <button type="submit" className="btn btn-primary" style={{ width: '100%', justifyContent: 'center', marginTop: 'var(--space-6)' }}>
          Sign up
        </button>
      </form>

      <p style={{ textAlign: 'center', fontSize: 13, color: 'var(--color-text-dim)', marginTop: 'var(--space-4)' }}>
        Already have an account? <Link to="/login">Log in</Link>
      </p>
    </AuthCard>
  )
}
