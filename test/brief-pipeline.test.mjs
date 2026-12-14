import assert from 'node:assert/strict';
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { resolveStyle } from '../tools/resolve-style.mjs';
import { resolveBriefRenderer } from '../tools/select-brief-renderer.mjs';
import { validateTheme } from '../src/lemoThemes.js';
import {
  getBlueprintStage,
  getBraceExpandState,
  getBraceTitleFontSize,
  briefBeatId,
  getContainedImageSize,
  getHistoricalScenePlan,
  getSceneOverlayText,
  isHistoricalBrief,
  mapBeatFrameToSceneFrame,
} from '../src/briefVideoUtils.js';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const ANALYZER = path.join(ROOT, 'tools', 'analyze-brief.mjs');

test('Blueprint and Shotcraft Blender profiles drive structurally different looks', () => {
  const config = JSON.parse(readFileSync(path.join(ROOT, 'renderers', 'brief-rendering.json'), 'utf8'));
  const profiles = config.historical.profiles;
  const blueprint = profiles['technical-cyanotype'];
  const cinematic = profiles['cinematic-earth'];

  assert.equal(blueprint.visualLanguage, 'campaign-map');
  assert.equal(blueprint.composition, 'orthographic-top-down');
  assert.equal(blueprint.camera.projection, 'ORTHO');
  assert.equal(blueprint.geometry, 'contour-lines-and-unit-symbols');
  assert.equal(blueprint.typography.family, 'mono');
  assert.equal(blueprint.effects.includes('grid'), true);
  assert.equal(cinematic.visualLanguage, 'cinematic-diorama');
  assert.equal(cinematic.composition, 'layered-low-angle');
  assert.equal(cinematic.camera.projection, 'PERSP');
  assert.equal(cinematic.geometry, 'sculpted-terrain-and-built-sets');
  assert.equal(cinematic.typography.family, 'display');
  assert.equal(cinematic.effects.includes('vignette'), true);
  assert.notEqual(blueprint.camera.movement, cinematic.camera.movement);
  assert.notEqual(blueprint.motion.pattern, cinematic.motion.pattern);
});

test('resolveBriefRenderer prefers Blender for historical briefs when installed', () => {
  assert.deepEqual(resolveBriefRenderer({ isHistorical: true, blenderPath: '/opt/blender' }), {
    backend: 'blender',
    reason: 'Blender is installed and the brief contains historical scenes',
  });
});

test('resolveBriefRenderer keeps Three.js for diagrams and falls back when Blender is absent', () => {
  assert.equal(resolveBriefRenderer({ isHistorical: false, blenderPath: '/opt/blender' }).backend, 'three');
  assert.equal(resolveBriefRenderer({ isHistorical: true, blenderPath: '' }).backend, 'three');
});

test('resolveBriefRenderer honors explicit backend requests and rejects unavailable Blender', () => {
  assert.equal(resolveBriefRenderer({ requestedBackend: 'three', isHistorical: true, blenderPath: '/opt/blender' }).backend, 'three');
  assert.equal(resolveBriefRenderer({ requestedBackend: 'blender', isHistorical: true, blenderPath: '/opt/blender' }).backend, 'blender');
  assert.throws(
    () => resolveBriefRenderer({ requestedBackend: 'blender', isHistorical: true, blenderPath: '' }),
    /Blender was requested but no executable was found/
  );
  assert.throws(
    () => resolveBriefRenderer({ requestedBackend: 'unknown', isHistorical: true, blenderPath: '' }),
    /Expected auto, blender, or three/
  );
});

test('getContainedImageSize fits landscape, square, and portrait assets without cropping', () => {
  assert.deepEqual(getContainedImageSize(1200, 660, 900, 450), { width: 818, height: 450 });
  assert.deepEqual(getContainedImageSize(960, 960, 900, 450), { width: 450, height: 450 });
  assert.deepEqual(getContainedImageSize(600, 1200, 900, 450), { width: 225, height: 450 });
  assert.deepEqual(getContainedImageSize(0, 0, 900, 450), { width: 800, height: 450 });
});

test('getSceneOverlayText prefers the concise beat title and falls back to the id', () => {
  const narration = 'Lớp một: chứng chỉ nguồn gốc\nC2PA nằm trong metadata.';
  assert.equal(
    getSceneOverlayText({ title: 'Lớp 1: chứng chỉ C2PA', narration }),
    'Lớp 1: chứng chỉ C2PA'
  );
  assert.equal(getSceneOverlayText({ id: 'lop-mot-c2pa', narration }), 'lop-mot-c2pa');
});

