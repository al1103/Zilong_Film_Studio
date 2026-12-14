import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { keyStills, sequenceEntry, sequenceFrameIndex, shotScriptFor } from '../src/blenderShots.js';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const SHOTS = JSON.parse(fs.readFileSync(path.join(ROOT, 'renderers/blender-shots.json'), 'utf8'));

test('every beat of the Dien Bien Phu short has a shot script that exists', () => {
  const script = JSON.parse(fs.readFileSync(path.join(ROOT, 'shotcraft/scripts/dien-bien-phu-short.json'), 'utf8'));
  for (const beat of script.beats) {
    const file = shotScriptFor(SHOTS, 'dien-bien-phu-short', beat.id);
    assert.ok(file, `no shot for ${beat.id}`);
    assert.ok(fs.existsSync(path.join(ROOT, file)), `${file} is missing`);
  }
  for (const file of SHOTS.shared) assert.ok(fs.existsSync(path.join(ROOT, file)), `${file} is missing`);
});

test('beats of other scripts have no shot and keep the still renderer', () => {
  assert.equal(shotScriptFor(SHOTS, 'some-other-script', '01-mo-man-13-3'), null);
  assert.equal(shotScriptFor(SHOTS, 'dien-bien-phu-short', 'unknown-beat'), null);
});

test('sequenceEntry keeps rendered frames in numeric order and ignores other files', () => {
  const entry = sequenceEntry('assets/beat-01', ['frame-0010.png', 'frame-0002.png', 'still-0001.png', '.complete', 'frame-0001.png'], 30);
  assert.deepEqual(entry, { fps: 30, frames: ['assets/beat-01/frame-0001.png', 'assets/beat-01/frame-0002.png', 'assets/beat-01/frame-0010.png'] });
  assert.throws(() => sequenceEntry('assets/beat-02', ['still-0001.png'], 30));
});

test('a shot longer than its beat plays through to its last frame', () => {
  assert.equal(sequenceFrameIndex(90, 0, 75, 30, 30), 0);
  assert.equal(sequenceFrameIndex(90, 74, 75, 30, 30), 89);
  const mid = sequenceFrameIndex(90, 37, 75, 30, 30);
  assert.ok(mid > 37 && mid < 89);
});

test('a shot shorter than its beat plays at its own speed and holds the last frame', () => {
  assert.equal(sequenceFrameIndex(90, 30, 150, 30, 30), 30);
  assert.equal(sequenceFrameIndex(90, 120, 150, 30, 30), 89);
  assert.equal(sequenceFrameIndex(90, 30, 300, 30, 60), 15);
  assert.equal(sequenceFrameIndex(1, 40, 75, 30, 30), 0);
});

test('keyStills picks the first, middle and last frame', () => {
  const frames = Array.from({ length: 90 }, (_, i) => `f${i}`);
  assert.deepEqual(keyStills(frames), ['f0', 'f45', 'f89']);
});

test('a stretched take spreads over the whole beat instead of holding its last frame', () => {
  // 90 frames over a 180-frame beat: half speed, and the last frame lands on the beat's end
  assert.equal(sequenceFrameIndex(90, 0, 180, 30, 30, 'stretch'), 0);
  assert.equal(sequenceFrameIndex(90, 90, 180, 30, 30, 'stretch'), 45);
  assert.equal(sequenceFrameIndex(90, 179, 180, 30, 30, 'stretch'), 89);
  // the natural fit holds the last frame from frame 89 on
  assert.equal(sequenceFrameIndex(90, 120, 180, 30, 30), 89);
});
