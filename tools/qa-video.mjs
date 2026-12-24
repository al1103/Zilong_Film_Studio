#!/usr/bin/env node
// qa-video.mjs — measure a rendered video against docs/output-rubric.md and
// fail when an automatically measurable criterion scores below the target.
import { spawnSync } from 'node:child_process';
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadQualityConfig } from './quality-config.mjs';
import { narrationGaps } from '../src/briefVideoUtils.js';
import { checkArc, checkCoherence, isLegacy, checkBriefRetention, checkLook, checkFeedLegibility, checkOpening, checkOpeningFrames, checkScenes, checkStage, checkVisual, genreOf, loadRetentionRules, rulesFor, wordCount } from './retention-rules.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const ALL_RULES = loadRetentionRules();

// The pass mark: qa.minScore in opuscraft.config.json (8), or OPUSCRAFT_QA_MIN.
export const TARGET_SCORE = loadQualityConfig().qa.minScore;

// The brightness band a video should sit in, by style (qa.brightness in
// opuscraft.config.json). Night 3D scenes sit low; paper styles such as
// comic-history are a cream page and sit high, so one band can't fit both.
export function brightnessBand(style, config = loadQualityConfig()) {
  const bands = config.qa.brightness || {};
  return bands[style] || bands.default || [35, 90];
}

export function styleOf(script) {
  return script?.style || script?.brief?.style || null;
}

const clampScore = (value) => Math.max(0, Math.min(10, Math.round(value * 10) / 10));

