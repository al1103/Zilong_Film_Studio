#!/usr/bin/env node
// narrate-brief.mjs — turns each beat's `narration` into speech, stretches the
// beat so the voice fits, and writes one loudness-normalised track (-14 LUFS)
// that lines up frame for frame with the rendered video.
//
// Usage: node tools/narrate-brief.mjs <script.json> <narrated-script.json> <audio-dir>
//
// Voice: set OPUSCRAFT_TTS_CMD to a JSON array (no shell is used), e.g.
//   OPUSCRAFT_TTS_CMD='["edge-tts","--voice","vi-VN-HoaiMyNeural","--file","{textFile}","--write-media","{out}"]'
//   OPUSCRAFT_TTS_CMD='["piper","--model","vi_VN-vais1000-medium.onnx","--output_file","{out}"]'
// Placeholders: {textFile} {out} {lang} {text}. Commands without {textFile}/{text} get the text on stdin.
// Without it, English narration falls back to ffmpeg's built-in flite voice;
// other languages get no audio (captions still render). OPUSCRAFT_TTS=off skips.
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { NARRATION_LEAD, fitBeatToNarration, fitsBeats, getBriefMetadata, narratedBeatSeconds, narrationLanguage } from '../src/briefVideoUtils.js';
import { loadQualityConfig } from './quality-config.mjs';

export const TARGET_LUFS = -14;
const SAMPLE_RATE = 48000;

function run(command, args, options = {}) {
  const result = spawnSync(command, args, { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024, ...options });
  if (result.error) throw new Error(`${command} failed to start: ${result.error.message}`);
  if (result.status !== 0) {
    throw new Error(`${command} exited with ${result.status}: ${(result.stderr || '').trim().slice(-600)}`);
  }
  return result;
}

export function parseTtsCommand(raw) {
  if (!raw) return null;
  let parsed;
  try {
    parsed = JSON.parse(raw);
  } catch {
    throw new Error('OPUSCRAFT_TTS_CMD must be a JSON array, e.g. ["piper","--output_file","{out}"].');
  }
  if (!Array.isArray(parsed) || !parsed.length || !parsed.every((part) => typeof part === 'string' && part)) {
    throw new Error('OPUSCRAFT_TTS_CMD must be a non-empty JSON array of strings.');
  }
  return parsed;
}

export function fillTtsArgs(template, values) {
  return template.map((part) => part.replace(/\{(textFile|out|lang|text)\}/g, (_, key) => values[key]));
}

export function probeSeconds(file) {
  const { stdout } = run('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', file]);
  const seconds = Number(stdout.trim());
  if (!Number.isFinite(seconds) || seconds <= 0) throw new Error(`Could not read audio length of ${file}`);
  return seconds;
}

// Speech for one beat, trimmed of leading/trailing silence, as 48 kHz mono wav.
// The built-in voice can be changed for a style: OPUSCRAFT_FLITE_VOICE (slt, rms,
// kal, awb) and OPUSCRAFT_FLITE_TEMPO (1 = as spoken; measured: 1.23 brings rms to ~185 wpm while talking,
// 1.06 to ~165-175; make-comic.sh reads both from opuscraft.config.json).
export function fliteSettings(env = process.env) {
  const voice = env.OPUSCRAFT_FLITE_VOICE || 'slt';
  if (!['slt', 'rms', 'kal', 'kal16', 'awb'].includes(voice)) throw new Error(`Unknown flite voice "${voice}".`);
  const tempo = Number(env.OPUSCRAFT_FLITE_TEMPO || 1);
  if (!(tempo >= 0.5 && tempo <= 2)) throw new Error('OPUSCRAFT_FLITE_TEMPO must be between 0.5 and 2.');
  return { voice, tempo };
}

