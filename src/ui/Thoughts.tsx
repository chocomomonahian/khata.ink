/** Quiet lines that surface and dissolve with the scroll. One visible at a time. */
import { useEffect, useRef } from 'react'
import { THOUGHTS } from '../config'
import { onStory } from '../scroll/timeline'

const FADE = 0.018 // fraction of the scroll spent fading in / out

export function Thoughts() {
  const refs = useRef<(HTMLParagraphElement | null)[]>([])

  useEffect(
    () =>
      onStory(({ progress: p }) => {
        THOUGHTS.forEach(({ at: [a, b] }, i) => {
          const el = refs.current[i]
          if (!el) return
          const o = Math.min(1, Math.max(0, Math.min((p - a) / FADE, (b - p) / FADE)))
          // first line is visible at the very top of the page
          const v = i === 0 && p <= a ? 1 : o
          el.style.opacity = String(v)
          el.style.transform = `translate(-50%, ${(1 - v) * 8}px)`
          el.style.filter = `blur(${(1 - v) * 4}px)`
        })
      }),
    [],
  )

  return (
    <div className="thoughts" aria-live="off">
      {THOUGHTS.map((t, i) => (
        <p key={i} ref={(el) => void (refs.current[i] = el)} className="thought" style={{ opacity: i === 0 ? 1 : 0 }}>
          {t.text}
        </p>
      ))}
    </div>
  )
}
