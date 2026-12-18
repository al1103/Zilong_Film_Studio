// Copy the original Lemo-Opuscar demo code (MIT; docs CC BY-NC 4.0; see its LICENSE)
// into shotcraft/lemo-opuscar/original/ and write styles.json, the list the Lemo reel
// renders from. Usage: node tools/lemo-reel/import-original.mjs <checkout of lemo-opuscar>
// The checkout must hold LICENSE, LICENSES/, REUSE.toml, package*.json, core/, tools/ and styles/.
// See docs/lemo-reel.md.
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
export const DEST = path.join(ROOT, 'shotcraft/lemo-opuscar/original');

// Not imported, with the reason shown in the reel's index.
export const EXCLUDED = {
  'living-screencast': 'Clawd và giao diện app Claude trong phim không có giấy phép (LICENSE upstream: LicenseRef-Clawd, ThirdPartyMarks)',
};

// Files a demo keeps that the reel does not need or may not redistribute under MIT:
// stills (CC BY pictures, large), image prompts and Markdown (CC BY-NC docs). A demo's test.js is
// a browser module its page imports (model sheets), so it stays; npm test only looks in test/ and tools/.
export function keepDemoFile(rel) {
  const p = rel.split(path.sep).join('/');
  if (/(^|\/)stills\//.test(p)) return false;
  if (/(^|\/)prompts\//.test(p)) return false;
  if (/\.md$/i.test(p)) return false;
  if (/(^|\/)(out|node_modules|\.venv|test)\//.test(p)) return false;
  return true;
}

// The 8 s the reel renders: centred on the style frame, kept inside the film.
export function windowFor(frameSec, dur, len = 8) {
  const d = Number(dur) || len;
  const l = Math.min(len, d);
  let a = (Number(frameSec) || d / 2) - l / 2;
  a = Math.max(0, Math.min(a, d - l));
  const r = (x) => Math.round(x * 100) / 100;
  return [r(a), r(a + l)];
}

function copyTree(src, dst, keep = () => true, base = src) {
  for (const e of fs.readdirSync(src, { withFileTypes: true })) {
    const s = path.join(src, e.name);
    const rel = path.relative(base, s);
    if (!keep(rel)) continue;
    const d = path.join(dst, e.name);
    if (e.isDirectory()) copyTree(s, d, keep, base);
    else if (e.isFile()) {
      fs.mkdirSync(dst, { recursive: true });
      fs.copyFileSync(s, d);
    }
  }
}

export function importOriginal(src) {
  const need = ['LICENSE', 'LICENSES', 'REUSE.toml', 'package.json', 'package-lock.json', 'core', 'tools', 'styles'];
  for (const n of need) if (!fs.existsSync(path.join(src, n))) throw new Error(`${src} has no ${n}`);
  let rev = 'unknown';
  try { rev = execFileSync('git', ['-C', src, 'rev-parse', 'HEAD'], { encoding: 'utf8' }).trim(); } catch {}
  const notice = path.join(DEST, 'NOTICE.md'); // written here, not upstream: kept across imports
  const kept = fs.existsSync(notice) ? fs.readFileSync(notice) : null;
  fs.rmSync(DEST, { recursive: true, force: true });
  fs.mkdirSync(DEST, { recursive: true });
  if (kept) fs.writeFileSync(notice, kept);
  for (const n of ['LICENSE', 'REUSE.toml', 'package.json', 'package-lock.json', 'requirements.txt']) {
    if (fs.existsSync(path.join(src, n))) fs.copyFileSync(path.join(src, n), path.join(DEST, n));
  }
  copyTree(path.join(src, 'LICENSES'), path.join(DEST, 'LICENSES'));
  copyTree(path.join(src, 'core'), path.join(DEST, 'core'), (rel) => !/\.md$/i.test(rel) || /OFL\.md$|SOURCES\.md$/.test(rel));
  copyTree(path.join(src, 'tools'), path.join(DEST, 'tools'), (rel) => !/\.md$/i.test(rel));
  const styles = [];
  const skipped = [];
  for (const slug of fs.readdirSync(path.join(src, 'styles')).sort()) {
    const dir = path.join(src, 'styles', slug);
    const meta = path.join(dir, 'style.json');
    if (!fs.existsSync(meta)) continue;
    const j = JSON.parse(fs.readFileSync(meta, 'utf8'));
    if (!j.num) continue; // the template
    if (EXCLUDED[slug]) { skipped.push({ id: slug, n: Number(j.num), why: EXCLUDED[slug] }); continue; }
    const out = path.join(DEST, 'styles', slug);
    fs.mkdirSync(out, { recursive: true });
    fs.copyFileSync(meta, path.join(out, 'style.json'));
    for (const f of fs.readdirSync(dir)) if (f.endsWith('.srt')) fs.copyFileSync(path.join(dir, f), path.join(out, f));
    copyTree(path.join(dir, 'demo'), path.join(out, 'demo'), keepDemoFile);
    const demo = fs.existsSync(path.join(out, 'demo/index.html')) ? `styles/${slug}/demo` : null;
    const [t0, t1] = windowFor(j.frame_sec, j.dur);
    styles.push({
      id: slug, n: Number(j.num), name: j.en, dur: j.dur, frame: j.frame_sec, window: [t0, t1],
      demo, needs: j.needs || [],
    });
  }
  styles.sort((a, b) => a.n - b.n);
  const reg = {
    source: 'https://github.com/lemomo-ai/lemo-opuscar',
    revision: rev,
    films: 'https://github.com/lemomo-ai/lemo-opuscar/releases/download/films/<id>.mp4',
    styles,
    excluded: skipped,
  };
  fs.writeFileSync(path.join(DEST, 'styles.json'), JSON.stringify(reg, null, 1) + '\n');
  return reg;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    const r = importOriginal(path.resolve(process.argv[2] || ''));
    const noPage = r.styles.filter((s) => !s.demo).map((s) => s.id);
    console.log(`imported ${r.styles.length} styles from ${r.revision}; excluded ${r.excluded.map((s) => s.id).join(', ')}`);
    if (noPage.length) console.log(`no demo/index.html: ${noPage.join(', ')}`);
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
