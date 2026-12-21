import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { sylOf, syllables, chunkLine } from '../tools/blocky/timeline.mjs';
import * as town from '../tools/town/episode.mjs';
import * as counter from '../tools/counter/episode.mjs';

const read = (rel) => JSON.parse(fs.readFileSync(new URL(`../${rel}`, import.meta.url), 'utf8'));
const townBrief = read('examples/town/ghe-cua-ba.json');
const counterBrief = read('examples/counter/bin-chuong-1.json');

test('Vietnamese timing counts spoken syllables, numbers and hyphenated words included', () => {
  assert.equal(sylOf('64'), 3);
  assert.equal(sylOf('128'), 5);
  assert.equal(sylOf('xăng-ti-mét'), 3);
  assert.equal(syllables('Bíp! 16 xăng-ti-mét.'), 6);
  for (const chunk of chunkLine('Ở thị trấn này, không ai được *ngồi* xuống.')) assert.ok(chunk.length >= 1 && chunk.length <= 4);
});

test('the town sample passes the three rule questions and the seven beats', () => {
  assert.deepEqual(town.checkEpisode(townBrief), []);
  const tl = town.planTimeline(townBrief);
  assert.ok(tl.duration >= 60 && tl.duration <= 100, `${tl.duration}`);
  assert.equal(tl.captions[0].start, tl.lines[0].start);
  assert.ok(tl.lines[0].start <= 0.1, 'captions start at 0 s');
  assert.deepEqual([...new Set(townBrief.lines.map((l) => l.beat))], town.BEATS);
});

test('the town checker catches a borrowed opening, an unsafe word and too few gags', () => {
  const bad = structuredClone(townBrief);
  bad.lines[0].text = 'In This Town, ai cũng có súng.';
  bad.town.gags = bad.town.gags.slice(0, 2);
  const errors = town.checkEpisode(bad).join('\n');
  assert.match(errors, /Ở thị trấn này/);
  assert.match(errors, /súng/);
  assert.match(errors, /In This Town/);
  assert.match(errors, /Câu 3/);
});

test('the counter sample: early mechanic, device + low shot after every shrink, hidden letter', () => {
  assert.deepEqual(counter.checkEpisode(counterBrief), []);
  const tl = counter.planTimeline(counterBrief);
  const shrinks = tl.heights.events.filter((e) => !e.instant).map((e) => e.to);
  assert.deepEqual(shrinks, [64, 32, 16]);
  assert.equal(tl.heights.open, 16);
  assert.ok(tl.lines.every((l) => l.who), 'every line names its speaker for the caption colour');
});

test('the counter checker wants the meter and a low shot after a shrink', () => {
  const bad = structuredClone(counterBrief);
  const i = bad.lines.findIndex((l) => l.shots.some((s) => s.shrink?.to === 64));
  bad.lines.splice(i + 1, 2);   // drop the beep line and the low shot after it
  const errors = counter.checkEpisode(bad).join('\n');
  assert.match(errors, /đồng hồ|góc thấp/);
});

test('the bibles keep nothing that identifies another channel', () => {
  for (const file of ['shotcraft/town-bible.json', 'shotcraft/counter-bible.json']) {
    const bible = read(file);
    const cast = JSON.stringify(bible.cast).toLocaleLowerCase('vi');
    for (const look of bible.avoid.looks) assert.ok(!cast.includes(look.toLocaleLowerCase('vi')), `${file}: ${look}`);
    assert.ok(!/roblox/i.test(JSON.stringify(bible.cast)));
  }
});
