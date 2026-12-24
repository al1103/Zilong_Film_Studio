#!/usr/bin/env node
// stage-brief.mjs — code dàn cảnh cho phim lịch sử vẽ bằng code (look "page"), để model nào cũng ra cùng một tay nghề.
// Chủ repo 23/12: "khi chuyển sang model khác yếu hơn chỉ vẽ được code như deepseek ... làm sao chất lượng đầu ra cũng
// phải tốt". Model chỉ viết "story": lời kể, mỗi nhịp ở đâu, ai, chuyện gì xảy ra, thứ gì hiện lên. Toạ độ, cỡ nhân
// vật, động tác, máy quay, thời điểm và chữ do file này tính; model không phải nhìn khung hình.
//
//   node tools/stage-brief.mjs STORY.json OUT.json [--facts SOURCE.txt]
//
// Thoát 0: brief đã qua cổng. Thoát 1: in chỗ cần sửa trong STORY (cho người hoặc model sửa). Định dạng: docs/deepseek.md.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { storyProblems } from './brief-gate.mjs';
import { checkBriefRetention, checkStage, wordCount } from './retention-rules.mjs';
import { shotList } from './shot-list.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const readJson = (name) => JSON.parse(fs.readFileSync(path.join(HERE, 'comic-history', name), 'utf8'));
const OUTFIT_SOURCES = readJson('outfit-sources.json');
const SETTINGS = readJson('scene-styles.json').styles;

// The years each dress preset and set style was researched for, so a story cannot dress 1814 in Roman armour.
export const OUTFIT_YEARS = {
  'baroque-noble': [1600, 1715], 'baroque-soldier': [1600, 1715], 'tricorne-soldier': [1690, 1800], napoleonic: [1795, 1820],
  'kepi-soldier': [1850, 1915], ww1: [1914, 1918], 'clerk-1814': [1800, 1830], 'woman-1814': [1795, 1830], roman: [-500, 476],
  medieval: [900, 1450], viking: [790, 1100], king: [500, 1650], queen: [500, 1650], 'lady-1800s': [1800, 1900],
  'civilian-1800s': [1800, 1900], 'gentleman-1900s': [1880, 1930], tudor: [1485, 1610], ottoman: [1400, 1900], sailor: [1750, 1920],
  arctic: [-3000, 2100], 'hessian-grenadier': [1740, 1790], 'townsfolk-1518': [1480, 1580], 'townswoman-1518': [1480, 1580],
  gaul: [-400, 0], 'gaul-warrior': [-400, 0], 'gaul-woman': [-400, 0],
  'monk-benedictine': [600, 1540], 'townsman-1666': [1600, 1700], 'townswoman-1666': [1600, 1700], 'roman-civilian': [-500, 476],
};
export const SETTING_YEARS = {
  'colonial-1776': [1700, 1800], 'alsace-1500': [1400, 1650], 'england-1066': [900, 1450], rome: [-500, 476], 'gaul-52bc': [-200, 50],
  'constantinople-1453': [1300, 1500], 'london-1666': [1600, 1680], 'london-1814': [1790, 1840], 'belgium-1815': [1790, 1840],
};

