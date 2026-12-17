import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { checkArc, rulesFor } from '../tools/retention-rules.mjs';
import { scoreMeasurements } from '../tools/qa-video.mjs';

const read = (name) => JSON.parse(fs.readFileSync(new URL(`../examples/comic-history/${name}.json`, import.meta.url), 'utf8'));
const body = read('body-change-100-days');

test('the story arc is required for habit and challenge Shorts only', () => {
  assert.equal(rulesFor('habit').arc.required, true);
  assert.equal(rulesFor('challenge').arc.required, true);
  assert.equal(rulesFor('history').arc.required, false);
});

test('the body-change brief has a struggle, a late turn and an ending that loops', () => {
  assert.deepEqual(checkArc(body), []);
});

test('the first 11-minute walk brief counts right but tells no story', () => {
  const issues = checkArc(read('brisk-walk-11-min-100-days')).join(' ');
  assert.match(issues, /Struggle: the last hard moment/);
  assert.match(issues, /Turn: .* move it to 55%–78%/);
  assert.match(issues, /Ending: the last shot should loop back/);
  assert.match(issues, /4 body views in a row from shot 11/);
});

test('inside views with no walker moment before them are caught', () => {
  const b = structuredClone(body);
  b.habit.shots.splice(0, 1);
  b.habit.shots.unshift({ text: '11 MINUTES?', tone: 'pain', scene: 'vessel', day: 1 });
  assert.doesNotMatch(checkArc(b).join(' '), /follows no walker shot/);   // an opening on the result, then the rewind
  b.habit.shots[1].rewind = false;
  assert.match(checkArc(b).join(' '), /shot 1 .* follows no walker shot/);
});

test('QA fails the arc area when one piece is missing', () => {
  const b = structuredClone(body);
  b.habit.shots[b.habit.shots.length - 1].text = 'NEW YOU.';
  const m = { duration: 21, hasAudio: true, loudnessLufs: -14, avgLuma: 90, width: 1080, height: 1920 };
  const good = scoreMeasurements(m, body, { genre: 'habit', style: 'habit' });
  const bad = scoreMeasurements(m, b, { genre: 'habit', style: 'habit' });
  assert.equal(good.scores?.arc ?? good.arc, 10);
  assert.ok((bad.scores?.arc ?? bad.arc) < 8);
});
