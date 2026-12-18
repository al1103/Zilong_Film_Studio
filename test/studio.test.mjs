import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { ORDER, loadStudio, profileFor, intake, readyAgents, recordGate, renderMarkdown } from '../tools/studio.mjs';
import { GENRES } from '../tools/retention-rules.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const studio = loadStudio();
const read = (p) => JSON.parse(fs.readFileSync(path.join(root, p), 'utf8'));
const report = { done: 'xong', measure: 'đo', blocked: 'không' };

test('mỗi thể loại của repo có một hồ sơ studio', () => {
  for (const g of GENRES) assert.ok(profileFor({ genre: g }), g);
  assert.equal(profileFor({ brief: read('examples/roblox/last-jump.json') }), 'roblox');
  assert.equal(profileFor({ brief: read('examples/longform/emu-war.json') }), 'longform');
  assert.equal(profileFor({ brief: read('examples/comic-history/pheasant-island-page.json') }), 'history');
  assert.throws(() => profileFor({ genre: 'cooking' }), /chưa có hồ sơ/);
});

test('mỗi agent A0–A10 và đạo diễn có file agent, và gọi đúng tên', () => {
  const names = ['studio-director', ...ORDER.map((a) => studio.agents[a].name)];
  for (const n of names) {
    const file = path.join(root, '.claude/agents', `${n}.md`);
    const text = fs.readFileSync(file, 'utf8');
    assert.match(text, new RegExp(`^---\\nname: ${n}\\n`), n);
    assert.match(text, /\ndescription: .+\n/, n);
  }
  const director = fs.readFileSync(path.join(root, '.claude/agents/studio-director.md'), 'utf8');
  for (const n of names.slice(1)) assert.ok(director.includes(n), `đạo diễn nhắc tới ${n}`);
  assert.ok(director.includes('video-reviewer') && director.includes('video-approver'));
});

test('hồ sơ đủ trường, cổng có checklist, pipeline trỏ tới script có thật', () => {
  for (const [id, p] of Object.entries(studio.profiles)) {
    for (const k of ['label', 'dimension', 'frame', 'length', 'rhythm', 'voice', 'structure', 'packaging', 'a0']) assert.ok(p[k] !== undefined, `${id}.${k}`);
    assert.ok(p.dimension.allowed.includes(p.dimension.default), id);
    if (p.pipeline) {
      const script = p.pipeline.match(/(make-[a-z]+\.sh)/)[1];
      assert.ok(fs.existsSync(path.join(root, script)), `${id}: ${script}`);
    }
  }
  for (const a of ORDER) assert.ok(studio.gates[a].length >= 2, a);
});

test('A2 chờ A0 và A1; A0 và A1 chạy song song', () => {
  const s = intake({ name: 'x', genre: 'history' });
  assert.deepEqual(readyAgents(s), ['A0', 'A1']);
  assert.throws(() => recordGate(s, 'A2', 'pass', report), /chờ cổng A0, A1/);
  recordGate(s, 'A1', 'pass', report);
  assert.deepEqual(readyAgents(s), ['A0']);
  recordGate(s, 'A0', 'pass', report);
  assert.deepEqual(readyAgents(s), ['A2']);
});

test('truyện hư cấu bỏ A0, trừ khi brief có sự thật thật', () => {
  assert.equal(intake({ genre: 'story' }).gates.A0.status, 'skipped');
  assert.equal(intake({ brief: { genre: 'story', studio: { realFacts: true } } }).gates.A0.status, 'open');
});

test('chiều hình ngoài hồ sơ bị chặn; look 3d chọn 3D', () => {
  assert.throws(() => intake({ genre: 'habit', dimension: '2d' }), /chỉ cho 3d/);
  assert.equal(intake({ brief: { genre: 'explainer', comic: { look: '3d' } } }).dimension, '3d');
});

test('báo cáo cổng phải đủ 3 dòng', () => {
  const s = intake({ genre: 'history' });
  assert.throws(() => recordGate(s, 'A1', 'pass', { done: 'x' }), /3 dòng/);
});

test('trượt thì trả về đúng agent, mở lại các agent sau nó, quá 3 vòng thì đạo diễn tự quyết', () => {
  const s = intake({ genre: 'habit' });
  for (const a of ORDER) recordGate(s, a, 'pass', report);
  recordGate(s, 'A10', 'fail', { ...report, to: 'A5' });
  assert.equal(s.gates.A5.status, 'fail');
  assert.equal(s.gates.A8.status, 'open');
  assert.equal(s.gates.A3.status, 'pass');
  assert.equal(s.gates.A10.status, 'fail');
  assert.deepEqual(readyAgents(s), ['A5']);
  recordGate(s, 'A5', 'fail', report);
  assert.equal(s.needsOwner, null);
  recordGate(s, 'A5', 'fail', report);
  assert.equal(s.needsOwner, null);
  assert.match(s.directorDecides, /3 vòng/);
  assert.match(renderMarkdown(s), /Đạo diễn tự quyết/);
  assert.doesNotMatch(renderMarkdown(s), /Cần chủ repo quyết/);
});

test('afterMaxRounds "owner" vẫn dừng hỏi chủ repo khi cấu hình đặt thế', () => {
  const s = intake({ genre: 'habit' });
  for (const a of ORDER) recordGate(s, a, 'pass', report);
  for (let i = 0; i < 3; i += 1) recordGate(s, 'A5', 'fail', report, undefined, { maxFixRounds: 3, afterMaxRounds: 'owner' });
  assert.match(s.needsOwner, /3 vòng/);
});

test('hồ sơ chưa có khuôn dựng thì cần chủ repo quyết ngay từ đầu', () => {
  assert.match(intake({ profile: 'product-ad' }).needsOwner, /chủ repo/);
});
