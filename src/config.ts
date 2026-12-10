/** Everything you might want to tweak lives here. */

export type KhataColor = 'blue' | 'green'

export const COLORS: Record<KhataColor, { label: string; cover: string; page: string }> = {
  // sampled from the brand artwork
  blue: { label: 'blue', cover: '#051853', page: '#0a2068' },
  green: { label: 'green', cover: '#009460', page: '#04a06a' },
}

/** The room. Off-white plaster; everything else takes its cue from this. */
export const WORLD = { wall: '#ddd5c8', ink: '#14161c' }

/** Act 1: the phone, looping by itself (npm run phone:render && npm run phone:encode). */
export const PHONE = { video: '/phone/loop.mp4', small: '/phone/loop-720.mp4', poster: '/phone/poster.jpg' }

/**
 * Everything after: one pre-rendered take, scrubbed by scroll
 * (npm run film:render && npm run film:encode). `pageRect` = where the written page sits
 * in the square frame during the "now you" hold (from blender/out/story_meta.json).
 */
export const FILM = {
  video: '/film/film.mp4',
  small: '/film/film-720.mp4',
  poster: '/film/first.jpg',
  fps: 30,
  frames: 900,
  pageRect: [0.32174, 0.24574, 0.67875, 0.75426] as [number, number, number, number],
}

/**
 * The film is a square. On a portrait screen it fills the height; on a wide one it is held to
 * 1.35× the height (so the story is not cropped to a letterbox) and a blurred copy fills the sides.
 */
export const filmSide = () => Math.max(innerHeight, Math.min(innerWidth, innerHeight * 1.35))

/** Logo ink — warm off-white, never pure #fff. */
export const LOGO_INK = '#f0ebe5'

/** The pen that ships in the set. */
export const PEN = { name: 'Sakura Gelly Roll', detail: 'white gel pen', model: 'XPGB08#50' }

/** The hero offer. */
export const SET = {
  title: 'the set',
  contents: `blue khata · green khata · ${PEN.name}, white`,
  price: '৳990',
  buyUrl: '#', // TODO: checkout link
}

export const SPEC = 'A5 softcover · 120 colored pages'

export const TAGLINE = ['write your soul,', 'not just words.']

/**
 * Thoughts that surface while you scroll. `at` = [fade-in start, fade-out end]
 * as fractions of the whole scroll. Keep them out of the writing window (0.46–0.71).
 */
export const THOUGHTS: { at: [number, number]; text: string }[] = [
  { at: [0.0, 0.018], text: 'the feed never ends.\nit was built not to.' },
  { at: [0.025, 0.065], text: 'every scroll is a thought\nsomeone else had for you.' },
  { at: [0.075, 0.115], text: 'you were never bored.\nyou were being harvested.' },
  { at: [0.122, 0.15], text: 'put it down.\nface down.' },
  { at: [0.156, 0.19], text: 'it will buzz.\nlet it.' },
  { at: [0.197, 0.24], text: 'nothing happened.\nyou’re still here.' },
  { at: [0.25, 0.305], text: 'paper. thread. ink.\nnothing that needs charging.' },
  { at: [0.315, 0.355], text: 'no algorithm decides\nwhat comes next.' },
  { at: [0.368, 0.405], text: 'a page doesn’t refresh.\nit waits.' },
  { at: [0.415, 0.455], text: 'the blank page is the hard part.\nstart anyway.' },
  { at: [0.72, 0.78], text: 'slower than typing.\nthat’s the point.' },
  { at: [0.79, 0.86], text: 'days pile up quietly.\nthese ones you keep.' },
  { at: [0.875, 0.945], text: 'no one is tracking this.\nit’s yours.' },
]
