#!/usr/bin/env node
import fs from 'node:fs';

const [selectionPath, variant] = process.argv.slice(2);
if (!selectionPath || !['lemo', 'shotcraft'].includes(variant)) {
  console.error('Usage: node tools/brief-props.mjs <selection.json> <lemo|shotcraft>');
  process.exit(1);
}

const selection = JSON.parse(fs.readFileSync(selectionPath, 'utf8'));
const choice = selection[variant];
console.log(JSON.stringify({
  script: selection.script,
  style: variant === 'lemo' ? choice.id : choice.renderAdapter,
  variant: variant === 'lemo' ? 'LEMO-OPUSCAR' : 'SHOTCRAFT',
  pickedStyle: choice.id,
  ...(choice.theme ? { theme: choice.theme } : {}),
  ...(choice.renderMode ? { renderMode: choice.renderMode } : {}),
}));