// Drawn places. "dated" places show buildings or boats, so they need a researched setting style.
const prop = (kind, at, w, h, more = {}) => ({ kind, at, w, h, ...more });
const room = (sky, ground, props, more = {}) => ({ indoor: true, sky, ground, horizon: 0.62, props, ...more });
const open = (sky, ground, props, horizon = 0.55) => ({ sky, ground, horizon, props });
export const PLACES = {
  home: { panel: () => room([150, 112, 92], [112, 90, 72], [prop('window', [0.2, 0.36], 0.22, 0.12), prop('shelf', [0.86, 0.62], 0.2, 0.2), prop('tea', [0.5, 0.71], 0.3, 0.07)]) },
  office: { panel: () => room([206, 184, 150], [138, 108, 80], [prop('window', [0.24, 0.4], 0.26, 0.17), prop('shelf', [0.84, 0.64], 0.22, 0.24), prop('desk', [0.5, 0.73], 0.36, 0.1)], { setting: { interior: 'panels' } }) },
  hall: { panel: () => room([190, 176, 156], [124, 100, 78], [prop('window', [0.76, 0.4], 0.24, 0.16), prop('shelf', [0.14, 0.64], 0.2, 0.22), prop('desk', [0.5, 0.73], 0.44, 0.1)], { setting: { interior: 'panels' } }) },
  brewery: { dated: true, panel: (state) => room([170, 116, 96], [132, 108, 86], [prop('vat', [0.52, 0.715], 0.62, 0.47, state ? { [state]: true } : {})], { horizon: 0.66 }) },
  street: { dated: true, panel: (state, setting) => open([172, 176, 190], [126, 114, 104], setting === 'london-1666'
    // tall narrow houses crowding an alley
    ? [prop('house', [0.1, 0.63], 0.26, 0.24), prop('house', [0.37, 0.6], 0.22, 0.2), prop('house', [0.63, 0.6], 0.22, 0.21), prop('house', [0.9, 0.64], 0.26, 0.25)]
    : [prop('wall', [0.5, 0.535], 1.1, 0.2), prop('house', [0.14, 0.63], 0.27, 0.17), prop('house', [0.42, 0.6], 0.24, 0.14), prop('house', [0.86, 0.64], 0.28, 0.18)]) },
  field: { panel: () => open([180, 200, 214], [128, 146, 92], [prop('hill', [0.28, 0.56], 0.8, 0.14), prop('hill', [0.82, 0.56], 0.6, 0.1), prop('fence', [0.78, 0.66], 0.36, 0.05), prop('bush', [0.12, 0.68], 0.2, 0.06)]) },
  harbour: { dated: true, panel: () => open([168, 188, 205], [86, 120, 138], [prop('house', [0.12, 0.57], 0.22, 0.14), prop('ship', [0.66, 0.63], 0.46, 0.2), prop('boat', [0.3, 0.68], 0.26, 0.06)]) },
  camp: { dated: true, panel: () => open([190, 170, 150], [128, 120, 88], [prop('tent', [0.16, 0.62], 0.26, 0.13), prop('tent', [0.5, 0.59], 0.2, 0.1), prop('tent', [0.85, 0.63], 0.28, 0.14), prop('fire', [0.5, 0.7], 0.1, 0.06)]) },
  walls: { dated: true, panel: () => open([176, 186, 204], [132, 124, 96], [prop('wall', [0.5, 0.6], 1.1, 0.2), prop('tower', [0.17, 0.61], 0.2, 0.32), prop('tower', [0.85, 0.61], 0.2, 0.32)]) },
};
export const EFFECTS = ['none', 'water', 'burst', 'collapse', 'rain', 'fire', 'geese', 'fly', 'fall'];
export const MOODS = ['calm', 'worry', 'shock', 'happy', 'angry', 'sad'];
export const SHOWS = ['stamp', 'says', 'number', 'clock', 'letter', 'calendar'];
const MOOD_ACTS = { calm: ['stand', 'point'], worry: ['worry', 'shock'], shock: ['shock', 'point'], happy: ['cheer', 'stand'], angry: ['angry', 'point'], sad: ['slump', 'worry'] };
const LIMITS = { stamp: 18, says: 16, sub: 34, letterLine: 14, people: 3, shows: 4 };
const COATS = ['#8c6fa8', '#4f7a68', '#a8643c', '#3f5f8a', '#8a4a4a'];

const r1 = (x) => Math.round(x * 10) / 10;
export const beatSeconds = (beat) => Math.max(3, (wordCount(beat.narration) * 60) / 185 + 0.3);

// When a card's words are said, so it lands on them: the start of the sentence that carries its number or a key word.
export function saidAt(narration, show, seconds) {
  const sentences = String(narration).match(/[^.!?]+[.!?]*/g) || [String(narration)];
  const total = wordCount(narration) || 1;
  const keys = [show.value, show.text, show.sub].filter(Boolean).join(' ').toLowerCase().match(/\d+|[\p{L}]{4,}/gu) || [];
  let before = 0;
  for (const sentence of sentences) {
    const low = digits(sentence);
    if (keys.some((k) => low.includes(digits(k).trim()))) return (before / total) * seconds;
    before += wordCount(sentence);
  }
  return null;
}

function castSpec(member, index, seen) {
  const flat = { outfit: member.outfit };
  if (member.look === 'old') Object.assign(flat, { age: 'old', hairColour: '#8d857d' });
  if (member.look === 'child') Object.assign(flat, { hat: 'none' });
  if (seen > 0 && !['monk-benedictine', 'roman-civilian'].includes(member.outfit)) flat.coat = COATS[(index + seen) % COATS.length];
  if (Object.keys(flat).length > 1) flat.sources = OUTFIT_SOURCES[member.outfit]?.sources;   // a changed preset shows its sources
  return { flat };
}

