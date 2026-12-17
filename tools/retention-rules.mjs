// retention-rules.mjs — the house rules for keeping viewers watching
// (docs/retention-rules.md). Values live in shotcraft/retention-rules.json;
// title-to-brief puts them in its prompt, checkBriefRetention checks a brief,
// and qa-video scores a finished video against them.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const RULES_PATH = path.join(ROOT, 'shotcraft', 'retention-rules.json');
export const BEAT_ROLES = ['hook', 'reveal', 'twist', 'payoff'];
// Optional storytelling tags on a beat (docs/retention-rules.md, rules 18-21).
export const STORY_TAGS = ['proof', 'human'];

export function loadRetentionRules(file = RULES_PATH) {
  return JSON.parse(fs.readFileSync(file, 'utf8'));
}

// Four genres, each with its own rule profile on top of the shared layer:
// "history" (history and geography Shorts, the default), "story" (fiction),
// "longform" (16:9 history films of 5-25 minutes, docs/longform.md) and
// "explainer" (science and hidden mechanisms: object in hand + a widening
// question chain, docs/explainer.md).
export const GENRES = ['history', 'story', 'longform', 'explainer'];
export const genreOf = (script) => (GENRES.includes(script?.genre) ? script.genre : 'history');

const isPlain = (value) => value && typeof value === 'object' && !Array.isArray(value);
function merge(base, extra) {
  const out = { ...base };
  for (const [key, value] of Object.entries(extra || {})) {
    out[key] = isPlain(value) && isPlain(base[key]) ? merge(base[key], value) : value;
  }
  return out;
}

// The rules for one genre: the base values with that genre's overrides, and the
// shared prompt rules followed by the genre's own. Already resolved rules pass through.
export function rulesFor(genre = 'history', rules = loadRetentionRules()) {
  if (!rules.genres) return rules;
  const name = GENRES.includes(genre) ? genre : rules.genres.default || 'history';
  const profile = rules.genres[name] || {};
  const { genres, ...base } = rules;
  return {
    ...merge(base, profile.overrides),
    genre: name,
    promptRules: [...(base.promptRules || []), ...(profile.promptRules || [])],
  };
}

export const wordCount = (text = '') => String(text).trim().split(/\s+/).filter(Boolean).length;
const firstSentence = (text = '') => String(text).trim().split(/(?<=[.!?…])\s+/)[0] || '';

