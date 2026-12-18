import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { spawnSync } from 'node:child_process';
import { checkBriefRetention, checkArc, checkLook, checkCamera, checkVisual, checkOpening } from '../tools/retention-rules.mjs';

const load = (name) => JSON.parse(fs.readFileSync(new URL(`../examples/comic-history/${name}.json`, import.meta.url), 'utf8'));

for (const name of ['jogging-100-days', 'stairs-100-days']) {
  test(`${name}: habit, story arc, look and camera checks pass`, () => {
    const b = load(name);
    assert.deepEqual(checkBriefRetention(b), []);
    assert.deepEqual(checkArc(b), []);
    assert.deepEqual(checkLook(b), []);
    assert.deepEqual(checkCamera(b.habit.shots), []);
  });

  test(`${name}: the risk chart names its own study`, () => {
    const bars = load(name).habit.shots.filter((s) => s.scene === 'bars');
    assert.equal(bars.length, 1);
    assert.equal(bars[0].names.length, 2);
    assert.ok(bars[0].source && !/196 STUDIES/.test(bars[0].source));
  });
}

test('habit bars print no study of their own when the brief names none', () => {
  const src = fs.readFileSync(new URL('../tools/comic-history/habit.py', import.meta.url), 'utf8');
  assert.doesNotMatch(src, /p\.get\('source', 'LINKED/);
  assert.doesNotMatch(src, /p\.get\('names', \['NO EXERCISE'/);
});

for (const name of ['constantinople-ships-over-hill', 'diomede-tomorrow-island']) {
  test(`${name}: history brief passes retention, visual and opening checks`, () => {
    const b = load(name);
    assert.deepEqual(checkBriefRetention(b), []);
    assert.deepEqual(checkVisual(b), []);
    assert.deepEqual(checkOpening(b), []);
  });
}

test('make-habit asks Blender for the run and climb sets a brief uses', () => {
  const sh = fs.readFileSync(new URL("../make-habit.sh", import.meta.url), 'utf8');
  assert.match(sh, /--sets "\$SETS"/);
  assert.match(sh, /"run","climb"/);
});

test('figure.py strides: a run covers more ground than a walk, a climb two treads a cycle', () => {
  const run = spawnSync('python3', ['-c', [
    'import sys; sys.path.insert(0, "tools/comic-history")',
    'import figure as F',
    'print(F.stride_length("steady"), F.stride_length("steady", "run"), F.stride_length("steady", "climb"), 2 * F.STAIRS["tread"] * F.STAIRS["sx"])',
  ].join('\n')], { encoding: 'utf8' });
  if (run.status !== 0 && /No module named/.test(run.stderr)) return;   // no PIL/numpy here
  assert.equal(run.status, 0, run.stderr);
  const [walk, jog, climb, two] = run.stdout.trim().split(/\s+/).map(Number);
  assert.ok(jog > walk);
  assert.equal(climb, two);
});
