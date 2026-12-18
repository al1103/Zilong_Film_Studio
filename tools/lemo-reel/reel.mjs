// Lemo reel: an 8 s window of every Lemo-Opuscar style rendered from the original demo
// code (shotcraft/lemo-opuscar/original, MIT), scored against the upstream demo film,
// joined like the style reel. See docs/lemo-reel.md.
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { selectStyles, shardStyles, join } from '../style-reel/reel.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
export const REGISTRY = path.join(ROOT, 'shotcraft/lemo-opuscar/original/styles.json');

// Demos without a page: a Python renderer of their own (see render-shard.sh).
export const PYTHON_DEMOS = new Set(['firefly-pointillism', 'oscilloscope-math']);

export function registry() {
  return JSON.parse(fs.readFileSync(REGISTRY, 'utf8'));
}

// Every imported style in gallery order (the upstream number), with its window.
// Styles whose pictures come from an image model (upstream: Codex CLI, a paid tool) and are not in
// git: the original code cannot draw them here, so they are skipped and listed, not counted as failed.
export const PAID_NEEDS = { 'image-generation': 'ảnh do Codex CLI (công cụ trả phí) vẽ, upstream không đưa ảnh vào git' };

// Films drawn by Python although their demo has a page (city-symphony's index.html only feeds the
// reading-time check; tools/render.py composites the picture).
export const PYTHON_FILMS = new Set(['city-symphony']);

export function kindOf(s) {
  if ((s.needs || []).some((n) => PAID_NEEDS[n])) return 'skip';
  return s.demo && !PYTHON_FILMS.has(s.id) ? 'page' : 'python';
}

export function allLemo(reg = registry()) {
  return reg.styles.map((s) => ({ id: s.id, n: s.n, window: s.window, kind: kindOf(s), needs: s.needs }));
}

// Lines for the "left out" part of styles.md: not imported, or imported but not rendered.
export function leftOut(reg = registry()) {
  return [
    ...reg.excluded.map((s) => `- ${s.id} (không nhập): ${s.why}`),
    ...reg.styles.filter((s) => kindOf(s) === 'skip')
      .map((s) => `- ${s.id} (không dựng code gốc): ${(s.needs || []).map((n) => PAID_NEEDS[n]).filter(Boolean).join('; ')}`),
  ];
}

const num = (v) => (v === '-' || v === undefined ? null : Number(v));

// "<id> <aligned> <best-original> <best-current>" lines (a "-" where not measured).
export function parseScores(lines) {
  return lines
    .map((l) => l.trim().split(/\s+/))
    .filter((p) => p.length >= 2 && /^[a-z0-9-]+$/.test(p[0]))
    .map(([id, a, b, c]) => ({ id, aligned: num(a), original: num(b), current: num(c) }))
    .filter((r) => [r.aligned, r.original, r.current].some((v) => Number.isFinite(v)));
}

export function summary(rows, key) {
  const v = rows.map((r) => r[key]).filter(Number.isFinite);
  if (!v.length) return null;
  return {
    n: v.length,
    mean: v.reduce((a, x) => a + x, 0) / v.length,
    under90: v.filter((x) => x < 90).length,
    lowest: rows.filter((r) => Number.isFinite(r[key])).sort((a, b) => a[key] - b[key]).slice(0, 5).map((r) => `${r.id} ${r[key].toFixed(1)}%`),
  };
}

const pct = (v) => (Number.isFinite(v) ? `${v.toFixed(1)}%` : '–');

export function similarityNotes(lines) {
  const rows = parseScores(lines);
  if (!rows.length) return [];
  const line = (label, s) => (s ? `- **${label}:** trung bình **${s.mean.toFixed(1)}%** trên ${s.n} style, ${s.under90} style dưới 90%. Thấp nhất: ${s.lowest.join(', ')}.` : `- **${label}:** chưa đo.`);
  rows.sort((a, b) => (a.aligned ?? a.original ?? 0) - (b.aligned ?? b.original ?? 0));
  return [
    '## Giống phim demo gốc bao nhiêu',
    '',
    line('Code gốc, cùng giây với phim (SSIM 640x360)', summary(rows, 'aligned')),
    line('Code gốc, khung giống nhất (SSIM 192x108)', summary(rows, 'original')),
    line('Bản preset hiện tại của repo, khung giống nhất', summary(rows, 'current')),
    '',
    '"Cùng giây" so từng khung của đoạn 8 giây với đúng đoạn đó trong phim gốc. "Khung giống nhất" lấy mỗi khung của',
    'đoạn dựng, tìm khung giống nhất trong cả phim gốc (2 khung/giây), rồi lấy trung bình; dùng cho bản preset vì nó dựng',
    'cảnh khác hẳn, không cùng dòng thời gian.',
    '',
    '| Style | Code gốc, cùng giây | Code gốc, khung giống nhất | Preset hiện tại |',
    '|---|---|---|---|',
    ...rows.map((r) => `| ${r.id} | ${pct(r.aligned)} | ${pct(r.original)} | ${pct(r.current)} |`),
  ];
}

