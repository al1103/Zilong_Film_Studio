#!/usr/bin/env node
// Chấm toàn bộ 150 style của video-shotcraft theo brief/kịch bản, trả về top N mỗi beat.
//   node tools/pick-style.mjs --name shazam --subject data --archetype explainer --top 5
//   node tools/pick-style.mjs --script shotcraft/scripts/shazam.json
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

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

const FOCUS = {
  'phổ': ['波形', '声纹', '数据'],
  'tần số': ['波形', '曲线', '数据'],
  'đỉnh': ['尖峰', '峰值', '高点', '标记'],
  'sóng': ['波形', '声纹', '声音'],
  'âm thanh': ['声音', '音频', '录音', '声纹', '波形'],
  'giọng': ['声纹', '录音', '语音'],
  'hát': ['语音', '录音', '声纹'],
  'hash': ['代码', '字符', '等宽'],
  'mã': ['代码', '字符', '数字'],
  'dữ liệu': ['数据', '图表', '信息'],
  'database': ['列表', '索引', '搜索'],
  'tra cứu': ['搜索', '检索', '列表'],
  'quán': ['声音', '场景'],
  'ồn': ['噪声', '噪音'],
  'điện thoại': ['手机', '界面', '设备'],
  'so sánh': ['对比', '前后', '差异'],
  'khác': ['对比', '差异', '变化'],
  'vân tay': ['指纹'],
  'kết': ['收尾', '结尾'],
  'mở': ['开场'],
  'vẽ': ['绘制', '线', '画'],
  'đồ hoạ': ['图形', '图表', '图形化'],
};

const textOf = (style) =>
  `${style.summary} ${style.use} ${style.description} ${style.label}`;
const TEXTS = lib.styles.map(textOf);
const DF = new Map();
const dfOf = (kw) => {
  if (!DF.has(kw)) {
    DF.set(kw, Math.max(1, TEXTS.filter((t) => t.includes(kw)).length));
  }
  return DF.get(kw);
};
const keywordWeight = (kw) => Math.min(4, Math.log(1 + lib.styles.length / dfOf(kw)));
const keywordsFor = (term) => {
  const t = String(term).toLowerCase().trim();
  if (!t) return [];
  const key = Object.keys(FOCUS).find((k) => t.includes(k) || k.includes(t));
  return key ? FOCUS[key] : [term];
};

const scoreStyle = (style, brief, terms) => {
  let score = 0;
  const why = [];
  const text = textOf(style);

  if (style.subjects.includes(brief.subject)) {
    score += 2.5;
    why.push(`chủ thể ${brief.subject}`);
  }
  if (style.archetypes.includes(brief.archetype)) {
    score += 1.5;
    why.push(`thể loại ${brief.archetype}`);
  }
  if (brief.categories && brief.categories.includes(style.category)) {
    score += 3;
    why.push(`đúng nhóm ${style.category}`);
  }
  if (style.energy === brief.energy) {
    score += 1;
    why.push(`năng lượng ${brief.energy}`);
  }
  if (style.rhythm.includes(brief.rhythm)) {
    score += 0.5;
    why.push(`nhịp ${brief.rhythm}`);
  }
  if (style.seconds && brief.shot >= style.seconds * 0.6 && brief.shot <= style.seconds * 1.6) {
    score += 0.5;
    why.push('vừa độ dài shot');
  }
  if (brief.vertical && style.vertical === 'reblock') {
    score -= 1;
    why.push('phạt 9:16');
  }

  const used = new Set();
  const variantText = `${style.description} ${style.label}`;
  const cardText = `${style.summary} ${style.use}`;
  const pickKeyword = (source, term) =>
    keywordsFor(term)
      .filter((kw) => source.includes(kw) && !used.has(kw))
      .map((kw) => ({ kw, w: keywordWeight(kw) }))
      .sort((a, b) => b.w - a.w)[0];
  let kwCount = 0;
  for (const term of terms) {
    if (kwCount >= 3) break;
    let cand = pickKeyword(variantText, term);
    let fromCard = false;
    if (!cand) {
      cand = pickKeyword(cardText, term);
      fromCard = Boolean(cand);
    }
    if (cand) {
      used.add(cand.kw);
      score += fromCard ? cand.w * 0.5 : cand.w;
      kwCount += 1;
      why.push(`khớp "${cand.kw}"${fromCard ? ' (card)' : ''}`);
    }
  }
  return { score, why };
};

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
