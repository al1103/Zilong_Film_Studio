import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { test } from 'node:test';
import { checkBriefRetention } from '../tools/retention-rules.mjs';
import { checkSeries } from '../tools/series-check.mjs';

const dir = 'examples/comic-history';
const examples = readdirSync(dir).filter((f) => f.endsWith('.json'));

test('comic-history examples follow the retention rules', () => {
  assert.ok(examples.length >= 3);
  for (const file of examples) {
    const brief = JSON.parse(readFileSync(path.join(dir, file), 'utf8'));
    assert.deepEqual(checkBriefRetention(brief), [], file);
    if (['kinetic', '3d'].includes(brief.comic?.look) || brief.genre === 'habit') continue; // kinetic, 3d and habit Shorts have no map panels
    assert.ok(brief.comic?.panels?.length, `${file} has panels`);
    const ids = new Set(brief.comic.panels.map((p) => p.id));
    for (const beat of brief.beats) assert.ok(ids.has(beat.camera.panel), `${file}: ${beat.camera.panel}`);
  }
});

test('region.py shifts western shapes for views across the 180th meridian', () => {
  const tmp = mkdtempSync(path.join(os.tmpdir(), 'region-'));
  try {
    const square = (x, y) => [[[x, y], [x + 1, y], [x + 1, y + 1], [x, y + 1], [x, y]]];
    const countries = { type: 'FeatureCollection', features: [
      { properties: { ADM0_A3: 'WST' }, geometry: { type: 'Polygon', coordinates: square(-178, 28) } },
      { properties: { ADM0_A3: 'FAR' }, geometry: { type: 'Polygon', coordinates: square(10, 50) } },
    ] };
    const brief = { comic: { panels: [{ id: 'p', kind: 'atlas', center: [182, 28.5], spanDeg: 6 }] } };
    writeFileSync(path.join(tmp, 'c.geojson'), JSON.stringify(countries));
    writeFileSync(path.join(tmp, 'b.json'), JSON.stringify(brief));
    const run = spawnSync('python3', ['tools/comic-history/region.py', path.join(tmp, 'b.json'), path.join(tmp, 'r.json'), path.join(tmp, 'c.geojson')], { encoding: 'utf8' });
    assert.equal(run.status, 0, run.stderr);
    const region = JSON.parse(readFileSync(path.join(tmp, 'r.json'), 'utf8'));
    assert.deepEqual(Object.keys(region), ['WST']);
    const xs = region.WST.coordinates.flat(2).map(([x]) => x);
    assert.ok(Math.min(...xs) >= 182);
  } finally {
    rmSync(tmp, { recursive: true, force: true });
  }
});

test('comic-history examples carry a publishing kit and a series tag', () => {
  for (const file of examples) {
    const brief = JSON.parse(readFileSync(path.join(dir, file), 'utf8'));
    assert.equal(brief.publish?.thumbnails?.length, 3, file);
    for (const t of brief.publish.thumbnails) {
      const n = t.text.split(/\s+/).length;
      assert.ok(n >= 2 && n <= 4, `${file}: "${t.text}" has ${n} words`);
    }
    assert.ok(brief.series?.kind && brief.series?.lang, file);
  }
});

test('series check: no same subject or same era and kind back to back, one language', () => {
  const b = (name, kind, era, subject, lang = 'en') => ({ name, series: { kind, era, subject, lang } });
  assert.deepEqual(checkSeries([b('cannae', 'battle', 'ancient', 'Rome'), b('pyramids', 'curiosity', 'ancient', 'Egypt'),
    b('midway', 'battle', 'modern', 'Pacific War')]), []);
  const twoRome = checkSeries([b('cannae', 'battle', 'ancient', 'Rome'), b('teutoburg', 'battle', 'ancient', 'Rome')]);
  assert.match(twoRome.join(' '), /both about Rome/);
  const sameEra = checkSeries([b('cannae', 'battle', 'ancient', 'Rome'), b('gaugamela', 'battle', 'ancient', 'Persia')]);
  assert.match(sameEra.join(' '), /both ancient battles/);
  const three = checkSeries([b('a', 'battle', 'ancient', 'A'), b('b', 'battle', 'modern', 'B'), b('c', 'battle', 'medieval', 'C')]);
  assert.match(three.join(' '), /3 battles in a row/);
  const mixed = checkSeries([b('a', 'battle', 'ancient', 'A'), b('b', 'border', 'modern', 'B', 'vi')]);
  assert.match(mixed.join(' '), /mixes en and vi/);
});