// Problems with a brief, as plain sentences; an empty list means it follows the rules.
export function checkBriefRetention(script, allRules = loadRetentionRules()) {
  const rules = rulesFor(genreOf(script), allRules);
  const beats = script?.beats || [];
  const issues = [];
  if (beats.length < 3) return ['A brief needs at least a hook, a reveal and a payoff beat.'];

  const roles = beats.map((beat) => beat.role);
  if (roles[0] !== 'hook') issues.push('Beat 1 must have role "hook".');
  if (roles[roles.length - 1] !== 'payoff') issues.push('The last beat must have role "payoff".');

  const hookWords = wordCount(firstSentence(beats[0].narration));
  if (hookWords === 0) issues.push('The hook beat needs narration.');
  else if (hookWords > rules.hook.maxWords) {
    issues.push(`The hook's first sentence has ${hookWords} words; keep it to ${rules.hook.maxWords} so it lands within ${rules.hook.maxSeconds} seconds.`);
  }

  const twists = roles.map((role, index) => (role === 'twist' ? index : -1)).filter((index) => index >= 0);
  const words = beats.map((beat) => wordCount(beat.narration));
  const total = words.reduce((sum, count) => sum + count, 0) || 1;
  // One part of a film cut in two ("part": 1 or 2) may hold no twist; the whole film has one.
  if (twists.length !== 1 && !(script.part && twists.length === 0)) {
    issues.push(`Exactly one beat must have role "twist" (found ${twists.length}).`);
  } else if (twists.length === 1) {
    const start = words.slice(0, twists[0]).reduce((sum, count) => sum + count, 0) / total;
    const end = start + words[twists[0]] / total;
    const [from, to] = rules.twist.at;
    if (end < from || start > to) {
      issues.push(`The twist (beat ${twists[0] + 1}) sits at ${Math.round(start * 100)}–${Math.round(end * 100)}% of the narration; move it to ${from * 100}–${to * 100}%.`);
    }
  }

  const middle = beats.length - 2;
  const [minReveals, maxReveals] = rules.beats.reveals;
  if (beats.length >= minReveals + 2 && (middle < minReveals || middle > maxReveals)) {
    issues.push(`Use ${minReveals} to ${maxReveals} beats between the hook and the payoff (found ${middle}).`);
  }

  const last = String(beats[beats.length - 1].narration || '').trim();
  if (rules.ending.question && !/[?？]\s*$/.test(last)) {
    issues.push('The last beat must end with a question to the viewer.');
  }
  if (rules.ending.loop) {
    const hookWords = keyWords(firstSentence(beats[0].narration));
    const closing = keyWords(lastSentence(last));
    if (hookWords.size && ![...closing].some((word) => hookWords.has(word))) {
      issues.push('The last sentence should loop back to the hook: repeat one of its key words (' + [...hookWords].slice(0, 4).join(', ') + ').');
    }
  }

  const maxNumbers = rules.beats.maxNumbersPerBeat;
  if (maxNumbers) {
    beats.forEach((beat, i) => {
      const found = numbersIn(beat.narration);
      if (found.length > maxNumbers) {
        issues.push(`Beat ${i + 1} packs ${found.length} numbers (${found.join(', ')}); keep one fact per beat, at most ${maxNumbers} numbers.`);
      }
    });
  }

  if (rules.numbers?.compareFrom) issues.push(...missingComparisons(script, rules.numbers.compareFrom));
  if (rules.story?.required) issues.push(...checkStory(script, rules.story));
  if (rules.explainer?.required) issues.push(...checkExplainer(script, rules.explainer));
  return issues;
}

// The "explainer" genre (docs/explainer.md): the hook names an object in hand,
// 3-5 numbered steps in order with the last one as the twist (the "final boss"),
// a question chain where every beat but the last opens a question, and a visible
// side-by-side test the viewer can guess before the answer.
export function checkExplainer(script, explainer = {}) {
  const beats = script?.beats || [];
  const issues = [];
  const info = script?.explainer || {};
  const object = String(info.object || '').trim();
  if (!object) issues.push('An explainer brief needs "explainer.object": the everyday object the hook holds up.');
  else {
    const hook = script?.comic?.hook;
    const hookText = typeof hook === 'string' ? hook : hook?.text || '';
    const said = keyWords(`${firstSentence(beats[0]?.narration)} ${hookText}`);
    const objectKeys = keyWords(object);
    if (objectKeys.size && ![...objectKeys].some((word) => said.has(word))) {
      issues.push(`The hook should hold up the object: name "${object}" in its first sentence or on the hook card.`);
    }
  }

  const [minSteps, maxSteps] = explainer.steps || [3, 5];
  const stepped = beats.map((beat, i) => ({ i, step: Number(beat.step) })).filter((s) => Number.isInteger(s.step) && s.step > 0);
  const count = stepped.length ? Math.max(...stepped.map((s) => s.step)) : 0;
  if (count < minSteps || count > maxSteps) {
    issues.push(`Number ${minSteps} to ${maxSteps} steps ("step": 1, 2, 3 on the beats; found ${count}).`);
  }
  let last = 0;
  for (const { i, step } of stepped) {
    if (step !== last && step !== last + 1) {
      issues.push(`Beat ${i + 1} jumps to step ${step} after step ${last}: count the steps up one at a time.`);
      break;
    }
    last = step;
  }
  if (Array.isArray(info.steps) && count && info.steps.length !== count) {
    issues.push(`"explainer.steps" names ${info.steps.length} steps but the beats count ${count}.`);
  }
  const twist = beats.findIndex((beat) => beat.role === 'twist');
  if (twist >= 0 && count && Number(beats[twist].step) !== count) {
    issues.push(`The twist (beat ${twist + 1}) should be the last step (${count}), the final boss that overturns the first guess.`);
  }

  beats.forEach((beat, i) => {
    const ask = String(beat.ask || '').trim();
    if (i < beats.length - 1 && !/[?？]$/.test(ask)) {
      issues.push(`Beat ${i + 1} needs an "ask": the bigger question it opens for the next beat, ending with "?".`);
    }
    if (i === beats.length - 1 && ask) issues.push('The last beat closes the question chain: leave its "ask" empty.');
  });

  const test = beats.findIndex((beat) => beat.test === true);
  if (test < 0) issues.push('Tag one beat "test": true: the viewer\'s doubt turned into two results side by side.');
  else if (twist >= 0 && test > twist) issues.push(`The test (beat ${test + 1}) should come before the twist or be the twist (beat ${twist + 1}).`);

  if (beats.some((beat) => Array.isArray(beat.events))) {
    if (beats[0] && !(beats[0].events || []).some((e) => e.do === 'prop')) {
      issues.push('Beat 1 should show the object in hand from frame 0: add a "prop" event.');
    }
    if (test >= 0 && !(beats[test].events || []).some((e) => e.do === 'versus')) {
      issues.push(`The test (beat ${test + 1}) should show both results in one frame: add a "versus" event.`);
    }
  }
  return issues;
}