// Slips code can put right without changing what the story says, so a model is not paid to rewrite the whole reply.
export function tidyStory(story) {
  const fixed = [];
  const out = structuredClone(story);
  const year = Number(out.year);
  const range = SETTING_YEARS[out.setting];
  if (out.setting && out.setting !== 'plain' && (!SETTINGS[out.setting] || (range && (year < range[0] || year > range[1])))) { fixed.push(`setting ${out.setting} does not fit ${year}: left out`); out.setting = ''; }
  const ids = new Set((out.cast || []).map((c) => c.id));
  (out.beats || []).forEach((beat, i) => {
    const n = `beat ${i + 1}`;
    if (!PLACES[beat.place]) { fixed.push(`${n}: there is no place "${beat.place}": hall`); beat.place = 'hall'; }   // a street is never swapped for a meadow
    if (beat.effect && !EFFECTS.includes(beat.effect)) beat.effect = 'none';
    const who = [...new Set(beat.who || [])].filter((id) => ids.has(id)).slice(0, LIMITS.people);
    if (who.length !== (beat.who || []).length) fixed.push(`${n}: "who" kept to ${who.join(', ') || 'nobody'}`);
    beat.who = who;
    const show = (beat.show || []).filter((s) => {
      const text = String(s.text || '');
      const ok = SHOWS.includes(s.kind)
        && !(s.kind === 'stamp' && (!text || text.length > LIMITS.stamp))
        && !(s.kind === 'says' && (!text || text.length > LIMITS.says || !who.length))
        && !(s.kind === 'number' && (!Number.isFinite(Number(s.value)) || Number(s.value) === 0))
        && !(s.kind === 'clock' && !/\d/.test(text));
      if (!ok) fixed.push(`${n}: dropped a ${s.kind} that a phone cannot show ("${text || s.value}")`);
      return ok;
    }).slice(0, LIMITS.shows);
    beat.show = show;
  });
  return { story: out, fixed };
}

export function openingTag(story) {
  const when = String(story.when || (story.year < 0 ? `${-story.year} BC` : story.year));
  const full = `${String(story.place).split(',')[0]}, ${when}`;
  return full.length <= 26 ? full : when;
}

// Dress the library does not have. Armour on a monk is a false picture that every other gate would pass.
const ARMOURED = ['medieval', 'viking', 'roman', 'gaul-warrior', 'ww1'];
const MONASTIC = /\b(monk|abbot)\b/i;
const UNARMED = /\b(monk|nun|abbot|abbess|priest|bishop|peasant|farmer|baker|merchant|scholar|child)\b/i;

// Buildings and ships are only drawn for a time and place somebody has researched. When there is none for the year,
// no rewrite by a model can help.
export function missingSet(story) {
  const year = Number(story.year);
  const researched = Object.values(SETTING_YEARS).some(([a, b]) => year >= a && year <= b);
  const dated = [...new Set((story.beats || []).map((b) => b.place).filter((p) => PLACES[p]?.dated))];
  return !researched && dated.length ? `No researched set for ${year} yet, and this story needs ${dated.join(', ')}. Research the time and add a style to tools/comic-history/scene-styles.json first.` : null;
}

