#!/usr/bin/env node
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { getHistoricalScenePlan } from '../src/briefVideoUtils.js';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const CONFIG = JSON.parse(fs.readFileSync(path.join(ROOT, 'renderers/brief-rendering.json'), 'utf8'));
const PYTHON_RENDERER = path.join(ROOT, 'tools/render-blender-scene.py');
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

try {
  const beats = script.beats.map((beat, index) => {
    const plan = getHistoricalScenePlan(script, beat);
    const beatDir = path.join(outputDir, `beat-${String(index + 1).padStart(2, '0')}`);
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
    const render = spawnSync(blenderPath, [
      '--background', '--factory-startup', '--python', PYTHON_RENDERER,
      '--', payloadPath, beatDir,
    ], { cwd: ROOT, encoding: 'utf8', maxBuffer: 16 * 1024 * 1024 });
    if (render.stdout) process.stdout.write(render.stdout);
    if (render.stderr) process.stderr.write(render.stderr);
    if (render.error) throw render.error;
    if (render.status !== 0) throw new Error(`Blender failed for beat ${index + 1} with exit code ${render.status}`);
    return [0, 1, 2].map((sample) => `${publicDir}/beat-${String(index + 1).padStart(2, '0')}/sample-${String(sample).padStart(2, '0')}.png`);
  });
  const manifest = {
    backend: 'blender',
    style,
    profile,
    beats,
    beatContext: script.beats.map((beat) => ({
      beatId: beat.id,
      verifiedDetails: beat.visualContext?.verifiedDetails || [],
      sourceIds: beat.visualContext?.sourceIds || beat.sourceIds || [],
      historicalCaution: beat.visualContext?.historicalCaution || null,
    })),
  };
  const manifestPath = path.join(outputDir, 'manifest.json');
  fs.writeFileSync(manifestPath, JSON.stringify(manifest, null, 2));
  console.log(JSON.stringify({ manifestPath, ...manifest }));
} finally {
  fs.rmSync(tempDir, { recursive: true, force: true });
}
