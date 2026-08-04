import { useEffect, useState } from 'react'

const STAGES = ['Retrieving', 'Reranking', 'Generating']

/**
 * Replaces a generic spinner with a labeled, multi-stage indicator.
 * We don't have real step-by-step signal from the API for a single
 * request, so this cycles through the actual pipeline stages on a
 * fixed cadence -- honest about being a best-effort approximation,
 * not a fabricated live status (see PipelineStatus for the real one).
 */
export default function ThinkingIndicator() {
  const [stageIndex, setStageIndex] = useState(0)

  useEffect(() => {
    const interval = setInterval(() => {
      setStageIndex((i) => Math.min(i + 1, STAGES.length - 1))
    }, 1200)
    return () => clearInterval(interval)
  }, [])

  return (
    <div
      className="mono"
      style={{
        display: 'flex',
        alignItems: 'center',
        gap: 'var(--space-2)',
        color: 'var(--color-text-dim)',
        fontSize: 13,
      }}
    >
      <span className="thinking-dots" aria-hidden="true">
        <span />
        <span />
        <span />
      </span>
      {STAGES[stageIndex]}...
      <style>{`
        .thinking-dots { display: inline-flex; gap: 3px; }
        .thinking-dots span {
          width: 4px; height: 4px; border-radius: 50%;
          background: var(--color-signal);
          animation: pulse 1s ease-in-out infinite;
        }
        .thinking-dots span:nth-child(2) { animation-delay: 0.15s; }
        .thinking-dots span:nth-child(3) { animation-delay: 0.3s; }
        @keyframes pulse {
          0%, 100% { opacity: 0.3; }
          50% { opacity: 1; }
        }
      `}</style>
    </div>
  )
}
