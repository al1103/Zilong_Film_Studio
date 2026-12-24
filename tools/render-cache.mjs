#!/usr/bin/env node
// render-cache.mjs — which Blender frames in a work folder still belong to this brief, code and
// quality (make-blocky.sh, make-blink.sh). Without it two things went wrong:
//   - after the look was approved, make-blocky.sh rendered the whole preview again before the film;
//   - the scene scripts skip a frame that already exists, so a film rendered again after a fix
//     (brief, set, light, resolution) kept the old frames.
//
//   KEY=$(node tools/render-cache.mjs key FORMAT TIMELINE.json RES SAMPLES)
//   node tools/render-cache.mjs ready DIR KEY COUNT    exit 0: COUNT whole shot-NN.png of this KEY are there
//   node tools/render-cache.mjs begin DIR KEY [FORMAT TIMELINE.json RES SAMPLES]
//                                                      drops frames of another KEY and half-written ones,
//                                                      keeps the rest, so a stopped render goes on. With the
//                                                      timeline (town, counter) a frame of an unchanged shot
//                                                      is kept even when other shots changed
//   node tools/render-cache.mjs missing DIR COUNT      shot numbers with no preview picture yet ("2,7")
//   node tools/render-cache.mjs ranges DIR TOTAL STEP JOBS   frame ranges, one per line, that share the
//                                                      missing frames evenly between JOBS processes
//
// The key covers what Blender draws: the shots and set-up in the timeline, the scene code, the bible,
// resolution, samples, the LOOK_* switches and the Blender version. Words that are only spoken, captioned
// or published (lines, captions, title, thumbnails, kit) are left out: changing them needs no new frame.
import { spawnSync } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const py = (dir) => fs.readdirSync(path.join(ROOT, dir)).filter((f) => f.endsWith('.py')).map((f) => `${dir}/${f}`);
export const SOURCES = {
  town: () => ['tools/blocky/kit.py', 'tools/blocky/detail.py', 'tools/blocky/faces.py', ...py('tools/town'), 'shotcraft/town-bible.json'],
  counter: () => ['tools/blocky/kit.py', 'tools/blocky/detail.py', 'tools/blocky/faces.py', ...py('tools/counter'), 'shotcraft/counter-bible.json'],
  blink: () => ['tools/blocky/kit.py', 'tools/blocky/detail.py', 'tools/blocky/faces.py', ...['kitchen', 'props', 'probe', 'faces'].map((f) => `tools/blink/${f}.py`), ...py('tools/blink/sets'), 'shotcraft/blink-bible.json', 'shotcraft/blink-props.json'],
};
const FRAME = /^(\d{5}|shot-\d+)\.png$/;
// Story notes in brief.town / brief.counter that no scene script reads.
const NOTES = ['rule', 'frame', 'gags', 'exception', 'cost', 'reveal', 'resolve', 'seeds', 'comment'];

export function drawn(timeline) {
  const { captions, lines, name, rate, brief = {}, ...rest } = timeline;
  const setup = Object.fromEntries(['town', 'counter', 'blink'].filter((k) => brief[k]).map((k) => [k, Object.fromEntries(Object.entries(brief[k]).filter(([n]) => !NOTES.includes(n)))]));
  return { ...rest, shots: (rest.shots || []).map(({ see, ...shot }) => shot), setup };
}

// One key per shot: what that shot alone draws (the shot, the camera of the shot before it, which the cut
// starts from, and everything shared: set, code, quality). Town and counter only: their scene scripts draw a
// frame from these and nothing else.
export function shotKeys(format, timeline, options = {}) {
  if (format !== 'town' && format !== 'counter') return null;
  const shots = timeline.shots || [];
  const extras = [...new Set(shots.flatMap((s) => (s.actors || []).filter((a) => a.extra).map((a) => `${a.id}:${a.extra}`)))].sort();
  const shared = renderKey(format, { ...timeline, shots: [], duration: 0 }, options);
  let meters = 0;
  return shots.map((shot, i) => {
    const { see, ...own } = shot;
    const h = crypto.createHash('sha256').update(JSON.stringify([shared, extras, own, shots[i - 1]?.cam ?? null, meters]));
    if (shot.cam?.on === 'meter') meters += 1;
    return { key: h.digest('hex').slice(0, 24), start: shot.start, end: shot.end };
  });
}

export function renderKey(format, timeline, { res, samples, env = process.env, blender = '' } = {}) {
  if (!SOURCES[format]) throw new Error(`no render sources for "${format}"`);
  const h = crypto.createHash('sha256');
  h.update(JSON.stringify([format, drawn(timeline), res, String(samples), blender, Object.entries(env).filter(([k]) => k.startsWith('LOOK_') && k !== 'LOOK_APPROVED').sort()]));
  for (const f of SOURCES[format]().sort()) h.update(f).update(fs.readFileSync(path.join(ROOT, f)));
  return h.digest('hex').slice(0, 24);
}

