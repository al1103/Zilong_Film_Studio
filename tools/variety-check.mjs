#!/usr/bin/env node
// variety-check.mjs — stops a 100-day 3D Short from looking like the last few.
//
// Repo owner, 18 Dec 2026: "100 day nó giống đang bị lặp lại về hình ảnh cơ và máu"
// (the 100-day videos keep repeating the same muscle-and-blood pictures). Three rules:
//
// 1. Subject: the body3d close-ups show what this habit really trains
//    (shotcraft/body-subjects.json): jogging opens on the lungs, stairs on the knee,
//    sleep on the brain, and so on. Every body3d set must be on the habit's list,
//    the first close-up must be one of them, and the close-ups use at least
//    `minPaths` different camera moves.
// 2. Variety: compared with the last `recentVideos` 100-day videos (the log that
//    make-habit.sh writes after each render) and any --recent briefs, it fails when
//    the brief opens on the same organ with the same organs, when its shot list
//    (scene, organ, camera move) is 60% or more the same, when it opens on the same
//    organ with the same day-100 change, or when the same kind of habit reuses its colour.
// 3. Mechanism (owner 18/12, "làm điều đó nó tác động kiểu gì tới bộ phận đó"): every
//    close-up has a short "how" caption (what the habit does to that part, 6 words or
//    fewer), and each one is copied word for word into <brief>.facts.md with its source.
//
// 4. Sound and format (owner 18/12, "mỗi 1 video âm thanh khác nhau và format làm khác nhau của
//    100day"): every brief names a sound profile ("habit.sound") and a format ("habit.format") from
//    shotcraft/habit-formats.json; the sound must differ from the last `recentSounds` videos, the
//    format from the last `recentFormats`, the pair from the last `recentPairs`, and the shot list
//    must follow its format (tools/habit-format.mjs). A video logged without them counts as the old
//    defaults (drive, rewind).
//
//   node tools/variety-check.mjs <brief.json> [--recent a.json,b.json] [--log-file f]
//   node tools/variety-check.mjs --log <brief.json>     (after a render: remember it)
//   node tools/variety-check.mjs --pick                 (the sound and format to use next)
//
// Exit 1 on a problem, with one line per problem. Runs before Blender, so nothing
// is rendered for a brief that would repeat an earlier video.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { cameraOf } from './retention-rules.mjs';
import { checkFormat, loadFormats, pickNext, soundName, formatName } from './habit-format.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const SUBJECTS_PATH = path.join(ROOT, 'shotcraft', 'body-subjects.json');
export const loadSubjects = (file = SUBJECTS_PATH) => JSON.parse(fs.readFileSync(file, 'utf8'));
// The shared daily folder only exists in the cloud project; on the owner's computer the log sits in channel-log/.
const SHARED_DAILY = '/mnt/project-files/opuscraft/daily';
export const defaultLog = () => process.env.VARIETY_LOG || path.join(process.env.POLICY_RECENT
  || (fs.existsSync(SHARED_DAILY) ? SHARED_DAILY : path.join(ROOT, 'channel-log')), 'variety-log.jsonl');

// Same rule as body3d.py habit_kind(): habit.kind, else the first kind in the
// table whose match words are in habit.daily or the brief name.
export function habitKind(brief, table = loadSubjects()) {
  const h = brief?.habit || {};
  const kinds = table.habits || {};
  if (h.kind && kinds[h.kind]) return h.kind;
  const text = `${h.daily || ''} ${brief?.name || ''}`.toLowerCase();
  for (const [kind, row] of Object.entries(kinds)) {
    if ((row.match || []).some((w) => text.includes(w))) return kind;
  }
  return 'other';
}

const body3d = (brief) => (brief?.habit?.shots || []).filter((s) => s.scene === 'body3d');
export const applies = (brief) => Number(brief?.habit?.days) >= 100 && brief?.habit?.look !== '2d' && body3d(brief).length > 0;

