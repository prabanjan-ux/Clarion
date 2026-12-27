export default function Companion({
  state = 'idle',
  animate = true,
  onAnimationEnd,
}) {
  const error = state === 'error'

  return (
    <svg
      className={`clarion-companion is-${state} ${animate ? '' : 'is-static'}`}
      aria-hidden="true"
      width="28"
      height="22"
      viewBox="0 0 28 22"
      fill="none"
    >
      <g className="companion-brace-left" stroke={error ? 'var(--color-rust)' : 'var(--color-teal)'}>
        <path d="M10 3H9a2 2 0 0 0-2 2v5a2 2 0 0 1-2 2 2 2 0 0 1 2 2v5c0 1.1.9 2 2 2h1" />
      </g>
      <g className="companion-brace-right" stroke={error ? 'var(--color-rust)' : 'var(--color-teal)'}>
        <path d="M18 21h1a2 2 0 0 0 2-2v-5c0-1.1.9-2 2-2a2 2 0 0 1-2-2V5a2 2 0 0 0-2-2h-1" />
      </g>
      <g className={`companion-eyes ${error ? 'is-error' : ''}`} onAnimationEnd={onAnimationEnd}>
        {error ? (
          <>
            <path className="companion-error-eye" d="M11 11h2M16 11h2" />
          </>
        ) : (
          <>
            <circle className="companion-eye" cx="12" cy="11" r="1.2" />
            <circle className="companion-eye" cx="16" cy="11" r="1.2" />
          </>
        )}
      </g>
    </svg>
  )
}
