// Giữ bộ luật sạch (chủ repo 24/12: "loại bỏ luật cũ thừa thãi cải tiến luật mới"): luật đã bỏ không quay lại, link không
// gãy, và mặc định ghi trong văn bản khớp với cấu hình máy đọc. Cách thêm, bỏ luật: docs/rules/lam-viec.md.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const read = (f) => fs.readFileSync(path.join(root, f), 'utf8').replace(/\r\n/g, '\n');
const json = (f) => JSON.parse(read(f));
const list = (dir) => fs.readdirSync(path.join(root, dir)).filter((f) => f.endsWith('.md')).map((f) => `${dir}/${f}`);

// docs/references/ và docs/superpowers/ là tài liệu nền, không phải luật.
const LAW = ['AGENTS.md', 'CLAUDE.md', 'CODEBUDDY.md', 'README.md', ...list('docs'), ...list('docs/rules'), ...list('.claude/agents')];

// [cụm từ của luật đã bỏ, luật đang áp dụng]
const RETIRED = [
  [/lặp về ngày 1|kết về ngày 1|quay vòng\*{0,2} về ngày 1/i, 'không kết vòng (23/12)'],
  [/khung cuối khớp( |\n\s*)khung đầu/i, 'khung cuối là hình mới (23/12)'],
  [/loop về (vật|hook)|câu chốt quay( |\n\s*)về hook/i, 'câu kết là chi tiết mới (23/12)'],
  [/brief có hook[^|\n]*câu hỏi kết/i, 'câu kết không phải câu hỏi (ending.question: false)'],
  [/giọng đọc theo `narration` \+ nhạc nền/i, 'file giao không giọng, không nhạc (18/12)'],
  [/look page \(mặc định\)|`paper` \(mặc định/i, 'lịch sử dọc mặc định là collage (23/12)'],
  [/match cut\)?;? .*giữ trục máy(?!" trước đây)/i, 'đã bỏ khỏi code (24/12)'],
];

test('luật đã bỏ không quay lại trong tài liệu, agent và hồ sơ studio', () => {
  for (const f of [...LAW, 'shotcraft/studio-profiles.json']) {
    const text = read(f);
    for (const [old, now] of RETIRED) assert.doesNotMatch(text, old, `${f}: luật cũ, nay là "${now}"`);
  }
});

test('mọi link và đường dẫn trong bộ luật đều có thật', () => {
  const missing = [];
  for (const f of LAW) {
    const text = read(f);
    for (const [, link] of text.matchAll(/\]\(([^)#\s]+)(?:#[^)]*)?\)/g)) {
      if (!/^(https?:|mailto:)/.test(link) && !fs.existsSync(path.join(root, path.dirname(f), link))) missing.push(`${f} -> ${link}`);
    }
    for (const [, p] of text.matchAll(/`((?:tools|docs|shotcraft|examples|test)\/[\w./-]+\.\w+)`/g)) {
      if (!fs.existsSync(path.join(root, p))) missing.push(`${f} -> ${p}`);
    }
  }
  assert.deepEqual(missing, []);
});

test('mặc định viết trong luật khớp với cấu hình', () => {
  const config = json('opuscraft.config.json');
  const rules = json('shotcraft/retention-rules.json');
  const profiles = json('shotcraft/studio-profiles.json').profiles;
  const look = config.comic.historyLook;
  assert.match(read('docs/rules/lich-su.md'), new RegExp(`\\| \`${look}\` \\| \\*\\*mặc định`));
  assert.match(profiles.history.dimension.note, new RegExp(`look ${look} \\(mặc định`));
  assert.equal(rules.ending.loop, false);
  assert.equal(rules.ending.question, false);
  assert.ok(!config.delivery.audio.includes('music') && config.delivery.voice === false);
  const { emptyMean } = rules.picture.habit;
  assert.match(read('docs/output-rubric.md'), new RegExp(`\\(\`habit\`\\) \\|.*\\| ${emptyMean} \\|`));
});

test('mỗi khuôn dừng chờ duyệt đều nhận approval.md, không buộc phải dùng LOOK_APPROVED=1', () => {
  for (const f of ['make-habit.sh', 'make-blocky.sh', 'make-blink.sh']) assert.match(read(f), /tools\/approval-check\.mjs "\$\w+\/approval\.md" "\$\w+\/preview"/, f);
});

test('file luật gọn: mỗi file docs/rules/ dưới 9 KB', () => {
  for (const f of list('docs/rules')) {
    const size = Buffer.byteLength(read(f));
    assert.ok(size < 9216, `${f}: ${size} byte. Chuyển số đo, tên hàm, lịch sử sang tài liệu của công cụ (docs/rules/lam-viec.md)`);
  }
});
