export default function ThinkingIndicator() {
  return (
    <div className="thinking-indicator" role="status" aria-live="polite">
      <span className="thinking-orb" aria-hidden="true"><span /><span /><span /></span>
      Working through your question…
    </div>
  )
}