// The part of town and the day tracker, chosen the same way as tools/comic-history/backdrop.py pick_look().
export const PLACES = ['shops', 'park', 'river', 'houses'];
export const TRACKERS = ['wall', 'path', 'ring'];
export function lookOf(brief) {
  const h = brief?.habit || {};
  const total = [...String(brief?.name || '')].reduce((sum, c) => sum + c.codePointAt(0), 0);
  return {
    place: PLACES.includes(h.place) ? h.place : PLACES[total % PLACES.length],
    tracker: TRACKERS.includes(h.tracker) ? h.tracker : TRACKERS[total % TRACKERS.length],
  };
}

export function fingerprint(brief, table = loadSubjects()) {
  const kind = habitKind(brief, table);
  const row = table.habits?.[kind] || table.other || {};
  const shots = brief?.habit?.shots || [];
  const inside = body3d(brief);
  const late = inside.filter((s) => s.morph || Number(s.state) >= 0.8);
  return {
    name: brief?.name || '',
    kind,
    accent: brief?.habit?.accent || row.accent || 'gold',
    lead: inside[0]?.set || 'heart',
    sets: [...new Set(inside.map((s) => s.set || 'heart'))].sort(),
    changes: [...new Set(late.filter((s) => (s.set || 'heart') === (inside[0]?.set || 'heart')).flatMap((s) => [].concat(s.change || [])))].sort(),
    seq: shots.map((s) => `${s.scene}:${s.scene === 'body3d' ? s.set || 'heart' : ''}:${cameraOf(s)}`),
    scenes: shots.map((s) => s.scene || 'street'),
    sound: soundName(brief),
    format: formatName(brief),
    ...lookOf(brief),
  };
}

function lcs(a, b) {
  const dp = Array.from({ length: a.length + 1 }, () => new Array(b.length + 1).fill(0));
  for (let i = 1; i <= a.length; i += 1) {
    for (let j = 1; j <= b.length; j += 1) {
      dp[i][j] = a[i - 1] === b[j - 1] ? dp[i - 1][j - 1] + 1 : Math.max(dp[i - 1][j], dp[i][j - 1]);
    }
  }
  return dp[a.length][b.length];
}
export const similarity = (a, b) => (a.length && b.length ? lcs(a, b) / Math.max(a.length, b.length) : 0);
const same = (a, b) => a.length === b.length && a.every((x, i) => x === b[i]);

// Rule 1: the inside of the body matches the habit.
export function checkSubjects(brief, table = loadSubjects()) {
  if (!applies(brief)) return [];
  const issues = [];
  const kind = habitKind(brief, table);
  const row = table.habits?.[kind] || table.other || {};
  const allowed = row.sets || [];
  const inside = body3d(brief);
  inside.forEach((s) => {
    const set = s.set || 'heart';
    if (!allowed.includes(set)) issues.push(`Shot "${s.text}": a ${kind} habit shows ${allowed.join(', ')} inside the body, not the ${set} (shotcraft/body-subjects.json).`);
  });
  if (row.lead && !allowed.includes(inside[0]?.set || 'heart')) issues.push(`The first 3D close-up should be the ${row.lead} for a ${kind} habit.`);
  const minPaths = table.variety?.minPaths ?? 3;
  const moves = new Set(inside.map(cameraOf));
  if (moves.size < minPaths) issues.push(`The 3D close-ups move only ${moves.size} way(s) (${[...moves].join(', ')}): use at least ${minPaths} camera paths (orbit, spiral, crane, top, slide, through, pull).`);
  const accent = brief?.habit?.accent;
  if (accent && !['gold', 'teal', 'coral', 'violet', 'lime', 'aqua', 'magenta', 'blue', 'peach'].includes(accent)) issues.push(`habit.accent "${accent}" is not a known colour.`);
  return issues;
}

