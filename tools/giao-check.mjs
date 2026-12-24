#!/usr/bin/env node
// giao-check.mjs — bước cuối trước khi nói "xong" (chủ repo 24/12: "model khác đọc là hiểu phải qua các bước như thế",
// docs/quy-trinh.md). Kiểm bộ file giao của MỘT video đã dựng; mọi make-*.sh của khuôn dựng video tự gọi ở cuối.
//
//   node tools/giao-check.mjs VIDEO.mp4 [--brief BRIEF.json]
//
// Thoát 0: đủ. Thoát 1: thiếu hoặc trượt, in ra từng mục. Thoát 2: gọi sai.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { factsProblems } from './brief-gate.mjs';
import { isLegacy } from './retention-rules.mjs';
import { loadOriginality, rememberDelivery } from './sameness.mjs';

export const MAX_BYTES = 100 * 1000 * 1000;

const read = (file) => (fs.existsSync(file) ? fs.readFileSync(file, 'utf8') : '');

export function deliveryProblems(video, briefPath) {
  if (!fs.existsSync(video)) return [`Không có file video: ${video}`];
  const issues = [];
  const file = path.basename(video);
  const base = video.replace(/\.mp4$/, '').replace(/-no-voice$/, '');
  if (!/-no-voice\.mp4$/.test(video) && fs.existsSync(`${base}-no-voice.mp4`)) {
    issues.push(`${file} là bản có giọng máy: giao ${path.basename(base)}-no-voice.mp4.`);
  }
  const size = fs.statSync(video).size;
  if (size >= MAX_BYTES) issues.push(`${file} nặng ${(size / 1e6).toFixed(0)} MB: phải dưới 100 MB.`);
  for (const suffix of ['.srt', '.kit.md', '-thumb-1.png', '-thumb-2.png', '-thumb-3.png']) {
    const f = base + suffix;
    if (!fs.existsSync(f) || !fs.statSync(f).size) issues.push(`Thiếu ${path.basename(f)}.`);
  }
  // the report names the file it judged, so a report left over from another render does not count
  if (!read(`${base}.render-check.md`).includes(`${file}: ĐẠT`)) issues.push(`Chưa có kết quả ĐẠT của tools/render-check.py cho ${file}.`);
  if (!/: (PASS|WARN)\b/.test(read(`${base}.policy.md`))) issues.push('Chưa qua tools/policy-check.mjs (thiếu .policy.md hoặc FAIL).');
  if (briefPath) {
    const brief = JSON.parse(fs.readFileSync(briefPath, 'utf8'));
    if (!isLegacy(brief)) issues.push(...factsProblems(brief, briefPath));
  }
  return issues;
}

// What only the channel owner can add, and what a YouTube reviewer looks for in an AI-made video (opuscraft.config.json
// "originality"). A reminder, never a block: with ownerTake "require" the story gate blocks earlier.
export function ownerReminders(briefPath, config = loadOriginality()) {
  if (!config.ownerTake) return [];
  const take = briefPath ? String(JSON.parse(fs.readFileSync(briefPath, 'utf8')).publish?.take || '').trim() : '';
  return [
    'Trước khi đăng, việc chỉ chủ kênh làm được: tự thu giọng theo .srt (không đăng bản giọng máy).',
    take ? `Nhớ nói góc riêng của bạn: "${take}"` : 'Thêm một câu ý kiến hoặc trải nghiệm của chính bạn vào lời thu (và vào "publish.take" nếu muốn lưu).',
  ];
}

function main(argv) {
  const args = argv.slice(2);
  const i = args.indexOf('--brief');
  const brief = i >= 0 ? args.splice(i, 2)[1] : undefined;
  if (args.length !== 1) {
    console.error('Dùng: node tools/giao-check.mjs VIDEO.mp4 [--brief BRIEF.json]');
    return 2;
  }
  const issues = deliveryProblems(args[0], brief);
  if (!issues.length) {
    console.log(`[giao] đủ bộ giao: ${args[0]}`);
    console.log('[giao] máy không chấm được đẹp/hay: còn chấm 10 mục và so với video trước (docs/quy-trinh.md, bước 10).');
    for (const line of ownerReminders(brief)) console.log(`[giao] ${line}`);
    const slot = brief && rememberDelivery(JSON.parse(fs.readFileSync(brief, 'utf8')));
    if (slot) console.log(`[giao] đã ghi vào sổ channel-log/. Đăng sớm nhất ngày ${slot.publishAfter} (giãn đăng theo "originality.pace").`);
    return 0;
  }
  console.error(`[giao] CHƯA GIAO ĐƯỢC: ${args[0]}`);
  for (const issue of issues) console.error(`  - ${issue}`);
  return 1;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try { process.exitCode = main(process.argv); } catch (error) { console.error(`[giao] không kiểm được: ${error.message}`); process.exitCode = 2; }
}
