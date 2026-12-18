// Render a window [t0, t1) of an original Lemo demo page to mp4, frame by frame through
// the upstream page tools (shotcraft/lemo-opuscar/original/core/render/page.mjs, MIT).
// Usage: node render-window.mjs <demo dir> <t0> <t1> <out.mp4> [--fps 24] [--workers 2] [--size 1920x1080]
// See docs/lemo-reel.md.
import fs from 'node:fs';
import path from 'node:path';
import { spawn, execFileSync } from 'node:child_process';
import { openDemo, closeServer, takeSize, glLost } from '../../shotcraft/lemo-opuscar/original/core/render/page.mjs';

const args = process.argv.slice(2);
const { w: W, h: H } = takeSize(args);
const opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args.splice(i, 2)[1] : d; };
const FPS = Number(opt('--fps', 24));
const WK = Math.max(1, Number(opt('--workers', 2)));
const [dir, a, b, outArg] = args;
const T0 = Number(a);
const T1 = Number(b);
if (!dir || !(T1 > T0) || !outArg) {
  console.error('usage: render-window.mjs <demo> <t0> <t1> <out.mp4> [--fps 24] [--workers 2]');
  process.exit(2);
}
const out = path.resolve(outArg);
const work = fs.mkdtempSync(path.join(path.dirname(out), '.win-'));
const F0 = Math.round(T0 * FPS);
const F1 = Math.round(T1 * FPS);
const per = Math.ceil((F1 - F0) / WK);
const t = Date.now();
let failed = null;
await Promise.all([...Array(WK)].map(async (_, w) => {
  const fa = F0 + w * per;
  const fb = Math.min(F1, fa + per);
  if (fa >= fb) return;
  const { browser, page } = await openDemo(dir, { w: W, h: H });
  page.setDefaultTimeout(900000); // software WebGL on a CI runner: a heavy 3D frame can take minutes
  const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', `seg_${w}.mp4`], { cwd: work, stdio: ['pipe', 'inherit', 'inherit'] });
  const closed = new Promise((r) => ff.on('close', r));
  try {
    for (let f = fa; f < fb && !failed; f++) {
      await page.evaluate((s) => window.render(s), f / FPS);
      const buf = await page.screenshot({ type: 'jpeg', quality: 92, timeout: 900000 });
      if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
      if ((f - fa) % 48 === 47) {
        const lost = await glLost(page);
        if (lost) failed = `WebGL context lost (${lost})`;
        console.log(`w${w} ${f - fa + 1}/${fb - fa} ${((Date.now() - t) / 1000).toFixed(0)}s`);
      }
    }
  } catch (e) {
    failed ??= String(e.message || e).split('\n')[0];
  }
  ff.stdin.end();
  if ((await closed) !== 0) failed ??= `ffmpeg failed in worker ${w}`;
  await browser.close();
}));
if (!failed) {
  const list = [...Array(WK)].map((_, w) => `seg_${w}.mp4`).filter((f) => fs.existsSync(path.join(work, f)));
  fs.writeFileSync(path.join(work, 'segs.txt'), list.map((f) => `file '${f}'`).join('\n'));
  try {
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', 'segs.txt', '-c', 'copy', 'all.mp4'], { cwd: work });
    fs.renameSync(path.join(work, 'all.mp4'), out);
  } catch { failed = 'ffmpeg could not join the segments'; }
}
fs.rmSync(work, { recursive: true, force: true });
closeServer();
if (failed) { console.error(`render failed: ${failed}`); process.exit(1); }
console.log(`done ${out} ${F1 - F0} frames ${((Date.now() - t) / 1000).toFixed(0)}s`);
process.exit(0);