// Rule 3 (owner 18/12, "làm điều đó nó tác động kiểu gì tới bộ phận đó"): every inside shot says what
// the habit does to that body part in a short "how" caption, and the facts file backs it word for word.
export const HOW_MAX = { words: 6, chars: 32 };
const norm = (t) => String(t).toUpperCase().replace(/[^A-Z0-9%]+/g, ' ').trim();
export function checkMechanism(brief, facts) {
  if (!applies(brief)) return [];
  const issues = [];
  const text = facts == null ? null : norm(facts);
  if (text == null) issues.push(`No ${brief.name}.facts.md beside the brief: every "how" caption needs its source there.`);
  body3d(brief).forEach((s) => {
    const how = s.how && String(s.how).trim();
    if (!how) { issues.push(`Shot "${s.text}": an inside shot needs a "how" caption saying what the habit does to the ${s.set || 'heart'} (shotcraft/body-subjects.json, sets.${s.set || 'heart'}.how).`); return; }
    const words = norm(how).split(' ').filter(Boolean).length;
    if (words > HOW_MAX.words || how.length > HOW_MAX.chars) issues.push(`Shot "${s.text}": how caption "${how}" is longer than ${HOW_MAX.words} words or ${HOW_MAX.chars} characters.`);
    if (text != null && !text.includes(norm(how))) issues.push(`Shot "${s.text}": how caption "${how}" is not in the facts file; copy it there beside its source.`);
  });
  return issues;
}

// Rule 2: not too close to a recent video.
export function compare(mine, other, table = loadSubjects(), age = 0) {
  const issues = [];
  const max = table.variety?.maxShotSimilarity ?? 0.6;
  const who = other.name || 'a recent video';
  if (mine.lead === other.lead && same(mine.sets, other.sets)) issues.push(`Same inside as "${who}": opens on the ${mine.lead} and shows ${mine.sets.join(', ')}. Open on another organ or change the organs.`);
  const sim = similarity(mine.seq, other.seq);
  if (sim >= max) issues.push(`Shot list is ${Math.round(sim * 100)}% the same as "${who}" (scene, organ, camera): change the order, organs or camera paths below ${Math.round(max * 100)}%.`);
  // The order of scenes alone (owner 23/12, AI slop): another organ and another camera do not make walk, jog and
  // stairs different videos when a viewer sees street, street, body, calendar ... in the same places.
  const order = table.variety?.sceneOrder;
  const theirs = other.scenes || other.seq.map((s) => s.split(':')[0]);
  if (order && age < order.recent) {
    const alike = similarity(mine.scenes, theirs);
    if (alike >= order.max) issues.push(`Scene order is ${Math.round(alike * 100)}% the same as "${who}" (ignoring organ and camera): a viewer sees one template. Move scenes around or pick another habit.format; keep it below ${Math.round(order.max * 100)}%.`);
  }
  if (mine.lead === other.lead && mine.changes.length && same(mine.changes, other.changes)) issues.push(`Same day-100 change on the same organ as "${who}" (${mine.lead}: ${mine.changes.join(', ')}).`);
  if (mine.kind === other.kind && mine.accent === other.accent) issues.push(`Same habit kind (${mine.kind}) and colour (${mine.accent}) as "${who}": set "habit.accent" to another colour.`);
  return issues;
}

export function readLog(file = defaultLog(), keep = loadSubjects().variety?.recentVideos ?? 6) {
  let lines = [];
  try { lines = fs.readFileSync(file, 'utf8').split('\n').filter(Boolean); } catch { return []; }
  return lines.map((l) => { try { return JSON.parse(l); } catch { return null; } }).filter(Boolean).slice(-keep);
}

export function remember(brief, file = defaultLog(), table = loadSubjects()) {
  if (!applies(brief)) return false;
  const fp = { ...fingerprint(brief, table), at: new Date().toISOString() };
  const kept = (() => { try { return fs.readFileSync(file, 'utf8').split('\n').filter(Boolean); } catch { return []; } })()
    .filter((l) => { try { return JSON.parse(l).name !== fp.name; } catch { return false; } });
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, [...kept, JSON.stringify(fp)].join('\n') + '\n');
  return true;
}

