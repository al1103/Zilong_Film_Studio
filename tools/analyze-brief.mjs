#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createShotcraftScorer } from './style-scoring.mjs';
import { buildLemoCatalog } from './lemo-catalog.mjs';
import { resolveStyle } from './resolve-style.mjs';
import { validateTheme } from '../src/lemoThemes.js';
import { briefBeatId, fitsBlueprintSheet, getBriefMetadata, isHistoricalBrief } from '../src/briefVideoUtils.js';
import { chooseRenderMode } from '../src/renderMode.js';
import { isApprovedSourceUrl } from './research-brief.mjs';
import { GENRES } from './retention-rules.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const [scriptPath, outputPath = 'out/brief-style-selection.json'] = process.argv.slice(2);

const fail = (message) => {
  console.error(message);
  process.exit(1);
};

if (!scriptPath || scriptPath === '--help') {
  console.log('Usage: node tools/analyze-brief.mjs <script.json> [selection.json]');
  process.exit(scriptPath === '--help' ? 0 : 1);
}
if (!/\.json$/i.test(outputPath)) {
  fail('Output path must end with .json so the Markdown report cannot overwrite the JSON selection.');
}

const script = JSON.parse(fs.readFileSync(path.resolve(ROOT, scriptPath), 'utf8'));
if (!script || typeof script !== 'object' || !Array.isArray(script.beats) || script.beats.length === 0) {
  fail('Brief must be a JSON object with a non-empty beats array.');
}
if (!/^[a-z0-9][a-z0-9_-]*$/i.test(script.name || '')) fail('Brief name must contain only letters, numbers, _ or -.');
if (script.genre !== undefined && !GENRES.includes(script.genre)) fail(`Brief field "genre" must be one of: ${GENRES.join(', ')}.`);
if (script.pickedStyle !== undefined && typeof script.pickedStyle !== 'string') fail('Brief field "pickedStyle" must be a style id.');

const catalog = JSON.parse(fs.readFileSync(path.join(ROOT, 'shotcraft/catalog.json'), 'utf8'));
const library = JSON.parse(fs.readFileSync(path.join(ROOT, 'shotcraft/library.json'), 'utf8'));
const categorySet = new Set(library.styles.map((style) => style.category));
const brief = {
  subject: 'data',
  archetype: 'explainer',
  rhythm: 'vo',
  shot: 4.5,
  energy: 'mid',
  ...script.brief,
};
if (script.brief !== undefined && (!script.brief || typeof script.brief !== 'object' || Array.isArray(script.brief))) {
  fail('Brief field "brief" must be an object.');
}
brief.vertical = brief.vertical ?? ((brief.format ?? script.format ?? '9:16') === '9:16');

for (const [key, values] of Object.entries({
  subject: catalog.subjects,
  archetype: catalog.archetypes,
  energy: catalog.energies,
})) {
  if (!values.includes(brief[key])) fail(`Brief field "${key}" must be one of: ${values.join(', ')}.`);
}
if (!['vo', 'beat', 'silent'].includes(brief.rhythm)) fail('Brief rhythm must be one of: vo, beat, silent.');

const researchSources = Array.isArray(script.researchSources) ? script.researchSources : [];
const sourceIds = new Set();
for (const [index, source] of researchSources.entries()) {
  if (!source || typeof source !== 'object' || Array.isArray(source)) fail(`Research source ${index + 1} must be an object.`);
  if (typeof source.id !== 'string' || !source.id) fail(`Research source ${index + 1} needs a string id.`);
  if (sourceIds.has(source.id)) fail(`Duplicate research source id "${source.id}".`);
  if (typeof source.title !== 'string' || !source.title) fail(`Research source "${source.id}" needs a title.`);
  if (!isApprovedSourceUrl(source.url)) fail(`Research source "${source.id}" must be an allowlisted https URL.`);
  if (source.note !== undefined && typeof source.note !== 'string') fail(`Research source "${source.id}" note must be a string.`);
  sourceIds.add(source.id);
}

