import { useState } from 'react'
import { LoaderCircle } from 'lucide-react'
import { generateMigrationReport } from '../../api/migration.js'
import MigrationReport from './MigrationReport.jsx'

export default function MigrationPanel({ repository, token }) {
  const [packageName, setPackageName] = useState('')
  const [currentVersion, setCurrentVersion] = useState('')
  const [targetVersion, setTargetVersion] = useState('')
  const [report, setReport] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  async function handleSubmit(event) {
    event.preventDefault()
    setLoading(true)
    setError(null)
    setReport(null)

    try {
      const result = await generateMigrationReport(
        repository,
        packageName.trim(),
        currentVersion.trim(),
        targetVersion.trim(),
        token
      )
      setReport(result)
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="migration-panel" aria-label="Version migration">
      <form className="migration-form glass" onSubmit={handleSubmit}>
        <div className="migration-fields">
          <div className="migration-field">
            <label htmlFor="migration-package">Package</label>
            <input
              id="migration-package"
              type="text"
              placeholder="flask"
              value={packageName}
              onChange={(event) => setPackageName(event.target.value)}
              disabled={loading}
              required
            />
          </div>
          <div className="migration-field">
            <label htmlFor="migration-current">Current version</label>
            <input
              id="migration-current"
              className="mono"
              type="text"
              placeholder="1.1.4"
              value={currentVersion}
              onChange={(event) => setCurrentVersion(event.target.value)}
              disabled={loading}
              required
            />
          </div>
          <div className="migration-field">
            <label htmlFor="migration-target">Target version</label>
            <input
              id="migration-target"
              className="mono"
              type="text"
              placeholder="2.1.0"
              value={targetVersion}
              onChange={(event) => setTargetVersion(event.target.value)}
              disabled={loading}
              required
            />
          </div>
          <button className="btn btn-primary migration-submit" type="submit" disabled={loading}>
            {loading ? <><LoaderCircle size={15} className="spin" /> Comparing…</> : 'Generate report'}
          </button>
        </div>
      </form>

      <div className={`migration-status ${loading ? 'is-loading' : ''}`} role={error ? 'alert' : 'status'} aria-live="polite">
        {loading && <><LoaderCircle size={16} className="spin" /> Comparing versions and scanning your code...</>}
        {error && <div className="inline-error">{error}</div>}
      </div>
      {report && <MigrationReport report={report} />}
    </section>
  )
}
