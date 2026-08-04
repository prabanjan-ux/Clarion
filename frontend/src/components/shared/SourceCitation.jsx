import { useState } from 'react'

/**
 * One inline footnote-style citation marker. Expands in place into
 * a small code snippet panel -- the signature interaction of the
 * whole app: precise, verifiable citation rather than a generic
 * "Sources" list at the bottom of an answer.
 */
export default function SourceCitation({ index, source }) {
  const [expanded, setExpanded] = useState(false)

  return (
    <span style={{ display: 'inline' }}>
      <sup
        onClick={() => setExpanded((v) => !v)}
        style={{
          color: 'var(--color-signal)',
          cursor: 'pointer',
          fontFamily: 'var(--font-mono)',
          fontWeight: 500,
          marginLeft: 2,
        }}
        title={`${source.file}:${source.start_line}-${source.end_line}`}
      >
        [{index}]
      </sup>

      {expanded && (
        <div
          className="mono"
          style={{
            marginTop: 'var(--space-2)',
            marginBottom: 'var(--space-2)',
            padding: 'var(--space-3)',
            background: 'var(--color-surface-raised)',
            border: '1px solid var(--color-border)',
            borderRadius: 'var(--radius-sm)',
            fontSize: 13,
            lineHeight: 1.5,
            overflowX: 'auto',
          }}
        >
          <div style={{ color: 'var(--color-text-dim)', marginBottom: 'var(--space-2)' }}>
            {source.file}:{source.start_line}-{source.end_line}
            {source.symbol_name ? ` · ${source.symbol_name}` : ''}
          </div>
        </div>
      )}
    </span>
  )
}
