// habit-format.mjs — the sound profile and the format of a 100-day Short.
//
// Repo owner, 18 Dec 2026: "mỗi 1 video âm thanh khác nhau và format làm khác nhau của 100day"
// (every 100-day video sounds different and is built differently). shotcraft/habit-formats.json
// lists the sound profiles (habit.sound: drive, halftime, strings, clock, tribal, synthwave) and
// the formats (habit.format: rewind, versus, checkpoints, inside-out, myth). This module says
// which ones a brief uses, checks that its shot list really follows its format, and gives the
// rules the QA checks relax or tighten for that format (tools/retention-rules.mjs).
// tools/variety-check.mjs blocks a sound or format the last few 100-day videos used and
// `node tools/variety-check.mjs --pick` suggests the next pair.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const FORMATS_PATH = path.join(ROOT, 'shotcraft', 'habit-formats.json');
let cached = null;
export const loadFormats = (file = FORMATS_PATH) => {
  if (file !== FORMATS_PATH) return JSON.parse(fs.readFileSync(file, 'utf8'));
  cached = cached || JSON.parse(fs.readFileSync(file, 'utf8'));
  return cached;
};

export const soundName = (brief, table = loadFormats()) => brief?.habit?.sound || table.defaults.sound;
export const formatName = (brief, table = loadFormats()) => brief?.habit?.format || table.defaults.format;
export const formatOf = (brief, table = loadFormats()) => table.formats[formatName(brief, table)] || table.formats[table.defaults.format];
export const soundOf = (brief, table = loadFormats()) => table.sounds[soundName(brief, table)] || table.sounds[table.defaults.sound];
export const bpmOf = (brief, table = loadFormats()) => Number(brief?.habit?.bpm) || Number(soundOf(brief, table).bpm) || 140;
export const secondsOf = (brief, table = loadFormats()) => (brief?.habit?.shots || [])
  .reduce((sum, s) => sum + (Number(s.beats) || 2), 0) * 60 / bpmOf(brief, table);

const asks = (shot) => /\?|…|\.\.\./.test(String(shot?.text || ''));
const INSIDE = new Set(['xray', 'vessel', 'muscle', 'brain', 'bars', 'body3d', 'gut']);
const WALKER = new Set(['street', 'feet', 'split', 'bike', 'swim', 'squat', 'eat', 'plank']);

