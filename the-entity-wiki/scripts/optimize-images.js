// Image handling for the built app (used by build-web.js).
//
// web/ keeps the site's files byte for byte, because parity-check.js compares
// their hashes. Only the copy in dist/ is made smaller:
// - PNG, JPEG and lossless WebP images are re-encoded as lossy WebP. They KEEP
//   their file name, so no path in the data changes. Browsers and Android WebView detect the
//   format from the bytes, not the name (web/ already has WebP in .png files).
// - Images whose file name appears in no shipped .js/.html file are left out.
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const sharp = require('sharp');

const WEBP_OPTIONS = { quality: 90, effort: 4, smartSubsample: true };
const MAX_SIDE = 1920;
const CONCURRENCY = 8;
const IMAGE_EXT = /\.(png|jpe?g|webp|gif|svg)$/i;
const CACHE_KEY = JSON.stringify([WEBP_OPTIONS, MAX_SIDE, sharp.versions]);

// Returns a predicate: is this image named anywhere in the shipped code or data?
// Matches on file name only and ignores case, so it errs towards keeping files.
function createReferenceCheck(webRoot) {
  const text = fs.readdirSync(webRoot)
    .filter((name) => /\.(js|html)$/.test(name))
    .map((name) => fs.readFileSync(path.join(webRoot, name), 'utf8'))
    .join('\n').normalize('NFC').toLowerCase();
  return (file) => text.includes(path.basename(file).normalize('NFC').toLowerCase());
}

// True for PNG, JPEG and still lossless WebP. Lossy WebP is excluded, because
// encoding it a second time would lose detail for little gain.
function isWorthEncoding(buf) {
  if (buf.subarray(0, 8).equals(Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]))) return true;
  if (buf[0] === 0xff && buf[1] === 0xd8 && buf[2] === 0xff) return true;
  if (buf.toString('latin1', 0, 4) !== 'RIFF' || buf.toString('latin1', 8, 12) !== 'WEBP') return false;
  for (let i = 12; i + 8 <= buf.length;) {
    const chunk = buf.toString('latin1', i, i + 4);
    if (chunk === 'VP8L') return true;
    if (chunk === 'VP8 ' || chunk === 'ANIM') return false;
    const size = buf.readUInt32LE(i + 4);
    i += 8 + size + (size & 1);
  }
  return false;
}

async function toSmallest(source, cacheDir) {
  const key = crypto.createHash('sha256').update(CACHE_KEY).update(source).digest('hex');
  const cached = path.join(cacheDir, `${key}.webp`);
  let webp;
  if (fs.existsSync(cached)) {
    webp = fs.readFileSync(cached);
  } else {
    webp = await sharp(source)
      .rotate()
      .resize({ width: MAX_SIDE, height: MAX_SIDE, fit: 'inside', withoutEnlargement: true })
      .webp(WEBP_OPTIONS)
      .toBuffer();
    fs.writeFileSync(`${cached}.tmp`, webp);
    fs.renameSync(`${cached}.tmp`, cached);
  }
  return webp.length < source.length ? webp : source;
}

// Re-encodes the images under dir in place. Files that are not images despite
// their name are left as they are.
async function optimizeImages(dir, cacheDir) {
  fs.mkdirSync(cacheDir, { recursive: true });
  const files = fs.readdirSync(dir, { recursive: true, withFileTypes: true })
    .filter((entry) => entry.isFile() && /\.(png|jpe?g|webp)$/i.test(entry.name))
    .map((entry) => path.join(entry.parentPath, entry.name));
  const stats = { converted: 0, before: 0, after: 0 };
  let next = 0;
  await Promise.all(Array.from({ length: CONCURRENCY }, async () => {
    while (next < files.length) {
      const file = files[next++];
      const source = fs.readFileSync(file);
      if (!isWorthEncoding(source)) continue;
      const output = await toSmallest(source, cacheDir);
      if (output !== source) fs.writeFileSync(file, output);
      stats.converted += output !== source ? 1 : 0;
      stats.before += source.length;
      stats.after += output.length;
    }
  }));
  return stats;
}

module.exports = { IMAGE_EXT, createReferenceCheck, optimizeImages };
