// retention-rules.mjs — the house rules for keeping viewers watching
// (docs/retention-rules.md). Values live in shotcraft/retention-rules.json;
// title-to-brief puts them in its prompt, checkBriefRetention checks a brief,
// and qa-video scores a finished video against them.
import { bpmOf, formatRules } from './habit-format.mjs';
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
// question chain, docs/explainer.md) and "challenge" (a small daily action kept
// for N days, counted on screen day by day, docs/challenge.md) and "habit" (the same
// promise as a 20-second Short with words instead of a voice, docs/habit.md).
export const GENRES = ['history', 'story', 'longform', 'explainer', 'challenge', 'habit'];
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
  if (rules.habit?.required) return checkHabit(script, rules.habit);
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
      issues.push(`The twist (beat ${twists[0] + 1}) sits at ${Math.round(start * 100)}–${Math.round(end * 100)}% of the narration; move it to ${Math.round(from * 100)}–${Math.round(to * 100)}%.`);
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
  if (rules.challenge?.required) issues.push(...checkChallenge(script, rules.challenge));
  return issues;
}

// The "challenge" genre (docs/challenge.md, from the 100-day Shorts analysis): the
// hook promises a small daily action and a number of days, the beats count the days
// up ("day" on each beat) through 2-4 milestones to the last day, one beat shows the
// running total, and the count stays on the last day (owner 23/12: no loop ending).
export function checkChallenge(script, challenge = {}) {
  const beats = script?.beats || [];
  const issues = [];
  const info = script?.challenge || {};
  const daily = String(info.daily || '').trim();
  const days = Number(info.days);
  if (!daily) issues.push('A challenge brief needs "challenge.daily": the small action done every day ("10,000 steps").');
  if (!Number.isInteger(days) || days < 2) issues.push('A challenge brief needs "challenge.days": how many days it runs (30, 100).');
  if (daily && Number.isInteger(days)) {
    const hook = script?.comic?.hook;
    const hookText = typeof hook === 'string' ? hook : hook?.text || '';
    const opening = `${firstSentence(beats[0]?.narration)} ${String(beats[0]?.narration || '').split(/(?<=[.!?])\s+/)[1] || ''} ${hookText}`;
    const said = keyWords(opening);
    const dailyKeys = keyWords(daily);
    if (dailyKeys.size && ![...dailyKeys].some((word) => said.has(word))) {
      issues.push(`The hook should promise the daily action: say "${daily}" in its first two sentences or on the hook card.`);
    }
    const digits = (text) => String(text).replace(/[,.]/g, '');
    if (!digits(opening).includes(String(days)) && !new RegExp(`\\b${spelled(days)}\\b`, 'i').test(opening)) {
      issues.push(`The hook should name the length of the challenge: "for ${days} days" in its first two sentences or on the hook card.`);
    }
  }
  const dayed = beats.map((beat, i) => ({ i, day: Number(beat.day) })).filter((b) => Number.isInteger(b.day) && b.day > 0);
  if (!dayed.length) issues.push('Give the beats a "day" (1 on the hook, then the day each beat reaches) so the counter on screen runs.');
  let last = 0;
  for (const { i, day } of dayed) {
    if (day < last) {
      issues.push(`Beat ${i + 1} goes back to day ${day} after day ${last}: the counter only moves forward and stays on the last day.`);
      break;
    }
    last = day;
  }
  const milestones = beats.map((beat, i) => ({ i, day: Number(beat.milestone) })).filter((m) => Number.isInteger(m.day) && m.day > 0);
  const [minM, maxM] = challenge.milestones || [2, 4];
  if (milestones.length < minM || milestones.length > maxM) {
    issues.push(`Mark ${minM} to ${maxM} milestone days ("milestone": 30 on the beat that reaches day 30; found ${milestones.length}).`);
  }
  milestones.forEach(({ i, day }, k) => {
    if (k && day <= milestones[k - 1].day) issues.push(`Milestone ${day} (beat ${i + 1}) must come after milestone ${milestones[k - 1].day}.`);
    if (Number.isInteger(days) && day > days) issues.push(`Milestone ${day} (beat ${i + 1}) is past the last day (${days}).`);
  });
  if (Number.isInteger(days) && milestones.length && milestones[milestones.length - 1].day !== days) {
    issues.push(`The last milestone should be the last day (${days}): the payoff of the count.`);
  }
  if (!beats.some((beat) => String(beat.total || '').trim())) {
    issues.push('One beat should show the running total ("total": "1,000,000 steps"): the daily amount added up over every day.');
  }
  if (beats.some((beat) => Array.isArray(beat.events))) {
    milestones.forEach(({ i, day }) => {
      if (!(beats[i].events || []).some((e) => e.do === 'calendar')) {
        issues.push(`Milestone ${day} (beat ${i + 1}) should cross off the days: add a "calendar" event.`);
      }
    });
  }
  return issues;
}

