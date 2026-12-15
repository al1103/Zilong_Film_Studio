#!/usr/bin/env node
// series-check.mjs — does a run of briefs, in publishing order, mix its topics the
// way the Shorts lessons ask (docs/retention-rules.md, shotcraft/retention-rules.json
// "series")? Each brief may carry "series": {"kind": "battle|border|curiosity|...",
// "era": "ancient|medieval|early-modern|modern", "subject": "Rome", "lang": "en"}.
//   node tools/series-check.mjs a.json b.json c.json
// Prints one line per problem and exits 1 when there is any.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadRetentionRules } from './retention-rules.mjs';

const norm = (value) => String(value ?? '').trim().toLowerCase();

// Problems with the order of a series, as plain sentences; [] means it mixes well.
export function checkSeries(briefs, rules = loadRetentionRules()) {
  const cfg = rules.series || { maxSameKindInRow: 2 };
  const issues = [];
  const items = briefs.map((brief, i) => ({ name: brief.name || `#${i + 1}`, ...(brief.series || {}) }));
  items.forEach((item, i) => {
    if (!item.kind) issues.push(`${item.name} has no series.kind (battle, border, curiosity, ...).`);
  });
  for (let i = 1; i < items.length; i += 1) {
    const a = items[i - 1];
    const b = items[i];
    if (a.subject && norm(a.subject) === norm(b.subject)) {
      issues.push(`${a.name} and ${b.name} are both about ${b.subject}: put another topic between them.`);
    } else if (a.kind && a.era && norm(a.kind) === norm(b.kind) && norm(a.era) === norm(b.era)) {
      issues.push(`${a.name} and ${b.name} are both ${b.era} ${b.kind}s: change the era or the kind between them.`);
    }
  }
  let run = 1;
  for (let i = 1; i < items.length; i += 1) {
    run = items[i].kind && norm(items[i].kind) === norm(items[i - 1].kind) ? run + 1 : 1;
    if (run === cfg.maxSameKindInRow + 1) {
      issues.push(`${items[i].name} makes ${run} ${items[i].kind}s in a row: alternate battles, borders and curiosities.`);
    }
  }
  const langs = [...new Set(items.map((item) => norm(item.lang)).filter(Boolean))];
  if (langs.length > 1) issues.push(`One channel, one language: this series mixes ${langs.join(' and ')}.`);
  return issues;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const files = process.argv.slice(2);
  if (files.length < 2) {
    console.error('Usage: node tools/series-check.mjs <brief.json> <brief.json> [...] (in publishing order)');
    process.exit(1);
  }
  const issues = checkSeries(files.map((file) => JSON.parse(fs.readFileSync(file, 'utf8'))));
  for (const issue of issues) console.log(`✗ ${issue}`);
  if (!issues.length) console.log(`✓ ${files.length} briefs mix their topics well`);
  process.exit(issues.length ? 1 : 0);
}
