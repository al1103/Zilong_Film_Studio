import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { test } from 'node:test';
import { measureCached, measureVideo, scoreMeasurements } from '../tools/qa-video.mjs';

test('silent, dark video fails audio and brightness', () => {
  const result = scoreMeasurements({ hasAudio: false, avgLuma: 9, blackSegments: [], freezeSegments: [] });
  assert.equal(result.pass, false);
  assert.deepEqual(result.failing.sort(), ['audio', 'brightness', 'hook']);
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

test('hook needs the voice within a second and a moving opening', () => {
  const base = { hasAudio: true, loudnessLufs: -14, avgLuma: 50, blackSegments: [], freezeSegments: [] };
  assert.equal(scoreMeasurements({ ...base, speechStart: 0.3 }).scores.hook, 10);
  assert.ok(scoreMeasurements({ ...base, speechStart: 2.5 }).scores.hook < 8);
  assert.ok(scoreMeasurements({ ...base, speechStart: 0.2, freezeSegments: [{ start: 0, end: 2, duration: 2 }] }).scores.hook < 8);
});

test('with a brief, story and speech rate are scored', () => {
  const beats = ['hook', 'reveal', 'reveal', 'reveal', 'twist', 'reveal', 'payoff'].map((role) => ({ role, narration: 'one two three four five six seven eight nine ten.' }));
  beats[0].narration = 'Why did three hundred men stop an empire?';
  beats[6].narration = 'one two three four five six seven eight. Three hundred men held an empire.';
  const words = beats.reduce((sum, beat) => sum + beat.narration.split(' ').length, 0);
  const m = { hasAudio: true, loudnessLufs: -14, speechStart: 0.2, avgLuma: 50, blackSegments: [], freezeSegments: [], duration: (words / 190) * 60 };
  const good = scoreMeasurements(m, { beats });
  assert.equal(good.scores.story, 10, good.notes.story);
  assert.equal(good.scores.speech, 10, good.notes.speech);
  const slow = scoreMeasurements({ ...m, duration: (words / 100) * 60 }, { beats });
  assert.ok(slow.scores.speech < 8);
});

test('paper styles are scored against their own brightness band', async () => {
  const { scoreMeasurements: score, brightnessBand } = await import('../tools/qa-video.mjs');
  const m = { hasAudio: true, loudnessLufs: -14, avgLuma: 167, blackSegments: [], freezeSegments: [] };
  assert.deepEqual(brightnessBand('comic-history'), [120, 190]);
  assert.ok(score(m, { style: 'comic-history' }).scores.brightness >= 9.9);
  assert.ok(score(m, null, { style: 'comic-history' }).scores.brightness >= 9.9);
  assert.ok(score(m).scores.brightness < 1, 'a cream page is too bright for the night styles');
  assert.ok(score({ ...m, avgLuma: 60 }, { brief: { style: 'comic-history' } }).scores.brightness < 8);
});

test('Shorts lessons: length band, phone layout and publishing kit are scored', () => {
  const m = { hasAudio: true, loudnessLufs: -14, speechStart: 0.2, avgLuma: 160, blackSegments: [], freezeSegments: [], duration: 50 };
  const ok = scoreMeasurements(m, null, {
    style: 'comic-history',
    layout: { issues: [], smallestTextPx: 44 },
    kit: { srt: true, text: true, thumbnails: 3, problems: [] },
  });
  assert.equal(ok.scores.length, 10);
  assert.equal(ok.scores.layout, 10);
  assert.equal(ok.scores.kit, 10);
  assert.equal(ok.pass, true, JSON.stringify(ok));

  const bad = scoreMeasurements({ ...m, duration: 95 }, null, {
    style: 'comic-history',
    layout: { issues: [{ kind: 'bottom', text: 'a' }, { kind: 'right', text: 'b' }, { kind: 'small', text: 'c' }] },
    kit: { srt: false, text: true, thumbnails: 1, problems: ['thumbnail 1 repeats the title'] },
  });
  assert.equal(bad.scores.length, 0);
  assert.equal(bad.scores.layout, 5);
  assert.ok(bad.scores.kit < 4);
  assert.deepEqual(bad.failing.sort(), ['kit', 'layout', 'length']);
  assert.equal(scoreMeasurements(m, null, {}).scores.length, undefined, 'no length band for styles without one');
});

test('the length band follows the genre: a 95 s story is fine, a 95 s history video is not', () => {
  const m = { hasAudio: true, loudnessLufs: -14, speechStart: 0.2, avgLuma: 160, blackSegments: [], freezeSegments: [], duration: 95 };
  assert.equal(scoreMeasurements(m, null, { style: 'comic-history' }).scores.length, 0);
  assert.equal(scoreMeasurements(m, null, { style: 'comic-history', genre: 'story' }).scores.length, 10);
  assert.equal(scoreMeasurements(m, { genre: 'story', beats: [] }, { style: 'comic-history' }).scores.length, 10);
});

test('picture layer: long still frames and puppets too small at feed size lower the visual score', () => {
  const m = { hasAudio: true, loudnessLufs: -14, speechStart: 0.2, avgLuma: 160, blackSegments: [], freezeSegments: [], duration: 50 };
  const ok = scoreMeasurements(m, null, { style: 'comic-history', layout: { issues: [], smallestTextPx: 44, smallestPuppetPx: 300 } });
  assert.equal(ok.scores.visual, 10);
  assert.match(ok.notes.visual, /100px tall at feed size/);
  const bad = scoreMeasurements({ ...m, freezeSegments: [{ start: 10, end: 14.5, duration: 4.5 }] }, null,
    { style: 'comic-history', layout: { issues: [], smallestTextPx: 44, smallestPuppetPx: 120 } });
  assert.equal(bad.scores.visual, 6);
  assert.match(bad.notes.visual, /still for 4.5s at 10.0s/);
  assert.equal(scoreMeasurements(m, null, {}).scores.visual, undefined, 'no picture check without a comic brief or layout');
});

test('the fast brightness pass agrees with the full frame, and a measured file is not decoded twice', { skip: spawnSync('ffmpeg', ['-version']).status !== 0 }, () => {
  const directory = mkdtempSync(path.join(os.tmpdir(), 'opuscraft-qa-cache-'));
  try {
    const file = path.join(directory, 'clip.mp4');
    const dir = path.join(directory, 'cache');
    const make = (source) => assert.equal(spawnSync('ffmpeg', ['-v', 'error', '-y', '-f', 'lavfi', '-i', source, '-pix_fmt', 'yuv420p', file]).status, 0);
    make('testsrc2=s=540x960:d=1');
    const measured = measureCached(file, { dir });
    const full = spawnSync('ffmpeg', ['-hide_banner', '-i', file, '-vf', 'signalstats,metadata=print:key=lavfi.signalstats.YAVG', '-f', 'null', '-'], { encoding: 'utf8' }).stderr;
    const lumas = [...full.matchAll(/YAVG=([0-9.]+)/g)].map((m) => Number(m[1]));
    assert.ok(Math.abs(measured.avgLuma - lumas.reduce((a, b) => a + b, 0) / lumas.length) < 0.15);
    const [entry] = readdirSync(dir);
    writeFileSync(path.join(dir, entry), JSON.stringify({ ...measured, avgLuma: 1 }));
    assert.equal(measureCached(file, { dir }).avgLuma, 1, 'read from the cache');
    assert.notEqual(measureCached(file, { dir, fresh: true }).avgLuma, 1, '--fresh measures again');
    make('color=c=gray:s=540x960:d=1');
    assert.notEqual(measureCached(file, { dir }).avgLuma, measured.avgLuma, 'a new render under the same name is a new file');
  } finally {
    rmSync(directory, { recursive: true, force: true });
  }
});
