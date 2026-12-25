export default function AttemptsBadge({ repositoryName, attemptsRemaining }) {
  return (
    <div className="demo-meta">
      <span>Demo repository: <span className="mono">{repositoryName}</span></span>
      <span>{attemptsRemaining} of 5 questions remaining</span>
    </div>
  )
}
