#!/usr/bin/env node
// suggest-style.mjs — type a topic, the AI (Claude or DeepSeek, tools/llm.mjs) ranks the styles that
// suit it, with a short Vietnamese reason each, before anything is written or rendered.
//
//   node tools/suggest-style.mjs "<chủ đề>" [--top 5] [--fresh]
//   bash make-title.sh "<chủ đề>" --style 1        build with the first one (or --style <id>)
//
// Only looks this repo really draws around the topic's own content are offered: the 99 Lemo
// presets plus shotcraft's brace-expand. The other 149 shotcraft styles have only a fixed sample
// film (docs/shotcraft-reel.md) and would fall back to three generic looks. Presets that draw the
// same picture are sent to the model once, which also keeps the prompt short.
// The answer is kept in out/styles/<topic>.json, which --style reads. Docs: docs/chon-style.md.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { narrationLanguage, slugify } from '../src/briefVideoUtils.js';
import { FAMILY_META, FAMILY_ORDER } from '../src/lemoFamilies.js';
import { chooseRenderMode } from '../src/renderMode.js';
import { buildLemoCatalog } from './lemo-catalog.mjs';
import { CLAUDE_MODEL, makeClient } from './llm.mjs';
import { allStyles } from './style-reel/reel.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const TOPIC_GENRES = ['history', 'story', 'explainer', 'challenge'];

// What src/BriefFilm.jsx draws for each family, in the owner's language. Shown to the model and
// to the owner as is, so neither expects the guide's own medium (chalk, puppets, footage...).
export const FAMILY_LOOK = {
  'flat-graphic': 'nền kem sáng, chữ khối đậm, vòng tròn và mảng màu phẳng',
  'paper-hand': 'nền giấy ngà có vân, chữ có chân như sách, khung viền mảnh',
  'print-ink': 'nền giấy in có chấm mực, chữ khối đậm, khung viền hai lớp',
  'stage-3d': 'sân khấu 3D, khối hình rơi và va chạm, chữ khối đậm',
  'screen-type': 'nền tối như màn hình, lưới mảnh, chữ hiện đại',
  'camera-real': 'nền đen như ống kính máy quay, bốn góc ngắm, chữ kiểu máy đánh chữ',
  'toon-sprite': 'nền kem ấm, viền đen dày kiểu hoạt hình, chữ khối đậm',
  'brace-expand': 'ảnh tư liệu phủ kín khung, nền tối, dấu ngoặc { } mở ra quanh tiêu đề',
};

// One entry per different picture. `same` lists the presets that draw exactly that picture.
export function styleLooks(catalog = buildLemoCatalog()) {
  const number = new Map(allStyles().map((s) => [s.id, s.n]));
  const looks = new Map();
  for (const family of FAMILY_ORDER) {
    for (const s of catalog.filter((x) => x.family === family)) {
      const { id, guide, ...drawn } = s.theme;
      const key = JSON.stringify([s.gradeStyle, drawn]);
      const entry = { id: s.id, n: number.get(s.id) };
      if (looks.has(key)) looks.get(key).ids.push(entry);
      else looks.set(key, { family, ids: [entry], background: drawn.colors.background, colors: [...new Set([drawn.colors.accent, drawn.colors.warm, ...drawn.palette.map((p) => p.col)])].slice(0, 4) });
    }
  }
  return [...looks.values(), { family: 'brace-expand', ids: [{ id: 'brace-expand' }], background: '#071018', colors: ['#f5f1e7'] }];
}

// True when every topic gets the moving 3D blocks behind the text (src/renderMode.js decides).
export function always3d(family) {
  const meta = FAMILY_META[family];
  return Boolean(meta) && chooseRenderMode({}, [], { family, subjects: meta.fit.subjects, category: meta.category }).mode === '3d';
}

export const lookOf = (family) => `${FAMILY_LOOK[family]}${family !== 'stage-3d' && always3d(family) ? ', khối 3D chuyển động phía sau' : ''}`;

export const suggestSchema = {
  type: 'object',
  additionalProperties: false,
  required: ['genre', 'picks'],
  properties: {
    genre: { type: 'string', enum: TOPIC_GENRES },
    picks: {
      type: 'array',
      items: { type: 'object', additionalProperties: false, required: ['id', 'why'], properties: { id: { type: 'string' }, why: { type: 'string' } } },
    },
  },
};

