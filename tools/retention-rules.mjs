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

export function loadRetentionRules(file = RULES_PATH) {
  return JSON.parse(fs.readFileSync(file, 'utf8'));
}

export const wordCount = (text = '') => String(text).trim().split(/\s+/).filter(Boolean).length;
const firstSentence = (text = '') => String(text).trim().split(/(?<=[.!?…])\s+/)[0] || '';

// Problems with a brief, as plain sentences; an empty list means it follows the rules.
export function checkBriefRetention(script, rules = loadRetentionRules()) {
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

  if (rules.ending.question && !/[?？]\s*$/.test(String(beats[beats.length - 1].narration || '').trim())) {
    issues.push('The last beat must end with a question to the viewer.');
  }
  return issues;
}

// Lines for the title-to-brief prompt.
export function promptRules(rules = loadRetentionRules()) {
  return rules.promptRules.map((rule) => `- ${rule}`);
}