test('kit.py writes captions, the kit text and three thumbnails', { skip: spawnSync('ffmpeg', ['-version']).status !== 0 }, () => {
  const tmp = mkdtempSync(path.join(os.tmpdir(), 'kit-'));
  try {
    const video = path.join(tmp, 'film.mp4');
    const made = spawnSync('ffmpeg', ['-v', 'error', '-f', 'lavfi', '-i', 'color=c=0xF1E8D2:s=1080x1920:d=3', '-pix_fmt', 'yuv420p', video]);
    assert.equal(made.status, 0, String(made.stderr));
    const brief = { name: 'test', title: 'Six minutes at Midway', beats: [{ role: 'hook', narration: 'Six minutes.' }, { role: 'twist' }, { role: 'payoff' }],
      comic: { sides: { A: { name: 'United States' }, B: { name: 'Japan' } } },
      publish: { thumbnails: [{ text: '4 carriers vs 3' }, { text: 'Six minutes at Midway', at: 1 }] } };
    const timeline = { beats: [0.25, 1, 2], end: 3, music: 'mystery', captions: [[0.25, 1.2, 'Six minutes.'], [1.2, 2.5, 'That is all it took.']] };
    writeFileSync(path.join(tmp, 'b.json'), JSON.stringify(brief));
    writeFileSync(path.join(tmp, 't.json'), JSON.stringify(timeline));
    const run = spawnSync('python3', ['tools/comic-history/kit.py', path.join(tmp, 'b.json'), path.join(tmp, 't.json'), video], { encoding: 'utf8' });
    assert.equal(run.status, 0, run.stderr);
    const out = JSON.parse(run.stdout);
    assert.equal(out.thumbnails.length, 3);
    assert.match(out.problems.join(' '), /thumbnail 2 .* repeats the title/);
    const srt = readFileSync(path.join(tmp, 'film.srt'), 'utf8');
    assert.match(srt, /^1\n00:00:00,250 --> 00:00:01,200\nSix minutes\.\n/);
    const kit = readFileSync(path.join(tmp, 'film.kit.md'), 'utf8');
    assert.match(kit, /## Tags\ntest, history, battle, map, shorts, united states, japan/);
    // a comic timeline keeps the score's name as a string (18/12: kit.py crashed on it)
    assert.match(kit, /Music and sound: original, made in code \(tools\/comic-history\/audio\.py\) \(mystery\)/);
    for (const n of [1, 2, 3]) assert.ok(readdirSync(tmp).includes(`film-thumb-${n}.png`));
  } finally {
    rmSync(tmp, { recursive: true, force: true });
  }
});

test('series check: a brief that reuses another brief\'s wording is flagged as reused content', () => {
  const b = (name, kind, subject, narration) => ({ name, series: { kind, era: 'modern', subject, lang: 'en' }, beats: [{ narration }] });
  const fresh = checkSeries([
    b('nemo', 'curiosity', 'Point Nemo', 'The loneliest spot in the ocean is closer to astronauts than to any person.'),
    b('zanzibar', 'battle', 'Zanzibar', 'The shortest war in history was over before most people finished breakfast.'),
  ]);
  assert.deepEqual(fresh, []);
  const copied = checkSeries([
    b('nemo', 'curiosity', 'Point Nemo', 'The loneliest spot in the ocean is closer to astronauts than to any person.'),
    b('nemo-2', 'battle', 'Ocean', 'Fun fact: the loneliest spot in the ocean is closer to astronauts than to anyone.'),
  ]);
  assert.match(copied.join(' '), /nemo-2 repeats 8\+ words of nemo/);
});

test('page look: a speech bubble fits its text and its tail points at the speaker', { skip: spawnSync('python3', ['-c', 'import PIL']).status !== 0 }, () => {
  const code = [
    'import sys; sys.path.insert(0, "tools/comic-history")',
    'import render as r',
    'w, h = r.bubble_box("NOW IT IS MINE!", 60)',
    'spr, (ox, oy) = r.bubble_sprite("NOW IT IS MINE!", (100, 100, w, h), (160, 400), 60, 1)',
    'print(int(w), int(h), spr.width, spr.height, int(ox), int(oy))',
  ].join('\n');
  const out = spawnSync('python3', ['-c', code], { encoding: 'utf8' });
  assert.equal(out.status, 0, out.stderr);
  const [w, h, sw, sh, ox, oy] = out.stdout.trim().split(' ').map(Number);
  assert.ok(w > 200 && h > 60, `box ${w}x${h}`);
  assert.ok(sw >= w && sh > h, 'the sprite holds the card and its tail');
  assert.ok(ox <= 100 && oy <= 100 && oy + sh > 100 + h, 'the tail hangs below the card, toward the mouth');
});

test('history briefs default to the collage look (owner, 23/12; "page" before that)', () => {
  const config = JSON.parse(readFileSync('opuscraft.config.json', 'utf8'));
  assert.equal(config.comic.historyLook, 'collage');
  assert.match(readFileSync('make-comic.sh', 'utf8'), /collage\/look\.mjs[^]*exec bash make-collage\.sh/);
});
