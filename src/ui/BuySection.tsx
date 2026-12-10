/** Final state: the set is the only offer. */
import { useEffect, useRef } from 'react'
import { SET, SPEC } from '../config'
import { onStory } from '../scroll/timeline'

export function BuySection() {
  const el = useRef<HTMLDivElement>(null)
  useEffect(
    () =>
      onStory(({ ui }) => {
        const n = el.current
        if (!n) return
        n.style.opacity = String(ui)
        n.style.transform = `translate(-50%, ${(1 - ui) * 14}px)`
        n.style.pointerEvents = ui > 0.6 ? 'auto' : 'none'
        n.toggleAttribute('inert', ui < 0.6)
      }),
    [],
  )

  return (
    <div ref={el} className="buy" style={{ opacity: 0 }} inert>
      <p className="set-title">{SET.title}</p>
      <p className="spec">{SET.contents}</p>
      <p className="spec">{SPEC}</p>
      <div className="row">
        <span className="price">{SET.price}</span>
        <a className="cta" href={SET.buyUrl}>
          Buy Now
        </a>
      </div>
    </div>
  )
}
