import { useId, useState } from 'react'
import { ChevronDown, Copy, ExternalLink } from 'lucide-react'

function Finding({ finding }) {
  const [expanded, setExpanded] = useState(false)
  const detailId = useId()
  const confidence = finding.confidence === 'high'
    ? 'High'
    : finding.confidence === 'possible'
      ? 'Possible'
      : 'Unverified'

  return (
    <div className={`migration-finding ${expanded ? 'is-expanded' : ''}`}>
      <button
        type="button"
        className="migration-finding-trigger"
        onClick={() => setExpanded((value) => !value)}
        aria-expanded={expanded}
        aria-controls={detailId}
      >
        <span className="migration-line mono">
          L{finding.line}{finding.end_line > finding.line ? `–${finding.end_line}` : ''}
        </span>
        <span className="migration-finding-copy">
          <span className="migration-symbol">{finding.symbol}</span>
          <span>{finding.change}{finding.parameter ? ` · ${finding.parameter}` : ''}</span>
        </span>
        <span className={`migration-status-label is-${finding.status || 'unverified'}`}>
          {(finding.status || 'unverified').replaceAll('_', ' ')}
        </span>
        <span className={`migration-confidence ${finding.confidence === 'high' ? 'is-high' : ''}`}>
          {confidence}
        </span>
        <ChevronDown size={15} className="migration-chevron" aria-hidden="true" />
      </button>
      <div className="migration-finding-detail" id={detailId} hidden={!expanded}>
        {finding.context && finding.context !== finding.code && (
          <div className="migration-code-block">
            <span className="migration-code-label">Context</span>
            <pre className="migration-code">{finding.context}</pre>
          </div>
        )}
        <div className="migration-code-grid">
          <div className="migration-code-block">
            <span className="migration-code-label">Current code</span>
            <pre className="migration-code">{finding.code}</pre>
          </div>
          <div className="migration-code-block">
            <span className="migration-code-label">Suggested replacement (not applied)</span>
            {finding.replacement_code ? (
              <pre className="migration-code">{finding.replacement_code}</pre>
            ) : (
              <p className="migration-no-replacement">No replacement could be suggested confidently.</p>
            )}
          </div>
        </div>
        <div className="migration-fix">
          <span>Why</span>
          <p>{finding.fix}</p>
        </div>
        {finding.evidence?.length > 0 && (
          <div className="migration-evidence" aria-label="Evidence">
            {finding.evidence.map((item, index) => (
              <div className="migration-evidence-item" key={`${item.source}-${index}`}>
                <a href={item.url} target="_blank" rel="noreferrer">
                  {item.source} <ExternalLink size={12} aria-hidden="true" />
                </a>
                {item.excerpt && <p>{item.excerpt}</p>}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

export default function MigrationReport({ report }) {
  const [copyStatus, setCopyStatus] = useState('')
  const findingsByFile = report.findings.reduce((groups, finding) => {
    const items = groups.get(finding.file) || []
    items.push(finding)
    groups.set(finding.file, items)
    return groups
  }, new Map())
  const affectedLines = new Set(report.findings.map((finding) => `${finding.file}:${finding.line}`)).size
  const affectedFiles = findingsByFile.size
  const summary = report.summary || {
    total_usages: report.findings.length,
    supported: report.findings.filter((finding) => finding.status === 'supported').length,
    deprecated: report.findings.filter((finding) => finding.status === 'deprecated').length,
    incompatible: report.findings.filter((finding) => ['removed', 'renamed', 'relocated', 'signature_changed', 'behavior_changed'].includes(finding.status)).length,
    unverified: report.findings.filter((finding) => !finding.status || finding.status === 'unverified').length,
  }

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
      <div className="migration-report-summary">
        <span><strong>{summary.total_usages}</strong> API usages</span>
        <span><strong>{summary.supported}</strong> supported</span>
        <span><strong>{summary.deprecated}</strong> deprecated</span>
        <span><strong>{summary.incompatible}</strong> incompatible</span>
        <span><strong>{summary.unverified}</strong> unverified</span>
        <span><strong>{affectedLines}</strong> affected lines</span>
        <span><strong>{affectedFiles}</strong> affected files</span>
        <span><strong>{report.files_scanned}</strong> files scanned</span>
      </div>

      <div className="migration-report-actions">
        <button type="button" className="btn btn-ghost" onClick={copyMarkdown}>
          <Copy size={14} /> Copy Markdown
        </button>
        {report.changelog_url && (
          <a className="migration-changelog-link" href={report.changelog_url} target="_blank" rel="noreferrer">
            Changelog <ExternalLink size={13} />
          </a>
        )}
        <span className="migration-copy-status" role="status" aria-live="polite">{copyStatus}</span>
      </div>

      {report.findings.length === 0 ? (
        <p className="migration-empty">No affected lines were detected. This does not prove the upgrade is safe.</p>
      ) : (
        <div className="migration-file-list">
          {[...findingsByFile].map(([file, findings]) => (
            <section className="migration-file" key={file}>
              <h3 className="migration-file-path mono">{file}</h3>
              <div className="migration-findings">
                {findings.map((finding, index) => (
                  <Finding key={`${finding.line}-${finding.symbol}-${index}`} finding={finding} />
                ))}
              </div>
            </section>
          ))}
        </div>
      )}

      {report.behaviour_notes.length > 0 && (
        <section className="migration-notes">
          <h3>Behavior changes to verify</h3>
          <ul>{report.behaviour_notes.map((note, index) => <li key={index}>{note}</li>)}</ul>
        </section>
      )}

      {report.warnings.length > 0 && (
        <div className="migration-warnings" aria-label="Report warnings">
          <ul>{report.warnings.map((warning, index) => <li key={index}>{warning}</li>)}</ul>
        </div>
      )}
    </section>
  )
}
