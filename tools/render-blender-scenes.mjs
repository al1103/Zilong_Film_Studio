#!/usr/bin/env node
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import crypto from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { getHistoricalScenePlan } from '../src/briefVideoUtils.js';
import { keyStills, sequenceEntry, shotScriptFor } from '../src/blenderShots.js';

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

// Shot settings: the historical resolution and samples, or BLENDER_SHOT_RES
// (e.g. 360x640) and BLENDER_SHOT_SAMPLES for a quick preview.
const shotResolution = (process.env.BLENDER_SHOT_RES || '').match(/^(\d+)x(\d+)$/)
  ? process.env.BLENDER_SHOT_RES.split('x').map(Number)
  : CONFIG.historical.resolution;
const shotSamples = Number(process.env.BLENDER_SHOT_SAMPLES) || CONFIG.historical.samples;

// Render a hand-built shot into beatDir, reusing an earlier render of the same
// shot code at the same settings.
function renderShot(shotScript, beatDir, label) {
  const hash = crypto.createHash('sha256');
  for (const file of [shotScript, ...SHOTS.shared]) hash.update(file).update(fs.readFileSync(path.join(ROOT, file)));
  hash.update(JSON.stringify({ shotResolution, shotSamples }));
  const cached = path.join(CACHE_DIR, hash.digest('hex').slice(0, 20));
  const done = path.join(cached, '.complete');
  if (!fs.existsSync(done)) {
    fs.rmSync(cached, { recursive: true, force: true });
    fs.mkdirSync(cached, { recursive: true });
    const status = runBlender([path.join(ROOT, shotScript), '--', '--out', cached,
      '--res', String(shotResolution[0]), String(shotResolution[1]), '--samples', String(shotSamples)]);
    if (status !== 0) throw new Error(`Blender failed for ${label} (${shotScript}) with exit code ${status}`);
    fs.writeFileSync(done, '');
  }
  const names = fs.readdirSync(cached).filter((name) => name.endsWith('.png'));
  for (const name of names) fs.copyFileSync(path.join(cached, name), path.join(beatDir, name));
  return names;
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
    sequences.push(null);
    const plan = getHistoricalScenePlan(script, beat);
    const payloadPath = path.join(tempDir, `beat-${index + 1}.json`);
    const payload = {
      plan,
      style,
      profile,
      engine: CONFIG.historical.engine,
      samples: CONFIG.historical.samples,
      resolution: CONFIG.historical.resolution,
      progressSamples: [0.15, 0.5, 0.85],
    };
    fs.writeFileSync(payloadPath, JSON.stringify(payload));
    fs.mkdirSync(beatDir, { recursive: true });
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
