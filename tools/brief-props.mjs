#!/usr/bin/env node
import fs from 'node:fs';

const [selectionPath, variant, researchPath, rendererBackend = 'three', blenderManifestPath] = process.argv.slice(2);
if (!selectionPath || !['lemo', 'shotcraft'].includes(variant)) {
  console.error('Usage: node tools/brief-props.mjs <selection.json> <lemo|shotcraft>');
  process.exit(1);
}

const selection = JSON.parse(fs.readFileSync(selectionPath, 'utf8'));
const choice = selection[variant];
let research;
let blenderScenes;
if (researchPath) {
  if (!fs.existsSync(researchPath)) {
    console.error(`Research manifest not found: ${researchPath}`);
    process.exit(1);
  }
  research = JSON.parse(fs.readFileSync(researchPath, 'utf8'));
}
if (blenderManifestPath) {
  if (!fs.existsSync(blenderManifestPath)) {
    console.error(`Blender scene manifest not found: ${blenderManifestPath}`);
    process.exit(1);
  }
  blenderScenes = JSON.parse(fs.readFileSync(blenderManifestPath, 'utf8'));
}
console.log(JSON.stringify({
  script: selection.script,
  style: variant === 'lemo' ? choice.id : choice.renderAdapter,
  variant: variant === 'lemo' ? 'LEMO-OPUSCAR' : 'SHOTCRAFT',
  pickedStyle: choice.id,
  ...(choice.theme ? { theme: choice.theme } : {}),
  ...(choice.renderMode ? { renderMode: choice.renderMode } : {}),
  rendererBackend,
  ...(blenderScenes ? { blenderScenes } : {}),
  ...(research ? { research } : {}),
}));
