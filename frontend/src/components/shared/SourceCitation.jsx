import { useState } from 'react'
import { ChevronDown, FileCode2 } from 'lucide-react'

export default function SourceCitation({ index, source }) {
  const [expanded, setExpanded] = useState(false)
  const lineRange = source.start_line == null
    ? 'line unavailable'
    : `L${source.start_line}${source.end_line && source.end_line !== source.start_line ? `–${source.end_line}` : ''}`

  return (
    <div className={`citation-item ${expanded ? 'citation-expanded' : ''}`}>
      <button
        type="button"
        className="citation-trigger"
        onClick={() => setExpanded((v) => !v)}
        aria-expanded={expanded}
        title={`${source.file}:${lineRange}`}
      >
        <span className="citation-number">[{index}]</span>
        <FileCode2 size={15} />
        <span className="citation-path mono">{source.file}</span>
        <span className="citation-lines mono">{lineRange}</span>
        {source.symbol_name && <span className="citation-symbol">{source.symbol_name}</span>}
        <ChevronDown size={14} className="citation-chevron" />
      </button>
      {expanded && (
        <div className="citation-detail">
          <span className="citation-detail-label">SOURCE LOCATION</span>
          <code>{source.file}:{source.start_line ?? '?'}–{source.end_line ?? '?'}</code>
          <p>Use this relative path and line range to locate the source in your repository.</p>
        </div>
      )}
    </div>
  )
}
