/**
 * The film: one photoreal take rendered in Blender, scrubbed by scroll. Every frame of the
 * video is a keyframe, so seeking is instant. The looping phone video sits on top of it and
 * dissolves the moment the film starts moving (their first frames are the same picture).
 */
import { useEffect, useRef } from 'react'
import { FILM, PHONE } from '../config'
import { onStory, story } from '../scroll/timeline'

// The 720 files go to small screens, low-memory/low-core devices and slow or data-saving connections.
const small = (() => {
  if (typeof window === 'undefined') return false
  const n = navigator as Navigator & { deviceMemory?: number; connection?: { saveData?: boolean; effectiveType?: string } }
  return Math.max(innerWidth, innerHeight) * Math.min(devicePixelRatio, 2) < 1300
    || (n.deviceMemory ?? 8) <= 3
    || (n.hardwareConcurrency ?? 8) <= 3
    || !!n.connection?.saveData
    || /(^|-)2g|3g/.test(n.connection?.effectiveType ?? '')
})()
const loopSmall = small

export function Film() {
  const film = useRef<HTMLVideoElement>(null)
  const loop = useRef<HTMLVideoElement>(null)
  const glow = useRef<HTMLCanvasElement>(null)

  useEffect(() => {
    const v = film.current!, l = loop.current!
    let want = 0, busy = false
    const seek = () => {
      if (busy || !v.duration) return
      const t = (want + 0.5) / FILM.fps
      if (Math.abs(v.currentTime - t) < 0.001) return
      busy = true
      v.currentTime = t
    }
    // wide screens: the sides are filled with a soft, blurred copy of the current frame
    const ctx = glow.current!.getContext('2d')
    const paint = () => { try { ctx?.drawImage(v, 0, 0, 48, 48) } catch { /* not decodable yet */ } }
    const seeked = () => (paint(), (busy = false), seek()) // catch up to wherever the scroll went meanwhile
    v.addEventListener('seeked', seeked)
    v.addEventListener('loadeddata', () => (paint(), seek()))
    // The opening loop gets the bandwidth first; the film starts downloading once the loop can
    // play, on the first scroll, or after 2.5 s — whichever comes first. It is fetched whole into
    // memory so every later seek is instant (browsers stop pre-buffering a paused video halfway).
    // If the reader starts scrubbing before the download is done, it streams instead.
    const url = small ? FILM.small : FILM.video
    const abort = new AbortController()
    let started = false, attached = false, blobUrl = ''
    const attach = (src: string) => {
      if (attached) return
      attached = true
      v.src = src
      v.load()
      // Safari only paints seeks on a video that has been played once
      v.play().then(() => v.pause()).catch(() => {})
    }
    const start = () => {
      if (started) return
      started = true
      fetch(url, { signal: abort.signal })
        .then((r) => (r.ok ? r.blob() : Promise.reject(r.status)))
        .then((b) => { if (!attached) attach((blobUrl = URL.createObjectURL(b))) })
        .catch(() => { if (!abort.signal.aborted) attach(url) })
    }
    l.addEventListener('canplaythrough', start, { once: true })
    addEventListener('scroll', start, { once: true, passive: true })
    const timer = setTimeout(start, 2500)
    l.play().catch(() => {})

    const off = onStory(() => {
      want = Math.round(story.frame) - 1
      if (!attached && story.frame > 1.5) { start(); abort.abort(); attach(url) }
      seek()
      // the loop hands over to the film across its first few frames
      const o = Math.max(0, 1 - (story.frame - 1) / 5)
      l.style.opacity = String(o)
      if (o === 0 && !l.paused) l.pause()
      else if (o > 0 && l.paused) l.play().catch(() => {})
    })
    return () => {
      off(); clearTimeout(timer); abort.abort(); removeEventListener('scroll', start)
      v.removeEventListener('seeked', seeked)
      if (blobUrl) URL.revokeObjectURL(blobUrl)
    }
  }, [])

  return (
    <>
      <canvas ref={glow} className="film-glow" width={48} height={48} aria-hidden />
      <video ref={film} className="film" poster={FILM.poster} muted playsInline preload="auto" aria-hidden />
      <video ref={loop} className="film loop" src={loopSmall ? PHONE.small : PHONE.video} poster={PHONE.poster} autoPlay muted loop playsInline preload="auto" aria-hidden />
    </>
  )
}
