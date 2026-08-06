export function formatRelative(isoString) {
  // Backend timestamps have no timezone marker and are UTC --
  // without forcing that here, JS silently parses them as local
  // time, creating a phantom offset equal to your timezone (this
  // is why a message sent seconds ago showed as "5h ago" for a
  // UTC+5:30 timezone).
  const normalized = isoString.endsWith('Z') ? isoString : `${isoString}Z`
  const date = new Date(normalized)
  const now = new Date()
  const diffMs = now - date
  const diffMins = Math.floor(diffMs / 60000)
  const diffHours = Math.floor(diffMins / 60)
  const diffDays = Math.floor(diffHours / 24)

  if (diffMins < 1) return 'just now'
  if (diffMins < 60) return `${diffMins}m ago`
  if (diffHours < 24) return `${diffHours}h ago`
  if (diffDays === 1) return 'yesterday'
  if (diffDays < 7) return `${diffDays} days ago`
  return date.toLocaleDateString()
}