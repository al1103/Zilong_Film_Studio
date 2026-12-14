import assert from 'node:assert/strict';
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { resolveStyle } from '../tools/resolve-style.mjs';
import { validateTheme } from '../src/lemoThemes.js';
import { mapBeatFrameToSceneFrame } from '../src/briefVideoUtils.js';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const ANALYZER = path.join(ROOT, 'tools', 'analyze-brief.mjs');

test('mapBeatFrameToSceneFrame spans the full scene range for normal and short beats', () => {
  assert.equal(mapBeatFrameToSceneFrame(0, 90, 300), 0);
  assert.equal(mapBeatFrameToSceneFrame(89, 90, 300), 299);
  assert.equal(mapBeatFrameToSceneFrame(14, 30, 300), 144);
  assert.equal(mapBeatFrameToSceneFrame(29, 30, 300), 299);
  assert.equal(mapBeatFrameToSceneFrame(0, 1, 300), 0);
  assert.equal(mapBeatFrameToSceneFrame(-10, 90, 300), 0);
  assert.equal(mapBeatFrameToSceneFrame(1000, 90, 300), 299);

  let previous = -1;
  for (let frame = 0; frame < 30; frame++) {
    const mapped = mapBeatFrameToSceneFrame(frame, 30, 300);
    assert.ok(mapped >= 0 && mapped <= 299);
    assert.ok(mapped >= previous);
    previous = mapped;
  }
});

test('mapBeatFrameToSceneFrame rejects invalid frame counts', () => {
  assert.throws(() => mapBeatFrameToSceneFrame(0, 0, 300), /beatFrameCount/);
  assert.throws(() => mapBeatFrameToSceneFrame(0, 90, 0), /sceneFrameCount/);
  assert.throws(() => mapBeatFrameToSceneFrame(Number.NaN, 90, 300), /localFrame/);
});

test('brief analysis ranks both libraries and returns a renderable winner for each', () => {
  const directory = mkdtempSync(path.join(os.tmpdir(), 'opuscraft-brief-'));
  try {
    const scriptPath = path.join(directory, 'audio-story.json');
    const outputPath = path.join(directory, 'selection.json');
    writeFileSync(scriptPath, JSON.stringify({
      name: 'audio-story',
      title: 'Âm thanh trong đêm',
      brief: { subject: 'data', archetype: 'explainer', rhythm: 'vo', shot: 4.5, energy: 'mid' },
      beats: [
        { id: 'wave', title: 'Đọc phổ tần số', focus: ['âm thanh', 'phổ', 'sóng'], categories: ['data', 'interaction'] },
        { id: 'fingerprint', title: 'Ghép vân tay âm thanh', focus: ['vân tay', 'database'], categories: ['data', 'typography'] },
      ],
    }));

    const result = spawnSync(process.execPath, [ANALYZER, scriptPath, outputPath], { encoding: 'utf8' });
    assert.equal(result.status, 0, `${result.stdout}\n${result.stderr}`);
    const selection = JSON.parse(readFileSync(outputPath, 'utf8'));
    assert.equal(selection.scriptName, 'audio-story');
    assert.equal(selection.lemo.candidatesScored, 99);
    assert.equal(selection.shotcraft.candidatesScored, 150);
    assert.ok(selection.lemo.id);
    assert.ok(selection.shotcraft.id);
    assert.equal(selection.lemo.renderable, true);
    assert.ok(['dom', '3d'].includes(selection.lemo.renderMode.mode));
    assert.ok(Number.isFinite(selection.lemo.renderMode.scores.dom));
    assert.ok(Number.isFinite(selection.lemo.renderMode.scores.three));
    assert.ok(selection.lemo.renderMode.why.length > 0);
    assert.ok(selection.lemo.title.length > 0);
    assert.ok([
      'flat-graphic', 'paper-hand', 'print-ink', 'stage-3d',
      'screen-type', 'camera-real', 'toon-sprite',
    ].includes(selection.lemo.family));
    assert.ok(['lowpoly-island', 'dark-keynote', 'neon-tubes'].includes(selection.lemo.gradeStyle));
    assert.doesNotThrow(() => validateTheme(selection.lemo.theme));
    assert.equal(selection.lemo.theme.family, selection.lemo.family);
    assert.equal(resolveStyle(selection.lemo.id).id, selection.lemo.id);
    assert.ok(['lowpoly-island', 'dark-keynote', 'neon-tubes'].includes(selection.shotcraft.renderAdapter));
    assert.ok(['dom', '3d'].includes(selection.shotcraft.renderMode.mode));
    assert.ok(Number.isFinite(selection.shotcraft.renderMode.scores.dom));
    assert.ok(Number.isFinite(selection.shotcraft.renderMode.scores.three));
    assert.ok(selection.shotcraft.renderMode.why.length > 0);
    assert.equal(selection.video.durationInFrames, 270);
    assert.equal(selection.video.width, 1080);
    assert.equal(selection.video.height, 1920);
    assert.equal(selection.top.shotcraft[0].id, selection.shotcraft.id);
    assert.equal(selection.top.lemo[0].id, selection.lemo.id);
    assert.equal(selection.top.lemo.length, 5);
    assert.equal(new Set(selection.top.lemo.map((row) => row.id)).size, 5);
    assert.ok(readFileSync(outputPath.replace(/\.json$/, '.md'), 'utf8').includes(selection.lemo.id));
    const report = readFileSync(outputPath.replace(/\.json$/, '.md'), 'utf8');
    assert.match(report, /Render mode: \*\*(DOM|3D)\*\*/);
    assert.match(result.stdout, /mode (dom|3d)/);

    for (const variant of ['lemo', 'shotcraft']) {
      const propsResult = spawnSync(
        process.execPath,
        [path.join(ROOT, 'tools', 'brief-props.mjs'), outputPath, variant],
        { encoding: 'utf8' }
      );
      assert.equal(propsResult.status, 0, propsResult.stderr);
      const props = JSON.parse(propsResult.stdout);
      assert.equal(props.renderMode.mode, selection[variant].renderMode.mode);
      assert.ok(props.renderMode.scores);
    }
  } finally {
    rmSync(directory, { recursive: true, force: true });
  }
});

