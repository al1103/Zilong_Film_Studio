// Phim "2D trên map 3D" (chủ repo 25/12: "config để sau này làm dạng như thế"): file cảnh kiểm được trước khi mở Blender,
// nhân vật bị cắt mép thì báo, và brief ghi look world25 rơi đúng hồ sơ có tra nguồn.
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import test from 'node:test';
import { factsProblems, whatifProblems } from '../tools/brief-gate.mjs';
import { intake } from '../tools/studio.mjs';

const hasPil = spawnSync('python3', ['-c', 'import PIL']).status === 0;
const py = (code) => {
  const r = spawnSync('python3', ['-c', `import sys, json; sys.path.insert(0, 'tools/world25')\n${code}`], { encoding: 'utf8', env: { ...process.env, PYTHONUTF8: '1' } });
  assert.equal(r.status, 0, r.stderr);
  return JSON.parse(r.stdout);
};

test('world25: cảnh mẫu đạt; bối cảnh, nhân vật, dáng, máy quay sai thì chặn', { skip: !hasPil }, () => {
  const [ok, bad] = py(`import run
s = json.load(open('examples/world25/lang-mai-rom.json', encoding='utf-8'))
ok = run.problems(s)
s['set'] = 'mars'; s['shots'][0]['camera']['follow'] = 'dog'
s['shots'][0]['actors'][1]['mood'] = [[0, 'point']]; s['shots'][0]['actors'][2]['id'] = 'wizard'
print(json.dumps([ok, run.problems(s)]))`);
  assert.deepEqual(ok, []);
  assert.equal(bad.length, 4);
});

test('world25: nhân vật bị cắt mép thì báo, trừ khi cố ý', { skip: !hasPil }, () => {
  const cuts = py(`import run
print(json.dumps(run.cut_off('BOX 10 1 hero -0.050 0.200 0\\nBOX 11 1 hero 0.100 0.300 0\\nBOX 10 1 elder 0.900 1.100 1\\n', .02)))`);
  assert.equal(cuts.length, 1);
  assert.match(cuts[0], /hero bị cắt mép ở khung 10/);
});

test('world25: mỗi người có đủ dáng mà file cảnh dùng', { skip: !hasPil }, () => {
  const names = py(`import run, cast, tempfile, os, io, contextlib
d = tempfile.mkdtemp()
with contextlib.redirect_stdout(io.StringIO()): cast.main(['cast.py', d])
print(json.dumps([os.listdir(d), {k: sorted(v) for k, v in run.POSES.items()}]))`);
  const [files, poses] = names;
  for (const [who, list] of Object.entries(poses)) for (const m of list) assert.ok(files.includes(`${who}-${m}.png`), `${who}-${m}`);
  for (const f of ['hero-point.png', 'hero-walk15.png', 'hero-calm-free.png']) assert.ok(files.includes(f), f);
});

test('world25: brief look world25 vào hồ sơ whatif, bắt buộc tra nguồn; truyện thường không đổi', () => {
  const s = intake({ brief: { genre: 'story', look: 'world25' } });
  assert.equal(s.profile, 'whatif');
  assert.equal(s.gates.A0.status, 'open');
  assert.equal(intake({ genre: 'story' }).profile, 'story');
  const c = JSON.parse(fs.readFileSync('opuscraft.config.json', 'utf8')).world25;
  assert.deepEqual(c.res, [1080, 1920]);
});

test('world25: truyện là phần quyết định: thiếu khung truyện, thiếu nguồn hoặc trùng tập cũ thì chặn (chủ repo 25/12)', () => {
  const film = { name: 'a', look: 'world25', genre: 'story', publish: { description: 'A what-if. Sources: x.' },
    whatif: { knows: 'germs cause fever', needs: 'save a sick child tonight', backfires: 'villagers think boiling water is witchcraft', pays: 'he loses his only friend', duel: 'the mother version lost at the second line' } };
  assert.deepEqual(whatifProblems(film, []), []);
  assert.equal(whatifProblems({ ...film, whatif: undefined, publish: {} }, []).length, 6);
  assert.match(whatifProblems({ ...film, name: 'b' }, [film]).join(), /trùng khung với "a"/);
  const other = { ...film, name: 'c', whatif: { ...film.whatif, needs: 'cross the frozen river before dawn', backfires: 'his phone light draws the raiders', pays: 'the phone sinks forever' } };
  assert.deepEqual(whatifProblems(other, [film]), []);
  assert.deepEqual(whatifProblems({ genre: 'story' }, [film]), []);
  assert.equal(factsProblems(film, 'khong-co.json').length, 1);
});

test('world25: chưa có truyện thì từ chối dựng phim', { skip: !hasPil }, () => {
  const r = spawnSync('python3', ['tools/world25/run.py', 'examples/world25/lang-mai-rom.json'], { encoding: 'utf8', env: { ...process.env, PYTHONUTF8: '1' } });
  assert.equal(r.status, 1);
  assert.match(r.stderr, /chưa có truyện/);
});
