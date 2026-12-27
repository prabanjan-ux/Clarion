import { useMemo, useState } from 'react'
import { AlertTriangle, ChevronRight, Copy, ExternalLink } from 'lucide-react'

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

function Finding({ item, evidence }) {
  const { rule, occurrence } = item
  const links = rule.evidence_ids.map((id) => evidence.get(id)).filter(Boolean)
  const lines = occurrence.end_line > occurrence.line
    ? `${occurrence.line}–${occurrence.end_line}`
    : occurrence.line
  const suggestion = occurrence.replacement_code
    ? [...occurrence.required_imports, occurrence.replacement_code].join('\n')
    : null

  return (
    <details className="migration-finding">
      <summary className="migration-finding-trigger">
        <ChevronRight size={15} className="migration-chevron" aria-hidden="true" />
        <span className="migration-line mono">L{lines}</span>
        <span className="migration-symbol mono">{rule.symbol}</span>
        <span className={`migration-status-label is-${rule.status}`}>{LABELS[rule.status]}</span>
        <span className="migration-confidence">{occurrence.confidence} confidence</span>
        {occurrence.manual_review && rule.status !== 'supported' && (
          <span className="migration-review">
            <AlertTriangle size={12} aria-hidden="true" /> Review by hand
          </span>
        )}
      </summary>
      <div className="migration-finding-detail">
        <p className="migration-text">{rule.explanation}</p>
        {occurrence.notes && <p className="migration-text">{occurrence.notes}</p>}
        <div className={rule.status === 'supported' ? undefined : 'migration-code-grid'}>
          <div className="migration-code-block">
            <span className="migration-code-label">{occurrence.file}, line {lines}</span>
            <pre className="migration-code">{occurrence.original_code}</pre>
          </div>
          {rule.status !== 'supported' && (
            <div className="migration-code-block">
              <span className="migration-code-label">Suggested code (not applied)</span>
              {suggestion
                ? <pre className="migration-code">{suggestion}</pre>
                : <p className="migration-no-replacement">No replacement could be checked, so none is shown.</p>}
            </div>
          )}
        </div>
        {links.length > 0 && (
          <ul className="migration-evidence" aria-label="Evidence">
            {links.map((source) => (
              <li key={source.id}>
                {safeUrl(source.url) && (
                  <a href={source.url} target="_blank" rel="noreferrer">
                    {source.type.replaceAll('_', ' ')}, {source.version}
                    <ExternalLink size={12} aria-hidden="true" />
                  </a>
                )}
                <p>{source.excerpt}</p>
              </li>
            ))}
          </ul>
        )}
      </div>
    </details>
  )
}

function groupByFile(items) {
  const groups = new Map()
  items
    .slice()
    .sort((a, b) => a.occurrence.file.localeCompare(b.occurrence.file)
      || a.occurrence.line - b.occurrence.line || a.occurrence.column - b.occurrence.column)
    .forEach((item) => {
      if (!groups.has(item.occurrence.file)) groups.set(item.occurrence.file, [])
      groups.get(item.occurrence.file).push(item)
    })
  return [...groups]
}

function FileGroups({ items, evidence }) {
  return (
    <div className="migration-file-list">
      {groupByFile(items).map(([file, findings]) => (
        <section className="migration-file" key={file}>
          <h3 className="migration-file-path mono">{file}</h3>
          {findings.map((item) => (
            <Finding
              key={`${item.rule.rule_id}-${item.occurrence.line}-${item.occurrence.column}-${item.index}`}
              item={item}
              evidence={evidence}
            />
          ))}
        </section>
      ))}
    </div>
  )
}

export default function MigrationReport({ report }) {
  const [status, setStatus] = useState('all')
  const [file, setFile] = useState('all')
  const [copyStatus, setCopyStatus] = useState('')
  const { summary } = report

  const evidence = useMemo(() => new Map(report.evidence.map((item) => [item.id, item])), [report])
  const items = useMemo(() => report.rules
    .flatMap((rule) => rule.occurrences.map((occurrence, index) => ({ rule, occurrence, index })))
    .sort((a, b) => ORDER.indexOf(a.rule.status) - ORDER.indexOf(b.rule.status)), [report])
  const files = useMemo(() => [...new Set(items.map((item) => item.occurrence.file))].sort(), [items])

  const visible = items.filter((item) => (status === 'all' || item.rule.status === status)
    && (file === 'all' || item.occurrence.file === file))
  // Supported usages are folded away unless they are what was asked for.
  const main = visible.filter((item) => status === 'supported' || item.rule.status !== 'supported')
  const supported = status === 'all' ? visible.filter((item) => item.rule.status === 'supported') : []

  async function copyMarkdown() {
    try {
      await navigator.clipboard.writeText(report.markdown)
      setCopyStatus('Markdown copied.')
    } catch {
      setCopyStatus('Could not copy Markdown.')
    }
  }

  return (
    <section className="migration-report glass" aria-label="Version migration report">
      <p className="migration-headline">
        <strong>{summary.incompatible}</strong> incompatible of {summary.total_usages} usages of{' '}
        <span className="mono">{report.package}</span> from {report.current_version} to {report.target_version}.
        {' '}{summary.affected_files} of {summary.files_scanned} files need a look.
      </p>

      <div className="migration-filters" role="group" aria-label="Filter by status">
        <button type="button" aria-pressed={status === 'all'} onClick={() => setStatus('all')}>
          All <strong>{summary.total_usages}</strong>
        </button>
        {STATUSES.map(([value, label]) => (
          <button
            type="button"
            key={value}
            aria-pressed={status === value}
            disabled={summary[value] === 0}
            onClick={() => setStatus(value)}
          >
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

      <p className="migration-empty">
        {summary.total_usages === 0 ? 'No usages of this package were found. ' : ''}
        An empty or clean report does not prove the upgrade is safe. Run your tests after upgrading.
      </p>

      <FileGroups items={main} evidence={evidence} />

      {supported.length > 0 && (
        <details className="migration-supported">
          <summary>{supported.length} supported usages</summary>
          <FileGroups items={supported} evidence={evidence} />
        </details>
      )}

      {(report.warnings.length > 0 || report.skipped_files.length > 0) && (
        <div className="migration-warnings" aria-label="Report warnings">
          <ul>
            {report.warnings.map((warning, index) => <li key={index}>{warning}</li>)}
            {report.skipped_files.map((name) => <li key={name}>Skipped: {name}</li>)}
          </ul>
        </div>
      )}
    </section>
  )
}
