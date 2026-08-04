import { useState } from 'react'
import { cloneRepo, indexRepo } from '../../api/repository.js'
import { useAuth } from '../../hooks/useAuth.js'

export default function CloneIndexPanel({ onIndexed }) {
  const { token } = useAuth()
  const [url, setUrl] = useState('')
  const [status, setStatus] = useState(null) // 'cloning' | 'indexing' | null
  const [error, setError] = useState(null)
  const [repoName, setRepoName] = useState(null)

  async function handleClone(e) {
    e.preventDefault()
    setError(null)
    setStatus('cloning')
    try {
      const result = await cloneRepo(url, token)
      setRepoName(result.repository)
      setStatus(null)
    } catch (err) {
      setError(err.message)
      setStatus(null)
    }
  }

  async function handleIndex() {
    setError(null)
    setStatus('indexing')
    try {
      await indexRepo(repoName, token)
      setStatus(null)
      onIndexed(repoName)
      setUrl('')
      setRepoName(null)
    } catch (err) {
      setError(err.message)
      setStatus(null)
    }
  }

  return (
    <form onSubmit={handleClone} style={{ marginBottom: 'var(--space-6)' }}>
      <label htmlFor="repo-url">Repository URL</label>
      <input
        id="repo-url"
        className="mono"
        type="text"
        placeholder="https://github.com/user/repo"
        value={url}
        onChange={(e) => setUrl(e.target.value)}
      />

      {!repoName ? (
        <button
          type="submit"
          className="btn btn-primary"
          style={{ width: '100%', justifyContent: 'center', marginTop: 'var(--space-2)' }}
          disabled={status === 'cloning' || !url.trim()}
        >
          {status === 'cloning' ? 'Cloning...' : 'Clone'}
        </button>
      ) : (
        <button
          type="button"
          onClick={handleIndex}
          className="btn btn-primary"
          style={{ width: '100%', justifyContent: 'center', marginTop: 'var(--space-2)' }}
          disabled={status === 'indexing'}
        >
          {status === 'indexing'
            ? 'Indexing... this can take a few minutes for larger repos'
            : `Index ${repoName}`}
        </button>
      )}

      {error && (
        <div style={{ color: 'var(--color-rust)', fontSize: 13, marginTop: 'var(--space-2)' }}>
          {error}
        </div>
      )}
    </form>
  )
}
