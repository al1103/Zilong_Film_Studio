import assert from 'node:assert/strict';
import test from 'node:test';
import { loadQualityConfig } from '../tools/quality-config.mjs';

test('the repository config sets the quality defaults for every title', () => {
  const q = loadQualityConfig({ env: {} });
  assert.deepEqual(q.scenes, {
    backend: 'auto', motion: 'continuous', framesPerBeat: 90, resolution: [1080, 1920], samples: 16, figures: 'rigged',
  });
  assert.equal(q.grade.targetLuma, 55);
  assert.equal(q.narration.enabled, true);
  assert.equal(q.narration.noVoiceCut, true);
  assert.equal(q.qa.minScore, 8);
});

test('NO_VOICE turns the music-only cut off or on for one run', () => {
  assert.equal(loadQualityConfig({ env: { NO_VOICE: '0' } }).narration.noVoiceCut, false);
  assert.equal(loadQualityConfig({ env: { NO_VOICE: '1' }, file: {} }).narration.noVoiceCut, true);
  assert.equal(loadQualityConfig({ env: {}, file: {} }).narration.noVoiceCut, false);
});

test('the reference voice speed: config defaults, a custom file, the env override and its limits', () => {
  const q = loadQualityConfig({ env: {} });
  assert.equal(q.narration.shortTempo, 1.23);
  assert.equal(q.narration.longTempo, 1.06);
  const fallback = loadQualityConfig({ env: {}, file: {} }).narration;
  assert.deepEqual([fallback.shortTempo, fallback.longTempo], [1.23, 1.06]);
  const custom = loadQualityConfig({ env: {}, file: { narration: { shortTempo: 1.15, longTempo: 1 } } }).narration;
  assert.deepEqual([custom.shortTempo, custom.longTempo], [1.15, 1]);
  const forced = loadQualityConfig({ env: { OPUSCRAFT_FLITE_TEMPO: '1.4' } }).narration;
  assert.deepEqual([forced.shortTempo, forced.longTempo], [1.4, 1.4]);
  assert.throws(() => loadQualityConfig({ env: { OPUSCRAFT_FLITE_TEMPO: '3' } }), /between 0.5 and 2/);
  assert.throws(() => loadQualityConfig({ env: {}, file: { narration: { shortTempo: 0.2 } } }), /shortTempo/);
});

test('environment variables override one run', () => {
  const q = loadQualityConfig({
    env: {
      BRIEF_RENDERER: 'three', OPUSCRAFT_SCENE_MOTION: 'stills', OPUSCRAFT_SCENE_FRAMES: '48', BLENDER_SHOT_RES: '360x640',
      BLENDER_SHOT_SAMPLES: '8', OPUSCRAFT_FIGURES: 'simple', OPUSCRAFT_TARGET_LUMA: '60', OPUSCRAFT_TTS: 'off', OPUSCRAFT_QA_MIN: '9',
    },
  });
  assert.deepEqual(q.scenes, {
    backend: 'three', motion: 'stills', framesPerBeat: 48, resolution: [360, 640], samples: 8, figures: 'simple',
  });
  assert.equal(q.grade.targetLuma, 60);
  assert.equal(q.narration.enabled, false);
  assert.equal(q.qa.minScore, 9);
});

test('a config file can turn narration off and OPUSCRAFT_TTS=on turns it back on', () => {
  const file = { narration: { enabled: false } };
  assert.equal(loadQualityConfig({ env: {}, file }).narration.enabled, false);
  assert.equal(loadQualityConfig({ env: { OPUSCRAFT_TTS: 'on' }, file }).narration.enabled, true);
});

test('bad values are refused with the setting named', () => {
  assert.throws(() => loadQualityConfig({ env: { BLENDER_SHOT_RES: '360' } }), /BLENDER_SHOT_RES/);
  assert.throws(() => loadQualityConfig({ env: { OPUSCRAFT_SCENE_MOTION: 'loop' } }), /OPUSCRAFT_SCENE_MOTION/);
  assert.throws(() => loadQualityConfig({ env: { OPUSCRAFT_SCENE_FRAMES: '0' } }), /OPUSCRAFT_SCENE_FRAMES/);
});

test('the delivered file: no voice, only ambience, foley and hard SFX, music kept apart (owner 18/12)', () => {
  const d = loadQualityConfig({ env: {} }).delivery;
  assert.deepEqual(d, { voice: false, audio: ['ambience', 'foley', 'sfx'], music: false, musicStem: true });
  assert.equal(loadQualityConfig({ env: { DELIVER_MUSIC: '1' } }).delivery.music, true);
  assert.deepEqual(loadQualityConfig({ env: { DELIVER_MUSIC: '1' } }).delivery.audio, ['ambience', 'foley', 'sfx', 'music']);
  assert.equal(loadQualityConfig({ env: { DELIVER_MUSIC: '0' }, file: {} }).delivery.music, false);
  assert.equal(loadQualityConfig({ env: {}, file: {} }).delivery.music, true, 'a config with no delivery keeps the old full mix');
  assert.throws(() => loadQualityConfig({ env: {}, file: { delivery: { audio: ['voiceover'] } } }), /delivery.audio/);
});

test('the mix steps read delivery.music: make-comic, make-habit and make-roblox leave the music out of the delivered file', async () => {
  const fs = await import('node:fs');
  for (const script of ['make-comic.sh', 'make-habit.sh', 'make-roblox.sh', 'tools/comic-history/parts.sh']) {
    assert.match(fs.readFileSync(script, 'utf8'), /quality-config\.mjs delivery\.music/, script);
  }
});
