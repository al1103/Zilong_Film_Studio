import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import {
  NARRATION_LEAD,
  chunkCaption,
  findActiveCaption,
  getBriefMetadata,
  getCaptionCues,
  narratedBeatSeconds,
  narrationLanguage,
} from '../src/briefVideoUtils.js';
import { fillTtsArgs, narrateBrief, parseTtsCommand, probeSeconds } from '../tools/narrate-brief.mjs';
import { measureVideo } from '../tools/qa-video.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const BRIEF = { subject: 'text', archetype: 'story', rhythm: 'vo', shot: 1.5, energy: 'mid', vertical: true };
const quiet = () => {};

function loudness(file) {
  const result = spawnSync('ffmpeg', ['-hide_banner', '-nostats', '-i', file, '-af', 'ebur128', '-f', 'null', '-'], { encoding: 'utf8' });
  const match = result.stderr.match(/Integrated loudness:\s*\n\s*I:\s*(-?[\d.]+) LUFS/);
  return Number(match[1]);
}

test('narration language, beat length and caption chunks', () => {
  assert.equal(narrationLanguage('Đêm 13/3/1954, chiến dịch mở màn.'), 'vi');
  assert.equal(narrationLanguage('The radio picked up a signal.'), 'en');

  // Speech longer than the requested shot stretches the beat to a whole frame.
  assert.equal(narratedBeatSeconds(2.5, 3.01, 30), Math.ceil((NARRATION_LEAD + 3.01 + 0.45) * 30) / 30);
  // A longer requested shot is kept.
  assert.equal(narratedBeatSeconds(6, 1.2, 30), 6);
  assert.throws(() => narratedBeatSeconds(undefined, 0), /requested duration or narration/);

  const text = 'Đêm 13/3/1954, chiến dịch Điện Biên Phủ mở màn. Pháo binh bắn vào cứ điểm Him Lam suốt nhiều giờ liền.';
  const chunks = chunkCaption(text, 32);
  assert.ok(chunks.length >= 3);
  assert.ok(chunks.every((chunk) => chunk.length <= 32 + 6));
  assert.equal(chunks.join(' '), text.replace(/\s+/g, ' '));
  assert.deepEqual(chunkCaption(''), []);
  assert.ok(chunks.every((chunk) => chunk.split(' ').length <= 4));
  assert.deepEqual(chunkCaption('Three hundred men held the pass for two whole days.'),
    ['Three hundred men held', 'the pass for', 'two whole days.']);
  assert.deepEqual(chunkCaption('Seven thousand Greeks blocked the road.'), ['Seven thousand Greeks', 'blocked the road.']);
});

test('caption cues follow the voice inside the beat', () => {
  const beat = { narration: 'One short line. Then a second, longer sentence for the viewer.', narrationSeconds: 3 };
  const cues = getCaptionCues(beat, 120, 30);
  assert.ok(cues.length >= 2);
  assert.equal(cues[0].startFrame, Math.round(NARRATION_LEAD * 30));
  for (let i = 1; i < cues.length; i += 1) assert.equal(cues[i].startFrame, cues[i - 1].endFrame);
  assert.ok(cues.at(-1).endFrame <= 120);
  assert.ok(cues.at(-1).endFrame >= Math.round((NARRATION_LEAD + 3) * 30));
  assert.equal(findActiveCaption(cues, 0), null);
  assert.equal(findActiveCaption(cues, cues[0].startFrame).text, cues[0].text);
  assert.deepEqual(getCaptionCues({ title: 'no voice' }, 90), []);
});

test('TTS command is a JSON argv with placeholders, never a shell string', () => {
  assert.equal(parseTtsCommand(''), null);
  assert.throws(() => parseTtsCommand('piper --out x.wav'), /JSON array/);
  assert.throws(() => parseTtsCommand('[]'), /non-empty/);
  const template = parseTtsCommand('["say","-o","{out}","--lang","{lang}","-f","{textFile}"]');
  assert.deepEqual(fillTtsArgs(template, { out: '/a.wav', lang: 'vi', textFile: '/t.txt', text: 'x' }),
    ['say', '-o', '/a.wav', '--lang', 'vi', '-f', '/t.txt']);
});

