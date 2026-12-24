import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const films = fs.readdirSync(path.join(root, 'examples', 'scene3d'));
const hasPython = spawnSync('python3', ['-c', '1']).status === 0;

// story.py is pure Python, so the timeline can be checked without Blender.
const CHECK = `
import json, sys
sys.path.insert(0, 'tools/scene3d')
import base as B
story = B.module(sys.argv[1], 'story')
shots = story.SHOTS
bad = []
if shots[0]['t'][0] != 0 or shots[-1]['t'][1] != story.DUR:
    bad.append('shots do not cover the film')
bad += ['gap before shot %d' % i for i in range(1, len(shots)) if shots[i - 1]['t'][1] != shots[i]['t'][0]]
bad += ['captions overlap at %s' % a[0] for a, b in zip(story.CAPTIONS, story.CAPTIONS[1:]) if a[1] > b[0]]
keys = {'x', 'y', 'walk', 'phase', 'run', 'crouch', 'arm', 'tilt', 'head', 'flip'}
for i in range(B.frame_count(story)):
    for who in (story.actor, story.shadow):
        s = who(i / B.FPS)
        if keys - set(s) or s['head'] not in ('calm', 'tired', 'happy', 'shocked'):
            bad.append('bad pose at frame %d' % i)
            break
print(json.dumps({'bad': bad[:5], 'plates': sum(B.needs_plate(story, s) for s in shots),
                  'full': sum(B.is_full(story, i / B.FPS) for i in range(B.frame_count(story)))}))
`;

test('scene3d: mỗi phim có story, set, sound và dòng thời gian liền mạch', { skip: !hasPython }, () => {
  assert.ok(films.length >= 1);
  for (const film of films) {
    const dir = path.join('examples', 'scene3d', film);
    for (const f of ['story.py', 'set.py', 'sound.py']) assert.ok(fs.existsSync(path.join(root, dir, f)), `${dir}/${f}`);
    const out = JSON.parse(execFileSync('python3', ['-B', '-c', CHECK, dir], { cwd: root, encoding: 'utf8' }));
    assert.deepEqual(out.bad, [], film);
  }
});

test('scene3d: chỉ những giây bối cảnh động mới render cả khung', { skip: !hasPython }, () => {
  const out = JSON.parse(execFileSync('python3', ['-B', '-c', CHECK, 'examples/scene3d/cai-bong-den-muon'],
    { cwd: root, encoding: 'utf8' }));
  assert.equal(out.full, 47);
  assert.equal(out.plates, 10);
});

test('scene3d: tài liệu được trỏ tới, và bản không có brief không được gọi là bản giao', () => {
  const read = (f) => fs.readFileSync(path.join(root, f), 'utf8');
  assert.ok(read('AGENTS.md').includes('docs/scene3d.md'));
  assert.ok(Buffer.byteLength(read('AGENTS.md')) < 8192);
  const run = read('tools/scene3d/run.py');
  for (const gate of ['brief-gate.mjs', 'render-check.py']) assert.ok(run.includes(gate), gate);
  assert.ok(run.includes("'-thu'"));
});
