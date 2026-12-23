// Frames with Playwright and the installed Chrome or Edge (npm i --no-save playwright).
//   node tools/collage/capture.mjs WEB_DIR OUT_DIR seq FROM TO | still "t t .."
// Env: FPS, SCALE, SAMPLES, STEP, OFF. Serves WEB_DIR on 127.0.0.1 only.
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { chromium } from 'playwright';

const [web, out, mode, a, b] = process.argv.slice(2);
const E = process.env;
const FPS = +(E.FPS || 30), SCALE = +(E.SCALE || 1), N = +(E.SAMPLES || 12);
const W = Math.round((1080 * SCALE) / 2) * 2, H = Math.round((1920 * SCALE) / 2) * 2;
const pad = (s, n) => String(s).padStart(n, '0');
const jobs = mode === 'still'
  ? a.trim().split(/[ ,]+/).map((t) => [+t, `t${pad((+t).toFixed(2), 6)}`])
  : Array.from({ length: Math.round(b * FPS) - Math.round(a * FPS) }, (_, i) => Math.round(a * FPS) + i)
    .map((f) => [f / FPS, `f${pad(f, 5)}`]).filter((_, i) => i % +(E.STEP || 1) === +(E.OFF || 0));
fs.mkdirSync(out, { recursive: true });

const TYPES = { '.js': 'text/javascript', '.html': 'text/html', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg' };
const root = path.resolve(web);
const server = http.createServer((req, res) => {
  const file = path.resolve(root, `.${decodeURIComponent(req.url.split('?')[0])}`);
  if (!file.startsWith(root + path.sep) || !fs.existsSync(file)) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(file)] || 'application/octet-stream' });
  fs.createReadStream(file).pipe(res);
});
await new Promise((ok) => server.listen(0, '127.0.0.1', ok));

const gpu = process.platform === 'win32' ? ['--use-angle=d3d11'] : process.platform === 'darwin' ? ['--use-angle=metal'] : [];
let browser, failure;
for (const channel of ['chrome', 'msedge', undefined]) {
  try { browser = await chromium.launch({ channel, args: [...gpu, '--enable-gpu', '--ignore-gpu-blocklist'] }); break; } catch (e) { failure = e; }
}
if (!browser) throw failure;
const page = await browser.newPage({ viewport: { width: W, height: H } });
page.on('pageerror', (e) => console.error('[page]', e.message));
await page.goto(`http://127.0.0.1:${server.address().port}/index.html?n=${N}&w=${W}&h=${H}&fps=${FPS}`);
await page.waitForFunction(() => window.ready, null, { timeout: 60000 });
for (const [t, name] of jobs) {
  const url = await page.evaluate((s) => { window.renderAt(s); return document.querySelector('canvas').toDataURL('image/jpeg', 0.95); }, t);
  fs.writeFileSync(path.join(out, `${name}.jpg`), Buffer.from(url.split(',')[1], 'base64'));
}
await browser.close();
server.close();