// Storytelling rules of the "story" genre (from the "Ở cái làng này" analysis): one
// premise named by the hook, a small proof beat before the human-consequence beat,
// and a short closing line. History briefs are not held to them.
export function checkStory(script, story) {
  const beats = script?.beats || [];
  const issues = [];
  const premise = String(script.premise || '').trim();
  if (!premise) return ['A story brief needs a "premise": the one rule of its world, stated as plain fact.'];
  const premiseWords = wordCount(premise);
  if (premiseWords > story.premiseMaxWords) {
    issues.push(`The premise has ${premiseWords} words; state the one rule in at most ${story.premiseMaxWords}.`);
  }
  const premiseKeys = keyWords(premise);
  const hookKeys = keyWords(`${script.title || ''} ${firstSentence(beats[0]?.narration)}`);
  if (premiseKeys.size && ![...premiseKeys].some((word) => hookKeys.has(word))) {
    issues.push('The title or the hook should state the premise: share one of its key words (' + [...premiseKeys].slice(0, 4).join(', ') + ').');
  }
  const proof = beats.findIndex((beat) => beat.story === 'proof');
  const human = beats.findIndex((beat) => beat.story === 'human');
  if (proof < 0) issues.push('Tag one early beat "story": "proof", a small concrete example that proves the premise.');
  if (human < 0) issues.push('Tag one beat "story": "human", where a person has to live with the consequence.');
  if (proof >= 0 && human >= 0 && human <= proof) {
    issues.push(`The proof beat (${proof + 1}) must come before the human beat (${human + 1}): small example first, bigger consequence after.`);
  }
  const twist = beats.findIndex((beat) => beat.role === 'twist');
  if (proof >= 0 && twist >= 0 && proof > twist) {
    issues.push(`The proof beat (${proof + 1}) should come before the twist (beat ${twist + 1}).`);
  }
  const closing = wordCount(lastSentence(beats[beats.length - 1]?.narration));
  if (closing > story.closingMaxWords) {
    issues.push(`The closing line has ${closing} words; end on one short line of at most ${story.closingMaxWords}.`);
  }
  return issues;
}

