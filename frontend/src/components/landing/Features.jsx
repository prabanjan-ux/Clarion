import { Braces, Clock3, GitFork, ScanSearch } from 'lucide-react'

const FEATURES = [
  {
    icon: Braces,
    title: 'Code structure',
    desc: 'Tree-sitter extracts functions, classes, and methods.',
  },
  {
    icon: ScanSearch,
    title: 'Hybrid search',
    desc: 'Semantic and keyword search find relevant code.',
  },
  {
    icon: GitFork,
    title: 'Cited answers',
    desc: 'Inspect the files and line ranges behind an answer.',
  },
  {
    icon: Clock3,
    title: 'Saved conversations',
    desc: 'Return to earlier questions for each repository.',
  },
]

export default function Features() {
  return (
    <section id="features" className="section-shell feature-section">
      <div className="section-heading">
        <h2>Features</h2>
      </div>
      <div className="feature-grid">
        {FEATURES.map(({ icon: Icon, title, desc }) => (
          <article className="feature-card glass" key={title}>
            <div className="feature-card-top"><Icon size={20} strokeWidth={1.7} /></div>
            <h3>{title}</h3>
            <p>{desc}</p>
          </article>
        ))}
      </div>
    </section>
  )
}
