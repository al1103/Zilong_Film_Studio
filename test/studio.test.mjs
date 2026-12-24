import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import { spawnSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { JUDGES, ORDER, agentPrompt, loadStudio, profileFor, intake, readyAgents, recordGate, renderMarkdown, rulesOf } from '../tools/studio.mjs';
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
    const text = fs.readFileSync(file, 'utf8').replace(/\r\n/g, '\n');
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

test('format town và counter có hồ sơ riêng, dựng bằng make-blocky.sh (không rơi về make-comic.sh)', () => {
  for (const [file, id] of [['examples/town/ghe-cua-ba.json', 'town'], ['examples/counter/bin-chuong-1.json', 'counter']]) {
    const s = intake({ brief: read(file) });
    assert.equal(s.profile, id);
    assert.match(s.pipeline, /make-blocky\.sh/);
    assert.equal(s.dimension, '3d');
  }
  assert.equal(profileFor({ genre: 'story' }), 'story', 'genre story vẫn là truyện 2D');
});

test('mỗi agent được chỉ đúng file luật cần đọc, và file có thật', () => {
  for (const id of Object.keys(studio.profiles)) {
    const s = intake({ profile: id });
    for (const a of [...ORDER, ...JUDGES]) {
      for (const f of rulesOf(s, a)) assert.ok(fs.existsSync(path.join(root, f)), `${id} ${a}: ${f}`);
    }
  }
  const s = intake({ genre: 'history' });
  assert.deepEqual(rulesOf(s, 'A2'), ['docs/rules/lich-su.md', 'docs/rules/noi-dung.md']);
  assert.deepEqual(rulesOf(s, 'A7'), ['docs/rules/giao-file.md'], 'khâu tiếng không phải đọc luật lịch sử');
});

test('prompt in đề bài trọn vẹn cho công cụ không gọi được agent theo tên', () => {
  const s = intake({ name: 'x', genre: 'history', title: 'Trận thử' });
  const a0 = agentPrompt(s, 'A0', 'out/studio/x');
  assert.match(a0, /studio-a0-facts/);
  assert.match(a0, /docs\/rules\/lich-su\.md/);
  assert.match(a0, /- \[ \] /);
  assert.ok(a0.includes(path.resolve('out/studio/x')));
  assert.doesNotMatch(a0, /^description:/m, 'không kèm phần khai báo của Claude Code');
  assert.throws(() => agentPrompt(s, 'A2', '.'), /chờ cổng A0, A1/);
  assert.throws(() => agentPrompt(s, 'A99', '.'), /Không có agent/);
  recordGate(s, 'A0', 'fail', { ...report, blocked: 'thiếu nguồn năm 1866' });
  assert.match(agentPrompt(s, 'A0', '.'), /Lần trượt gần nhất[\s\S]*thiếu nguồn năm 1866/);
  assert.match(agentPrompt(s, 'video-approver', '.'), /Cổng cứng/);
});

// Phần nạp vào mọi phiên và mọi agent con phải gọn: 39 KB trước 23/12, giờ khoảng 5 KB. Thêm luật chi tiết vào docs/rules/.
test('luật luôn nạp (AGENTS.md + CLAUDE.md) dưới 8 KB, và mọi file nó trỏ tới có thật', () => {
  const core = fs.readFileSync(path.join(root, 'AGENTS.md'), 'utf8');
  const size = Buffer.byteLength(core) + fs.statSync(path.join(root, 'CLAUDE.md')).size;
  assert.ok(size < 8192, `${size} byte: chuyển phần chi tiết sang docs/rules/`);
  for (const f of ['CLAUDE.md', 'CODEBUDDY.md']) assert.match(fs.readFileSync(path.join(root, f), 'utf8'), /^@AGENTS\.md\r?$/m, f);
  for (const [, f] of core.matchAll(/`((?:docs|tools|shotcraft)\/[\w./-]+\.\w+)`/g)) assert.ok(fs.existsSync(path.join(root, f)), f);
  for (const f of fs.readdirSync(path.join(root, 'docs/rules'))) assert.ok(core.includes(`docs/rules/${f}`), `AGENTS.md phải trỏ tới docs/rules/${f}`);
});

test('A2 không đạt khi mạch truyện của brief mới trượt; brief cũ vẫn qua', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'studio-gate-'));
  const run = (...args) => spawnSync('node', ['tools/studio.mjs', ...args], { encoding: 'utf8', cwd: root });
  assert.equal(run('intake', dir, '--genre', 'story').status, 0);
  const three = ['--done', 'xong', '--measure', 'đo', '--blocked', 'không'];
  assert.equal(run('gate', dir, 'A1', 'pass', ...three).status, 0);
  const brief = path.join(dir, 'b.json');
  fs.writeFileSync(brief, JSON.stringify({ ...read('examples/town/chai-nhua.json'), name: 'truyen-moi' }));
  const loose = run('gate', dir, 'A2', 'pass', ...three, '--brief', brief);
  assert.equal(loose.status, 1);
  assert.match(loose.stderr, /mạch truyện trượt/);
  assert.equal(run('gate', dir, 'A2', 'pass', ...three, '--brief', 'examples/town/chai-nhua.json').status, 0);
});
