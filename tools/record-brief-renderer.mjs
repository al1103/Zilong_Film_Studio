#!/usr/bin/env node
import fs from 'node:fs';

const [selectionPath, backend, reason] = process.argv.slice(2);
if (!selectionPath || !['blender', 'three'].includes(backend) || !reason) {
  console.error('Usage: node tools/record-brief-renderer.mjs <selection.json> <blender|three> <reason>');
  process.exit(1);
}

const selection = JSON.parse(fs.readFileSync(selectionPath, 'utf8'));
selection.rendererBackend = backend;
selection.rendererReason = reason;
fs.writeFileSync(selectionPath, `${JSON.stringify(selection, null, 2)}\n`);

const reportPath = selectionPath.replace(/\.json$/i, '.md');
if (fs.existsSync(reportPath)) {
  let report = fs.readFileSync(reportPath, 'utf8');
  report = report.replace(/^# .+$/m, (title) => `${title}\n\nRendering backend: **${backend}** — ${reason}.`);
  if (backend === 'blender') {
    report = report.replaceAll('in Three.js', 'in Blender');
    report = report.replaceAll('through Three.js', 'through Blender');
  }
  fs.writeFileSync(reportPath, report);
}
