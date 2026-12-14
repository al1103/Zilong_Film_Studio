import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { STYLE_PRESETS } from '../src/stylePresets.js';
import { buildLemoCatalog } from './lemo-catalog.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const catalogById = new Map(buildLemoCatalog().map((row) => [row.id, row]));

export function resolveStyle(id = 'lowpoly-island') {
  const preset = STYLE_PRESETS[id];
  if (!preset) {
    throw new Error(`Style "${id}" does not have a renderer adapter. Supported: ${Object.keys(STYLE_PRESETS).join(', ')}`);
  }
  const guide = path.join(ROOT, preset.guide);
  if (!fs.existsSync(guide)) throw new Error(`Lemo-Opuscar guide not found: ${preset.guide}`);
  return { ...preset, theme: catalogById.get(id)?.theme || preset.theme, guide };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    if (process.argv[2] === '--list') {
      for (const id of Object.keys(STYLE_PRESETS)) {
        const style = resolveStyle(id);
        console.log(`${id}\t${style.guide}`);
      }
    } else if (process.argv[2] === '--grade') {
      console.log(resolveStyle(process.argv[3] || 'lowpoly-island').gradeStyle);
    } else {
      const style = resolveStyle(process.argv[2] || 'lowpoly-island');
      console.log(JSON.stringify({
        style: style.id,
        family: style.family,
        gradeStyle: style.gradeStyle,
        theme: style.theme,
      }));
    }
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