// What is wrong with the story itself, in words a model can act on.
export function storyInputProblems(story) {
  const issues = [];
  const year = Number(story.year);
  if (!Number.isFinite(year) || !story.place) issues.push('story needs "year" (a number) and "place".');
  if (story.setting && story.setting !== 'plain') {
    if (!SETTINGS[story.setting]) issues.push(`"setting" ${story.setting} does not exist. Use one of: ${Object.keys(SETTINGS).join(', ')}, or leave it "".`);
    else if (SETTING_YEARS[story.setting] && (year < SETTING_YEARS[story.setting][0] || year > SETTING_YEARS[story.setting][1])) issues.push(`"setting" ${story.setting} is for ${SETTING_YEARS[story.setting].join('..')}, not ${year}.`);
  }
  const cast = story.cast || [];
  if (!cast.length) issues.push('"cast" is empty: give 2 to 6 people.');
  const ids = new Set(cast.map((c) => c.id));
  for (const c of cast) {
    const years = OUTFIT_YEARS[c.outfit];
    const fits = Object.entries(OUTFIT_YEARS).filter(([, [a, b]]) => year >= a && year <= b).map(([k]) => k);
    if (!years || !OUTFIT_SOURCES[c.outfit]) issues.push(`cast "${c.id}": outfit "${c.outfit}" does not exist. For ${year} use: ${fits.join(', ') || 'none (this year has no researched dress yet)'}.`);
    else if (year < years[0] || year > years[1]) issues.push(`cast "${c.id}": outfit ${c.outfit} is for ${years.join('..')}, not ${year}. Use: ${fits.join(', ')}.`);
  }
  for (const c of cast) {
    if (ARMOURED.includes(c.outfit) && UNARMED.test(`${c.role} ${c.name}`)) issues.push(`cast "${c.id}" (${c.role || c.name}): there is no dress for this person yet; ${c.outfit} is armour.`);
  }
  for (const c of cast) {
    if (MONASTIC.test(`${c.role} ${c.name}`) && c.outfit !== 'monk-benedictine') issues.push(`cast "${c.id}" (${c.role || c.name}): a monk wears outfit "monk-benedictine".`);
  }
  const places = Object.entries(PLACES).filter(([, p]) => !p.dated || (story.setting && story.setting !== 'plain')).map(([k]) => k);
  (story.beats || []).forEach((beat, i) => {
    const n = `beat ${i + 1}`;
    if (!beat.narration) issues.push(`${n} needs "narration".`);
    if (!places.includes(beat.place)) issues.push(`${n}: "place" must be one of ${places.join(', ')}.`);
    if (beat.effect && !EFFECTS.includes(beat.effect)) issues.push(`${n}: "effect" must be one of ${EFFECTS.join(', ')}.`);
    for (const id of beat.who || []) if (!ids.has(id)) issues.push(`${n}: "who" has "${id}", which is not in cast.`);
    if ((beat.who || []).length > LIMITS.people) issues.push(`${n}: at most ${LIMITS.people} people in one shot.`);
    if ((beat.show || []).length > LIMITS.shows) issues.push(`${n}: at most ${LIMITS.shows} "show" items.`);
    for (const s of beat.show || []) {
      if (!SHOWS.includes(s.kind)) issues.push(`${n}: show "kind" must be one of ${SHOWS.join(', ')}.`);
      if (s.kind === 'stamp' && String(s.text || '').length > LIMITS.stamp) issues.push(`${n}: stamp "${s.text}" is over ${LIMITS.stamp} letters; a phone cannot read it.`);
      if (s.kind === 'says' && String(s.text || '').length > LIMITS.says) issues.push(`${n}: bubble "${s.text}" is over ${LIMITS.says} letters.`);
      if (s.kind === 'says' && !(beat.who || []).length) issues.push(`${n}: a "says" bubble needs a person in "who".`);
      if (s.kind === 'number' && !Number.isFinite(Number(s.value))) issues.push(`${n}: show number needs a numeric "value".`);
    }
  });
  if ((story.beats || []).length < 5) issues.push('Give 6 to 8 beats.');
  return issues;
}

// The close-up objects a history Short needs (checkStage), taken only from what the narration itself says.
function closeUpFrom(beat) {
  const text = beat.narration || '';
  const clock = text.match(/\b\d{1,2}[:.]\d{2}\b/);
  if (clock) return { kind: 'clock', text: clock[0].replace('.', ':') };
  const big = text.match(/\b\d{1,3}(,\d{3})+\b|\b\d{2,}\b/);
  if (big && !/^1[0-9]{3}$|^20[0-9]{2}$/.test(big[0])) return { kind: 'number', value: Number(big[0].replace(/,/g, '')), sub: beat.title || '' };
  if (/\b(note|letter)\b/i.test(text)) return { kind: 'letter', text: beat.title || 'A note' };
  return null;
}

// "September 2, 1666" or "2 September" -> "September/2": the header takes one word.
export function calendarLeaf(text = '') {
  const month = String(text).match(/January|February|March|April|May|June|July|August|September|October|November|December|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday/i)?.[0];
  const day = String(text).match(/\b([12]?\d|3[01])\b/)?.[0];
  if (month && day) return `${month}/${day}`;
  const year = String(text).match(/\b\d{3,4}\b/)?.[0];
  if (year) return `Year/${year}`;
  return String(text).slice(0, 10);
}

function letterLines(text) {
  const out = [''];
  for (const word of String(text).split(/[\s/]+/).filter(Boolean)) {
    if (`${out.at(-1)} ${word}`.trim().length > LIMITS.letterLine) out.push(word);
    else out[out.length - 1] = `${out.at(-1)} ${word}`.trim();
  }
  return out.filter(Boolean).slice(0, 3).join('/');
}

