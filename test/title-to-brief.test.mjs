import test from 'node:test';
import assert from 'node:assert/strict';
import { slugify, briefSchema, buildOutlinePrompt, buildPrompt, generateBrief, outlineReport, planStory, toScript, validateScript, writeStory } from '../tools/title-to-brief.mjs';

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
  spine: { who: 'the valley garrison', wants: 'to hold the fortress', against: 'the hills around it', stakes: 'the garrison loses the valley', turn: 'the siege closes in', change: 'the garrison gave up', question: 'Why did a valley fortress lose?', answer: 'the garrison gave up after fifty six days' },
  brief: { subject: 'text', archetype: 'story', energy: 'mid' },
  beats: [
    { ...beat('The valley', ['opening'], 'hook', 'Why did a valley fortress lose to the hills? Here is how it went.'), ask: 'Who holds the hills?' },
    { ...beat('The siege', ['camera'], 'twist', 'They look up, and the siege closes in from every hill around the valley.'), ...link('but', 'the fortress sat below the hills'), ask: 'How long can they last?' },
    { ...beat('The end', ['outro'], 'payoff', 'The garrison gave up after fifty six days. The hills never moved.'), ...link('so', 'the siege never let the fortress breathe') },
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
  assert.match(prompt, /someone in trouble or about to do something, with the ending kept back/);
  assert.match(prompt, /role: "hook"/);
  assert.ok(briefSchema().properties.beats.items.required.includes('role'));
});

test('generateBrief retries when the brief breaks the retention rules', async () => {
  const told = structuredClone(good);
  told.beats[0].narration = 'The garrison gave up after fifty six days in a valley fortress.';
  const client = fakeClient([message(told), message(good)]);
  const script = await generateBrief('Điện Biên Phủ', { client, log: () => {} });
  assert.equal(client.calls.length, 2);
  assert.match(client.calls[1].messages[0].content, /Hook lộ đáp án/);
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
  assert.match(history, /never the hook said again/);
  assert.match(history, /between 45% and 85%/);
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
  assert.match(buildPrompt('How rockets land'), /spine: the whole story in eight short lines/);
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

const outline = (shape, firstLine) => ({ shape, spine: good.spine, firstLine, firstFive: 'x', beats: [{ happens: 'a', ask: 'b?' }], lastLine: 'z', guess: 'g', unsure: '' });
const threeWays = { outlines: [outline('trap', 'One'), outline('clock', 'Two'), outline('bluff', 'Three')], pick: 2, second: 3, why: 'because' };

test('three outlines come first, one is picked, and the next best is kept for later', async () => {
  const prompt = buildOutlinePrompt('How rockets land', { real: ['REAL NUMBERS'] });
  for (const p of [/three outlines/, /- backfire:/, /THE FIRST FIVE SECONDS/, /guess: read only your firstLine/, /REAL NUMBERS/]) assert.match(prompt, p);
  const client = fakeClient([message(threeWays)]);
  const plan = await planStory('How rockets land', { client });
  assert.equal(plan.chosen.firstLine, 'Two');
  assert.equal(plan.other.firstLine, 'Three');
  assert.match(outlineReport('T', plan), /## 2\. clock \(đã chọn\)/);
  assert.match(buildPrompt('How rockets land', { outline: plan.chosen, avoid: '- Left by second 5: bored' }), /"firstLine": "Two"[\s\S]*Left by second 5: bored/);
});

const areas = ['idea', 'hook', 'opening', 'escalation', 'twist', 'ending', 'clarity', 'coherence'];
const verdict = (n) => message({ waits: [], guessed: false, scores: Object.fromEntries(areas.map((a) => [a, n])), dropOff: { beat: 1, why: 'slow start' }, weakLink: { beat: 2, why: 'x' }, fixes: [], verdict: n >= 8 ? 'pass' : 'revise' });
const cold = (stay) => message({ who: 'w', trouble: 't', stay5: stay, why5: 'no one to follow', stay12: stay, why12: 'x', ending: 'e' });

test('when a stranger leaves, the other outline is written and the better version is kept', async () => {
  const plan = { ...threeWays, chosen: threeWays.outlines[1], other: threeWays.outlines[2] };
  const better = structuredClone(good);
  better.beats[0].title = 'Second try';
  const run = (replies, extra = {}) => {
    const reviewClient = fakeClient(replies);
    const client = fakeClient([message(good), message(better)]);
    return writeStory('Điện Biên Phủ', { plan, client, reviewClient, log: () => {}, ...extra }).then((r) => ({ ...r, client }));
  };
  const won = await run([cold(false), verdict(6), cold(true), verdict(9)]);
  assert.equal(won.script.beats[0].title, 'Second try');
  assert.match(won.client.calls[1].messages[0].content, /no one to follow/);
  const lost = await run([cold(false), verdict(6), cold(false), verdict(4)]);
  assert.equal(lost.script.beats[0].title, 'The valley');
  const fine = await run([cold(true), verdict(9)], { both: false });
  assert.equal(fine.client.calls.length, 1, 'DUEL=0: a story that holds is not written twice');
  assert.equal((await run([cold(false), verdict(6)], { rethink: false })).client.calls.length, 1);
});

test('two whole stories are written and a reader who sees only the words chooses', async () => {
  const plan = { ...threeWays, chosen: threeWays.outlines[1], other: threeWays.outlines[2] };
  const better = structuredClone(good);
  better.beats[0].title = 'Second try';
  const choice = (x) => message({ better: x, why: 'the hills close in', loser: 'x' });
  const run = async (...picks) => {
    const reviewClient = fakeClient([cold(true), verdict(9), cold(true), verdict(8), ...picks.map(choice)]);
    const out = await writeStory('Điện Biên Phủ', { plan, client: fakeClient([message(good), message(better)]), reviewClient, log: () => {} });
    return { title: out.script.beats[0].title, calls: reviewClient.calls };
  };
  const second = await run('B', 'A');                         // asked twice, order swapped: both times the second story
  assert.equal(second.title, 'Second try', 'the reader beats the higher score');
  const asked = second.calls.at(-1).messages[0].content;
  assert.match(asked, /### Script A[\s\S]*### Script B/);
  assert.doesNotMatch(asked, /Second try|spine|"scores"/);
  assert.equal((await run('A', 'A')).title, 'The valley', 'a split vote goes by the scores');
});
