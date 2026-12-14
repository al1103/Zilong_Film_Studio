import test from 'node:test';
import assert from 'node:assert/strict';
import { slugify, briefSchema, buildPrompt, toScript, validateScript, generateBrief } from '../tools/title-to-brief.mjs';

const beat = (title, categories) => ({
  title,
  narration: `${title} tells one clear part of the story in a short spoken sentence.`,
  focus: ['valley', 'outpost'],
  categories,
  researchQuery: 'Battle of Dien Bien Phu',
  imageQuery: 'Dien Bien Phu valley',
  visualContext: { composition: 'valley fills the frame', action: 'smoke rises', camera: 'slow push in', props: ['trench'] },
});

const good = {
  brief: { subject: 'text', archetype: 'story', energy: 'mid' },
  beats: [beat('The valley', ['opening']), beat('The siege', ['camera']), beat('The end', ['outro'])],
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
