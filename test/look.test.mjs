import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { checkLook, rulesFor } from '../tools/retention-rules.mjs';
import { buildContent, frameChecks, lookSchema } from '../tools/review-look.mjs';

const read = (name) => JSON.parse(fs.readFileSync(new URL(`../examples/comic-history/${name}.json`, import.meta.url), 'utf8'));
const body = read('body-change-100-days');

test('the look plan is required for habit Shorts', () => {
  assert.equal(rulesFor('habit').look.required, true);
  assert.equal(rulesFor('history').look.required, false);
});

test('the body-change brief describes every shot and shows the day-100 body', () => {
  assert.deepEqual(checkLook(body), []);
});

test('a missing "see", an unsourced change and no day-100 body are caught', () => {
  const b = structuredClone(body);
  delete b.habit.shots[0].see;
  b.habit.shots[17].see = 'The leg muscle grows twice as big.';
  b.habit.shots[17].change = ['muscle-size'];
  for (const shot of b.habit.shots.slice(18)) delete shot.change;
  const issues = checkLook(b).join(' ');
  assert.match(issues, /Shot 1 .* has no "see"/);
  assert.match(issues, /"muscle-size", which has no source/);
  assert.match(issues, /without a source \("grows"\)/);
  assert.match(issues, /After day 100, show the body on the last day/);
});

test('a 100-day Short is 3D unless it says 2d', () => {
  const b = structuredClone(body);
  b.habit.shots = b.habit.shots.map((shot) => (shot.scene === 'body3d' ? { ...shot, scene: 'vessel' } : shot));
  assert.match(checkLook(b).join(' '), /at least 3 "body3d" shots/);
  b.habit.look = '2d';
  assert.doesNotMatch(checkLook(b).join(' '), /body3d/);
});

test('frame checks: brightness and a day-100 change that does not show', () => {
  const measured = { shots: body.habit.shots.map((_, i) => ({ shot: i + 1, luma: i === 4 ? 8 : 90 })), changes: [{ shot: 21, against: 2, diff: 2.1 }] };
  const issues = frameChecks(body, measured).join(' ');
  assert.match(issues, /Shot 5 is too dark/);
  assert.match(issues, /Shot 21 should show the day-100 change/);
});

test('the agent gets each shot\'s line before its frame', () => {
  const content = buildContent(body, { shots: body.habit.shots.map((_, i) => ({ shot: i + 1 })) });
  assert.match(content[1].text, /Shot 1\. Words on screen: "11 MIN\. THIS HEART\?"\. Must show: Opening on the result/);
  assert.deepEqual(lookSchema().required, ['shots', 'summary']);
});

test('a curious opening and 3D close-ups that read at once', () => {
  const b = structuredClone(body);
  b.habit.shots[0].text = '11 MINUTES.';
  b.habit.shots[1].text = 'BACK TO / DAY 1.';
  b.habit.shots[3].state = 1;
  b.habit.shots[10].label = 'FLOW';
  b.habit.shots = b.habit.shots.filter((shot) => !(shot.set === 'vessel' && shot.state >= 0.8));
  const issues = checkLook(b).join(' ');
  assert.match(issues, /Opening: one of the first 2 shots asks/);
  assert.match(issues, /Shot 4 shows the changed inside too early/);
  assert.match(issues, /Shot 11: a 3D close-up needs a label naming the organ/);
  assert.match(issues, /The vessel is not shown both early/);
});

test('an opening on the result needs the rewind, and the end loops back to it', () => {
  const b = structuredClone(body);
  b.habit.shots[1].rewind = false;
  b.habit.shots.pop();
  const issues = checkLook(b).join(' ');
  assert.match(issues, /Shot 1 shows the changed inside too early/);
  assert.match(issues, /Loop: end on the same scene as shot 1/);
});

test('3D camera: a dive into the first close-up, mixed moves, an orbit', () => {
  const b = structuredClone(body);
  b.habit.shots[2].cam = 'push';
  b.habit.shots[5].cam = 'wobble';
  b.habit.shots = b.habit.shots.map((shot) => ({ ...shot, orbit: shot.scene === 'body3d' ? 5 : shot.orbit }));
  const issues = checkLook(b).join(' ');
  assert.match(issues, /Shot 3: the cut into the first 3D close-up should be a "cam": "dive"/);
  assert.match(issues, /camera "wobble" is not a move/);
  assert.match(issues, /circle an organ at least once/);
});
