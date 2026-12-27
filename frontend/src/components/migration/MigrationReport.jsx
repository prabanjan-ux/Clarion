import { useMemo, useState } from 'react'
import { Copy, ExternalLink } from 'lucide-react'

const STATUSES = [
  ['removed', 'Removed'],
  ['renamed_or_relocated', 'Renamed or moved'],
  ['signature_changed', 'Signature changed'],
  ['deprecated', 'Deprecated'],
  ['behavior_changed', 'Behavior changed'],
  ['unverified', 'Unverified'],
  ['supported', 'Supported'],
]
const LABELS = Object.fromEntries(STATUSES)
const ORDER = STATUSES.map(([status]) => status)

// Server-provided links only, and only https.
const safeUrl = (url) => (typeof url === 'string' && url.startsWith('https://') ? url : null)

// One entry per distinct fix and code. Uses without a fix share one example line.
function mergeOccurrences(occurrences) {
  const merged = new Map()
  occurrences.forEach((item) => {
    const fix = item.replacement_code
      ? [...item.required_imports, item.replacement_code].join('\n')
      : null
    const key = JSON.stringify(fix ? [item.original_code, fix] : null)
    if (!merged.has(key)) merged.set(key, { code: item.original_code, fix, places: [], items: [] })
    merged.get(key).places.push(`${item.file}:${item.line}`)
    merged.get(key).items.push(item)
  })
  return [...merged.values()]
}

function Rule({ rule, evidence }) {
  const links = new Map(
    rule.evidence_ids
      .map((id) => evidence.get(id))
      .filter((source) => source && safeUrl(source.url))
      .map((source) => [source.url, source])
  )

  return (
    <article className="migration-finding">
      <header className="migration-finding-head">
        <span className="migration-symbol mono">{rule.symbol}</span>
        <span className={`migration-status-label is-${rule.status}`}>{LABELS[rule.status]}</span>
      </header>
      <p className="migration-text">{rule.explanation}</p>
      {mergeOccurrences(rule.occurrences).map((entry) => (
        <div className="migration-change" key={`${entry.places[0]}-${entry.items[0].column}`}>
          <span className="migration-code-label">{entry.places.join(', ')}</span>
          <pre className="migration-code">{entry.code}</pre>
          {entry.fix && (
            <>
              <span className="migration-code-label">Change to (not applied)</span>
              <pre className="migration-code is-fix">{entry.fix}</pre>
            </>
          )}
          {!entry.fix && !['supported', 'unverified'].includes(rule.status) && (
            <span className="migration-review">No checked fix. Review by hand.</span>
          )}
          {entry.fix && entry.items.some((item) => item.manual_review) && (
            <span className="migration-review">Check this fix before using it.</span>
          )}
        </div>
      ))}
      {links.size > 0 && (
        <p className="migration-evidence">
          {[...links.values()].map((source) => (
            <a key={source.url} href={source.url} target="_blank" rel="noreferrer" title={source.excerpt}>
              {source.type.replaceAll('_', ' ')} <ExternalLink size={11} aria-hidden="true" />
            </a>
          ))}
        </p>
      )}
    </article>
  )
}

export default function MigrationReport({ report }) {
  const [status, setStatus] = useState('all')
  const [file, setFile] = useState('all')
  const [copyStatus, setCopyStatus] = useState('')
  const { summary } = report

  const evidence = useMemo(() => new Map(report.evidence.map((item) => [item.id, item])), [report])
  const files = useMemo(() => [...new Set(
    report.rules.flatMap((rule) => rule.occurrences.map((item) => item.file))
  )].sort(), [report])

  const visible = report.rules
    .filter((rule) => status === 'all' || rule.status === status)
    .map((rule) => ({ ...rule, occurrences: rule.occurrences.filter((item) => file === 'all' || item.file === file) }))
    .filter((rule) => rule.occurrences.length > 0)
    .sort((a, b) => ORDER.indexOf(a.status) - ORDER.indexOf(b.status))
  // Supported usages are folded away unless they are what was asked for.
  const main = visible.filter((rule) => status === 'supported' || rule.status !== 'supported')
  const supported = status === 'all' ? visible.filter((rule) => rule.status === 'supported') : []

  async function copyMarkdown() {
    try {
      await navigator.clipboard.writeText(report.markdown)
      setCopyStatus('Copied.')
    } catch {
      setCopyStatus('Could not copy.')
    }
  }

  const render = (rules) => rules.map((rule) => <Rule key={rule.rule_id} rule={rule} evidence={evidence} />)

  return (
    <section className="migration-report glass" aria-label="Version migration report">
      <p className="migration-headline">
        <strong>{summary.incompatible}</strong> incompatible of {summary.total_usages} usages
      </p>

      <div className="migration-filters" role="group" aria-label="Filter by status">
        <button type="button" aria-pressed={status === 'all'} onClick={() => setStatus('all')}>
          All <strong>{summary.total_usages}</strong>
        </button>
        {STATUSES.filter(([value]) => summary[value] > 0).map(([value, label]) => (
          <button type="button" key={value} aria-pressed={status === value} onClick={() => setStatus(value)}>
            {label} <strong>{summary[value]}</strong>
          </button>
        ))}
      </div>

      <div className="migration-report-actions">
        {files.length > 1 && (
          <label className="migration-file-filter">
            File
            <select value={file} onChange={(event) => setFile(event.target.value)}>
              <option value="all">All files</option>
              {files.map((name) => <option key={name} value={name}>{name}</option>)}
            </select>
          </label>
        )}
        <button type="button" className="btn btn-ghost" onClick={copyMarkdown}>
          <Copy size={14} /> Copy Markdown
        </button>
        <span className="migration-copy-status" role="status" aria-live="polite">{copyStatus}</span>
      </div>

      {summary.total_usages === 0 && <p className="migration-empty">No usages of this package were found.</p>}
      {render(main)}

      {supported.length > 0 && (
        <details className="migration-supported">
          <summary>{summary.supported} supported</summary>
          {render(supported)}
        </details>
      )}

      {(report.warnings.length > 0 || report.skipped_files.length > 0) && (
        <details className="migration-warnings">
          <summary>{report.warnings.length + report.skipped_files.length} warnings</summary>
          <ul>
            {report.warnings.map((warning, index) => <li key={index}>{warning}</li>)}
            {report.skipped_files.map((name) => <li key={name}>Skipped: {name}</li>)}
          </ul>
        </details>
      )}
      <p className="migration-empty">A clean report does not prove the upgrade is safe.</p>
    </section>
  )
}
