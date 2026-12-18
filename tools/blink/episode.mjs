#!/usr/bin/env node
// episode.mjs — the English kids' story channel "Every Time I BLINK, I Get 1 Year OLDER!" (docs/blink.md).
//
// One mechanic: every time Toby blinks he gets one year older. The age is always on screen three ways:
// the right-edge age ruler HUD (9/16/25/40/70/100, red marker), the wrist counter insert with its line
// "Age: ten." and the world around him (a scale shot: the table gets low, he outgrows Pip, Mom, Dad).
//
// This tool checks a chapter brief (examples/blink/*.json) and times it:
//   - the first blink lands inside the first 15 s; chapter 1 blinks 3 times in its first 60 s;
//   - every blink adds exactly one year, shows the hero in frame and draws "BLINK!";
//   - every blink is followed, within 3 shots, by the wrist counter insert + its "Age: <words>." line
//     and by a scale shot (cam.size "low" or a shot with `compare`);
//   - all four shot sizes (face, mid, wide, prop), ~3 s per image, no shot over 5.5 s;
//   - one hidden gold letter of YOUNG on screen >= 1.5 s, at one of the set's letter places (blink.letter.place,
//     shotcraft/blink-sets/<set>.json letterPlaces; the default place when left out); a cliffhanger into the next chapter;
//   - English lines with a known speaker (caption colour), kid-safe words, nothing from the avoid list;
//   - the repo's story rules on the beats (checkBriefRetention + checkArc): consecutive lines with the same
//     `beat` form one beat; its first line may tag `role` (hook/twist/payoff), `story` (proof/human) and
//     `tone` (pain/mechanism/reward) for the arc.
// It writes a timeline with `ages` (the counter over time) and the age look per shot (height, hair,
// beard, glasses, stoop, cane, palette) for the renderer, captions and sound.
//
// Timing reuses the shared blocky planner (tools/blocky/timeline.mjs): for English a token is a word,
// so `wordsPerSecond` is passed as the planner's rate. Write numbers as words ("Age: ten.").
//
// Usage: node tools/blink/episode.mjs brief.json [--write timeline.json] [--beats beats.md]
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { planTimeline as planShared, plain, tokens } from '../blocky/timeline.mjs';
import { checkArc, checkBriefRetention } from '../retention-rules.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
export const DEFAULTS = {
  wordsPerSecond: 2.2, pause: 0.9, sentencePause: 0.3, lead: 0.1, tail: 0.8, blinkHold: 1.0, cardTime: 2.2,
  chapterDuration: [45, 90], firstTrigger: 15, firstMinuteTriggers: 3, followShots: 3,
  shotAvg: [2.0, 4.0], shotHardMax: 5.5, letterMin: 1.5, blinkTime: 0.35, captionWords: [1, 5],
  kitNotes: [3, 160],
};
// romance stays out ("girlfriend", "boyfriend", "dating"); plain "date" is allowed (a calendar date, picture-day date)
export const UNSAFE = ['kill', 'dead', 'die', 'blood', 'gun', 'knife', 'stupid', 'idiot', 'shut up', 'hate you', 'fat', 'girlfriend', 'boyfriend', 'dating'];
export const SIZE_KIND = { close: 'face', xclose: 'face', mid: 'mid', wide: 'wide', low: 'wide', prop: 'prop' };
const MOVES = ['push', 'pull', 'still', 'drift', 'crane-up', 'crane-down', 'shake'];
const ONES = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve',
  'thirteen', 'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen'];
const TENS = ['', '', 'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety'];

/** 9 -> "nine", 42 -> "forty-two", 100 -> "one hundred". */
export function numberWords(n) {
  if (n < 20) return ONES[n];
  if (n < 100) return TENS[Math.floor(n / 10)] + (n % 10 ? `-${ONES[n % 10]}` : '');
  if (n === 100) return 'one hundred';
  return `${ONES[Math.floor(n / 100)]} hundred${n % 100 ? ` and ${numberWords(n % 100)}` : ''}`;
}

export function config() {
  try {
    const c = JSON.parse(fs.readFileSync(path.join(ROOT, 'opuscraft.config.json'), 'utf8')).blink || {};
    return { ...DEFAULTS, ...c };
  } catch {
    return { ...DEFAULTS };
  }
}

