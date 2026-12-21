#!/usr/bin/env node
// tools/blocky/queue.mjs — which blocky briefs may render on GitHub (.github/workflows/blocky-render.yml).
//   node tools/blocky/queue.mjs matrix [brief ...]   -> {"include":[{"brief","name"}]} for the approved ones
//   node tools/blocky/queue.mjs check  [brief ...]   -> one line per brief: ok / why not
//   node tools/blocky/queue.mjs preview [brief ...]  -> matrix of valid briefs, approval not needed
//     (.github/workflows/blocky-preview.yml: look sheets for the reviewer, from render-queue/blocky-preview.txt)
// With no briefs it reads render-queue/blocky.txt (one path per line, # comments).
// A brief renders only when <brief minus .json>.approval.md is committed and says "Kết luận: DUYỆT"
// (the video-approver agent writes it after video-reviewer scored the preview), so nothing unapproved
// ever spends runner time.
import { existsSync, readFileSync } from 'node:fs';

const [cmd = 'check', ...args] = process.argv.slice(2);
const QUEUE = 'render-queue/blocky.txt';
const PREVIEW_QUEUE = 'render-queue/blocky-preview.txt';

export function readQueue(path = QUEUE) {
  if (!existsSync(path)) return [];
  return readFileSync(path, 'utf8').split('\n').map((l) => l.replace(/#.*/, '').trim()).filter(Boolean);
}

export function approvalPath(brief) {
  return brief.replace(/\.json$/, '') + '.approval.md';
}

export function status(brief, { approval = true } = {}) {
  if (!/^[\w./-]+\.json$/.test(brief)) return { ok: false, why: 'đường dẫn lạ' };
  if (!existsSync(brief)) return { ok: false, why: 'không có brief' };
  const b = JSON.parse(readFileSync(brief, 'utf8'));
  if (!['town', 'counter'].includes(b.format || 'town')) return { ok: false, why: `format "${b.format}" không phải truyện khối` };
  if (!/^[a-z0-9-]+$/.test(b.name || '')) return { ok: false, why: 'name phải là chữ thường, số, gạch nối' };
  if (!approval) return { ok: true, name: b.name };
  const ap = approvalPath(brief);
  if (!existsSync(ap)) return { ok: false, why: `chưa duyệt (thiếu ${ap})`, name: b.name };
  if (!/Kết luận:\s*\**\s*DUYỆT/i.test(readFileSync(ap, 'utf8'))) return { ok: false, why: `${ap} không ghi "Kết luận: DUYỆT"`, name: b.name };
  return { ok: true, name: b.name };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const briefs = args.length ? args : readQueue(cmd === 'preview' ? PREVIEW_QUEUE : QUEUE);
  const rows = briefs.map((brief) => ({ brief, ...status(brief, { approval: cmd !== 'preview' }) }));
  if (cmd === 'matrix' || cmd === 'preview') {
    for (const r of rows) if (!r.ok) console.error(`[queue] bỏ qua ${r.brief}: ${r.why}`);
    console.log(JSON.stringify({ include: rows.filter((r) => r.ok).map(({ brief, name }) => ({ brief, name })) }));
  } else {
    for (const r of rows) console.log(`${r.ok ? '✓' : '✗'} ${r.brief}${r.ok ? '' : ` — ${r.why}`}`);
    process.exitCode = rows.every((r) => r.ok) ? 0 : 1;
  }
}
