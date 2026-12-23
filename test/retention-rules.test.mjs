import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { checkBriefRetention, checkFeedLegibility, checkVisual, genreOf, keyWords, rulesFor, loadRetentionRules, missingComparisons, numbersIn, promptRules, wordCount } from '../tools/retention-rules.mjs';

const words = (n, end = '.') => `${Array.from({ length: n }, (_, i) => `w${i}`).join(' ')}${end}`;
const brief = (roles, narrations) => ({ beats: roles.map((role, i) => ({ role, narration: narrations[i] })) });

const good = brief(
  ['hook', 'reveal', 'reveal', 'reveal', 'twist', 'reveal', 'payoff'],
  ['Why did three hundred men stop an empire?', words(25), words(25), words(25), words(25), words(25), `${words(10)} Three hundred men held the whole empire.`],
);

test('rules file has the agreed numbers', () => {
  const rules = loadRetentionRules();
  assert.equal(rules.hook.maxSeconds, 3);
  assert.deepEqual(rules.twist.at, [0.45, 0.85]);
  assert.deepEqual(rules.captions.wordsPerLine, [2, 4]);
  assert.equal(rules.visual.maxSecondsWithoutChange, 5);
  assert.ok(promptRules(rules).length >= 8);
});

test('a brief that follows the rules has no issues', () => {
  assert.deepEqual(checkBriefRetention(good), []);
});

