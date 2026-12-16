import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { test } from 'node:test';
import { checkOpening, checkOpeningFrames, loadRetentionRules } from '../tools/retention-rules.mjs';
import { readKit, scoreMeasurements } from '../tools/qa-video.mjs';

const base = { hasAudio: true, loudnessLufs: -14, speechStart: 0.1, avgLuma: 160, blackSegments: [], freezeSegments: [], duration: 50, width: 1080, height: 1920 };
const bright = { luma0: 185, luma1: 190, motionStart: 16, motionSecond: 16 };
const comicBrief = (beat0 = {}, hook = { text: 'Outnumbered. Still won.' }) => ({
  genre: 'history',
  comic: { hook, sides: {} },
  beats: [{ role: 'hook', narration: 'Why?', camera: { enter: 'punch' }, ...beat0 }, { role: 'payoff', narration: 'Because.' }],
});

test('the rules file carries the opening thresholds and a prompt rule about frame 0', () => {
  const rules = loadRetentionRules();
  assert.equal(rules.opening.frameZeroMinLuma, 100);
  assert.equal(rules.opening.hookMaxWords, 5);
  assert.ok(rules.promptRules.some((rule) => /Frame 0/.test(rule)));
});

test('checkOpening: a comic Short must open inside its panel with a short hook card', () => {
  assert.deepEqual(checkOpening(comicBrief()), []);
  assert.match(checkOpening(comicBrief({ camera: { enter: 'page' } })).join(' '), /enters with "page"/);
  assert.match(checkOpening(comicBrief({}, false)).join(' '), /hook is off/);
  assert.match(checkOpening(comicBrief({}, 'The day a small army beat a huge one')).join(' '), /has 9 words/);
  assert.deepEqual(checkOpening({ ...comicBrief({ camera: { enter: 'page' } }), format: 'long' }), [], 'long films keep their page turns');
  assert.deepEqual(checkOpening({ beats: [{ role: 'hook', narration: 'x' }] }), [], 'not a comic brief');
});

test('checkOpeningFrames: dark, fading in or still openings are flagged; landscape is skipped', () => {
  assert.deepEqual(checkOpeningFrames({ ...base, opening: bright }), []);
  const thermopylae = checkOpeningFrames({ ...base, opening: { luma0: 71, luma1: 80, motionStart: 3.8, motionSecond: 11.7 } });
  assert.equal(thermopylae.length, 3);
  assert.match(thermopylae.join(' '), /frame 0 is dark/);
  assert.match(checkOpeningFrames({ ...base, opening: { luma0: 120, luma1: 194, motionStart: 9, motionSecond: 30 } }).join(' '), /fades in/);
  assert.deepEqual(checkOpeningFrames({ ...base, width: 1920, height: 1080, opening: { luma0: 10, luma1: 10, motionStart: 0, motionSecond: 0 } }), []);
});

test('the opening score: the old Cannae film fails, the new opening passes', () => {
  const oldCannae = scoreMeasurements({ ...base, opening: { luma0: 190, luma1: 192, motionStart: 2.3, motionSecond: 40 } },
    comicBrief({ camera: { enter: 'page' } }, undefined), { style: 'comic-history', kit: { srt: true, text: true, thumbnails: 3, problems: [], srtStart: 0.25 } });
  assert.equal(oldCannae.scores.opening, 1);
  assert.ok(oldCannae.failing.includes('opening'));

  const fresh = scoreMeasurements({ ...base, opening: bright }, comicBrief(), {
    style: 'comic-history',
    layout: { issues: [], smallestTextPx: 44, opening: { hook: 'OUTNUMBERED. STILL WON.', hookTextPx: 96, enter: 'punch', captionStart: 0 } },
    kit: { srt: true, text: true, thumbnails: 3, problems: [], srtStart: 0 },
  });
  assert.equal(fresh.scores.opening, 10);
  assert.match(fresh.notes.opening, /hook card "OUTNUMBERED. STILL WON." 96px/);
  assert.equal(fresh.scores.layout, 10, 'opening issues are scored once, under opening');

  const layoutIssue = scoreMeasurements({ ...base, opening: bright }, null, { layout: { issues: [{ kind: 'opening', text: 'no hook card on frame 0' }] } });
  assert.equal(layoutIssue.scores.opening, 7);
  assert.equal(scoreMeasurements({ ...base, width: 1920, height: 1080, opening: { luma0: 10, luma1: 10, motionStart: 0, motionSecond: 0 } }).scores.opening, undefined);
});

test('readKit reports when the .srt starts', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'opuscraft-kit-'));
  try {
    const kitBase = path.join(dir, 'film');
    fs.writeFileSync(`${kitBase}.srt`, '1\n00:00:00,250 --> 00:00:01,800\nHello\n');
    assert.equal(readKit(kitBase).srtStart, 0.25);
    fs.writeFileSync(`${kitBase}.srt`, '1\n00:00:00,000 --> 00:00:01,800\nHello\n');
    assert.equal(readKit(kitBase).srtStart, 0);
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
});