export function stageBrief(story) {
  const problems = storyInputProblems(story);
  if (problems.length) return { brief: null, problems };
  const beats = story.beats.map((b) => ({ ...b, who: [...(b.who || [])], show: [...(b.show || [])], effect: b.effect || 'none' }));

  // Two close-ups at least, and every beat shows one thing, without inventing anything.
  let closeUps = beats.flatMap((b) => b.show).filter((s) => ['number', 'clock', 'letter', 'calendar'].includes(s.kind)).length;
  for (const beat of beats) {
    if (closeUps >= 2) break;
    if (beat.show.length >= LIMITS.shows || beat.show.some((s) => ['number', 'clock', 'letter', 'calendar'].includes(s.kind))) continue;
    const found = closeUpFrom(beat);
    if (found) { beat.show.push(found); closeUps += 1; }
  }
  for (const beat of beats) if (!beat.show.length && beat.title && beat.title.length <= LIMITS.stamp) beat.show.push({ kind: 'stamp', text: beat.title });

  // Sides (colours) and the drawn people.
  const cast = {};
  const sides = {};
  const worn = {};
  story.cast.forEach((member, i) => {
    const letter = 'ABCD'[i % 4];
    const puppet = castSpec(member, i, worn[member.outfit] || 0);
    worn[member.outfit] = (worn[member.outfit] || 0) + 1;
    sides[letter] ||= { name: member.role || member.name, instrument: i % 2 ? 'horn' : 'drum', puppet: { flat: { outfit: member.outfit } } };
    cast[member.id] = { side: letter, name: member.name, puppet };
  });
  const isChild = new Set(story.cast.filter((c) => c.look === 'child').map((c) => c.id));

  // One panel a beat: whoever stood there and whatever card landed there never shows up again in a later shot.
  const panels = [];
  const burstAt = beats.findIndex((b) => b.place === 'brewery' && b.effect === 'burst');
  const panelFor = (place, i) => {
    const id = `${place}-${i + 1}`;
    const state = place !== 'brewery' || burstAt < 0 ? undefined : i < burstAt ? 'slipped' : 'burst';   // the vat stays broken
    panels.push({ id, kind: 'scene', ...PLACES[place].panel(state, story.setting) });
    return id;
  };

  let lastPlace = '';
  let lastPeople = [];
  let lastShot = null;
  // The first stamp is the opening card itself, so it is not printed twice.
  const opening = beats[0].show.find((s) => s.kind === 'stamp');
  const hookText = opening?.text || beats[0].title;
  if (opening) beats[0].show = beats[0].show.filter((s) => s !== opening);

  for (const beat of beats) {
    if (beat.role !== 'twist' || ['water', 'burst', 'collapse', 'geese', 'fire'].includes(beat.effect)) continue;
    if (beat.show.at(-1)?.kind === 'stamp' || !beat.title || beat.title.length > LIMITS.stamp) continue;
    if (beat.show.length >= LIMITS.shows) beat.show.pop();
    beat.show.push({ kind: 'stamp', text: beat.title, last: true });
  }

  const out = beats.map((beat, i) => {
    const seconds = beatSeconds(beat);
    const first = i === 0;
    const twist = beat.role === 'twist';
    const payoff = beat.role === 'payoff' || i === beats.length - 1;
    const panel = panelFor(beat.place, i);
    const events = [];
    const flood = beat.effect === 'water';
    let who = beat.who.length || flood ? beat.who : [story.cast[0].id];
    if (flood) who = who.slice(0, 1);                           // nobody is drawn in the water: at most one runs off

    // People: fixed places by head count, big enough to read a face, always doing something.
    const xs = [[0.3], [0.27, 0.74], [0.18, 0.5, 0.82]][Math.max(0, who.length - 1)] || [];
    const acts = MOOD_ACTS[beat.mood] || MOOD_ACTS[first ? 'shock' : twist ? 'shock' : payoff ? 'sad' : 'calm'];
    who.forEach((id, k) => {
      const x = xs[k];
      const size = Math.round((who.length >= 3 ? 560 : 660) * (isChild.has(id) ? 0.66 : 1));
      const face = x < 0.5 ? 'right' : 'left';
      const partner = who.length > 1 ? [xs[(k + 1) % who.length], 0.62] : [x < 0.5 ? 0.72 : 0.28, 0.55];
      const then = [{ at: r1(seconds * (0.45 + 0.1 * k)), act: k ? (acts[1] === 'point' ? 'shrug' : 'worry') : acts[1], target: partner }];
      const e = { do: 'puppet', who: id, where: [x, 0.89], at: first ? -1 : 0, act: k ? 'stand' : acts[0], face, enter: 'none', size, then };
      if (acts[0] === 'point' && !k) e.target = partner;
      // Someone new walks in; in a disaster they run out before it reaches them.
      if (!first && lastPlace !== beat.place && !lastPeople.includes(id) && beat.effect === 'none') {
        e.where = [x < 0.5 ? -0.12 : 1.12, 0.89];
        e.move = [{ at: 0, to: [x, 0.89], dur: 0.9 }];
      }
      if (flood || (beat.effect === 'burst' && k === 0)) {
        e.act = 'shock';
        e.face = 'left';
        e.move = [{ at: 0.8, to: [-0.35, 0.9], dur: 1.3 }];
        e.then = [{ at: 0.8, act: 'run' }];
      } else if (twist && !e.move && k === 0) e.move = [{ at: r1(seconds * 0.3), to: [x < 0.5 ? x + 0.16 : x - 0.16, 0.89], dur: 0.9 }];
      events.push(e);
    });

    // A flight and a fall: the first person leaves the ground, on wings.
    const airborne = ['fly', 'fall'].includes(beat.effect) && events.find((e) => e.do === 'puppet');
    if (airborne && beat.effect === 'fly') {
      Object.assign(airborne, { where: [0.26, 0.6], size: 420, act: 'cheer', then: [{ at: r1(seconds * 0.6), act: 'shock' }], wings: true,
        move: [{ at: 0.5, to: [0.5, 0.54], dur: 1.2 }, { at: 1.7, to: [0.72, 0.63], dur: r1(Math.max(1, seconds - 2.2)) }] });
      delete airborne.target;
    } else if (airborne) {
      Object.assign(airborne, { where: [0.42, 0.45], size: 480, act: 'shock', then: [{ at: 1.3, act: 'slump' }], wings: true,
        move: [{ at: 0.4, to: [0.56, 0.89], dur: 0.8 }] });
      delete airborne.target;
    }
    if (beat.effect === 'geese') events.push({ do: 'geese', where: [0.5, 0.69], at: 0.2, n: 4, alarm: twist || beat.mood === 'shock' });
    // Over water the fire stays on the far bank, at the foot of the buildings.
    if (beat.effect === 'fire') events.push({ do: 'blaze', where: [0.5, beat.place === 'harbour' ? 0.572 : 0.6], at: 0, ...(beat.place === 'harbour' ? { h: 0.11 } : {}) });

    // The disaster itself.
    if (beat.effect === 'water') events.push({ do: 'spray', where: [0.85, 0.52], at: 0, dur: 0.9, power: 1.4 }, { do: 'surge', level: 0.66, from: 'right', crest: 0.22, dur: 2, at: who.length ? 1.2 : 0.1, debris: 24, shake: 16 });
    if (beat.effect === 'burst') events.push({ do: 'spray', where: [0.53, 0.52], at: 0, dur: Math.min(3.6, r1(seconds)), power: 1.3 },
      { do: 'breach', where: [0.17, 0.43], at: r1(Math.min(seconds - 0.8, 2.6)), shake: 20 });    // the wall beside it gives way
    const indoors = !!PLACES[beat.place].panel().indoor;
    if (beat.effect === 'collapse') events.push({ do: 'breach', where: [0.2, indoors ? 0.44 : 0.56], at: 0.6, shake: 20, ...(indoors ? {} : { hole: false }) });
    if (beat.effect === 'rain') events.push({ do: 'rain', at: 0 });

    // Cards: one at a time, each on the words that say it.
    const timed = beat.show.map((s, k) => ({ s, at: s.last ? seconds - 1.8 : saidAt(beat.narration, s, seconds) ?? (seconds * (k + 0.15)) / beat.show.length }))
      .sort((a, b) => a.at - b.at);
    let previous = -9;
    for (const item of timed) {
      item.at = r1(Math.max(first ? 1.2 : 0.2, previous + 1.4, item.at));
      previous = item.at;
    }
    const cards = timed.filter((item) => item.at <= seconds - 0.8);
    cards.forEach(({ s, at }, k) => {
      const next = cards[k + 1];
      const until = next ? { until: r1(next.at - 0.15) } : {};
      const busyLeft = who.length === 1;
      const side = [busyLeft ? 0.66 : 0.5, busyLeft ? 0.36 : 0.3];
      if (s.kind === 'stamp') {
        const length = String(s.text).length;
        events.push({ do: 'stamp', text: s.text, where: [0.5, beat.effect === 'fly' ? 0.2 : 0.28], at, size: length <= 7 ? 120 : length <= 14 ? 96 : 80, ...(twist ? { shake: 16 } : {}), ...until });
      } else if (s.kind === 'says') {
        events.push({ do: 'bubble', who: s.who && who.includes(s.who) ? s.who : who.at(-1), text: String(s.text).toUpperCase(), at, ...until });
      } else if (s.kind === 'number') {
        const value = Number(s.value);
        events.push({ do: 'counter', from: value, to: value, ...(s.prefix ? { prefix: s.prefix } : {}), ...(s.suffix ? { suffix: s.suffix } : {}), sub: String(s.sub || beat.title || '').slice(0, LIMITS.sub), where: [0.5, beat.effect === 'fly' ? 0.2 : 0.29], at, count: 0.6, ...until });
      } else {
        const text = s.kind === 'letter' ? letterLines(s.text || 'A note') : s.kind === 'calendar' ? calendarLeaf(s.text) : String(s.text || '');
        events.push({ do: 'prop', object: s.kind, text, where: side, size: s.kind === 'letter' ? 440 : 310, at, ...until });
      }
    });

    if (first) events.push({ do: 'tag', text: openingTag(story), at: 0.3, until: r1(Math.min(seconds, 3.6)) });
    // A turn with no disaster still has to break something on screen: its stamp tears apart.
    if (twist && !['water', 'burst', 'collapse', 'geese', 'fire'].includes(beat.effect)) {
      const stamp = events.filter((e) => e.do === 'stamp').at(-1);
      if (stamp) { stamp.id = `turn${i}`; events.push({ do: 'tear', target: stamp.id, at: r1(Math.min(seconds - 0.6, stamp.at + 1.1)) }); delete stamp.until; }
    }
    // Nothing new for more than about 3.5 s: a face reacts.
    const staying = events.filter((e) => e.do === 'puppet' && !e.then.some((a) => a.act === 'run')).map((e) => e.who);
    if (!flood) {
      for (let guard = 0; guard < 6; guard += 1) {
        const times = [0, ...events.map((e) => e.at).filter((t) => t >= 0 && t < seconds), seconds].sort((a, b) => a - b);
        const k = times.findIndex((t, n) => n > 0 && t - times[n - 1] > 3.4);
        if (k < 0) break;
        const at = r1(Math.min(times[k] - 0.8, times[k - 1] + 2.6));
        for (const card of events) {                      // the reaction takes the screen: no bubble over a card
          if (['stamp', 'bubble', 'counter', 'prop'].includes(card.do) && card.at < at && (card.until ?? Infinity) > at && !card.id) card.until = r1(at - 0.1);
        }
        const following = Math.min(...events.filter((e) => ['stamp', 'bubble', 'counter', 'prop'].includes(e.do) && e.at > at).map((e) => e.at - 0.1), at + 1);
        const ready = staying.filter((id) => at > 1.2 || !events.some((e) => e.do === 'puppet' && e.who === id && e.move));   // not while walking in
        if (ready.length) events.push({ do: 'bubble', who: ready[0], text: guard % 2 ? '!' : '?', at, until: r1(following) });
        else events.push({ do: 'spray', where: [0.53, 0.52], at, dur: 0.8, power: 0.8 });
      }
    }

    const hard = first || twist || beat.effect !== 'none';
    const zoom = i % 2 ? [1.04, 1.14] : [1.0, 1.1];
    const shots = shotList({ i, total: beats.length, role: beat.role, effect: beat.effect, seconds, events, previous: lastShot });
    lastShot = shots.at(-1);
    lastPlace = beat.place;
    lastPeople = who;
    return {
      role: beat.role,
      title: beat.title,
      narration: beat.narration,
      ...(beat.ask ? { ask: beat.ask } : {}),
      ...(i && beat.link ? { link: beat.link } : {}),
      camera: { panel, enter: hard ? 'punch' : payoff ? 'slide' : 'cut', zoom, focus: [[0.5, 0.53], [0.5, i % 2 ? 0.57 : 0.55]], shots },
      events,
    };
  });

  const sources = (story.sources || []).filter(Boolean);
  const description = String(story.publish?.description || story.premise || story.title).replace(/\n*Sources:.*$/s, '');
  const brief = {
    name: story.name,
    title: story.title,
    genre: 'history',
    style: 'comic-history',
    stagedBy: 'stage-brief',
    brief: { rhythm: 'vo', format: '9:16', orientation: 'vertical', style: 'comic-history', shot: 1 },
    premise: story.premise,
    shape: story.shape,
    spine: story.spine,
    comic: {
      look: 'page',
      setting: { style: story.setting || 'plain' },
      legend: false,
      ...(hookText ? { hook: { text: hookText, until: 1.3, y: 0.2 } } : {}),
      sides,
      cast,
      credits: 'Faces are not portraits; the rooms and any wording on objects are drawn, not recorded.',
      ending: { do: 'pullback', at: -0.2, hold: 0.5 },
      music: 'mystery',
      panels,
    },
    beats: out,
    publish: { ...story.publish, description: sources.length ? `${description}\n\nSources: ${sources.join('; ')}.` : description },
    series: { kind: 'curiosity', era: story.year < 1500 ? 'ancient' : story.year < 1900 ? 'modern' : 'contemporary', subject: story.place, lang: 'en' },
  };
  return { brief, problems: [] };
}

