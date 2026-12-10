import { useEffect, useRef } from 'react'
import { initScroll, onStory } from './scroll/timeline'
import { BuySection } from './ui/BuySection'
import { Thoughts } from './ui/Thoughts'
import { Film } from './ui/Film'
import { WriteYourOwn } from './ui/WriteYourOwn'

export default function App() {
  const track = useRef<HTMLDivElement>(null)
  const hint = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const stop = initScroll(track.current!)
    const off = onStory(({ progress }) => {
      if (hint.current) hint.current.style.opacity = String(Math.max(0, 1 - progress * 25))
    })
    return () => (off(), stop())
  }, [])

  return (
    <>
      <Film />
      <header className="mark" aria-label="khata">
        <span className="u">kha</span>ta
      </header>
      <div ref={hint} className="hint" />
      <Thoughts />
      <WriteYourOwn />
      <BuySection />
      {/* the scroll track: its height is the length of the story */}
      <div ref={track} className="track" aria-hidden />
    </>
  )
}
