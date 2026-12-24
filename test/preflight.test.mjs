import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import { frameKey } from '../tools/frame-key.mjs';
import { scoreMeasurements } from '../tools/qa-video.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const read = (f) => fs.readFileSync(path.join(root, f), 'utf8');
const python = (code) => spawnSync(process.env.PYTHON || 'python3', ['-c', code], { cwd: root, encoding: 'utf8' });

test('preflight: chỉ chấm những gì không cần video, và bắt chữ quá nhỏ', () => {
  const m = { duration: 50, width: 1080, height: 1920, hasAudio: false };
  const layout = { issues: [], smallestTextPx: 60 };
  const ok = scoreMeasurements(m, null, { preflight: true, layout, style: 'comic-history' });
  for (const key of ['audio', 'brightness', 'pacing', 'hook']) assert.ok(!(key in ok.scores), key);
  assert.ok(ok.pass, JSON.stringify(ok.notes));
  const small = scoreMeasurements(m, null, { preflight: true, layout: { issues: [], smallestTextPx: 12 } });
  assert.ok(small.failing.includes('text'));
});

test('preflight: kit chưa có thumbnail không bị trừ, chữ thumbnail sai vẫn bị bắt', () => {
  const m = { duration: 50, width: 1080, height: 1920, hasAudio: false };
  const kit = { srt: true, text: true, thumbnails: 0, problems: [] };
  assert.equal(scoreMeasurements(m, null, { preflight: true, kit }).scores.kit, 10);
  const bad = scoreMeasurements(m, null, { preflight: true, kit: { ...kit, problems: ['a', 'b'] } });
  assert.ok(bad.failing.includes('kit'));
});

test('make-comic: kiểm sớm đứng trước lần dựng đủ, make-collage kiểm chính sách trước khi dựng', () => {
  const comic = read('make-comic.sh');
  assert.ok(comic.indexOf('\npreflight "$WORK/look/timeline.json"') > 0);
  assert.ok(comic.indexOf('\npreflight "$WORK/look/timeline.json"') < comic.indexOf('"$WORK" --missing'));
  const collage = read('make-collage.sh');
  assert.ok(collage.indexOf('--text-only') > 0 && collage.indexOf('--text-only') < collage.indexOf('rm -rf "$WORK/look" "$WORK/frames"'));
});

test('frame-key: đổi tiêu đề, mô tả, tags thì giữ khung; đổi lời, thumbnail đầu, rối thì vẽ lại', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'key-'));
  const put = (name, data) => { const f = path.join(dir, name); fs.writeFileSync(f, JSON.stringify(data)); return f; };
  const chunks = put('chunks.json', [['a']]);
  const region = put('region.json', {});
  const puppets = path.join(dir, 'puppets');
  fs.mkdirSync(puppets);
  const brief = { comic: { panels: [] }, beats: [{ narration: 'a' }], publish: { title: 'x', thumbnails: [{ text: 'ONE' }] } };
  const key = (b) => frameKey(put('narrated.json', b), chunks, region, puppets, {});
  const first = key(brief);
  assert.equal(key({ ...brief, publish: { ...brief.publish, title: 'y', description: 'z', tags: ['t'] } }), first);
  assert.notEqual(key({ ...brief, beats: [{ narration: 'b' }] }), first);
  assert.notEqual(key({ ...brief, publish: { ...brief.publish, thumbnails: [{ text: 'TWO' }] } }), first);
  fs.writeFileSync(path.join(puppets, 'a.png'), 'x');
  assert.notEqual(key(brief), first);
});

test('audio: boxsum cho đúng kết quả của np.convolve same', { skip: python('import numpy').status !== 0 }, () => {
  const run = python(`
import sys, numpy as np
sys.path.insert(0, 'tools/comic-history')
import audio
x = np.random.default_rng(1).random(5000)
for w in (1, 2, 7, 960, 4800):
    assert np.allclose(audio.boxsum(x, w), np.convolve(x, np.ones(w), 'same')), w
assert audio.fast_length(2419056) == 2430000
`);
  assert.equal(run.status, 0, run.stderr);
});
