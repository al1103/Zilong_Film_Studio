// Style reel: one short clip per Lemo style, rendered on GitHub Actions and joined
// into parts under the 100 MB limit. Pure helpers here; the shell and the workflow
// call the CLI at the bottom. See docs/style-reel.md.
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { STYLE_PRESETS } from '../../src/stylePresets.js';

const ID = /^[a-z0-9-]+$/;

// Every style in a fixed order, each with its place in the reel (1-based).
export function allStyles() {
  return Object.keys(STYLE_PRESETS).map((id, i) => ({ id, n: i + 1 }));
}

// "all" or a comma/space list of ids. Unknown ids throw so a typo fails fast.
export function selectStyles(spec = 'all', styles = allStyles()) {
  const want = String(spec || 'all').trim();
  if (want === '' || want === 'all') return styles;
  const ids = want.split(/[\s,]+/).filter(Boolean);
  const byId = new Map(styles.map((s) => [s.id, s]));
  const bad = ids.filter((id) => !ID.test(id) || !byId.has(id));
  if (bad.length) throw new Error(`unknown style: ${bad.join(', ')}`);
  return [...new Set(ids)].map((id) => byId.get(id)).sort((a, b) => a.n - b.n);
}

// Round-robin so every shard gets a similar mix of 3D-heavy and light styles.
export function shardStyles(styles, shards) {
  const k = Math.max(1, Math.min(Math.floor(shards) || 1, styles.length || 1));
  const out = Array.from({ length: k }, () => []);
  styles.forEach((s, i) => out[i % k].push(s));
  return out;
}

export const clipName = (s) => `${String(s.n).padStart(3, '0')}-${s.id}.mp4`;

// Greedy parts in reel order, each under maxBytes (a lone clip larger than that
// still gets its own part).
export function groupParts(clips, maxBytes) {
  const parts = [];
  let cur = [];
  let size = 0;
  for (const c of clips) {
    if (cur.length && size + c.bytes > maxBytes) {
      parts.push(cur);
      cur = [];
      size = 0;
    }
    cur.push(c);
    size += c.bytes;
  }
  if (cur.length) parts.push(cur);
  return parts;
}

const stamp = (sec) => {
  const ms = Math.round(sec * 1000);
  const h = Math.floor(ms / 3600000);
  const m = Math.floor(ms / 60000) % 60;
  const s = Math.floor(ms / 1000) % 60;
  const p = (v, n = 2) => String(v).padStart(n, '0');
  return `${p(h)}:${p(m)}:${p(s)},${p(ms % 1000, 3)}`;
};

// One subtitle per clip: its number and style id, so the .srt doubles as a chapter list.
export function partSrt(part) {
  let t = 0;
  return part.map((c, i) => {
    const line = `${i + 1}\n${stamp(t)} --> ${stamp(t + c.seconds)}\n#${c.n} ${c.id}\n`;
    t += c.seconds;
    return line;
  }).join('\n');
}

function probeSeconds(file) {
  const r = spawnSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', file], { encoding: 'utf8' });
  const v = Number.parseFloat(r.stdout);
  if (!Number.isFinite(v)) throw new Error(`ffprobe failed on ${file}`);
  return v;
}

