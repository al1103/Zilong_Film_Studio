#!/usr/bin/env node
// review-script.mjs — the retention reviewer: a second model reads a finished
// brief the way a viewer scrolling the feed would, scores it against the house
// retention rules (docs/retention-rules.md), points at the exact beat and field
// that loses the viewer, and (with --fix) has the writer rewrite only those
// spots. The loop runs until the review passes or the rounds run out.
//
//   node tools/review-script.mjs brief.json                    review only, prints the feedback
//   node tools/review-script.mjs brief.json --fix out.json     review, fix the named spots, review again
//        [--rounds N] [--report out.review.md] [--lang vi|en]
//
// Exit 0: the brief passes. Exit 1: it still needs work (the feedback says where).
// Exit 2: the review could not run (no Claude or DeepSeek credentials, network); the brief is untouched.
// Credentials: `ant auth login`, ANTHROPIC_API_KEY or DEEPSEEK_API_KEY (tools/llm.mjs). OPUSCRAFT_MODEL
// overrides the model; REVIEW_LANG sets the feedback language (vi by default).
//
// Only text is rewritten: a beat's narration or title, the comic hook card, the
// premise, the publish title and thumbnail texts. Everything else in the brief stays
// as it was; feedback on events (what the picture does) is reported for a person to edit.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { CLAUDE_MODEL, makeClient as llmClient } from './llm.mjs';
import { loadQualityConfig } from './quality-config.mjs';
import { checkBriefRetention, checkOpening, checkVisual, coherenceProblems, genreOf, loadRetentionRules, promptRules, wordCount } from './retention-rules.mjs';

export const DEFAULT_MODEL = CLAUDE_MODEL;
export const AREAS = ['idea', 'hook', 'opening', 'escalation', 'twist', 'ending', 'clarity', 'coherence'];
export const TEXT_FIELDS = ['narration', 'title', 'hook', 'premise', 'publishTitle', 'thumbnail'];
const FIELDS = [...TEXT_FIELDS, 'events'];

const AREA_TEXT = {
  idea: 'the topic and the angle: a stranger in the feed would stop for this idea, and this take is not the same video other channels already made on it (a new angle, a format brought over from another niche for the first time, or the fact most versions skip); a copy of a viral script scores 0',
  hook: 'the first sentence: a paradox, question or flat rule in at most 10 words that makes a scroller stop',
  opening: 'frame 0 and the first second: the hook card text (comic.hook), what the first beat shows at once, nothing to wait for',
  escalation: 'each beat raises the stakes over the last; no beat repeats or stalls; one fact per beat',
  twist: 'one real reversal at the right point that changes what the viewer thought',
  ending: 'the payoff lands in a short line that loops back to the hook (or, for a story, recasts the opening)',
  clarity: 'short plain spoken sentences a viewer gets on one hearing; numbers made tangible; no jargon',
  coherence: 'one story told in order: the same person or thing wants the same thing from start to end, every beat happens because of (so) or against (but) the one before, nobody and nothing important appears from nowhere, and the question the hook opens gets a real answer at the end; read the beats aloud joined with "so" or "but", and if only "and then" fits anywhere, score under 8',
};

const textOf = (value) => (typeof value === 'string' ? value : value?.text) || '';

// What the pipeline's own checks already found (the reviewer must fix these too).
export function pipelineChecks(script, allRules = loadRetentionRules()) {
  return [...checkBriefRetention(script, allRules), ...checkVisual(script, allRules), ...checkOpening(script, allRules), ...coherenceProblems(script, allRules)];
}