export function loadBible() {
  const bible = JSON.parse(fs.readFileSync(path.join(ROOT, 'shotcraft/blink-bible.json'), 'utf8'));
  // the season's other rooms (shotcraft/blink-sets/<set>.json) and the hand/head props (blink-props.json)
  const dir = path.join(ROOT, 'shotcraft/blink-sets');
  bible.setPlaces = { kitchen: Object.keys(bible.places) };
  if (fs.existsSync(dir)) {
    for (const f of fs.readdirSync(dir).filter((x) => x.endsWith('.json')).sort()) {
      const d = JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
      bible.setPlaces[d.set] = [...new Set([...(bible.setPlaces[d.set] || []), ...Object.keys(d.places || {})])];   // kitchen.json adds setfx only
      bible.setFx = { ...(bible.setFx || {}), [d.set]: d.setfx || [] };
      bible.letterPlaces = { ...(bible.letterPlaces || {}), [d.set]: d.letterPlaces || {} };   // blink.letter.place
      for (const [k, v] of Object.entries(d.places || {})) bible.places[k] = { ...v, set: d.set };
    }
  }
  const pf = path.join(ROOT, 'shotcraft/blink-props.json');
  bible.handProps = fs.existsSync(pf) ? Object.keys(JSON.parse(fs.readFileSync(pf, 'utf8')).props) : [];
  const sf = path.join(ROOT, 'shotcraft/blink-season.json');
  bible.season = fs.existsSync(sf) ? JSON.parse(fs.readFileSync(sf, 'utf8')).chapters : [];
  return bible;
}

/** blink.letter.place -> the set's letterPlaces key: a key, a place's camera place, or the default's aliases
 * (chapters written before letter places named the default by its place, e.g. "counter-top", "living-sofa"). */
export function letterPlaceKey(room, name, bible = loadBible()) {
  const spots = bible.letterPlaces?.[room] || {};
  if (name == null) return null;
  if (spots[name]) return name;
  return Object.keys(spots).find((k) => spots[k].place === name || (spots[k].aliases || []).includes(name)) ?? null;
}

