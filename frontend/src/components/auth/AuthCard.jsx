export default function AuthCard({ children }) {
  return (
    <div
      style={{
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: 'var(--space-6)',
      }}
    >
      <div className="card" style={{ width: 360 }}>
        {children}
      </div>
    </div>
  )
}
