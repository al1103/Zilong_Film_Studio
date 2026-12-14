import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { buildLemoCatalog } from './lemo-catalog.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const FOCUS_TERMS = {
  'phổ': ['oscilloscope', 'spectrum', 'spectral'],
  'tần số': ['oscilloscope', 'frequency', 'spectrum', 'hz'],
  'đỉnh': ['peak', 'peaks', 'spike'],
  'sóng': ['waveform', 'wave', 'oscillation'],
  'âm thanh': ['audio', 'recording', 'sound design'],
  'giọng': ['voice', 'speech', 'vocal'],
  'hát': ['singing', 'singer', 'vocal'],
  hash: ['hash', 'fingerprint', 'checksum'],
  mã: ['source code', 'code', 'hash', 'identifier'],
  'dữ liệu': ['data visualization', 'data', 'chart', 'graph'],
  database: ['database', 'indexing', 'database search'],
  'tra cứu': ['lookup', 'retrieval', 'search index'],
  quán: ['cafe', 'restaurant', 'coffee shop'],
  'ồn': ['noise', 'noisy', 'crowded', 'ambient sound'],
  'điện thoại': ['smartphone', 'mobile phone', 'phone', 'handset'],
  'so sánh': ['comparison', 'compare', 'contrast', 'before and after'],
  khác: ['difference', 'contrast', 'change'],
  'vân tay': ['fingerprint', 'fingerprint matching'],
  kết: ['ending', 'closing', 'conclusion', 'recap'],
  mở: ['opening', 'hook', 'intro', 'reveal'],
  vẽ: ['draw', 'drawing', 'diagram', 'illustration'],
  'đồ hoạ': ['graphic design', 'infographic', 'graphics'],
  'đồ họa': ['graphic design', 'infographic', 'graphics'],
};

const ARCHETYPE_TERMS = {
  explainer: ['explainer', 'explain', 'how it works', 'lesson'],
  teardown: ['teardown', 'taken apart', 'disassembly', 'exploded'],
  promo: ['promo', 'product', 'launch', 'brand'],
  demo: ['demo', 'demonstration', 'walkthrough'],
  title: ['title sequence', 'opening credits', 'title'],
  story: ['story', 'storytelling', 'narrative'],
};

const SUBJECT_TERMS = {
  data: ['data visualization', 'chart', 'graph', 'statistics', 'data'],
  ui: ['interface', 'screen', 'user interface', 'software'],
  '3d': ['three-dimensional', 'three.js', '3d model', '3d'],
  text: ['typography', 'lettering', 'type design', 'text'],
  motion: ['motion', 'animation', 'movement', 'camera'],
  object: ['product', 'physical object', 'device', 'object'],
};

const fold = (value) => String(value ?? '')
  .normalize('NFD')
  .replace(/\p{Diacritic}/gu, '')
  .toLowerCase()
  .replace(/[đ]/g, 'd')
  .replace(/[^a-z0-9]+/g, ' ')
  .trim();
const focusMap = new Map(Object.entries(FOCUS_TERMS)
  .map(([term, translations]) => [fold(term), translations.map(fold)]));

const hasPhrase = (text, phrase) => ` ${text} `.includes(` ${fold(phrase)} `);
const termsFor = (beat) => [
  ...(Array.isArray(beat.lemoFocus) ? beat.lemoFocus : []),
  ...(Array.isArray(beat.focus) ? beat.focus : []),
];

export function loadLemoStyles(root = ROOT) {
  const stylesDir = path.join(root, 'shotcraft/lemo-opuscar/styles');
  return buildLemoCatalog({ root: stylesDir }).map((style) => ({
    ...style,
    sourcePath: path.join(root, style.guide),
    profileText: fold([
      style.title,
      style.summary,
      style.use,
      style.description,
      style.label,
      style.family,
    ].join(' ')),
  }));
}

const idf = (term, styles) => {
  const count = styles.filter((style) => hasPhrase(style.profileText, term)).length;
  return Math.min(3, Math.log(1 + styles.length / Math.max(1, count)));
};

export function scoreLemoStyle(style, beat, brief = {}, corpus = [style]) {
  const why = [];
  let score = 0;
  const used = new Set();
  const focusTerms = termsFor(beat).slice(0, 3).map((term) => ({
    label: String(term),
    terms: focusMap.get(fold(term)) ?? [fold(term)],
  }));

  for (const focus of focusTerms) {
    const matched = focus.terms
      .map(fold)
      .filter((term) => term && !used.has(term) && hasPhrase(style.profileText, term))
      .sort((a, b) => idf(b, corpus) - idf(a, corpus) || a.localeCompare(b))[0];
    if (matched) {
      used.add(matched);
      const points = idf(matched, corpus);
      score += points;
      why.push(`focus “${focus.label}” → ${matched} (+${points.toFixed(1)})`);
    }
  }

  if (Array.isArray(brief.categories)) {
    const matches = brief.categories.filter((category) => style.categories?.includes(category));
    if (matches.length) {
      const points = Math.min(3, 1.5 + (matches.length - 1) * 0.5);
      score += points;
      why.push(`đúng nhóm ${matches.join(', ')} (+${points.toFixed(1)})`);
    }
  }

  const archetypeTerms = ARCHETYPE_TERMS[fold(brief.archetype)] ?? [];
  const archetype = style.archetypes?.includes(brief.archetype)
    ? brief.archetype
    : archetypeTerms.map(fold).find((term) => hasPhrase(style.profileText, term));
  if (archetype) {
    const points = style.archetypes?.includes(brief.archetype) ? 1.5 : Math.min(1.5, idf(archetype, corpus));
    score += points;
    why.push(`thể loại ${brief.archetype} (+${points.toFixed(1)})`);
  }

  if (style.subjects?.includes(brief.subject)) {
    score += 1;
    why.push(`chủ thể ${brief.subject} (+1.0)`);
  }
  if (brief.rhythm && style.rhythm?.includes(brief.rhythm)) {
    score += 0.5;
    why.push(`nhịp ${brief.rhythm} (+0.5)`);
  }
  if (brief.vertical && (hasPhrase(style.profileText, '16:9') || hasPhrase(style.profileText, 'landscape frame'))) {
    score -= 1;
    why.push('phạt khung 16:9 (−1.0)');
  }

  return { score, why, matchedTermCount: used.size };
}

export function rankLemoStyles(styles, beat, brief, topN = 5) {
  if (!Number.isInteger(topN) || topN < 1) throw new Error('--top phải là số nguyên dương');
  return styles
    .map((style) => ({ style, ...scoreLemoStyle(style, beat, brief, styles) }))
    .sort((a, b) => b.score - a.score ||
      b.matchedTermCount - a.matchedTermCount ||
      a.style.id.localeCompare(b.style.id))
    .slice(0, topN);
}
