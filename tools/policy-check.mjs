#!/usr/bin/env node
// policy-check.mjs — checks a finished video's publishing kit against YouTube's policies
// (docs/youtube-policy.md): the AI-disclosure answer and the music source are written down,
// health claims stay inside the .facts.md, titles and thumbnails don't oversell or shock,
// history films carry their context on screen, and the video differs enough from recent ones.
//
// Usage: node tools/policy-check.mjs [--recent DIR]... [--facts FILE] [--write REPORT.md] <video.mp4 | OUT_BASE> [...]
// Reads OUT_BASE.kit.md, .kit.json, .srt and .facts.md beside the video (or --facts, e.g. the brief's). --recent adds folders whose
// *.kit.md are compared for variety; without it the daily folder is used when it exists
// (POLICY_RECENT, default /mnt/project-files/opuscraft/daily). Exit 1 when any check fails.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const STOP = new Set(('the a an of at in on to and or how did does why what is was its it one by for with vs ' +
  'this that your you my day days from who are be not as into out').split(' '));

export const PATTERNS = {
  promise: /\b(cures?|cured|guaranteed?|guarantees|miracle|detox|reverses? (?:diabetes|disease|aging|ageing|heart disease)|heals? (?:your|any|all)|melts? (?:fat|belly)|burns? belly fat|doctors hate|lose \d+ ?(?:kg|lbs?|pounds))\b/i,
  expert: /\b(i'?m a (?:doctor|physician|cardiologist|nurse|dietitian|nutritionist)|as a (?:doctor|physician|cardiologist|nurse)|doctor-approved|medically proven)\b/i,
  clickbait: /\b(you won'?t believe|gone wrong|not clickbait|banned video|full (?:movie|match|episode)|100% proof|shocking truth|they don'?t want you to know)\b/i,
  gore: /\b(blood(?:y|bath)?|gore|gory|corpses?|dead bodies|behead(?:ed|ing)?|decapitat\w*|massacre\w*|slaughter\w*|mutilat\w*|tortur\w*|dismember\w*)\b/i,
  history: /\b(history|battle|war|siege|empire|border|island|map|king|queen|army|navy)\b/i,
  year: /\b(1\d{3}|20\d{2}|\d{1,4}\s?(?:BC|AD|BCE|CE))\b/i,
};

// A health video: "N days of ..." titles or health tags (a history title with "walk" in it is not one).
export function isHealthKit(kit) {
  return /\b\d+\s+days?\b/i.test(kit.title) || /\b(health|fitness|exercise|habit|100 days|workout)\b/i.test(kit.tags);
}

export function parseKit(source) {
  const md = source.replace(/\r\n/g, '\n');   // Python writes CRLF on Windows
  const section = (name) => {
    const m = md.match(new RegExp(`## ${name}\\n([\\s\\S]*?)(?=\\n## |$)`));
    return m ? m[1].trim() : '';
  };
  const thumbs = [...section('Thumbnails').matchAll(/^\d+\.\s+"([^"]+)"/gm)].map((m) => m[1]);
  const upload = section('YouTube upload');
  const ai = upload.match(/AI use[^:]*:\s*(Yes|No)\b/i);
  const music = upload.match(/^- Music[^:]*:\s*(.+)$/im);
  return { title: section('Title'), description: section('Description'), tags: section('Tags'), thumbs,
    upload, ai: ai ? ai[1] : null, music: music ? music[1].trim() : null };
}

function words(text) {
  return new Set((text.toLowerCase().match(/[a-z0-9][a-z0-9']*/g) || [])
    .filter((w) => !STOP.has(w)).map((w) => w.replace(/(ing|ed|es|s)$/, '')));
}

function jaccard(a, b) {
  const A = words(a), B = words(b);
  if (!A.size || !B.size) return 0;
  let n = 0;
  for (const w of A) if (B.has(w)) n++;
  return n / (A.size + B.size - n);
}

function srtText(srt) {
  return srt.split(/\r?\n/).filter((l) => l && !/^\d+$/.test(l) && !/-->/.test(l)).join(' ');
}

function firstLine(srt) {
  const lines = srt.split(/\r?\n/).filter((l) => l && !/^\d+$/.test(l) && !/-->/.test(l));
  return (lines[0] || '').trim().toLowerCase();
}

// Numbers that must have a source: percentages and anything 1,000 or more (dates excepted).
export function claimNumbers(text) {
  const out = new Set();
  for (const m of text.matchAll(/(\d[\d,.]*)\s?%/g)) out.add(m[1].replace(/,/g, '') + '%');
  for (const m of text.matchAll(/\b\d{1,3}(?:,\d{3})+\b|\b\d{4,}\b/g)) {
    const n = m[0].replace(/,/g, '');
    if (/^(1[5-9]|20)\d{2}$/.test(n)) continue;                  // a year
    out.add(n);
  }
  return [...out];
}

function hasNumber(facts, claim) {
  const plain = facts.replace(/(\d),(\d{3})/g, '$1$2');
  if (claim.endsWith('%')) return new RegExp(`\\b${claim.slice(0, -1).replace('.', '\\.')}\\s?%`).test(plain);
  return new RegExp(`\\b${claim}\\b`).test(plain);
}

/**
 * The checks. kit: parsed .kit.md; kitJson: .kit.json or {}; srt, facts: text or '';
 * recent: [{ title, hook, music, lane }] newest first. Returns { checks: [{area, level, note}], verdict }.
 */
export function checkPolicy({ kit, kitJson = {}, srt = '', facts = '', recent = [] }) {
  const checks = [];
  const add = (area, level, note) => checks.push({ area, level, note });
  const meta = `${kit.title}\n${kit.description}\n${kit.tags}`;
  const shown = `${kit.title}\n${kit.thumbs.join('\n')}`;
  const isHealth = isHealthKit(kit);
  const isHistory = !isHealth && PATTERNS.history.test(`${kit.title} ${kit.tags}`);

  // AI disclosure: the answer for YouTube Studio is written down.
  if (!kit.ai) add('disclosure', 'fail', 'kit has no "AI use / altered or synthetic content: Yes|No" line under ## YouTube upload');
  else if (kit.ai === 'No' && /\b(photoreal\w*|realistic footage|real footage|ai[- ]generated (?:footage|video|images?))\b/i.test(meta)) {
    add('disclosure', 'fail', 'the kit describes realistic or AI-made footage but answers No: set publish.realistic or answer Yes');
  } else add('disclosure', 'pass', `AI use answer: ${kit.ai}`);

  // Music: where it comes from, and a credit when its licence asks for one.
  const music = kit.music || kitJson.music?.source;
  if (!music) add('music', 'fail', 'no music source under ## YouTube upload: write where the music and sound come from');
  else if (/creative commons|cc[- ]by/i.test(music) && !/music[^\n]*:/i.test(kit.description)) {
    add('music', 'fail', 'Creative Commons music needs its credit in the description ("Music: ...")');
  } else if (!/original|audio library|licen[cs]e/i.test(music)) {
    add('music', 'warn', `music source "${music}" names no licence: use our own music or a YouTube Audio Library track`);
  } else add('music', 'pass', music);

  // Health: no promises, no expert persona, every number sourced, the disclaimer kept.
  if (isHealth) {
    const promise = shown.match(PATTERNS.promise) || kit.description.match(PATTERNS.promise);
    const expert = meta.match(PATTERNS.expert);
    const unsourced = facts ? claimNumbers(`${kit.title} ${kit.description} ${kit.thumbs.join(' ')}`)
      .filter((c) => !hasNumber(facts, c)) : [];
    if (promise) add('health', 'fail', `"${promise[0]}" promises a health result: say what studies link it to, never a cure or guarantee`);
    else if (expert) add('health', 'fail', `"${expert[0]}": no doctor or expert persona (YouTube does not monetize AI personas posing as health experts)`);
    else if (!facts) add('health', 'fail', 'health video without a .facts.md beside it: every claim needs a source');
    else if (unsourced.length) add('health', 'fail', `number(s) ${unsourced.join(', ')} in the title, description or thumbnails are not in the .facts.md`);
    else if (!/not medical advice/i.test(kit.description)) add('health', 'fail', 'the description must say "not medical advice"');
    else add('health', 'pass', 'claims sourced in .facts.md, no promises, disclaimer present');
  }

  // Titles and thumbnails: nothing misleading, nothing shocking.
  const bait = shown.match(PATTERNS.clickbait) || kit.description.match(PATTERNS.clickbait);
  const goreThumb = kit.thumbs.join(' ').match(PATTERNS.gore);
  const goreTitle = kit.title.match(PATTERNS.gore);
  const filmWords = words(`${srtText(srt)} ${kit.description}`);
  const offFilm = kit.thumbs.filter((t) => { const w = words(t); return w.size && ![...w].some((x) => filmWords.has(x)); });
  if (bait) add('clickbait', 'fail', `"${bait[0]}" is clickbait YouTube calls misleading`);
  else if (goreThumb) add('clickbait', 'fail', `thumbnail word "${goreThumb[0]}" reads as violent or graphic: thumbnails must not shock`);
  else if (kit.title && kit.title === kit.title.toUpperCase() && /[A-Z]{4,}/.test(kit.title)) add('clickbait', 'warn', 'the whole title is in capitals: write it in title case');
  else if (goreTitle) add('clickbait', 'warn', `title word "${goreTitle[0]}" may limit ads: say what happened without the graphic word`);
  else if (offFilm.length && srt) add('clickbait', 'warn', `thumbnail text ${offFilm.map((t) => `"${t}"`).join(', ')} shares no word with the film: check the film shows it`);
  else add('clickbait', 'pass', 'title and thumbnails match the film, nothing graphic');

  // History: the educational context must be in the film itself, not only the title.
  if (isHistory) {
    if (srt && !PATTERNS.year.test(srtText(srt))) add('context', 'warn', 'no year or era in the captions: name when and where on screen (EDSA context must be in the video)');
    else if (PATTERNS.gore.test(srtText(srt))) add('context', 'warn', 'graphic words in the captions: keep violence off the focus (no blood, bodies or torture as the subject)');
    else add('context', 'pass', 'time and place on screen, no graphic focus');
  }

  // Variety against recent videos (inauthentic content, mass production).
  if (recent.length) {
    const hook = firstLine(srt);
    const sameTitle = recent.find((r) => r.title && r.title.toLowerCase() === kit.title.toLowerCase());
    const sameHook = hook && recent.find((r) => r.hook && r.hook === hook);
    const near = recent.find((r) => r.title && jaccard(r.title, kit.title) >= 0.75);
    const myMusic = kitJson.music?.variant;
    const lane = isHealth ? 'health' : isHistory ? 'history' : 'other';
    const lastSame = recent.filter((r) => r.lane === lane).slice(0, 3);
    const sameMusic = myMusic && lastSame.length >= 2 && lastSame.every((r) => r.music === myMusic);
    if (sameTitle) add('variety', 'fail', `same title as an earlier video ("${sameTitle.title}"): one script per channel`);
    else if (sameHook) add('variety', 'fail', `same opening line as "${sameHook.title}": every video needs its own hook`);
    else if (near) add('variety', 'warn', `title is close to "${near.title}": change the angle, not just the habit word`);
    else if (sameMusic) add('variety', 'warn', `same music (${myMusic}) as the last ${lastSame.length} videos in this lane: pick another comic.music or habit.music`);
    else add('variety', 'pass', `differs from ${recent.length} recent video(s)`);
  }

  const verdict = checks.some((c) => c.level === 'fail') ? 'FAIL' : checks.some((c) => c.level === 'warn') ? 'WARN' : 'PASS';
  return { checks, verdict };
}

function read(file) {
  return fs.existsSync(file) ? fs.readFileSync(file, 'utf8') : '';
}

function findKits(dir, out = []) {
  if (!fs.existsSync(dir)) return out;
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) findKits(p, out);
    else if (e.name.endsWith('.kit.md')) out.push(p);
  }
  return out;
}

export function loadRecent(dirs, selfBase, limit = 30) {
  const self = path.resolve(`${selfBase}.kit.md`);
  // A kit with the same file name is this video (a copy already put in the daily folder, or an
  // earlier render of it), not another video: it must not count as a repeat of itself.
  const name = path.basename(self);
  return dirs.flatMap((d) => findKits(d)).filter((p) => path.resolve(p) !== self && path.basename(p) !== name)
    .map((p) => ({ p, t: fs.statSync(p).mtimeMs })).sort((a, b) => b.t - a.t).slice(0, limit)
    .map(({ p }) => {
      const base = p.replace(/\.kit\.md$/, '');
      const kit = parseKit(read(p));
      let music;
      try { music = JSON.parse(read(`${base}.kit.json`) || '{}').music?.variant; } catch { music = undefined; }
      const health = isHealthKit(kit);
      return { title: kit.title, hook: firstLine(read(`${base}.srt`)), music,
        lane: health ? 'health' : PATTERNS.history.test(`${kit.title} ${kit.tags}`) ? 'history' : 'other' };
    });
}

export function report(base, result) {
  const mark = { pass: '✓', warn: '!', fail: '✗' };
  return [`${base}: ${result.verdict}`, ...result.checks.map((c) => `  ${mark[c.level]} ${c.area.padEnd(10)} ${c.note}`)].join('\n');
}

function main(argv) {
  const args = [...argv];
  const recentDirs = [];
  let write, factsFile;
  for (let i = 0; i < args.length;) {
    if (args[i] === '--recent') { recentDirs.push(args[i + 1]); args.splice(i, 2); }
    else if (args[i] === '--facts') { factsFile = args[i + 1]; args.splice(i, 2); }
    else if (args[i] === '--write') { write = args[i + 1]; args.splice(i, 2); }
    else i++;
  }
  if (!args.length) {
    console.error('Usage: node tools/policy-check.mjs [--recent DIR]... [--facts FILE] [--write REPORT.md] <video.mp4 | OUT_BASE> [...]');
    return 2;
  }
  if (!recentDirs.length) {
    const daily = process.env.POLICY_RECENT ?? '/mnt/project-files/opuscraft/daily';
    if (daily && fs.existsSync(daily)) recentDirs.push(daily);
  }
  let failed = false;
  const texts = [];
  for (const arg of args) {
    const base = arg.replace(/\.mp4$/, '');
    const md = read(`${base}.kit.md`);
    if (!md) { console.error(`${base}.kit.md not found`); failed = true; continue; }
    let kitJson = {};
    try { kitJson = JSON.parse(read(`${base}.kit.json`) || '{}'); } catch { kitJson = {}; }
    const result = checkPolicy({ kit: parseKit(md), kitJson, srt: read(`${base}.srt`), facts: read(`${base}.facts.md`) || (factsFile ? read(factsFile) : ''),
      recent: loadRecent(recentDirs, base) });
    const text = report(base, result);
    texts.push(text);
    console.log(text);
    if (result.verdict === 'FAIL') failed = true;
  }
  if (write) fs.writeFileSync(write, `# YouTube policy check (docs/youtube-policy.md)\n\n\`\`\`\n${texts.join('\n\n')}\n\`\`\`\n`);
  return failed ? 1 : 0;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  process.exitCode = main(process.argv.slice(2));
}
