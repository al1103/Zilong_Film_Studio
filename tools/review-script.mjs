#!/usr/bin/env node
// review-script.mjs — the retention reviewer: a second model reads a finished
// brief the way a viewer scrolling the feed would, scores it against the house
// retention rules (docs/retention-rules.md), points at the exact beat and field
// that loses the viewer, and (with --fix) has the writer rewrite only those
// spots. The loop runs until the review passes or the rounds run out.
// Before it, a cold read: another call that gets only what is said and shown in the first
// twelve seconds, no title and no plan, and says whether it would have stayed.
//
//   node tools/review-script.mjs brief.json                    review only, prints the feedback
//   node tools/review-script.mjs brief.json --fix out.json     review, fix the named spots, review again
//        [--rounds N] [--report out.review.md] [--lang vi|en]
//   node tools/review-script.mjs --duel a.json b.json          which of two versions a stranger would finish (words only)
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
import { checkBriefRetention, checkOpening, checkVisual, coherenceProblems, genreOf, loadRetentionRules, promptRules } from './retention-rules.mjs';
import { beatSeconds, timeline } from './story-timeline.mjs';
import { learned } from './youtube-stats.mjs';

export const DEFAULT_MODEL = CLAUDE_MODEL;
export const AREAS = ['idea', 'hook', 'opening', 'escalation', 'twist', 'ending', 'clarity', 'coherence'];
export const TEXT_FIELDS = ['narration', 'title', 'hook', 'premise', 'publishTitle', 'thumbnail'];
const FIELDS = [...TEXT_FIELDS, 'events'];

const AREA_TEXT = {
  idea: 'a stranger in the feed cares about this person and this question, and this take is not the same video other channels already made; a copy of a viral script scores 0',
  hook: 'the first line opens one question the viewer needs answered, in at most 10 words, and keeps the answer back. A first line that tells the result, the record or the twist scores 4 or less, however striking the fact is',
  opening: 'second 0 to 12: by second 5 a person is on screen, we know what they are trying to do and that it is about to go wrong; from 5 to 12 it gets worse for them. A sentence that only gives the date, the place or a definition there, or a picture that is only a map, scores 4 or less',
  escalation: 'after every beat the viewer waits for something specific, and it is worse than what they waited for before; no beat could be skipped without loss',
  twist: 'one real reversal that overturns what the viewer was led to believe, not hinted at earlier',
  ending: 'every person or thing planted earlier is paid off (one who just disappears scores 6 or less); the question is answered and the last sentence itself is a new, concrete, true detail, best when something seen earlier turns out to have decided it; an ending that repeats the first line, comments or sums up scores 5 or less',
  clarity: 'short plain spoken sentences a viewer gets on one hearing; numbers made tangible; no jargon. Beats that all start with "So" or "But", a date, place and full name packed into one line, or sentences that only comment or cite a source score 5 or less',
  coherence: 'one story told in order: the same person or thing wants the same thing from start to end, every beat happens because of (so) or against (but) the one before, nobody and nothing important appears from nowhere, and the question the hook opens gets a real answer at the end; read the beats aloud joined with "so" or "but", and if only "and then" fits anywhere, score under 8',
};

// What low scores mean the story itself is wrong: new lines on the same plan will not help (title-to-brief starts over).
export const STORY_AREAS = ['idea', 'hook', 'opening', 'escalation', 'ending', 'coherence'];

