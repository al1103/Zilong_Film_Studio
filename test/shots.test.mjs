import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { spawnSync } from 'node:child_process';
import { stageBrief } from '../tools/stage-brief.mjs';

const dir = new URL('../examples/drawn-stories/', import.meta.url);
const films = fs.readdirSync(dir).filter((f) => f.endsWith('.story.json'))
  .map((f) => stageBrief(JSON.parse(fs.readFileSync(new URL(f, dir), 'utf8'))).brief);

test('a drawn film is cut into several shot sizes, never the same framing twice in a row', () => {
  for (const film of films) {
    const all = film.beats.flatMap((b) => b.camera.shots);
    assert.ok(new Set(all.map((s) => s.size)).size >= 3, `${film.name}: at least three sizes`);
    assert.ok(film.beats[0].camera.shots.some((s) => s.size === 'close' && s.at <= 2.1), `${film.name}: a face fills the screen early`);
    all.slice(1).forEach((s, i) => assert.ok(!(s.size === all[i].size && s.on === all[i].on && s.move === all[i].move), `${film.name}: shot ${i + 2} repeats`));
    film.beats.forEach((beat) => beat.camera.shots.forEach((s, k, list) => assert.ok(!k || s.at - list[k - 1].at >= 1.5, `${film.name}: a shot too short to read`)));
  }
});

const py = (code) => {
  const out = spawnSync('python3', ['-c', `import json,sys\nsys.path.insert(0,'tools/comic-history')\nimport shots\n${code}`], { encoding: 'utf8' });
  assert.equal(out.status, 0, out.stderr);
  return JSON.parse(out.stdout);
};

test('a close-up widens to keep a card whole, and stays inside the panel', () => {
  const [alone, carded] = py(`
head=(400,1100,800,1500)
a=shots.fit(head,[head],[],1.85,1242,2208,1080/1920)
b=shots.fit(head,[head],[(100,500,1100,700)],1.85,1242,2208,1080/1920)
print(json.dumps([a,b]))`);
  assert.ok(Math.abs(alone[2] - 2208 / 1.85) < 1, 'nothing in the way: the full close-up');
  assert.ok(carded[2] > alone[2]);
  const [cx, cy, h] = carded;
  const w = h * 1080 / 1920;
  assert.ok(cx - w / 2 >= -0.5 && cx + w / 2 <= 1242.5 && cy - h / 2 >= -0.5 && cy + h / 2 <= 2208.5);
  assert.ok(cx - w / 2 <= 100 && cx + w / 2 >= 1100, 'the card is inside the frame');
});
