import test from 'node:test';
import assert from 'node:assert/strict';
import { slugify, briefSchema, buildPrompt, toScript, validateScript, generateBrief } from '../tools/title-to-brief.mjs';

const beat = (title, categories, role, narration) => ({
  role,
  title,
  narration: narration || `${title} tells one clear part of the story in a short spoken sentence.`,
  focus: ['valley', 'outpost'],
  categories,
  researchQuery: 'Battle of Dien Bien Phu',
  imageQuery: 'Dien Bien Phu valley',
  visualContext: { composition: 'valley fills the frame', action: 'smoke rises', camera: 'slow push in', props: ['trench'] },
});

const link = (how, why) => ({ link: { how, why } });
const good = {
  spine: { who: 'the valley garrison', wants: 'to hold the fortress', against: 'the hills around it', turn: 'the siege closes in', change: 'the garrison gave up', question: 'Why did a valley fortress lose?', answer: 'the garrison gave up after fifty six days' },
  brief: { subject: 'text', archetype: 'story', energy: 'mid' },
  beats: [
    beat('The valley', ['opening'], 'hook', 'Why did a valley fortress lose to the hills? Here is how it went.'),
    { ...beat('The siege', ['camera'], 'twist'), ...link('but', 'the fortress sat below the hills') },
    { ...beat('The end', ['outro'], 'payoff', 'The garrison gave up after fifty six days. Would you have held the valley?'), ...link('so', 'the siege never let the fortress breathe') },
  ],
};

function fakeClient(replies) {
  const calls = [];
  return {
    calls,
    beta: {
      messages: {
        stream(body) {
          calls.push(structuredClone(body));
          const reply = replies.shift();
          return { finalMessage: async () => reply };
        },
      },
    },
  };
}

const message = (json, stop = 'end_turn') => ({ stop_reason: stop, content: [{ type: 'text', text: typeof json === 'string' ? json : JSON.stringify(json) }] });

test('slugify strips Vietnamese marks', () => {
  assert.equal(slugify('Chiến dịch Điện Biên Phủ 1954'), 'chien-dich-dien-bien-phu-1954');
  assert.equal(slugify('!!!'), 'brief');
});

test('schema uses the catalog vocab', () => {
  const schema = briefSchema();
  assert.ok(schema.properties.brief.properties.subject.enum.includes('text'));
  assert.ok(schema.properties.beats.items.properties.categories.items.enum.includes('opening'));
});

test('prompt picks the narration language from the title', () => {
  assert.match(buildPrompt('Chiến dịch Điện Biên Phủ'), /in Vietnamese/);
  assert.match(buildPrompt('How rockets land'), /in English/);
});

test('the publishing kit comes through to the script', () => {
  const script = toScript('Điện Biên Phủ', { ...good, publish: { title: ' The valley ', description: 'Two lines.', tags: ['history', ' '], thumbnails: ['Hills win', 'The siege', 'Fifty six days'] } });
  assert.equal(script.publish.title, 'The valley');
  assert.deepEqual(script.publish.tags, ['history']);
  assert.deepEqual(script.publish.thumbnails.map((t) => t.text), ['Hills win', 'The siege', 'Fifty six days']);
  assert.ok(briefSchema().required.includes('publish'));
  assert.match(buildPrompt('How rockets land'), /3 thumbnail texts/);
});

test('a generated brief passes the analyzer', () => {
  const script = toScript('Điện Biên Phủ', good);
  assert.equal(script.brief.vertical, true);
  assert.equal(script.beats.length, 3);
  assert.equal(validateScript(script), null);
});

test('generateBrief sends the structured-output request and returns the script', async () => {
  const client = fakeClient([message(good)]);
  const script = await generateBrief('Điện Biên Phủ', { client, log: () => {} });
  assert.equal(script.name, 'dien-bien-phu');
  const [body] = client.calls;
  assert.equal(body.model, 'claude-opus-5-5');
  assert.equal(body.output_config.format.type, 'json_schema');
  assert.equal(body.fallbacks, 'default');
  assert.deepEqual(body.betas, ['server-side-fallback-2026-07-01']);
});