const BEAT_FIELDS = new Set([
  'id', 'title', 'summary', 'narration', 'description', 'focus', 'categories',
  'durationSeconds', 'shotSeconds', 'narrationSeconds', 'subject', 'archetype', 'energy', 'rhythm', 'shot', 'vertical',
  'researchQuery', 'researchQueryVi', 'imageQuery', 'imageQueryVi', 'sourceIds', 'supplement', 'visualContext', 'role', 'story',
  // explainer (docs/explainer.md) and challenge (docs/challenge.md)
  'link', 'step', 'ask', 'test', 'day', 'milestone', 'total', 'tone',
]);
script.beats.forEach((beat, index) => {
  const label = `Beat ${index + 1}`;
  if (!beat || typeof beat !== 'object' || Array.isArray(beat)) fail(`${label} must be an object.`);
  for (const key of Object.keys(beat)) {
    if (!BEAT_FIELDS.has(key)) fail(`${label} has unsupported field "${key}".`);
  }
  if (beat.id !== undefined && typeof beat.id !== 'string') fail(`${label} field "id" must be a string.`);
  if (beat.title !== undefined && typeof beat.title !== 'string') fail(`${label} field "title" must be a string.`);
  if (!beat.title && !beat.id) fail(`${label} must have a title or id.`);
  for (const key of ['summary', 'narration', 'description']) {
    if (beat[key] !== undefined && typeof beat[key] !== 'string') fail(`${label} field "${key}" must be a string.`);
  }
  if (beat.focus !== undefined && (!Array.isArray(beat.focus) || !beat.focus.every((item) => typeof item === 'string'))) {
    fail(`${label} field "focus" must be an array of strings.`);
  }
  if (beat.categories !== undefined) {
    if (!Array.isArray(beat.categories) || !beat.categories.every((item) => typeof item === 'string')) {
      fail(`${label} field "categories" must be an array of strings.`);
    }
    const unknown = beat.categories.filter((category) => !categorySet.has(category));
    if (unknown.length) fail(`${label} has unknown categories: ${unknown.join(', ')}.`);
  }
  for (const [key, values] of Object.entries({
    subject: catalog.subjects,
    archetype: catalog.archetypes,
    energy: catalog.energies,
  })) {
    if (beat[key] !== undefined && !values.includes(beat[key])) {
      fail(`${label} field "${key}" must be one of: ${values.join(', ')}.`);
    }
  }
  if (beat.role !== undefined && !['hook', 'reveal', 'twist', 'payoff'].includes(beat.role)) {
    fail(`${label} field "role" must be one of: hook, reveal, twist, payoff.`);
  }
  if (beat.story !== undefined && !['proof', 'human'].includes(beat.story)) {
    fail(`${label} field "story" must be one of: proof, human.`);
  }
  if (beat.rhythm !== undefined && !['vo', 'beat', 'silent'].includes(beat.rhythm)) {
    fail(`${label} field "rhythm" must be one of: vo, beat, silent.`);
  }
  for (const key of ['shot', 'durationSeconds', 'shotSeconds', 'narrationSeconds']) {
    if (beat[key] !== undefined && (!Number.isFinite(Number(beat[key])) || Number(beat[key]) <= 0)) {
      fail(`${label} field "${key}" must be a finite number greater than 0.`);
    }
  }
  if (beat.vertical !== undefined && typeof beat.vertical !== 'boolean') {
    fail(`${label} field "vertical" must be a boolean.`);
  }
  for (const key of ['researchQuery', 'researchQueryVi', 'imageQuery', 'imageQueryVi', 'supplement']) {
    if (beat[key] !== undefined && typeof beat[key] !== 'string') fail(`${label} field "${key}" must be a string.`);
  }
  if (beat.sourceIds !== undefined) {
    if (!Array.isArray(beat.sourceIds) || !beat.sourceIds.every((id) => typeof id === 'string')) {
      fail(`${label} field "sourceIds" must be an array of strings.`);
    }
    const unknown = beat.sourceIds.filter((id) => !sourceIds.has(id));
    if (unknown.length) fail(`${label} references unknown research source ids: ${unknown.join(', ')}.`);
  }
  if (beat.visualContext !== undefined) {
    const context = beat.visualContext;
    if (!context || typeof context !== 'object' || Array.isArray(context)) {
      fail(`${label} field "visualContext" must be an object.`);
    }
    for (const key of ['composition', 'action', 'camera', 'historicalCaution']) {
      if (context[key] !== undefined && typeof context[key] !== 'string') {
        fail(`${label} visualContext.${key} must be a string.`);
      }
    }
    for (const key of ['verifiedDetails', 'props', 'avoid', 'sourceIds']) {
      if (context[key] !== undefined && (!Array.isArray(context[key]) || !context[key].every((item) => typeof item === 'string'))) {
        fail(`${label} visualContext.${key} must be an array of strings.`);
      }
    }
    const contextUnknown = (context.sourceIds || []).filter((id) => !sourceIds.has(id));
    if (contextUnknown.length) fail(`${label} visualContext references unknown research source ids: ${contextUnknown.join(', ')}.`);
  }
});