export function reviewSchema() {
  const scores = Object.fromEntries(AREAS.map((area) => [area, { type: 'integer' }]));
  return {
    type: 'object',
    additionalProperties: false,
    required: ['verdict', 'scores', 'dropOff', 'weakLink', 'fixes'],
    properties: {
      verdict: { type: 'string', enum: ['pass', 'revise'] },
      scores: { type: 'object', additionalProperties: false, required: AREAS, properties: scores },
      dropOff: {
        type: 'object',
        additionalProperties: false,
        required: ['beat', 'why'],
        properties: { beat: { type: 'integer' }, why: { type: 'string' } },
      },
      weakLink: {
        type: 'object',
        additionalProperties: false,
        required: ['beat', 'why'],
        properties: { beat: { type: 'integer' }, why: { type: 'string' } },
      },
      fixes: {
        type: 'array',
        items: {
          type: 'object',
          additionalProperties: false,
          required: ['beat', 'field', 'index', 'problem', 'fix'],
          properties: {
            beat: { type: 'integer' },
            field: { type: 'string', enum: FIELDS },
            index: { type: 'integer' },
            problem: { type: 'string' },
            fix: { type: 'string' },
          },
        },
      },
    },
  };
}

export function patchSchema() {
  return {
    type: 'object',
    additionalProperties: false,
    required: ['patches'],
    properties: {
      patches: {
        type: 'array',
        items: {
          type: 'object',
          additionalProperties: false,
          required: ['beat', 'field', 'index', 'value'],
          properties: {
            beat: { type: 'integer' },
            field: { type: 'string', enum: TEXT_FIELDS },
            index: { type: 'integer' },
            value: { type: 'string' },
          },
        },
      },
    },
  };
}

// The brief as the reviewer sees it: numbered beats, what is said and what is shown.
export function scriptForReview(script) {
  const wpm = 185;
  let at = 0;
  const beats = (script.beats || []).map((beat, i) => {
    const seconds = Number(beat.narrationSeconds) || Math.max(2, (wordCount(beat.narration) / wpm) * 60 + 0.8);
    const line = {
      beat: i + 1,
      startsAt: Math.round(at * 10) / 10,
      role: beat.role,
      ...(beat.story ? { story: beat.story } : {}),
      ...(beat.scene ? { scene: beat.scene } : {}),
      ...(beat.link ? { follows: `${beat.link.how}: ${beat.link.why}` } : {}),
      title: beat.title,
      narration: beat.narration,
      shows: (beat.events || []).map((e) => `${e.do}${e.text ? ` "${e.text}"` : ''}${e.side ? ` side ${e.side}` : ''}${e.act ? ` ${e.act}` : ''} @${e.at ?? 0}s`)
        .concat(beat.visualContext ? [`${beat.visualContext.composition}; ${beat.visualContext.action}`] : []),
    };
    at += seconds;
    return line;
  });
  return {
    title: script.title,
    genre: genreOf(script),
    ...(script.premise ? { premise: script.premise } : {}),
    ...(script.spine ? { spine: script.spine } : {}),
    ...(script.comic ? { hookCard: textOf(script.comic.hook) || null, sides: Object.fromEntries(Object.entries(script.comic.sides || {}).map(([k, v]) => [k, v.name])) } : {}),
    beats,
    ...(script.publish ? { publish: { title: script.publish.title, thumbnails: (script.publish.thumbnails || []).map(textOf) } } : {}),
  };
}