// The catalogue is the fixed part and goes first (system), the topic last, so a provider that
// caches repeated prefixes bills the catalogue at a fraction from the second topic on.
export function suggestSystem(looks = styleLooks()) {
  const lines = [
    'You are the art director of a studio that makes vertical short videos. Given a topic, rank the styles that suit it best from this catalogue.',
    '',
    'Each beat of the film shows a researched photo when one is found, the beat title and captions; the style decides the background, type, frame and colours around them.',
    'One line per look: ids | background | main colours. Ids joined by "=" draw exactly the same picture: use the id whose name fits the topic best, and only one of them.',
  ];
  let family;
  for (const look of looks) {
    if (look.family !== family) { family = look.family; lines.push('', `[${family}] ${lookOf(family)}`); }
    lines.push(`${look.ids.map((s) => s.id).join('=')} | ${look.background} | ${look.colors.join(' ')}`);
  }
  lines.push('',
    'Rules:',
    '- Judge mood, legibility on a phone, and how colours, type and frame carry this topic; a style name is a hint of mood only.',
    '- Give real alternatives: cover at least three families unless the topic clearly rules them out.',
    '- "why": one Vietnamese sentence of at most 25 words, about what the viewer will see and why it helps this topic. Never promise anything the catalogue does not list (no chalk, puppets, footage, drawings).',
    '- "genre": history (a real event, place or person of the past), story (invented tale), explainer (how or why something works), challenge (a daily action over many days).');
  return lines.join('\n');
}

const textOf = (message) => {
  if (message.stop_reason === 'refusal') throw new Error('The model declined this topic; try another wording or OPUSCRAFT_PROVIDER=claude.');
  if (message.stop_reason === 'max_tokens') throw new Error('The answer was cut off at the token limit.');
  return message.content.filter((b) => b.type === 'text').map((b) => b.text).join('');
};

// Keeps the picks that exist and draw a different picture from the ones above them.
export function cleanPicks(picks, looks, top) {
  const out = [];
  for (const { id, why } of Array.isArray(picks) ? picks : []) {
    const look = looks.find((l) => l.ids.some((s) => s.id === id));
    if (!look || !String(why || '').trim() || out.some((p) => p.look === look)) continue;
    out.push({ look, id, why: String(why).replace(/\s+/g, ' ').trim() });
  }
  return out.slice(0, top).map(({ look, id, why }) => ({
    id,
    why,
    look: lookOf(look.family),
    colors: look.colors,
    reel: look.ids.find((s) => s.id === id).n ?? null,
    same: look.ids.map((s) => s.id).filter((x) => x !== id),
  }));
}

export async function suggestStyles(topic, { client, top = 5, model = process.env.OPUSCRAFT_MODEL || CLAUDE_MODEL, looks = styleLooks(), cache = true } = {}) {
  topic = String(topic || '').trim();
  if (!topic) throw new Error('A topic is required.');
  if (!Number.isInteger(top) || top < 1 || top > 10) throw new Error('--top must be a whole number from 1 to 10.');
  client ||= await makeClient({ task: 'suggest-style', cache });
  const system = suggestSystem(looks);
  const ask = `Topic: "${topic}"\nNarration: ${narrationLanguage(topic) === 'vi' ? 'Vietnamese' : 'English'}, 9:16.\nRank the best ${top}, best first.`;
  let problem = '';
  for (let attempt = 1; attempt <= 2; attempt += 1) {
    const message = await client.beta.messages.stream({
      model,
      max_tokens: 8000,
      betas: ['server-side-fallback-2026-07-01'],
      fallbacks: 'default',
      output_config: { effort: 'medium', format: { type: 'json_schema', schema: suggestSchema } },
      system,
      messages: [{ role: 'user', content: problem ? `${ask}\n\n${problem}` : ask }],
    }).finalMessage();
    const reply = JSON.parse(textOf(message));
    const picks = cleanPicks(reply.picks, looks, top);
    if (picks.length === top || (attempt === 2 && picks.length)) return { topic, genre: reply.genre, picks };
    problem = `Your last answer had only ${picks.length} usable styles (${picks.map((p) => p.id).join(', ') || 'none'}). Use ids from the catalogue exactly as written, each from a different line.`;
  }
  throw new Error('The model named no style from the catalogue.');
}