// One frame per clip (its label is already burned in), tiled 6 across.
export function contactSheet(clips, outFile, cols = 6) {
  const dir = fs.mkdtempSync(path.join(path.dirname(outFile), '.thumbs-'));
  try {
    clips.forEach((c, i) => {
      spawnSync('ffmpeg', ['-nostdin', '-y', '-loglevel', 'error', '-ss', String(Math.min(3, c.seconds / 2)), '-i', c.file,
        '-frames:v', '1', '-vf', 'scale=320:180', path.join(dir, `${String(i).padStart(3, '0')}.jpg`)]);
    });
    const rows = Math.ceil(clips.length / cols);
    const r = spawnSync('ffmpeg', ['-nostdin', '-y', '-loglevel', 'error', '-framerate', '1', '-i', path.join(dir, '%03d.jpg'),
      '-vf', `tile=${cols}x${rows}:padding=4:color=black`, '-frames:v', '1', '-q:v', '3', outFile]);
    return r.status === 0 && fs.existsSync(outFile);
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
}

const clock = (sec) => `${Math.floor(sec / 60)}:${String(Math.floor(sec % 60)).padStart(2, '0')}`;

// Join every NNN-id.mp4 in clipsDir into <name>[-part-NN].mp4 plus .srt and index.
// The shotcraft reel reuses this with its own style list, name and title.
export function join(clipsDir, outDir, { maxMb = 95, failed = [], styles = allStyles(), name = 'style-reel', title = 'Style reel', notes = [] } = {}) {
  const meta = new Map(styles.map((s) => [s.id, s]));
  const clips = fs.readdirSync(clipsDir)
    .filter((f) => /^\d{3}-[a-z0-9-]+\.mp4$/.test(f))
    .sort()
    .map((f) => {
      const id = f.slice(4, -4);
      const file = path.join(clipsDir, f);
      return { id, n: meta.get(id)?.n ?? Number(f.slice(0, 3)), file, bytes: fs.statSync(file).size, seconds: probeSeconds(file) };
    });
  if (!clips.length) throw new Error(`no clips in ${clipsDir}`);
  fs.mkdirSync(outDir, { recursive: true });
  const parts = groupParts(clips, maxMb * 1024 * 1024);
  const index = [`# ${title}`, '', `${clips.length} style, ${parts.length} file. Mỗi đoạn có số và tên style ở góc trên; file .srt cùng tên là danh sách chương.`, ''];
  parts.forEach((part, i) => {
    const base = parts.length === 1 ? name : `${name}-part-${String(i + 1).padStart(2, '0')}`;
    const list = path.join(outDir, `${base}.txt`);
    fs.writeFileSync(list, part.map((c) => `file '${path.resolve(c.file)}'`).join('\n') + '\n');
    const r = spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', '-movflags', '+faststart', path.join(outDir, `${base}.mp4`)], { stdio: 'inherit' });
    fs.rmSync(list);
    if (r.status !== 0) throw new Error(`ffmpeg concat failed for ${base}`);
    fs.writeFileSync(path.join(outDir, `${base}.srt`), partSrt(part));
    index.push(`## ${base}.mp4`, '', '| # | Style | Bắt đầu |', '|---|---|---|');
    let t = 0;
    for (const c of part) {
      index.push(`| ${c.n} | ${c.id} | ${clock(t)} |`);
      t += c.seconds;
    }
    index.push('');
  });
  if (contactSheet(clips, path.join(outDir, 'styles-contact.jpg'))) {
    index.splice(3, 0, 'Ảnh `styles-contact.jpg` có một khung của mỗi style để xem nhanh.', '');
  }
  if (notes.length) index.push(...notes, '');
  if (failed.length) index.push('## Không dựng được', '', ...failed.map((id) => `- ${id}`), '');
  fs.writeFileSync(path.join(outDir, 'styles.md'), index.join('\n'));
  return { clips: clips.length, parts: parts.length };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [cmd, ...args] = process.argv.slice(2);
  const opt = (name, dflt) => {
    const i = args.indexOf(`--${name}`);
    return i >= 0 ? args[i + 1] : dflt;
  };
  try {
    if (cmd === 'matrix') {
      // {"shard":[0,1,...]} for the workflow matrix.
      const shards = shardStyles(selectStyles(opt('styles', 'all')), Number(opt('shards', 12)));
      console.log(JSON.stringify({ shard: shards.map((_, i) => i) }));
    } else if (cmd === 'shard') {
      // "NNN id" lines for one shard.
      const shards = shardStyles(selectStyles(opt('styles', 'all')), Number(opt('shards', 12)));
      for (const s of shards[Number(opt('index', 0))] || []) console.log(`${String(s.n).padStart(3, '0')} ${s.id}`);
    } else if (cmd === 'join') {
      const failedFile = opt('failed', '');
      const failed = failedFile && fs.existsSync(failedFile)
        ? fs.readFileSync(failedFile, 'utf8').split('\n').map((l) => l.trim()).filter(Boolean)
        : [];
      const r = join(args[0], args[1], { maxMb: Number(opt('max-mb', 95)), failed });
      console.log(`joined ${r.clips} clips into ${r.parts} file(s)`);
    } else {
      throw new Error('usage: reel.mjs matrix|shard|join ...');
    }
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
