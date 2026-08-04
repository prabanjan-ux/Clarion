import { useEffect, useRef, useState } from 'react'

const STAGES = [
  { title: 'Clone', desc: 'fetch the repo' },
  { title: 'Parse', desc: 'build an AST' },
  { title: 'Chunk', desc: 'functions & classes' },
  { title: 'Embed', desc: '384-dim vectors' },
  { title: 'Retrieve', desc: 'hybrid search' },
  { title: 'Cite', desc: 'file & line refs' },
]

export default function HowItWorks() {
  const ref = useRef(null)
  const [visible, setVisible] = useState(false)

  useEffect(() => {
    const observer = new IntersectionObserver(
      ([entry]) => entry.isIntersecting && setVisible(true),
      { threshold: 0.3 }
    )
    if (ref.current) observer.observe(ref.current)
    return () => observer.disconnect()
  }, [])

  return (
    <section id="how-it-works" ref={ref} style={{ padding: 'var(--space-12) var(--space-8)' }}>
      <h2 style={{ fontSize: 22, fontWeight: 500 }}>How it works</h2>

      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))',
          gap: 'var(--space-3)',
          marginTop: 'var(--space-6)',
        }}
        className="mono"
      >
        {STAGES.map((stage, i) => {
          const isLast = i === STAGES.length - 1
          return (
            <div
              key={stage.title}
              style={{
                padding: 'var(--space-3)',
                border: `1px solid ${isLast ? 'var(--color-signal)' : 'var(--color-border)'}`,
                borderRadius: 'var(--radius-sm)',
                opacity: visible ? 1 : 0,
                transform: visible ? 'translateY(0)' : 'translateY(8px)',
                transition: `opacity 0.4s ease ${i * 0.12}s, transform 0.4s ease ${i * 0.12}s`,
              }}
            >
              <div style={{ fontWeight: 500, color: isLast ? 'var(--color-signal)' : 'var(--color-text)' }}>
                {stage.title}
              </div>
              <div style={{ fontSize: 12, color: 'var(--color-text-dim)' }}>{stage.desc}</div>
            </div>
          )
        })}
      </div>
    </section>
  )
}
