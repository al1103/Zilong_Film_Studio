#!/usr/bin/env node
// qa-video.mjs — measure a rendered video against docs/output-rubric.md and
// fail when an automatically measurable criterion scores below the target.
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadQualityConfig } from './quality-config.mjs';

// The pass mark: qa.minScore in opuscraft.config.json (8), or OPUSCRAFT_QA_MIN.
export const TARGET_SCORE = loadQualityConfig().qa.minScore;

const clampScore = (value) => Math.max(0, Math.min(10, Math.round(value * 10) / 10));

// Pure scoring: takes measurements, returns a score per rubric criterion.
export function scoreMeasurements(m) {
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
  const brightness = y < 35 ? 10 - (35 - y) / 4 : y > 90 ? 10 - (y - 90) / 6 : 10;
  const longestBlack = Math.max(0, ...(m.blackSegments || []).map((s) => s.duration));
  const blackPenalty = longestBlack > 0.5 ? Math.min(5, (longestBlack - 0.5) * 2) : 0;
  scores.brightness = clampScore(brightness - blackPenalty);
  notes.brightness = `average luma ${y.toFixed(1)}/255; longest black run ${longestBlack.toFixed(2)}s`;

  const freezes = (m.freezeSegments || []).filter((s) => s.duration >= 1.5);
  const longestFreeze = Math.max(0, ...freezes.map((s) => s.duration));
  scores.pacing = clampScore(10 - freezes.length * 1.5 - Math.max(0, longestFreeze - 1.5));
  notes.pacing = `${freezes.length} still segment(s) ≥1.5s; longest ${longestFreeze.toFixed(2)}s`;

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

export function measureVideo(file) {
  const probe = spawnSync('ffprobe', ['-v', 'error', '-show_entries', 'stream=codec_type:format=duration', '-of', 'json', file], { encoding: 'utf8' });
  if (probe.status !== 0) throw new Error(`ffprobe failed for ${file}: ${probe.stderr}`);
  const info = JSON.parse(probe.stdout);
  const hasAudio = (info.streams || []).some((stream) => stream.codec_type === 'audio');

  const video = run(['-i', file, '-an', '-vf',
    'signalstats,metadata=print:key=lavfi.signalstats.YAVG,blackdetect=d=0.1:pix_th=0.06,freezedetect=n=0.001:d=1',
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
  if (hasAudio) {
    const audio = run(['-i', file, '-vn', '-af', 'ebur128', '-f', 'null', '-']);
    const integrated = [...audio.matchAll(/I:\s*(-?[0-9.]+) LUFS/g)].pop();
    loudnessLufs = integrated ? Number(integrated[1]) : null;
  }
  return { file, duration, hasAudio, loudnessLufs, avgLuma, blackSegments, freezeSegments };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const files = process.argv.slice(2);
  if (!files.length) {
    console.error('Usage: node tools/qa-video.mjs <video.mp4> [...more.mp4]');
    process.exit(1);
  }
  let failed = false;
  for (const file of files) {
    if (!fs.existsSync(file)) {
      console.error(`Missing video: ${file}`);
      failed = true;
      continue;
    }
    const result = scoreMeasurements(measureVideo(file));
    console.log(`\n${file}: ${result.pass ? 'PASS' : `FAIL (${result.failing.join(', ')})`}`);
    for (const [key, score] of Object.entries(result.scores)) {
      console.log(`  ${score >= TARGET_SCORE ? '✓' : '✗'} ${key.padEnd(10)} ${score.toFixed(1)}/10  ${result.notes[key]}`);
    }
    failed ||= !result.pass;
  }
  process.exit(failed ? 1 : 0);
}