export function buildReviewPrompt(script, { allRules = loadRetentionRules(), checks = pipelineChecks(script, allRules), lang = 'vi', min = 8 } = {}) {
  const genre = genreOf(script);
  const feedback = lang === 'en' ? 'English' : 'Vietnamese';
  return [
    'Review this short-video script for viewer retention before it is rendered.',
    '',
    'Read it as a viewer scrolling a phone feed with the sound on: second by second, where would you swipe away, and why? Then score it and name the exact spots to fix.',
    '',
    `The house retention rules for the "${genre}" genre (docs/retention-rules.md):`,
    ...promptRules(allRules, genre),
    '',
    checks.length
      ? `The pipeline's own checks already flag these; each one needs a fix too:\n${checks.map((c) => `- ${c}`).join('\n')}`
      : 'The pipeline\'s own checks pass.',
    '',
    `Score each area from 0 to 10 (${min} or more passes):`,
    ...AREAS.map((area) => `- ${area}: ${AREA_TEXT[area]}`),
    '',
    'dropOff: the beat number where a viewer is most likely to leave, and why, in one sentence.',
    '',
    `weakLink: the beat that follows least from what came before it, and what is missing between them, in one ${feedback} sentence.`,
    '',
    'fixes: one entry per weak spot, most damaging first, at most 8. Point at the exact place:',
    '- beat: the beat number (1-based), or 0 for something that belongs to the whole video (hook card, premise, publish title, thumbnail).',
    '- field: narration or title (of that beat), hook (the comic hook card shown on frame 0, 2 to 5 words), premise, publishTitle, thumbnail (index = which thumbnail, 0-based), or events (what the picture does; a person edits those).',
    '- index: 0 unless the field is thumbnail.',
    `- problem: what loses the viewer there, in ${feedback}, one or two sentences.`,
    '- fix: the concrete rewrite in the script\'s own language (the new line, not advice), or for events what to change in the picture.',
    '',
    'Keep every fact as it is. If a stronger line would need a fact the script does not already state, say so in problem and keep the fix to the facts given. Do not invent numbers, names or quotes.',
    `verdict: "pass" only when every score is ${min} or more and nothing important is left to fix; otherwise "revise".`,
    '',
    'The script (JSON):',
    JSON.stringify(scriptForReview(script), null, 1),
  ].join('\n');
}

export function buildRevisePrompt(script, review) {
  const fixes = review.fixes.filter((fix) => TEXT_FIELDS.includes(fix.field));
  return [
    'Apply these retention fixes to the script, and change nothing else.',
    '',
    'Return one patch per spot you change: beat (1-based, 0 for the whole video), field, index (0 unless the field is thumbnail) and value (the full new text for that field).',
    'Rules: keep every fact, number and name exactly as the script states them; keep the script\'s language; keep the beat\'s role (the hook stays the hook, the twist stays the twist); a hook card is 2 to 5 words; a beat title is at most 6 words; narration stays short plain spoken sentences of about the same length (within 20%) so the picture still fits.',
    '',
    'The fixes (from the reviewer):',
    ...fixes.map((fix) => `- beat ${fix.beat}, ${fix.field}${fix.field === 'thumbnail' ? ` ${fix.index}` : ''}: ${fix.problem} Suggested: ${fix.fix}`),
    '',
    'The script (JSON):',
    JSON.stringify(scriptForReview(script), null, 1),
  ].join('\n');
}

// Applies text patches to a copy of the brief. Anything outside the text fields,
// a beat that does not exist or an empty value is left out and reported.
export function applyPatches(script, patches) {
  const out = structuredClone(script);
  const applied = [];
  const skipped = [];
  for (const patch of patches || []) {
    const value = String(patch.value ?? '').trim();
    const beat = out.beats?.[patch.beat - 1];
    const where = `beat ${patch.beat} ${patch.field}`;
    if (!value || !TEXT_FIELDS.includes(patch.field)) {
      skipped.push(where);
    } else if ((patch.field === 'narration' || patch.field === 'title') && beat) {
      beat[patch.field] = value;
      applied.push(where);
    } else if (patch.field === 'hook' && out.comic) {
      out.comic.hook = typeof out.comic.hook === 'object' && out.comic.hook ? { ...out.comic.hook, text: value } : { text: value };
      applied.push('hook card');
    } else if (patch.field === 'premise') {
      out.premise = value;
      applied.push('premise');
    } else if (patch.field === 'publishTitle' && out.publish) {
      out.publish.title = value;
      applied.push('publish title');
    } else if (patch.field === 'thumbnail' && out.publish?.thumbnails?.[patch.index] !== undefined) {
      const thumb = out.publish.thumbnails[patch.index];
      out.publish.thumbnails[patch.index] = typeof thumb === 'object' ? { ...thumb, text: value } : value;
      applied.push(`thumbnail ${patch.index + 1}`);
    } else {
      skipped.push(where);
    }
  }
  return { script: out, applied, skipped };
}