const beats = script.beats.map((beat, index) => {
  if (!beat || typeof beat !== 'object' || !(beat.title || beat.id)) {
    fail(`Beat ${index + 1} must have a title or id.`);
  }
  return {
    ...beat,
    id: briefBeatId(beat, index),
    title: beat.title || beat.id,
    focus: Array.isArray(beat.focus) ? beat.focus : [],
    categories: Array.isArray(beat.categories) ? beat.categories : [],
  };
});

const seenBeatIds = new Set();
for (const beat of beats) {
  if (seenBeatIds.has(beat.id)) fail(`Duplicate beat id "${beat.id}"; research images and scene plates are keyed by beat id.`);
  seenBeatIds.add(beat.id);
}

// Historical briefs always render as a content-derived 3D diorama, even when
// a native DOM style (Blueprint / Brace Expand) wins the semantic score.
// A style the owner picked (script.pickedStyle, from tools/suggest-style.mjs) is drawn as picked.
const pickedStyle = script.pickedStyle || '';
const historical = !pickedStyle && isHistoricalBrief({ ...script, beats });

const lemoCatalog = buildLemoCatalog();
const lemoScorer = createShotcraftScorer(lemoCatalog);
const scorer = createShotcraftScorer(library.styles);
const termsFor = (beat) => [...beat.focus, beat.title, beat.summary, beat.narration, beat.description].filter(Boolean);
const aggregate = (style, scoreBeat) => {
  const perBeat = beats.map((beat) => scoreBeat(style, { ...brief, ...beat, vertical: brief.vertical }, termsFor(beat)));
  const score = perBeat.reduce((sum, result) => sum + result.score, 0) / perBeat.length;
  const reasonCounts = new Map();
  let matchedTermCount = 0;
  let categoryMatchCount = 0;
  let lexicalScore = 0;
  for (const result of perBeat) {
    for (const reason of result.why) reasonCounts.set(reason, (reasonCounts.get(reason) || 0) + 1);
    matchedTermCount += result.matchedTermCount || 0;
    categoryMatchCount += result.categoryMatchCount || 0;
    lexicalScore += result.lexicalScore || 0;
  }
  const why = [...reasonCounts]
    .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
    .slice(0, 6)
    .map(([reason, count]) => `${reason} (${count}/${beats.length} beat)`);
  return {
    score,
    scoreRounded: Number(score.toFixed(3)),
    why,
    beatScores: perBeat.map((result) => Number(result.score.toFixed(3))),
    matchedTermCount,
    categoryMatchCount,
    lexicalScore,
  };
};

const rankScores = (a, b) =>
  b.score - a.score ||
  b.matchedTermCount - a.matchedTermCount ||
  b.categoryMatchCount - a.categoryMatchCount ||
  b.lexicalScore - a.lexicalScore ||
  a.id.localeCompare(b.id);

const lemoScores = lemoCatalog
  .map((style) => ({ ...style, ...aggregate(style, lemoScorer) }))
  .sort(rankScores);

const pickedLemo = lemoScores.find((style) => style.id === pickedStyle);
if (pickedStyle && !pickedLemo && pickedStyle !== 'brace-expand') {
  fail(`Picked style "${pickedStyle}" cannot be drawn; use a Lemo id (npm run style:list) or brace-expand.`);
}
const lemoWinner = pickedLemo || lemoScores[0];
if (!lemoWinner) fail('Lemo catalog returned no candidates.');
if (!fs.existsSync(path.join(ROOT, lemoWinner.guide))) {
  fail(`Winning Lemo guide does not exist: ${lemoWinner.guide}`);
}
validateTheme(lemoWinner.theme);
if (resolveStyle(lemoWinner.id).guide !== path.join(ROOT, lemoWinner.guide)) {
  fail(`Winning Lemo style "${lemoWinner.id}" does not resolve to its guide.`);
}
const tieIds = lemoScores
  .filter((style) => Math.abs(style.score - lemoWinner.score) < 1e-9)
  .map((style) => style.id);

const shotcraftScores = library.styles.map((style) => ({
  ...style,
  ...aggregate(style, scorer),
})).sort(rankScores);

const renderAdapterFor = (style) => {
  if (['data', 'interaction', 'typography', 'ui-entrance'].includes(style.category)) return 'dark-keynote';
  if (['effects', 'rhythm'].includes(style.category)) return 'neon-tubes';
  if (style.subjects.includes('3d') || style.subjects.includes('object')) return 'lowpoly-island';
  if (style.subjects.includes('motion')) return 'neon-tubes';
  return 'dark-keynote';
};

const familyForAdapter = (adapter) => {
  if (adapter === 'lowpoly-island' || adapter === 'neon-tubes') return 'stage-3d';
  return 'screen-type';
};

