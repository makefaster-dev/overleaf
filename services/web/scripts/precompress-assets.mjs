// Generate .gz and .br siblings for compressible static assets in public/,
// so they can be served without runtime compression cost. Run after the
// production webpack build.
import fs from 'node:fs'
import path from 'node:path'
import zlib from 'node:zlib'
import { fileURLToPath } from 'node:url'

const PUBLIC_DIR = fileURLToPath(new URL('../public', import.meta.url))
const COMPRESSIBLE = /\.(js|mjs|css|svg|json|txt|xml|html|ico|map)$/
const MIN_SIZE = 1024

function* walk(dir) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name)
    if (entry.isDirectory()) yield* walk(full)
    else yield full
  }
}

let count = 0
let savedBytes = 0
for (const file of walk(PUBLIC_DIR)) {
  if (!COMPRESSIBLE.test(file)) continue
  const source = fs.readFileSync(file)
  if (source.length < MIN_SIZE) continue
  const brotli = zlib.brotliCompressSync(source, {
    params: {
      [zlib.constants.BROTLI_PARAM_QUALITY]: 11,
      [zlib.constants.BROTLI_PARAM_SIZE_HINT]: source.length,
    },
  })
  const gzip = zlib.gzipSync(source, { level: 9 })
  // Only keep siblings that actually save space.
  if (brotli.length < source.length) fs.writeFileSync(`${file}.br`, brotli)
  if (gzip.length < source.length) fs.writeFileSync(`${file}.gz`, gzip)
  count++
  savedBytes += source.length - Math.min(brotli.length, gzip.length, source.length)
}
console.log(
  `precompress-assets: compressed ${count} files, saved ${(savedBytes / 1024 / 1024).toFixed(1)} MiB (best-encoding)`
)