// Pure scoring: takes measurements (and optionally the brief the video was
// made from), returns a score per rubric criterion. The hook, story and
// speech criteria come from docs/retention-rules.md.
export function scoreMeasurements(m, script, options = {}) {
  // Rules of the brief's genre (history by default, or story).
  const RULES = rulesFor(options.genre || genreOf(script), ALL_RULES);
  const scores = {};
  const notes = {};

  if (!m.hasAudio) {
    scores.audio = 1;
    notes.audio = 'no audio stream';
  } else {
    const off = Math.abs((m.loudnessLufs ?? -70) - -14);
    scores.audio = clampScore(10 - Math.max(0, off - 1) * 1.5);
    notes.audio = `integrated loudness ${m.loudnessLufs?.toFixed(1)} LUFS (target -14 ±1)`;
  }

  const y = m.avgLuma ?? 0;
  const style = options.style || styleOf(script);
  const [lo, hi] = options.band || brightnessBand(style);
  const brightness = y < lo ? 10 - (lo - y) / 4 : y > hi ? 10 - (y - hi) / 6 : 10;
  const longestBlack = Math.max(0, ...(m.blackSegments || []).map((s) => s.duration));
  const blackPenalty = longestBlack > 0.5 ? Math.min(5, (longestBlack - 0.5) * 2) : 0;
  scores.brightness = clampScore(brightness - blackPenalty);
  notes.brightness = `average luma ${y.toFixed(1)}/255 (band ${lo}-${hi}${style ? ` for ${style}` : ''}); longest black run ${longestBlack.toFixed(2)}s`;

  const freezes = (m.freezeSegments || []).filter((s) => s.duration >= 1.5);
  const longestFreeze = Math.max(0, ...freezes.map((s) => s.duration));
  scores.pacing = clampScore(10 - freezes.length * 1.5 - Math.max(0, longestFreeze - 1.5));
  notes.pacing = `${freezes.length} still segment(s) ≥1.5s; longest ${longestFreeze.toFixed(2)}s`;

  // Hook: the voice starts at once and the first seconds move.
  const hookWindow = RULES.hook.maxSeconds;
  const speechStart = m.hasAudio ? (m.speechStart ?? 0) : null;
  const earlyFreeze = (m.freezeSegments || []).filter((s) => s.start < hookWindow)
    .reduce((sum, s) => sum + Math.min(s.end, hookWindow) - s.start, 0);
  const lateStart = speechStart === null ? 3 : Math.max(0, speechStart - RULES.hook.speechStartsWithinSeconds);
  scores.hook = clampScore(10 - lateStart * 3 - Math.max(0, earlyFreeze - 0.5) * 3);
  notes.hook = `${speechStart === null ? 'no voice' : `voice starts at ${speechStart.toFixed(2)}s`}; still ${earlyFreeze.toFixed(2)}s in the first ${hookWindow}s`;

  if (RULES.genre === 'habit' && script?.habit) {
    // No voice in a habit Short: the words on screen are the story, so only the brief's shape is scored.
    const issues = checkBriefRetention(script, ALL_RULES);
    scores.story = clampScore(10 - issues.length * 2);
    notes.story = issues.length ? issues.join(' ') : 'habit rules followed (shots, words per shot, days counted up, inside views, total, hook)';
  } else if (script?.beats?.length) {
    const issues = checkBriefRetention(script, ALL_RULES);
    scores.story = clampScore(10 - issues.length * 2);
    notes.story = issues.length ? issues.join(' ') : `${RULES.genre} rules followed (hook, twist position, beats, ending)`;

    const words = script.beats.reduce((sum, beat) => sum + wordCount(beat.narration), 0);
    const wpm = m.duration > 0 ? words / (m.duration / 60) : 0;
    const [low, high] = RULES.narration.wordsPerMinute;
    const off = wpm < low ? low - wpm : wpm > high ? wpm - high : 0;
    scores.speech = clampScore(10 - Math.max(0, off - 10) / 10);
    notes.speech = `${Math.round(wpm)} words per minute over the whole video (target ${low}–${high})`;

    // Silence between lines: no stretch longer than narration.maxGapSeconds
    // between one beat's voice and the next, except beats marked "hold".
    // Needs the narrated brief (beats carry narrationSeconds).
    if (script.beats.some((beat) => Number(beat.narrationSeconds) > 0)) {
      const maxGap = RULES.narration.maxGapSeconds ?? 3;
      const long = narrationGaps(script.beats).filter((gap) => gap.seconds > maxGap + 1e-6);
      const talking = script.beats.reduce((sum, beat) => sum + (Number(beat.narrationSeconds) || 0), 0);
      const talkingWpm = talking > 0 ? words / (talking / 60) : 0;
      scores.silence = clampScore(10 - long.length * 2);
      notes.silence = (long.length
        ? `${long.length} silent gap(s) over ${maxGap}s: ${long.slice(0, 6).map((gap) => `${gap.start.toFixed(1)}–${gap.end.toFixed(1)}s before beat ${gap.beat + 1}`).join(', ')}`
        : `no silence over ${maxGap}s between lines`) + `; voice ${Math.round(talkingWpm)} words per minute while talking`;
    }
  }

  // Look plan (habit): every shot described, a curious opening, 3D close-ups that
  // read at once, the day-100 body shown with sourced changes (checkLook).
  if (RULES.look?.required && script?.habit?.shots) {
    const issues = checkLook(script, RULES);
    scores.look = clampScore(10 - issues.length * 2);
    notes.look = issues.length ? issues.join(' ') : 'look plan: every shot described, curious opening, labelled 3D comparisons, day-100 body shown';
  }

  // Story arc: a struggle, one turn in the twist window, an ending that loops
  // to the hook, inside views tied to the walker (checkArc). Each gap costs 3,
  // so one missing piece fails the area.
  if (RULES.arc?.required && (script?.habit?.shots || script?.beats?.length)) {
    const issues = checkArc(script, RULES);
    scores.arc = clampScore(10 - issues.length * 3);
    notes.arc = issues.length ? issues.join(' ') : 'story arc: struggle, a late low point, a turn in the twist window, the ending loops to the hook';
  }

  // Coherence (owner 23/12, "cốt truyện phải hay mạch lạc"): one spine, every beat linked to the one before.
  // Briefs written before the rule keep their old score. Each gap costs 3, like the arc.
  if (script && (script.beats?.length || script.lines?.length || script.habit?.shots) && !isLegacy(script)) {
    const issues = checkCoherence(script, ALL_RULES);
    scores.coherence = clampScore(10 - issues.length * 3);
    notes.coherence = issues.length ? issues.join(' ') : 'mạch truyện: có xương sống, mỗi nhịp nối với nhịp trước, hook được trả lời';
  }

  // Frame 0 and the first second (Khung mở đầu): measured on the picture for any
  // vertical video, plus the brief's opening and the renderer's report when given.
  if (m.opening || script?.comic || options.layout?.opening || options.kit?.srtStart != null) {
    const opening = ALL_RULES.opening || {};
    const vertical = m.height > m.width || (!m.width && !m.height);
    const problems = vertical ? [
      ...checkOpeningFrames(m, ALL_RULES),
      ...checkOpening(script, ALL_RULES),
      ...((options.layout?.issues || []).filter((issue) => issue.kind === 'opening').map((issue) => issue.text)),
      ...(options.kit?.srtStart != null && options.kit.srtStart > (opening.captionStartsBy ?? 0.1)
        ? [`the .srt starts at ${options.kit.srtStart.toFixed(2)}s: start the first line at 0s so the voice starts on frame 0`] : []),
    ] : [];
    if (vertical) {
      scores.opening = clampScore(10 - problems.length * 3);
      const o = m.opening;
      notes.opening = problems.length ? problems.join('; ')
        : `frame 0 bright and moving${o ? ` (luma ${o.luma0.toFixed(0)}, motion ${o.motionStart.toFixed(1)} in ${opening.motionStartSeconds ?? 0.25}s, ${o.motionSecond.toFixed(1)} in 1s)` : ''}${options.layout?.opening?.hook ? `; hook card "${options.layout.opening.hook}" ${options.layout.opening.hookTextPx}px` : ''}`;
    }
  }

  // Shorts lessons: length band for the styles that keep one, phone layout, publishing kit.
  // A part of a film cut in two ("part" in the brief) has its own, shorter band.
  const lengthRule = script?.part && RULES.parts?.length ? { ...RULES.length, ...RULES.parts.length } : RULES.length;
  if (lengthRule && style && lengthRule.styles.includes(style) && m.duration > 0) {
    const [shortest, longest] = lengthRule.seconds;
    const off = m.duration < shortest ? shortest - m.duration : m.duration > longest ? m.duration - longest : 0;
    scores.length = clampScore(10 - off / 3);
    notes.length = `${m.duration.toFixed(1)}s (target ${shortest}–${longest}s; clarity first)`;
  }
  if (options.layout) {
    const issues = (options.layout.issues || []).filter((issue) => issue.kind !== 'opening');
    const heavy = issues.filter((issue) => issue.kind !== 'small').length;
    scores.layout = clampScore(10 - heavy * 1.5 - (issues.length - heavy) * 2);
    notes.layout = issues.length ? issues.map((issue) => issue.text).join('; ')
      : `cards clear of the bottom zone and button rail; smallest card text ${options.layout.smallestTextPx ?? '?'}px`;
  }
  // Picture layer: fixed side colours, game-board map, focal point, no long
  // still frame, and whether a frame still reads at feed size.
  if (script?.comic || options.layout) {
    const visual = RULES.visual || {};
    const still = (m.freezeSegments || []).filter((s) => s.duration > (visual.maxStillSeconds ?? 3));
    const problems = [
      ...checkVisual(script, ALL_RULES),
      ...checkScenes(script, ALL_RULES),
      ...checkStage(script, ALL_RULES),
      ...(options.layout ? checkFeedLegibility(options.layout, RULES) : []),
      ...still.map((s) => `still for ${s.duration.toFixed(1)}s at ${s.start.toFixed(1)}s (keep under ${visual.maxStillSeconds ?? 3}s)`),
    ];
    scores.visual = clampScore(10 - problems.length * 2);
    notes.visual = problems.length ? problems.join('; ')
      : `side colours fixed, one focal point per beat, no still over ${visual.maxStillSeconds ?? 3}s${options.layout?.smallestPuppetPx ? `; smallest puppet ${Math.round(options.layout.smallestPuppetPx * (visual.feedScale ?? 1 / 3))}px tall at feed size` : ''}`;
  }
  if (options.kit) {
    const kit = options.kit;
    const want = options.preflight ? 0 : RULES.kit?.thumbnails ?? 3;
    const missing = [!kit.srt && 'captions (.srt)', !kit.text && 'title/description/tags (.kit.md)',
      kit.thumbnails < want && `${want - kit.thumbnails} thumbnail(s)`].filter(Boolean);
    const problems = kit.problems || [];
    scores.kit = clampScore(10 - missing.length * 3 - problems.length * 1.5);
    notes.kit = [missing.length ? `missing ${missing.join(', ')}` : `srt, kit and ${kit.thumbnails} thumbnails present`, ...problems].join('; ');
  }

  // Before the full render (--preflight) there is no video yet: keep only what the brief and the renderer's
  // timeline already decide, so the same failure shows now instead of after the encode.
  if (options.preflight) {
    for (const key of ['audio', 'brightness', 'pacing', 'hook']) { delete scores[key]; delete notes[key]; }
    if (notes.opening?.startsWith('frame 0 bright')) notes.opening = 'brief và timeline đạt; khung hình đo sau khi dựng';
    // tools/render-check.py fails a finished file on this too
    const size = options.layout?.smallestTextPx;
    const least = ALL_RULES.render?.minTextPx;
    if (size != null && least && Math.round(size) < least) {
      scores.text = 0;
      notes.text = `smallest card text ${Math.round(size)}px (render-check needs ${least}px)`;
    }
  }

  const failing = Object.entries(scores).filter(([, score]) => score < TARGET_SCORE).map(([key]) => key);
  return { scores, notes, pass: failing.length === 0, failing };
}

