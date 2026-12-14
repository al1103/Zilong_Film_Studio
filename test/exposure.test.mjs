import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, rmSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { MAX_GAMMA, TARGET_LUMA, exposureGamma } from '../tools/exposure.mjs';
import { measureVideo, scoreMeasurements } from '../tools/qa-video.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

test('exposure gamma lifts dark renders and leaves bright ones alone', () => {
  assert.equal(exposureGamma(80), 1);
  assert.equal(exposureGamma(TARGET_LUMA), 1);
  assert.equal(exposureGamma(Number.NaN), 1);
  const g = exposureGamma(28);
  assert.ok(g > 1.2 && g <= MAX_GAMMA);
  // The solved gamma maps the mean (above video black) onto the target.
  const lifted = 16 + 219 * ((28 - 16) / 219) ** (1 / g);
  assert.ok(Math.abs(lifted - TARGET_LUMA) < 0.5);
  assert.equal(exposureGamma(10), MAX_GAMMA);
});

test('grade.sh brings a dark render into the rubric brightness band', () => {
  const dir = mkdtempSync(path.join(os.tmpdir(), 'opuscraft-exposure-'));
  try {
    const frames = path.join(dir, 'frames');
    mkdirSync(frames);
    const make = spawnSync('ffmpeg', ['-nostdin', '-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'color=c=0x101418:s=270x480:r=30:d=2',
      '-vf', 'drawbox=x=60:y=200:w=150:h=80:color=0x3a4450:t=fill,noise=alls=6:allf=t', '-q:v', '3', path.join(frames, 'element-%03d.jpeg')], { encoding: 'utf8' });
    assert.equal(make.status, 0, make.stderr);
    const run = (exposure) => {
      const out = path.join(dir, `out-${exposure}.mp4`);
      const r = spawnSync('bash', [path.join(ROOT, 'grade.sh'), path.join(frames, 'element-%03d.jpeg'), out],
        { encoding: 'utf8', env: { ...process.env, STYLE: 'dark-keynote', EXPOSURE: exposure } });
      assert.equal(r.status, 0, r.stderr);
      return measureVideo(out);
    };
    const dark = run('off');
    const lifted = run('auto');
    assert.ok(lifted.avgLuma > dark.avgLuma + 5, `exposure should lift the clip: ${dark.avgLuma} -> ${lifted.avgLuma}`);
    assert.ok(lifted.avgLuma >= 35 && lifted.avgLuma <= 90, `got ${lifted.avgLuma}`);
    assert.ok(scoreMeasurements(lifted).scores.brightness >= 8);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
