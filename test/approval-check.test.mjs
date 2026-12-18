import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { previewHash, checkApproval } from '../tools/approval-check.mjs';

function preview() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'approval-'));
  fs.writeFileSync(path.join(dir, 'shot-01.png'), 'frame one');
  fs.writeFileSync(path.join(dir, 'shot-02.png'), 'frame two');
  fs.writeFileSync(path.join(dir, 'look.md'), 'not part of the hash');
  return dir;
}

test('an approval covers only the preview it was written for', () => {
  const dir = preview();
  const hash = previewHash(dir);
  const ok = `# Duyệt\nKết luận: DUYỆT\npreview-sha256: ${hash}\n`;
  assert.equal(checkApproval(ok, hash).code, 0);
  fs.writeFileSync(path.join(dir, 'look.md'), 'changed notes do not matter');
  assert.equal(previewHash(dir), hash);
  fs.writeFileSync(path.join(dir, 'shot-02.png'), 'frame two, re-rendered');
  const r = checkApproval(ok, previewHash(dir));
  assert.equal(r.code, 2);
  assert.match(r.reason, /older preview/);
});

test('a rejection or a file without a verdict never approves', () => {
  const hash = previewHash(preview());
  assert.equal(checkApproval(`Kết luận: TỪ CHỐI\npreview-sha256: ${hash}`, hash).code, 1);
  assert.equal(checkApproval(`preview-sha256: ${hash}`, hash).code, 2);
  assert.equal(checkApproval('Kết luận: DUYỆT', hash).code, 2);
});

test('make-habit takes a matching approval in place of LOOK_APPROVED', () => {
  const sh = fs.readFileSync(new URL('../make-habit.sh', import.meta.url), 'utf8');
  assert.match(sh, /approval-check\.mjs "\$WORK\/approval\.md" "\$WORK\/preview"/);
});
