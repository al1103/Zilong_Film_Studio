import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { checkVariety, lookOf } from '../tools/variety-check.mjs';

const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'render-check-'));
const cache = path.join(dir, 'cache');
function film(name, source) {
  const file = path.join(dir, name);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  const run = spawnSync('ffmpeg', ['-v', 'error', '-y', '-f', 'lavfi', '-i', source, '-t', '12', '-pix_fmt', 'yuv420p', file], { encoding: 'utf8' });
  assert.equal(run.status, 0, run.stderr);
  return file;
}
const check = (video, library) => spawnSync('python3', ['tools/render-check.py', video, '--library', library], { encoding: 'utf8', env: { ...process.env, RENDER_CHECK_CACHE: cache } });
// cellular automata: every frame differs from every other; two seeds differ from each other
const moving = (seed) => `life=s=108x192:r=10:ratio=0.3:seed=${seed}:mold=10:life_color=white:death_color=#c04030,scale=540:960:flags=neighbor`;

test('a film that keeps moving passes; a held picture, a loop and a second copy are stopped', () => {
  const lib = path.join(dir, 'lib');
  fs.mkdirSync(lib);
  const fresh = film('fresh.mp4', moving(1));
  const ok = check(fresh, lib);
  assert.equal(ok.status, 0, ok.stdout + ok.stderr);
  assert.match(ok.stdout, /bản sao +không đo/);

  const held = check(film('held.mp4', 'color=c=#335577:s=540x960:r=10'), lib);
  assert.equal(held.status, 1);
  assert.match(held.stdout, /✗ đứng yên/);

  const two = film('two.mp4', moving(7));
  const five = path.join(dir, 'five.mp4');
  const looped = path.join(dir, 'loop.mp4');
  spawnSync('ffmpeg', ['-v', 'error', '-y', '-i', two, '-t', '5', '-pix_fmt', 'yuv420p', five]);
  spawnSync('ffmpeg', ['-v', 'error', '-y', '-stream_loop', '2', '-i', five, '-c', 'copy', looped]);
  assert.match(check(looped, lib).stdout, /✗ lặp trong video/);

  fs.copyFileSync(fresh, path.join(lib, 'older-video.mp4'));
  const copy = check(fresh, lib);
  assert.equal(copy.status, 1);
  assert.match(copy.stdout, /✗ bản sao +giống nhất 100% với older-video\.mp4/);
  // another cut of the same film is not a copy of it
  fs.renameSync(path.join(lib, 'older-video.mp4'), path.join(lib, 'fresh-no-voice.mp4'));
  assert.equal(check(fresh, lib).status, 0);
  // nor is its own small draft
  fs.renameSync(path.join(lib, 'fresh-no-voice.mp4'), path.join(lib, 'fresh-draft.mp4'));
  assert.equal(check(fresh, lib).status, 0);
});

test('every build script checks the file it made', () => {
  for (const f of fs.readdirSync('.').filter((x) => /^make.*\.sh$/.test(x) && x !== 'make-title.sh')) {
    assert.match(fs.readFileSync(f, 'utf8'), /tools\/render-check\.py/, f);
  }
  assert.match(fs.readFileSync('make-title.sh', 'utf8'), /make-brief\.sh/);
});

test('a 100-day video may not reuse the last street or day tracker, and JS and Python pick the same look', () => {
  const brief = (name, extra = {}) => ({ name, habit: { daily: '10-minute jog', days: 100, shots: [{ scene: 'body3d', set: 'lung' }], ...extra } });
  const last = { name: 'old', ...lookOf(brief('old', { place: 'park', tracker: 'ring' })), kind: 'x', sets: [], seq: [], scenes: [], changes: [] };
  const issues = checkVariety(brief('new', { place: 'park', tracker: 'ring' }), { log: [last] }).join(' ');
  assert.match(issues, /Same place "park"/);
  assert.match(issues, /Same tracker "ring"/);
  assert.doesNotMatch(checkVariety(brief('new', { place: 'river', tracker: 'path' }), { log: [last] }).join(' '), /Same (place|tracker)/);
  for (const name of ['jogging-100-days', 'stairs-100-days', 'a']) {
    const py = spawnSync('python3', ['-c', `import sys; sys.path.insert(0, "tools/comic-history"); import backdrop as b; print(*b.pick_look({"name": "${name}"})[:2])`], { encoding: 'utf8' });
    assert.equal(py.stdout.trim(), Object.values(lookOf({ name })).join(' '), py.stderr);
  }
});