export function responseText(message) {
  if (message.stop_reason === 'refusal') {
    const why = message.stop_details?.explanation || message.stop_details?.category || 'no reason given';
    throw new Error(`The model declined to review this script (${why}).`);
  }
  if (message.stop_reason === 'max_tokens') throw new Error('The review was cut off at the token limit.');
  return message.content.filter((block) => block.type === 'text').map((block) => block.text).join('');
}

async function ask(client, model, schema, system, prompt) {
  const message = await client.beta.messages.stream({
    model,
    max_tokens: 16000,
    betas: ['server-side-fallback-2026-07-01'],
    fallbacks: 'default',
    output_config: { effort: 'high', format: { type: 'json_schema', schema } },
    system,
    messages: [{ role: 'user', content: prompt }],
  }).finalMessage();
  return JSON.parse(responseText(message));
}

const REVIEWER = 'You are the retention editor for a channel of short history and story videos. You review scripts before they are animated and point at the exact line that loses the viewer. You are strict and concrete, and you never change facts.';
const WRITER = 'You revise short-video scripts. You change only the spots you are given and keep every fact.';

const makeClient = (client) => client || llmClient({ task: 'review-script', cache: true });

// One review. The verdict is decided here, not by the model alone: every score
// at the pass mark and no pipeline check left.
export async function reviewScript(script, { client, model = DEFAULT_MODEL, lang = 'vi', allRules = loadRetentionRules(), min = loadQualityConfig().qa.minScore } = {}) {
  client = await makeClient(client);
  const checks = pipelineChecks(script, allRules);
  const raw = await ask(client, model, reviewSchema(), REVIEWER, buildReviewPrompt(script, { allRules, checks, lang, min }));
  const scores = Object.fromEntries(AREAS.map((area) => [area, Math.max(0, Math.min(10, Math.round(Number(raw.scores?.[area]) || 0)))]));
  const fixes = (raw.fixes || []).filter((fix) => FIELDS.includes(fix.field)).slice(0, 8);
  const low = AREAS.filter((area) => scores[area] < min);
  const pass = low.length === 0 && checks.length === 0;
  return { pass, scores, low, dropOff: raw.dropOff || null, weakLink: raw.weakLink || null, fixes, checks };
}

export async function reviseScript(script, review, { client, model = DEFAULT_MODEL } = {}) {
  client = await makeClient(client);
  if (!review.fixes.some((fix) => TEXT_FIELDS.includes(fix.field))) return { script, applied: [], skipped: [] };
  const raw = await ask(client, model, patchSchema(), WRITER, buildRevisePrompt(script, review));
  return applyPatches(script, raw.patches);
}

// Review, fix the named spots, review again, until it passes or `rounds` fixes were tried.
// A fix that breaks the pipeline's own checks is thrown away.
export async function reviewLoop(script, { client, model = DEFAULT_MODEL, rounds = 2, lang = 'vi', fix = true, log = console.error, allRules = loadRetentionRules() } = {}) {
  client = await makeClient(client);
  const reviews = [];
  let current = script;
  for (let round = 0; ; round += 1) {
    const review = await reviewScript(current, { client, model, lang, allRules });
    reviews.push(review);
    log(`[review] round ${round + 1}: ${review.pass ? 'pass' : 'revise'} (${AREAS.map((a) => `${a} ${review.scores[a]}`).join(', ')})`);
    if (review.pass || !fix || round >= rounds) break;
    const before = pipelineChecks(current, allRules).length;
    const revised = await reviseScript(current, review, { client, model });
    if (!revised.applied.length) break;
    if (pipelineChecks(revised.script, allRules).length > before) {
      log('[review] the rewrite broke a pipeline check; kept the earlier version');
      break;
    }
    review.applied = revised.applied;
    current = revised.script;
  }
  return { script: current, reviews, pass: reviews[reviews.length - 1].pass };
}