test('getBlueprintStage unfolds the campaign map without skipping stages', () => {
  const start = getBlueprintStage(0, 7, 0);
  assert.equal(start.stage, 0);
  assert.equal(start.outline, 0);
  assert.equal(start.impact, 1);

  const middle = getBlueprintStage(3, 7, 0.5);
  assert.ok(middle.stage > 0.4 && middle.stage < 0.6);
  assert.equal(middle.outline, 1);
  assert.ok(middle.trenches > 0.3 && middle.trenches < 1);
  assert.equal(middle.command, 0);

  const end = getBlueprintStage(6, 7, 1);
  for (const key of ['outline', 'fortress', 'trenches', 'command', 'timeline', 'geneva']) {
    assert.equal(end[key], 1, key);
    assert.ok(start[key] >= 0 && start[key] <= 1, key);
  }
  assert.equal(end.impact, 0);
});

test('getBraceExpandState overshoots, clips to the inner gap, then relaxes tracking', () => {
  const start = getBraceExpandState(0);
  assert.equal(start.left, 50);
  assert.equal(start.right, 50);
  assert.equal(start.captionWidth, 0);

  const rebound = getBraceExpandState(9);
  assert.ok(rebound.left < 23, `left ${rebound.left}`);
  assert.ok(rebound.right > 77, `right ${rebound.right}`);
  assert.ok(rebound.captionWidth > 0);

  const settled = getBraceExpandState(30);
  assert.ok(Math.abs(settled.left - 23) < 1e-9);
  assert.ok(Math.abs(settled.right - 77) < 1e-9);
  assert.ok(Math.abs(settled.captionWidth - 52.6) < 1e-9);
  assert.ok(settled.tracking > start.tracking);

  const held = getBraceExpandState(70);
  assert.deepEqual(held, settled);
});

test('getBraceTitleFontSize shrinks long titles to fit the inner gap', () => {
  const preferred = getBraceTitleFontSize('56 ngày đêm', 1080, 1080);
  assert.equal(preferred, 51.84);

  const longTitle = 'Thung lũng Mường Thanh';
  const fitted = getBraceTitleFontSize(longTitle, 1080, 1080);
  assert.ok(fitted < preferred);
  assert.ok(Array.from(longTitle).length * fitted * 0.66 <= 1080 * 0.46 + 1e-9);
});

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

test('historical detection and scene plan read only the supplied Dien Bien Phu brief', () => {
  const script = JSON.parse(readFileSync(path.join(ROOT, 'shotcraft/scripts/dien-bien-phu-short.json'), 'utf8'));
  assert.equal(isHistoricalBrief(script), true);

  const plans = script.beats.map((beat) => getHistoricalScenePlan(script, beat));
  assert.deepEqual(plans.map((plan) => plan.action), [
    'opening', 'air-supply', 'duration', 'trench-advance', 'command-post', 'capture', 'negotiation',
  ]);
  for (const plan of plans) {
    assert.equal(plan.setting, 'fortified-mountain-valley');
    assert.equal(plan.disclosure, 'TÁI DỰNG 3D MINH HOẠ');
    assert.equal(plan.historical, true);
    assert.ok(plan.visualContext?.verifiedDetails.length >= 2);
    assert.ok(plan.visualContext?.sourceIds.length >= 1);
    assert.ok(plan.visualContext?.composition);
    assert.ok(plan.visualContext?.action);
    assert.ok(plan.visualContext?.camera);
  }
  assert.equal(plans[0].title, '13/3/1954');
  assert.equal(plans[6].title, 'Bước ngoặt Geneva');
  assert.deepEqual(plans[1].visualContext.props, ['đường băng đất/cỏ giản lược', 'máy bay vận tải cánh quạt không phù hiệu', 'kiện tiếp tế có dù', 'dải núi bao quanh']);
  assert.match(plans[6].visualContext.historicalCaution, /nhiều tuần/);
  assert.deepEqual(
    getHistoricalScenePlan(script, script.beats[1]),
    plans[1],
    'the descriptor must be deterministic'
  );
});