// A script this reviewer's own rules once passed with 9s, and how it did with real viewers.
const CALIBRATION = [
  'Calibrate on a real case. This opening was once scored hook 9, opening 9: "The shortest war in history lasted thirty eight minutes. One side had five hundred killed or wounded. The other, one wounded sailor." then "August 1896. Zanzibar, an island off East Africa, under British protection." over a map. When it was published, most viewers left, and fastest from second 4 to 12: the ending was told at once, then came background, and nobody to follow. That is a hook of 3 and an opening of 3.',
  'Do not reward a line for being clever, a fact for being surprising or a rule for being followed. The only question is whether someone who does not care yet keeps watching. An average script is a 5; 8 means you would bet on it.',
];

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
    required: ['waits', 'guessed', 'scores', 'dropOff', 'weakLink', 'fixes', 'verdict'],
    properties: {
      waits: {
        type: 'array',
        items: {
          type: 'object',
          additionalProperties: false,
          required: ['beat', 'waitingFor', 'stays'],
          properties: { beat: { type: 'integer' }, waitingFor: { type: 'string' }, stays: { type: 'boolean' } },
        },
      },
      guessed: { type: 'boolean' },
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

// Where a comic beat happens, in words: a reader of event names cannot tell a map from a room.
function stageOf(script, beat) {
  const panels = script.comic?.panels;
  if (!panels?.length) return '';
  let p = panels.find((x) => x.id === beat.camera?.panel) || panels[0];
  if (p.copyOf) p = { ...panels.find((x) => x.id === p.copyOf), ...p };
  if (p.kind !== 'scene') return `a ${p.kind === 'page' ? 'comic page' : 'map'}`;
  return `a drawn scene (${[p.place || p.id, ...new Set((p.props || []).map((x) => x.kind))].join(', ')})`;
}

// The brief as the reviewer sees it: numbered beats, what is said and what is shown.
export function scriptForReview(script) {
  let at = 0;
  const beats = (script.beats || []).map((beat, i) => {
    const seconds = beatSeconds(beat);
    const line = {
      beat: i + 1,
      startsAt: Math.round(at * 10) / 10,
      role: beat.role,
      ...(beat.story ? { story: beat.story } : {}),
      ...(beat.scene ? { scene: beat.scene } : {}),
      ...(beat.link ? { follows: `${beat.link.how}: ${beat.link.why}` } : {}),
      title: beat.title,
      narration: beat.narration,
      ...(stageOf(script, beat) ? { on: stageOf(script, beat) } : {}),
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

// ------------------------------------------------------------- the cold read
// What a stranger has heard and seen by a given second: no title, no plan, nothing that explains.
export function openingWindows(script, edges = [0, 5, 12]) {
  const beats = script.habit?.shots ? script.habit.shots.map((x) => x.see || x.scene || '') : scriptForReview(script).beats.map((b) => [b.on, ...b.shows].filter(Boolean).join(' | '));
  const rows = timeline(script).map((r) => ({ at: r.at, says: `${r.onScreen ? '[on screen] ' : ''}${r.says}`, shows: r.first ? beats[r.beat] || '' : '' }));
  const card = textOf(script.comic?.hook) || script.hookCard;
  return edges.slice(1).map((to, k) => {
    const seen = rows.filter((r) => r.at >= edges[k] && r.at < to).map((r) => `- ${r.at.toFixed(1)}s "${r.says}"${r.shows ? ` (picture: ${r.shows})` : ''}`);
    if (!k && card) seen.unshift(`- 0.0s [big text on screen] "${card}"`);
    return seen.join('\n');
  });
}

export function coldSchema() {
  const text = { type: 'string' };
  return {
    type: 'object',
    additionalProperties: false,
    required: ['who', 'trouble', 'stay5', 'why5', 'stay12', 'why12', 'ending'],
    properties: { who: text, trouble: text, stay5: { type: 'boolean' }, why5: text, stay12: { type: 'boolean' }, why12: text, ending: text },
  };
}

export function buildColdPrompt(script, { lang = 'vi' } = {}) {
  const [five, twelve] = openingWindows(script);
  return [
    'You are scrolling a phone feed. You have swiped away forty videos and the next one is one thumb movement away. You know nothing about this one: no title, no description.',
    '',
    'Seconds 0 to 5:',
    five || '- (nothing is said or shown)',
    '',
    'Answer from these seconds alone: who (the person you are following, "nobody" if there is none), trouble (what is about to go wrong for them, "nothing" if you cannot tell), stay5 (do you keep watching?) and why5 (one short reason).',
    '',
    'Seconds 5 to 12:',
    twelve || '- (nothing is said or shown)',
    '',
    'Now stay12 (still watching?), why12 (one short reason) and ending (how you think it ends, in one sentence).',
    '',
    'Most videos get swiped, so say true only when you need to know what happens next. Knowing already how it ends, being told where and when, or having nobody to follow are reasons to swipe.',
    `Write the reasons in ${lang === 'en' ? 'English' : 'Vietnamese'}.`,
  ].join('\n');
}

export function buildReviewPrompt(script, { allRules = loadRetentionRules(), checks = pipelineChecks(script, allRules), lang = 'vi', min = 8, cold = null, real = learned({ genre: genreOf(script) }) } = {}) {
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
    ...(cold ? [
      'A stranger has already read the first twelve seconds with no title and no plan. Take this as evidence, not as an opinion to argue with:',
      `- Followed: ${cold.who}. Trouble: ${cold.trouble}.`,
      `- At 5 s ${cold.stay5 ? 'stayed' : 'SWIPED'}: ${cold.why5}`,
      `- At 12 s ${cold.stay12 ? 'stayed' : 'SWIPED'}: ${cold.why12}`,
      `- Guessed ending: ${cold.ending}`,
      '',
    ] : []),
    'waits: go through the beats in order. For each, waitingFor is the one specific thing the viewer still wants to know when the beat ends ("nothing" if there is none), and stays is false when you would swipe during it.',
    `guessed: true when ${cold ? 'the stranger\'s guess above is' : 'the ending you would guess from the first twelve seconds is'} already the real ending or the twist.`,
    '',
    ...CALIBRATION,
    ...real,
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
    'Rules: keep every fact, number and name exactly as the script states them; keep the script\'s language; keep the beat\'s role (the hook stays the hook, the twist stays the twist); a hook card is 2 to 5 words; a beat title is at most 6 words; narration stays short plain spoken sentences, the same length or shorter (never more than 10% longer) so the picture still fits; do not end the video on the words it opened with.',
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

const STRANGER = 'You are an ordinary viewer scrolling short videos on a phone. You are honest and impatient, and you do not help the video.';
const REVIEWER = 'You are the retention editor for a channel of short history and story videos. You review scripts before they are animated and point at the exact line that loses the viewer. You are strict and concrete, you judge as a viewer and not as a writer, and you never change facts.';
const WRITER = 'You revise short-video scripts. You change only the spots you are given and keep every fact.';

const makeClient = (client) => client || llmClient({ task: 'review-script', cache: true });

// The first twelve seconds, read by someone who knows nothing. A call of its own: a model that has seen the plan
// cannot un-know it, and then every opening looks clear.
export async function coldRead(script, { client, model = DEFAULT_MODEL, lang = 'vi' } = {}) {
  const raw = await ask(await makeClient(client), model, coldSchema(), STRANGER, buildColdPrompt(script, { lang }));
  return typeof raw?.stay5 === 'boolean' ? raw : null;
}

// Two finished scripts of the same true story, words only: no title, plan or scores, nothing that says which one the
// writer preferred. Which story is told decides more than how its lines are polished: in our blind tests three
// independent readers chose the same script in 19 of 25 pairs (docs/references/hoc-kenh-lon.md).
export function buildDuelPrompt(a, b) {
  const words = (script) => (script.beats || []).map((beat) => String(beat.narration || '').trim()).join('\n\n');
  return [
    'Two narration scripts for the same one-minute vertical video. Imagine each read aloud once by one person, on a phone, to someone who has already swiped forty videos away.',
    '',
    `### Script A\n${words(a)}`,
    '',
    `### Script B\n${words(b)}`,
    '',
    'better: "A" or "B", the one that person is more likely to watch to the very end. Judge the story they wait for (who, what is about to go wrong, what is kept back, how the ending lands), not the vocabulary or the length, and never the order you read them in.',
    'why: the one reason, in a short sentence that quotes a few words.',
    'loser: the moment in the other script where they would leave, quoted.',
  ].join('\n');
}

export function duelSchema() {
  const text = { type: 'string' };
  return { type: 'object', additionalProperties: false, required: ['better', 'why', 'loser'], properties: { better: { type: 'string', enum: ['A', 'B'] }, why: text, loser: text } };
}

// 0 = the first script, 1 = the second, null = no clear winner. Asked twice with the order swapped, so that reading
// one of them first decides nothing.
export async function duel(first, second, { client, model = DEFAULT_MODEL } = {}) {
  client = await makeClient(client);
  const one = await ask(client, model, duelSchema(), STRANGER, buildDuelPrompt(first, second));
  const two = await ask(client, model, duelSchema(), STRANGER, buildDuelPrompt(second, first));
  const picks = [one.better === 'B' ? 1 : 0, two.better === 'B' ? 0 : 1];
  return { winner: picks[0] === picks[1] ? picks[0] : null, why: one.why, loser: one.loser };
}

// One review. The verdict is decided here, not by the model alone: every score
// at the pass mark, no pipeline check left, and the stranger still watching at 5 and 12 seconds.
export async function reviewScript(script, { client, model = DEFAULT_MODEL, lang = 'vi', allRules = loadRetentionRules(), min = loadQualityConfig().qa.minScore, cold: useCold = true } = {}) {
  client = await makeClient(client);
  const checks = pipelineChecks(script, allRules);
  const cold = useCold ? await coldRead(script, { client, model, lang }) : null;
  const raw = await ask(client, model, reviewSchema(), REVIEWER, buildReviewPrompt(script, { allRules, checks, lang, min, cold }));
  const scores = Object.fromEntries(AREAS.map((area) => [area, Math.max(0, Math.min(10, Math.round(Number(raw.scores?.[area]) || 0)))]));
  const fixes = (raw.fixes || []).filter((fix) => FIELDS.includes(fix.field)).slice(0, 8);
  const low = AREAS.filter((area) => scores[area] < min);
  const leaves = (raw.waits || []).filter((w) => w.stays === false);
  const swiped = Boolean(cold && !(cold.stay5 && cold.stay12));
  const guessed = raw.guessed === true;
  const pass = low.length === 0 && checks.length === 0 && !swiped && !guessed;
  return { pass, scores, low, cold, swiped, guessed, leaves, dropOff: raw.dropOff || null, weakLink: raw.weakLink || null, fixes, checks };
}

// True when the plan is the problem, not the wording.
export const needsNewStory = (review) => !review.pass && (review.swiped || review.guessed || review.low.some((area) => STORY_AREAS.includes(area)));

export async function reviseScript(script, review, { client, model = DEFAULT_MODEL } = {}) {
  client = await makeClient(client);
  if (!review.fixes.some((fix) => TEXT_FIELDS.includes(fix.field))) return { script, applied: [], skipped: [] };
  const raw = await ask(client, model, patchSchema(), WRITER, buildRevisePrompt(script, review));
  return applyPatches(script, raw.patches);
}

// Review, fix the named spots, review again, until it passes or `rounds` fixes were tried.
// A fix that breaks the pipeline's own checks is thrown away.
export async function reviewLoop(script, { client, model = DEFAULT_MODEL, rounds = 2, lang = 'vi', fix = true, cold = true, log = console.error, allRules = loadRetentionRules() } = {}) {
  client = await makeClient(client);
  const reviews = [];
  let current = script;
  for (let round = 0; ; round += 1) {
    const review = await reviewScript(current, { client, model, lang, allRules, cold });
    reviews.push(review);
    log(`[review] round ${round + 1}: ${review.pass ? 'pass' : 'revise'} (${AREAS.map((a) => `${a} ${review.scores[a]}`).join(', ')}${review.swiped ? '; the cold read swiped away' : ''}${review.guessed ? '; the ending can be guessed' : ''})`);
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
    if (review.cold) {
      const c = review.cold;
      lines.push(`Người lạ chỉ xem 12 giây đầu: theo dõi ${c.who}; rắc rối: ${c.trouble}.`, `- Giây 5: ${c.stay5 ? 'ở lại' : 'LƯỚT ĐI'}. ${c.why5}`, `- Giây 12: ${c.stay12 ? 'ở lại' : 'LƯỚT ĐI'}. ${c.why12}`, `- Đoán kết: ${c.ending}${review.guessed ? ' (đoán trúng: hook lộ quá nhiều)' : ''}`, '');
    }
    if (review.leaves?.length) lines.push(`Chỗ muốn lướt: ${review.leaves.map((w) => `beat ${w.beat} (đang chờ: ${w.waitingFor})`).join('; ')}.`, '');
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
  if (args[0] === '--duel') {
    const [a, b] = args.slice(1, 3).map((file) => JSON.parse(fs.readFileSync(file, 'utf8')));
    await duel(a, b, { model: process.env.OPUSCRAFT_MODEL || DEFAULT_MODEL }).then(({ winner, why, loser }) => {
      console.log(winner === null ? `ngang nhau (đổi thứ tự thì đổi ý): ${args[1]}, ${args[2]}` : `${args[1 + winner]}\n  vì: ${why}\n  bản kia mất người ở: ${loser}`);
      process.exit(0);
    }).catch((error) => { console.error(`[review] could not run the choice: ${error.message}`); process.exit(2); });
  }
  const fixOut = flag('--fix');
  const report = flag('--report');
  const rounds = Number(flag('--rounds') || 2);
  const lang = flag('--lang') || process.env.REVIEW_LANG || 'vi';
  const [briefPath] = args;
  if (!briefPath) {
    console.error('Usage: node tools/review-script.mjs --duel a.json b.json | <brief.json> [--fix out.json] [--rounds N] [--report out.md] [--lang vi|en]');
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