function synthesize({ text, lang, ttsCommand, dir, stem, flite = fliteSettings() }) {
  const key = crypto.createHash('sha1').update(JSON.stringify([text, lang, ttsCommand, ttsCommand ? null : flite])).digest('hex').slice(0, 12);
  const speechFile = path.join(dir, `${stem}-${key}.wav`);
  if (fs.existsSync(speechFile)) return speechFile;
  const textFile = path.join(dir, `${stem}-${key}.txt`);
  fs.writeFileSync(textFile, `${text}\n`);
  const rawFile = path.join(dir, `${stem}-${key}.tts`);
  let input;
  if (ttsCommand) {
    const [command, ...args] = fillTtsArgs(ttsCommand, { textFile, out: rawFile, lang, text });
    // Text goes on stdin only when the command doesn't read it from {textFile}/{text}.
    const readsText = ttsCommand.some((part) => /\{(textFile|text)\}/.test(part));
    run(command, args, { ...(readsText ? { stdio: ['ignore', 'pipe', 'pipe'] } : { input: text }), timeout: 180_000 });
    if (!fs.existsSync(rawFile) || fs.statSync(rawFile).size === 0) {
      throw new Error(`The TTS command did not write audio to {out} for beat "${stem}".`);
    }
    input = ['-i', rawFile];
  } else {
    // the filter can't take ":" or a backslash (every Windows path has both): name the file relative to ffmpeg's folder
    const name = path.basename(textFile);
    if (/['\\:]/.test(name)) throw new Error(`Unsupported characters in audio path ${textFile}`);
    input = ['-f', 'lavfi', '-i', `flite=textfile='${name}':voice=${flite.voice}`];
  }
  const trim = 'silenceremove=start_periods=1:start_threshold=-50dB:stop_periods=-1:stop_threshold=-50dB:stop_duration=0.3';
  const tempo = !ttsCommand && flite.tempo !== 1 ? `,atempo=${flite.tempo}` : '';
  run('ffmpeg', ['-y', '-loglevel', 'error', ...input, '-af', trim + tempo, '-ar', String(SAMPLE_RATE), '-ac', '1', path.resolve(speechFile)], ttsCommand ? {} : { cwd: dir });
  fs.rmSync(rawFile, { force: true });
  return speechFile;
}

function writeSegment({ speechFile, seconds, leadSeconds, out }) {
  const samples = Math.round(seconds * SAMPLE_RATE);
  const lead = Math.round(leadSeconds * 1000);
  const shape = `apad=whole_len=${samples},atrim=end_sample=${samples}`;
  const args = speechFile
    ? ['-i', speechFile, '-af', `adelay=${lead}:all=1,${shape}`]
    : ['-f', 'lavfi', '-i', `anullsrc=r=${SAMPLE_RATE}:cl=mono`, '-af', shape];
  run('ffmpeg', ['-y', '-loglevel', 'error', ...args, '-ar', String(SAMPLE_RATE), '-ac', '1', '-c:a', 'pcm_s16le', out]);
}

export function normalizeLoudness(input, output, target = TARGET_LUFS) {
  const base = `loudnorm=I=${target}:TP=-1.5:LRA=11`;
  const first = run('ffmpeg', ['-hide_banner', '-nostats', '-i', input, '-af', `${base}:print_format=json`, '-f', 'null', '-']);
  const match = first.stderr.match(/\{[\s\S]*?"input_i"[\s\S]*?\}/);
  if (!match) throw new Error('Could not measure narration loudness.');
  const m = JSON.parse(match[0]);
  const second = `${base}:measured_I=${m.input_i}:measured_TP=${m.input_tp}:measured_LRA=${m.input_lra}`
    + `:measured_thresh=${m.input_thresh}:offset=${m.target_offset}:linear=true`;
  run('ffmpeg', ['-y', '-loglevel', 'error', '-i', input, '-af', `${second},aresample=${SAMPLE_RATE}`,
    '-ac', '1', '-c:a', 'pcm_s16le', output]);
}

export function narrateBrief(script, audioDir, { fps = 30, env = process.env, log = console.error } = {}) {
  const lines = script.beats.map((beat) => (typeof beat.narration === 'string' ? beat.narration.trim() : ''));
  // A beat may carry `say`: the same line spelled for the voice ("eighteen fifteen"
  // for 1815, "Bloocher" for Blücher). Captions keep `narration`.
  const spoken = script.beats.map((beat, index) => (typeof beat.say === 'string' && beat.say.trim() ? beat.say.trim() : lines[index]));
  const enabled = loadQualityConfig({ env }).narration.enabled;
  if (!enabled || !lines.some(Boolean)) {
    return { script, track: null, reason: !enabled ? 'disabled' : 'no narration' };
  }
  const language = narrationLanguage(lines.join(' '));
  const ttsCommand = parseTtsCommand(env.OPUSCRAFT_TTS_CMD);
  if (!ttsCommand && language !== 'en') {
    log(`[narrate] Narration is "${language}" but OPUSCRAFT_TTS_CMD is not set; ffmpeg's built-in voice only speaks English.`);
    log('[narrate] Rendering without a voice track. See docs/narration.md to plug in a voice.');
    return { script, track: null, reason: 'no voice for language', language };
  }
  fs.mkdirSync(audioDir, { recursive: true });
  const defaultShot = Number(script.brief?.shot ?? 4.5);
  // Long-form films fit each beat to its narration (no fixed grid, no silences).
  const fit = fitsBeats(script);
  const beats = script.beats.map((beat, index) => {
    if (!lines[index]) return { ...beat };
    const stem = `beat-${String(index + 1).padStart(2, '0')}`;
    const speechFile = synthesize({ text: spoken[index], lang: language, ttsCommand, dir: audioDir, stem, flite: fliteSettings(env) });
    const speech = probeSeconds(speechFile);
    const requested = beat.durationSeconds ?? beat.shotSeconds ?? defaultShot;
    const timed = fit
      ? fitBeatToNarration(beat, requested, speech, { fps, tail: script.fitTail ?? undefined })
      : { ...beat, durationSeconds: Number(narratedBeatSeconds(requested, speech, fps).toFixed(4)) };
    return {
      ...timed,
      narrationSeconds: Number(speech.toFixed(3)),
      _speechFile: speechFile,
    };
  });
  const narrated = { ...script, beats: beats.map(({ _speechFile, ...beat }) => beat) };
  const { beatFrames } = getBriefMetadata(narrated, fps);
  const segments = beats.map((beat, index) => {
    const out = path.join(audioDir, `segment-${String(index + 1).padStart(2, '0')}.wav`);
    writeSegment({ speechFile: beat._speechFile, seconds: beatFrames[index] / fps, leadSeconds: NARRATION_LEAD, out });
    return out;
  });
  const list = path.join(audioDir, 'segments.txt');
  fs.writeFileSync(list, segments.map((file) => `file '${path.resolve(file)}'`).join('\n') + '\n');
  const joined = path.join(audioDir, 'joined.wav');
  run('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', joined]);
  const track = path.join(audioDir, 'narration.wav');
  normalizeLoudness(joined, track);
  return { script: narrated, track, language, reason: ttsCommand ? 'custom voice' : 'flite' };
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const [scriptPath, outPath, audioDir] = process.argv.slice(2);
  if (!scriptPath || !outPath || !audioDir) {
    console.error('Usage: node tools/narrate-brief.mjs <script.json> <narrated-script.json> <audio-dir>');
    process.exit(1);
  }
  const script = JSON.parse(fs.readFileSync(scriptPath, 'utf8'));
  const result = narrateBrief(script, audioDir);
  fs.mkdirSync(path.dirname(outPath), { recursive: true });
  fs.writeFileSync(outPath, `${JSON.stringify(result.script, null, 2)}\n`);
  console.log(JSON.stringify({ track: result.track, language: result.language ?? null, reason: result.reason }));
}