test('English narration stretches beats and writes a -14 LUFS track that matches the video length', () => {
  const dir = mkdtempSync(path.join(os.tmpdir(), 'opuscraft-narrate-'));
  try {
    const script = {
      name: 'narr-test',
      brief: BRIEF,
      beats: [
        { id: 'a', title: 'One', narration: 'The radio picked up a signal at midnight.' },
        { id: 'b', title: 'Two' },
        { id: 'c', title: 'Three', durationSeconds: 6, narration: 'Nobody answered.' },
      ],
    };
    const result = narrateBrief(script, path.join(dir, 'audio'), { env: {}, log: quiet });
    const [a, b, c] = result.script.beats;
    assert.ok(a.durationSeconds > 1.5 && a.narrationSeconds > 1);
    assert.ok(a.durationSeconds >= NARRATION_LEAD + a.narrationSeconds);
    assert.equal(b.durationSeconds, undefined);
    assert.equal(c.durationSeconds, 6);
    const { durationInFrames } = getBriefMetadata(result.script, 30);
    assert.ok(Math.abs(probeSeconds(result.track) - durationInFrames / 30) < 0.01);
    assert.ok(Math.abs(loudness(result.track) + 14) <= 1);

    // The analyzer accepts the narrated script (narrationSeconds is a known field).
    const narratedPath = path.join(dir, 'narrated.json');
    writeFileSync(narratedPath, JSON.stringify(result.script));
    const selectionPath = path.join(dir, 'selection.json');
    const analyze = spawnSync('node', [path.join(ROOT, 'tools', 'analyze-brief.mjs'), narratedPath, selectionPath], { encoding: 'utf8' });
    assert.equal(analyze.status, 0, analyze.stderr);
    const selection = JSON.parse(readFileSync(selectionPath, 'utf8'));
    assert.equal(selection.video.durationInFrames, durationInFrames);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('a configured voice command is used for Vietnamese; without one there is no track', () => {
  const dir = mkdtempSync(path.join(os.tmpdir(), 'opuscraft-narrate-vi-'));
  try {
    const script = { name: 'vi', brief: BRIEF, beats: [{ id: 'a', title: 'A', narration: 'Chiến dịch mở màn.' }] };
    const none = narrateBrief(script, path.join(dir, 'none'), { env: {}, log: quiet });
    assert.equal(none.track, null);
    assert.equal(none.script, script);

    const fakeVoice = JSON.stringify(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'sine=frequency=330:duration=1.2', '-f', 'wav', '{out}']);
    const voiced = narrateBrief(script, path.join(dir, 'voiced'), { env: { OPUSCRAFT_TTS_CMD: fakeVoice }, log: quiet });
    assert.equal(voiced.language, 'vi');
    assert.ok(Math.abs(voiced.script.beats[0].narrationSeconds - 1.2) < 0.05);
    assert.ok(Math.abs(loudness(voiced.track) + 14) <= 1);

    const off = narrateBrief(script, path.join(dir, 'off'), { env: { OPUSCRAFT_TTS: 'off', OPUSCRAFT_TTS_CMD: fakeVoice }, log: quiet });
    assert.equal(off.track, null);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('grade.sh muxes the narration track and the QA audio check passes', () => {
  const dir = mkdtempSync(path.join(os.tmpdir(), 'opuscraft-mux-'));
  try {
    const script = { name: 'mux', brief: BRIEF, beats: [{ id: 'a', title: 'A', narration: 'Tonight the signal comes back.' }] };
    const { track, script: narrated } = narrateBrief(script, path.join(dir, 'audio'), { env: {}, log: quiet });
    const seconds = getBriefMetadata(narrated, 30).durationInFrames / 30;
    const frames = path.join(dir, 'frames');
    spawnSync('mkdir', ['-p', frames]);
    const make = spawnSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'lavfi', '-i', `testsrc2=s=270x480:r=30:d=${seconds}`,
      '-q:v', '4', path.join(frames, 'element-%03d.jpeg')], { encoding: 'utf8' });
    assert.equal(make.status, 0, make.stderr);
    const out = path.join(dir, 'out.mp4');
    const grade = spawnSync('bash', [path.join(ROOT, 'grade.sh'), path.join(frames, 'element-%03d.jpeg'), out], {
      encoding: 'utf8', env: { ...process.env, AUDIO: track, STYLE: 'dark-keynote' },
    });
    assert.equal(grade.status, 0, grade.stderr);
    const measured = measureVideo(out);
    assert.equal(measured.hasAudio, true);
    assert.ok(Math.abs(measured.loudnessLufs + 14) <= 1);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('captions sit in the 9:16 safe zone at a legible size', async () => {
  const { captionLayout } = await import('../src/briefVideoUtils.js');
  const v = captionLayout(1080, 1920);
  assert.ok(v.fontSize >= 1080 * 0.045);
  assert.ok(v.bottom >= 1920 * 0.2);
  assert.ok(v.right >= 1080 * 0.12);
  const h = captionLayout(1280, 720);
  assert.ok(h.fontSize >= 720 * 0.05 && h.bottom > 0);
});
