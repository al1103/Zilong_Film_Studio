import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { spawnSync } from 'node:child_process';
import { craftProblems, storyProblems } from '../tools/brief-gate.mjs';
import { lookOf } from '../tools/collage/look.mjs';

const read = (p) => fs.readFileSync(new URL(`../${p}`, import.meta.url), 'utf8');
const brief = JSON.parse(read('examples/collage/mona-lisa-theft.json'));
const python = (code) => {
  const out = spawnSync('python3', ['-c', `import json,sys\nsys.path.insert(0,'tools/collage')\nimport build\n${code}`], { encoding: 'utf8' });
  assert.equal(out.status, 0, out.stderr);
  return JSON.parse(out.stdout);
};
const plan = () => python("print(json.dumps(build.plan(json.load(open('examples/collage/mona-lisa-theft.json')))))");

test('the collage example passes the story gate', () => {
  assert.deepEqual(storyProblems(brief), []);
});

test('a plan covers the film without gaps: beats, captions, one dive after the tear, paper wipes elsewhere', () => {
  const film = plan();
  assert.equal(film.scenes.length, brief.beats.length);
  film.scenes.slice(1).forEach((s, i) => assert.equal(s.start, film.scenes[i].end));
  assert.ok(film.end >= 43 && film.end <= 65, `${film.end}s`);
  assert.equal(film.captions.map((c) => c[2]).join(' '), brief.beats.map((b) => b.narration).join(' '));
  const tear = film.scenes.findIndex((s) => s.tear);
  assert.ok(film.scenes[tear + 1].z < film.scenes[tear].z, 'the next place is behind the hole');
  assert.equal(film.wipes.length, brief.beats.length - 2);
  assert.ok(film.scenes[tear].scraps.every((s) => s.z < 0.03), 'no scrap in front of the torn picture');
});

test('something new lands in every beat, and ransom words fit the frame', () => {
  for (const s of plan().scenes) assert.ok(s.items.length + s.words.length + (s.tear ? 1 : 0) >= 2, `beat at ${s.start}s`);
  const [x, h] = python('print(json.dumps(build.place_letters([0.8]*9, 0.8)))');
  assert.ok(x.at(-1) + 0.4 * h / 0.8 <= 1.66 && x[0] - 0.4 * h / 0.8 >= -1.66, `${x}`);
});

test('the plan gate: nothing new for more than 3 s, a weak first frame and a long beat are all stopped before drawing', () => {
  const film = plan();
  const marks = [...film.changes, film.end];
  marks.slice(1).forEach((t, i) => assert.ok(t - marks[i] <= 3.0, `gap ${marks[i]}-${t}`));
  const found = python(`
b=json.load(open('examples/collage/mona-lisa-theft.json'))
good=build.plan_problems(b, build.plan(b))
b['beats'][0]['collage']['word']=''
b['beats'][1]['narration']=' '.join(['word']*40)
b['beats'][1]['collage']['pieces']=[{'image':'door'}]
print(json.dumps([good, build.plan_problems(b, build.plan(b))]))`);
  assert.deepEqual(found[0], []);
  assert.match(found[1].join(' '), /40 từ/);
  assert.match(found[1].join(' '), /Nhịp 1 chưa có chữ/);
  assert.match(found[1].join(' '), /nhiều nhịp/);
});

test('missing pictures are listed with a prompt and stop the build', () => {
  const out = spawnSync('python3', ['tools/collage/build.py', 'assets', 'examples/collage/mona-lisa-theft.json', '--assets', 'test/no-such-folder'], { encoding: 'utf8' });
  assert.equal(out.status, 1);
  assert.match(out.stdout, /painting\.mask\.png/);
  assert.match(out.stdout, /Black-and-white press photograph/);
});

test('the skill author\'s engine and pictures are not in the repo', () => {
  assert.deepEqual(fs.readdirSync(new URL('../tools/collage', import.meta.url)).filter((f) => /engine\.js|collage\.py|three/.test(f)), []);
});

test('new history Shorts take the collage look; drawn films, long films and own looks do not', () => {
  const comic = { historyLook: 'collage', drawnFilms: ['cannae'] };
  assert.equal(lookOf({ name: 'new-one', genre: 'history' }, comic), 'collage');
  assert.equal(lookOf({ name: 'cannae' }, comic), 'page');
  assert.equal(lookOf({ name: 'long-one', format: 'long' }, comic), '');
  assert.equal(lookOf({ name: 'tale', genre: 'story' }, comic), '');
  assert.equal(lookOf({ name: 'x', comic: { look: 'page' } }, comic), 'page');
  // the drawn-puppet craft rules do not block a collage brief
  const brief = { name: 'new-one', comic: { panels: [], look: 'collage' }, beats: [{ events: [{ do: 'puppet' }] }] };
  assert.deepEqual(craftProblems(brief), []);
  assert.match(read('make-collage.sh'), /GATE_LOOK=collage[^]*brief-gate\.mjs/);
});

test('the camera changes angle from beat to beat, and stays level around a torn picture', () => {
  const film = plan();
  const tear = film.scenes.findIndex((s) => s.tear);
  assert.deepEqual(film.scenes[tear].camera.slice(0, 2), ['level', 'level']);
  assert.deepEqual(film.scenes[tear + 1].camera.slice(0, 2), ['level', 'level']);
  assert.ok(new Set(film.scenes.map((s) => s.camera.slice(0, 2).join('>'))).size >= 3);
  const angled = film.camera.filter((k) => Math.abs(k[1]) > 3 || Math.abs(k[2]) > 3);
  assert.ok(angled.length >= 4, 'the camera really moves off the middle');
  const own = python("b=json.load(open('examples/collage/mona-lisa-theft.json'))\nb['beats'][1].setdefault('collage',{})['angle']='high'\nprint(json.dumps(build.plan(b)['scenes'][1]['camera']))");
  assert.deepEqual(own.slice(0, 2), ['high', 'high']);
});
