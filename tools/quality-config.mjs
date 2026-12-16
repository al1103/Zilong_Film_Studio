#!/usr/bin/env node
// quality-config.mjs — the quality defaults every new title uses, read from
// opuscraft.config.json, with one environment variable per setting to override
// it for a single run (see README, "Cấu hình chất lượng mặc định").
//   node tools/quality-config.mjs              -> the resolved settings as JSON
//   node tools/quality-config.mjs scenes.backend -> one value, for shell scripts
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const DEFAULT_CONFIG_PATH = path.join(ROOT, 'opuscraft.config.json');

const BACKENDS = ['auto', 'blender', 'three'];
const MOTIONS = ['continuous', 'stills'];
const FIGURES = ['rigged', 'simple'];

function positiveInt(value, name) {
  const n = Number(value);
  if (!Number.isInteger(n) || n < 1) throw new Error(`${name} must be a whole number of at least 1, got ${value}`);
  return n;
}

function oneOf(value, allowed, name) {
  if (!allowed.includes(value)) throw new Error(`${name} must be one of ${allowed.join(', ')}, got ${value}`);
  return value;
}

function resolution(value, name) {
  const pair = typeof value === 'string' ? value.split('x') : value;
  if (!Array.isArray(pair) || pair.length !== 2) throw new Error(`${name} must look like 1080x1920`);
  return pair.map((v) => positiveInt(v, name));
}

// file: the parsed config (defaults to opuscraft.config.json, or the file named
// by OPUSCRAFT_CONFIG); env: overrides for this run.
function tempo(value, name) {
  const n = Number(value);
  if (!(n >= 0.5 && n <= 2)) throw new Error(`${name} must be between 0.5 and 2`);
  return n;
}

export function loadQualityConfig({ env = process.env, file } = {}) {
  const config = file || JSON.parse(fs.readFileSync(env.OPUSCRAFT_CONFIG || DEFAULT_CONFIG_PATH, 'utf8'));
  const scenes = config.scenes || {};
  const pick = (envName, fallback) => (env[envName] !== undefined && env[envName] !== '' ? env[envName] : fallback);
  const tts = env.OPUSCRAFT_TTS;
  return {
    scenes: {
      backend: oneOf(pick('BRIEF_RENDERER', scenes.backend ?? 'auto'), BACKENDS, 'scenes.backend (BRIEF_RENDERER)'),
      motion: oneOf(pick('OPUSCRAFT_SCENE_MOTION', scenes.motion ?? 'continuous'), MOTIONS, 'scenes.motion (OPUSCRAFT_SCENE_MOTION)'),
      framesPerBeat: positiveInt(pick('OPUSCRAFT_SCENE_FRAMES', scenes.framesPerBeat ?? 90), 'scenes.framesPerBeat (OPUSCRAFT_SCENE_FRAMES)'),
      resolution: resolution(pick('BLENDER_SHOT_RES', scenes.resolution ?? [1080, 1920]), 'scenes.resolution (BLENDER_SHOT_RES)'),
      samples: positiveInt(pick('BLENDER_SHOT_SAMPLES', scenes.samples ?? 16), 'scenes.samples (BLENDER_SHOT_SAMPLES)'),
      figures: oneOf(pick('OPUSCRAFT_FIGURES', scenes.figures ?? 'rigged'), FIGURES, 'scenes.figures (OPUSCRAFT_FIGURES)'),
    },
    grade: {
      targetLuma: Number(pick('OPUSCRAFT_TARGET_LUMA', config.grade?.targetLuma ?? 55)),
    },
    narration: {
      enabled: tts === 'off' ? false : tts === 'on' ? true : config.narration?.enabled !== false,
      // Also deliver <out>-no-voice.mp4 (music and effects only) beside the .srt,
      // for a voice recorded by hand. NO_VOICE=0 or 1 overrides it for one run.
      noVoiceCut: env.NO_VOICE === '0' ? false : env.NO_VOICE === '1' ? true : config.narration?.noVoiceCut === true,
      // Speed of the built-in reference voice (flite rms, ffmpeg atempo): Shorts ~185 words
      // a minute while talking, long-form ~165-175. OPUSCRAFT_FLITE_TEMPO overrides both.
      shortTempo: tempo(pick('OPUSCRAFT_FLITE_TEMPO', config.narration?.shortTempo ?? 1.23), 'narration.shortTempo (OPUSCRAFT_FLITE_TEMPO)'),
      longTempo: tempo(pick('OPUSCRAFT_FLITE_TEMPO', config.narration?.longTempo ?? 1.06), 'narration.longTempo (OPUSCRAFT_FLITE_TEMPO)'),
    },
    qa: {
      minScore: Number(pick('OPUSCRAFT_QA_MIN', config.qa?.minScore ?? 8)),
      brightness: { default: [35, 90], 'comic-history': [120, 190], ...(config.qa?.brightness || {}) },
    },
  };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    const settings = loadQualityConfig();
    const key = process.argv[2];
    if (!key) {
      console.log(JSON.stringify(settings, null, 2));
    } else {
      const value = key.split('.').reduce((node, part) => (node == null ? undefined : node[part]), settings);
      if (value === undefined) throw new Error(`Unknown setting ${key}`);
      console.log(Array.isArray(value) ? value.join('x') : String(value));
    }
  } catch (error) {
    console.error(error.message);
    process.exit(1);
  }
}
