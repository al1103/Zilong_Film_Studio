#!/usr/bin/env node
// look-at.mjs — eyes for an agent whose model cannot read pictures (deepseek-v4-pro, or any
// text-only model). Sends frames to a model that can (tools/llm.mjs) and prints, per frame,
// what is visibly there and what is wrong. The agent still does the judging.
//
//   node tools/look-at.mjs shot-01.png shot-02.png ...            describe each frame
//   node tools/look-at.mjs --brief BRIEF.json PREVIEW_DIR         habit briefs: also compare with each shot's "see"
//   node tools/look-at.mjs VIDEO.mp4 --at 0,0.25,1,12.5           frames of a video, by second
//        [--ask "a question about every frame"] [--json out.json]
//
// Exit 0: every frame was looked at. Exit 2: it could not look (no credentials, network):
// write "không chấm được" for what depends on the picture; do not guess.
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { makeClient } from './llm.mjs';
import { DEFAULT_MODEL, responseText } from './review-script.mjs';

export const BATCH = 12;
const EYES = 'You are the eyes of a reviewer who cannot see pictures. Report only what is visibly in each frame. Never guess what is hidden, and say "unsure" when a detail cannot be made out.';

export function eyesSchema() {
  const text = { type: 'string' };
  return {
    type: 'object', additionalProperties: false, required: ['frames'],
    properties: { frames: { type: 'array', items: {
      type: 'object', additionalProperties: false,
      required: ['frame', 'shows', 'text', 'problems', 'matches', 'answer'],
      properties: { frame: { type: 'integer' }, shows: text, text, problems: { type: 'array', items: text }, matches: { type: 'string', enum: ['yes', 'partly', 'no', 'not asked'] }, answer: text },
    } } },
  };
}

export function buildContent(frames, { ask = '' } = {}) {
  const content = [{ type: 'text', text: [
    `${frames.length} frames of short videos follow, each after its number. For each frame return:`,
    '- shows: the subject, pose, place, camera distance and light, in one or two sentences;',
    '- text: the words readable on screen, exactly, or "";',
    '- problems: each visible fault, where it is: text over a face or cut off, text too close in colour to its background, subject cropped, empty or solid frame, broken or intersecting 3D meshes, burnt white or crushed black areas, important things in the bottom 20% or under the right-hand buttons;',
    '- matches: whether the frame shows its "Must show" line (yes, partly, no), or "not asked" when it has none;',
    `- answer: ${ask ? `the answer to this question for the frame: ${ask}` : '""'}.`,
  ].join('\n') }];
  for (const f of frames) {
    content.push({ type: 'text', text: `Frame ${f.n}.${f.see ? ` Must show: ${f.see}` : ''}` });
    content.push({ type: 'image', source: { type: 'base64', media_type: 'image/jpeg', data: f.jpeg.toString('base64') } });
  }
  return content;
}

// Small JPEGs: the vision model shrinks a frame to about 1300x1300 pixels anyway.
function jpeg(file, at) {
  const run = spawnSync('ffmpeg', ['-v', 'error', ...(at === undefined ? [] : ['-ss', String(at)]), '-i', file, '-frames:v', '1', '-vf', "scale='min(1080,iw)':-2", '-q:v', '3', '-f', 'image2pipe', '-c:v', 'mjpeg', '-'], { maxBuffer: 1 << 26 });
  if (run.status !== 0 || !run.stdout.length) throw new Error(`cannot read ${file}${at === undefined ? '' : ` at ${at}s`}: ${String(run.stderr).trim().slice(0, 200)}`);
  return run.stdout;
}

export function collect(inputs, { at, brief } = {}) {
  const frames = [];
  for (const input of inputs) {
    if (!fs.existsSync(input)) throw new Error(`no such file: ${input}`);
    if (fs.statSync(input).isDirectory()) {
      const shots = fs.readdirSync(input).filter((f) => /^shot-\d+\.png$/.test(f)).sort();
      if (!shots.length) throw new Error(`no shot-NN.png in ${input}`);
      for (const f of shots) frames.push({ name: f, file: path.join(input, f), see: brief?.habit?.shots?.[Number(f.match(/\d+/)[0]) - 1]?.see });
    } else if (/\.(mp4|mov|mkv|webm)$/i.test(input)) {
      if (!at?.length) throw new Error('a video needs --at with the seconds to look at, like --at 0,1,12.5');
      for (const t of at) frames.push({ name: `${path.basename(input)} @${t}s`, file: input, at: t });
    } else frames.push({ name: path.basename(input), file: input });
  }
  return frames.map((f, i) => ({ ...f, n: i + 1 }));
}

export async function lookAt(frames, { client, model = process.env.OPUSCRAFT_MODEL || DEFAULT_MODEL, ask } = {}) {
  client ||= await makeClient({ task: 'look-at', cache: true });
  const batches = [];
  for (let i = 0; i < frames.length; i += BATCH) batches.push(frames.slice(i, i + BATCH));
  const answers = await Promise.all(batches.map(async (batch) => {
    const withPictures = batch.map((f) => ({ ...f, jpeg: f.jpeg || jpeg(f.file, f.at) }));
    const message = await client.beta.messages.stream({
      model, max_tokens: 16000, betas: ['server-side-fallback-2026-07-01'], fallbacks: 'default',
      output_config: { effort: 'high', format: { type: 'json_schema', schema: eyesSchema() } },
      system: EYES, messages: [{ role: 'user', content: buildContent(withPictures, { ask }) }],
    }).finalMessage();
    return JSON.parse(responseText(message)).frames;
  }));
  const seen = new Map(answers.flat().map((a) => [a.frame, a]));
  const missing = frames.filter((f) => !seen.has(f.n));
  if (missing.length) throw new Error(`no answer for ${missing.map((f) => f.name).join(', ')}`);
  return frames.map((f) => ({ ...seen.get(f.n), name: f.name }));
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2);
  const flag = (name) => { const i = args.indexOf(name); return i === -1 ? undefined : args.splice(i, 2)[1]; };
  const ask = flag('--ask');
  const at = flag('--at')?.split(',').map(Number).filter(Number.isFinite);
  const briefPath = flag('--brief');
  const out = flag('--json');
  try {
    if (!args.length) throw new Error('usage: node tools/look-at.mjs <image|PREVIEW_DIR|video.mp4 --at 0,1>... [--brief BRIEF.json] [--ask "..."] [--json out.json]');
    const frames = collect(args, { at, brief: briefPath ? JSON.parse(fs.readFileSync(briefPath, 'utf8')) : undefined });
    const seen = await lookAt(frames, { ask });
    if (out) fs.writeFileSync(out, `${JSON.stringify(seen, null, 1)}\n`);
    for (const s of seen) console.log([`## ${s.name}`, s.shows, s.text && `Text: ${s.text}`, s.matches !== 'not asked' && `Matches its line: ${s.matches}`, s.problems.length && `Problems: ${s.problems.join('; ')}`, s.answer && `Answer: ${s.answer}`].filter(Boolean).join('\n'));
  } catch (error) {
    console.error(`[look-at] could not look: ${error.message}`);
    process.exitCode = 2;
  }
}
