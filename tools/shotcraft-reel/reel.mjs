// Shotcraft reel: one clip per shotcraft style (150, original video-shotcraft demos
// in shotcraft/remotion/), rendered on GitHub Actions and joined like the style reel.
// See docs/shotcraft-reel.md.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { selectStyles, shardStyles, join } from '../style-reel/reel.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
export const REGISTRY = path.join(ROOT, 'shotcraft/remotion/styles.json');

// Every shotcraft style in shotcraft/library.json order, numbered from 1.
export function allShotcraft() {
  return JSON.parse(fs.readFileSync(REGISTRY, 'utf8')).styles.map((s) => ({ id: s.id, n: s.n, frames: s.frames }));
}

// "<id> <percent>" lines written by render-shard.sh -> markdown table rows, worst first.
export function similarityNotes(lines) {
  const rows = lines
    .map((l) => l.trim().split(/\s+/))
    .filter((p) => p.length === 2 && Number.isFinite(Number(p[1])))
    .map(([id, v]) => ({ id, v: Number(v) }));
  if (!rows.length) return [];
  const mean = rows.reduce((a, r) => a + r.v, 0) / rows.length;
  rows.sort((a, b) => a.v - b.v);
  return [
    '## Giống bản gốc bao nhiêu',
    '',
    `So từng khung với video mẫu của video-shotcraft (SSIM, 640x360): trung bình **${mean.toFixed(1)}%** trên ${rows.length} style.`,
    'Dưới 90% thường là do khác font hoặc khác máy dựng; số thấp hẳn thì nên mở clip ra xem.',
    '',
    '| Style | Giống |',
    '|---|---|',
    ...rows.map((r) => `| ${r.id} | ${r.v.toFixed(1)}% |`),
  ];
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [cmd, ...args] = process.argv.slice(2);
  const opt = (name, dflt) => {
    const i = args.indexOf(`--${name}`);
    return i >= 0 ? args[i + 1] : dflt;
  };
  const read = (f) => (f && fs.existsSync(f) ? fs.readFileSync(f, 'utf8').split('\n').map((l) => l.trim()).filter(Boolean) : []);
  try {
    const all = allShotcraft();
    if (cmd === 'matrix') {
      const shards = shardStyles(selectStyles(opt('styles', 'all'), all), Number(opt('shards', 10)));
      console.log(JSON.stringify({ shard: shards.map((_, i) => i) }));
    } else if (cmd === 'shard') {
      const shards = shardStyles(selectStyles(opt('styles', 'all'), all), Number(opt('shards', 10)));
      for (const s of shards[Number(opt('index', 0))] || []) console.log(`${String(s.n).padStart(3, '0')} ${s.id}`);
    } else if (cmd === 'join') {
      const r = join(args[0], args[1], {
        maxMb: Number(opt('max-mb', 95)),
        failed: read(opt('failed', '')),
        styles: all,
        name: 'shotcraft-reel',
        title: 'Shotcraft reel',
        notes: similarityNotes(read(opt('similarity', ''))),
      });
      console.log(`joined ${r.clips} clips into ${r.parts} file(s)`);
    } else {
      throw new Error('usage: reel.mjs matrix|shard|join ...');
    }
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
