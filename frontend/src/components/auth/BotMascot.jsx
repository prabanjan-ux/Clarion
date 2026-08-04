import { usePointerTracking } from '../../hooks/usePointerTracking.js'

/**
 * Cursor-tracking mascot for the auth pages. Eyes shift toward the
 * pointer within a clamped radius; hands cover the eyes when
 * passwordFocused is true. status drives the one-shot bounce/shake
 * on submit success/failure.
 */
export default function BotMascot({ passwordFocused = false, status = null }) {
  const { targetRef, offset } = usePointerTracking(4)

  return (
    <div
      ref={targetRef}
      style={{
        width: 96,
        height: 96,
        margin: '0 auto var(--space-6)',
        animation:
          status === 'success'
            ? 'bot-bounce 0.5s ease'
            : status === 'error'
            ? 'bot-shake 0.4s ease'
            : 'none',
      }}
    >
      <svg viewBox="0 0 96 96" width="96" height="96">
        <circle cx="48" cy="48" r="40" fill="var(--color-surface-raised)" stroke="var(--color-border)" />

        {/* eye sockets */}
        <circle cx="32" cy="42" r="10" fill="var(--color-bg)" />
        <circle cx="64" cy="42" r="10" fill="var(--color-bg)" />

        {/* pupils, shift with cursor */}
        {!passwordFocused && (
          <>
            <circle cx={32 + offset.x} cy={42 + offset.y} r="4" fill="var(--color-signal)" />
            <circle cx={64 + offset.x} cy={42 + offset.y} r="4" fill="var(--color-signal)" />
          </>
        )}

        {/* hands cover eyes on password focus */}
        <g style={{ transition: 'transform 0.25s ease' }} transform={passwordFocused ? 'translate(0,0)' : 'translate(0,40)'}>
          <ellipse cx="32" cy="42" rx="12" ry="10" fill="var(--color-surface-raised)" stroke="var(--color-border)" />
          <ellipse cx="64" cy="42" rx="12" ry="10" fill="var(--color-surface-raised)" stroke="var(--color-border)" />
        </g>

        {/* mouth */}
        <path d="M38 64 Q48 70 58 64" fill="none" stroke="var(--color-text-dim)" strokeWidth="2" strokeLinecap="round" />
      </svg>

      <style>{`
        @keyframes bot-bounce {
          0%, 100% { transform: translateY(0); }
          50% { transform: translateY(-8px); }
        }
        @keyframes bot-shake {
          0%, 100% { transform: translateX(0); }
          25% { transform: translateX(-6px); }
          75% { transform: translateX(6px); }
        }
        @media (prefers-reduced-motion: reduce) {
          div { animation: none !important; }
        }
      `}</style>
    </div>
  )
}