/** The names a shot's "sfx" may use: the keys of SHOT_SFX in tools/blink/audio.py (read from the file, one list). */
export function shotSfxNames() {
  const src = fs.readFileSync(path.join(ROOT, 'tools/blink/audio.py'), 'utf8');
  const m = src.match(/^SHOT_SFX = \{([\s\S]*?)^\}/m);
  return m ? [...m[1].matchAll(/'([a-z0-9-]+)':\s*\(/g)].map((x) => x[1]) : [];
}

/** Problems with one shot's "sfx": a name, {kind, at, gain}, or a list of them; at = seconds into the shot. */
export function checkShotSfx(s, names = shotSfxNames()) {
  if (s.sfx == null) return [];
  const errors = [];
  const list = Array.isArray(s.sfx) ? s.sfx : [s.sfx];
  const d = s.end != null && s.start != null ? s.end - s.start : null;
  list.forEach((e, i) => {
    const where = list.length > 1 ? `sfx[${i}]` : 'sfx';
    const kind = typeof e === 'string' ? e : e && typeof e === 'object' ? e.kind : undefined;
    if (typeof kind !== 'string') { errors.push(`${where} must be a sound name or {"kind", "at", "gain"}`); return; }
    if (!names.includes(kind)) errors.push(`${where} "${kind}" is not a sound in tools/blink/audio.py SHOT_SFX (${names.join(', ')})`);
    if (typeof e === 'object') {
      for (const k of Object.keys(e)) if (!['kind', 'at', 'gain'].includes(k)) errors.push(`${where}: unknown key "${k}" (kind, at, gain)`);
      if (e.at != null && (typeof e.at !== 'number' || e.at < 0)) errors.push(`${where}.at must be seconds into the shot (>= 0)`);
      else if (e.at != null && d != null && e.at > d) errors.push(`${where}.at ${e.at} s is past the end of the shot (${d.toFixed(2)} s)`);
      if (e.gain != null && (typeof e.gain !== 'number' || e.gain <= 0 || e.gain > 2)) errors.push(`${where}.gain must be a number in (0, 2]`);
    }
  });
  return errors;
}

export const FX_KINDS = ['flash', 'confetti', 'dust', 'pepper', 'bubbles', 'chalk', 'smoke', 'popcorn', 'feathers', 'papers', 'burst', 'steam', 'leaves', 'snow', 'sparkle'];

const lowerEn = (s) => s.toLowerCase();
const r3 = (x) => Math.round(x * 1000) / 1000;
const mix = (a, b, k) => (Array.isArray(a) ? a.map((v, i) => r3(v + (b[i] - v) * k)) : r3(a + (b - a) * k));

/** How the hero looks at an age: continuous height/stoop/voice, stepped hair/beard/glasses/cane, set palette. */
export function ageLook(age, bible = loadBible()) {
  const keys = bible.ages.keys;
  let i = keys.findIndex((k) => k.age > age);
  if (i === -1) i = keys.length;
  const a = keys[Math.max(0, i - 1)];
  const b = keys[Math.min(keys.length - 1, i)];
  const k = b.age === a.age ? 0 : (age - a.age) / (b.age - a.age);
  const pk = bible.ages.palette.keys;
  let j = pk.findIndex((p) => p.age > age);
  if (j === -1) j = pk.length;
  const pa = pk[Math.max(0, j - 1)];
  const pb = pk[Math.min(pk.length - 1, j)];
  const q = pb.age === pa.age ? 0 : (age - pa.age) / (pb.age - pa.age);
  return {
    age, cm: Math.round(mix(a.cm, b.cm, k)), stoop: mix(a.stoop, b.stoop, k), voice: mix(a.voice, b.voice, k),
    hair: a.hair, hairColor: bible.ages.hairColors[a.hair], beard: a.beard, glasses: a.glasses, cane: a.cane,
    mood: q < 0.5 ? pa.mood : pb.mood, tint: mix(pa.tint, pb.tint, q), light: mix(pa.light, pb.light, q),
  };
}

/** The counter over time: {open, events: [{t, from, to, shot}]} from shot.blink. */
export function ageEvents(brief, shots, bible, cfg = config()) {
  let a = brief.blink?.start ?? bible.series.counter.start;
  const open = a;
  const events = [];
  for (const s of shots) {
    if (s.set != null) { events.push({ t: s.start, from: a, to: s.set, instant: true, shot: s.id }); a = s.set; }
    if (s.blink) {
      const t = s.start + (s.end - s.start) * (s.blink.at ?? 0.5);
      events.push({ t: r3(t), from: a, to: s.blink.to, dur: cfg.blinkTime, shot: s.id });
      a = s.blink.to;
    }
  }
  return { open, events };
}

export function ageAt(A, t) {
  let a = A.open;
  for (const e of A.events) {
    if (t < e.t) break;
    a = e.instant || t >= e.t + (e.dur || 0) ? e.to : e.from;
  }
  return a;
}

export function planTimeline(brief, cfg = config(), bible = loadBible()) {
  // a line whose shot blinks holds a beat longer so the blink, the puff and BLINK! read
  const timed = {
    ...brief,
    lines: brief.lines.map((l) => (l.shots.some((s) => s.blink) ? { ...l, hold: (l.hold || 0) + cfg.blinkHold } : l)),
  };
  const tl = planShared(timed, { ...cfg, syllablesPerSecond: cfg.wordsPerSecond });
  tl.ages = ageEvents(brief, tl.shots, bible, cfg);
  for (const s of tl.shots) {
    s.ageStart = ageAt(tl.ages, s.start + 1e-3);
    s.ageEnd = ageAt(tl.ages, s.end - 1e-3);
    s.look = ageLook(s.ageEnd, bible);
  }
  // the chapter ends on black with the next chapter's card (review 18/12): no frames, compose draws it
  if (brief.blink?.next) {
    const start = r3(tl.duration);
    tl.card = { start, end: r3(start + cfg.cardTime), chapter: (brief.blink.chapter || 1) + 1, title: brief.blink.next };
    tl.duration = tl.card.end;
  }
  tl.format = 'blink';
  tl.set = brief.blink?.set || 'kitchen';
  if (brief.blink?.time) tl.time = brief.blink.time;
  if (brief.blink?.setfx) tl.setfx = [brief.blink.setfx].flat();   // set dressing for every shot of the chapter
  if (brief.blink?.letter?.char) tl.letter = brief.blink.letter.char;
  if (brief.blink?.letter?.place) {   // one of the set's letterPlaces (kitchen.py place_letter)
    tl.letterPlace = letterPlaceKey(tl.set, brief.blink.letter.place, bible) ?? brief.blink.letter.place;
  }
  tl.lang = 'en';
  tl.ruler = bible.series.counter.ruler;
  return tl;
}

/** The chapter as story beats for the shared rules: consecutive lines with the same `beat` are one beat. */
export function storyBeats(brief) {
  const beats = [];
  for (const l of brief.lines) {
    const last = beats[beats.length - 1];
    if (last && last.beat === l.beat) {
      last.narration += ' ' + plain(l.text);
      for (const k of ['role', 'story', 'tone']) if (l[k] && !last[k]) last[k] = l[k];
    } else {
      beats.push({ beat: l.beat, narration: plain(l.text), role: l.role, story: l.story, tone: l.tone });
    }
  }
  if (beats.length) { beats[0].role ??= 'hook'; beats[beats.length - 1].role ??= 'payoff'; }
  return beats.map((b) => ({ ...b, role: b.role || 'reveal' }));
}

export function checkEpisode(brief, { bible = loadBible(), cfg = config() } = {}) {
  const errors = [];
  const tl = planTimeline(brief, cfg, bible);
  const C = bible.series.counter;
  const cast = Object.keys(bible.cast);
  const room = brief.blink?.set || 'kitchen';
  const places = bible.setPlaces?.[room] || Object.keys(bible.places);
  if (bible.setPlaces && !bible.setPlaces[room]) errors.push(`blink.set "${room}" has no shotcraft/blink-sets/${room}.json`);
  const step = brief.blink?.step ?? C.step;
  for (const f of [brief.blink?.setfx || []].flat()) if (!(bible.setFx?.[room] || []).includes(f)) errors.push(`blink.setfx "${f}" is not in the ${room} set`);
  const props = Object.keys(bible.props);
  const speakers = Object.keys(bible.speakers);
  if (brief.format !== 'blink') errors.push('format must be "blink"');
  if (brief.lang !== 'en') errors.push('lang must be "en" (this channel is English)');
  if (!Array.isArray(brief.size) || brief.size[0] * 9 !== brief.size[1] * 16) errors.push('size must be 16:9, e.g. [1920, 1080]');
  const [lo, hi] = cfg.chapterDuration;
  if (tl.duration < lo || tl.duration > hi) errors.push(`chapter runs ${tl.duration.toFixed(1)} s, needs ${lo}-${hi} s`);
  if (!brief.hook || tokens(brief.hook).length > 5) errors.push('hook (frame-0 card) needs 1-5 words');

  // kit.notes: extra lines for the YouTube description (compose.py write_kit), e.g. a safety line under a gag
  const notes = brief.kit?.notes;
  if (brief.kit != null && (typeof brief.kit !== 'object' || Array.isArray(brief.kit))) errors.push('kit must be an object, e.g. {"notes": ["..."]}');
  else if (notes != null) {
    if (!Array.isArray(notes) || notes.length > cfg.kitNotes[0]) errors.push(`kit.notes must be a list of at most ${cfg.kitNotes[0]} short lines`);
    else notes.forEach((n, i) => {
      if (typeof n !== 'string' || !n.trim()) errors.push(`kit.notes[${i}] must be a non-empty string`);
      else if (n.length > cfg.kitNotes[1]) errors.push(`kit.notes[${i}] has ${n.length} characters (max ${cfg.kitNotes[1]})`);
      else if (/\n|https?:|www\./i.test(n)) errors.push(`kit.notes[${i}]: one line, no links`);
    });
  }

  // words
  const kitText = Array.isArray(notes) ? notes.filter((n) => typeof n === 'string').join(' ') : '';
  const allText = lowerEn(brief.lines.map((l) => plain(l.text)).join(' ') + ' ' + (brief.title || '') + ' ' + (brief.hook || '') + ' ' + kitText);
  brief.lines.forEach((l, i) => {
    if (!speakers.includes(l.who)) errors.push(`line ${i + 1}: "who" must be one of ${speakers.join(', ')}`);
    if (/\d/.test(l.text)) errors.push(`line ${i + 1}: write numbers as words so the timing is right`);
  });
  for (const w of UNSAFE) if (new RegExp(`(^|[^a-z])${w}([^a-z]|$)`).test(allText)) errors.push(`not kid-safe: "${w}"`);
  for (const p of bible.avoid.phrases) if (allText.includes(lowerEn(p))) errors.push(`borrowed from another channel: "${p}"`);
  for (const c of tl.captions) {
    const n = c.words.length;
    if (n < cfg.captionWords[0] || n > cfg.captionWords[1]) errors.push(`caption "${c.words.map((w) => w.w).join(' ')}" has ${n} words`);
  }

  // shots
  const kinds = new Set();
  const sfxNames = shotSfxNames();
  let age = brief.blink?.start ?? C.start;
  tl.shots.forEach((s) => {
    const cam = s.cam || {};
    if (!SIZE_KIND[cam.size]) errors.push(`${s.id}: cam.size must be ${Object.keys(SIZE_KIND).join('/')}`);
    else kinds.add(SIZE_KIND[cam.size]);
    if (cam.move && !MOVES.includes(cam.move)) errors.push(`${s.id}: unknown cam.move "${cam.move}"`);
    if (!s.see) errors.push(`${s.id}: needs a "see" line (what the frame shows)`);
    const staged = (s.actors || []).map((a) => a.id);
    for (const a of s.actors || []) {
      if (!cast.includes(a.id)) errors.push(`${s.id}: actor "${a.id}" is not in blink-bible`);
      if (a.at && !Array.isArray(a.at) && !places.includes(a.at)) errors.push(`${s.id}: place "${a.at}" is not in the ${room} set`);
      if (a.from && !places.includes(a.from)) errors.push(`${s.id}: place "${a.from}" is not in the ${room} set`);
      for (const w of ['hold', 'wear']) if (a[w] && !bible.handProps.includes(a[w])) errors.push(`${s.id}: ${w} "${a[w]}" is not in blink-props.json`);
    }
    for (const f of [s.setfx || []].flat()) if (!(bible.setFx?.[room] || []).includes(f)) errors.push(`${s.id}: setfx "${f}" is not in the ${room} set`);
    for (const e of checkShotSfx(s, sfxNames)) errors.push(`${s.id}: ${e}`);
    const fx = typeof s.fx === 'object' && s.fx ? s.fx.kind : s.fx;
    if (fx && !FX_KINDS.includes(fx)) errors.push(`${s.id}: fx "${fx}" must be one of ${FX_KINDS.join('/')}`);
    for (const p of s.props || []) if (!props.includes(p)) errors.push(`${s.id}: prop "${p}" is not in blink-bible`);
    if (cam.size === 'prop') {
      if (!['counter', ...places].includes(cam.on)) errors.push(`${s.id}: a prop shot needs cam.on "counter" or a place`);
    } else if (cam.on && !staged.includes(cam.on) && !places.includes(cam.on)) {
      errors.push(`${s.id}: camera looks at "${cam.on}" who is not in the shot`);
    }
    if (s.blink) {
      if (s.blink.to !== age + step) errors.push(`${s.id}: a blink adds ${step} year (from ${age} to ${age + step}, not ${s.blink.to})`);
      if (!staged.includes(C.who)) errors.push(`${s.id}: ${C.who} must be in frame when he blinks`);
      age = s.blink.to;
    }
    if (s.set != null) age = s.set;
    const d = s.end - s.start;
    if (d > cfg.shotHardMax) errors.push(`${s.id}: shot runs ${d.toFixed(1)} s (max ${cfg.shotHardMax})`);
  });
  for (const k of ['face', 'mid', 'wide', 'prop']) if (!kinds.has(k)) errors.push(`missing shot size "${k}" (needs face / mid / wide / prop)`);
  const avg = tl.duration / tl.shots.length;
  if (avg < cfg.shotAvg[0] || avg > cfg.shotAvg[1]) errors.push(`${avg.toFixed(1)} s per image on average, needs ${cfg.shotAvg[0]}-${cfg.shotAvg[1]}`);

  // the mechanic
  const blinks = tl.ages.events.filter((e) => !e.instant);
  if (!blinks.length) errors.push('the chapter has no blink (shot.blink)');
  if (blinks.length && blinks[0].t > cfg.firstTrigger) errors.push(`first blink at ${blinks[0].t.toFixed(1)} s, needs before ${cfg.firstTrigger} s`);
  if ((brief.blink?.chapter || 1) === 1) {
    const early = blinks.filter((e) => e.t <= 60).length;
    if (early < cfg.firstMinuteTriggers) errors.push(`chapter 1 needs ${cfg.firstMinuteTriggers} blinks in its first 60 s (has ${early})`);
  }
  const say = (n) => lowerEn(C.say.replace('{words}', numberWords(n))).replace(/[!.]/g, '');
  for (const e of blinks) {
    const i = tl.shots.findIndex((s) => s.id === e.shot);
    const next = tl.shots.slice(i, i + 1 + cfg.followShots);
    if (!next.some((s) => s.cam?.size === 'prop' && s.cam.on === 'counter')) errors.push(`${e.shot}: after age ${e.to} the wrist counter insert must come within ${cfg.followShots} shots`);
    const line = tl.lines.find((l) => l.who === 'counter' && l.start >= e.t - 0.5 && lowerEn(l.text).replace(/[!.]/g, '') === say(e.to));
    if (!line) errors.push(`${e.shot}: missing counter line "${C.say.replace('{words}', numberWords(e.to))}"`);
    if (!tl.shots.slice(i, i + 2 + cfg.followShots).some((s) => s.cam?.size === 'low' || s.compare)) {
      errors.push(`${e.shot}: after a blink, a scale shot must show he grew (cam.size "low" or "compare")`);
    }
  }

  // the repo's shared story rules (genre "story"), on the chapter's beats
  const script = { ...brief, genre: 'story', beats: storyBeats(brief) };
  for (const e of checkBriefRetention(script)) errors.push(`story: ${e}`);
  for (const e of checkArc(script)) errors.push(`arc: ${e}`);

  // hidden letter and the hook into the next chapter
  const L = brief.blink?.letter;
  if (!L) errors.push('each chapter hides one gold letter (blink.letter)');
  else {
    if (!bible.series.letters.includes(L.char)) errors.push(`letter "${L.char}" is not in "${bible.series.letters}"`);
    if (L.place != null && !letterPlaceKey(room, L.place, bible)) {
      const spots = Object.keys(bible.letterPlaces?.[room] || {});
      errors.push(`blink.letter.place "${L.place}" is not a letter place of the ${room} set (${spots.join(', ') || 'none'}; shotcraft/blink-sets/${room}.json letterPlaces)`);
    }
    const on = tl.shots.filter((s) => s.letter).reduce((a, s) => a + s.end - s.start, 0);
    if (on < cfg.letterMin) errors.push(`gold letter on screen ${on.toFixed(1)} s, needs >= ${cfg.letterMin} s`);
  }
  if ((brief.blink?.chapter || 1) < (bible.season?.length || 14) && !brief.blink?.next) errors.push('a chapter before the last ends on a hook into the next one (blink.next)');
  return errors;
}

export function beatList(brief, tl, bible = loadBible()) {
  const name = (w) => (w === 'counter' ? 'Counter' : bible.cast[w]?.name || w);
  const out = [`# ${brief.title}`, '', `Mechanic: ${bible.series.mechanic}`,
    `Runtime: ${tl.duration.toFixed(1)} s, ${tl.lines.length} lines, ${tl.shots.length} shots, ages ${tl.ages.open} -> ${ageAt(tl.ages, tl.duration)}.`, ''];
  out.push('| # | At | Who | Line | Frame | Age |', '|---|---|---|---|---|---|');
  let n = 0;
  for (const s of tl.shots) {
    n++;
    const line = tl.lines[s.line - 1];
    const first = tl.shots.find((x) => x.line === s.line) === s;
    const age = s.ageStart === s.ageEnd ? `${s.ageEnd}` : `${s.ageStart} → ${s.ageEnd}`;
    out.push(`| ${n} | ${s.start.toFixed(1)} | ${first ? name(line.who) : ''} | ${first ? line.text : ''} | ${s.see || ''} | ${age} |`);
  }
  return out.join('\n') + '\n';
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2);
  const opt = (k) => (args.includes(k) ? args[args.indexOf(k) + 1] : null);
  const file = args.find((a, i) => !a.startsWith('--') && !['--write', '--beats'].includes(args[i - 1]));
  if (!file) { console.error('Usage: node tools/blink/episode.mjs brief.json [--write timeline.json] [--beats beats.md]'); process.exit(1); }
  const brief = JSON.parse(fs.readFileSync(file, 'utf8'));
  const bible = loadBible();
  const errors = checkEpisode(brief, { bible });
  const tl = planTimeline(brief, config(), bible);
  const words = brief.lines.reduce((n, l) => n + tokens(l.text).length, 0);
  console.log(`[blink] ${brief.name}: ${tl.duration.toFixed(1)} s, ${tl.lines.length} lines, ${tl.shots.length} shots, ${words} words, ${tl.ages.events.length} blinks, age ${tl.ages.open} -> ${ageAt(tl.ages, tl.duration)}`);
  if (opt('--write')) { fs.mkdirSync(path.dirname(path.resolve(opt('--write'))), { recursive: true }); fs.writeFileSync(opt('--write'), JSON.stringify({ ...tl, brief }, null, 1)); }
  if (opt('--beats')) fs.writeFileSync(opt('--beats'), beatList(brief, tl, bible));
  if (errors.length) { for (const e of errors) console.log(`  ✗ ${e}`); process.exit(1); }
  console.log('  ✓ early blinks, +1 year each, counter insert + scale shot after every blink, 4 shot sizes, gold letter, hook to next chapter, kid-safe English, story beats + arc');
}
