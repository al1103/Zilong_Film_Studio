import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import * as blink from '../tools/blink/episode.mjs';

const brief = JSON.parse(fs.readFileSync('examples/blink/blink-ch1.json', 'utf8'));

test('chapter 1 passes: early blinks, counter insert + scale shot after each, gold letter', () => {
  assert.deepEqual(blink.checkEpisode(brief), []);
  const tl = blink.planTimeline(brief);
  const blinks = tl.ages.events.filter((e) => !e.instant);
  assert.equal(blinks.length, 3);
  assert.ok(blinks[0].t < 15);
  assert.deepEqual(blinks.map((e) => e.to), [10, 11, 12]);
  assert.ok(tl.duration >= 45 && tl.duration <= 90);
});

test('age look: glasses from 25, cane from 70, height peaks then shrinks', () => {
  const at = (a) => blink.ageLook(a);
  assert.equal(at(12).glasses, false);
  assert.equal(at(25).glasses, true);
  assert.equal(at(40).cane, false);
  assert.equal(at(70).cane, true);
  assert.ok(at(25).cm > at(9).cm && at(100).cm < at(25).cm);
});

test('the checker catches a blink with no counter insert and a copied catchphrase', () => {
  const b = structuredClone(brief);
  b.lines = b.lines.filter((l) => l.who !== 'counter');
  assert.ok(blink.checkEpisode(b).some((e) => /counter/i.test(e)));
  const c = structuredClone(brief);
  c.lines[0].text = 'Every cute shrinks me!';
  assert.ok(blink.checkEpisode(c).length > 0);
});

test('shot sfx: names come from audio.py SHOT_SFX, at stays inside the shot', () => {
  const names = blink.shotSfxNames();
  assert.ok(names.includes('pop') && names.includes('tv-on'));
  const shot = { start: 1, end: 3 };
  assert.deepEqual(blink.checkShotSfx({ ...shot, sfx: 'pop' }, names), []);
  assert.deepEqual(blink.checkShotSfx({ ...shot, sfx: [{ kind: 'ding', at: 0.5, gain: 0.8 }, 'tink'] }, names), []);
  assert.ok(blink.checkShotSfx({ ...shot, sfx: 'kaboom' }, names).length);
  assert.ok(blink.checkShotSfx({ ...shot, sfx: { kind: 'pop', at: 5 } }, names).some((e) => /past the end/.test(e)));
});

test('kid-safe words: "Save the date" is fine, "dating" is not', () => {
  assert.ok(!blink.UNSAFE.includes('date'));
  assert.ok(blink.UNSAFE.includes('dating'));
});

test('letter probe: a covered letter is not readable, even when letters.json said so', async () => {
  const { spawnSync } = await import('node:child_process');
  const os = await import('node:os');
  const path = await import('node:path');
  const work = fs.mkdtempSync(path.join(os.tmpdir(), 'blink-probe-'));
  const row = (occluded, heightPx = 50) => ({ inFrame: true, heightPx, occluded });
  // chapter 3 shot 10: fully covered by an arm the whole shot, yet the old count said 1.96 s
  const covered = { n: 10, id: 's10', start: 0, end: 2, preview: { inFrame: true, heightPx: 50 }, samples: 20,
    visibleSec: 1.96, offscreenSec: 0, smallSec: 0, occludedSec: 2, maxHeightPx: 50, rows: Array(20).fill(row(1.0)) };
  const half = { n: 11, id: 's11', start: 2, end: 4, preview: { inFrame: true, heightPx: 60 }, samples: 20,
    visibleSec: 0, offscreenSec: 0, smallSec: 0, occludedSec: 0, maxHeightPx: 60,
    rows: [...Array(10).fill(row(0.4)), ...Array(5).fill(row(0.6)), ...Array(5).fill(row(0, 30))] };
  fs.writeFileSync(path.join(work, 'letters.json'), JSON.stringify({ minPx: 40, shots: [covered, half], visibleTotal: 1.96 }));
  let r = spawnSync('python3', ['tools/blink/probe.py', work, '--min', '1.5'], { encoding: 'utf8' });
  assert.equal(r.status, 1, r.stdout);
  assert.match(r.stdout, /shot 10 s10 .*readable 0\.0 s/);
  assert.match(r.stdout, /readable on screen 1\.00 s/);   // only the 10 samples <= 50 % covered and >= 40 px
  // the full render's per-frame probes use the same rule
  fs.mkdirSync(path.join(work, 'probe'));
  const frames = [...Array(30).fill({ n: 10, id: 's10', letter: row(1.0) }), ...Array(30).fill({ n: 11, id: 's11', letter: row(0.2) })];
  fs.writeFileSync(path.join(work, 'probe', 'render-0.json'), JSON.stringify({ fps: 30, step: 2, minPx: 40, frames }));
  r = spawnSync('python3', ['tools/blink/probe.py', work, '--full'], { encoding: 'utf8' });
  assert.equal(r.status, 0, r.stdout);
  assert.equal(JSON.parse(fs.readFileSync(path.join(work, 'letters-full.json'), 'utf8')).visibleTotal, 2);
  fs.rmSync(work, { recursive: true });
});