test('generateBrief retries once with the analyzer error', async () => {
  const client = fakeClient([message('not json'), message(good)]);
  const script = await generateBrief('Điện Biên Phủ', { client, log: () => {} });
  assert.equal(script.beats.length, 3);
  assert.equal(client.calls.length, 2);
  assert.match(client.calls[1].messages.at(-1).content, /rejected/);
});

test('generateBrief reports a refusal', async () => {
  const client = fakeClient([{ stop_reason: 'refusal', stop_details: { category: 'cyber' }, content: [] }]);
  await assert.rejects(generateBrief('x', { client, log: () => {} }), /declined/);
});

test('prompt carries the retention rules and beat roles', () => {
  const prompt = buildPrompt('How rockets land');
  assert.match(prompt, /retention rules/);
  assert.match(prompt, /paradox, a question or a flat statement of the rule/);
  assert.match(prompt, /role: "hook"/);
  assert.ok(briefSchema().properties.beats.items.required.includes('role'));
});

test('generateBrief retries when the brief breaks the retention rules', async () => {
  const noQuestion = structuredClone(good);
  noQuestion.beats[2].narration = 'The garrison gave up after fifty six days.';
  const client = fakeClient([message(noQuestion), message(good)]);
  const script = await generateBrief('Điện Biên Phủ', { client, log: () => {} });
  assert.equal(client.calls.length, 2);
  assert.match(client.calls[1].messages[0].content, /loop back to the hook/);
  assert.equal(script.beats[0].role, 'hook');
});

test('brief schema asks for a premise and story tags, and toScript keeps them with the genre', () => {
  const schema = briefSchema();
  assert.ok(schema.required.includes('premise'));
  assert.deepEqual(schema.properties.beats.items.properties.story.enum, ['none', 'proof', 'human']);
  assert.match(buildPrompt('The town with two countries'), /premise: the video's one rule/);
  const generated = structuredClone(good);
  generated.premise = 'In this valley, the hills decide who wins.';
  generated.beats[0].story = 'none';
  generated.beats[1].story = 'proof';
  const script = toScript('Điện Biên Phủ', generated);
  assert.equal(script.genre, 'history');
  assert.equal(script.premise, 'In this valley, the hills decide who wins.');
  assert.equal(script.beats[1].story, 'proof');
  assert.equal('story' in script.beats[0], false);
  assert.equal(validateScript(script), null);
  assert.equal(toScript('x', generated, { genre: 'story' }).genre, 'story');
});

test('prompt rules follow the genre', () => {
  const history = buildPrompt('Six minutes at Midway');
  const story = buildPrompt('In this town, toys left out come alive', { genre: 'story' });
  assert.match(history, /Genre: history/);
  assert.match(history, /repeats a key word of the hook/);
  assert.match(history, /between 60% and 75%/);
  assert.match(story, /Genre: story/);
  assert.match(story, /emotional line/);
  assert.match(story, /between 45% and 85%/);
  assert.doesNotMatch(story, /Only state facts that are well established/);
});

test('generateBrief rejects an unknown genre', async () => {
  await assert.rejects(generateBrief('x', { client: fakeClient([]), genre: 'poem', log: () => {} }), /Unknown genre/);
});

test('the brief carries its spine and links, and a story that does not hold together is sent back', async () => {
  const schema = briefSchema();
  assert.ok(schema.required.includes('spine'));
  assert.ok(schema.properties.beats.items.required.includes('link'));
  assert.match(buildPrompt('How rockets land'), /spine: the whole story in seven short lines/);
  const loose = structuredClone(good);
  loose.beats[2].link = { how: 'then', why: 'and so on' };
  delete loose.spine.answer;
  const client = fakeClient([message(loose), message(good)]);
  const script = await generateBrief('Điện Biên Phủ', { client, log: () => {} });
  assert.match(client.calls[1].messages[0].content, /spine" cần answer/);
  assert.equal(script.spine.who, 'the valley garrison');
  assert.deepEqual(script.beats[1].link, { how: 'but', why: 'the fortress sat below the hills' });
  assert.equal('link' in script.beats[0], false);
});
