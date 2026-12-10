/**
 * Blender frames (blender/out/story) → public/film/film.mp4 (+ film-720.mp4, meta.json).   npm run film:encode
 * Every frame is a keyframe (-g 1) so the browser can seek to any of them instantly while scrolling.
 * Works on a partial render: a missing frame borrows its nearest rendered neighbour.
 */
import { execFileSync } from 'node:child_process'
import { existsSync, mkdirSync, readFileSync, rmSync, statSync, symlinkSync, writeFileSync } from 'node:fs'

const root = new URL('..', import.meta.url).pathname
const src = root + 'blender/out/' + (process.argv[2] || 'story') + '/', out = root + 'public/film/', tmp = root + 'blender/out/film_seq/'
const meta = JSON.parse(readFileSync(root + 'blender/out/story_meta.json', 'utf8'))
const N = meta.frames
const name = (i) => `f_${String(i).padStart(4, '0')}.png`
const have = Array.from({ length: N }, (_, i) => existsSync(src + name(i + 1)))
const done = have.filter(Boolean).length
if (!done) throw new Error('no frames rendered yet')
rmSync(tmp, { recursive: true, force: true })
mkdirSync(tmp, { recursive: true }); mkdirSync(out, { recursive: true })
for (let i = 0; i < N; i++) {
  let j = i
  for (let d = 0; d < N && !have[j]; d++) j = have[i - d] ? i - d : have[i + d] ? i + d : j
  symlinkSync(src + name(j + 1), tmp + name(i + 1))
}
const enc = (file, size, crf) =>
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', '30', '-i', tmp + 'f_%04d.png', '-vf', `scale=${size}:${size}:flags=lanczos`,
    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-g', '1', '-crf', String(crf), '-preset', 'slow', '-movflags', '+faststart', '-an', out + file], { stdio: 'inherit' })
enc('film.mp4', 1080, 23)
enc('film-720.mp4', 720, 24)
execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', src + name(have.indexOf(true) + 1), '-q:v', '3', out + 'first.jpg'])
writeFileSync(out + 'meta.json', JSON.stringify({ ...meta, rendered: done, fps: 30 }))
rmSync(tmp, { recursive: true, force: true })
const mb = (f) => (statSync(out + f).size / 1e6).toFixed(1)
console.log(`✓ ${done}/${N} frames → film.mp4 ${mb('film.mp4')} MB, film-720.mp4 ${mb('film-720.mp4')} MB`)
