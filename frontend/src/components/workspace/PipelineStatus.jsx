const STAGES = ['Clone', 'Parse', 'Chunk', 'Embed', 'Retrieve', 'Cite']

/**
 * Reused visual language from the landing page's "how it works"
 * diagram, but here as a live indicator during actual indexing --
 * currentStage is driven by real progress where the API can tell us,
 * otherwise treated as indeterminate.
 */
export default function PipelineStatus({ currentStageIndex }) {
  return (
    <div style={{ display: 'flex', gap: 'var(--space-2)', flexWrap: 'wrap', fontSize: 12 }} className="mono">
      {STAGES.map((stage, i) => {
        const done = i < currentStageIndex
        const active = i === currentStageIndex
        return (
          <span
            key={stage}
            style={{
              padding: '2px 8px',
              borderRadius: 'var(--radius-sm)',
              border: '1px solid var(--color-border)',
              color: done || active ? 'var(--color-signal)' : 'var(--color-text-dim)',
              opacity: done ? 0.6 : 1,
            }}
          >
            {done ? '●' : active ? '▸' : '○'} {stage}
          </span>
        )
      })}
    </div>
  )
}