const FIELD_VI = { narration: 'lời đọc', title: 'tiêu đề beat', hook: 'thẻ hook khung đầu', premise: 'premise', publishTitle: 'tiêu đề đăng', thumbnail: 'chữ thumbnail', events: 'hình (events)' };

export function reviewReport(result, { name = '' } = {}) {
  const last = result.reviews[result.reviews.length - 1];
  const lines = [`# Review kịch bản${name ? `: ${name}` : ''}`, '', `Kết quả: **${result.pass ? 'đạt' : 'chưa đạt'}** sau ${result.reviews.length} lượt review.`, ''];
  result.reviews.forEach((review, i) => {
    lines.push(`## Lượt ${i + 1}: ${review.pass ? 'đạt' : 'cần sửa'}`, '');
    lines.push(AREAS.map((area) => `${area} ${review.scores[area]}/10`).join(' · '), '');
    if (review.dropOff?.beat) lines.push(`Người xem dễ bỏ đi nhất ở beat ${review.dropOff.beat}: ${review.dropOff.why}`, '');
    if (review.weakLink?.beat) lines.push(`Chỗ nối yếu nhất trong truyện là beat ${review.weakLink.beat}: ${review.weakLink.why}`, '');
    for (const check of review.checks) lines.push(`- Kiểm tra tự động: ${check}`);
    for (const fix of review.fixes) {
      const where = fix.beat ? `Beat ${fix.beat}, ${FIELD_VI[fix.field] || fix.field}` : `${FIELD_VI[fix.field] || fix.field}${fix.field === 'thumbnail' ? ` ${fix.index + 1}` : ''}`;
      lines.push(`- **${where}:** ${fix.problem} Sửa: ${fix.fix}`);
    }
    if (review.applied?.length) lines.push('', `Đã sửa: ${review.applied.join(', ')}.`);
    lines.push('');
  });
  const manual = last.fixes.filter((fix) => fix.field === 'events');
  if (manual.length) lines.push('## Cần sửa tay (phần hình)', '', ...manual.map((fix) => `- Beat ${fix.beat}: ${fix.problem} ${fix.fix}`), '');
  return `${lines.join('\n').trim()}\n`;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2);
  const flag = (name) => {
    const i = args.indexOf(name);
    if (i === -1) return undefined;
    const [, value] = args.splice(i, 2);
    return value;
  };
  const fixOut = flag('--fix');
  const report = flag('--report');
  const rounds = Number(flag('--rounds') || 2);
  const lang = flag('--lang') || process.env.REVIEW_LANG || 'vi';
  const [briefPath] = args;
  if (!briefPath) {
    console.error('Usage: node tools/review-script.mjs <brief.json> [--fix out.json] [--rounds N] [--report out.md] [--lang vi|en]');
    process.exit(2);
  }
  const script = JSON.parse(fs.readFileSync(briefPath, 'utf8'));
  reviewLoop(script, { rounds, lang, fix: Boolean(fixOut), model: process.env.OPUSCRAFT_MODEL || DEFAULT_MODEL })
    .then((result) => {
      const text = reviewReport(result, { name: script.name });
      if (report) {
        fs.mkdirSync(path.dirname(report), { recursive: true });
        fs.writeFileSync(report, text);
      }
      if (fixOut) {
        fs.mkdirSync(path.dirname(fixOut), { recursive: true });
        fs.writeFileSync(fixOut, `${JSON.stringify(result.script, null, 1)}\n`);
      }
      console.error(text);
      process.exit(result.pass ? 0 : 1);
    })
    .catch((error) => {
      console.error(`[review] could not run the review: ${error.message}`);
      process.exit(2);
    });
}
