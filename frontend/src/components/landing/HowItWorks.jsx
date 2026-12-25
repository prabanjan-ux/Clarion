import { useEffect, useRef, useState } from 'react'
import { ArrowRight, Braces, Database, GitBranch, Search, Sparkles } from 'lucide-react'

const STAGES = [
  { icon: GitBranch, title: 'Clone', desc: 'Fetch the repository' },
  { icon: Braces, title: 'Parse', desc: 'Extract code structure' },
  { icon: Database, title: 'Index', desc: 'Make code searchable' },
  { icon: Search, title: 'Retrieve', desc: 'Find relevant code' },
  { icon: Sparkles, title: 'Answer', desc: 'Cite source lines' },
]

export default function HowItWorks() {
  const ref = useRef(null)
  const [visible, setVisible] = useState(false)

  useEffect(() => {
    const observer = new IntersectionObserver(
      ([entry]) => entry.isIntersecting && setVisible(true),
      { threshold: 0.2 }
    )
    if (ref.current) observer.observe(ref.current)
    return () => observer.disconnect()
  }, [])

  return (
    <section id="how-it-works" ref={ref} className={`section-shell process-section ${visible ? 'is-visible' : ''}`}>
      <div className="process-heading">
        <h2>How it works</h2>
      </div>
      <div className="process-track">
        {STAGES.map(({ icon: Icon, title, desc }) => (
          <div className="process-step" key={title}>
            <div className="process-icon"><Icon size={19} /></div>
            <h3>{title}</h3>
            <p>{desc}</p>
            {title !== 'Answer' && <ArrowRight className="process-arrow" size={16} aria-hidden="true" />}
          </div>
        ))}
      </div>
    </section>
  )
}
