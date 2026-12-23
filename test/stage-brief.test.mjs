import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';
import { beatSeconds, calendarLeaf, digits, factProblems, openingTag, saidAt, stageBrief, stagedProblems, tidyStory } from '../tools/stage-brief.mjs';
import { fetchArticle, storyPrompt, writeDrawn, writeDrawnTwice } from '../tools/write-drawn.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const hand = JSON.parse(fs.readFileSync(path.join(root, 'examples/comic-history/london-beer-flood-1814.json'), 'utf8'));

// What a weak model writes: words, places, who, and what shows up. No coordinates, sizes or timings.
function thinStory() {
  const cast = [['crick', 'George Crick', 'clerk-1814', 'adult'], ['boss', 'Boss', 'clerk-1814', 'old'], ['mother', 'Mother', 'woman-1814', 'adult'], ['girl', 'Girl', 'woman-1814', 'child']]
    .map(([id, name, outfit, look]) => ({ id, name, role: name, outfit, look }));
  const scenes = [
    ['brewery', ['crick'], 'none', [{ kind: 'stamp', text: 'One iron ring' }, { kind: 'says', text: 'It slipped!' }]],
    ['office', ['crick', 'boss'], 'none', [{ kind: 'number', value: 3, suffix: ' a year' }, { kind: 'says', text: 'No harm.', who: 'boss' }]],
    ['street', ['mother'], 'none', [{ kind: 'stamp', text: 'Cellar homes' }]],
    ['home', ['girl', 'mother'], 'none', []],
    ['brewery', ['crick'], 'none', [{ kind: 'letter', text: 'A note about the ring' }]],
    ['brewery', ['crick'], 'burst', [{ kind: 'stamp', text: 'Burst!' }]],
    ['street', [], 'water', [{ kind: 'number', value: 8, sub: 'women and children' }]],
    ['hall', ['boss'], 'none', [{ kind: 'number', value: 7250, prefix: 'about £' }]],
  ];
  return {
    name: 'london-beer-flood-1814', title: hand.title, premise: hand.premise, shape: hand.shape, spine: hand.spine,
    setting: 'london-1814', year: 1814, place: 'London', cast, sources: ['https://en.wikipedia.org/wiki/London_Beer_Flood'],
    publish: { title: hand.publish.title, description: 'A clerk sees a ring slip.', tags: ['history'], thumbnails: hand.publish.thumbnails },
    beats: hand.beats.map((b, i) => {
      const [place, who, effect, show] = scenes[i];
      return { role: b.role, title: b.title, narration: b.narration, ask: b.ask, link: b.link, place, who, effect, show };
    }),
  };
}

