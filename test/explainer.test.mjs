import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { checkBriefRetention, checkExplainer, checkVisual, rulesFor, promptRules } from '../tools/retention-rules.mjs';
import { briefSchema, toScript } from '../tools/title-to-brief.mjs';

const gps = JSON.parse(fs.readFileSync(new URL('../examples/comic-history/gps-einstein.json', import.meta.url), 'utf8'));

test('explainer genre turns on its own checks; other genres stay off', () => {
  assert.equal(rulesFor('explainer').explainer.required, true);
  assert.equal(rulesFor('history').explainer.required, false);
  assert.ok(rulesFor('explainer').visual.mapChanges.includes('versus'));
  assert.ok(promptRules(undefined, 'explainer').some((rule) => /question/i.test(rule)));
});

test('the GPS explainer brief passes every brief check', () => {
  assert.deepEqual(checkBriefRetention(gps), []);
  assert.deepEqual(checkVisual(gps), []);
  assert.deepEqual(checkExplainer(gps), []);
});

test('missing ask, skipped step, early twist and missing test are caught', () => {
  const noAsk = structuredClone(gps);
  delete noAsk.beats[2].ask;
  assert.match(checkExplainer(noAsk).join(' '), /Beat 3 needs an "ask"/);

  const skip = structuredClone(gps);
  skip.beats[1].step = 2;
  assert.match(checkExplainer(skip).join(' '), /jumps to step/);

  const twist = structuredClone(gps);
  const t = twist.beats.findIndex((b) => b.role === 'twist');
  twist.beats[t].step = 2;
  twist.beats.forEach((b, i) => { if (i > t) b.step = 2; });
  assert.match(checkExplainer(twist).join(' '), /twist .* should be the last step/);

  const noTest = structuredClone(gps);
  noTest.beats.forEach((b) => delete b.test);
  assert.match(checkExplainer(noTest).join(' '), /"test": true/);

  const lastAsk = structuredClone(gps);
  lastAsk.beats.at(-1).ask = 'And then?';
  assert.match(checkExplainer(lastAsk).join(' '), /last beat closes/);
});

test('the hook must hold up the object and show it as a prop', () => {
  const b = structuredClone(gps);
  b.explainer.object = 'a toaster';
  assert.match(checkExplainer(b).join(' '), /hold up the object/);
  const noProp = structuredClone(gps);
  noProp.beats[0].events = noProp.beats[0].events.filter((e) => e.do !== 'prop');
  assert.match(checkExplainer(noProp).join(' '), /add a "prop" event/);
});

test('brief schema and toScript carry the explainer fields', () => {
  const schema = briefSchema(undefined, { genre: 'explainer' });
  assert.ok(schema.required.includes('explainer'));
  const beat = schema.properties.beats.items;
  for (const key of ['step', 'ask', 'test']) assert.ok(beat.required.includes(key), key);
  assert.ok(!briefSchema().required.includes('explainer'));

  const generated = {
    brief: { goal: 'g' },
    explainer: { object: ' your phone ', steps: ['Time', 'Distance', 'Einstein'] },
    beats: [
      { title: 'Hook', role: 'hook', narration: 'n', focus: [], categories: [], step: 0, ask: 'How? ', test: false },
      { title: 'Test', role: 'twist', narration: 'n', focus: [], categories: [], step: 3, ask: '', test: true },
    ],
  };
  const script = toScript('GPS', generated, { genre: 'explainer' });
  assert.equal(script.genre, 'explainer');
  assert.deepEqual(script.explainer, { object: 'your phone', steps: ['Time', 'Distance', 'Einstein'] });
  assert.equal(script.beats[0].ask, 'How?');
  assert.equal(script.beats[0].step, undefined);
  assert.equal(script.beats[1].step, 3);
  assert.equal(script.beats[1].test, true);
  assert.equal(script.beats[1].ask, undefined);
});
