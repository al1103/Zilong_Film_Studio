import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, readdirSync, rmSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

test('writes independent Craft and Lemo pick reports without rendering', () => {
  const temp = mkdtempSync(path.join(os.tmpdir(), 'dual-style-pick-'));
  const craftOut = path.join(temp, 'craft.md');
  const lemoOut = path.join(temp, 'lemo.md');
  const result = spawnSync(process.execPath, [
    path.join(ROOT, 'tools/pick-dual-style.mjs'),
    '--script', 'shotcraft/scripts/shazam.json',
    '--top', '2',
    '--craft-out', craftOut,
    '--lemo-out', lemoOut,
  ], { cwd: ROOT, encoding: 'utf8' });

  try {
    assert.equal(result.status, 0, result.stderr || result.stdout);
    const craft = readFileSync(craftOut, 'utf8');
    const lemo = readFileSync(lemoOut, 'utf8');

    assert.match(craft, /# STYLE PICK — shazam/);
    assert.match(lemo, /# LEMO STYLE PICK — shazam/);
    assert.match(craft, /01-hook/);
    assert.match(lemo, /01-hook/);
    assert.match(craft, /150 style/);
    assert.match(lemo, /99 styles/);
    assert.deepEqual(readdirSync(temp).sort(), ['craft.md', 'lemo.md']);
  } finally {
    rmSync(temp, { recursive: true, force: true });
  }
});
