#!/usr/bin/env node
// Chấm toàn bộ 150 style của video-shotcraft theo brief/kịch bản, trả về top N mỗi beat.
//   node tools/pick-style.mjs --name shazam --subject data --archetype explainer --top 5
//   node tools/pick-style.mjs --script shotcraft/scripts/shazam.json
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createShotcraftScorer } from './style-scoring.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const lib = JSON.parse(fs.readFileSync(path.join(ROOT, 'shotcraft/library.json'), 'utf8'));

const parseArgs = (argv) => {
  const out = {};
  for (let i = 0; i < argv.length; i++) {
    const token = argv[i];
    if (!token.startsWith('--')) continue;
    const body = token.slice(2);
    const eq = body.indexOf('=');
    if (eq !== -1) out[body.slice(0, eq)] = body.slice(eq + 1);
    else if (argv[i + 1] && !argv[i + 1].startsWith('--')) out[body] = argv[++i];
    else out[body] = true;
  }
  return out;
};

const scoreStyle = createShotcraftScorer(lib.styles);

const render = (style, score, why) =>
  `| \`${style.id}\` | ${style.card} | ${style.category} | ${score.toFixed(1)} | ${why.join(', ')} |`;

const toMd = (title, brief, rows, note) => {
  const lines = [];
  lines.push(`### ${title}`, '');
  lines.push(
    `Brief: ${brief.subject} · ${brief.archetype} · ${brief.rhythm} · shot ~${brief.shot}s · ${brief.energy}`
  );
  if (note) lines.push(note);
  lines.push('', '| Style | Card | Nhóm | Điểm | Vì sao |', '|---|---|---|---|---|');
  for (const row of rows) lines.push(render(row.style, row.score, row.why));
  lines.push('');
  return lines.join('\n');
};

const args = parseArgs(process.argv.slice(2));
const topN = Number(args.top ?? 5);

let brief;
let beats = null;
let scriptName = args.name;

if (args.script) {
  const script = JSON.parse(fs.readFileSync(path.resolve(ROOT, String(args.script)), 'utf8'));
  scriptName = args.name ?? script.name ?? 'script';
  brief = {
    subject: 'data',
    archetype: 'explainer',
    rhythm: 'vo',
    shot: 4.5,
    energy: 'mid',
    vertical: (args.format ?? '9:16') === '9:16',
    ...(script.brief || {}),
  };
  beats = script.beats || [];
} else {
  if (!args.name || !args.subject || !args.archetype) {
    console.log('Usage: node tools/pick-style.mjs --name <slug> --subject <ui|data|3d|text|motion|object> --archetype <promo|explainer|teardown|demo|title|story> [--rhythm vo|beat|silent] [--energy calm|mid|high] [--shot 4.5] [--focus "phổ,đỉnh"] [--top 5] [--script file.json]');
    process.exit(1);
  }
  brief = {
    subject: args.subject,
    archetype: args.archetype,
    rhythm: args.rhythm ?? 'vo',
    shot: Number(args.shot ?? 4.5),
    energy: args.energy ?? 'mid',
    vertical: (args.format ?? '9:16') === '9:16',
  };
}

const sections = [];
const summary = [];

if (beats && beats.length) {
  sections.push(`# STYLE PICK — ${scriptName}`, '');
  sections.push(
    `Brief gốc: ${brief.subject} · ${brief.archetype} · ${brief.rhythm} · shot ~${brief.shot}s · ${brief.energy} · ${brief.vertical ? '9:16' : '16:9'}`,
    ''
  );
  sections.push(
    `Tái lập: \`node tools/pick-style.mjs --script ${args.script} --top ${topN}${brief.vertical ? '' : ' --format 16:9'}\``,
    ''
  );
  sections.push('Nguồn: 150 style trong `shotcraft/library.json` (gallery/api/library.json của video-shotcraft).', '');

  for (const beat of beats) {
    const b = { ...brief, ...beat, vertical: brief.vertical };
    const terms = beat.focus || [];
    const rows = lib.styles
      .map((style) => ({ style, ...scoreStyle(style, b, terms) }))
      .sort((a, b2) => b2.score - a.score || a.style.id.localeCompare(b2.style.id))
      .slice(0, topN);
    sections.push(
      toMd(
        `${beat.id} — ${beat.title || ''}`,
        b,
        rows,
        terms.length ? `Focus: ${terms.join(', ')}` : null
      )
    );
    if (rows[0]) summary.push(`| ${beat.id} | \`${rows[0].style.id}\` | ${rows[0].score.toFixed(1)} |`);
  }
} else {
  const terms = String(args.focus ?? '')
    .split(',')
    .map((t) => t.trim())
    .filter(Boolean);
  const rows = lib.styles
    .map((style) => ({ style, ...scoreStyle(style, brief, terms) }))
    .sort((a, b2) => b2.score - a.score || a.style.id.localeCompare(b2.style.id))
    .slice(0, topN);
  sections.push(`# STYLE PICK — ${scriptName}`, '');
  sections.push(
    `Brief: ${brief.subject} · ${brief.archetype} · ${brief.rhythm} · shot ~${brief.shot}s · ${brief.energy} · ${brief.vertical ? '9:16' : '16:9'}`,
    ''
  );
  sections.push(
    `Tái lập: \`node tools/pick-style.mjs --name ${scriptName} --subject ${brief.subject} --archetype ${brief.archetype} --rhythm ${brief.rhythm} --energy ${brief.energy} --shot ${brief.shot}${terms.length ? ` --focus "${terms.join(',')}"` : ''} --top ${topN}${brief.vertical ? '' : ' --format 16:9'}\``,
    ''
  );
  sections.push('| Style | Card | Nhóm | Điểm | Vì sao |', '|---|---|---|---|---|');
  for (const row of rows) sections.push(render(row.style, row.score, row.why));
  sections.push('');
}

if (summary.length) {
  const table = ['', '## Tổng hợp', '', '| Beat | Style thắng | Điểm |', '|---|---|---|', ...summary, ''];
  sections.unshift(...table);
}

const md = sections.join('\n');
console.log(md);

const outPath = path.resolve(
  ROOT,
  String(args.out ?? `shotcraft/picks/${scriptName}-styles.md`)
);
fs.mkdirSync(path.dirname(outPath), { recursive: true });
fs.writeFileSync(outPath, md + '\n');
console.log(`\nwrote ${path.relative(ROOT, outPath)}`);