// Numbers and names a model that cannot browse must not invent: each has to stand in the source text.
const UNITS = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve', 'thirteen', 'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen'];
const TENS = ['twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety'];
export function digits(text = '') {
  let out = ` ${String(text).toLowerCase()} `.replace(/(\d),(?=\d{3})/g, '$1').replace(/(\d{1,2})\.(\d{2})\b(?=\s*(a\.?m|p\.?m|o'clock))/g, '$1:$2');
  out = out.replace(new RegExp(`\\b(${TENS.join('|')})[- ](${UNITS.slice(1, 10).join('|')})\\b`, 'g'), (_, t, u) => String((TENS.indexOf(t) + 2) * 10 + UNITS.indexOf(u)));
  out = out.replace(new RegExp(`\\b(${TENS.join('|')})\\b`, 'g'), (_, t) => String((TENS.indexOf(t) + 2) * 10));
  out = out.replace(new RegExp(`\\b(${UNITS.slice(2).join('|')})\\b`, 'g'), (_, u) => String(UNITS.indexOf(u)));
  // "two hundred and twenty" is 220, "1 a.m." is 1:00.
  out = out.replace(/\b(\d{1,2}) hundred(?: and)? (\d{1,2})\b/g, (_, h, rest) => String(Number(h) * 100 + Number(rest)));
  out = out.replace(/\b(\d{1,2}) ?(?:a\.?m\b\.?|p\.?m\b\.?|o'clock)/g, '$1:00').replace(/(\d:\d\d) ?(?:a\.?m\b\.?|p\.?m\b\.?)/g, '$1');
  // "a million" and 1,000,000 are the same figure; so are "3 thousand" and 3,000.
  const SCALE = { hundred: 1e2, thousand: 1e3, million: 1e6, billion: 1e9 };
  return out.replace(/\b(a|one|\d+(?:\.\d+)?)[ -](hundred|thousand|million|billion)\b/g, (_, n, scale) => String(Math.round((Number(n) || 1) * SCALE[scale])));
}
const NUMBER = /\d+(?::\d\d)?|\b(?:hundred|thousand|million|billion)s?\b/g;
const numbersOf = (text) => (digits(text).match(NUMBER) || []).map((n) => n.replace(/s$/, ''));

export function factProblems(brief, sourceText) {
  const source = digits(sourceText);
  const have = new Set(numbersOf(sourceText));
  const shown = brief.beats.flatMap((b, i) => [
    [i, b.narration], [i, b.title],
    ...(b.events || []).map((e) => [i, e.do === 'counter' ? String(e.to) : ['stamp', 'prop', 'tag'].includes(e.do) ? e.text : '']),
  ]);
  const extra = [brief.title, brief.premise, brief.publish?.title, ...(brief.publish?.thumbnails || []).map((t) => t.text), String(brief.publish?.description || '').split('\nSources:')[0]];
  const issues = new Set();
  for (const [i, text] of [...shown, ...extra.map((t) => [-1, t])]) {
    for (const n of numbersOf(text || '')) {
      if (!have.has(n)) issues.add(`${i < 0 ? 'title or description' : `beat ${i + 1}`}: the number "${n}" is not in the source. Use only numbers the source states, or leave it out.`);
    }
  }
  brief.beats.forEach((beat, i) => {
    for (const sentence of String(beat.narration).split(/(?<=[.!?])\s+/)) {
      for (const [, name] of sentence.slice(1).matchAll(/(?<=\s)([A-Z][a-z]{2,})/g)) {
        if (!source.includes(digits(name).trim())) issues.add(`beat ${i + 1}: the name "${name}" is not in the source.`);
      }
    }
  });
  return [...issues];
}

// Everything a staged brief must pass before anything is drawn.
export function stagedProblems(brief, sourceText) {
  return [...checkBriefRetention(brief), ...storyProblems(brief), ...checkStage(brief), ...(sourceText ? factProblems(brief, sourceText) : [])];
}

function main(argv) {
  const args = argv.slice(2);
  const at = args.indexOf('--facts');
  const facts = at >= 0 ? args.splice(at, 2)[1] : undefined;
  if (args.length !== 2) {
    console.error('Dùng: node tools/stage-brief.mjs STORY.json OUT.json [--facts SOURCE.txt]');
    return 2;
  }
  const story = JSON.parse(fs.readFileSync(args[0], 'utf8'));
  const { brief, problems } = stageBrief(story);
  const all = brief ? stagedProblems(brief, facts && fs.readFileSync(facts, 'utf8')) : problems;
  if (brief) fs.writeFileSync(args[1], `${JSON.stringify(brief, null, 1)}\n`);
  if (!all.length) { console.error(`[stage] đạt: ${args[1]}`); return 0; }
  console.error(`[stage] TRƯỢT, sửa trong story:\n${all.map((p) => `  - ${p}`).join('\n')}`);
  return 1;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try { process.exitCode = main(process.argv); } catch (error) { console.error(`[stage] không chạy được: ${error.message}`); process.exitCode = 2; }
}