const STOP = new Set(['this', 'that', 'with', 'from', 'they', 'them', 'their', 'there', 'were', 'what', 'when',
  'which', 'have', 'into', 'only', 'just', 'than', 'then', 'still', 'does', 'did', 'your', 'about', 'more', 'most', 'every', 'how', 'why', 'who', 'the', 'and']);
const lastSentence = (text = '') => String(text).trim().split(/(?<=[.!?…])\s+/).filter(Boolean).pop() || '';

// Content words of a sentence, lightly stemmed, for the loop check.
export function keyWords(text = '') {
  const words = String(text).toLowerCase().normalize('NFC').match(/[\p{L}\p{N}]+/gu) || [];
  return new Set(words.filter((w) => w.length >= 4 && !STOP.has(w)).map((w) => w.replace(/(ing|ed|es|s|e)$/u, '')));
}

// Numbers written in digits (counts, years, distances), "86,000" counted once.
export function numbersIn(text = '') {
  return String(text).match(/(?<![\p{L}\d])\d(?:[\d,.]*\d)?(?![\p{L}\d])/gu)?.map((n) => n.replace(/[.,]$/, '')) || [];
}

const valueOf = (text = '') => Number(String(text).replace(/[^\d.]/g, '')) || 0;
const COMPARE_WORDS = /\b(as (big|large|long|many|much|wide|far) as|the size of|times (more|bigger|larger|longer)|bigger than|larger than|longer than|more than (a|an|the) |football (pitch|field)|stadium|city block)/i;

// Every big number (from compareFrom up) needs one everyday scale comparison:
// the "compare" field of a comic number event, or comparison words in the narration.
export function missingComparisons(script, from = 1000) {
  const issues = [];
  const seen = new Set();
  for (const [i, beat] of (script?.beats || []).entries()) {
    for (const event of beat.events || []) {
      if (event.do !== 'number' || valueOf(event.text) < from || seen.has(event.text)) continue;
      seen.add(event.text);
      if (!event.compare && !COMPARE_WORDS.test(beat.narration || '')) {
        issues.push(`Beat ${i + 1}: the number ${event.text} needs an everyday scale comparison ("compare": "about a full Wembley Stadium").`);
      }
    }
  }
  if (!seen.size) {
    const all = (script?.beats || []).map((beat) => beat.narration || '').join(' ');
    const big = numbersIn(all).filter((n) => n.includes(',') && valueOf(n) >= from);
    if (big.length && !COMPARE_WORDS.test(all) && !(script?.beats || []).some((beat) => beat.compare)) {
      issues.push(`The narration has big numbers (${big.join(', ')}) but no everyday scale comparison; add one (a stadium, football pitches, a city-to-city distance).`);
    }
  }
  return issues;
}

// Lines for the title-to-brief prompt.
export function promptRules(rules = loadRetentionRules(), genre = 'history') {
  return rulesFor(genre, rules).promptRules.map((rule) => `- ${rule}`);
}

