function parseDate(dateString) {
  if (typeof dateString !== 'string' || !dateString.trim()) return null
  const hasTimezone = /(?:Z|[+-]\d{2}:?\d{2})$/i.test(dateString)
  const date = new Date(hasTimezone ? dateString : `${dateString}Z`)
  return Number.isNaN(date.getTime()) ? null : date
}

export function formatRelative(isoString) {
  const date = parseDate(isoString)
  if (!date) return ''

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

export function formatDateTime(isoString) {
  const date = parseDate(isoString)
  return date ? date.toLocaleString() : ''
}
