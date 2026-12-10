/**
 * "now you." — whatever the visitor types appears on the rendered page, in the same hand,
 * laid over the exact spot the page occupies in the film. It never leaves the browser.
 */
import { useEffect, useRef, useState } from 'react'
import { FILM, filmSide } from '../config'
import { onStory } from '../scroll/timeline'

export function WriteYourOwn() {
  const box = useRef<HTMLDivElement>(null)
  const note = useRef<HTMLDivElement>(null)
  const [text, setText] = useState('')

  useEffect(() => {
    // the film is a centred square: find where the page lands on this screen
    const place = () => {
      const n = note.current
      if (!n) return
      const s = filmSide()
      const ox = (innerWidth - s) / 2, oy = (innerHeight - s) / 2
      const [x0, y0, x1, y1] = FILM.pageRect
      const pw = (x1 - x0) * s, ph = (y1 - y0) * s
      n.style.left = `${ox + x0 * s + pw * 0.115}px`
      n.style.top = `${oy + y0 * s + ph * 0.53}px`
      n.style.width = `${pw * 0.8}px`
      n.style.height = `${ph * 0.42}px`
      n.style.fontSize = `${ph * 0.052}px`
    }
    place()
    addEventListener('resize', place)
    const off = onStory(({ own }) => {
      if (box.current) {
        box.current.style.opacity = String(own)
        box.current.style.transform = `translate(-50%, ${(1 - own) * 12}px)`
        box.current.toggleAttribute('inert', own < 0.6)
      }
      if (note.current) note.current.style.opacity = String(own)
    })
    return () => (off(), removeEventListener('resize', place))
  }, [])

  return (
    <>
      <div ref={note} className="own-note" aria-hidden style={{ opacity: 0 }}>
        {text}
      </div>
      <div ref={box} className="own" style={{ opacity: 0 }} inert>
        <label htmlFor="own">now you. write something for yourself.</label>
        <textarea id="own" rows={2} maxLength={120} placeholder="it shows up on the page" onChange={(e) => setText(e.target.value)} />
        <p>stays on your screen. nobody is collecting it.</p>
      </div>
    </>
  )
}