test('kit.notes: short description lines, checked like the script', () => {
  const ok = { ...structuredClone(brief), kit: { notes: ['Cartoon gag: never tape your eyes. Blinking keeps eyes safe.'] } };
  assert.deepEqual(blink.checkEpisode(ok), []);
  const bad = (notes) => blink.checkEpisode({ ...structuredClone(brief), kit: { notes } });
  assert.ok(bad('one string').some((e) => /kit\.notes/.test(e)));
  assert.ok(bad(['x'.repeat(200)]).some((e) => /characters/.test(e)));
  assert.ok(bad(['see https://example.com']).some((e) => /no links/.test(e)));
  assert.ok(bad(['Do not be stupid.']).some((e) => /not kid-safe/.test(e)));
});

test('letter places: a brief picks one of its set\'s places, the default (and its old place names) changes nothing', () => {
  const places = blink.loadBible().letterPlaces;
  for (const set of ['kitchen', 'living', 'bedroom', 'school', 'yard']) {
    const keys = Object.keys(places[set]);
    assert.ok(keys.length >= 3 && keys.length <= 4, `${set}: ${keys}`);
    assert.equal(keys.filter((k) => places[set][k].default).length, 1, set);
  }
  const at = (place) => ({ ...structuredClone(brief), blink: { ...brief.blink, letter: { ...brief.blink.letter, place } } });
  assert.deepEqual(blink.checkEpisode(at('fridge')), []);
  assert.equal(blink.planTimeline(at('fridge')).letterPlace, 'fridge');
  assert.equal(blink.planTimeline(at('cookie-jar')).letterPlace, 'jar');   // chapter 1 wrote the default this way
  assert.equal(blink.planTimeline(at('counter-top')).letterPlace, 'jar');
  assert.ok(blink.checkEpisode(at('clock')).some((e) => /not a letter place of the kitchen set/.test(e)));
  assert.equal(blink.planTimeline(brief).letterPlace, 'jar');
});

test('new sounds and effects: sniff, tap, paper, balloon-pop by name; fx papers and burst', () => {
  const names = blink.shotSfxNames();
  for (const n of ['sniff', 'tap', 'paper', 'balloon-pop']) assert.ok(names.includes(n), n);
  for (const k of ['papers', 'burst', 'feathers']) assert.ok(blink.FX_KINDS.includes(k), k);
  const props = blink.loadBible().handProps;
  for (const p of ['onion', 'onion-brown', 'balloon', 'tie']) assert.ok(props.includes(p), p);
});

test('series-check: Blink chapters are one serial story (no kind alternation), shared words still caught', async () => {
  const { checkSeries } = await import('../tools/series-check.mjs');
  const ch = (n) => JSON.parse(fs.readFileSync(`examples/blink/blink-ch${n}.json`, 'utf8'));
  assert.deepEqual(checkSeries([ch(1), ch(2), ch(3), ch(4)]), []);
  const copy = ch(2);
  copy.lines[3].text = ch(1).lines.map((l) => l.text.replace(/\*/g, '')).join(' ').split(' ').slice(0, 12).join(' ');
  assert.ok(checkSeries([ch(1), copy]).some((e) => /repeats 8\+ words/.test(e)));
  const h = (name) => ({ name, series: { kind: 'curiosity' }, beats: [{ narration: name }] });
  assert.ok(checkSeries([h('a'), h('b'), h('c')]).some((e) => /3 curiositys in a row/.test(e)));
});
