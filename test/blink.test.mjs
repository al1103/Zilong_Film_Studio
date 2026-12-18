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