test('brief analysis rejects missing beats and unsupported brief fields', () => {
  const directory = mkdtempSync(path.join(os.tmpdir(), 'opuscraft-brief-invalid-'));
  try {
    const scriptPath = path.join(directory, 'invalid.json');
    writeFileSync(scriptPath, JSON.stringify({ name: 'invalid', brief: { subject: 'unknown' }, beats: [{ title: 'x' }] }));
    const result = spawnSync(process.execPath, [ANALYZER, scriptPath, path.join(directory, 'selection.json')], { encoding: 'utf8' });
    assert.notEqual(result.status, 0);
    assert.match(result.stderr, /Brief field "subject"/);
  } finally {
    rmSync(directory, { recursive: true, force: true });
  }
});

test('brief analysis rejects output paths that are not .json', () => {
  const directory = mkdtempSync(path.join(os.tmpdir(), 'opuscraft-brief-path-'));
  try {
    const scriptPath = path.join(directory, 'brief.json');
    const outputPath = path.join(directory, 'selection');
    writeFileSync(scriptPath, JSON.stringify({
      name: 'path-check',
      brief: { subject: 'data', archetype: 'explainer' },
      beats: [{ title: 'x' }],
    }));
    const result = spawnSync(process.execPath, [ANALYZER, scriptPath, outputPath], { encoding: 'utf8' });

    assert.notEqual(result.status, 0);
    assert.match(result.stderr, /\.json/);
    assert.equal(existsSync(outputPath), false);
  } finally {
    rmSync(directory, { recursive: true, force: true });
  }
});

