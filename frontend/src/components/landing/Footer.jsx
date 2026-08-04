export default function Footer() {
  return (
    <footer
      style={{
        padding: 'var(--space-8)',
        borderTop: '1px solid var(--color-border)',
        fontSize: 13,
        color: 'var(--color-text-dim)',
        display: 'flex',
        justifyContent: 'space-between',
      }}
    >
      <span>Built by Prabanjan R.</span>
      <a href="https://github.com/prabanjan-ux/GitRepo" target="_blank" rel="noreferrer">
        View on GitHub
      </a>
    </footer>
  )
}
