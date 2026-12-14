import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { test } from 'node:test';
import { measureVideo, scoreMeasurements } from '../tools/qa-video.mjs';

test('silent, dark video fails audio and brightness', () => {
  const result = scoreMeasurements({ hasAudio: false, avgLuma: 9, blackSegments: [], freezeSegments: [] });
  assert.equal(result.pass, false);
  assert.deepEqual(result.failing.sort(), ['audio', 'brightness']);
  assert.equal(result.scores.audio, 1);
});

test('well-lit narrated video with motion passes', () => {
  const result = scoreMeasurements({
    hasAudio: true, loudnessLufs: -14.3, avgLuma: 48,
    blackSegments: [{ start: 0, end: 0.3, duration: 0.3 }], freezeSegments: [{ start: 2, end: 3, duration: 1 }],
  });
  assert.equal(result.pass, true, JSON.stringify(result));
});

test('long black runs and still segments lower their scores', () => {
  const result = scoreMeasurements({
    hasAudio: true, loudnessLufs: -14, avgLuma: 50,
    blackSegments: [{ start: 0, end: 2.5, duration: 2.5 }],
    freezeSegments: [{ start: 1, end: 3, duration: 2 }, { start: 5, end: 7.5, duration: 2.5 }],
  });
  assert.ok(result.scores.brightness < 8);
  assert.ok(result.scores.pacing < 8);
});

test('measureVideo reads audio, luma and black runs from a real file', { skip: spawnSync('ffmpeg', ['-version']).status !== 0 }, () => {
  const directory = mkdtempSync(path.join(os.tmpdir(), 'opuscraft-qa-'));
  try {
    const file = path.join(directory, 'clip.mp4');
    const made = spawnSync('ffmpeg', ['-v', 'error', '-y',
      '-f', 'lavfi', '-i', 'color=c=black:s=160x90:d=1,format=yuv420p',
      '-f', 'lavfi', '-i', 'testsrc2=s=160x90:d=2',
      '-f', 'lavfi', '-i', 'sine=frequency=440:duration=3',
      '-filter_complex', '[0:v][1:v]concat=n=2:v=1[v]', '-map', '[v]', '-map', '2:a', '-shortest', file]);
    assert.equal(made.status, 0, String(made.stderr));
    const measured = measureVideo(file);
    assert.equal(measured.hasAudio, true);
    assert.ok(Number.isFinite(measured.loudnessLufs));
    assert.ok(measured.blackSegments.some((segment) => segment.start === 0 && segment.duration >= 0.9));
    assert.ok(measured.avgLuma > 10);
  } finally {
    rmSync(directory, { recursive: true, force: true });
  }
});
