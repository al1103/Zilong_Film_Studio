#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const CONFIG_PATH = new URL('../renderers/brief-rendering.json', import.meta.url);

export const resolveBriefRenderer = ({
  requestedBackend = 'auto',
  isHistorical = false,
  blenderPath = '',
} = {}) => {
  const config = JSON.parse(fs.readFileSync(CONFIG_PATH, 'utf8'));
  if (!['auto', 'blender', 'three'].includes(requestedBackend)) {
    throw new Error('Expected auto, blender, or three');
  }
  if (requestedBackend === 'three') {
    return { backend: 'three', reason: 'Three.js was explicitly selected' };
  }
  if (requestedBackend === 'blender') {
    if (!isHistorical) throw new Error('Blender backend is only configured for historical briefs');
    if (!blenderPath) throw new Error('Blender was requested but no executable was found');
    return { backend: 'blender', reason: 'Blender was explicitly selected' };
  }
  if (requestedBackend === 'auto' && isHistorical && blenderPath && config.historical.preferredBackend === 'blender') {
    return { backend: 'blender', reason: 'Blender is installed and the brief contains historical scenes' };
  }
  if (requestedBackend === 'auto' && isHistorical) {
    return { backend: config.historical.fallbackBackend, reason: 'Blender is unavailable; using the configured historical fallback' };
  }
  return { backend: config.diagrams.backend, reason: 'Diagram briefs use the configured diagram renderer' };
};

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [selectionPath, requestedBackend = 'auto', blenderPath = ''] = process.argv.slice(2);
  if (!selectionPath) {
    console.error('Usage: node tools/select-brief-renderer.mjs <selection.json> [auto|blender|three] [blender-path]');
    process.exit(1);
  }
  try {
    const selection = JSON.parse(fs.readFileSync(selectionPath, 'utf8'));
    const isHistorical = [selection.lemo, selection.shotcraft]
      .some((choice) => choice?.sceneRenderer === 'historical-diorama');
    const result = resolveBriefRenderer({ requestedBackend, isHistorical, blenderPath });
    console.log(JSON.stringify(result));
  } catch (error) {
    console.error(error.message);
    process.exit(1);
  }
}
