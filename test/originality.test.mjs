import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { deliveredFilms, loadCorpus, loadOriginality, originalityProblems, recentlyUsed, rememberDelivery, templateProblems, uploadDate, wornOpeners } from '../tools/sameness.mjs';
import { ownerReminders } from '../tools/giao-check.mjs';
import { storyPrompt } from '../tools/write-drawn.mjs';
import { loadRetentionRules } from '../tools/retention-rules.mjs';

const rules = loadRetentionRules();
const config = loadOriginality();
const beats = (lines, places) => lines.map((narration, i) => ({ narration, ...(places ? { place: places[i] } : {}) }));
const film = (name, lines, places) => ({ name, brief: { name, beats: beats(lines, places) } });
const places = ['walls', 'hall', 'walls', 'field', 'camp', 'street'];
const lines = (first) => [first, 'b c', 'd e', 'f g', 'h i', 'j k'];
const corpus = [
  film('a', lines('This man waits.'), places),
  film('b', lines('This ship sinks.')),
  film('c', lines('This wall falls.')),
  film('d', lines('Two kings argue.')),
];

test('một từ mở đầu đã dùng quá nhiều thì chặn, câu chào loạt và cách mở khác thì không', () => {
  assert.deepEqual(wornOpeners(corpus, rules, config), ['this']);
  const check = (first) => originalityProblems({ name: 'new', beats: beats(lines(first)) }, rules, corpus, config).join(' ');
  assert.match(check('This goose screams.'), /Mở đầu cùng khuôn/);
  assert.equal(check('A goose screams.'), '');
  assert.equal(check('Ở thị trấn này ai cũng ngủ.'), '');
});

test('bố cục nơi chốn gần y hệt video cũ thì chặn dù lời đã đổi', () => {
  const check = (where) => originalityProblems({ name: 'new', beats: beats(lines('A goose screams.'), where) }, rules, corpus, config).join(' ');
  assert.match(check(places), /Bố cục lặp/);
  assert.match(check(places.map((p, i) => `${p}-${i + 1}`)), /Bố cục lặp/);
  assert.equal(check(['home', 'office', 'harbour', 'walls', 'brewery', 'hall']), '');
});

test('câu sáo bị chặn; góc riêng chỉ chặn khi ownerTake là require', () => {
  const brief = { name: 'new', beats: beats(['A goose screams.', 'But here’s the thing.', 'x y']) };
  assert.match(originalityProblems(brief, rules, corpus, config).join(' '), /Câu sáo.*but here's the thing/);
  const plain = { name: 'new', beats: beats(lines('A goose screams.')) };
  assert.deepEqual(originalityProblems(plain, rules, corpus, config), []);
  const strict = { ...config, ownerTake: 'require' };
  assert.match(originalityProblems(plain, rules, corpus, strict).join(' '), /góc riêng/);
  assert.deepEqual(originalityProblems({ ...plain, publish: { take: 'Tôi từng nuôi ngỗng.' } }, rules, corpus, strict), []);
});

test('truyện phim vẽ và cắt giấy cũng nằm trong kho so sánh: chép lại đổi tên thì chặn', () => {
  const names = loadCorpus().map((c) => c.name);
  for (const name of ['the-monk-who-flew', 'mona-lisa-theft']) assert.ok(names.includes(name), name);
  const file = new URL('../examples/drawn-stories/the-monk-who-flew.story.json', import.meta.url);
  const copy = { ...JSON.parse(fs.readFileSync(file, 'utf8')), name: 'ban-chep' };
  assert.match(templateProblems(copy, rules).join(' '), /Làm bằng khuôn/);
});

test('người viết được dặn trước, và khi giao thì nhắc việc của chủ kênh', () => {
  assert.match(storyPrompt('T', 'S'), /must not start with: "this"/);
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'take-'));
  const file = path.join(dir, 'x.json');
  fs.writeFileSync(file, JSON.stringify({ publish: { take: 'Tôi từng nuôi ngỗng.' } }));
  assert.match(ownerReminders(file).join(' '), /nuôi ngỗng/);
  assert.match(ownerReminders(undefined).join(' '), /ý kiến hoặc trải nghiệm/);
});

test('video đã giao vào sổ: chạy lại giữ ngày cũ, ngày đăng giãn theo pace', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'log-'));
  const now = new Date(2026, 11, 24, 12);
  const give = (name, more = {}) => rememberDelivery({ name, ...more }, { dir, config, now });
  assert.equal(give('a').publishAfter, '2026-12-24');
  assert.equal(give('b').publishAfter, '2026-12-25');
  assert.equal(give('a').publishAfter, '2026-12-24');
  assert.deepEqual(deliveredFilms(dir).map((f) => f.name).sort(), ['a', 'b']);
  assert.equal(uploadDate(['2026-12-31'], 1, '2026-12-31'), '2027-01-01');
  assert.equal(uploadDate(['2026-12-24'], 2, '2026-12-24'), '2026-12-24');
});

test('làm hàng loạt: trùng tiêu đề, kiểu truyện và bối cảnh vừa dùng thì chặn; dựng lại phim đã giao thì không', () => {
  const done = (name, shape, setting, at) => ({ name, delivered: { at }, brief: { name, shape, comic: { setting: { style: setting } }, publish: { title: `Title ${name}` }, beats: [] } });
  const log = [done('one', 'trap', 'rome', '1'), done('two', 'mystery', 'london-1814', '2'), done('three', 'clock', 'london-1666', '3')];
  assert.deepEqual(recentlyUsed(log, config), { shape: ['mystery', 'clock'], setting: ['london-1666'] });
  const check = (more) => originalityProblems({ name: 'new', beats: beats(lines('A goose screams.')), ...more }, rules, log, config).join(' ');
  assert.match(check({ shape: 'clock' }), /Kiểu truyện "clock"/);
  assert.equal(check({ shape: 'trap', setting: 'rome' }), '');
  assert.match(check({ comic: { setting: { style: 'london-1666' } } }), /Bối cảnh "london-1666"/);
  assert.match(check({ publish: { title: 'title ONE' } }), /Trùng tiêu đề/);
  assert.equal(originalityProblems({ name: 'two', shape: 'clock', beats: [] }, rules, log, config).join(' '), '');
});

test('kho so sánh đọc sổ và không đếm một phim hai lần', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'log-'));
  process.env.OPUSCRAFT_LOG_DIR = dir;
  try {
    rememberDelivery({ name: 'the-monk-who-flew', shape: 'mystery', beats: [] }, { dir, config });
    rememberDelivery({ name: 'only-in-log', shape: 'bluff', beats: [] }, { dir, config });
    const names = loadCorpus().map((c) => c.name);
    assert.equal(names.filter((n) => n === 'the-monk-who-flew').length, 1);
    assert.ok(names.includes('only-in-log'));
    assert.match(storyPrompt('T', 'S'), /Do not use shape/);
  } finally {
    delete process.env.OPUSCRAFT_LOG_DIR;
  }
});