const SPELLED = { 7: 'seven', 10: 'ten', 14: 'fourteen', 21: 'twenty-one', 30: 'thirty', 60: 'sixty', 90: 'ninety', 100: 'a hundred', 365: 'a year' };
const spelled = (n) => SPELLED[n] || String(n);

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
    // A moving set (kinetic.shots) that cuts to a scene the beat before didn't end on is a new visual state too.
    const lastScene = (b) => (b?.kinetic?.shots || []).at(-1)?.scene;
    const newScene = (beat.kinetic?.shots || []).length > 0 && beat.kinetic.shots[0].scene !== lastScene(beats[index - 1]);
    if (beat.role === 'twist' && !newScene && !events.some((e) => mapChanges.includes(e.do))) {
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

// History stage (QA area "visual", docs/retention-rules.md "Sân khấu lịch sử"): the owner
// found that maps and arrows alone don't hold viewers (Dec 18). A history Short keeps the
// map to a short anchor: at most maxMapShare of its words are spoken over a map panel, at
// least minSceneBeats beats play on a drawn scene panel, at least minCloseUps close-ups
// (a "prop" object, a "counter", or a puppet with "close": true), and something new lands
// at least every maxCutSeconds.
export function checkStage(script, allRules = loadRetentionRules()) {
  const stage = allRules.stage;
  const comic = script?.comic;
  const beats = script?.beats || [];
  if (!stage || !comic?.panels || !beats.length || comic.look === 'kinetic' || comic.look === '3d') return [];
  if (!(stage.genres || ['history']).includes(genreOf(script)) || script.format === 'long') return [];
  const kinds = {};
  for (const panel of comic.panels) kinds[panel.id] = panel;
  const kindOf = (id) => {
    const panel = kinds[id];
    if (!panel) return 'atlas';
    return panel.copyOf ? (kinds[panel.copyOf]?.kind || 'atlas') : (panel.kind || 'atlas');
  };
  const problems = [];
  let panel = comic.panels[0]?.id;
  let mapWords = 0;
  let allWords = 0;
  let sceneBeats = 0;
  let closeUps = 0;
  const wpm = stage.wordsPerMinute || 185;
  const most = stage.maxCutSeconds ?? 4;
  const gaps = [];
  beats.forEach((beat, index) => {
    panel = beat.camera?.panel || panel;
    const words = Math.max(1, wordCount(beat.say || beat.narration || ''));
    allWords += words;
    if (kindOf(panel) === 'scene') sceneBeats += 1;
    else mapWords += words;
    const events = beat.events || [];
    closeUps += events.filter((e) => (stage.closeUps || []).includes(e.do) || (e.do === 'puppet' && e.close)).length;
    const seconds = Number(beat.durationSeconds) || (words / wpm) * 60;
    const times = [0, ...events.map((e) => Number(e.at) || 0).filter((t) => t >= 0 && t < seconds), seconds].sort((a, b) => a - b);
    let gap = 0;
    for (let k = 1; k < times.length; k += 1) gap = Math.max(gap, times[k] - times[k - 1]);
    if (gap > most + 0.05) gaps.push(`beat ${index + 1} (${gap.toFixed(1)}s)`);
  });
  const share = mapWords / allWords;
  if (share > (stage.maxMapShare ?? 0.4)) {
    problems.push(`${Math.round(share * 100)}% of the narration plays over a map (keep it to ${Math.round((stage.maxMapShare ?? 0.4) * 100)}%): use the map as a short anchor and move beats to drawn scene panels (a wall, ships, a camp, one person living it).`);
  }
  if (sceneBeats < (stage.minSceneBeats ?? 3)) problems.push(`Only ${sceneBeats} beat${sceneBeats === 1 ? '' : 's'} on a scene panel: give at least ${stage.minSceneBeats ?? 3} beats a drawn place off the map.`);
  if (closeUps < (stage.minCloseUps ?? 2)) problems.push(`Only ${closeUps} close-up${closeUps === 1 ? '' : 's'}: show at least ${stage.minCloseUps ?? 2} (a "prop" object like a letter, coin or cannonball, a ticking "counter", or a puppet with "close": true).`);
  if (gaps.length) problems.push(`Nothing new lands for more than ${most}s in ${gaps.slice(0, 3).join(', ')}${gaps.length > 3 ? ` and ${gaps.length - 3} more` : ''}: add a cut, an object or a reaction every 2 to 4 seconds.`);
  return problems;
}

// Mạch truyện (chủ repo 23/12: "cốt truyện phải hay mạch lạc", docs/retention-rules.md "Xương sống và móc nối"):
// a brief says in one place what its story is ("spine": who, wants, against, turn, change, plus the question the
// hook opens and the answer the end gives), and every beat after the first says how it follows from what came
// before ("link": { how: so | but | then, why }). checkCoherence holds the text to that. It runs before narration
// and Blender (tools/brief-gate.mjs), in title-to-brief, in the script reviewer and in qa-video. Formats told in a
// few words on screen (habit, roblox shot lists) need only the spine. Briefs from before the rule are listed in
// shotcraft/legacy-briefs.json: they only warn.
export const LINKS = ['so', 'but', 'then'];
export const SPINE = ['who', 'wants', 'against', 'stakes', 'turn', 'change', 'question', 'answer'];
const SPINE_VI = { who: 'nhân vật chính', wants: 'muốn gì', against: 'cái gì cản', stakes: 'thua thì mất gì', turn: 'cú lật', change: 'cuối cùng đổi gì', question: 'câu hỏi mà hook mở ra', answer: 'câu trả lời ở cuối' };
const VI_LETTERS = /[ăâđêôơưàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]/giu;
const VI_STOP = new Set(('và là của có không một những các cho với thì mà được đã đang sẽ này kia đó đây ở trong ngoài ra vào lên xuống đi lại khi nào ai gì '
  + 'cũng chỉ rất như để vì nên nhưng rồi bị người tôi bạn nó họ mình cả mỗi từ đến tới theo thế vậy sao hơn nhất nữa còn vẫn hay hoặc nếu bao nhiêu chưa phải sau trước giờ lúc '
  + 'cái con chiếc cứ mới luôn à ơi nhé nha đâu làm').split(' '));
const plainText = (text = '') => String(text).replace(/[*_]/g, '').normalize('NFC');

export function isVietnamese(text = '') {
  return (plainText(text).match(VI_LETTERS) || []).length / Math.max(1, wordCount(text)) > 0.3;
}

// The words that carry a sentence's idea: stemmed content words and numbers in English, non-filler syllables in Vietnamese.
export function ideaWords(text = '', vi = isVietnamese(text)) {
  const clean = plainText(text).toLowerCase();
  if (vi) return new Set((clean.match(/[\p{L}\p{N}]+/gu) || []).filter((w) => (w.length >= 2 || /\d/.test(w)) && !VI_STOP.has(w)));
  return new Set([...keyWords(clean), ...numbersIn(clean)]);
}
const shares = (a, b) => [...a].some((w) => b.has(w));

// The story in order: beats, or the "beat" groups of a line-by-line format (town, counter, blink).
export function storyUnits(script) {
  if (script?.beats?.length) return script.beats.map((b, i) => ({ name: `beat ${i + 1}`, role: b.role, link: b.link, ask: b.ask, text: plainText(b.narration || b.say || '') }));
  const units = [];
  for (const line of script?.lines || []) {
    const last = units.at(-1);
    if (last && last.beat === line.beat) { last.text += ` ${plainText(line.text)}`; last.link ||= line.link; last.ask ||= line.ask; } else {
      units.push({ name: `nhịp "${line.beat}"`, beat: line.beat, role: ['twist', 'lat'].includes(line.beat) ? 'twist' : line.role, link: line.link, ask: line.ask, text: plainText(line.text) });
    }
  }
  return units;
}

const NOT_NAMES = /^(I|A|Mr|Mrs|Ms|Dr|January|February|March|April|May|June|July|August|September|October|November|December|(Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)days?|Christmas|Day|God|Earth|Mom|Dad|Grandma|Grandpa|Uncle|Aunt|[IVXL]+|[A-Z0-9]+|\p{Lu}\p{L}*(ans?|ish|ese|French|Dutch|Greeks?|Turks?|Germans?))$/u;
// Proper names in a text: capitalised words that do not open a sentence; a name explained on the spot
// ("their commander, Johann Rall," / "Rall, their commander,") introduces itself.
export function lateNames(text, known) {
  const out = [];
  for (const sentence of plainText(text).split(/(?<=[.!?…:])\s+/)) {
    for (const m of sentence.matchAll(/(?<=\s)\p{Lu}[\p{L}'’]+(?:\s\p{Lu}[\p{L}'’]+)*/gu)) {
      const words = m[0].replace(/['’]s\b/g, '').split(/\s+/).filter((w) => !NOT_NAMES.test(w));
      if (!words.length || words.some((w) => known.includes(w.toLowerCase()))) continue;
      const before = sentence.slice(0, m.index).trimEnd();
      const after = sentence.slice(m.index + m[0].length);
      if (/,$/.test(before) || /^,\s+(the|a|an|his|her|their|its|một|người|vị)\b/iu.test(after)) continue;
      if (/\b(a|an|the|his|her|their)\s+(\p{Ll}+\s+){0,2}(named|called)$|(tên|tên là|gọi là)$/iu.test(before)) continue;
      out.push(m[0]);
    }
  }
  return out;
}

export function checkCoherence(script, allRules = loadRetentionRules()) {
  const rule = allRules.coherence || {};
  const issues = [];
  const spine = script?.spine || {};
  const shots = script?.habit?.shots || (!script?.beats?.length && !script?.lines?.length ? script?.shots : null);
  const units = shots
    ? shots.map((s, i) => ({ name: `shot ${i + 1}`, text: plainText(s.text || s.caption || '').replace(/\//g, ' ') }))
    : storyUnits(script);
  if (units.length < 3) return ['Truyện cần ít nhất mở, giữa và kết.'];
  const vi = isVietnamese(units.map((u) => u.text).join(' '));
  const ideas = (text) => ideaWords(text, vi);

  const [least, most] = rule.spineWords || [2, 25];
  const missing = SPINE.filter((k) => wordCount(spine[k]) < (k === 'who' ? 1 : least));
  if (missing.length) issues.push(`Thiếu xương sống truyện: "spine" cần ${missing.map((k) => `${k} (${SPINE_VI[k]})`).join(', ')}.`);
  for (const k of SPINE) if (wordCount(spine[k]) > most) issues.push(`spine.${k} dài ${wordCount(spine[k])} từ; nói gọn trong ${most} từ.`);
  if (missing.length === SPINE.length) return issues;          // nothing to hold the text to yet

  const opening = ideas([script.title, script.hook, script.comic?.hook?.text ?? script.comic?.hook, script.premise, units[0].text, units[1].text].filter((x) => typeof x === 'string').join(' '));
  const ending = ideas(units.slice(shots ? -3 : -2).map((u) => u.text).join(' '));
  if (spine.question && !shares(ideas(spine.question), opening)) issues.push(`Hook không mở ra câu hỏi của truyện ("${spine.question}"): đoạn mở phải nhắc tới nó.`);
  if (spine.answer) {
    if (!shares(ideas(spine.answer), ending)) issues.push(`Lời hứa của hook chưa được trả: đoạn kết không nói tới "${spine.answer}".`);
    if (spine.question && ![...ideas(spine.answer)].some((w) => !ideas(spine.question).has(w))) issues.push('spine.answer chỉ lặp lại câu hỏi; ghi câu trả lời thật.');
  }
  issues.push(...checkHold(script, allRules, { units, vi, shots }));
  if (shots) return issues;

  const half = units.slice(0, Math.max(2, Math.ceil(units.length / 2))).map((u) => u.text).join(' ');
  if (spine.who && !shares(ideas(spine.who), ideas(`${script.title || ''} ${script.premise || ''} ${half}`))) issues.push(`Nhân vật chính ("${spine.who}") không được giới thiệu ở nửa đầu.`);
  const twist = units.findIndex((u) => u.role === 'twist');
  if (twist > 0 && spine.turn && !shares(ideas(spine.turn), ideas(`${units[twist].text} ${units[twist + 1]?.text || ''}`))) issues.push(`Cú lật trong spine.turn ("${spine.turn}") không có trong lời của ${units[twist].name}.`);

  // every beat follows from what came before
  let thens = 0;
  let buts = 0;
  units.forEach((u, i) => {
    if (i === 0) return;
    const link = u.link || {};
    if (!LINKS.includes(link.how) || wordCount(link.why) < (rule.whyMinWords ?? 3)) {
      issues.push(`${u.name} chưa nối với phần trước: thêm "link": { "how": "so" (vì thế) | "but" (nhưng), "why": "..." }.`);
      return;
    }
    if (link.how === 'then') thens += 1;
    if (link.how === 'but') buts += 1;
    if (!shares(ideas(link.why), ideas(units.slice(0, i).map((x) => x.text).join(' ')))) issues.push(`Móc nối của ${u.name} ("${link.why}") không nhắc tới điều gì đã xảy ra trước đó.`);
    if (i === twist && link.how === 'then') issues.push(`Cú lật (${u.name}) không thể nối bằng "và rồi": nó phải đảo điều vừa kể ("but") hoặc là hậu quả của nó ("so").`);
  });
  const allowed = Math.max(1, Math.floor(units.length / (rule.beatsPerThen ?? 10)));
  if (thens > allowed) issues.push(`Có ${thens} chỗ nối bằng "và rồi"; tối đa ${allowed}. Truyện mạch lạc đi bằng "vì thế" và "nhưng".`);
  if (!buts && thens + buts < units.length - 1 && !issues.some((x) => x.includes('chưa nối'))) issues.push('Không có chỗ nào "nhưng": truyện chưa gặp trở ngại nào.');

  issues.push(...storyFlow(script, units, vi, rule));
  return issues;
}

// Giữ người xem (chủ repo 23/12: "cái tôi muôn nhát là cốt truyện để giữ chân ngừoi xem", docs/retention-rules.md
// "Cốt truyện giữ người xem"). checkCoherence asks whether the story holds together; this asks whether it gives a
// reason to stay. On zanzibar-38-minutes, once published, viewers left fastest at 4-12 s, where the
// script had told the result and then explained the setting. Each check is one of those breaks: the hook tells the
// ending, the seconds after it explain, nothing is left open, nothing goes wrong, the last line reads the first one
// again, or the words are the channel's stock phrases. Whether the story is good stays with the reviewer.
const PERSON = /\b(he|she|they|his|her|hers|their|them|him|you|your|we|our|i|my|me|one man|one woman|nobody|someone)\b/i;
const PERSON_VI = /(^|[^\p{L}])(tôi|mình|anh|chị|cô|chú|bác|ông|bà|em|nó|họ|cậu|bạn|con|ai)(?=$|[^\p{L}])/iu;
export function checkHold(script, allRules = loadRetentionRules(), { units = storyUnits(script), vi = isVietnamese(units.map((u) => u.text).join(' ')), shots = null } = {}) {
  const hold = allRules.hold || {};
  const issues = [];
  const spine = script?.spine || {};
  const ideas = (text) => ideaWords(text, vi);
  const share = (part, whole) => (part.length ? part.filter((w) => whole.has(w)).length / part.length : 0);
  const asked = ideas(spine.question || '');
  const names = ideas(spine.who || '');
  const card = [script?.comic?.hook?.text ?? script?.comic?.hook].filter((x) => typeof x === 'string').join(' ');
  const hook = ideas(`${card} ${shots ? units.slice(0, 2).map((u) => u.text).join(' ') : units[0]?.text || ''}`);

  // 1. The hook opens the question and keeps the answer and the twist to itself.
  for (const [key, what] of [['answer', 'đáp án'], ['turn', 'cú lật']]) {
    const own = [...ideas(spine[key] || '')].filter((w) => !asked.has(w) && !names.has(w));
    if (own.length >= 2 && share(own, hook) >= (hold.giveaway ?? 0.6)) issues.push(`Hook lộ ${what}: câu mở đã nói "${spine[key]}". Mở ở khoảnh khắc ngay trước đó và để dành điều này.`);
  }
  const from = units.findIndex((u) => u.role === 'twist');
  if (!shots && from > 0) {
    for (const sentence of plainText(units[0].text).split(/(?<=[.!?…])\s+/)) {
      const told = [...ideas(sentence)].filter((w) => !names.has(w));
      const same = (u) => told.filter((w) => ideas(u.text).has(w));
      const later = units.slice(from, -1).find((u) => same(u).length >= 3 && share(told, ideas(u.text)) >= (hold.giveaway ?? 0.6));
      if (later) { issues.push(`Hook kể trước kết quả của ${later.name} ("${sentence}", trùng: ${same(later).join(', ')}): để tới lúc đó mới nói.`); break; }
    }
  }
  const stock = hold.stock?.[script?.habit ? 'habit' : script?.format === 'town' ? 'town' : genreOf(script)] || [];
  for (const u of units) {
    const hit = stock.map((x) => u.text.match(new RegExp(x, 'iu'))).find(Boolean);
    if (hit) issues.push(`${u.name} dùng câu khuôn "${hit[0]}" mà nhiều video trước đã dùng: viết câu chỉ đúng với video này.`);
  }
  // A mystery is told cold (docs/retention-rules.md, "Truyện bí ẩn, án thật"): the fact is the fear.
  if (script?.shape === 'mystery' && genreOf(script) === 'history') {
    for (const u of units) {
      const hit = (hold.stock?.mystery || []).map((x) => u.text.match(new RegExp(x, 'iu'))).find(Boolean);
      if (hit) issues.push(`${u.name} dùng "${hit[0]}": truyện bí ẩn kể lạnh, bỏ chữ hù doạ hay rào đón và nói thẳng chi tiết có nguồn.`);
    }
  }
  if (script?.shape && allRules.shapes && !allRules.shapes[script.shape]) issues.push(`shape "${script.shape}" không có; chọn: ${Object.keys(allRules.shapes).join(', ')}.`);

  if (script?.habit?.shots) { issues.push(...holdHabit(script, hold)); return issues; }
  if (shots) return issues;

  // 2. Every beat but the last leaves one thing open. (A 16:9 film of up to 80 beats keeps its own act structure.)
  const film = script?.format === 'long' || genreOf(script) === 'longform';
  const last = units.length - 1;
  const seen = new Map();
  const silent = [];
  units.forEach((u, i) => {
    const ask = String(u.ask || '').trim();
    if (i === last) { if (ask) issues.push(`${u.name} là đoạn kết: trả lời câu hỏi, bỏ "ask".`); return; }
    if (genreOf(script) !== 'explainer' && !film && !/[?？]$/.test(ask)) { silent.push(u.name); return; }
    const key = [...ideas(ask)].sort().join(' ');
    if (key && seen.has(key)) issues.push(`${u.name} vẫn treo đúng câu hỏi của ${seen.get(key)}: nhịp này chưa làm chuyện căng thêm.`);
    seen.set(key, u.name);
  });
  if (silent.length) issues.push(`Không để lại câu hỏi nào: ${silent.join(', ')}. Thêm "ask" (điều người xem đang chờ biết, kết bằng "?"); không nghĩ ra thì nhịp đó thừa hoặc nằm sai chỗ.`);

  if (!script?.beats?.length) return issues;
  const seconds = rulesFor(genreOf(script), allRules).length?.seconds?.[1];
  const most = Math.round((seconds || 0) / 60 * 200);
  const words = units.reduce((n, u) => n + wordCount(u.text), 0);
  if (most && !vi && !film && words > most * 1.05) issues.push(`Lời dài ${words} từ, quá ${seconds} giây (tối đa khoảng ${most} từ): cắt nhịp không ai đang chờ.`);
  const explains = genreOf(script) === 'explainer';           // its "who" is the object in hand

  // 3. The seconds right after the hook stay with the person; the trouble starts by beat 3.
  const person = (text) => (vi ? PERSON_VI : PERSON).test(text) || shares(names, ideas(text));
  if (!explains && !person(units[1].text)) issues.push(`${units[1].name} chỉ giải thích (nơi, năm, định nghĩa), không có ${spine.who || 'nhân vật'}: đây là chỗ người xem bỏ đi nhiều nhất. Cho họ làm gì đó, gài năm và nơi vào giữa câu.`);
  if (!explains && !shares(names, ideas(`${units[0].text} ${units[1].text}`)) && !person(units[0].text)) issues.push(`Hai nhịp đầu chưa có ai để theo dõi: đưa "${spine.who}" vào ngay.`);
  const by = hold.firstButBy ?? 3;
  if (!explains && !film && units.slice(1).every((u) => u.link?.how) && !units.slice(1, by).some((u) => u.link.how === 'but')) issues.push(`Tới nhịp ${by} vẫn chưa có gì cản ("but"): rắc rối phải đến sớm.`);

  // 4. The last line brings something the first one did not say.
  const closing = [...ideas(lastSentence(units[last].text))];
  if (closing.length >= 2 && share(closing, ideas(units[0].text)) >= (hold.endingEcho ?? 0.75)) issues.push(`Câu cuối chỉ đọc lại câu mở ("${lastSentence(units[last].text)}"): kết bằng một chi tiết mới, có thật.`);

  issues.push(...checkTalk(script, hold.talk, { units, vi, film, genre: genreOf(script) }));
  issues.push(...checkReaders(script, hold.readers, { units, vi, film, genre: genreOf(script) }));

  // 5. A new comic history Short opens on people in a place, not on a map.
  const comic = script.comic;
  if (comic?.panels?.length && genreOf(script) === 'history' && !['kinetic', '3d'].includes(comic.look) && script.format !== 'long') {
    const byId = Object.fromEntries(comic.panels.map((p) => [p.id, p]));
    const kind = (id) => { const p = byId[id] || comic.panels[0]; return (p.copyOf ? byId[p.copyOf]?.kind : p.kind) || 'atlas'; };
    if (kind(script.beats[0].camera?.panel) !== 'scene') issues.push('Khung 0 là bản đồ: mở bằng cảnh có người đang gặp chuyện (panel "scene"), bản đồ để sau.');
  }
  return issues;
}

// At least two turns, and beats that do not all start on "So" or "But"
// (docs/references/hoc-kenh-lon.md: counts from one-minute stories of three big channels, and a blind test of our own).
export function checkTalk(script, talk, { units = storyUnits(script), vi = false, film = false, genre = genreOf(script) } = {}) {
  if (!talk || film || !['history', 'story'].includes(genre) || !script?.beats?.length || (talk.before || []).includes(script.name)) return [];
  const issues = [];
  const joined = units.slice(1).filter((u) => /^["'“‘]?(so|but|and so)\b/i.test(plainText(u.text)));
  if (!vi && units.length > 3 && joined.length / (units.length - 1) > talk.joinStart) issues.push(`${joined.length}/${units.length - 1} nhịp mở bằng "So" hoặc "But": nghe như khuôn. Nhân quả nằm trong chuyện ("link"), câu mở nhịp thì đổi cách.`);
  const buts = units.filter((u) => u.link?.how === 'but').length;
  if (units.length > 4 && units.slice(1).every((u) => u.link?.how) && buts < talk.minButs) issues.push(`Chỉ có ${buts} lần "but": truyện cần ít nhất ${talk.minButs} lần đổi hướng.`);

  return issues;
}

// A 100-day Short has 20 seconds and four words a shot: its story is one test that keeps coming back.
// What two blind readers kept naming as the place they would leave (24/12): a sentence that opens on a date, and
// neighbouring beats that both open on So or But. Plain-word rules a machine can hold; the planted person who never
// comes back is left to the writer's rules and the reviewer.
const DATE_OPENER = /^["'“‘]?(?:(?:so|but|and|then)\s+)?(?:in|on|by|around|it['’]s|it is)\s+[^.!?]{0,30}?(?:\b1\d{3}\b|\b20\d\d\b|\b\d{1,4}\s?(?:BCE?\b|a\.m\.|p\.m\.))/i;

export function checkReaders(script, readers, { units = storyUnits(script), vi = false, film = false, genre = genreOf(script) } = {}) {
  if (!readers || vi || film || !['history', 'story'].includes(genre) || !script?.beats?.length || (readers.before || []).includes(script.name)) return [];
  const issues = [];
  if (readers.dateOpener) {
    for (const u of units) {
      const dated = plainText(u.text).split(/(?<=[.!?…])\s+(?=[A-Z"'“‘])/).find((x) => DATE_OPENER.test(x));
      if (dated) issues.push(`${u.name} mở câu bằng ngày tháng ("${dated}"): thẻ trên hình đã ghi năm; mở bằng việc đang xảy ra.`);
    }
  }
  if (readers.joinRun) {
    const joins = units.map((u) => /^["'“‘]?(so|but|and so)\b/i.test(plainText(u.text)));
    const at = joins.findIndex((x, i) => x && joins[i - 1]);
    if (at > 0) issues.push(`${units[at - 1].name} và ${units[at].name} liền nhau cùng mở bằng "So"/"But": nghe như khuôn, đổi câu mở một nhịp.`);
  }
  return issues;
}

function holdHabit(script, hold) {
  const issues = [];
  const { shots, daily = '', days } = script.habit;
  const beat = 60 / bpmOf(script);
  const at = [];
  const total = shots.reduce((t, s) => { at.push(t); return t + (Number(s.beats) || 2) * beat; }, 0);
  const unit = /^(minut|second|hour|day|time|flight|about|slow)$/;
  const action = [...keyWords(daily)].filter((w) => !/^\d/.test(w) && !unit.test(w));
  const first = keyWords(shots.slice(0, 2).map((s) => String(s.text || '').replace(/\//g, ' ')).join(' '));
  if (action.length && !action.some((w) => first.has(w))) issues.push(`Hai shot đầu chưa nói đang làm việc gì ("${shots[0].text}"): người lạ không hiểu. Gọi tên thói quen (${action.join(', ')}).`);
  const early = shots.findIndex((s, i) => s.scene === 'calendar' && at[i] < (hold.openingSeconds ?? 5));
  if (early >= 0) issues.push(`Shot ${early + 1} là tờ lịch ở giây ${at[early].toFixed(1)}: ${hold.openingSeconds ?? 5} giây đầu phải có người và phép thử, chưa phải lịch.`);
  let day = 1;
  const tests = shots.map((s, i) => { if (s.day !== undefined) day = Number(s.day); return { i, day, test: s.test === true }; }).filter((t) => t.test);
  const need = hold.habitTests ?? 3;
  const on = new Set(tests.map((t) => t.day));
  if (on.size < need) issues.push(`Thiếu phép thử lặp lại: đánh dấu "test": true ở shot nhân vật thử cùng một việc nhỏ vào ít nhất ${need} ngày khác nhau (đang có ${on.size}). Đó là điều người xem chờ.`);
  else {
    if (at[tests[0].i] >= (hold.openingSeconds ?? 5)) issues.push(`Phép thử đầu tiên ở giây ${at[tests[0].i].toFixed(1)}: cho nó vào trong ${hold.openingSeconds ?? 5} giây đầu.`);
    const end = tests.at(-1);
    if (at[end.i] / total < (hold.habitLastTestFrom ?? 0.65)) issues.push(`Kết quả phép thử cuối đến quá sớm (${Math.round((at[end.i] / total) * 100)}% video): để dành tới sau ${Math.round((hold.habitLastTestFrom ?? 0.65) * 100)}%.`);
    if (days && end.day !== Number(days)) issues.push(`Phép thử cuối ở ngày ${end.day}: phải là ngày ${days}.`);
  }
  return issues;
}

// The two checks that need no extra field: a name dropped on the viewer at the end, and a beat told twice.
export function storyFlow(script, units = storyUnits(script), vi = isVietnamese(units.map((u) => u.text).join(' ')), rule = loadRetentionRules().coherence || {}) {
  const issues = [];
  const spine = script.spine || {};
  // what the picture already showed counts as introduced too: staged actors, map labels, "see" lines
  const shown = script.beats?.length ? script.beats.slice(0, -1) : (script.lines || []).filter((l) => l.beat !== units.at(-1)?.beat);
  const known = plainText([script.title, script.hook, script.premise, spine.who, spine.against, ...units.slice(0, -1).map((u) => u.text), JSON.stringify([shown, script.comic?.sides, script.comic?.panels])].filter(Boolean).join(' ')).toLowerCase().match(/[\p{L}\p{N}]+/gu) || [];
  const teaser = /next/.test(units.at(-1)?.beat || '');        // a chapter that ends on the next one's hook
  const late = units.length && !teaser ? lateNames(units.at(-1).text, known) : [];
  if (late.length) issues.push(`Đoạn kết nhắc ${late.join(', ')} mà trước đó chưa giới thiệu: gài sớm hơn, hoặc giải thích ngay tại chỗ.`);
  const sets = units.map((u) => ideaWords(u.text, vi));
  const often = new Set([...new Set(sets.flatMap((s) => [...s]))].filter((w) => sets.filter((s) => s.has(w)).length > Math.max(2, units.length * 0.4)));
  for (let a = 0; a < units.length; a += 1) {
    for (let b = a + 1; b < units.length; b += 1) {
      if ((a === 0 && b === units.length - 1) || units[b].role === 'twist') continue;   // the ending loops to the hook, the twist pays back its clues
      const [x, y] = [sets[a], sets[b]].map((s) => [...s].filter((w) => !often.has(w)));
      const small = Math.min(x.length, y.length);
      if (small < 4) continue;
      const same = x.filter((w) => sets[b].has(w)).length / small;
      if (same >= (rule.repeatShare ?? 0.7)) issues.push(`${units[b].name} kể lại ý của ${units[a].name} (${Math.round(same * 100)}% từ trùng): bỏ bớt một, hoặc cho nó thêm điều mới.`);
    }
  }
  return issues;
}

export const LEGACY_PATH = path.join(ROOT, 'shotcraft', 'legacy-briefs.json');
let legacyNames;
export function isLegacy(script) {
  legacyNames ||= new Set(JSON.parse(fs.readFileSync(LEGACY_PATH, 'utf8')).names);
  return legacyNames.has(script?.name);
}
// What counts against a brief: nothing for one written before the rule.
export const coherenceProblems = (script, allRules) => (isLegacy(script) ? [] : checkCoherence(script, allRules));

// Story arc (QA area "arc", docs/retention-rules.md "Mạch truyện"): a challenge or
// habit Short can pass every countable rule and still tell no story. It needs
// the character struggling (at least two pain moments, the last of them late,
// a near-quit and not only the hook), one clear turn (the first mechanism or
// reward moment after the last pain) inside the twist window, and in a habit Short every inside view tied to
// a moment of the walker: each run of inside views starts right after a walker
// shot (calendar cards don't count) and holds at most a few views.
export function checkArc(script, rules = rulesFor(genreOf(script))) {
  const arc = rules.arc || {};
  const habit = script?.habit?.shots;
  const units = habit
    ? habit.map((shot) => ({ text: String(shot.text || '').replace(/\//g, ' '), tone: shot.tone || 'neutral', scene: shot.scene, weight: Number(shot.beats) || 2 }))
    : (script?.beats || []).map((beat) => ({ text: String(beat.narration || ''), tone: beat.tone || 'neutral', weight: wordCount(beat.narration) || 1 }));
  if (units.length < 4) return ['The story needs a hook, a struggle, a turn and an ending (too few shots or beats).'];
  const issues = [];
  const total = units.reduce((sum, unit) => sum + unit.weight, 0);
  const starts = [];
  units.reduce((at, unit) => { starts.push(at / total); return at + unit.weight; }, 0);
  const pct = (x) => `${Math.round(x * 100)}%`;
  const what = habit ? 'Shot' : 'Beat';

  const pains = units.map((unit, i) => (unit.tone === 'pain' ? i : -1)).filter((i) => i >= 0);
  const lastPain = pains.length ? pains[pains.length - 1] : -1;
  const need = arc.struggle ?? 2;
  if (pains.length < need) {
    issues.push(`Struggle: show the character having a hard time at least ${need} times (tone "pain"; found ${pains.length}).`);
  } else if (starts[lastPain] < (arc.dipFrom ?? 0.35)) {
    issues.push(`Struggle: the last hard moment is at ${pct(starts[lastPain])}; add a low point later (a try that fails again) from ${pct(arc.dipFrom ?? 0.35)} on, not only in the hook.`);
  }

  const turn = units.findIndex((unit, i) => i > lastPain && ['mechanism', 'reward'].includes(unit.tone));
  const [from, to] = arc.turnAt || [0.55, 0.78];
  if (lastPain >= 0 && turn < 0) issues.push('Turn: after the last hard moment, show what changed (tone "mechanism" or "reward").');
  else if (turn >= 0 && (starts[turn] < from || starts[turn] > to)) {
    issues.push(`Turn: the change after the last hard moment (${what.toLowerCase()} ${turn + 1}) starts at ${pct(starts[turn])}; move it to ${pct(from)}–${pct(to)}.`);
  }


  if (habit) {
    const inside = new Set(rules.habit?.insideScenes || []);
    const character = new Set(arc.characterScenes || ['street', 'feet', 'split']);
    const skip = new Set(arc.skipScenes || ['calendar']);
    const fr = formatRules(script);                 // "inside-out" stays inside longer (habit.format)
    const most = Math.max(arc.insideRun ?? 3, fr.insideRun ?? 0);
    let run = 0;
    let first = 0;
    let before = null;
    units.forEach((unit, i) => {
      if (skip.has(unit.scene)) return;
      if (inside.has(unit.scene)) {
        if (run === 0) first = i;
        if (run === 0 && !character.has(before) && !(i === 0 && (habit[1]?.rewind || fr.insideFirst))) issues.push(`Inside view: shot ${i + 1} ("${unit.text}") follows no walker shot; show the moment it belongs to first.`);
        run += 1;
        if (run === most + 1) issues.push(`Inside view: ${run} body views in a row from shot ${first + 1}; cut back to the walker after ${most}.`);
      } else run = 0;
      before = unit.scene;
    });
  }
  return issues;
}

// Look plan (docs/habit.md "Mô tả hình trước khi render"): before a full render
// every shot says in one line what the frame shows ("see": the character, the
// camera, the light, the body change), the shots after the last day show the
// day-100 body (a split of the two walks, a body3d morph or a day-100 state)
// and name the changes ("change") from a list that has sources, nothing on
// screen claims a change without one (bigger legs, a six-pack, weight loss),
// and a 100-day Short shows the inside of the body in 3D (body3d) unless the
// brief says "habit.look": "2d". tools/review-look.mjs then checks one rendered
// frame per shot against its "see" before the full render.
export function checkLook(script, rules = rulesFor(genreOf(script))) {
  const look = rules.look || {};
  const shots = script?.habit?.shots || [];
  const issues = [];
  const [least, most] = look.seeWords || [4, 30];
  const allowed = new Set(look.changes || []);
  const banned = (look.noSource || []).map((w) => new RegExp(`\\b${w.replace(/[-]/g, '[- ]?')}\\b`, 'i'));
  shots.forEach((shot, i) => {
    const n = wordCount(shot.see || '');
    if (!n) issues.push(`Shot ${i + 1} ("${shot.text}") has no "see": say in one line what the frame shows (character, camera, light, body change).`);
    else if (n < least || n > most) issues.push(`Shot ${i + 1} "see" has ${n} words: keep ${least}-${most}.`);
    for (const c of [].concat(shot.change || [])) {
      if (!allowed.has(c)) issues.push(`Shot ${i + 1} shows the change "${c}", which has no source; use ${[...allowed].join(', ')}.`);
    }
    const said = `${shot.text || ''} ${shot.see || ''}`;
    const hit = banned.find((re) => re.test(said));
    if (hit) issues.push(`Shot ${i + 1} claims a body change without a source ("${said.match(hit)[0]}"): show only ${[...allowed].join(', ')}.`);
  });
  const days = Number(script?.habit?.days);
  let lastDay = -1;
  shots.forEach((shot, i) => { if (Number(shot.day) === days) lastDay = i; });
  const after = lastDay >= 0 ? shots.slice(lastDay) : [];
  const shows = after.filter((shot) => [].concat(shot.change || []).length
    && (shot.scene === 'split' || (shot.scene === 'body3d' && (shot.morph || Number(shot.state) >= 0.9))));
  if (shots.length && !shows.length) issues.push(`After day ${days || 'N'}, show the body on the last day: a split of the day-1 and day-${days || 'N'} walk or a body3d shot at state 1 or a morph, with "change" naming what differs.`);
  // Curious opening: the first shots ask (a "?" or "...") and the day-100 inside
  // stays hidden until the second half, so the viewer wants to see it.
  const hookN = look.hookShots ?? 2;
  if (shots.length && !shots.slice(0, hookN).some((shot) => /[?…]|\.\.\./.test(String(shot.text)))) {
    issues.push(`Opening: one of the first ${hookN} shots asks a question or trails off ("11 MINUTES?", "WATCH INSIDE..."), so the viewer wants to see what happens.`);
  }
  const revealAt = Math.ceil(shots.length * (look.revealFrom ?? 0.5));
  // One exception: shot 1 may open on the result (the day-100 inside) when shot 2
  // rewinds to day 1 ("rewind": true), so the opening is a question the video answers.
  // A format that sets day 1 beside day 100 from the start ("versus", shotcraft/habit-formats.json)
  // shows the late body early on purpose.
  const fr = formatRules(script);
  shots.slice(0, revealAt).forEach((shot, i) => {
    if (fr.earlyReveal) return;
    if (i === 0 && shots[1]?.rewind) return;
    if (shot.scene === 'body3d' && (shot.morph || Number(shot.state) >= 0.5)) issues.push(`Shot ${i + 1} shows the changed inside too early: keep body3d at day-1 states before shot ${revealAt + 1}, so the reveal comes after the struggle.`);
  });
  // 3D cross-sections read at once: each names its organ in a short label, and
  // each set is seen on day 1 and on a late day, so the change is a comparison.
  const organs = look.organWords || [];
  const sets = {};
  shots.forEach((shot, i) => {
    if (shot.scene !== 'body3d') return;
    const label = String(shot.label || '');
    if (!label || !organs.some((w) => label.toLowerCase().includes(w))) issues.push(`Shot ${i + 1}: a 3D close-up needs a label naming the organ (${organs.join(', ')}).`);
    else if (wordCount(label.replace(/[·\-]/g, ' ')) > (look.labelWords ?? 5)) issues.push(`Shot ${i + 1}: label "${label}" is long; keep ${look.labelWords ?? 5} words.`);
    if ([].concat(shot.change || []).length > 1) issues.push(`Shot ${i + 1}: one idea per 3D close-up; show one change.`);
    const st = shot.morph ? shot.morph : [Number(shot.state) || 0];
    sets[shot.set] = sets[shot.set] || { low: false, high: false, first: i };
    if (Math.min(...st) <= (look.dayOne ?? 0.35)) sets[shot.set].low = true;
    if (Math.max(...st) >= (look.dayLast ?? 0.8)) sets[shot.set].high = true;
  });
  for (const [name, s] of Object.entries(sets)) {
    if (!s.low || !s.high) issues.push(`The ${name} is not shown both early (state ≤ ${look.dayOne ?? 0.35}) and late (state ≥ ${look.dayLast ?? 0.8}): show it on day 1 and on the last day so the change reads as a comparison.`);
  }
  if (days >= (look.body3dFromDays ?? 100) && script?.habit?.look !== '2d') {
    const n = shots.filter((shot) => shot.scene === 'body3d').length;
    if (n < (look.minBody3d ?? 3)) issues.push(`A ${days}-day Short shows the inside of the body in 3D: use at least ${look.minBody3d ?? 3} "body3d" shots (found ${n}), or set "habit.look": "2d".`);
    issues.push(...checkCamera(shots, look));
    const a = shots[0];
    const tail = shots.slice(-5, -1);
    if (fr.split === 'tail' && shots.length > 6 && script?.habit?.upgrades?.split !== false && !tail.some((shot) => shot.scene === 'split')) {
      issues.push('Ending: put a "split" shot (day 1 beside day 100, one camera) in the 4 shots before the last, so the change is seen side by side (repo owner 18/12).');
    }
    if (fr.split === 'first-tail' && shots.length > 2 && a.scene !== 'split') {
      issues.push(`Format "${fr.name}": open on a "split" shot (day 1 beside day 100).`);
    }
  }
  return issues;
}

// Camera rules for 3D Shorts (docs/habit.md): every shot moves one clear, eased way
// (push, pull, pan, tilt, a dive into the body, an orbit round an organ), never a
// random shake; the camera flies into the body on the cut to the first close-up, and
// no three shots in a row move the same way. Captions never move.
// A body3d shot may name its own camera "path" (body3d.py path_eye): crane, top,
// spiral, slide or through; a spiral circles the organ, so it counts as an orbit.
export const BODY3D_PATHS = ['orbit', 'crane', 'top', 'spiral', 'slide', 'through'];
export function cameraOf(shot) {
  if (shot.scene === 'body3d') {
    if (shot.path === 'spiral') return 'orbit';
    if (shot.path && shot.path !== 'orbit' && BODY3D_PATHS.includes(shot.path)) return shot.path;
    if (Math.abs(Number(shot.orbit ?? 10)) >= 25) return 'orbit';
    return Number(shot.push ?? 0.12) < 0 ? 'pull' : 'fly-in';
  }
  return shot.cam || 'push';
}

export function checkCamera(shots, look = {}) {
  const issues = [];
  const allowed = new Set(look.cams || ['push', 'pull', 'pan-left', 'pan-right', 'tilt-up', 'tilt-down', 'dive', 'emerge', 'still']);
  shots.forEach((shot, i) => {
    if (shot.cam && !allowed.has(shot.cam)) issues.push(`Shot ${i + 1}: camera "${shot.cam}" is not a move; use ${[...allowed].join(', ')}.`);
  });
  const from = shots[1]?.rewind ? 2 : 0;          // after an opening on the result, the story's first close-up
  const first3d = shots.findIndex((shot, i) => i >= from && shot.scene === 'body3d');
  if (first3d > 0 && shots[first3d - 1].cam !== 'dive') {
    issues.push(`Shot ${first3d}: the cut into the first 3D close-up should be a "cam": "dive" into the walker's body, so the viewer flies inside instead of jumping.`);
  }
  const moves = shots.map(cameraOf);
  if (new Set(moves).size < (look.minCams ?? 4)) issues.push(`Camera: only ${new Set(moves).size} kinds of move (${[...new Set(moves)].join(', ')}); mix at least ${look.minCams ?? 4} (dive, orbit, pan, tilt, pull, push).`);
  for (let i = 2; i < moves.length; i += 1) {
    const run = [shots[i - 2], shots[i - 1], shots[i]];
    if (moves[i] === moves[i - 1] && moves[i] === moves[i - 2] && !run.some((shot) => shot.scene === 'calendar')) {
      issues.push(`Shots ${i - 1}-${i + 1} all ${moves[i]}: change the camera move at least every two shots.`);
      break;
    }
  }
  shots.forEach((shot, i) => {
    if (shot.scene === 'body3d' && shot.path && !BODY3D_PATHS.includes(shot.path)) issues.push(`Shot ${i + 1}: body3d path "${shot.path}" is not one of ${BODY3D_PATHS.join(', ')}.`);
  });
  if (!moves.includes('orbit')) issues.push('Camera: circle an organ at least once ("orbit" of 25 degrees or more, or "path": "spiral", on a body3d shot), so the 3D reads as 3D.');
  return issues;
}

// The "habit" genre (docs/habit.md): a 20-second Short of 18-30 shots, 1-4 big
// words each and no voice, the day counted on screen up to the last day, with
// inside views (x-ray, vessel, muscle, brain, a chart) between the walker shots.
export function checkHabit(script, habit = {}) {
  const issues = [];
  const info = script?.habit || {};
  const shots = info.shots || [];
  const days = Number(info.days);
  if (!info.daily) issues.push('A habit brief needs "habit.daily": the small action done every day ("11-minute brisk walk").');
  if (!Number.isInteger(days) || days < 2) issues.push('A habit brief needs "habit.days": how many days it runs (30, 100).');
  const [least, most] = habit.shots || [18, 30];
  if (shots.length < least || shots.length > most) issues.push(`Use ${least} to ${most} shots (found ${shots.length}).`);
  const maxWords = habit.maxWords ?? 4;
  shots.forEach((shot, index) => {
    const n = wordCount(String(shot.text || '').replace(/\//g, ' '));
    if (n === 0) issues.push(`Shot ${index + 1} has no words.`);
    else if (n > maxWords) issues.push(`Shot ${index + 1} "${shot.text}" has ${n} words: keep 1-${maxWords}.`);
  });
  let day = 1;
  let back = false;
  const pairs = formatRules(script).pairs;          // "versus": day 1 and day 100 take turns on purpose
  shots.forEach((shot, i) => {
    if (shot.day !== undefined) {
      if (Number(shot.day) < day && !(i === 1 && shot.rewind) && !pairs) back = true;
      day = Number(shot.day);
    }
  });
  if (back) issues.push('The days go backwards: count up shot by shot (1, 7, 30, 60, 100).');
  if (Number.isInteger(days) && shots.length && day !== days) issues.push(`The shots stop on day ${day}: reach day ${days} before the end.`);
  const inside = shots.filter((shot) => (habit.insideScenes || []).includes(shot.scene)).length;
  if (inside < (habit.insideViews ?? 3)) issues.push(`Show the body from inside at least ${habit.insideViews ?? 3} times (x-ray, vessel, muscle, brain or a chart; found ${inside}).`);
  const tones = new Set(shots.map((shot) => shot.tone || 'neutral'));
  if (!tones.has('pain') || !tones.has('reward')) issues.push('Colour the words by meaning: some shots need tone "pain" (red) and some "reward" (gold).');
  if (!shots.some((shot) => shot.hud?.total)) issues.push('One shot near the end turns the clock into the running total ("hud": {"total": [0, N]}).');
  const hook = wordCount(String(shots[0]?.text || '').replace(/\//g, ' ')) + wordCount(String(shots[1]?.text || '').replace(/\//g, ' '));
  if (shots.length > 1 && !/\d/.test(`${shots[0].text} ${shots[1].text}`)) issues.push('The first two shots name the daily action and the days as numbers ("11 MIN BRISK WALK." "FOR 100 DAYS.").');
  if (hook > 8) issues.push(`The first two shots hold ${hook} words: keep the hook to 8 or fewer.`);
  return issues;
}
