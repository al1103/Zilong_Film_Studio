import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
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
  assert.deepEqual(shrinks, [56, 28, 14]);
  assert.equal(tl.heights.open, 14);
  assert.ok(tl.lines.every((l) => l.who), 'every line names its speaker for the caption colour');
});

test('the counter checker wants the meter and a low shot after a shrink', () => {
  const bad = structuredClone(counterBrief);
  const i = bad.lines.findIndex((l) => l.shots.some((s) => s.shrink?.to === 56));
  bad.lines.splice(i + 1, 2);   // drop the beep line and the low shot after it
  const errors = counter.checkEpisode(bad).join('\n');
  assert.match(errors, /đồng hồ|góc thấp/);
});

test('blocky sound is ambience + foley + hard SFX, no music, by default (owner 18/12)', () => {
  const cfg = read('opuscraft.config.json').blocky;
  assert.equal(cfg.music, false);
  const audio = fs.readFileSync(new URL('../tools/blocky/audio.py', import.meta.url), 'utf8');
  assert.match(audio, /def honk\(self\)/);
  assert.ok(!/dễ thương/.test(JSON.stringify(read('shotcraft/counter-bible.json').series)), 'the praise mechanic is retired');
});

test('the bibles keep nothing that identifies another channel', () => {
  for (const file of ['shotcraft/town-bible.json', 'shotcraft/counter-bible.json']) {
    const bible = read(file);
    const cast = JSON.stringify(bible.cast).toLocaleLowerCase('vi');
    for (const look of bible.avoid.looks) assert.ok(!cast.includes(look.toLocaleLowerCase('vi')), `${file}: ${look}`);
    assert.ok(!/roblox/i.test(JSON.stringify(bible.cast)));
  }
});

test('GitHub renders only briefs with a committed approval that says DUYỆT', async () => {
  const q = await import('../tools/blocky/queue.mjs');
  const dir = path.relative('.', fs.mkdtempSync(path.join(os.tmpdir(), 'q-'))).replaceAll('\\', '/');   // no drive letter: the queue refuses ":"
  const brief = `${dir}/thu.json`;
  fs.writeFileSync(brief, JSON.stringify({ format: 'town', name: 'thu' }));
  assert.match(q.status(brief).why, /chưa duyệt/);
  fs.writeFileSync(q.approvalPath(brief), '# Duyệt\nKết luận: TỪ CHỐI\n');
  assert.equal(q.status(brief).ok, false);
  fs.writeFileSync(q.approvalPath(brief), '# Duyệt\n**Kết luận: DUYỆT**\n');
  assert.equal(q.status(brief).ok, true);
  assert.equal(q.status('../x;rm.json').ok, false);
  const wf = fs.readFileSync(new URL('../.github/workflows/blocky-render.yml', import.meta.url), 'utf8');
  assert.match(wf, /queue\.mjs matrix/);
  // look sheets need no approval, but still a valid brief
  const fresh = `${dir}/moi.json`;
  fs.writeFileSync(fresh, JSON.stringify({ format: 'town', name: 'moi' }));
  assert.equal(q.status(fresh, { approval: false }).ok, true);
  assert.equal(q.status(`${dir}/khong-co.json`, { approval: false }).ok, false);
  const pw = fs.readFileSync(new URL('../.github/workflows/blocky-preview.yml', import.meta.url), 'utf8');
  assert.match(pw, /queue\.mjs preview/);
  assert.match(pw, /LOOK_APPROVED: '0'/);
});

test('every surface finish a block scene asks for exists, and detail stays still and switchable', () => {
  const src = (rel) => fs.readFileSync(new URL(`../${rel}`, import.meta.url), 'utf8');
  const kit = src('tools/blocky/kit.py');
  const detail = src('tools/blocky/detail.py');
  const made = new Set([...detail.match(/^FINISH = dict\(([\s\S]*?)\)$/m)[1].matchAll(/(\w+)=/g)].map((m) => m[1]));
  const asked = [...kit.match(/^FINISHES = \{([\s\S]*?)^\}/m)[1].matchAll(/'(\w+)': \(/g)].map((m) => m[1]);
  assert.ok(asked.length > 10);
  for (const kind of asked) assert.ok(made.has(kind), `detail.py has no finish "${kind}"`);
  // patterns depend on object coordinates and fixed seeds only, so nothing crawls between frames
  assert.doesNotMatch(detail, /import time|random\.(random|uniform|choice)\(|frame_current/);
  assert.match(detail, /LOOK_DETAIL/);
  // a change to the shared detail makes cached frames stale
  const cache = src('tools/render-cache.mjs');
  assert.equal(cache.match(/tools\/blocky\/detail\.py/g).length, 3);
  // Blender 4.x (the GitHub runners) has no compositing_node_group: the grade must ask for it by name
  assert.match(kit, /if not hasattr\(sc, 'compositing_node_group'\)/);
});
