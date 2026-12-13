#!/usr/bin/env node
// Chọn card video-shotcraft cho một video mới.
// Ví dụ:
//   node tools/pick-shot.mjs --name shazam --subject data --archetype explainer \
//     --rhythm vo --duration 45 --energy mid
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const catalog = JSON.parse(fs.readFileSync(path.join(ROOT, 'shotcraft/catalog.json'), 'utf8'));

const SUBJECTS = catalog.subjects;
const ARCHETYPES = catalog.archetypes;
const ENERGIES = catalog.energies;
const RHYTHMS = ['vo', 'beat', 'silent'];

const parseArgs = (argv) => {
  const out = {};
  for (let i = 0; i < argv.length; i++) {
    const token = argv[i];
    if (!token.startsWith('--')) continue;
    const body = token.slice(2);
    const eq = body.indexOf('=');
    if (eq !== -1) {
      out[body.slice(0, eq)] = body.slice(eq + 1);
    } else if (argv[i + 1] && !argv[i + 1].startsWith('--')) {
      out[body] = argv[++i];
    } else {
      out[body] = true;
    }
  }
  return out;
};

const usage = () => {
  console.log(`Usage:
  node tools/pick-shot.mjs --name <slug> --subject <${SUBJECTS.join('|')}>
    --archetype <${ARCHETYPES.join('|')}> [--rhythm <${RHYTHMS.join('|')}>]
    [--duration <giây>] [--shot <giây/shot>] [--energy <${ENERGIES.join('|')}>]
    [--format 9:16|16:9] [--out <file.md>] [--json]

  Chỉ cần --name/--subject/--archetype; còn lại mặc định vo / 30s / shot 4.5s / mid / 9:16.`);
};

const args = parseArgs(process.argv.slice(2));
if (args.help || !args.name || !args.subject || !args.archetype) {
  usage();
  process.exit(args.help ? 0 : 1);
}

const fail = (msg) => {
  console.error(`Lỗi: ${msg}`);
  usage();
  process.exit(1);
};
if (!SUBJECTS.includes(args.subject)) fail(`--subject phải là ${SUBJECTS.join('|')}`);
if (!ARCHETYPES.includes(args.archetype)) fail(`--archetype phải là ${ARCHETYPES.join('|')}`);
if (args.rhythm && !RHYTHMS.includes(args.rhythm)) fail(`--rhythm phải là ${RHYTHMS.join('|')}`);
if (args.energy && !ENERGIES.includes(args.energy)) fail(`--energy phải là ${ENERGIES.join('|')}`);

const brief = {
  name: String(args.name),
  subject: args.subject,
  archetype: args.archetype,
  rhythm: args.rhythm ?? 'vo',
  duration: Number(args.duration ?? 30),
  shot: Number(args.shot ?? 4.5),
  energy: args.energy ?? 'mid',
  vertical: (args.format ?? '9:16') === '9:16',
};

const scoreCard = (card, b) => {
  let score = 0;
  const hits = [];
  if (card.subjects.includes(b.subject)) {
    score += 4;
    hits.push(`chủ thể ${b.subject}`);
  }
  if (card.archetypes.includes(b.archetype)) {
    score += 2;
    hits.push(`thể loại ${b.archetype}`);
  }
  if (card.energy === b.energy) {
    score += 1.5;
    hits.push(`năng lượng ${b.energy}`);
  }
  if (card.rhythm.includes(b.rhythm)) {
    score += 1;
    hits.push(`nhịp ${b.rhythm}`);
  }
  const [lo, hi] = card.duration;
  if (b.shot >= lo && b.shot <= hi) {
    score += 1;
    hits.push('vừa độ dài shot');
  } else if (b.shot >= lo * 0.6 && b.shot <= hi * 1.6) {
    score += 0.5;
  }
  if (b.vertical && card.vertical === 'reblock') score -= 1.5;
  return { score, hits };
};

const SLOTS = [
  { key: 'open', label: 'Mở', roles: ['open'], category: 'opening', bonus: 0 },
  { key: 'hero', label: 'Hero', roles: ['hero'], fallback: ['body'], bonus: 1.5 },
  {
    key: 'transition',
    label: 'Chuyển',
    roles: ['transition'],
    category: 'transition',
    bonus: 0.5,
  },
  { key: 'outro', label: 'Kết', roles: ['outro'], bonus: 0.5 },
];

const MIN_SCORE = 3;
const used = new Set();
const picks = [];

for (const slot of SLOTS) {
  let pool = catalog.cards.filter((c) => slot.roles.some((r) => c.roles.includes(r)));
  if (!pool.length && slot.fallback) {
    pool = catalog.cards.filter((c) => slot.fallback.some((r) => c.roles.includes(r)));
  }
  const ranked = pool
    .filter((c) => !used.has(c.id))
    .map((card) => {
      const { score, hits } = scoreCard(card, brief);
      const categoryBonus = slot.category && card.category === slot.category ? 2 : 0;
      return { card, score: score + slot.bonus + categoryBonus, hits };
    })
    .sort((a, b) => b.score - a.score || a.card.id.localeCompare(b.card.id));

  const best = ranked[0];
  const second = ranked[1];
  if (!best || best.score < MIN_SCORE) {
    picks.push({ slot: slot.label, key: slot.key, card: null, score: best?.score ?? 0 });
    continue;
  }
  used.add(best.card.id);
  picks.push({
    slot: slot.label,
    key: slot.key,
    card: best.card,
    score: best.score,
    hits: best.hits,
    second: second ? { id: second.card.id, score: second.score } : null,
  });
}

const fmt = (n) => n.toFixed(1);
const briefLine = `${brief.subject} · ${brief.archetype} · ${brief.rhythm} · ${brief.duration}s · shot ~${brief.shot}s · ${brief.vertical ? '9:16' : '16:9'}`;

const lines = [];
lines.push(`# SHOT PICK — ${brief.name}`, '');
lines.push(`Brief: ${briefLine}`, '');
lines.push('| Vai | Card | Nhóm | Điểm | Vì sao |');
lines.push('|---|---|---|---|---|');
for (const p of picks) {
  if (!p.card) {
    lines.push(`| ${p.slot} | — | — | ${fmt(p.score)} | không có card đủ hợp, giữ title card hiện có |`);
    continue;
  }
  lines.push(
    `| ${p.slot} | \`${p.card.id}\` | ${p.card.category} | ${fmt(p.score)} | ${p.hits.join(', ')} |`
  );
}
lines.push('');
for (const p of picks) {
  if (!p.card) continue;
  lines.push(`- **${p.slot} — ${p.card.id}**: ${p.card.note}`);
  if (p.card.vertical === 'reblock') {
    lines.push('  - Cần block lại cho 9:16: safe area, cỡ chữ, khoảng cách.');
  }
  if (p.second) {
    lines.push(`  - Dự phòng: \`${p.second.id}\` (${fmt(p.second.score)}).`);
  }
}
lines.push('', `Nguồn card: ${catalog.source}`, 'Đọc card gốc trước khi dựng: `references/shots/<category>/<id>.md`.');
const md = lines.join('\n');

if (args.json) {
  console.log(JSON.stringify({ brief, picks }, null, 2));
} else {
  console.log(md);
}

const outPath = args.out
  ? path.resolve(ROOT, String(args.out))
  : path.join(ROOT, 'shotcraft', 'picks', `${brief.name}.md`);
fs.mkdirSync(path.dirname(outPath), { recursive: true });
fs.writeFileSync(outPath, md + '\n');
if (!args.json) console.log(`\nwrote ${path.relative(ROOT, outPath)}`);
