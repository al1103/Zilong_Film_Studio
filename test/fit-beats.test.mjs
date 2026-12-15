import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { test } from 'node:test';
import { FIT_MIN_SECONDS, NARRATION_LEAD, fitBeatToNarration, fitsBeats, narrationGaps, scaleBeatEvents } from '../src/briefVideoUtils.js';
import { scoreMeasurements } from '../tools/qa-video.mjs';

const emu = JSON.parse(readFileSync('examples/longform/emu-war.json', 'utf8'));

test('long-form briefs fit beats to their narration; others keep the grid unless asked', () => {
  assert.equal(fitsBeats(emu), true);
  assert.equal(fitsBeats({ genre: 'history' }), false);
  assert.equal(fitsBeats({ genre: 'history', fitBeats: true }), true);
  assert.equal(fitsBeats({ genre: 'longform', fitBeats: false }), false);
});

test('a fitted beat lasts lead + speech + about a second, and its events scale with it', () => {
  const beat = {
    durationSeconds: 25,
    events: [
      { do: 'slip', at: 12.5, until: 24.6 },
      { do: 'puppet', at: 0, then: [{ at: 10, act: 'cheer' }] },
    ],
  };
  const fitted = fitBeatToNarration(beat, 25, 11.75, { fps: 30 });
  assert.ok(Math.abs(fitted.durationSeconds - (NARRATION_LEAD + 11.75 + 1)) < 1 / 30 + 1e-9);
  const k = fitted.durationSeconds / 25;
  assert.ok(Math.abs(fitted.events[0].at - 12.5 * k) < 0.001);
  assert.ok(Math.abs(fitted.events[0].until - 24.6 * k) < 0.001);
  assert.ok(Math.abs(fitted.events[1].then[0].at - 10 * k) < 0.001);
  assert.equal(beat.events[0].at, 12.5, 'the brief itself is not changed');
});

test('a short line still gets the minimum length; a held beat keeps its own', () => {
  assert.equal(fitBeatToNarration({ events: [] }, 8, 1.2).durationSeconds, FIT_MIN_SECONDS);
  assert.equal(fitBeatToNarration({ events: [], minSeconds: 6 }, 8, 1.2).durationSeconds, 6);
  assert.equal(fitBeatToNarration({ hold: true, events: [] }, 8, 1.2).durationSeconds, 8);
  assert.deepEqual(scaleBeatEvents([{ at: 2 }], 1), [{ at: 2 }]);
});

test('narration gaps: silence from one line to the next, held beats skipped', () => {
  const beats = [
    { durationSeconds: 10, narrationSeconds: 5 },
    { durationSeconds: 10, narrationSeconds: 9 },
    { durationSeconds: 6, narrationSeconds: 2, hold: true },
  ];
  const gaps = narrationGaps(beats);
  assert.equal(gaps.length, 1);
  assert.ok(Math.abs(gaps[0].seconds - 5) < 1e-6);
  assert.ok(Math.abs(gaps[0].start - (NARRATION_LEAD + 5)) < 1e-6);
});

test('qa-video fails a narrated film with silences over 3 seconds', () => {
  const m = { hasAudio: true, loudnessLufs: -14, avgLuma: 150, duration: 50, speechStart: 0.2, blackSegments: [], freezeSegments: [] };
  const line = 'one two three four five six seven eight nine ten eleven twelve';
  const script = (dur) => ({
    genre: 'longform',
    beats: [
      { role: 'hook', narration: line, durationSeconds: dur, narrationSeconds: 4 },
      { role: 'reveal', narration: line, durationSeconds: dur, narrationSeconds: 4 },
      { role: 'payoff', narration: line, durationSeconds: dur, narrationSeconds: 4 },
    ],
  });
  const silent = scoreMeasurements(m, script(25), { genre: 'longform', style: 'comic-history' });
  assert.equal(silent.scores.silence, 6);
  assert.ok(silent.failing.includes('silence'));
  assert.match(silent.notes.silence, /2 silent gap/);
  const tight = scoreMeasurements(m, script(5.25), { genre: 'longform', style: 'comic-history' });
  assert.equal(tight.scores.silence, 10);
  assert.match(tight.notes.silence, /180 words per minute while talking/);
});

test('the Emu War brief carries two hooked parts', () => {
  const { at, tease, opener } = emu.parts;
  assert.ok(at > 0 && at < emu.beats.length);
  assert.equal(opener.role, 'hook');
  assert.ok(opener.narration.split(/\s+/).length <= 12);
  assert.ok(tease.narration.length > 0);
  const dir = mkdtempSync(path.join(os.tmpdir(), 'parts-'));
  try {
    const run = spawnSync('python3', ['tools/comic-history/parts.py', 'briefs', 'examples/longform/emu-war.json', dir], { encoding: 'utf8' });
    assert.equal(run.status, 0, run.stderr);
    for (const key of ['tease', 'opener']) {
      const mini = JSON.parse(readFileSync(path.join(dir, `${key}.json`), 'utf8'));
      assert.equal(mini.beats.length, 1);
      assert.equal(mini.parts, undefined);
      assert.deepEqual(mini.comic, emu.comic);
    }
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('a part of a split film may hold no twist and has its own length band', async () => {
  const { checkBriefRetention, rulesFor } = await import('../tools/retention-rules.mjs');
  const part1 = { ...emu, part: 1, beats: emu.beats.slice(0, emu.parts.at).concat([emu.parts.tease]) };
  assert.ok(!checkBriefRetention(part1).some((issue) => /twist/.test(issue)));
  assert.ok(checkBriefRetention({ ...part1, part: undefined }).some((issue) => /twist/.test(issue)));
  assert.deepEqual(rulesFor('longform').parts.length.seconds, [120, 900]);
  const m = { hasAudio: true, loudnessLufs: -14, avgLuma: 150, duration: 215, speechStart: 0.2, blackSegments: [], freezeSegments: [] };
  assert.equal(scoreMeasurements(m, part1, { style: 'comic-history' }).scores.length, 10);
  assert.ok(scoreMeasurements(m, { ...part1, part: undefined }, { style: 'comic-history' }).scores.length < 8);
});

test('a part is not held to the whole film\'s required scene types', async () => {
  const { checkScenes } = await import('../tools/retention-rules.mjs');
  const part2 = { ...emu, part: 2, beats: [emu.parts.opener].concat(emu.beats.slice(emu.parts.at)) };
  assert.deepEqual(checkScenes(part2), []);
  assert.ok(checkScenes({ ...part2, part: undefined }).some((problem) => /at least once/.test(problem)));
});
