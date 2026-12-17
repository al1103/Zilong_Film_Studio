import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { checkBriefRetention, checkHabit, rulesFor, GENRES } from '../tools/retention-rules.mjs';
import { scoreMeasurements } from '../tools/qa-video.mjs';

const brief = JSON.parse(fs.readFileSync(new URL('../examples/comic-history/brisk-walk-11-min-100-days.json', import.meta.url), 'utf8'));

test('habit is an opt-in genre with its own length band', () => {
  assert.ok(GENRES.includes('habit'));
  assert.equal(rulesFor('habit').habit.required, true);
  assert.equal(rulesFor('challenge').habit.required, false);
  assert.deepEqual(rulesFor('habit').length.seconds, [15, 25]);
  assert.deepEqual(rulesFor('history').length.seconds, [43, 65]);
});

test('the 11-minute walk brief passes the habit checks', () => {
  assert.deepEqual(checkBriefRetention(brief), []);
});

test('too many words, days going back and a missing last day are caught', () => {
  const b = structuredClone(brief);
  b.habit.shots[3].text = 'YOU WILL BE OUT OF BREATH';
  b.habit.shots[12].day = 5;
  b.habit.shots = b.habit.shots.filter((shot) => !(shot.day >= 100));
  const issues = checkHabit(b, rulesFor('habit').habit).join(' ');
  assert.match(issues, /has 6 words/);
  assert.match(issues, /backwards/);
  assert.match(issues, /reach day 100/);
});

test('QA scores a habit video without speech or silence', () => {
  const m = { hasAudio: true, loudnessLufs: -14, avgLuma: 85, blackSegments: [], freezeSegments: [], speechStart: 0, duration: 21, width: 1080, height: 1920 };
  const r = scoreMeasurements(m, brief, { genre: 'habit', style: 'habit' });
  assert.equal(r.scores.story, 10);
  assert.equal(r.scores.length, 10);
  assert.equal(r.scores.speech, undefined);
  assert.equal(r.scores.silence, undefined);
});
