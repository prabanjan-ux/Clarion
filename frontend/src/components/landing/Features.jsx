const FEATURES = [
  {
    title: 'Hybrid retrieval',
    desc: 'Dense vector search and keyword search, fused with Reciprocal Rank Fusion, so exact identifiers and paraphrased questions both find the right code.',
  },
  {
    title: 'Real AST parsing',
    desc: 'Tree-sitter builds an actual syntax tree per language -- functions and classes are extracted structurally, not with regex.',
  },
  {
    title: 'Cited answers',
    desc: 'Every claim traces back to a specific file and line range, expandable inline rather than buried in a generic source list.',
  },
  {
    title: 'Persistent history',
    desc: 'Conversations are saved per repository. Come back days later and continue exactly where you left off.',
  },
]

export default function Features() {
  return (
    <section id="features" style={{ padding: 'var(--space-12) var(--space-8)' }}>
      <h2 style={{ fontSize: 22, fontWeight: 500 }}>Features</h2>
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
          gap: 'var(--space-6)',
          marginTop: 'var(--space-6)',
        }}
      >
        {FEATURES.map((f) => (
          <div key={f.title}>
            <h3 style={{ fontSize: 16, fontWeight: 500, color: 'var(--color-signal)' }}>
              {f.title}
            </h3>
            <p style={{ color: 'var(--color-text-dim)', fontSize: 14 }}>{f.desc}</p>
          </div>
        ))}
      </div>
    </section>
  )
}