// Tiles "compare-<id>.jpg" (film | original | current, written by render-shard.sh)
// into sheets of `per` rows, in gallery order.
export function compareSheets(dir, outDir, styles, per = 20) {
  const order = new Map(styles.map((s) => [s.id, s.n]));
  const tiles = fs.readdirSync(dir).filter((f) => /^compare-[a-z0-9-]+\.jpg$/.test(f))
    .map((f) => ({ f, n: order.get(f.slice(8, -4)) ?? 999 })).sort((a, b) => a.n - b.n);
  const out = [];
  for (let i = 0; i < tiles.length; i += per) {
    const group = tiles.slice(i, i + per);
    const tmp = fs.mkdtempSync(path.join(outDir, '.sheet-'));
    group.forEach((t, k) => fs.copyFileSync(path.join(dir, t.f), path.join(tmp, `${String(k).padStart(3, '0')}.jpg`)));
    const name = path.join(outDir, `compare-${String(out.length + 1).padStart(2, '0')}.jpg`);
    const r = spawnSync('ffmpeg', ['-nostdin', '-y', '-loglevel', 'error', '-framerate', '1', '-i', path.join(tmp, '%03d.jpg'),
      '-vf', `tile=1x${group.length}:padding=2:color=black`, '-frames:v', '1', '-q:v', '4', name]);
    fs.rmSync(tmp, { recursive: true, force: true });
    if (r.status === 0) out.push(name);
  }
  return out;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [cmd, ...args] = process.argv.slice(2);
  const opt = (name, dflt) => {
    const i = args.indexOf(`--${name}`);
    return i >= 0 ? args[i + 1] : dflt;
  };
  const read = (f) => (f && fs.existsSync(f) ? fs.readFileSync(f, 'utf8').split('\n').map((l) => l.trim()).filter(Boolean) : []);
  try {
    const reg = registry();
    const all = allLemo(reg);
    const pick = () => shardStyles(selectStyles(opt('styles', 'all'), all), Number(opt('shards', 10)));
    if (cmd === 'matrix') {
      console.log(JSON.stringify({ shard: pick().map((_, i) => i) }));
    } else if (cmd === 'shard') {
      // "NNN id t0 t1 kind" lines for one shard.
      for (const s of pick()[Number(opt('index', 0))] || []) {
        console.log(`${String(s.n).padStart(3, '0')} ${s.id} ${s.window[0]} ${s.window[1]} ${s.kind}`);
      }
    } else if (cmd === 'join') {
      const failed = read(opt('failed', ''));
      const notes = similarityNotes(read(opt('similarity', '')));
      const excluded = leftOut(reg);
      const r = join(args[0], args[1], {
        maxMb: Number(opt('max-mb', 95)),
        failed,
        styles: all,
        name: 'lemo-reel',
        title: 'Lemo reel (code gốc Lemo-Opuscar)',
        notes: [...notes, ...(excluded.length ? ['', '## Không nhập hoặc không dựng', '', ...excluded] : [])],
      });
      const sheets = compareSheets(args[0], args[1], all);
      console.log(`joined ${r.clips} clips into ${r.parts} file(s); ${sheets.length} compare sheet(s)`);
    } else if (cmd === 'scores') {
      // One-line summary per measure, for the run summary and the log.
      const rows = parseScores(read(args[0]));
      for (const k of ['aligned', 'original', 'current']) {
        const s = summary(rows, k);
        console.log(s ? `${k}: mean ${s.mean.toFixed(1)}% over ${s.n}, ${s.under90} under 90%, lowest ${s.lowest.join(', ')}` : `${k}: none`);
      }
    } else {
      throw new Error('usage: reel.mjs matrix|shard|join|scores ...');
    }
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
