#!/usr/bin/env node
// Checks a video-approver verdict file against the preview it approved
// (docs/video-approver.md). The approver agent writes <work>/approval.md with
//   Kết luận: DUYỆT | TỪ CHỐI
//   preview-sha256: <hash of the preview frames>
// and make-habit.sh treats a DUYỆT whose hash matches the current preview as the
// look approval (in place of LOOK_APPROVED=1). A re-rendered preview changes the
// hash, so an old approval never covers new frames.
//
//   node tools/approval-check.mjs --hash PREVIEW_DIR      print the hash to write
//   node tools/approval-check.mjs APPROVAL.md PREVIEW_DIR  exit 0 approved, 1 rejected, 2 missing or stale
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const FRAME = /^(shot-\d+\.png|sheet\.jpg)$/;

export function previewHash(dir) {
  const files = fs.readdirSync(dir).filter((f) => FRAME.test(f)).sort();
  if (!files.length) throw new Error(`no shot-NN.png or sheet.jpg in ${dir}`);
  const h = crypto.createHash('sha256');
  for (const f of files) {
    h.update(f + '\0');
    h.update(fs.readFileSync(path.join(dir, f)));
  }
  return h.digest('hex');
}

export function checkApproval(text, hash) {
  const verdict = /^\s*Kết luận:\s*(DUYỆT|TỪ CHỐI)\b/m.exec(text)?.[1];
  const stamped = /^\s*preview-sha256:\s*([0-9a-f]{64})\s*$/m.exec(text)?.[1];
  if (!verdict) return { ok: false, code: 2, reason: 'no "Kết luận: DUYỆT | TỪ CHỐI" line' };
  if (verdict === 'TỪ CHỐI') return { ok: false, code: 1, reason: 'approver rejected this preview' };
  if (!stamped) return { ok: false, code: 2, reason: 'no preview-sha256 line' };
  if (stamped !== hash) return { ok: false, code: 2, reason: 'approval is for an older preview (hash differs)' };
  return { ok: true, code: 0, reason: 'approved' };
}

function main(argv) {
  if (argv[0] === '--hash' && argv[1]) {
    console.log(previewHash(argv[1]));
    return 0;
  }
  const [file, dir] = argv;
  if (!file || !dir) {
    console.error('usage: approval-check.mjs --hash PREVIEW_DIR | APPROVAL.md PREVIEW_DIR');
    return 2;
  }
  if (!fs.existsSync(file)) {
    console.error(`no approval file: ${file}`);
    return 2;
  }
  const r = checkApproval(fs.readFileSync(file, 'utf8'), previewHash(dir));
  (r.ok ? console.log : console.error)(`${path.basename(file)}: ${r.reason}`);
  return r.code;
}

if (process.argv[1] && fileURLToPath(import.meta.url) === path.resolve(process.argv[1])) {
  process.exitCode = main(process.argv.slice(2));
}