// The picture layer (docs/retention-rules.md, "Tầng hình ảnh"): fixed side
// colours, a game-board map, one new visual state per beat, one focal point.
// Checks a comic brief (one with "comic" sides and beat events). Returns problems.
export function checkVisual(script, allRules = loadRetentionRules()) {
  const visual = rulesFor(genreOf(script), allRules).visual || {};
  const sides = Object.keys(script?.comic?.sides || {});
  const beats = script?.beats || [];
  if (!sides.length || !beats.some((beat) => Array.isArray(beat.events))) return [];
  const problems = [];
  const cast = script?.comic?.cast || {};
  const castSides = [...new Set(Object.values(cast).map((member) => member.side).filter((side) => side !== undefined && !sides.includes(side)))];
  if (castSides.length) problems.push(`comic.cast uses side ${castSides.join(', ')}, which comic.sides doesn't declare.`);
  const palette = ['A', 'B', 'C', 'D'];
  const extra = sides.filter((side) => !palette.includes(side));
  if (extra.length) problems.push(`Sides ${extra.join(', ')} have no colour of their own: name sides A to D so each keeps one fixed colour.`);
  if (sides.length > (visual.maxSides ?? 4)) problems.push(`${sides.length} sides: keep at most ${visual.maxSides ?? 4}, one fixed colour each plus the neutral.`);
  const bigCards = visual.bigCards || ['number', 'title', 'stamp'];
  const mapChanges = visual.mapChanges || ['patch', 'arrow', 'band', 'route', 'tear', 'blot'];
  beats.forEach((beat, index) => {
    const label = `Beat ${index + 1}`;
    const events = beat.events || [];
    if (!events.length) problems.push(`${label} has no event: every beat needs one new visual state.`);
    const stray = [...new Set(events.filter((e) => e.side !== undefined && !sides.includes(e.side)).map((e) => e.side))];
    if (stray.length) problems.push(`${label} uses side ${stray.join(', ')}, which comic.sides doesn't declare: its colour would change.`);
    const strangers = [...new Set(events.filter((e) => e.who !== undefined && !cast[e.who]).map((e) => e.who))];
    if (strangers.length) problems.push(`${label} uses ${strangers.join(', ')}, who is not in comic.cast.`);
    const painted = events.filter((e) => e.colour !== undefined && e.do !== 'blot').map((e) => e.do);
    if (painted.length) problems.push(`${label} gives a ${painted.join(', ')} its own colour: a side's arrows, land and units keep the side colour.`);
    const numbers = events.filter((e) => e.do === 'number').length;
    if (numbers > (visual.maxNumberCardsPerBeat ?? 2)) problems.push(`${label} has ${numbers} number cards: big numbers only at the turning point, at most ${visual.maxNumberCardsPerBeat ?? 2}.`);
    const landings = events.filter((e) => bigCards.includes(e.do)).map((e) => Number(e.at ?? 0)).sort((a, b) => a - b);
    const gap = visual.focalGapSeconds ?? 0.5;
    if (landings.some((t, i) => i > 0 && t - landings[i - 1] < gap)) {
      problems.push(`${label} lands two big cards within ${gap}s: one main focal point at a time.`);
    }
    if (beat.role === 'twist' && !events.some((e) => mapChanges.includes(e.do))) {
      problems.push(`${label} is the twist but the map doesn't change: recolour land, grow an arrow or close a band.`);
    }
  });
  return problems;
}

// Frame 0 of a Short (docs/retention-rules.md, Khung mở đầu), from the brief: a comic
// Short opens inside its first panel (no page move) and its hook card is 2-5 words.
export function checkOpening(script, allRules = loadRetentionRules()) {
  const opening = allRules.opening || {};
  const comic = script?.comic;
  const beats = script?.beats || [];
  if (!comic || !beats.length || script?.format === 'long' || genreOf(script) === 'longform') return [];
  const problems = [];
  const enter = beats[0]?.camera?.enter;
  if (['page', 'slide', 'drop', 'whip'].includes(enter)) {
    problems.push(`Beat 1 enters with "${enter}": a Short opens inside its first panel, so frame 0 shows the map, not an empty page (use "punch", the default, or "cut").`);
  }
  if (comic.hook === false) problems.push('comic.hook is off: a Short needs a big hook card on frame 0.');
  const text = typeof comic.hook === 'string' ? comic.hook : comic.hook?.text;
  const most = opening.hookMaxWords ?? 5;
  if (text && wordCount(text) > most) problems.push(`The hook card "${text}" has ${wordCount(text)} words: keep it to ${most} so it reads in one glance.`);
  return problems;
}

