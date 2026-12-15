import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { test } from 'node:test';
import { checkBriefRetention, checkScenes, checkVisual, genreOf, numbersIn, rulesFor, loadRetentionRules } from '../tools/retention-rules.mjs';

const emu = JSON.parse(readFileSync('examples/longform/emu-war.json', 'utf8'));

test('longform genre: 16:9 format, long length, its own twist window', () => {
  const rules = rulesFor('longform');
  assert.equal(genreOf(emu), 'longform');
  assert.deepEqual(loadRetentionRules().formats.long.size, [1920, 1080]);
  assert.deepEqual(rules.length.seconds, [300, 1500]);
  assert.deepEqual(rules.twist.at, [0.5, 0.85]);
});

test('the Emu War brief passes the brief, visual and scene checks', () => {
  assert.deepEqual(checkBriefRetention(emu), []);
  assert.deepEqual(checkVisual(emu), []);
  assert.deepEqual(checkScenes(emu), []);
});

test('checkScenes wants scene types, acts, licensed media and the long format', () => {
  const b = structuredClone(emu);
  b.format = 'short';
  b.beats[0].scene = 'T9';
  delete b.beats[1].act;
  b.beats[2].scene = 'T8';
  b.beats[2].media = [{ file: 'newsreel.mp4' }];
  const problems = checkScenes(b).join('\n');
  assert.match(problems, /Beat 1 needs "scene"/);
  assert.match(problems, /act/);
  assert.match(problems, /licen/i);
  assert.match(problems, /long/);
  assert.deepEqual(checkScenes({ genre: 'history', beats: [] }), []);
});

test('checkVisual flags a puppet whose who is not in the cast', () => {
  const b = structuredClone(emu);
  b.beats[0].events.push({ do: 'puppet', who: 'napoleon', where: [0.5, 0.9], at: 1 });
  assert.match(checkVisual(b).join('\n'), /napoleon/);
});

test('numbersIn does not read an ordinal like 10th as a number', () => {
  assert.deepEqual(numbersIn('the 10th of December, the 1940s and 2,500 rounds'), ['2,500']);
});

test('sheets.py writes cast prompts: a role for people, a bird layout, straight cuts at the joints', () => {
  const tmp = mkdtempSync(path.join(os.tmpdir(), 'cast-'));
  try {
    const run = spawnSync('python3', ['tools/comic-history/sheets.py', 'examples/longform/emu-war.json', path.join(tmp, 's')],
      { encoding: 'utf8', env: { ...process.env, GEMINI_API_KEY: '', GOOGLE_API_KEY: '' } });
    assert.equal(run.status, 0, run.stderr);
    const prompts = JSON.parse(readFileSync(path.join(tmp, 's', 'prompts.json'), 'utf8'));
    assert.deepEqual(Object.keys(prompts).sort(), Object.keys(emu.comic.cast).sort());
    assert.match(prompts.meredith, /not a likeness of any real person/);
    assert.match(prompts.meredith, /cut straight across at its joint ends/);
    assert.match(prompts.emu, /three-toed foot/);
    assert.match(prompts.emu, /cartoon animal/);
    assert.doesNotMatch(prompts.emu, /upper arm runs/);
  } finally {
    rmSync(tmp, { recursive: true, force: true });
  }
});
