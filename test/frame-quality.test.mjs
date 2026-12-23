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

test('frame-quality: a 4x upscaled clean frame is not "compression blocks", real 8x8 blocks still are', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'fq-up-'));
  execFileSync('python3', ['-c', `
import sys
import numpy as np
from PIL import Image, ImageDraw
d = sys.argv[1]
# a flat-shaded "render" at 480x270 (soft-edged shapes), drawn up 4x like the Blink previews
im = Image.new('RGB', (480, 270), (200, 215, 225))
dr = ImageDraw.Draw(im)
for k in range(14):
    x, y = 17 + k * 31, 30 + (k * 37) % 180
    dr.ellipse([x, y, x + 45, y + 60], fill=(60 + k * 12, 120, 200 - k * 9))
    dr.rectangle([x + 5, y + 70, x + 33, y + 95], fill=(230, 160 - k * 5, 80))
a = np.asarray(im).astype(np.float32) + np.random.default_rng(2).normal(0, 6, (270, 480, 1))   # EEVEE sample noise
Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((1920, 1080), Image.BICUBIC).save(d + '/shot-01.png')
# real codec blocks: 8x8 tiles of flat grey on the codec grid
rng = np.random.default_rng(1)
t = np.kron(rng.integers(60, 200, (135, 240)), np.ones((8, 8))) + rng.normal(0, 2, (1080, 1920))   # a little grain inside
Image.fromarray(np.clip(t, 0, 255).astype(np.uint8)).convert('RGB').save(d + '/shot-02.png')
`, dir]);
  const out = path.join(dir, 'q.json');
  execFileSync('python3', [TOOL, dir, '--width', '1920', '--height', '1080', '--json', out]);
  const rows = JSON.parse(fs.readFileSync(out, 'utf8')).rows;
  assert.ok(!rows[0].flags.some((f) => f.startsWith('compression blocks')), rows[0].flags.join('; '));
  assert.ok(rows[1].flags.some((f) => f.startsWith('compression blocks')), rows[1].flags.join('; '));
  fs.rmSync(dir, { recursive: true });
});

test('frame-quality on a video: same numbers from the cache, flagged frames kept as full-size PNGs', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'fq-video-'));
  const file = path.join(dir, 'v.mp4');
  execFileSync('ffmpeg', ['-v', 'error', '-f', 'lavfi', '-i', 'color=c=gray:s=270x480:d=1:r=10', '-f', 'lavfi', '-i', 'testsrc2=s=270x480:d=1:r=10', '-filter_complex', '[0:v][1:v]concat=n=2:v=1[v]', '-map', '[v]', '-pix_fmt', 'yuv420p', file]);
  const env = { ...process.env, FRAME_QUALITY_CACHE: path.join(dir, 'cache') };
  const run = (name) => {
    execFileSync('python3', [TOOL, file, '--width', '270', '--height', '480', '--json', path.join(dir, name)], { env });
    return JSON.parse(fs.readFileSync(path.join(dir, name), 'utf8'));
  };
  const first = run('a.json');
  assert.equal(first.frames, 4);
  assert.match(first.rows[0].flags.join(' '), /blank or solid/);
  assert.ok(fs.existsSync(first.rows[0].file), 'the reviewer can open the flagged frame');
  assert.deepEqual(run('b.json'), first);
  assert.equal(fs.readdirSync(path.join(dir, 'cache')).length, 1);
  fs.rmSync(dir, { recursive: true });
});
