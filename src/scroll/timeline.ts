/**
 * One master timeline, scrubbed by scroll. Scroll position → film frame (with holds),
 * plus the two DOM beats: `own` (the "now you" prompt) and `ui` (the offer).
 * Listeners subscribe through `onStory`; nothing here causes React re-renders.
 */
import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import Lenis from 'lenis'

gsap.registerPlugin(ScrollTrigger)

export const story = { frame: 1, own: 0, ui: 0, progress: 0 }
type Listener = (s: typeof story) => void
const listeners = new Set<Listener>()
export const onStory = (fn: Listener) => {
  listeners.add(fn)
  return () => void listeners.delete(fn)
}

export function initScroll(trigger: HTMLElement) {
  const lenis = new Lenis({ lerp: 0.085, smoothWheel: true })
  lenis.on('scroll', ScrollTrigger.update)
  const raf = (t: number) => lenis.raf(t * 1000)
  gsap.ticker.add(raf)
  gsap.ticker.lagSmoothing(0)

  const tl = gsap.timeline({
    defaults: { ease: 'none' },
    scrollTrigger: {
      trigger,
      start: 'top top',
      end: 'bottom bottom',
      scrub: true, // Lenis already smooths; scrub:true keeps the 3D locked to the scroll
      // fires after the scrubbed timeline has been set, so listeners see a consistent story
      onUpdate: (st) => {
        story.progress = st.progress
        listeners.forEach((l) => l(story))
      },
    },
  })

  // [scroll fraction where the beat ends, film frame reached]. Flat stretches are holds.
  const beats: [number, number][] = [
    [0.02, 1], // the phone loops by itself; nothing moves until you do
    [0.07, 40], // it gets worse: the lens pushes in
    [0.12, 80], // the choice: face down on the desk
    [0.24, 196], // silence. one buzz, unanswered
    [0.31, 272], // the khata was there all along
    [0.36, 326], // the cap comes off
    [0.41, 388], // the cover opens
    [0.46, 440], // the blank page; the pen hesitates
    [0.62, 600], // the pen writes
    [0.635, 620], // the pen lifts
    [0.71, 620], // hold: "now you"
    [0.87, 800], // days go by; morning to evening
    [0.905, 840], // the book closes
    [0.955, 900], // the set
  ]
  let at = 0
  for (const [end, frame] of beats) {
    tl.to(story, { frame, duration: end - at }, at)
    at = end
  }
  tl.to(story, { own: 1, duration: 0.018 }, 0.638)
    .to(story, { own: 0, duration: 0.012 }, 0.7)
    .to(story, { ui: 1, duration: 0.03 }, 0.96)
    .set({}, {}, 1)

  return () => {
    tl.scrollTrigger?.kill()
    tl.kill()
    gsap.ticker.remove(raf)
    lenis.destroy()
  }
}

// dev inspection: window.__story
if (import.meta.env.DEV) (window as unknown as { __story: typeof story }).__story = story
