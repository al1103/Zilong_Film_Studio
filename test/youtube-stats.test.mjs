import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { drops, fromCsv, learned, parseCurve, report, saidDuring, upsert } from '../tools/youtube-stats.mjs';

const curve = parseCurve('0:100,4:95,8:50,12:40,30:30');
const video = { name: 'zanzibar-38-minutes', title: 'Made-up numbers', stayed: 41, curve };

test('a curve typed by hand gives the stretch where viewers left, and what was said then', () => {
  assert.deepEqual(drops(curve, { count: 1 }), [{ from: 4, to: 8, start: 95, stop: 50 }]);
  assert.throws(() => parseCurve('0-100'), /giây:phần trăm/);
  const script = JSON.parse(fs.readFileSync(new URL('../examples/comic-history/zanzibar-38-minutes.json', import.meta.url), 'utf8'));
  assert.match(saidDuring(script, { from: 8, to: 12 }), /an island off East Africa/);
  assert.match(report([video]), /Rơi nhanh ở giây 4–8:\*\* 95% xuống 50%, lúc đó đang nói: "One side had five hundred/);
});

test('what the prompts learn says how few videos it rests on, and nothing when there are none', () => {
  assert.deepEqual(learned({ videos: [] }), []);
  const lines = learned({ genre: 'history', videos: [video] }).join('\n');
  assert.match(lines, /1 history video; too few to prove a pattern/);
  assert.match(lines, /41% stayed to watch/);
});

test('add keeps the earlier numbers, import reads a Studio export, and the file stays out of git', () => {
  const twice = upsert(upsert([], video, '2026-01-01'), { name: video.name, stayed: 45, views: undefined }, '2026-01-02');
  assert.equal(twice[0].stayed, 45);
  assert.deepEqual(twice[0].curve, curve);
  assert.deepEqual(twice[0].history, [{ updated: '2026-01-01', stayed: 41, views: undefined }]);
  const [row] = fromCsv('Content,Video title,Video publish time,Views,Stayed to watch (%),Average percentage viewed (%)\nabc,"War, retold","Dec 18, 2026","1,200",41.5,60\n');
  assert.deepEqual(row, { id: 'abc', title: 'War, retold', published: 'Dec 18, 2026', views: 1200, stayed: 41.5, avg: 60 });
  assert.match(fs.readFileSync(new URL('../.gitignore', import.meta.url), 'utf8'), /data\/youtube-stats\*\.json/);
  const file = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'stats-')), 's.json');
  const run = (...args) => spawnSync('node', ['tools/youtube-stats.mjs', ...args], { encoding: 'utf8', env: { ...process.env, YOUTUBE_STATS: file } });
  assert.equal(run('add', 'examples/comic-history/zanzibar-38-minutes.json', '--stayed', '41', '--curve', '0:100,4:95,8:50').status, 0);
  assert.equal(JSON.parse(fs.readFileSync(file, 'utf8')).videos[0].name, 'zanzibar-38-minutes');
  const bad = run('add', 'x', '--stayed', '140');
  assert.equal(bad.status, 1);
  assert.match(bad.stderr, /từ 0 đến 100/);
});
