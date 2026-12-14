#!/usr/bin/env node
// exposure.mjs — how much grade.sh should lift a render so its average luma
// lands in the rubric's 35–90 band. Prints a gamma for ffmpeg's eq filter.
// Luma is measured through the same rgb24 -> yuv420p conversion grade.sh uses,
// so it matches what qa-video.mjs reads from the encoded video.
// Usage: node tools/exposure.mjs <frames-pattern|video> [targetLuma]
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { loadQualityConfig } from './quality-config.mjs';

export const TARGET_LUMA = loadQualityConfig().grade.targetLuma;
const BLACK = 16; // video black level; luma below it carries no picture
const RANGE = 219;
export const MAX_GAMMA = 2.4;

// eq's gamma maps v -> v^(1/gamma) on the 0..1 signal; solve it for the mean,
// measured above video black so near-black renders get a real lift.
export function exposureGamma(avgLuma, target = TARGET_LUMA) {
  const avg = Number(avgLuma);
  if (!Number.isFinite(avg) || avg >= target) return 1;
  const signal = Math.max(0.004, (avg - BLACK) / RANGE);
  const gamma = Math.log(signal) / Math.log((target - BLACK) / RANGE);
  return Number(Math.min(MAX_GAMMA, Math.max(1, gamma)).toFixed(3));
}

export function measureAverageLuma(input) {
  const pattern = /%0?\d*d/.test(input);
  const args = ['-hide_banner', '-nostdin', ...(pattern ? ['-framerate', '30'] : []), '-i', input,
    '-vf', 'fps=3,scale=320:-2,format=rgb24,format=yuv420p,signalstats,metadata=print:key=lavfi.signalstats.YAVG', '-f', 'null', '-'];
  const { stderr, status } = spawnSync('ffmpeg', args, { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
  if (status !== 0) throw new Error(`Could not measure brightness of ${input}`);
  const values = [...stderr.matchAll(/YAVG=([\d.]+)/g)].map((m) => Number(m[1]));
  if (!values.length) throw new Error(`No frames measured in ${input}`);
  return values.reduce((sum, v) => sum + v, 0) / values.length;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const [input, target] = process.argv.slice(2);
  if (!input) {
    console.error('Usage: node tools/exposure.mjs <frames-pattern|video> [targetLuma]');
    process.exit(1);
  }
  console.log(exposureGamma(measureAverageLuma(input), target ? Number(target) : TARGET_LUMA));
}
