import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { spawnSync } from 'node:child_process';
import { linesOf, loadCorpus, normalize, templateProblems } from '../tools/sameness.mjs';
import { loopProblems, sourceProblems, storyProblems } from '../tools/brief-gate.mjs';
import { checkVariety } from '../tools/variety-check.mjs';

const read = (p) => JSON.parse(fs.readFileSync(new URL(`../${p}`, import.meta.url), 'utf8'));
const habit = (name, texts) => ({ name, habit: { shots: texts.map((text) => ({ text, scene: 'street' })) } });
const corpus = (...briefs) => briefs.map((brief) => ({ name: brief.name, brief }));

test('numbers and markup do not make a new sentence, and "DAY 7" alone is only the series frame', () => {
  assert.equal(normalize('DAY 30: ALMOST *QUIT*.'), 'day # almost quit');
  assert.deepEqual(linesOf(habit('a', ['DAY 7', 'ALMOST / QUIT.', 'ONE.'])), ['almost quit']);
});

test('a script that repeats another video’s lines is named with the video and the lines', () => {
  const old = habit('old', ['BACK TO / DAY 1...', 'DAY 30 / ALMOST QUIT.', '20% LOWER / RISK.', 'KNEES ACHE.']);
  const copy = habit('new', ['BACK TO / DAY 1...', 'DAY 40 / ALMOST QUIT.', '45% LOWER / RISK.', 'LUNGS BURN.']);
  const [issue] = templateProblems(copy, undefined, corpus(old));
  assert.match(issue, /3\/4 câu \(75%\) trùng video "old"/);
  assert.match(issue, /almost quit/);
  assert.deepEqual(templateProblems(habit('own', ['KNEES ACHE.', 'THE LIFT WORKS.', 'SHE WALKS PAST.']), undefined, corpus(old)), []);
  assert.deepEqual(templateProblems(old, undefined, corpus(old)), [], 'a brief is not compared with itself');
});

test('a line or a phrase worn across three videos is a catchphrase; a series greeting is allowed', () => {
  const tale = (name, text) => ({ name, lines: [{ text }] });
  const olds = ['a', 'b', 'c'].map((n) => tale(n, `Ở thị trấn này, ${n} nói rằng ai cũng phải im lặng. Đăng ký kênh nhé.`));
  const fresh = tale('d', 'Ở thị trấn này, d nói rằng ai cũng phải im lặng.');
  assert.match(templateProblems(fresh, undefined, corpus(...olds)).join('\n'), /Cụm từ rập.*ai cũng phải im/);
  assert.deepEqual(templateProblems(tale('e', 'Ở thị trấn này, mèo giữ chìa khoá. Đăng ký kênh nhé.'), undefined, corpus(...olds)), []);
});

test('the real 100-day videos of 18/12 are caught as one template', () => {
  const again = { ...read('examples/comic-history/stairs-100-days.json'), name: 'new-video' };
  assert.match(templateProblems(again, undefined, loadCorpus().filter((c) => c.name !== 'stairs-100-days')).join('\n'), /Câu cửa miệng.*back to day #/);
  const jog = read('examples/comic-history/jogging-100-days.json');
  const stairs = read('examples/comic-history/stairs-100-days.json');
  assert.match(checkVariety(stairs, { recent: [jog] }).join('\n'), /Scene order is 9\d% the same as "jogging-100-days"/);
});

test('every rewritten draft is its own video', () => {
  for (const file of fs.readdirSync(new URL('../examples/story-drafts/', import.meta.url)).filter((f) => f.endsWith('.json'))) {
    assert.deepEqual(templateProblems(read(`examples/story-drafts/${file}`)), [], file);
  }
});

test('a factual video names its sources; fiction does not have to', () => {
  const base = read('examples/story-drafts/zanzibar-bluff.json');
  assert.deepEqual(sourceProblems(base), []);
  assert.match(sourceProblems({ ...base, publish: { description: 'A short war.' } })[0], /nguồn/);
  assert.match(sourceProblems(habit('h', ['KNEES ACHE.']))[0], /nguồn/);
  assert.deepEqual(sourceProblems(read('examples/town/chai-nhua.json')), []);
  assert.match(storyProblems({ ...base, name: 'new-video', publish: {} }).join('\n'), /nêu nguồn/);
});

test('counters land within a second, whatever the brief asks', () => {
  const run = spawnSync('python3', ['-c', 'import sys; sys.path.insert(0, "tools/comic-history"); import render as r; print(r.counter_progress(0.9), r.counter_progress(0.9, 3.0), r.counter_progress(0.2))'], { encoding: 'utf8' });
  assert.equal(run.status, 0, run.stderr);
  assert.equal(run.stdout.trim(), '1.0 1.0 0.0');
});

test('a 100-day video may not end on the picture it opened with, in any format', () => {
  const old = read('examples/comic-history/jogging-100-days.json');
  assert.match(loopProblems(old)[0], /quay về cảnh đầu \(body3d lung ngày 100\)/);
  assert.match(storyProblems({ ...old, name: 'new-video' }).join('\n'), /quay về cảnh đầu/);
  assert.deepEqual(loopProblems(read('examples/story-drafts/stairs-one-sentence-100-days.json')), []);
  const formats = read('shotcraft/habit-formats.json').formats;
  for (const [name, f] of Object.entries(formats)) assert.ok(!/loop|split-answer/.test(f.ending) && f.split !== 'first-last', name);
});