// Rule 4: a sound and a format the last few videos did not use (others: oldest first).
export function checkSoundFormat(mine, others, formats = loadFormats()) {
  const issues = [];
  const v = formats.variety || {};
  const sound = (o) => o.sound || formats.defaults.sound;
  const format = (o) => o.format || formats.defaults.format;
  const lastN = (n) => others.slice(-n);
  const hitS = lastN(v.recentSounds ?? 3).filter((o) => sound(o) === mine.sound);
  if (hitS.length) issues.push(`Same sound "${mine.sound}" as "${hitS[hitS.length - 1].name}" (one of the last ${v.recentSounds ?? 3} 100-day videos): set "habit.sound" to another profile (node tools/variety-check.mjs --pick).`);
  const hitF = lastN(v.recentFormats ?? 2).filter((o) => format(o) === mine.format);
  if (hitF.length) issues.push(`Same format "${mine.format}" as "${hitF[hitF.length - 1].name}" (one of the last ${v.recentFormats ?? 2} 100-day videos): set "habit.format" to another one and rebuild the shot list for it.`);
  // Owner 23/12, "không loop": nor the same street or day tracker again. Videos logged before had the defaults.
  for (const [key, keep, fallback, all] of [['place', 2, 'shops', PLACES], ['tracker', 1, 'wall', TRACKERS]]) {
    const hit = mine[key] && lastN(keep).filter((o) => (o[key] || fallback) === mine[key]);
    if (hit?.length) issues.push(`Same ${key} "${mine[key]}" as "${hit[hit.length - 1].name}": set "habit.${key}" to one of ${all.filter((x) => !lastN(keep).some((o) => (o[key] || fallback) === x)).join(', ')}.`);
  }
  const hitP = lastN(v.recentPairs ?? 6).filter((o) => sound(o) === mine.sound && format(o) === mine.format);
  if (hitP.length && !hitS.length && !hitF.length) issues.push(`Same sound and format (${mine.sound} + ${mine.format}) as "${hitP[hitP.length - 1].name}": change one of them.`);
  return issues;
}

export function checkVariety(brief, { recent = [], log = [] } = {}, table = loadSubjects()) {
  if (!applies(brief)) return [];
  const mine = fingerprint(brief, table);
  const others = [...log, ...recent.map((b) => fingerprint(b, table))].filter((o) => o.name !== mine.name);
  return [...checkSubjects(brief, table), ...others.flatMap((o, i) => compare(mine, o, table, others.length - 1 - i)),
    ...checkSoundFormat(mine, others)];
}

function main(argv) {
  const flag = (name) => { const i = argv.indexOf(name); return i >= 0 ? argv[i + 1] : undefined; };
  const logFile = flag('--log-file') || defaultLog();
  if (argv[0] === '--pick') {
    const next = pickNext(readLog(logFile, Math.max(loadFormats().variety?.recentPairs ?? 6, loadSubjects().variety?.recentVideos ?? 6)));
    console.log(JSON.stringify(next));
    return 0;
  }
  if (argv[0] === '--log') {
    const brief = JSON.parse(fs.readFileSync(argv[1], 'utf8'));
    if (remember(brief, logFile)) console.log(`variety: remembered ${brief.name} in ${logFile}`);
    return 0;
  }
  const file = argv.find((a) => a.endsWith('.json'));
  if (!file) { console.error('usage: variety-check.mjs <brief.json> [--recent a.json,b.json] [--log-file f] | --log <brief.json>'); return 2; }
  const brief = JSON.parse(fs.readFileSync(file, 'utf8'));
  const recent = (flag('--recent') || '').split(',').filter(Boolean).map((f) => JSON.parse(fs.readFileSync(f, 'utf8')));
  const factsFile = file.replace(/\.json$/, '.facts.md');
  const facts = fs.existsSync(factsFile) ? fs.readFileSync(factsFile, 'utf8') : null;
  const issues = [...checkVariety(brief, { recent, log: readLog(logFile) }), ...checkMechanism(brief, facts),
    ...(applies(brief) ? checkFormat(brief) : [])];
  if (!applies(brief)) { console.log('variety: not a 100-day 3D brief, nothing to check'); return 0; }
  if (issues.length) {
    console.error(`variety: FAIL for ${brief.name}`);
    for (const line of issues) console.error(`- ${line}`);
    return 1;
  }
  const fp = fingerprint(brief);
  console.log(`variety: ok (${fp.kind}, opens on ${fp.lead}, ${fp.sets.join('/')}, ${fp.accent}, sound ${fp.sound}, format ${fp.format})`);
  return 0;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) process.exit(main(process.argv.slice(2)));
