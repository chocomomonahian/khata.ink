/**
 * Blender frames (blender/out/phone_loop) → public/phone/loop.mp4 + poster.jpg.   npm run phone:encode
 * The 2 s loop is written 4× into the file so the browser's loop seam comes up 4× less often.
 */
import { execFileSync } from 'node:child_process'
import { mkdirSync, statSync } from 'node:fs'

const src = new URL('../blender/out/phone_loop/', import.meta.url).pathname
const out = new URL('../public/phone/', import.meta.url).pathname
mkdirSync(out, { recursive: true })
const ff = (...a) => execFileSync('ffmpeg', ['-y', '-loglevel', 'error', ...a], { stdio: 'inherit' })
ff('-stream_loop', '3', '-framerate', '24', '-i', src + 'f_%04d.png', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
   '-crf', '21', '-preset', 'slow', '-movflags', '+faststart', '-an', out + 'loop.mp4')
ff('-stream_loop', '3', '-framerate', '24', '-i', src + 'f_%04d.png', '-vf', 'scale=720:720:flags=lanczos', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
   '-crf', '23', '-preset', 'slow', '-movflags', '+faststart', '-an', out + 'loop-720.mp4')
ff('-i', src + 'f_0001.png', '-q:v', '4', out + 'poster.jpg')
console.log(`✓ loop.mp4 ${(statSync(out + 'loop.mp4').size / 1e6).toFixed(1)} MB`)
