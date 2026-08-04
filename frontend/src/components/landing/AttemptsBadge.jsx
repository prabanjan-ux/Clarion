export default function AttemptsBadge({ repositoryName, attemptsRemaining }) {
  return (
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        gap: 'var(--space-3)',
        marginBottom: 'var(--space-4)',
        fontSize: 13,
        color: 'var(--color-text-dim)',
      }}
    >
      <span className="mono">📦 {repositoryName}</span>
      <span>
        {attemptsRemaining} of 5 free questions remaining
      </span>
    </div>
  )
}