test('non-historical briefs stay out of the historical diorama', () => {
  const script = {
    name: 'c2pa',
    title: 'Chứng chỉ nguồn gốc C2PA',
    brief: { subject: 'data', archetype: 'explainer' },
    beats: [{ id: 'c2pa', title: 'Lớp chứng chỉ C2PA', focus: ['metadata', 'chữ ký số'], narration: 'C2PA nằm trong metadata.' }],
  };
  assert.equal(isHistoricalBrief(script), false);
  const plan = getHistoricalScenePlan(script, script.beats[0]);
  assert.equal(plan.historical, false);
  assert.equal(plan.action, 'campaign');
  assert.equal(plan.setting, 'generic');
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

test('historical briefs force the diorama even when blueprint and brace-expand win', () => {
  const directory = mkdtempSync(path.join(os.tmpdir(), 'opuscraft-brief-historical-'));
  try {
    const scriptPath = path.join(ROOT, 'shotcraft/scripts/dien-bien-phu-short.json');
    const outputPath = path.join(directory, 'selection.json');
    const result = spawnSync(process.execPath, [ANALYZER, scriptPath, outputPath], { encoding: 'utf8' });
    assert.equal(result.status, 0, `${result.stdout}\n${result.stderr}`);
    const selection = JSON.parse(readFileSync(outputPath, 'utf8'));
    const report = readFileSync(outputPath.replace(/\.json$/, '.md'), 'utf8');

    assert.equal(selection.lemo.id, 'blueprint');
    assert.equal(selection.shotcraft.id, 'brace-expand');
    for (const variant of ['lemo', 'shotcraft']) {
      assert.equal(selection[variant].renderMode.mode, '3d', `${variant} should render in 3D`);
      assert.equal(selection[variant].sceneRenderer, 'historical-diorama');
      assert.equal(selection[variant].nativeRenderer, false);
    }
    assert.match(report, /historical diorama/i);
    assert.match(report, /schematic/i);
    assert.doesNotMatch(report, /falling-box/i);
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
        visualContext: {
          verifiedDetails: ['A verified detail.'],
          composition: 'Overhead diagram.',
          action: 'Route appears.',
          camera: 'Pan over the map.',
          props: ['map', 'route'],
          avoid: ['Unverified exact coordinates.'],
          historicalCaution: 'Illustrative only.',
          sourceIds: ['official'],
        },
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

test('ambiguous history words alone do not make a brief historical', () => {
  const briefs = [
    { title: 'Summer marketing campaign', beats: [{ title: 'Launch the TikTok campaign' }, { title: 'Results after 30 days' }] },
    { title: 'Chiến dịch quảng cáo mùa hè', beats: [{ title: 'Chiến dịch TikTok năm 2026' }] },
    { title: 'The smartphone price war', beats: [{ title: 'Who wins the battle for buyers' }] },
  ];
  for (const script of briefs) {
    assert.equal(isHistoricalBrief(script), false, script.title);
    assert.equal(getHistoricalScenePlan(script, script.beats[0]).historical, false, script.title);
  }
  assert.equal(isHistoricalBrief({ beats: [{ title: 'Battle of Hastings', narration: 'In 1066 the armies met.' }] }), true);
  assert.equal(isHistoricalBrief({ beats: [{ title: 'Chiến dịch Hồ Chí Minh', narration: 'Bộ đội tiến vào Sài Gòn.' }] }), true);
});

test('analyzer ids match research keys for beats without ids and reject duplicate ids', () => {
  assert.equal(briefBeatId({}, 0), 'beat-01');
  assert.equal(briefBeatId({ id: 'x' }, 4), 'x');
  const directory = mkdtempSync(path.join(os.tmpdir(), 'opuscraft-brief-'));
  try {
    const base = { name: 'ids', brief: { subject: 'data', archetype: 'explainer' } };
    const scriptPath = path.join(directory, 'ids.json');
    const outputPath = path.join(directory, 'selection.json');
    writeFileSync(scriptPath, JSON.stringify({ ...base, beats: [{ title: 'Alpha' }, { title: 'Beta' }] }));
    const ok = spawnSync(process.execPath, [ANALYZER, scriptPath, outputPath], { encoding: 'utf8' });
    assert.equal(ok.status, 0, ok.stderr);
    const selection = JSON.parse(readFileSync(outputPath, 'utf8'));
    assert.deepEqual(selection.script.beats.map((beat) => beat.id), ['beat-01', 'beat-02']);

    writeFileSync(scriptPath, JSON.stringify({ ...base, beats: [{ title: 'Alpha' }, { id: 'beat-01', title: 'Beta' }] }));
    const dup = spawnSync(process.execPath, [ANALYZER, scriptPath, outputPath], { encoding: 'utf8' });
    assert.notEqual(dup.status, 0);
    assert.match(dup.stderr, /Duplicate beat id "beat-01"/);
  } finally {
    rmSync(directory, { recursive: true, force: true });
  }
});
