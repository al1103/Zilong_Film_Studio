import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { checkStage, loadRetentionRules } from '../tools/retention-rules.mjs';

const root = new URL('..', import.meta.url).pathname;
const load = (name) => JSON.parse(fs.readFileSync(path.join(root, 'examples/comic-history', `${name}.json`), 'utf8'));
const say = (n) => Array.from({ length: n }, (_, k) => `word${k}`).join(' ');

function brief(beats, panels) {
  return { genre: 'history', comic: { sides: { A: {} }, panels }, beats };
}

test('the history stage limits are saved in the rulebook (owner 18/12: maps alone do not hold viewers)', () => {
  const stage = loadRetentionRules().stage;
  assert.equal(stage.maxMapShare, 0.4);
  assert.equal(stage.minSceneBeats, 3);
  assert.equal(stage.minCloseUps, 2);
  assert.equal(stage.maxCutSeconds, 4);
  const sh = fs.readFileSync(path.join(root, 'make-comic.sh'), 'utf8');
  assert.match(sh, /checkStage/);
});

test('checkStage fails a history Short that is mostly map', () => {
  const panels = [{ id: 'map', kind: 'atlas' }, { id: 'map2', copyOf: 'map' }];
  const beats = [0, 1, 2, 3].map(() => ({ say: say(12), camera: { panel: 'map' }, events: [{ do: 'patch', at: 0 }, { do: 'slip', at: 2 }] }));
  const problems = checkStage(brief(beats, panels));
  assert.ok(problems.some((p) => /plays over a map/.test(p)), problems.join('\n'));
  assert.ok(problems.some((p) => /scene panel/.test(p)));
  assert.ok(problems.some((p) => /close-up/.test(p)));
});

test('checkStage passes scenes and close-ups, and flags a long gap with nothing new', () => {
  const panels = [{ id: 'map', kind: 'atlas' }, { id: 'room', kind: 'scene' }, { id: 'sea', kind: 'scene' }, { id: 'wall', kind: 'scene' }];
  const beats = [
    { say: say(8), camera: { panel: 'map' }, events: [{ do: 'pin', at: 0.5 }] },
    { say: say(12), camera: { panel: 'room' }, events: [{ do: 'counter', at: 1 }, { do: 'prop', at: 3 }] },
    { say: say(12), camera: { panel: 'sea' }, events: [{ do: 'puppet', close: true, at: 1 }, { do: 'slip', at: 2.5 }] },
    { say: say(12), camera: { panel: 'wall' }, events: [{ do: 'stamp', at: 1 }, { do: 'prop', at: 3 }] },
  ];
  assert.deepEqual(checkStage(brief(beats, panels)), []);
  beats[3] = { say: say(30), camera: { panel: 'wall' }, events: [{ do: 'stamp', at: 0.5 }] };
  assert.ok(checkStage(brief(beats, panels)).some((p) => /Nothing new lands for more than 4s in beat 4/.test(p)));
});

test('checkStage leaves other genres and looks alone', () => {
  const beats = [{ say: say(20), camera: { panel: 'map' }, events: [] }];
  assert.deepEqual(checkStage({ genre: 'story', comic: { panels: [{ id: 'map' }] }, beats }), []);
  assert.deepEqual(checkStage({ genre: 'history', comic: { look: 'kinetic', panels: [{ id: 'map' }] }, beats }), []);
});

test('the Diomede example is the sample: a map anchor plus drawn scenes, close-ups and a split screen', () => {
  const diomede = load('diomede-tomorrow-island');
  assert.deepEqual(checkStage(diomede), []);
  const panels = diomede.comic.panels;
  assert.ok(panels.some((p) => p.split));
  const events = diomede.beats.flatMap((b) => b.events);
  assert.ok(events.some((e) => e.do === 'counter'));
  assert.ok(events.some((e) => e.do === 'prop'));
  assert.ok(events.some((e) => e.do === 'puppet' && e.close));
});

test('histprops.py draws every set piece and close-up object', () => {
  const out = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'histprops-')), 'sheet.png');
  const run = spawnSync('python3', [path.join(root, 'tools/comic-history/histprops.py'), out], { encoding: 'utf8' });
  assert.equal(run.status, 0, run.stderr);
  assert.ok(fs.statSync(out).size > 10000);
});

