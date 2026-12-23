#!/usr/bin/env node
// series-check.mjs — does a run of briefs, in publishing order, mix its topics the
// way the Shorts lessons ask (docs/retention-rules.md, shotcraft/retention-rules.json
// "series") and does each brief say its own words, not another's (reused content,
// docs/retention-rules.md "Ba loại kẹt view")? Each brief may carry "series": {"kind": "battle|border|curiosity|...",
// "era": "ancient|medieval|early-modern|modern", "subject": "Rome", "lang": "en"}.
//   node tools/series-check.mjs a.json b.json c.json
// Prints one line per problem and exits 1 when there is any.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadRetentionRules } from './retention-rules.mjs';

const norm = (value) => String(value ?? '').trim().toLowerCase();

// Everything the voice says in a brief, as one lower-case word list.
export function spoken(brief) {
  // a habit brief (docs/habit.md) has no narration: its shots' words are what it says
  // a story-channel chapter (docs/blink.md, docs/counter-stories.md) says its "lines" (*word* marks emphasis)
  const beats = brief.beats || brief.scenes || (brief.lines && brief.lines.map((line) => ({ narration: String(line.text || '').replace(/\*/g, '') })))
    || (brief.habit?.shots || []).map((shot) => ({ narration: String(shot.text || '').replace(/\//g, ' ') }));
  return beats.map((beat) => `${beat.narration || ''} ${beat.ask || ''}`).join(' ')
    .toLowerCase().replace(/[^\p{L}\p{N}' ]+/gu, ' ').split(/\s+/).filter(Boolean);
}

// Every run of n words in a row, so two scripts that share one can be caught.
export function wordRuns(words, n) {
  const runs = new Set();
  for (let i = 0; i + n <= words.length; i += 1) runs.add(words.slice(i, i + n).join(' '));
  return runs;
}

// The Blink story channel (docs/blink.md: format "blink" or a "blink" block) is one serial story, so every chapter
// is series.kind "curiosity": the history channel's battle/border/curiosity alternation does not apply to it.
// Its chapters still need a kind and still go through the shared-words and language checks.
export const alternates = (brief) => !(brief && (brief.format === 'blink' || brief.blink));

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
  // Same way of telling twice in a row reads as the same video (docs/retention-rules.md "Cốt truyện giữ người xem").
  for (let i = 1; i < briefs.length; i += 1) {
    if (briefs[i].shape && briefs[i].shape === briefs[i - 1].shape && briefs[i].shape !== 'same-test') {
      issues.push(`${items[i - 1].name} and ${items[i].name} are both told as "${briefs[i].shape}": pick another shape (shotcraft/retention-rules.json "shapes").`);
    }
  }
  let run = 1;
  for (let i = 1; i < items.length; i += 1) {
    const both = alternates(briefs[i]) && alternates(briefs[i - 1]);   // a Blink chapter is not part of a run
    run = both && items[i].kind && norm(items[i].kind) === norm(items[i - 1].kind) ? run + 1 : 1;
    if (run === cfg.maxSameKindInRow + 1) {
      issues.push(`${items[i].name} makes ${run} ${items[i].kind}s in a row: alternate battles, borders and curiosities.`);
    }
  }
  const run8 = cfg.maxSharedWords ?? 8;
  const said = briefs.map((brief, i) => ({ name: items[i].name, grams: wordRuns(spoken(brief), run8) }));
  for (let i = 0; i < said.length; i += 1) {
    for (let j = i + 1; j < said.length; j += 1) {
      const shared = [...said[j].grams].find((g) => said[i].grams.has(g));
      if (shared) issues.push(`${said[j].name} repeats ${run8}+ words of ${said[i].name} ("${shared}…"): write it fresh, reused wording reads as reused content.`);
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