// Does the shot list follow its format? One line per problem.
export function checkFormat(brief, table = loadFormats()) {
  const issues = [];
  const h = brief?.habit || {};
  const shots = h.shots || [];
  if (!shots.length) return issues;
  const fname = formatName(brief, table);
  const sname = soundName(brief, table);
  if (!table.formats[fname]) return [`habit.format "${fname}" is not one of ${Object.keys(table.formats).join(', ')}.`];
  if (!table.sounds[sname]) return [`habit.sound "${sname}" is not one of ${Object.keys(table.sounds).join(', ')}.`];
  const f = table.formats[fname];
  const days = Number(h.days) || 100;
  const first = shots[0];
  const last = shots[shots.length - 1];
  const rewound = shots.some((s) => s.rewind);
  const tag = `format "${fname}"`;

  // the opening
  if (f.opening === 'result-rewind') {
    if (first.scene !== 'body3d' || !shots[1]?.rewind) issues.push(`${tag}: open on the day-${days} inside (shot 1 "body3d") and rewind on shot 2 ("rewind": true).`);
  } else {
    if (rewound) issues.push(`${tag}: no rewind; this format does not open on the result.`);
    if (f.opening === 'split-question' && (first.scene !== 'split' || !asks(first))) issues.push(`${tag}: shot 1 is a "split" (day 1 beside day ${days}) that asks which is which ("ONE IS DAY ${days}. / WHICH?").`);
    if (f.opening === 'day1-question' && (Number(first.day ?? 1) !== 1 || !WALKER.has(first.scene || 'street') || !asks(first))) issues.push(`${tag}: shot 1 is the walker on day 1 asking where it goes ("DAY 1. / BY DAY ${days}?").`);
    if (f.opening === 'inside-dive' && (first.scene !== 'body3d' || Number(first.state ?? 0) > 0.35 || first.morph)) issues.push(`${tag}: shot 1 is already inside the body ("body3d") at a day-1 state (≤ 0.35).`);
    if (f.opening === 'claim-question' && (first.scene === 'body3d' || !asks(first))) issues.push(`${tag}: shot 1 puts the claim as a question over the walker ("10 MIN / DOES NOTHING?").`);
  }

  // the order of the days
  if (f.order === 'pairs') {
    let swaps = 0;
    let prev = null;
    shots.forEach((s) => {
      if (s.day === undefined) return;
      const end = Number(s.day) >= days ? 'late' : 'early';
      if (prev && end !== prev) swaps += 1;
      prev = end;
    });
    if (swaps < 4) issues.push(`${tag}: go back and forth between day 1 and day ${days} at least 4 times (found ${swaps}), one pair at a time (street, feet, organ).`);
  }

  // milestone calendars
  const cals = shots.filter((s) => s.scene === 'calendar').length;
  const [cmin, cmax] = f.calendars || [0, 99];
  if (cals < cmin || cals > cmax) issues.push(`${tag}: use ${cmin}-${cmax} calendar shots (found ${cals}).`);
  if (f.calendarThenInside) {
    const stops = shots.filter((s, i) => s.scene === 'calendar' && INSIDE.has(shots[i + 1]?.scene)).length;
    if (stops < 3) issues.push(`${tag}: each checkpoint is a calendar shot followed at once by an inside view at that day (found ${stops}, need 3).`);
  }
  if (f.barsMiddle) {
    const n = shots.length;
    if (!shots.some((s, i) => s.scene === 'bars' && i >= n * 0.3 && i <= n * 0.7)) issues.push(`${tag}: show the evidence ("bars") in the middle of the video (shots ${Math.ceil(n * 0.3) + 1}-${Math.floor(n * 0.7) + 1}), not only at the end.`);
  }

  // the split
  if (f.split === 'first-last') {
    if (first.scene !== 'split' || last.scene !== 'split') issues.push(`${tag}: open and close on a "split" shot.`);
  } else if (f.split === 'tail' && h.upgrades?.split !== false) {
    if (!shots.slice(-5, -1).some((s) => s.scene === 'split')) issues.push(`${tag}: put a "split" shot in the 4 shots before the last.`);
  }

  // the ending
  if (f.ending === 'loop-question') {
    if (first.scene !== last.scene || (first.set || '') !== (last.set || '')) issues.push(`${tag}: end on the same scene as shot 1 (${first.scene}${first.set ? ` ${first.set}` : ''}), so it loops.`);
    if (!asks(last) || !/\?/.test(String(last.text))) issues.push(`${tag}: the last shot asks the viewer something only this video can ask.`);
  } else if (f.ending === 'split-answer') {
    if (last.scene !== 'split' || /\?/.test(String(last.text))) issues.push(`${tag}: end on the split with the answer, not a question ("RIGHT: DAY ${days}.").`);
  } else if (f.ending === 'emerge') {
    if (!WALKER.has(last.scene || 'street') || last.cam !== 'emerge' || Number(last.day ?? days) < days) issues.push(`${tag}: the last shot flies out of the chest onto the day-${days} street ("cam": "emerge").`);
  } else if (f.ending === 'punchline' || f.ending === 'verdict') {
    if (/\?/.test(String(last.text))) issues.push(`${tag}: end on a statement, not a question (${f.ending === 'verdict' ? '"MYTH: BUSTED."' : '"LIFT\'S BROKEN. / STILL FINE."'}).`);
    if (f.ending === 'verdict' && last.tone !== 'reward') issues.push(`${tag}: the verdict is tone "reward".`);
  }

  // how much of the video is inside the body
  const inside = shots.filter((s) => INSIDE.has(s.scene)).length / shots.length;
  const [imin, imax] = f.insideShare || [0, 1];
  if (inside < imin - 1e-9 || inside > imax + 1e-9) issues.push(`${tag}: ${Math.round(inside * 100)}% of shots are inside the body; keep ${Math.round(imin * 100)}-${Math.round(imax * 100)}%.`);

  // the length at this sound's tempo
  const [smin, smax] = table.variety?.seconds || [15, 25];
  const sec = secondsOf(brief, table);
  if (sec < smin || sec > smax) issues.push(`At ${bpmOf(brief, table)} BPM (sound "${sname}") the shots last ${sec.toFixed(1)} s; keep ${smin}-${smax} s (drop or add shots, or change "beats").`);
  const beat = 60 / bpmOf(brief, table);
  shots.forEach((s, i) => {
    if ((Number(s.beats) || 2) * beat > 1.8 + 1e-9) issues.push(`Shot ${i + 1} lasts ${((Number(s.beats) || 2) * beat).toFixed(2)} s at ${bpmOf(brief, table)} BPM: cut within 1.8 s.`);
  });
  return issues;
}

// The QA rules a format changes (tools/retention-rules.mjs checkLook, checkHabit, checkArc).
export function formatRules(brief, table = loadFormats()) {
  const f = formatOf(brief, table);
  return {
    name: formatName(brief, table),
    loop: f.ending === 'loop-question',
    endQuestion: f.ending === 'loop-question',
    split: f.split || 'tail',
    earlyReveal: Boolean(f.earlyReveal),
    pairs: f.order === 'pairs',
    insideRun: f.insideRun ?? 3,
    insideFirst: f.opening === 'inside-dive',
  };
}

// The pair for the next video: the sound and the format the log has not used for longest
// (ties go to the order in shotcraft/habit-formats.json, skipping the defaults' old pair).
export function pickNext(log = [], table = loadFormats()) {
  const lastUse = (key, name) => {
    for (let i = log.length - 1; i >= 0; i -= 1) if ((log[i][key] || table.defaults[key]) === name) return i;
    return -1;
  };
  const best = (key, names) => names.map((n, order) => ({ n, at: lastUse(key, n), order }))
    .sort((a, b) => a.at - b.at || a.order - b.order)[0].n;
  return { sound: best('sound', Object.keys(table.sounds)), format: best('format', Object.keys(table.formats)) };
}
