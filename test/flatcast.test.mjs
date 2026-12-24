import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('..', import.meta.url));
const load = (name) => JSON.parse(fs.readFileSync(path.join(root, 'examples/comic-history', `${name}.json`), 'utf8'));

test('flat 2D characters are the default for the history lane (owner 18/12: "2D phẳng")', () => {
  const config = JSON.parse(fs.readFileSync(path.join(root, 'opuscraft.config.json'), 'utf8'));
  assert.equal(config.comic.characters, 'flat');
  const sh = fs.readFileSync(path.join(root, 'make-comic.sh'), 'utf8');
  assert.match(sh, /flatcast\.py "\$NARRATED" "\$WORK\/puppets" --skip/);
});

test('flatcast.py writes a full rig puppet.py can pose, one per side with a puppet', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'flatcast-'));
  const brief = path.join(dir, 'b.json');
  fs.writeFileSync(brief, JSON.stringify({ comic: { sides: {
    A: { name: 'A', puppet: { flat: { hat: 'turban', beard: true, sources: [{ url: 'https://en.wikipedia.org/wiki/Turban', says: 'test' }] } } },
    B: { name: 'B', puppet: { flat: { outfit: 'medieval' } } },
    C: { name: 'C' },
  } } }));
  const run = spawnSync('python3', [path.join(root, 'tools/comic-history/flatcast.py'), brief, path.join(dir, 'out')], { encoding: 'utf8' });
  assert.equal(run.status, 0, run.stderr);
  assert.deepEqual(JSON.parse(run.stdout).flat, ['A', 'B']);
  const pose = spawnSync('python3', ['-c', `
import sys; sys.path.insert(0, ${JSON.stringify(path.join(root, 'tools/comic-history'))})
from puppet import Puppet, has_rig, act_pose
for k in ('A', 'B'):
    d = ${JSON.stringify(path.join(dir, 'out'))} + '/' + k
    assert has_rig(d), k
    img, feet = Puppet(d, 300, 'left').draw(act_pose('cheer', 0.5, (90, -30), None))
    assert 250 < img.height < 420, img.size
print('ok')`], { encoding: 'utf8' });
  assert.equal(pose.status, 0, pose.stderr);
  assert.match(pose.stdout, /ok/);
});

for (const name of ['constantinople-ships-over-hill', 'diomede-tomorrow-island']) {
  test(`${name}: every puppet belongs to a side with a flat look`, () => {
    const b = load(name);
    const puppets = b.beats.flatMap((beat) => (beat.events || []).filter((e) => e.do === 'puppet'));
    assert.ok(puppets.length >= 4);
    for (const e of puppets) assert.ok(b.comic.sides[e.side]?.puppet?.flat, e.side);
  });
}

test('every outfit and figure builds a rig puppet.py can pose (owner 18/12: đúng người, đúng thời)', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'flatcast-gallery-'));
  const run = spawnSync('python3', [path.join(root, 'tools/comic-history/flatcast.py'), '--gallery', dir], { encoding: 'utf8' });
  assert.equal(run.status, 0, run.stderr);
  assert.ok(JSON.parse(run.stdout).gallery >= 20);
  assert.ok(fs.existsSync(path.join(dir, 'flatcast-gallery.png')));
  assert.equal(run.stderr, '', 'no unknown outfit or figure');
  const napoleon = JSON.parse(fs.readFileSync(path.join(dir, 'figure-napoleon', 'index.json'), 'utf8'));
  assert.ok(napoleon.parts.hat, 'napoleon has his bicorne');
  for (const role of ['head_calm', 'head_angry', 'head_happy', 'head_shocked', 'torso', 'upper_arm', 'forearm', 'leg']) {
    assert.ok(napoleon.parts[role], role);
  }
});

test('figures.json holds only long-dead people, each with a known outfit', () => {
  const figures = JSON.parse(fs.readFileSync(path.join(root, 'tools/comic-history/figures.json'), 'utf8'));
  const src = fs.readFileSync(path.join(root, 'tools/comic-history/flatcast.py'), 'utf8');
  for (const [key, f] of Object.entries(figures)) {
    if (key.startsWith('_')) continue;
    assert.match(src, new RegExp(`'${f.outfit}':`), `${key} outfit ${f.outfit}`);
    const died = Number((f.when.match(/-(\d{1,4})/) || [])[1]);
    assert.ok(died && died < 1950, `${key} must be long dead`);
  }
});

test('pheasant-island-page dresses France and Spain as Louis XIV and Philip IV (1659)', () => {
  const b = load('pheasant-island-page');
  assert.equal(b.comic.sides.C.puppet.flat.figure, 'louis-xiv');
  assert.equal(b.comic.sides.D.puppet.flat.figure, 'philip-iv');
});

const flatcast = path.join(root, 'tools/comic-history/flatcast.py');
const https = (list) => Array.isArray(list) && list.length > 0 && list.every((x) => /^https:\/\//.test(x.url) && x.says);

test('every outfit has web sources (owner 18/12: tìm hiểu trên mạng trước khi vẽ)', () => {
  const list = spawnSync('python3', ['-c', `
import sys, json; sys.path.insert(0, ${JSON.stringify(path.join(root, 'tools/comic-history'))})
import flatcast; print(json.dumps(sorted(flatcast.OUTFITS)))`], { encoding: 'utf8' });
  assert.equal(list.status, 0, list.stderr);
  const keys = JSON.parse(list.stdout);
  assert.ok(keys.length >= 18, `found ${keys.length} outfits`);
  const sources = JSON.parse(fs.readFileSync(path.join(root, 'tools/comic-history/outfit-sources.json'), 'utf8'));
  for (const k of keys) {
    assert.ok(sources[k], `${k} missing from outfit-sources.json`);
    assert.ok(sources[k].era, `${k} era`);
    assert.ok(https(sources[k].sources), `${k} sources`);
  }
});

test('every figure has web sources', () => {
  const figures = JSON.parse(fs.readFileSync(path.join(root, 'tools/comic-history/figures.json'), 'utf8'));
  for (const [key, f] of Object.entries(figures)) {
    if (key.startsWith('_')) continue;
    assert.ok(https(f.sources), `${key} sources`);
  }
});

for (const name of ['constantinople-ships-over-hill', 'diomede-tomorrow-island', 'pheasant-island-page']) {
  test(`${name}: --check finds the research done`, () => {
    const run = spawnSync('python3', [flatcast, '--check', path.join(root, 'examples/comic-history', `${name}.json`)], { encoding: 'utf8' });
    assert.equal(run.status, 0, run.stdout + run.stderr);
    assert.equal(JSON.parse(run.stdout.trim().split('\n').pop()).problems, 0);
  });
}

test('a brief that draws its own look with no sources is refused (exit 3)', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'flatcast-nosrc-'));
  const brief = path.join(dir, 'b.json');
  fs.writeFileSync(brief, JSON.stringify({ comic: { sides: { A: { name: 'A', puppet: { flat: { hat: 'turban' } } } } } }));
  const run = spawnSync('python3', [flatcast, brief, path.join(dir, 'out')], { encoding: 'utf8' });
  assert.equal(run.status, 3, run.stdout + run.stderr);
  assert.match(run.stderr, /sources/);
  const check = spawnSync('python3', [flatcast, '--check', brief], { encoding: 'utf8' });
  assert.equal(check.status, 1);
});

test('make-comic.sh stops when the research is missing', () => {
  const sh = fs.readFileSync(path.join(root, 'make-comic.sh'), 'utf8');
  assert.match(sh, /FLAT_RC" = 3/);
});
