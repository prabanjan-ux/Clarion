import { useState } from 'react'
import { ArrowRight, Check, GitBranch, LoaderCircle } from 'lucide-react'
import { cloneRepo, indexRepo } from '../../api/repository.js'
import { useAuth } from '../../hooks/useAuth.js'

export default function CloneIndexPanel({ onIndexed }) {
  const { token } = useAuth()
  const [url, setUrl] = useState('')
  const [status, setStatus] = useState(null)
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
      await onIndexed(repoName)
      setStatus('complete')
      setUrl('')
      setRepoName(null)
      window.setTimeout(() => setStatus((current) => current === 'complete' ? null : current), 2600)
    } catch (err) {
      setError(err.message)
      setStatus(null)
    }
  }

  return (
    <section className="add-repo-card">
      <div className="sidebar-section-title">Add repository</div>
      <form onSubmit={handleClone} className="clone-form">
        <label className="sr-only" htmlFor="repo-url">Public GitHub repository URL</label>
        <div className="clone-input-wrap">
          <GitBranch size={15} aria-hidden="true" />
          <input
            id="repo-url"
            className="mono"
            type="text"
            placeholder="https://github.com/owner/repo"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            disabled={status === 'cloning' || status === 'indexing'}
          />
        </div>
        {!repoName ? (
          <button type="submit" className="btn btn-primary clone-action" disabled={status === 'cloning' || !url.trim()}>
              {status === 'cloning' ? <><LoaderCircle size={15} className="spin" /> Cloning…</> : <>Clone repository <ArrowRight size={15} /></>}
          </button>
        ) : (
          <button type="button" onClick={handleIndex} className="btn btn-primary clone-action" disabled={status === 'indexing'}>
              {status === 'indexing' ? <><LoaderCircle size={15} className="spin" /> Indexing…</> : <>Index repository <ArrowRight size={15} /></>}
          </button>
        )}
      </form>
      {status === 'indexing' && <p className="clone-progress" role="status">Indexing may take a few minutes.</p>}
      {status === 'complete' && <p className="inline-success" role="status"><Check size={14} /> Ready to query.</p>}
      {error && <p className="inline-error" role="alert">{error}</p>}
    </section>
  )
}