test('long hook, missing twist, and early twist are reported; an ending need not repeat the hook', () => {
  const longHook = structuredClone(good);
  longHook.beats[0].narration = words(14);
  assert.match(checkBriefRetention(longHook).join(' '), /hook's first sentence has 14 words/);

  const noTwist = structuredClone(good);
  noTwist.beats[4].role = 'reveal';
  assert.match(checkBriefRetention(noTwist).join(' '), /Exactly one beat must have role "twist"/);

  const early = structuredClone(good);
  early.beats[4].role = 'reveal';
  early.beats[1].role = 'twist';
  assert.match(checkBriefRetention(early).join(' '), /move it to 45–85%/);

  const flat = structuredClone(good);
  flat.beats[6].narration = words(12);
  assert.deepEqual(checkBriefRetention(flat), [], 'the last line brings something new instead of the hook again');
});

test('wordCount ignores extra spaces', () => {
  assert.equal(wordCount('  three  little   words '), 3);
});

test('Shorts lessons: one fact per beat, big numbers get a comparison', () => {
  const rules = loadRetentionRules();
  assert.equal(rules.ending.loop, false);
  assert.deepEqual(rules.length.seconds, [43, 65]);
  assert.equal(rules.kit.thumbnails, 3);
  assert.ok(keyWords('Six minutes turned the war.').has('minut'));

  const crowded = structuredClone(good);
  crowded.beats[2].narration = 'In 1942 there were 4 carriers, 3 carriers and 250 planes.';
  assert.match(checkBriefRetention(crowded).join(' '), /Beat 3 packs 4 numbers/);
  assert.deepEqual(numbersIn('86,000 men against 50,000'), ['86,000', '50,000']);

  const comic = { beats: [{ narration: 'Rome brings 86,000 men.', events: [{ do: 'number', text: '86,000' }] }] };
  assert.equal(missingComparisons(comic, 1000).length, 1);
  comic.beats[0].events[0].compare = 'about a full Wembley Stadium';
  assert.deepEqual(missingComparisons(comic, 1000), []);
  const spoken = { beats: [{ narration: 'They marched 1,200 miles, as far as London to Rome.' }] };
  assert.deepEqual(missingComparisons(spoken, 1000), []);
});

test('genres: history is the default, story briefs follow the story profile', () => {
  const rules = loadRetentionRules();
  assert.equal(genreOf({}), 'history');
  assert.equal(genreOf({ genre: 'story' }), 'story');
  const history = rulesFor('history', rules);
  const story = rulesFor('story', rules);
  assert.equal(history.ending.loop, false);
  assert.equal(story.ending.loop, false);
  assert.deepEqual(history.length.seconds, [43, 65]);
  assert.deepEqual(story.length.seconds, [43, 180]);
  assert.deepEqual(story.length.styles, history.length.styles);
  assert.ok(story.promptRules.some((rule) => /emotional line/.test(rule)));
  assert.ok(!history.promptRules.some((rule) => /emotional line/.test(rule)));
  assert.ok(story.promptRules.includes(rules.promptRules[0]), 'shared rules reach both genres');
  assert.match(promptRules(rules, 'story').join('\n'), /In this town/);

  // A history brief with a premise is not held to the story checks.
  const historyBrief = structuredClone(good);
  historyBrief.premise = 'Bakers in this village sing to their bread.';
  assert.deepEqual(checkBriefRetention(historyBrief), []);
});

test('story briefs need a premise, a proof beat before a human beat, and a short closing line', () => {
  const told = structuredClone(good);
  told.genre = 'story';
  told.premise = 'In this pass, three hundred men can stop an empire.';
  told.beats[1].story = 'proof';
  told.beats[5].story = 'human';
  assert.deepEqual(checkBriefRetention(told), []);

  const noPremise = structuredClone(told);
  delete noPremise.premise;
  assert.match(checkBriefRetention(noPremise).join(' '), /needs a "premise"/);

  const untagged = structuredClone(told);
  delete untagged.beats[1].story;
  delete untagged.beats[5].story;
  const issues = checkBriefRetention(untagged).join(' ');
  assert.match(issues, /"story": "proof"/);
  assert.match(issues, /"story": "human"/);

  const backwards = structuredClone(told);
  backwards.beats[1].story = 'human';
  backwards.beats[5].story = 'proof';
  assert.match(checkBriefRetention(backwards).join(' '), /must come before the human beat/);

  const offTopic = structuredClone(told);
  offTopic.premise = 'Bakers in this village sing to their bread.';
  assert.match(checkBriefRetention(offTopic).join(' '), /title or the hook should state the premise/);

  const longEnd = structuredClone(told);
  longEnd.beats[6].narration = `${words(5)} Three hundred men held the whole empire back for three long days in the pass.`;
  assert.match(checkBriefRetention(longEnd).join(' '), /closing line has 15 words/);

  // Story endings need not loop back to the hook.
  const tender = structuredClone(told);
  tender.beats[6].narration = `${words(10)} Dad said he would be home soon.`;
  assert.deepEqual(checkBriefRetention(tender), []);
});

test('picture layer: the example comic briefs keep side colours, one focal point and a map change at the twist', () => {
  for (const name of ['waterloo', 'cannae', 'hastings', 'midway']) {
    const brief = JSON.parse(fs.readFileSync(new URL(`../examples/comic-history/${name}.json`, import.meta.url)));
    assert.deepEqual(checkVisual(brief), [], name);
  }
});

test('picture layer: stray sides, own colours, crowded cards and a still twist are reported', () => {
  const brief = {
    comic: { sides: { A: {}, B: {} } },
    beats: [
      { role: 'hook', events: [{ do: 'arrow', side: 'A', colour: 'red' }] },
      { role: 'reveal', events: [] },
      { role: 'reveal', events: [{ do: 'number', at: 1 }, { do: 'stamp', at: 1.2 }, { do: 'patch', side: 'E' }] },
      { role: 'twist', events: [{ do: 'puppet', side: 'B' }] },
    ],
  };
  const problems = checkVisual(brief).join(' | ');
  assert.match(problems, /Beat 1 gives a arrow its own colour/);
  assert.match(problems, /Beat 2 has no event/);
  assert.match(problems, /Beat 3 uses side E/);
  assert.match(problems, /Beat 3 lands two big cards/);
  assert.match(problems, /Beat 4 is the twist but the map doesn't change/);
  assert.deepEqual(checkVisual({ beats: [{ narration: 'not a comic brief' }] }), []);
});

test('feed size: text and puppets are measured at a third of the phone width', () => {
  assert.deepEqual(checkFeedLegibility({ smallestTextPx: 44.5, smallestPuppetPx: 301 }), []);
  const problems = checkFeedLegibility({ smallestTextPx: 24, smallestPuppetPx: 120 });
  assert.equal(problems.length, 2);
  assert.match(problems[1], /puppet shrinks to 40px/);
});
