import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';

const TOOL = path.resolve('tools/frame-quality.py');

function frames() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'fq-test-'));
  // shot-01: a solid grey card; shot-02: the same again; shot-03: a busy checkerboard with mid tones
  // (edges kept off the 8 px codec grid so they don't read as compression blocks).
  execFileSync('python3', ['-c', `
import sys
from PIL import Image, ImageDraw
d = sys.argv[1]
Image.new('RGB', (1080, 1920), (120, 120, 120)).save(d + '/shot-01.png')
Image.new('RGB', (1080, 1920), (120, 120, 120)).save(d + '/shot-02.png')
im = Image.new('RGB', (1080, 1920), (40, 60, 90))
dr = ImageDraw.Draw(im)
for y in range(0, 1920, 60):
    for x in range(0, 1080, 60):
        if (x // 60 + y // 60) % 2:
            dr.rectangle([x + 2, y, x + 61, y + 59], fill=(200, 170, 120))
im.save(d + '/shot-03.png')
`, dir]);
  return dir;
}

test('frame-quality flags blank, repeated and wrong-size frames and passes a busy one', () => {
  const dir = frames();
  const out = path.join(dir, 'q.json');
  execFileSync('python3', [TOOL, dir, '--json', out]);
  const rows = JSON.parse(fs.readFileSync(out, 'utf8')).rows;
  assert.equal(rows.length, 3);
  assert.ok(rows[0].flags.some((f) => f.startsWith('blank')), rows[0].flags.join('; '));
  assert.ok(rows[1].flags.some((f) => f.startsWith('almost the same')), rows[1].flags.join('; '));
  assert.deepEqual(rows[2].flags, []);
  execFileSync('python3', [TOOL, path.join(dir, 'shot-03.png'), '--width', '720', '--height', '1280', '--json', out]);
  assert.ok(JSON.parse(fs.readFileSync(out, 'utf8')).rows[0].flags[0].startsWith('size 1080x1920'));
});
