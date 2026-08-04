export default function Hero() {
  return (
    <section
      style={{
        display: 'flex',
        gap: 'var(--space-8)',
        padding: 'var(--space-12) var(--space-8)',
        flexWrap: 'wrap',
        alignItems: 'center',
      }}
    >
      <div style={{ flex: 1, minWidth: 280 }}>
        <h1 style={{ fontSize: 32, fontWeight: 500, lineHeight: 1.3 }}>
          Ask any codebase a question.
        </h1>
        <p style={{ color: 'var(--color-text-dim)', fontSize: 16 }}>
          Get answers cited to the exact file and line -- not a guess,
          a reference you can check yourself.
        </p>
      </div>

      <div className="card mono" style={{ flex: 1, minWidth: 280, fontSize: 13 }}>
        <div style={{ color: 'var(--color-text-dim)', marginBottom: 'var(--space-2)' }}>
          &gt; How does the Database class work?
        </div>
        <div>
          The <code>Database</code> class wraps a SQLAlchemy engine and
          connection pool, exposing <code>query()</code> and{' '}
          <code>transaction()</code> for running raw SQL.
          <sup style={{ color: 'var(--color-signal)' }}>[1]</sup>
        </div>
        <div
          style={{
            marginTop: 'var(--space-3)',
            padding: 'var(--space-2)',
            background: 'var(--color-surface-raised)',
            borderRadius: 'var(--radius-sm)',
            fontSize: 12,
            color: 'var(--color-text-dim)',
          }}
        >
          records.py:258-347 &middot; Database
        </div>
      </div>
    </section>
  )
}