export const suggestionFile = (topic, dir = path.join(ROOT, 'out', 'styles')) => path.join(dir, `${slugify(topic)}.json`);

export function readSuggestions(topic, dir) {
  try {
    const saved = JSON.parse(fs.readFileSync(suggestionFile(topic, dir), 'utf8'));
    return saved.topic === String(topic).trim() ? saved : null;
  } catch { return null; }
}

// --style 2 → the second suggestion for this topic; --style <id> → any style that can be drawn.
export function resolvePick(value, topic, { dir, looks = styleLooks() } = {}) {
  const want = String(value).trim();
  if (/^\d+$/.test(want)) {
    const saved = readSuggestions(topic, dir);
    if (!saved) throw new Error(`No suggestions saved for this title. Run first: node tools/suggest-style.mjs "${topic}"`);
    const pick = saved.picks[Number(want) - 1];
    if (!pick) throw new Error(`--style ${want}: this title has ${saved.picks.length} suggestions.`);
    return pick.id;
  }
  if (want === 'anime3d') throw new Error('anime3d draws its own scenes, not this title film. Run: node tools/write-anime3d.mjs "<tả cảnh>" (docs/anime3d.md).');
  if (want === 'ink3d') throw new Error('ink3d draws its own scenes, not this title film. Run: node tools/write-anime3d.mjs --style ink3d "<tả cảnh>" (docs/ink3d.md).');
  if (!looks.some((l) => l.ids.some((s) => s.id === want))) throw new Error(`Style "${want}" cannot be drawn by this repo. See: npm run style:list`);
  return want;
}

const quote = (s) => `"${String(s).replace(/(["\\$`])/g, '\\$1')}"`;

export function report({ topic, genre, picks }) {
  const lines = [`Chủ đề: ${topic} (thể loại: ${genre})`, ''];
  picks.forEach((p, i) => {
    lines.push(`${i + 1}. ${p.id}${p.reel ? ` (số #${String(p.reel).padStart(3, '0')} trong style reel)` : ''}`,
      `   Vì sao: ${p.why}`, `   Trên hình: ${p.look}. Màu: ${p.colors.join(' ')}`);
    if (p.same.length) lines.push(`   Cùng một hình: ${p.same.join(', ')}`);
  });
  lines.push('', 'Dựng với style bạn chọn (đổi số 1 thành số khác, hoặc ghi thẳng id):', `  bash make-title.sh ${quote(topic)} --style 1`);
  if (genre === 'story') lines.push('', 'Cảnh hành động, đấu võ dựng riêng bằng node tools/write-anime3d.mjs "<tả cảnh>": anime 3D viền đen (docs/anime3d.md), hoặc thêm --style ink3d cho người vẽ mực 2D trên nền 3D (docs/ink3d.md).');
  if (genre === 'history') lines.push('', 'Phim lịch sử nhân vật giấy dùng đường riêng, không qua các style này: docs/rules/lich-su.md, bash make-comic.sh.');
  return lines.join('\n');
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2);
  const usage = 'Usage: node tools/suggest-style.mjs "<chủ đề>" [--top 5] [--fresh]';
  const at = args.indexOf('--top');
  const top = at === -1 ? 5 : Number(args.splice(at, 2)[1]);
  const fresh = args.includes('--fresh');
  const words = args.filter((a) => a !== '--fresh');
  if (words.length !== 1 || words[0].startsWith('--')) {
    console.error(usage);
    process.exitCode = 1;
  } else {
    suggestStyles(words[0], { top, cache: !fresh }).then((result) => {
      const file = suggestionFile(result.topic);
      fs.mkdirSync(path.dirname(file), { recursive: true });
      fs.writeFileSync(file, `${JSON.stringify(result, null, 2)}\n`);
      console.log(report(result));
    }).catch((error) => {
      console.error(`[style] ${error.message}`);
      process.exitCode = 1;
    });
  }
}