const shotcraftWinner = shotcraftScores.find((style) => style.id === pickedStyle) || shotcraftScores[0];
const shotcraftNative = !historical && shotcraftWinner.id === 'brace-expand';
const shotcraftAdapter = shotcraftNative ? shotcraftWinner.id : renderAdapterFor(shotcraftWinner);
const shotcraftGrade = shotcraftNative ? 'dark-keynote' : shotcraftAdapter;
const lemoNative = !historical && lemoWinner.id === 'blueprint' && fitsBlueprintSheet({ ...script, beats });
const forceHistoricalThree = (decision) => historical && decision.mode !== '3d'
  ? {
    ...decision,
    mode: '3d',
    why: [...decision.why, 'cảnh lịch sử: renderer dựng diorama 3D theo nội dung brief'],
  }
  : decision;
const lemoRenderMode = forceHistoricalThree(chooseRenderMode(brief, beats, {
  family: lemoWinner.family,
  subjects: lemoWinner.subjects,
  category: lemoWinner.category,
  threeAvailable: !lemoNative,
  threeUnavailableReason: lemoNative ? 'renderer Blueprint gốc không dùng Three.js' : undefined,
}));
const shotcraftRenderMode = forceHistoricalThree(chooseRenderMode(brief, beats, {
  family: familyForAdapter(shotcraftAdapter),
  category: shotcraftWinner.category,
  subjects: shotcraftWinner.subjects,
  threeAvailable: !shotcraftNative,
  threeUnavailableReason: shotcraftNative ? 'renderer Brace Expand gốc không dùng Three.js' : undefined,
}));
const sceneRenderer = historical ? 'historical-diorama' : undefined;

const result = {
  scriptName: script.name,
  brief,
  beatCount: beats.length,
  // What make-brief.sh renders: both libraries to compare, or only the style that was picked.
  ...(pickedStyle ? { pickedStyle } : {}),
  variants: !pickedStyle ? ['lemo', 'shotcraft'] : [pickedLemo ? 'lemo' : 'shotcraft'],
  video: getBriefMetadata({ ...script, brief: { ...script.brief, ...brief }, beats }),
  lemo: {
    id: lemoWinner.id,
    title: lemoWinner.title,
    family: lemoWinner.family,
    guide: lemoWinner.guide,
    grade: lemoWinner.grade,
    gradeStyle: lemoWinner.gradeStyle,
    palette: lemoWinner.palette,
    theme: lemoWinner.theme,
    renderMode: lemoRenderMode,
    sceneRenderer,
    nativeRenderer: lemoNative,
    renderable: true,
    score: lemoWinner.score,
    scoreRounded: lemoWinner.scoreRounded,
    matchedTermCount: lemoWinner.matchedTermCount,
    categoryMatchCount: lemoWinner.categoryMatchCount,
    tieCount: tieIds.length,
    tieIds: tieIds.slice(0, 10),
    why: lemoWinner.why,
    beatScores: lemoWinner.beatScores,
    candidatesScored: lemoScores.length,
  },
  shotcraft: {
    ...shotcraftWinner,
    candidatesScored: shotcraftScores.length,
    renderAdapter: shotcraftAdapter,
    gradeStyle: shotcraftGrade,
    nativeRenderer: shotcraftNative,
    renderMode: shotcraftRenderMode,
    sceneRenderer,
  },
  top: {
    lemo: lemoScores.slice(0, 5).map(({ id, title, family, score, matchedTermCount, categoryMatchCount, why }) => ({
      id, title, family, score, matchedTermCount, categoryMatchCount, why,
    })),
    shotcraft: shotcraftScores.slice(0, 5).map(({ id, card, category, score, matchedTermCount, categoryMatchCount, why }) => ({
      id, card, category, score, matchedTermCount, categoryMatchCount, why,
    })),
  },
  script: { ...script, brief: { ...script.brief, ...brief }, beats },
};

const modeDisclosure = (decision) => decision.mode === '3d'
  ? '3D: generic baked falling-box simulation + family overlay; native guide effects (footage/shaders/stroke/particles/rig) not simulated.'
  : 'DOM: family presentation layer; native guide effects (footage/shaders/stroke/particles/rig) not simulated.';
const historicalDisclosure = 'Renderer: `historical-diorama` — a historical diorama in Three.js, assembled procedurally from the brief text (terrain, fortifications, trench line, air supply, timeline, capture marker, negotiation table). Schematic reconstruction, not archival footage or exact troop positions.';