test('code stages a bare story into a film that passes the story, stage and craft gates', () => {
  const { brief, problems } = stageBrief(thinStory());
  assert.deepEqual(problems, []);
  assert.deepEqual(stagedProblems(brief), []);
  assert.equal(brief.comic.look, 'page');
  assert.match(brief.publish.description, /Sources: https:\/\//);
});

test('every beat has its own panel, big faces that change, and nothing printed twice', () => {
  const { brief } = stageBrief(thinStory());
  const ids = brief.beats.map((b) => b.camera.panel);
  assert.equal(new Set(ids).size, ids.length);
  const puppets = brief.beats.flatMap((b) => b.events).filter((e) => e.do === 'puppet');
  assert.ok(puppets.filter((e) => e.size >= 600).length >= 3);
  assert.ok(puppets.every((e) => e.then.length));
  assert.equal(brief.comic.hook.text, 'One iron ring');
  assert.ok(!brief.beats[0].events.some((e) => e.do === 'stamp' && e.text === 'One iron ring'));
  const flood = brief.beats[6].events;
  assert.ok(flood.some((e) => e.do === 'surge'));
  assert.ok(!flood.some((e) => e.do === 'puppet'));       // nobody is drawn in the water
  assert.equal(flood.find((e) => e.do === 'counter').from, 8);   // never "0 women and children"
  // the vat shows the slipped ring until it bursts
  assert.equal(brief.comic.panels[4].props[0].slipped, true);
  assert.equal(brief.comic.panels[5].props[0].burst, true);
});

test('cards land one at a time, on the sentence that says them', () => {
  const { brief } = stageBrief(thinStory());
  for (const beat of brief.beats) {
    const cards = beat.events.filter((e) => ['stamp', 'bubble', 'counter', 'prop'].includes(e.do)).sort((a, b) => a.at - b.at);
    cards.slice(1).forEach((card, k) => assert.ok((cards[k].until ?? Infinity) <= card.at, `${beat.title}: ${cards[k].do} still up`));
  }
  const narration = 'He waits. Eight people die.';
  assert.ok(saidAt(narration, { value: 8 }, beatSeconds({ narration })) > 0);
});

test('a story it cannot draw honestly is sent back with what to change', () => {
  const story = thinStory();
  story.cast[0].outfit = 'roman';
  story.beats[2].place = 'moon';
  story.beats[1].show.push({ kind: 'stamp', text: 'A label far too long to read on a phone' });
  const { brief, problems } = stageBrief(story);
  assert.equal(brief, null);
  assert.match(problems.join('\n'), /roman is for -500\.\.476/);
  assert.match(problems.join('\n'), /beat 3: "place" must be one of/);
  assert.match(problems.join('\n'), /over 18 letters/);
  const noSet = { ...thinStory(), setting: '' };
  assert.match(stageBrief(noSet).problems.join('\n'), /"place" must be one of home, office, hall, field/);
});

test('numbers and names must stand in the source', () => {
  const { brief } = stageBrief(thinStory());
  const facts = fs.readFileSync(path.join(root, 'examples/comic-history/london-beer-flood-1814.facts.md'), 'utf8');
  assert.deepEqual(factProblems(brief, facts), ['beat 2: the name "Monday" is not in the source.']);
  brief.beats[2].narration += ' Some 900 live there, says Mary Banfield.';
  const found = factProblems(brief, facts).join('\n');
  assert.match(found, /"900" is not in the source/);
  assert.match(found, /"Banfield" is not in the source/);
  assert.equal(digits('a million').trim(), digits('1,000,000').trim());
  assert.match(digits('thirty eight minutes'), /38 minutes/);
});

test('code puts small slips right so the model is not asked again', () => {
  const slips = thinStory();
  slips.beats[0].who.push('nobody');
  slips.beats[2].place = 'moon';
  slips.beats[2].show.push({ kind: 'stamp', text: 'A label far too long to read on a phone' });
  const { story, fixed } = tidyStory(slips);
  assert.equal(fixed.length, 3);
  assert.deepEqual(stageBrief(story).problems, []);
  assert.equal(slips.beats[2].place, 'moon');       // the reply itself is not touched
});

test('no half-way figures, no armoured monk, and a story the drawings cannot show stops at once', async () => {
  const { brief } = stageBrief(thinStory());
  assert.ok(brief.beats.flatMap((b) => b.events).filter((e) => e.do === 'counter').every((e) => e.from === e.to));
  const monk = { ...thinStory(), year: 1066, setting: 'england-1066' };
  monk.cast = monk.cast.map((c) => ({ ...c, role: 'monk', outfit: 'medieval' }));
  assert.match(stageBrief(monk).problems.join('\n'), /there is no dress for this person yet/);
  const geese = { ...thinStory(), missing: ['geese'] };
  const seen = [];
  await assert.rejects(writeDrawn('x', 'src', { client: answering([geese], seen), log: () => {} }), /cannot show this story yet: geese/);
  assert.equal(seen.length, 1);                      // no second call, no tokens spent on it
  assert.equal(openingTag({ place: 'Capitoline Hill, Rome', year: -390 }), 'Capitoline Hill, 390 BC');
  assert.equal(openingTag({ place: 'Malmesbury Abbey, England', year: 1010, when: 'early 11th century' }), 'early 11th century');
});

test('geese, fire, flight and a fall are drawn from one word of the story', () => {
  const story = thinStory();
  story.beats[2].effect = 'geese';
  story.beats[3].effect = 'fire';
  story.beats[4].effect = 'fly';
  story.beats[7].effect = 'fall';
  const { brief, problems } = stageBrief(story);
  assert.deepEqual(problems, []);
  const has = (i, what) => brief.beats[i].events.find((e) => e.do === what);
  assert.ok(has(2, 'geese') && has(3, 'blaze'));
  for (const i of [4, 7]) assert.ok(has(i, 'puppet').wings && has(i, 'puppet').move.length);
  assert.ok(has(7, 'puppet').move[0].to[1] > has(7, 'puppet').where[1]);      // a fall goes down
  assert.equal(calendarLeaf('September 2, 1666'), 'September/2');
});

test('a monk is never drawn in armour or another colour, and 1666 has its own narrow street', () => {
  const story = { ...thinStory(), year: 1066, setting: 'england-1066' };
  story.cast = story.cast.map((c) => ({ ...c, name: 'William', role: 'monk', outfit: 'medieval' }));
  assert.match(stageBrief(story).problems.join('\n'), /a monk wears outfit "monk-benedictine"/);
  story.cast = story.cast.map((c) => ({ ...c, outfit: 'monk-benedictine', look: 'adult' }));
  const { brief } = stageBrief(story);
  assert.ok(Object.values(brief.comic.cast).every((c) => !c.puppet.flat.coat));
  const london = { ...thinStory(), year: 1666, setting: 'london-1666' };
  london.cast = london.cast.map((c) => ({ ...c, outfit: c.outfit === 'woman-1814' ? 'townswoman-1666' : 'townsman-1666' }));
  const street = stageBrief(london).brief.comic.panels.find((p) => p.id === 'street-3');
  assert.equal(street.props.filter((p) => p.kind === 'house').length, 4);
  assert.ok(!street.props.some((p) => p.kind === 'wall'));
});

test('the new dress, set and moving things draw, and their research is written down', () => {
  const code = `
import sys, tempfile; sys.path.insert(0, 'tools/comic-history')
import flatcast, motion, scenery
from PIL import Image, ImageDraw
new = ['monk-benedictine', 'townsman-1666', 'townswoman-1666', 'roman-civilian']
brief = {'comic': {'cast': {n: {'side': 'A', 'puppet': {'flat': {'outfit': n}}} for n in new}}}
assert flatcast.research_problems(brief) == []
for n in new: flatcast.build(n, {'side': 'A', 'puppet': {'flat': {'outfit': n}}}, tempfile.mkdtemp())
assert scenery.STYLES['london-1666']['house'] == 'jetty' and scenery.STYLES['london-1666']['sources']
img = Image.new('RGB', (1080, 1920)); d = ImageDraw.Draw(img)
for kind in ('geese', 'blaze'): motion.draw(d, {'do': kind, 'where': [0.5, 0.6], 'alarm': True, 'seed': 1}, 0.8, img.size, 1.0)
motion.wings(d, 540, 1200, 420, 0.3, True, 1.0)
assert img.getbbox()
`;
  const run = spawnSync('python3', ['-c', code], { cwd: root, encoding: 'utf8' });
  assert.equal(run.status, 0, run.stderr);
});

const answering = (replies, seen = []) => ({ beta: { messages: { stream: (body) => ({ finalMessage: async () => {
  seen.push(body.messages[0].content);
  return { stop_reason: 'end_turn', content: [{ type: 'text', text: JSON.stringify(replies.shift()) }] };
} }) } } });

test('the writer sends rejections back to the model until the story passes', async () => {
  const facts = `${fs.readFileSync(path.join(root, 'examples/comic-history/london-beer-flood-1814.facts.md'), 'utf8')}\nIt was a Monday.`;
  const bad = thinStory();
  bad.cast[0].outfit = 'roman';
  const seen = [];
  const { brief } = await writeDrawn('London beer flood 1814', facts, { client: answering([bad, thinStory()], seen), sourceUrl: 'https://en.wikipedia.org/wiki/London_Beer_Flood', log: () => {} });
  assert.equal(brief.stagedBy, 'stage-brief');
  assert.match(seen[1], /rejected:\n- cast "crick": outfit roman/);
  await assert.rejects(writeDrawn('London beer flood 1814', facts, { client: answering([bad]), tries: 1, log: () => {} }), /No story passed/);
  assert.match(storyPrompt('x', 'SRC-TEXT'), /clerk-1814 \(1800\.\.1830\)[\s\S]*TITLE: x\nSOURCE:\nSRC-TEXT/);
  const shared = storyPrompt('One', 'a').split('TITLE:')[0];
  assert.equal(storyPrompt('Two', 'b').split('TITLE:')[0], shared);   // cached between films
});

test('two ways into the same events are written and a blind reader chooses; a failed second keeps the first', async () => {
  const facts = `${fs.readFileSync(path.join(root, 'examples/comic-history/london-beer-flood-1814.facts.md'), 'utf8')}\nIt was a Monday.`;
  const other = { ...thinStory(), shape: 'bluff' };
  const seen = [];
  const vote = (better) => ({ better, why: 'w', loser: 'l' });
  const run = (replies, votes, extra) => writeDrawnTwice('London beer flood 1814', facts, { sourceUrl: 'https://en.wikipedia.org/wiki/London_Beer_Flood', client: answering(replies, seen), reviewClient: answering(votes), tries: 1, log: () => {}, ...extra });
  assert.equal((await run([thinStory(), other], [vote('B'), vote('A')])).story.shape, 'bluff');
  assert.match(seen[1], /Another writer already followed .* Find a different way/s);
  assert.equal(seen[1].indexOf(seen[0]), 0);            // the shared opening stays first, so it is still cached
  assert.notEqual((await run([thinStory(), other], [vote('A'), vote('A')])).story.shape, 'bluff', 'split vote');
  const bad = thinStory();
  bad.cast[0].outfit = 'roman';
  assert.notEqual((await run([thinStory(), bad], [])).story.shape, 'bluff');
  const before = seen.length;
  await run([thinStory()], [], { both: false });
  assert.equal(seen.length, before + 1);
});

test('an article is read as plain text with its address', async () => {
  const fetchImpl = async () => ({ ok: true, json: async () => ({ query: { pages: { 1: { title: 'London Beer Flood', extract: 'On 17 October 1814' } } } }) });
  assert.deepEqual(await fetchArticle('London Beer Flood', fetchImpl), { text: 'On 17 October 1814', url: 'https://en.wikipedia.org/wiki/London_Beer_Flood' });
});
