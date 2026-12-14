#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { loadLemoStyles, rankLemoStyles } from './lemo-style-scorer.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

const parseArgs = (argv) => {
  const out = {};
  for (let index = 0; index < argv.length; index += 1) {
    const token = argv[index];
    if (!token.startsWith('--')) continue;
    const body = token.slice(2);
    const equals = body.indexOf('=');
    if (equals >= 0) out[body.slice(0, equals)] = body.slice(equals + 1);
    else if (argv[index + 1] && !argv[index + 1].startsWith('--')) out[body] = argv[++index];
    else out[body] = true;
  }
  return out;
};

const safeSlug = (value) => String(value)
  .normalize('NFD')
  .replace(/\p{Diacritic}/gu, '')
  .toLowerCase()
  .replace(/[^a-z0-9]+/g, '-')
  .replace(/^-|-$/g, '') || 'script';

const renderRows = (rows) => rows.map(({ style, score, why }) =>
  `| [\`${style.title}\`](../lemo-opuscar/styles/${style.id}/STYLE.md) | ${score.toFixed(1)} | ${why.join('; ')} |`);

const renderReport = ({ scriptName, brief, beats, styles, topN, scriptPath }) => {
  const lines = [
    `# LEMO STYLE PICK — ${scriptName}`,
    '',
    `Brief gốc: ${brief.subject} · ${brief.archetype} · ${brief.rhythm} · shot ~${brief.shot}s · ${brief.energy} · ${brief.vertical ? '9:16' : '16:9'}`,
    '',
    `Tái lập: \`npm run shot:dual -- --script ${scriptPath} --top ${topN}${brief.vertical ? '' : ' --format 16:9'}\``,
    '',
    `Nguồn: ${styles.length} styles trong \`shotcraft/lemo-opuscar/styles/*/STYLE.md\`. Điểm Lemo là thang riêng, không so trực tiếp với điểm Craft.`,
    'Chấm theo focus đã ánh xạ, nhóm/loại nội dung, chủ thể, nhịp và khung hình; heuristic văn bản, cần đọc hướng dẫn trước khi dựng.',
    '',
    '## Tổng hợp',
    '',
    '| Beat | Style thắng | Điểm Lemo |',
    '|---|---|---:|',
  ];

  for (const beat of beats) {
    const beatBrief = { ...brief, ...beat, vertical: brief.vertical };
    const rows = rankLemoStyles(styles, beatBrief, beatBrief, topN);
    lines.push(`| ${beat.id} | [\`${rows[0].style.title}\`](../lemo-opuscar/styles/${rows[0].style.id}/STYLE.md) | ${rows[0].score.toFixed(1)} |`);
  }

  for (const beat of beats) {
    const beatBrief = { ...brief, ...beat, vertical: brief.vertical };
    const rows = rankLemoStyles(styles, beatBrief, beatBrief, topN);
    lines.push('', `### ${beat.id} — ${beat.title || ''}`, '');
    if (beat.focus?.length) lines.push(`Focus: ${beat.focus.join(', ')}`, '');
    if (beat.lemoFocus?.length) lines.push(`Lemo focus: ${beat.lemoFocus.join(', ')}`, '');
    lines.push('| Style Lemo | Điểm riêng | Vì sao |', '|---|---:|---|', ...renderRows(rows), '');
  }

  return `${lines.join('\n')}\n`;
};

const args = parseArgs(process.argv.slice(2));
if (args.help || !args.script) {
  console.log('Usage: npm run shot:dual -- --script shotcraft/scripts/<name>.json [--top 3] [--format 9:16|16:9] [--craft-out path] [--lemo-out path]');
  process.exit(args.help ? 0 : 1);
}

const topN = Number(args.top ?? 5);
if (!Number.isInteger(topN) || topN < 1 || topN > 20) {
  throw new Error('--top phải là số nguyên từ 1 đến 20');
}

const scriptPath = path.resolve(ROOT, String(args.script));
const script = JSON.parse(fs.readFileSync(scriptPath, 'utf8'));
if (!Array.isArray(script.beats) || script.beats.length === 0) {
  throw new Error('Kịch bản cần có ít nhất một beat trong mảng beats');
}

const scriptName = safeSlug(args.name ?? script.name ?? path.basename(scriptPath, path.extname(scriptPath)));
const brief = {
  subject: 'data',
  archetype: 'explainer',
  rhythm: 'vo',
  shot: 4.5,
  energy: 'mid',
  vertical: (args.format ?? '9:16') === '9:16',
  ...(script.brief || {}),
};
const craftOut = path.resolve(ROOT, String(args['craft-out'] ?? `shotcraft/picks/${scriptName}-craft-styles.md`));
const lemoOut = path.resolve(ROOT, String(args['lemo-out'] ?? `shotcraft/picks/${scriptName}-lemo-styles.md`));
if (craftOut === lemoOut) throw new Error('--craft-out và --lemo-out phải là hai đường dẫn khác nhau');

const craftArgs = process.argv.slice(2).filter((arg, index, argv) => {
  if (arg === '--craft-out' || arg === '--lemo-out') return false;
  if (index > 0 && ['--craft-out', '--lemo-out'].includes(argv[index - 1])) return false;
  if (arg.startsWith('--craft-out=') || arg.startsWith('--lemo-out=')) return false;
  return true;
});
craftArgs.push('--name', scriptName, '--top', String(topN), '--out', craftOut);
const craftRun = spawnSync(process.execPath, [path.join(ROOT, 'tools/pick-style.mjs'), ...craftArgs], {
  cwd: ROOT,
  stdio: 'inherit',
});
if (craftRun.error) throw craftRun.error;
if (craftRun.status !== 0) process.exit(craftRun.status ?? 1);

const styles = loadLemoStyles();
const lemoMarkdown = renderReport({
  scriptName,
  brief,
  beats: script.beats,
  styles,
  topN,
  scriptPath: path.relative(ROOT, scriptPath).replaceAll(path.sep, '/'),
});
fs.mkdirSync(path.dirname(lemoOut), { recursive: true });
fs.writeFileSync(lemoOut, lemoMarkdown);
console.log(`Lemo: ${path.relative(ROOT, lemoOut)}`);