const lines = [
  `# Style selection — ${script.name}`,
  '',
  `Brief: ${brief.subject} · ${brief.archetype} · ${brief.energy} · ${brief.rhythm} · ${beats.length} beat(s)`,
  ...(pickedStyle ? ['', `Picked by hand: **${pickedStyle}**. Only this style is rendered.`] : []),
  '',
  '## Lemo-Opuscar winner',
  '',
  `**${result.lemo.id}** — ${result.lemo.title} · family \`${result.lemo.family}\` · ${result.lemo.score.toFixed(2)} points; ${result.lemo.why.join('; ') || 'base brief match'}.`,
  `Guide: \`${result.lemo.guide}\``,
  historical
    ? historicalDisclosure
    : lemoNative
    ? `Native effect: \`blueprint\` 2D schematic renderer in Remotion; no Three.js and no generic image slide. ffmpeg grade alias: \`${result.lemo.gradeStyle}\`.`
    : `Presentation adapter: \`${result.lemo.family}\`; ffmpeg grade alias: \`${result.lemo.gradeStyle}\`. ${modeDisclosure(result.lemo.renderMode)}`,
  `Render mode: **${result.lemo.renderMode.mode.toUpperCase()}** (DOM ${result.lemo.renderMode.scores.dom} · Three ${result.lemo.renderMode.scores.three}) — ${result.lemo.renderMode.why.join('; ')}.`,
  `Semantic evidence: ${result.lemo.matchedTermCount} matched term(s), ${result.lemo.categoryMatchCount} category match(es).`,
  `Tie: ${result.lemo.tieCount === 1 ? 'none (unique score)' : `${result.lemo.tieCount} styles share the winning score (${result.lemo.tieIds.join(', ')})`}.`,
  '',
  '## Shotcraft winner',
  '',
  `**${result.shotcraft.id}** (${result.shotcraft.category}) — ${result.shotcraft.score.toFixed(2)} points; ${result.shotcraft.why.join('; ') || 'base brief match'}.`,
  shotcraftNative
    ? `Native effect: \`brace-expand\` title reveal in Remotion; the scene still is background only. ffmpeg grade alias: \`${result.shotcraft.gradeStyle}\`.`
    : historical
    ? historicalDisclosure
    : `Render adapter: \`${result.shotcraft.renderAdapter}\` (visual translation; recipe detail remains a Shotcraft guide, not a dedicated renderer).`,
  `Render mode: **${result.shotcraft.renderMode.mode.toUpperCase()}** (DOM ${result.shotcraft.renderMode.scores.dom} · Three ${result.shotcraft.renderMode.scores.three}) — ${result.shotcraft.renderMode.why.join('; ')}. ${historical ? 'Historical diorama; generic scene simulation is not used.' : shotcraftNative ? 'Native Shotcraft effect; generic scene simulation is not used.' : modeDisclosure(result.shotcraft.renderMode)}`,
  `Source: \`${result.shotcraft.source}\``,
  '',
  '## Top candidates',
  '',
  '| Thư viện | Style | Điểm | Matches |',
  '|---|---|---:|---:|',
  ...result.top.lemo.map((row) => `| Lemo | \`${row.id}\` | ${row.score.toFixed(2)} | ${row.matchedTermCount} |`),
  ...result.top.shotcraft.map((row) => `| Shotcraft | \`${row.id}\` | ${row.score.toFixed(2)} | ${row.matchedTermCount} |`),
  '',
  `Chấm trên ${result.lemo.candidatesScored} Lemo style (7 family adapter) và ${result.shotcraft.candidatesScored} style Shotcraft; điểm là trung bình theo các beat, có tie-break theo semantic match/category trước id.`,
];

const jsonOut = path.resolve(ROOT, outputPath);
const reportOut = jsonOut.replace(/\.json$/i, '.md');
fs.mkdirSync(path.dirname(jsonOut), { recursive: true });
fs.writeFileSync(jsonOut, JSON.stringify(result, null, 2) + '\n');
fs.writeFileSync(reportOut, lines.join('\n') + '\n');
console.log(`Lemo: ${result.lemo.id} (${result.lemo.score.toFixed(2)}; mode ${result.lemo.renderMode.mode}; matches ${result.lemo.matchedTermCount}; ties ${result.lemo.tieCount})`);
console.log(`Shotcraft: ${result.shotcraft.id} (${result.shotcraft.score.toFixed(2)}; adapter ${result.shotcraft.renderAdapter}; mode ${result.shotcraft.renderMode.mode})`);
if (pickedStyle) console.log(`Picked: ${pickedStyle} (only this style is rendered)`);
console.log(`Wrote ${path.relative(ROOT, jsonOut)} and ${path.relative(ROOT, reportOut)}`);
