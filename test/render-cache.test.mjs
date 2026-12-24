import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';
import { SOURCES, begin, missing, ranges, ready, renderKey, shotKeys, wholePng } from '../tools/render-cache.mjs';
import { planTimeline } from '../tools/town/episode.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const brief = JSON.parse(fs.readFileSync(path.join(root, 'examples/town/ghe-cua-ba.json'), 'utf8'));
const timeline = { ...planTimeline(brief), brief };
const png = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==', 'base64');
const quality = { res: '720 1280', samples: 8, env: {} };
const tmp = () => fs.mkdtempSync(path.join(os.tmpdir(), 'render-cache-'));

test('the key follows what Blender draws, and nothing else', () => {
  const key = renderKey('town', timeline, quality);
  assert.equal(renderKey('town', structuredClone(timeline), quality), key);
  const edit = (f) => { const t = structuredClone(timeline); f(t); return renderKey('town', t, quality); };
  assert.equal(edit((t) => { t.brief.title = 'Tên khác'; t.brief.thumbnails = []; t.brief.town.comment = 'x'; t.captions = []; t.lines[0].text = 'x'; t.shots[0].see = 'x'; }), key, 'words that are only spoken or published need no new frame');
  assert.notEqual(edit((t) => { t.shots[3].cam = { ...t.shots[3].cam, size: 'xclose' }; }), key);
  assert.notEqual(edit((t) => { t.shots[3].end += 0.5; }), key);
  assert.notEqual(edit((t) => { t.brief.town.tint = 'night'; }), key);
  assert.notEqual(renderKey('town', timeline, { ...quality, res: '540 960' }), key);
  assert.notEqual(renderKey('town', timeline, { ...quality, env: { LOOK_RT: '0' } }), key);
  assert.equal(renderKey('town', timeline, { ...quality, env: { LOOK_APPROVED: '1' } }), key, 'approving does not change the picture');
  for (const files of Object.values(SOURCES)) for (const f of files()) assert.ok(fs.existsSync(path.join(root, f)), f);
});

test('old and half-written frames go, good ones stay, other files are left alone', () => {
  const dir = tmp();
  for (const f of ['00000.png', '00001.png']) fs.writeFileSync(path.join(dir, f), png);
  fs.writeFileSync(path.join(dir, 'notes.txt'), 'x');
  assert.deepEqual(begin(dir, 'k1'), { kept: 0, dropped: 2 }, 'frames with no key may be from an older brief');
  for (const f of ['00000.png', '00001.png']) fs.writeFileSync(path.join(dir, f), png);
  fs.writeFileSync(path.join(dir, '00002.png'), png.subarray(0, 60));
  assert.equal(wholePng(path.join(dir, '00002.png')), false);
  assert.deepEqual(begin(dir, 'k1'), { kept: 2, dropped: 1 }, 'a stopped render goes on');
  assert.deepEqual(begin(dir, 'k2'), { kept: 0, dropped: 2 });
  assert.ok(fs.existsSync(path.join(dir, 'notes.txt')));
  fs.writeFileSync(path.join(dir, 'shot-01.png'), png);
  assert.equal(ready(dir, 'k2', 1), true);
  assert.equal(ready(dir, 'k2', 2), false);
  assert.equal(ready(dir, 'k1', 1), false);
  fs.rmSync(dir, { recursive: true });
});

const hasPil = spawnSync('python3', ['-c', 'import PIL']).status === 0;

