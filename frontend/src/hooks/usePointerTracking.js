import { useEffect, useRef, useState } from 'react'

/**
 * Tracks pointer position relative to a target element's center,
 * clamped to a small radius -- used by BotMascot's eyes so pupils
 * shift toward the cursor without ever leaving their socket.
 */
export function usePointerTracking(maxOffset = 4) {
  const targetRef = useRef(null)
  const [offset, setOffset] = useState({ x: 0, y: 0 })

  useEffect(() => {
    function handlePointerMove(e) {
      const el = targetRef.current
      if (!el) return

      const rect = el.getBoundingClientRect()
      const centerX = rect.left + rect.width / 2
      const centerY = rect.top + rect.height / 2

      const dx = e.clientX - centerX
      const dy = e.clientY - centerY
      const distance = Math.sqrt(dx * dx + dy * dy) || 1
      const clamped = Math.min(distance, 60)

      setOffset({
        x: (dx / distance) * (clamped / 60) * maxOffset,
        y: (dy / distance) * (clamped / 60) * maxOffset,
      })
    }

    window.addEventListener('pointermove', handlePointerMove)
    return () => window.removeEventListener('pointermove', handlePointerMove)
  }, [maxOffset])

  return { targetRef, offset }
}
