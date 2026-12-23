import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';
import { factsProblems } from '../tools/brief-gate.mjs';
import { deliveryProblems } from '../tools/giao-check.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const read = (f) => fs.readFileSync(path.join(root, f), 'utf8');

test('quy trình: AGENTS.md trỏ tới, và mọi file nó nhắc đều có thật', () => {
  assert.ok(read('AGENTS.md').includes('docs/quy-trinh.md'));
  const named = read('docs/quy-trinh.md').match(/\b(?:tools|docs|shotcraft)\/[\w./-]+\.\w+|\bmake-[a-z]+\.sh/g);
  for (const f of new Set(named)) assert.ok(fs.existsSync(path.join(root, f)), `${f} không có`);
});

test('quy trình: mỗi khuôn dựng video vẫn gọi các cổng', () => {
  for (const script of ['make-comic.sh', 'make-habit.sh', 'make-collage.sh', 'make-blocky.sh', 'make-blink.sh', 'make-roblox.sh']) {
    const code = read(script);
    for (const gate of ['tools/brief-gate.mjs', 'tools/policy-check.mjs', 'tools/render-check.py', 'tools/giao-check.mjs']) {
      assert.ok(code.includes(gate), `${script} không còn gọi ${gate}`);
    }
  }
});

test('quy trình: brief sự thật phải có .facts.md, truyện hư cấu thì không', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'facts-'));
  const brief = path.join(dir, 'x.json');
  assert.equal(factsProblems({ genre: 'history' }, brief).length, 1);
  assert.deepEqual(factsProblems({ genre: 'story' }, brief), []);
  fs.writeFileSync(path.join(dir, 'x.facts.md'), 'nguồn');
  assert.deepEqual(factsProblems({ genre: 'history' }, brief), []);
});

test('giao-check: đủ bộ thì đạt; bản giọng máy, thiếu file hoặc báo cáo cũ thì chặn', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'giao-'));
  const put = (name, text = 'x') => fs.writeFileSync(path.join(dir, name), text);
  const video = path.join(dir, 'a-no-voice.mp4');
  for (const f of ['a-no-voice.mp4', 'a.mp4', 'a.srt', 'a.kit.md', 'a-thumb-1.png', 'a-thumb-2.png', 'a-thumb-3.png']) put(f);
  put('a.policy.md', 'a: PASS');
  put('a.render-check.md', 'a-no-voice.mp4: ĐẠT');
  assert.deepEqual(deliveryProblems(video), []);
  assert.match(deliveryProblems(path.join(dir, 'a.mp4')).join(' '), /giọng máy/);
  put('a.render-check.md', 'b.mp4: ĐẠT');
  put('a.policy.md', 'a: FAIL');
  fs.rmSync(path.join(dir, 'a.srt'));
  assert.equal(deliveryProblems(video).length, 3);
});
