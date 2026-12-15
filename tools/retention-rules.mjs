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

// Two genres, each with its own rule profile on top of the shared layer:
// "history" (history and geography, the default) and "story" (fiction).
export const GENRES = ['history', 'story'];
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
  if (twists.length !== 1) {
    issues.push(`Exactly one beat must have role "twist" (found ${twists.length}).`);
  } else {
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
  return String(text).match(/(?<![\p{L}\d])\d(?:[\d,.]*\d)?(?![\p{L}])/gu)?.map((n) => n.replace(/[.,]$/, '')) || [];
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