test('histprops.py has the batch-1 set pieces (stakes by tide, war elephant, camel, altars, parasol, scale, mine)', () => {
  const kinds = ['stakes', 'stakes-hidden', 'elephant', 'elephant-trumpet', 'elephant-back', 'elephant-r', 'camel', 'camel-r',
    'altars', 'parasol', 'scale', 'scale-light', 'headframe', 'chimney', 'mountains'];
  const code = `import sys, numpy as np
sys.path.insert(0, ${JSON.stringify(path.join(root, 'tools/comic-history'))})
import histprops as hp
from PIL import Image, ImageDraw
bad = []
for k in sys.argv[1:]:
    img = Image.new('RGB', (600, 500), (205, 222, 214))
    ok = hp.setpiece(ImageDraw.Draw(img), k, 300, 420, 360, 300, 4, np.random.default_rng(1), (110, 147, 214))
    if not ok or len(set(img.getdata())) < 4:
        bad.append(k)
print(','.join(bad))`;
  const run = spawnSync('python3', ['-c', code, ...kinds], { encoding: 'utf8' });
  assert.equal(run.status, 0, run.stderr);
  assert.equal(run.stdout.trim(), '', `drew nothing: ${run.stdout}`);
});

test('histprops.py has the batch-2 set pieces (volcano, June snow, globe, caravel, 1752 calendar, survey chain, yurt...)', () => {
  const kinds = ['volcano', 'corn', 'corn-snow', 'snowfall', 'globe', 'globe-ball', 'caravel', 'caravel-l', 'wall-calendar', 'almanac',
    'sign', 'slate', 'poster', 'form', 'survey-line', 'survey-row', 'tripod', 'tripod-down', 'wall-map', 'scale-land', 'pines', 'forest',
    'adit', 'ore-cart', 'musket-stack', 'yurt', 'yurt-frame', 'reeds', 'spring', 'birds', 'riders', 'riders-r', 'riders-many',
    'riders-many-r', 'scroll-cushion', 'candles', 'papers', 'ox-cart', 'chart', 'chart-table', 'archive-box', 'sundial', 'clock-face',
    'bed', 'banner-torn', 'painting', 'books', 'ledger', 'barrel'];
  const code = `import sys, numpy as np
sys.path.insert(0, ${JSON.stringify(path.join(root, 'tools/comic-history'))})
import histprops as hp
from PIL import Image, ImageDraw
bad = []
for k in sys.argv[1:]:
    img = Image.new('RGB', (600, 500), (205, 222, 214))
    ok = hp.setpiece(ImageDraw.Draw(img), k, 300, 420, 360, 300, 4, np.random.default_rng(1), (110, 147, 214), 'SEPTEMBER 1752/1-2,14-30')
    if not ok or sum(1 for p in img.getdata() if p != (205, 222, 214)) < 200:
        bad.append(k)
print(','.join(bad))`;
  const run = spawnSync('python3', ['-c', code, ...kinds], { encoding: 'utf8' });
  assert.equal(run.status, 0, run.stderr);
  assert.equal(run.stdout.trim(), '', `drew nothing: ${run.stdout}`);
});

test('render.py prints a set piece on a patch ("art") and lakes on an atlas ("water")', () => {
  const code = `import sys, math
sys.path.insert(0, ${JSON.stringify(path.join(root, 'tools/comic-history'))})
import render as r
poly = [(300 + 200 * math.cos(k / 36 * math.tau), 300 + 200 * math.sin(k / 36 * math.tau)) for k in range(36)]
plain, _ = r.patch_sprite(poly, (168, 112, 88), 1)
globe, _ = r.patch_sprite(poly, (168, 112, 88), 1, art='globe-ball')
print(len(set(plain.convert('RGB').getdata())) < len(set(globe.convert('RGB').getdata())))
proj = r.Proj([-85.4, 42.6], 9.0)
lake = [[-87.5, 42.0], [-86.5, 42.0], [-86.5, 44.0], [-87.5, 44.0]]
land = {'USA': {'type': 'Polygon', 'coordinates': [[[-95, 35], [-75, 35], [-75, 50], [-95, 50], [-95, 35]]]}}
img = r.build_atlas({'water': [lake]}, proj, land, 1)
x, y = proj(-87.0, 43.0)
print(img.getpixel((int(x), int(y)))[2] > img.getpixel((int(x), int(y)))[0])`;
  const run = spawnSync('python3', ['-c', code], { encoding: 'utf8' });
  assert.equal(run.status, 0, run.stderr);
  assert.deepEqual(run.stdout.trim().split('\n'), ['True', 'True']);
});