test('brief analysis validates beat overrides, categories, and unknown fields', () => {
  const directory = mkdtempSync(path.join(os.tmpdir(), 'opuscraft-brief-beats-'));
  try {
    const invalidBeats = [
      { title: 'bad subject', subject: 'not-a-subject' },
      { title: 'bad category', categories: ['not-a-category'] },
      { title: 'bad field', typoOverride: true },
      { title: 'bad focus', focus: 'not-an-array' },
      { title: 'bad shot', shot: 0 },
    ];
    for (const [index, beat] of invalidBeats.entries()) {
      const scriptPath = path.join(directory, `invalid-${index}.json`);
      writeFileSync(scriptPath, JSON.stringify({
        name: `invalid-${index}`,
        brief: { subject: 'data', archetype: 'explainer' },
        beats: [beat],
      }));
      const result = spawnSync(
        process.execPath,
        [ANALYZER, scriptPath, path.join(directory, `selection-${index}.json`)],
        { encoding: 'utf8' }
      );
      assert.notEqual(result.status, 0, `beat ${index} should fail`);
      assert.match(result.stderr, /Beat/);
    }
  } finally {
    rmSync(directory, { recursive: true, force: true });
  }
});

test('Shazam Lemo selection carries semantic evidence and resolves the former tie', () => {
  const directory = mkdtempSync(path.join(os.tmpdir(), 'opuscraft-brief-shazam-'));
  try {
    const outputPath = path.join(directory, 'selection.json');
    const result = spawnSync(
      process.execPath,
      [ANALYZER, path.join(ROOT, 'shotcraft/scripts/shazam.json'), outputPath],
      { encoding: 'utf8' }
    );
    assert.equal(result.status, 0, `${result.stdout}\n${result.stderr}`);
    const selection = JSON.parse(readFileSync(outputPath, 'utf8'));

    assert.ok(selection.lemo.matchedTermCount > 0);
    assert.ok(selection.lemo.why.some((reason) => reason.includes('khớp')));
    assert.equal(selection.lemo.tieCount, 1);
    assert.equal(new Set(selection.top.lemo.map((row) => row.id)).size, selection.top.lemo.length);
  } finally {
    rmSync(directory, { recursive: true, force: true });
  }
});

test('report discloses the generic simulation when the 3D mode wins', () => {
  const directory = mkdtempSync(path.join(os.tmpdir(), 'opuscraft-brief-3d-'));
  try {
    const scriptPath = path.join(directory, 'spatial.json');
    const outputPath = path.join(directory, 'selection.json');
    writeFileSync(scriptPath, JSON.stringify({
      name: 'spatial',
      brief: { subject: 'object', archetype: 'demo' },
      beats: [{
        title: 'Orbit the 3D model in depth',
        focus: ['3d', 'vật thể', 'xoay'],
        categories: ['effects', 'camera'],
        summary: 'Exploded assembly in space with a moving camera.',
      }],
    }));
    const result = spawnSync(process.execPath, [ANALYZER, scriptPath, outputPath], { encoding: 'utf8' });
    assert.equal(result.status, 0, `${result.stdout}\n${result.stderr}`);
    const selection = JSON.parse(readFileSync(outputPath, 'utf8'));
    const report = readFileSync(outputPath.replace(/\.json$/, '.md'), 'utf8');

    assert.equal(selection.lemo.renderMode.mode, '3d');
    assert.match(report, /generic baked|falling-box/i);
    assert.doesNotMatch(report, /CSS\/DOM treatment only/i);
  } finally {
    rmSync(directory, { recursive: true, force: true });
  }
});

test('brief analysis accepts research fields and validates source references', () => {
  const directory = mkdtempSync(path.join(os.tmpdir(), 'opuscraft-brief-research-fields-'));
  try {
    const scriptPath = path.join(directory, 'research-fields.json');
    writeFileSync(scriptPath, JSON.stringify({
      name: 'research-fields',
      brief: { subject: 'data', archetype: 'explainer' },
      researchSources: [{
        id: 'official',
        title: 'Official',
        url: 'https://c2pa.org/',
        note: 'Official source.',
      }],
      beats: [{
        title: 'Research beat',
        narration: 'One line.',
        researchQuery: 'C2PA provenance',
        researchQueryVi: 'C2PA nguồn gốc',
        imageQuery: 'C2PA logo',
        imageQueryVi: 'logo C2PA',
        sourceIds: ['official'],
        supplement: 'Context note.',
      }],
    }));
    const result = spawnSync(
      process.execPath,
      [ANALYZER, scriptPath, path.join(directory, 'selection.json')],
      { encoding: 'utf8' }
    );
    assert.equal(result.status, 0, result.stderr);
  } finally {
    rmSync(directory, { recursive: true, force: true });
  }
});
