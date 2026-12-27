import { useEffect, useRef, useState } from 'react'
import { LoaderCircle, RotateCcw } from 'lucide-react'
import { createMigrationReport, getMigrationReport } from '../../api/migration.js'
import MigrationReport from './MigrationReport.jsx'

const POLL_MS = 2000
const MAX_POLL_FAILURES = 4

const STAGES = {
  download: 'Downloading both package versions',
  scan: 'Scanning your Python files',
  diff: 'Comparing the package APIs',
  evidence: 'Reading release notes',
  classify: 'Classifying each usage',
  explain: 'Drafting explanations',
}

// A simplified PEP 440 shape; the server makes the authoritative check.
const VERSION = /^v?(\d+!)?\d+(\.\d+)*((a|b|c|rc|alpha|beta|pre|preview)\.?\d*)?(\.?post\.?\d*)?(\.?dev\.?\d*)?(\+[a-z0-9.]+)?$/i
const PACKAGE = /^[a-z0-9]([a-z0-9._-]{0,98}[a-z0-9])?$/i

function compareReleases(first, second) {
  const release = (value) => value.replace(/^v/i, '').match(/^\d+(\.\d+)*/)[0].split('.').map(Number)
  const a = release(first)
  const b = release(second)
  for (let i = 0; i < Math.max(a.length, b.length); i += 1) {
    if ((a[i] || 0) !== (b[i] || 0)) return (a[i] || 0) - (b[i] || 0)
  }
  return 0
}

function validate({ packageName, currentVersion, targetVersion }) {
  const errors = {}
  if (!PACKAGE.test(packageName)) errors.packageName = 'Enter a PyPI package name.'
  if (!VERSION.test(currentVersion)) errors.currentVersion = 'Enter a version such as 1.5.3.'
  if (!VERSION.test(targetVersion)) errors.targetVersion = 'Enter a version such as 2.2.0.'
  else if (!errors.currentVersion) {
    const order = compareReleases(currentVersion, targetVersion)
    // Equal release numbers may still differ by a suffix (rc, post), which the server compares.
    if (order > 0 || currentVersion === targetVersion) errors.targetVersion = 'Must be newer than the current version.'
  }
  return errors
}

const FIELDS = [
  { name: 'packageName', id: 'migration-package', label: 'Package', placeholder: 'pandas' },
  { name: 'currentVersion', id: 'migration-current', label: 'Current version', placeholder: '1.5.3', mono: true },
  { name: 'targetVersion', id: 'migration-target', label: 'Target version', placeholder: '2.2.0', mono: true },
]

export default function MigrationPanel({ repository, token }) {
  const [values, setValues] = useState({ packageName: '', currentVersion: '', targetVersion: '' })
  const [errors, setErrors] = useState({})
  const [report, setReport] = useState(null)
  const [running, setRunning] = useState(false)
  const [stage, setStage] = useState(null)
  const [error, setError] = useState(null)
  const timer = useRef(null)
  // Each run gets a number; replies for an older run (or after unmount) are ignored.
  const run = useRef(0)

  useEffect(() => () => {
    run.current += 1
    clearTimeout(timer.current)
  }, [repository])

  function fail(message) {
    setError(message)
    setRunning(false)
  }

  function poll(reportId, current, failures = 0) {
    timer.current = setTimeout(async () => {
      try {
        const result = await getMigrationReport(reportId, token)
        if (current !== run.current) return
        if (result.status === 'completed') {
          setReport(result)
          setRunning(false)
        } else if (result.status === 'failed') {
          fail(result.error || 'The report could not be built.')
        } else {
          setStage(result.stage)
          poll(reportId, current)
        }
      } catch (requestError) {
        if (current !== run.current) return
        const permanent = requestError.status >= 400 && requestError.status < 500
        if (permanent || failures >= MAX_POLL_FAILURES) fail(requestError.message)
        else poll(reportId, current, failures + 1)
      }
    }, POLL_MS)
  }

  async function start() {
    const trimmed = Object.fromEntries(Object.entries(values).map(([key, value]) => [key, value.trim()]))
    const problems = validate(trimmed)
    setErrors(problems)
    if (Object.keys(problems).length > 0) return

    run.current += 1
    const current = run.current
    clearTimeout(timer.current)
    setRunning(true)
    setStage(null)
    setError(null)
    setReport(null)
    try {
      const { report_id: reportId } = await createMigrationReport(
        repository, trimmed.packageName, trimmed.currentVersion, trimmed.targetVersion, token
      )
      if (current === run.current) poll(reportId, current)
    } catch (requestError) {
      if (current === run.current) fail(requestError.message)
    }
  }

  function handleSubmit(event) {
    event.preventDefault()
    start()
  }

  return (
    <section className="migration-panel" aria-label="Version migration">
      <form className="migration-form glass" onSubmit={handleSubmit} noValidate>
        <div className="migration-fields">
          {FIELDS.map((field) => (
            <div className="migration-field" key={field.name}>
              <label htmlFor={field.id}>{field.label}</label>
              <input
                id={field.id}
                className={field.mono ? 'mono' : undefined}
                type="text"
                autoComplete="off"
                spellCheck="false"
                placeholder={field.placeholder}
                value={values[field.name]}
                onChange={(event) => {
                  setValues({ ...values, [field.name]: event.target.value })
                  setErrors({ ...errors, [field.name]: undefined })
                }}
                disabled={running}
                aria-invalid={Boolean(errors[field.name])}
                aria-describedby={errors[field.name] ? `${field.id}-error` : undefined}
              />
              {errors[field.name] && (
                <p className="migration-field-error" id={`${field.id}-error`}>{errors[field.name]}</p>
              )}
            </div>
          ))}
          <button className="btn btn-primary migration-submit" type="submit" disabled={running}>
            {running ? <><LoaderCircle size={15} className="spin" /> Working…</> : 'Generate report'}
          </button>
        </div>
      </form>

      <div className="migration-status" role="status" aria-live="polite">
        {running && (
          <><LoaderCircle size={16} className="spin" /> {STAGES[stage] || 'Waiting to start'}…</>
        )}
      </div>
      {error && (
        <div className="migration-error" role="alert">
          <div className="inline-error">{error}</div>
          <button type="button" className="btn btn-ghost" onClick={start}>
            <RotateCcw size={14} /> Retry
          </button>
        </div>
      )}
      {report && <MigrationReport report={report} />}
    </section>
  )
}
