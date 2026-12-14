#!/usr/bin/env node
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import crypto from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { getHistoricalScenePlan } from '../src/briefVideoUtils.js';
import { keyStills, sequenceEntry, shotScriptFor } from '../src/blenderShots.js';
import { loadQualityConfig } from './quality-config.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const CONFIG = JSON.parse(fs.readFileSync(path.join(ROOT, 'renderers/brief-rendering.json'), 'utf8'));
const SHOTS = JSON.parse(fs.readFileSync(path.join(ROOT, 'renderers/blender-shots.json'), 'utf8'));
const PYTHON_RENDERER = path.join(ROOT, 'tools/render-blender-scene.py');
const CACHE_DIR = path.join(ROOT, '.cache', 'blender-shots');
const [selectionPath, variant, blenderPath = process.env.BLENDER_BIN || 'blender'] = process.argv.slice(2);

if (!selectionPath || !['lemo', 'shotcraft'].includes(variant)) {
  console.error('Usage: node tools/render-blender-scenes.mjs <selection.json> <lemo|shotcraft> [blender-path]');
  process.exit(1);
}

const selection = JSON.parse(fs.readFileSync(selectionPath, 'utf8'));
const script = selection.script;
const choice = selection[variant];
if (choice.sceneRenderer !== 'historical-diorama') {
  throw new Error('Blender scene rendering is currently configured only for historical briefs.');
}

const style = CONFIG.historical.styles[choice.id] || 'cinematic-earth';
const profile = CONFIG.historical.profiles[style];
if (!profile) throw new Error(`No Blender style profile configured for ${style}`);
const publicDir = `brief-blender-assets/${selection.scriptName}-${variant}`;
const outputDir = path.join(ROOT, 'public', publicDir);
const tempDir = fs.mkdtempSync(path.join(os.tmpdir(), 'opuscraft-blender-'));
fs.rmSync(outputDir, { recursive: true, force: true });
fs.mkdirSync(outputDir, { recursive: true });

function runBlender(args) {
  const render = spawnSync(blenderPath, ['--background', '--factory-startup', '--python', ...args],
    { cwd: ROOT, encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
  if (render.stdout) process.stdout.write(render.stdout);
  if (render.stderr) process.stderr.write(render.stderr);
  if (render.error) throw render.error;
  return render.status;
}

// Scene settings come from opuscraft.config.json (the defaults for every title);
// BLENDER_SHOT_RES (e.g. 360x640), BLENDER_SHOT_SAMPLES, OPUSCRAFT_SCENE_MOTION,
// OPUSCRAFT_SCENE_FRAMES and OPUSCRAFT_FIGURES override them for one run.
const QUALITY = loadQualityConfig().scenes;
const shotResolution = QUALITY.resolution;
const shotSamples = QUALITY.samples;
const GENERIC_FILES = [path.relative(ROOT, PYTHON_RENDERER), ...SHOTS.shared];

// Render into a cache directory keyed by the code and settings that make the
// frames, then copy them into beatDir. render(cacheDir) returns Blender's exit code.
function cachedRender(files, settings, beatDir, label, render) {
  const hash = crypto.createHash('sha256');
  for (const file of files) hash.update(file).update(fs.readFileSync(path.join(ROOT, file)));
  hash.update(JSON.stringify(settings));
  const cached = path.join(CACHE_DIR, hash.digest('hex').slice(0, 20));
  const done = path.join(cached, '.complete');
  if (!fs.existsSync(done)) {
    fs.rmSync(cached, { recursive: true, force: true });
    fs.mkdirSync(cached, { recursive: true });
    const status = render(cached);
    if (status !== 0) throw new Error(`Blender failed for ${label} with exit code ${status}`);
    fs.writeFileSync(done, '');
  }
  const names = fs.readdirSync(cached).filter((name) => name.endsWith('.png'));
  for (const name of names) fs.copyFileSync(path.join(cached, name), path.join(beatDir, name));
  return names;
}

// Render a hand-built shot into beatDir, reusing an earlier render of the same
// shot code at the same settings.
function renderShot(shotScript, beatDir, label) {
  return cachedRender([shotScript, ...SHOTS.shared], { shotResolution, shotSamples }, beatDir, `${label} (${shotScript})`,
    (out) => runBlender([path.join(ROOT, shotScript), '--', '--out', out,
      '--res', String(shotResolution[0]), String(shotResolution[1]), '--samples', String(shotSamples)]));
}

try {
  const sequences = [];
  const beats = script.beats.map((beat, index) => {
    const beatName = `beat-${String(index + 1).padStart(2, '0')}`;
    const beatDir = path.join(outputDir, beatName);
    const shotScript = shotScriptFor(SHOTS, selection.scriptName, beat.id);
    if (shotScript) {
      fs.mkdirSync(beatDir, { recursive: true });
      const sequence = sequenceEntry(`${publicDir}/${beatName}`, renderShot(shotScript, beatDir, beatName), SHOTS.fps);
      sequences.push(sequence);
      return keyStills(sequence.frames);
    }
    const plan = getHistoricalScenePlan(script, beat);
    const payloadPath = path.join(tempDir, `beat-${index + 1}.json`);
    const payload = {
      plan,
      style,
      profile,
      engine: CONFIG.historical.engine,
      samples: shotSamples,
      resolution: shotResolution,
      figures: QUALITY.figures,
    };
    fs.mkdirSync(beatDir, { recursive: true });
    if (QUALITY.motion === 'continuous') {
      // One continuous take per beat: the scene's action runs from start to end
      // across the frames, stretched over the beat when it is played.
      payload.frames = QUALITY.framesPerBeat;
      fs.writeFileSync(payloadPath, JSON.stringify(payload));
      const names = cachedRender(GENERIC_FILES, payload, beatDir, beatName,
        (out) => runBlender([PYTHON_RENDERER, '--', payloadPath, out]));
      const sequence = { ...sequenceEntry(`${publicDir}/${beatName}`, names, SHOTS.fps), fit: 'stretch' };
      sequences.push(sequence);
      return keyStills(sequence.frames);
    }
    sequences.push(null);
    payload.progressSamples = [0.15, 0.5, 0.85];
    fs.writeFileSync(payloadPath, JSON.stringify(payload));
    const status = runBlender([PYTHON_RENDERER, '--', payloadPath, beatDir]);
    if (status !== 0) throw new Error(`Blender failed for beat ${index + 1} with exit code ${status}`);
    return [0, 1, 2].map((sample) => `${publicDir}/beat-${String(index + 1).padStart(2, '0')}/sample-${String(sample).padStart(2, '0')}.png`);
  });
  const manifest = {
    backend: 'blender',
    style,
    profile,
    beats,
    sequences,
    beatContext: script.beats.map((beat) => ({
      beatId: beat.id,
      verifiedDetails: beat.visualContext?.verifiedDetails || [],
      sourceIds: beat.visualContext?.sourceIds || beat.sourceIds || [],
      historicalCaution: beat.visualContext?.historicalCaution || null,
    })),
  };
  const manifestPath = path.join(outputDir, 'manifest.json');
  fs.writeFileSync(manifestPath, JSON.stringify(manifest, null, 2));
  console.log(JSON.stringify({ manifestPath, style, beats: beats.length, sequences: sequences.filter(Boolean).length }));
} finally {
  fs.rmSync(tempDir, { recursive: true, force: true });
}
