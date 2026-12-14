import test from 'node:test';
import assert from 'node:assert/strict';
import { checkBriefRetention, loadRetentionRules, promptRules, wordCount } from '../tools/retention-rules.mjs';

const words = (n, end = '.') => `${Array.from({ length: n }, (_, i) => `w${i}`).join(' ')}${end}`;
const brief = (roles, narrations) => ({ beats: roles.map((role, i) => ({ role, narration: narrations[i] })) });

const good = brief(
  ['hook', 'reveal', 'reveal', 'reveal', 'twist', 'reveal', 'payoff'],
  ['Why did three hundred men stop an empire?', words(25), words(25), words(25), words(25), words(25), `${words(10)} Would you stay?`],
);

test('rules file has the agreed numbers', () => {
  const rules = loadRetentionRules();
  assert.equal(rules.hook.maxSeconds, 3);
  assert.deepEqual(rules.twist.at, [0.6, 0.75]);
  assert.deepEqual(rules.captions.wordsPerLine, [2, 4]);
  assert.equal(rules.visual.maxSecondsWithoutChange, 5);
  assert.ok(promptRules(rules).length >= 8);
});

test('a brief that follows the rules has no issues', () => {
  assert.deepEqual(checkBriefRetention(good), []);
});

test('long hook, missing twist, early twist and no closing question are reported', () => {
  const longHook = structuredClone(good);
  longHook.beats[0].narration = words(14);
  assert.match(checkBriefRetention(longHook).join(' '), /hook's first sentence has 14 words/);

  const noTwist = structuredClone(good);
  noTwist.beats[4].role = 'reveal';
  assert.match(checkBriefRetention(noTwist).join(' '), /Exactly one beat must have role "twist"/);

  const early = structuredClone(good);
  early.beats[4].role = 'reveal';
  early.beats[1].role = 'twist';
  assert.match(checkBriefRetention(early).join(' '), /move it to 60–75%/);

  const flat = structuredClone(good);
  flat.beats[6].narration = words(12);
  assert.match(checkBriefRetention(flat).join(' '), /end with a question/);
});

test('wordCount ignores extra spaces', () => {
  assert.equal(wordCount('  three  little   words '), 3);
});