// A PNG ends with an IEND chunk; one cut off by a stopped render does not.
export function wholePng(file) {
  const end = Buffer.alloc(8);
  const fd = fs.openSync(file, 'r');
  try {
    const { size } = fs.fstatSync(fd);
    if (size < 57) return false;
    fs.readSync(fd, end, 0, 8, size - 8);
  } finally { fs.closeSync(fd); }
  return end.toString('latin1', 0, 4) === 'IEND';
}

const readKey = (dir) => { try { return fs.readFileSync(path.join(dir, '.render-key'), 'utf8').trim(); } catch { return ''; } };
const framesIn = (dir) => (fs.existsSync(dir) ? fs.readdirSync(dir).filter((f) => FRAME.test(f)) : []);

export function ready(dir, key, count) {
  if (!key || readKey(dir) !== key) return false;
  const shots = framesIn(dir).filter((f) => f.startsWith('shot-'));
  return shots.length === count && shots.every((f) => wholePng(path.join(dir, f)));
}

const readShots = (dir) => { try { return JSON.parse(fs.readFileSync(path.join(dir, '.render-shots'), 'utf8')); } catch { return null; } };

// The key of the shot a file belongs to (same rule as the scene scripts: time of the middle of the frame).
function shotKeyOf(file, shots, fps) {
  if (file.startsWith('shot-')) return shots[Number(file.slice(5, -4)) - 1]?.key;
  const t = (Number(file.slice(0, -4)) + 0.5) / fps;
  return (shots.find((s) => s.start <= t && t < s.end) ?? shots.at(-1))?.key;
}

export function begin(dir, key, shots = null, fps = 30) {
  fs.mkdirSync(dir, { recursive: true });
  const same = readKey(dir) === key;
  const old = readShots(dir);
  const unchanged = (f) => {
    if (!shots || !old || old.fps !== fps) return false;
    const now = shotKeyOf(f, shots, fps);
    return Boolean(now) && now === shotKeyOf(f, old.shots, fps);
  };
  let kept = 0;
  let dropped = 0;
  for (const f of framesIn(dir)) {
    if ((same || unchanged(f)) && wholePng(path.join(dir, f))) { kept += 1; continue; }
    fs.rmSync(path.join(dir, f));
    dropped += 1;
  }
  fs.writeFileSync(path.join(dir, '.render-key'), `${key}\n`);
  if (shots) fs.writeFileSync(path.join(dir, '.render-shots'), JSON.stringify({ fps, shots }));
  else fs.rmSync(path.join(dir, '.render-shots'), { force: true });
  return { kept, dropped };
}

export function missing(dir, count) {
  return Array.from({ length: count }, (_, i) => i + 1).filter((n) => !fs.existsSync(path.join(dir, `shot-${String(n).padStart(2, '0')}.png`)));
}

// Frame ranges with an equal share of the frames still to draw (the scene scripts skip the ones that exist).
export function ranges(dir, total, step, jobs) {
  const todo = [];
  for (let f = 0; f < total; f += step) if (!fs.existsSync(path.join(dir, `${String(f).padStart(5, '0')}.png`))) todo.push(f);
  const per = Math.ceil(todo.length / jobs);
  const out = [];
  for (let i = 0; i < todo.length; i += per) out.push([todo[i], todo[Math.min(i + per, todo.length) - 1]]);
  return out;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [cmd, a, b, c, d] = process.argv.slice(2);
  try {
    const blenderVersion = () => (spawnSync('blender', ['--version'], { encoding: 'utf8' }).stdout || '').split('\n')[0];
    if (cmd === 'key') {
      console.log(renderKey(a, JSON.parse(fs.readFileSync(b, 'utf8')), { res: c, samples: d, blender: blenderVersion() }));
    } else if (cmd === 'missing') console.log(missing(a, Number(b)).join(','));
    else if (cmd === 'ranges') { for (const [x, y] of ranges(a, Number(b), Number(c), Number(d))) console.log(`${x}-${y}`); }
    else if (cmd === 'ready') process.exitCode = ready(a, b, Number(c)) ? 0 : 1;
    else if (cmd === 'begin') {
      const [format, file, res, samples] = process.argv.slice(5);
      const timeline = file ? JSON.parse(fs.readFileSync(file, 'utf8')) : null;
      const shots = timeline ? shotKeys(format, timeline, { res, samples, blender: blenderVersion() }) : null;
      const { kept, dropped } = begin(a, b, shots, timeline?.fps ?? 30);
      if (kept || dropped) console.error(`[render-cache] ${path.basename(a)}: giữ ${kept} khung đúng bản này, bỏ ${dropped} khung cũ hoặc dở`);
    } else throw new Error('usage: render-cache.mjs key FORMAT TIMELINE RES SAMPLES | ready DIR KEY COUNT | begin DIR KEY');
  } catch (error) {
    console.error(`[render-cache] ${error.message}`);
    process.exitCode = 2;
  }
}