const run = (args) => {
  const result = spawnSync('ffmpeg', ['-hide_banner', '-nostats', ...args], { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
  if (result.error) throw result.error;
  return `${result.stdout}\n${result.stderr}`;
};

const segments = (text, startKey, endKey) => {
  const starts = [...text.matchAll(new RegExp(`${startKey}[:=]\\s*([0-9.]+)`, 'g'))].map((match) => Number(match[1]));
  const ends = [...text.matchAll(new RegExp(`${endKey}[:=]\\s*([0-9.]+)`, 'g'))].map((match) => Number(match[1]));
  return starts.map((start, index) => ({ start, end: ends[index] ?? start, duration: (ends[index] ?? start) - start }));
};

// The publishing kit kit.py writes beside a video: OUT_BASE.srt, OUT_BASE.kit.md,
// OUT_BASE-thumb-N.png and OUT_BASE.kit.json (its own problems).
export function readKit(base) {
  const srtFile = `${base}.srt`;
  const srtText = fs.existsSync(srtFile) ? fs.readFileSync(srtFile, 'utf8') : '';
  const srt = /\d\d:\d\d:\d\d,\d{3} --> /.test(srtText);
  const first = srtText.match(/(\d\d):(\d\d):(\d\d),(\d{3}) --> /);
  const srtStart = first ? Number(first[1]) * 3600 + Number(first[2]) * 60 + Number(first[3]) + Number(first[4]) / 1000 : null;
  const text = fs.existsSync(`${base}.kit.md`) && /## Title\n\S/.test(fs.readFileSync(`${base}.kit.md`, 'utf8'));
  let thumbnails = 0;
  while (fs.existsSync(`${base}-thumb-${thumbnails + 1}.png`)) thumbnails += 1;
  const report = fs.existsSync(`${base}.kit.json`) ? JSON.parse(fs.readFileSync(`${base}.kit.json`, 'utf8')) : {};
  return { srt, srtStart, text, thumbnails, problems: report.problems || [] };
}

// Frame 0, the frame at opening.motionStartSeconds and the frame at 1 s, as small
// grey pictures: brightness of frame 0 and at 1 s, and the mean change in luma
// between frame 0 and each (0-255).
export function measureOpening(file, width, height, rules = ALL_RULES.opening || {}) {
  const [w, h] = height > width ? [108, 192] : [192, 108];
  const grab = (t) => {
    const result = spawnSync('ffmpeg', ['-v', 'error', '-ss', String(t), '-i', file, '-frames:v', '1',
      '-vf', `scale=${w}:${h},format=gray`, '-f', 'rawvideo', '-'], { maxBuffer: 1 << 24 });
    return result.status === 0 && result.stdout?.length === w * h ? result.stdout : null;
  };
  const frames = [0, rules.motionStartSeconds ?? 0.25, 1].map(grab);
  if (frames.some((frame) => !frame)) return null;
  const mean = (frame) => frame.reduce((sum, v) => sum + v, 0) / frame.length;
  const change = (a, b) => a.reduce((sum, v, i) => sum + Math.abs(v - b[i]), 0) / a.length;
  return { luma0: mean(frames[0]), luma1: mean(frames[2]), motionStart: change(frames[0], frames[1]), motionSecond: change(frames[0], frames[2]) };
}

export function measureVideo(file) {
  const probe = spawnSync('ffprobe', ['-v', 'error', '-show_entries', 'stream=codec_type,width,height:format=duration', '-of', 'json', file], { encoding: 'utf8' });
  if (probe.status !== 0) throw new Error(`ffprobe failed for ${file}: ${probe.stderr}`);
  const info = JSON.parse(probe.stdout);
  const hasAudio = (info.streams || []).some((stream) => stream.codec_type === 'audio');
  const picture = (info.streams || []).find((stream) => stream.codec_type === 'video') || {};

  const video = run(['-i', file, '-an', '-vf',
    // black and freeze runs on the full frame; the average brightness on a quarter-size copy (within 0.1/255 of
    // the full frame, and signalstats is nine tenths of the time of this pass)
    'blackdetect=d=0.1:pix_th=0.06,freezedetect=n=0.001:d=1,scale=iw/4:ih/4:flags=area+accurate_rnd,signalstats,metadata=print:key=lavfi.signalstats.YAVG',
    '-f', 'null', '-']);
  const lumas = [...video.matchAll(/lavfi\.signalstats\.YAVG=([0-9.]+)/g)].map((match) => Number(match[1]));
  const avgLuma = lumas.length ? lumas.reduce((sum, value) => sum + value, 0) / lumas.length : 0;
  const blackSegments = segments(video, 'black_start', 'black_end');
  const freezeStarts = [...video.matchAll(/freeze_start:\s*([0-9.]+)/g)].map((match) => Number(match[1]));
  const freezeEnds = [...video.matchAll(/freeze_end:\s*([0-9.]+)/g)].map((match) => Number(match[1]));
  const duration = Number(info.format?.duration) || 0;
  const freezeSegments = freezeStarts.map((start, index) => {
    const end = freezeEnds[index] ?? duration;
    return { start, end, duration: end - start };
  });

  let loudnessLufs = null;
  let speechStart = null;
  if (hasAudio) {
    const audio = run(['-i', file, '-vn', '-af', 'ebur128,silencedetect=n=-40dB:d=0.1', '-f', 'null', '-']);
    const integrated = [...audio.matchAll(/I:\s*(-?[0-9.]+) LUFS/g)].pop();
    loudnessLufs = integrated ? Number(integrated[1]) : null;
    // Sound starts where the opening silence (if any) ends.
    const opening = audio.match(/silence_start:\s*(-?[0-9.]+)[\s\S]*?silence_end:\s*([0-9.]+)/);
    speechStart = opening && Number(opening[1]) <= 0.05 ? Number(opening[2]) : 0;
  }
  const opening = measureOpening(file, Number(picture.width) || 0, Number(picture.height) || 0);
  return { file, duration, width: Number(picture.width) || 0, height: Number(picture.height) || 0,
    hasAudio, loudnessLufs, speechStart, avgLuma, blackSegments, freezeSegments, opening };
}

// The measurements of a file, kept in .cache/measure by content (and by this script's): A8, video-reviewer,
// video-approver and A10 each run QA on the same mp4. Scores are always computed fresh from the brief and rules.
export function measureCached(file, { dir = process.env.QA_CACHE_DIR || path.join(ROOT, '.cache', 'measure'), fresh = false } = {}) {
  const hash = crypto.createHash('sha256').update(fs.readFileSync(fileURLToPath(import.meta.url))).update(JSON.stringify(ALL_RULES.opening || {})).update(fs.readFileSync(file)).digest('hex');
  const saved = path.join(dir, `${hash}.json`);
  if (!fresh) {
    try { return { ...JSON.parse(fs.readFileSync(saved, 'utf8')), file }; } catch { /* not measured yet */ }
  }
  const measured = measureVideo(file);
  try { fs.mkdirSync(dir, { recursive: true }); fs.writeFileSync(saved, JSON.stringify(measured)); } catch { /* the cache is optional */ }
  return measured;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2);
  const preflightAt = args.indexOf('--preflight');
  const preflight = preflightAt !== -1;
  if (preflight) args.splice(preflightAt, 1);
  const fresh = args.includes('--fresh');
  if (fresh) args.splice(args.indexOf('--fresh'), 1);
  const scriptAt = args.indexOf('--script');
  const script = scriptAt === -1 ? null : JSON.parse(fs.readFileSync(args.splice(scriptAt, 2)[1], 'utf8'));
  const styleAt = args.indexOf('--style');
  const style = styleAt === -1 ? undefined : args.splice(styleAt, 2)[1];
  const layoutAt = args.indexOf('--layout');
  const layout = layoutAt === -1 ? undefined : JSON.parse(fs.readFileSync(args.splice(layoutAt, 2)[1], 'utf8')).layout;
  const genreAt = args.indexOf('--genre');
  const genre = genreAt === -1 ? undefined : args.splice(genreAt, 2)[1];
  const kitAt = args.indexOf('--kit');
  const kitBase = kitAt === -1 ? undefined : args.splice(kitAt, 2)[1];
  if (preflight) {
    const timelineFile = process.argv[process.argv.indexOf('--layout') + 1];
    if (!script || !layout) { console.error('--preflight needs --script and --layout timeline.json'); process.exit(1); }
    const timeline = JSON.parse(fs.readFileSync(timelineFile, 'utf8'));
    const [width, height] = timeline.format === 'long' ? [1920, 1080] : [1080, 1920];
    const kit = kitBase === undefined || kitBase === 'auto' ? undefined : readKit(kitBase);
    const result = scoreMeasurements({ duration: timeline.end, width, height, hasAudio: false }, script, { style, genre, layout, kit, preflight });
    console.log(`\npreflight (trước khi dựng đủ): ${result.pass ? 'PASS' : `FAIL (${result.failing.join(', ')})`}`);
    for (const [key, score] of Object.entries(result.scores)) {
      console.log(`  ${score >= TARGET_SCORE ? '✓' : '✗'} ${key.padEnd(10)} ${score.toFixed(1)}/10  ${result.notes[key]}`);
    }
    process.exit(result.pass ? 0 : 1);
  }
  const files = args;
  if (!files.length) {
    console.error('Usage: node tools/qa-video.mjs [--script brief.json] [--genre history|story|longform|explainer|challenge|habit] [--style name] [--layout timeline.json] [--kit OUT_BASE] [--fresh] <video.mp4> [...more.mp4]');
    process.exit(1);
  }
  let failed = false;
  for (const file of files) {
    if (!fs.existsSync(file)) {
      console.error(`Missing video: ${file}`);
      failed = true;
      continue;
    }
    const kit = kitBase === undefined ? undefined : readKit(kitBase === 'auto' ? file.replace(/\.mp4$/, '') : kitBase);
    const result = scoreMeasurements(measureCached(file, { fresh }), script, { style, genre, layout, kit });
    console.log(`\n${file}: ${result.pass ? 'PASS' : `FAIL (${result.failing.join(', ')})`}`);
    for (const [key, score] of Object.entries(result.scores)) {
      console.log(`  ${score >= TARGET_SCORE ? '✓' : '✗'} ${key.padEnd(10)} ${score.toFixed(1)}/10  ${result.notes[key]}`);
    }
    failed ||= !result.pass;
  }
  process.exit(failed ? 1 : 0);
}