// Frame 0 and the first second, measured on the video (any renderer): bright
// enough, no fade-in, moving at once and still moving through the first second.
export function checkOpeningFrames(m, allRules = loadRetentionRules()) {
  const opening = allRules.opening || {};
  const o = m?.opening;
  if (!o) return [];
  if (opening.verticalOnly !== false && !(m.height > m.width)) return [];
  const problems = [];
  const minLuma = opening.frameZeroMinLuma ?? 100;
  if (o.luma0 < minLuma) problems.push(`frame 0 is dark (luma ${o.luma0.toFixed(0)}, keep ${minLuma} or more): open on a bright, coloured picture`);
  const ratio = opening.minFadeRatio ?? 0.8;
  if (o.luma1 > 0 && o.luma0 < o.luma1 * ratio) problems.push(`the film fades in (frame 0 luma ${o.luma0.toFixed(0)}, ${o.luma1.toFixed(0)} at 1s): start at full picture`);
  const start = opening.minMotionStart ?? 6;
  if (o.motionStart < start) problems.push(`frame 0 barely moves in the first ${opening.motionStartSeconds ?? 0.25}s (${o.motionStart.toFixed(1)}, keep ${start} or more): move from the first frame`);
  const second = opening.minMotionFirstSecond ?? 12;
  if (o.motionSecond < second) problems.push(`little changes in the first second (${o.motionSecond.toFixed(1)}, keep ${second} or more)`);
  return problems;
}

// Feed-size legibility from the renderer's layout report: card text and the
// smallest puppet, shrunk to the size a frame has in a feed or channel grid.
export function checkFeedLegibility(layout, allRules = loadRetentionRules()) {
  const visual = allRules.visual || {};
  const scale = visual.feedScale ?? 1 / 3;
  const problems = [];
  if (layout?.smallestTextPx != null && layout.smallestTextPx * scale < (visual.minFeedTextPx ?? 10)) {
    problems.push(`card text shrinks to ${(layout.smallestTextPx * scale).toFixed(0)}px at feed size (keep ${visual.minFeedTextPx ?? 10}px or more)`);
  }
  if (layout?.smallestPuppetPx != null && layout.smallestPuppetPx * scale < (visual.minFeedPuppetPx ?? 60)) {
    problems.push(`the smallest puppet shrinks to ${(layout.smallestPuppetPx * scale).toFixed(0)}px tall at feed size (keep ${visual.minFeedPuppetPx ?? 60}px or more, so you still tell who is who)`);
  }
  return problems;
}

// Long-form scene types (docs/longform.md, scenes in shotcraft/retention-rules.json):
// every beat names its type T1-T8 and its act, the film uses the required types, and
// the real-media epilogue only shows files the user supplied with a licence.
export function checkScenes(script, allRules = loadRetentionRules()) {
  const scenes = allRules.scenes;
  const beats = script?.beats || [];
  if (!scenes || genreOf(script) !== 'longform' || !beats.length) return [];
  const problems = [];
  const types = Object.keys(scenes.types || {});
  beats.forEach((beat, index) => {
    if (!types.includes(beat.scene)) problems.push(`Beat ${index + 1} needs "scene": one of ${types.join(', ')}.`);
    if (!Number.isInteger(beat.act)) problems.push(`Beat ${index + 1} needs "act": the act number it belongs to.`);
    if (beat.scene === scenes.realMedia) {
      for (const item of beat.media || []) {
        if (!item.file || !item.licence) problems.push(`Beat ${index + 1}: real media "${item.file || item.what || '?'}" needs the file and its licence; leave it out or draw it.`);
      }
    }
  });
  const used = new Set(beats.map((beat) => beat.scene));
  // The required scene types are for the whole film; one part of a split film is checked with it.
  const missing = script.part ? [] : (scenes.required || []).filter((type) => !used.has(type));
  if (missing.length) problems.push(`A long-form film uses ${missing.join(', ')} at least once (${missing.map((type) => scenes.types[type]).join('; ')}).`);
  if (script?.format !== 'long') problems.push('A long-form brief needs "format": "long" (16:9, 1920x1080).');
  return problems;
}
