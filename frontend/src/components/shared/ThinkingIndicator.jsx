import Companion from './Companion.jsx'

export default function ThinkingIndicator() {
  return (
    <div className="thinking-indicator" role="status" aria-live="polite">
      <Companion state="searching" />
      Working through your question…
    </div>
  )
}
