/**
 * Encode every PNG/JPG in public/textures/src (and paper_normal.png) to KTX2 (Basis Universal).
 *   npm run textures
 * Drop real cover photos in public/textures/src as cover_blue.jpg / cover_green.jpg,
 * run this, then point config.coverPhotos at the .ktx2 files.
 */
import { readdir, readFile, writeFile } from 'node:fs/promises'
import { join, parse } from 'node:path'
import sharp from 'sharp'
import { encodeToKTX2 } from 'ktx2-encoder'

const dir = new URL('../public/textures/', import.meta.url).pathname
const imageDecoder = async (buf) => {
  const { data, info } = await sharp(buf).ensureAlpha().raw().toBuffer({ resolveWithObject: true })
  return { width: info.width, height: info.height, data: new Uint8Array(data) }
}

const jobs = [{ file: join(dir, 'paper_normal.png'), normal: true }]
try {
  for (const f of await readdir(join(dir, 'src')))
    if (/\.(png|jpe?g)$/i.test(f)) jobs.push({ file: join(dir, 'src', f), normal: false })
} catch {}

for (const { file, normal } of jobs) {
  const out = join(dir, parse(file).name + '.ktx2')
  const ktx = await encodeToKTX2(new Uint8Array(await readFile(file)), {
    isUASTC: true, // UASTC keeps photos and normals clean (no blocky ETC1S artefacts)
    isNormalMap: normal,
    generateMipmap: true,
    imageDecoder,
  })
  await writeFile(out, ktx)
  console.log('✓', out, (ktx.byteLength / 1024).toFixed(0) + ' KB')
}
