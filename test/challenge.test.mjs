import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { checkBriefRetention, checkChallenge, checkVisual, rulesFor, promptRules, GENRES } from '../tools/retention-rules.mjs';
import { briefSchema, buildPrompt, toScript } from '../tools/title-to-brief.mjs';

const steps = JSON.parse(fs.readFileSync(new URL('../examples/comic-history/steps-100-days.json', import.meta.url), 'utf8'));

test('challenge is an opt-in genre; the default and other genres stay as they were', () => {
  assert.ok(GENRES.includes('challenge'));
  assert.equal(rulesFor('challenge').challenge.required, true);
  assert.equal(rulesFor('history').challenge.required, false);
  assert.equal(rulesFor('explainer').challenge.required, false);
  assert.deepEqual(rulesFor('challenge').length.seconds, [30, 60]);
  assert.deepEqual(rulesFor('history').length.seconds, [43, 65]);
  assert.ok(rulesFor('challenge').visual.mapChanges.includes('calendar'));
  assert.ok(promptRules(undefined, 'challenge').some((rule) => /milestone/i.test(rule)));
});

test('the 10,000 steps brief passes every brief check', () => {
  assert.deepEqual(checkBriefRetention(steps), []);
  assert.deepEqual(checkVisual(steps), []);
  assert.deepEqual(checkChallenge(steps), []);
});

test('a hook without the daily promise or the days is caught', () => {
  const b = structuredClone(steps);
  b.beats[0].narration = 'Walking is good for you. Here is why.';
  b.comic.hook = { text: 'Walk more' };
  const issues = checkChallenge(b).join(' ');
  assert.match(issues, /promise the daily action/);
  assert.match(issues, /length of the challenge/);
});

test('days going backwards, wrong milestones, no total and no calendar are caught', () => {
  const back = structuredClone(steps);
  back.beats[4].day = 50;
  assert.match(checkChallenge(back).join(' '), /goes back to day 50/);

  const one = structuredClone(steps);
  delete one.beats[2].milestone;
  assert.match(checkChallenge(one).join(' '), /Mark 2 to 4 milestone days/);

  const order = structuredClone(steps);
  order.beats[2].milestone = 100;
  order.beats[3].milestone = 30;
  const o = checkChallenge(order).join(' ');
  assert.match(o, /must come after milestone/);
  assert.match(o, /last milestone should be the last day/);

  const noTotal = structuredClone(steps);
  noTotal.beats.forEach((beat) => delete beat.total);
  assert.match(checkChallenge(noTotal).join(' '), /running total/);

  const noCal = structuredClone(steps);
  noCal.beats[2].events = noCal.beats[2].events.filter((e) => e.do !== 'calendar');
  assert.match(checkChallenge(noCal).join(' '), /add a "calendar" event/);

  const none = structuredClone(steps);
  delete none.challenge;
  assert.match(checkChallenge(none).join(' '), /challenge.daily/);
});

test('brief schema, prompt and toScript carry the challenge fields', () => {
  const schema = briefSchema(undefined, { genre: 'challenge' });
  assert.ok(schema.required.includes('challenge'));
  const beat = schema.properties.beats.items;
  for (const key of ['day', 'milestone', 'total', 'tone']) assert.ok(beat.required.includes(key), key);
  assert.ok(!briefSchema().required.includes('challenge'));
  assert.match(buildPrompt('10,000 steps a day for 100 days', { genre: 'challenge' }), /Genre: challenge/);
  const script = toScript('Plank for 30 days', {
    brief: { subject: 'data', archetype: 'explainer' },
    challenge: { daily: ' one minute plank ', days: 30 },
    beats: [{ role: 'hook', title: 'Day one', narration: 'One minute a day.', focus: [], categories: ['opening'], day: 1, milestone: 0, total: '', tone: 'neutral' },
      { role: 'payoff', title: 'Day thirty', narration: 'Thirty minutes.', focus: [], categories: ['outro'], day: 30, milestone: 30, total: '30 minutes', tone: 'reward' }],
  }, { genre: 'challenge' });
  assert.equal(script.genre, 'challenge');
  assert.deepEqual(script.challenge, { daily: 'one minute plank', days: 30 });
  assert.equal(script.beats[0].day, 1);
  assert.equal(script.beats[0].milestone, undefined);
  assert.equal(script.beats[0].tone, undefined);
  assert.equal(script.beats[1].milestone, 30);
  assert.equal(script.beats[1].total, '30 minutes');
  assert.equal(script.beats[1].tone, 'reward');
});

const walk = JSON.parse(fs.readFileSync(new URL('../examples/comic-history/steps-100-days-walk.json', import.meta.url), 'utf8'));
const figureSrc = fs.readFileSync(new URL('../tools/comic-history/figure.py', import.meta.url), 'utf8');

test('the walk version keeps the script and passes every brief check', () => {
  assert.notEqual(walk.name, steps.name);
  assert.deepEqual(walk.beats.map((b) => b.narration), steps.beats.map((b) => b.narration));
  assert.deepEqual(checkBriefRetention(walk), []);
  assert.deepEqual(checkVisual(walk), []);
  assert.deepEqual(checkChallenge(walk), []);
});

test('every beat of the walk version has moving shots the figure module can draw', () => {
  for (const [i, beat] of walk.beats.entries()) {
    const shots = beat.kinetic?.shots ?? [];
    assert.ok(shots.length >= 1, `beat ${i + 1} has no shots`);
    for (const shot of shots) {
      if (shot.scene === 'flat') continue;
      assert.match(figureSrc, new RegExp(`def ${shot.scene}\\(self, out, t, lt, p`), `unknown scene ${shot.scene}`);
    }
  }
  const total = walk.beats.reduce((n, b) => n + b.kinetic.shots.length, 0);
  assert.ok(total >= 16, 'the picture should change every one or two seconds');
  assert.ok(walk.beats.some((b) => b.kinetic.shots.some((s) => s.scene === 'xray')), 'a see-through shot');
});

test('a twist on a moving set still has to change the picture', () => {
  const b = structuredClone(walk);
  b.beats[4].kinetic.shots[0].scene = b.beats[3].kinetic.shots.at(-1).scene;
  assert.ok(checkVisual(b).some((p) => /twist/.test(p)));
});