test('make-blocky.sh: an approved, unchanged preview is not rendered again; an edited shot is', { skip: !hasPil || process.platform === 'win32' }, () => {
  const dir = tmp();
  const bin = path.join(dir, 'bin');
  const log = path.join(dir, 'calls.log');
  fs.mkdirSync(bin);
  // a stand-in for Blender: one line per call, whole PNGs for a preview, nothing for the film
  fs.writeFileSync(path.join(bin, 'blender'), `#!/usr/bin/env python3
import base64, json, os, sys
a = sys.argv
if '--version' in a: print('Blender 9.9'); sys.exit(0)
g = lambda n: a[a.index(n) + 1]
open(${JSON.stringify(log)}, 'a').write('preview\\n' if '--preview' in a else 'film\\n')
if '--preview' in a:
    for i in range(len(json.load(open(g('--timeline')))['shots'])):
        open(os.path.join(g('--out'), f'shot-{i + 1:02d}.png'), 'wb').write(base64.b64decode('${png.toString('base64')}'))
`, { mode: 0o755 });
  const file = path.join(dir, 'b.json');
  fs.writeFileSync(file, JSON.stringify(brief));
  const run = (env = {}) => spawnSync('bash', ['make-blocky.sh', file, path.join(dir, 'out')], { cwd: root, encoding: 'utf8', env: { ...process.env, PATH: `${bin}:${process.env.PATH}`, BLOCKY_JOBS: '1', ...env } });
  const calls = () => fs.readFileSync(log, 'utf8').trim().split('\n');
  const first = run();
  assert.equal(first.status, 0, first.stderr);
  assert.deepEqual(calls(), ['preview']);
  const film = run({ LOOK_APPROVED: '1' });
  assert.match(film.stdout, /dùng lại/);
  assert.deepEqual(calls(), ['preview', 'film'], 'straight to the film');
  assert.equal(film.status, 1, 'missing frames stop the run instead of a film with holes');
  assert.match(film.stderr, /mới có 0 khung/);
  const edited = structuredClone(brief);
  edited.lines[2].shots[0].cam = { ...edited.lines[2].shots[0].cam, move: 'still' };
  fs.writeFileSync(file, JSON.stringify(edited));
  assert.equal(run().status, 0);
  assert.deepEqual(calls(), ['preview', 'film', 'preview']);
  fs.rmSync(dir, { recursive: true });
});

test('a fix to one shot keeps the pictures of the shots it does not touch', () => {
  const keys = shotKeys('town', timeline, quality);
  assert.equal(keys.length, timeline.shots.length);
  const edited = structuredClone(timeline);
  edited.shots[3].cam = { ...edited.shots[3].cam, size: 'xclose' };
  const after = shotKeys('town', edited, quality);
  const changed = keys.flatMap((k, i) => (k.key === after[i].key ? [] : [i]));
  assert.deepEqual(changed, [3, 4], 'the shot and the one whose camera starts from it');
  assert.equal(shotKeys('blink', timeline, quality), null);

  const dir = tmp();
  begin(dir, 'a', keys);
  const inShot = (i) => `${String(Math.ceil(keys[i].start * 30)).padStart(5, '0')}.png`;
  for (const f of ['shot-01.png', 'shot-04.png', inShot(1), inShot(3)]) fs.writeFileSync(path.join(dir, f), png);
  assert.deepEqual(begin(dir, 'b', after), { kept: 2, dropped: 2 });
  assert.ok(fs.existsSync(path.join(dir, 'shot-01.png')) && fs.existsSync(path.join(dir, inShot(1))));
  assert.deepEqual(missing(dir, 3), [2, 3]);
  fs.rmSync(dir, { recursive: true });
});

test('the frames still to draw are shared evenly between the processes', () => {
  const dir = tmp();
  assert.deepEqual(ranges(dir, 8, 1, 4), [[0, 1], [2, 3], [4, 5], [6, 7]]);
  for (let f = 0; f < 4; f += 1) fs.writeFileSync(path.join(dir, `0000${f}.png`), png);
  assert.deepEqual(ranges(dir, 8, 1, 4), [[4, 4], [5, 5], [6, 6], [7, 7]], 'a resumed film keeps every process busy');
  assert.deepEqual(ranges(dir, 8, 2, 2), [[4, 4], [6, 6]]);
  fs.rmSync(dir, { recursive: true });
});

test('a scene script never carries the camera from one drawn frame to the next', () => {
  for (const f of ['tools/town/town.py', 'tools/counter/house.py']) {
    const code = fs.readFileSync(path.join(root, f), 'utf8');
    const apply = code.slice(code.indexOf('\ndef apply('), code.indexOf('\ndef ', code.indexOf('\ndef apply(') + 5));
    assert.doesNotMatch(apply, /shot\[['"]_(carry|prev)/, `${f}: a frame would depend on the process that draws it`);
    assert.match(code, /link_shots\(/);
  }
});
