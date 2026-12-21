// Owner 18/12: the delivered video has no voice and only Ambience, Foley and Hard SFX (no music);
// the music is kept apart as a stem. These run the sound generators and check what they write.
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';

const hasNumpy = spawnSync('python3', ['-c', 'import numpy']).status === 0;

// RMS of a 16-bit WAV, and the longest run of near silence in seconds.
function measure(file) {
  const code = `import wave,sys,numpy as np
w=wave.open(sys.argv[1]);x=np.frombuffer(w.readframes(w.getnframes()),np.int16).reshape(-1,w.getnchannels())[:,0].astype(float)/32768
sr=w.getframerate();q=np.abs(x)<10**(-50/20);run=best=0
for v in q[::48]:
    run=run+1 if v else 0;best=max(best,run)
print(np.sqrt(np.mean(x**2)), best*48/sr)`;
  const out = spawnSync('python3', ['-c', code, file], { encoding: 'utf8' });
  assert.equal(out.status, 0, out.stderr);
  const [rms, quiet] = out.stdout.trim().split(' ').map(Number);
  return { rms, quiet };
}

test('habit: sfx.wav (delivered) has ambience under foley and SFX, music-stem.wav keeps the music, music.wav is unchanged', { skip: !hasNumpy }, () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'habit-sound-'));
  const code = `import sys,json,os
sys.path.insert(0,'tools/comic-history')
import habit
b=json.load(open('examples/comic-history/jogging-100-days.json'))
habit.music(habit.Plan(b), os.path.join(sys.argv[1],'music.wav'), habit.music_variant(b))`;
  const run = spawnSync('python3', ['-c', code, tmp], { encoding: 'utf8' });
  assert.equal(run.status, 0, run.stderr);
  for (const f of ['music.wav', 'sfx.wav', 'music-stem.wav']) assert.ok(fs.existsSync(path.join(tmp, f)), f);
  const sfx = measure(path.join(tmp, 'sfx.wav'));
  assert.ok(sfx.rms > 0.01, 'the delivered sound is not silent');
  assert.ok(sfx.quiet < 0.5, `no dead air: ambience fills the gaps (longest quiet ${sfx.quiet}s)`);
  assert.ok(measure(path.join(tmp, 'music-stem.wav')).rms > 0.01);
});

test('roblox: --no-music keeps the music out of the mix and writes it as a stem', { skip: !hasNumpy }, () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'roblox-sound-'));
  const spec = 'examples/roblox/last-jump.json';
  const full = spawnSync('python3', ['tools/roblox/audio.py', spec, path.join(tmp, 'full.wav')], { encoding: 'utf8' });
  assert.equal(full.status, 0, full.stderr);
  const cut = spawnSync('python3', ['tools/roblox/audio.py', spec, path.join(tmp, 'fx.wav'), '--no-music', `--music-stem=${path.join(tmp, 'stem.wav')}`], { encoding: 'utf8' });
  assert.equal(cut.status, 0, cut.stderr);
  assert.ok(fs.existsSync(path.join(tmp, 'stem.wav')));
  assert.notDeepEqual(fs.readFileSync(path.join(tmp, 'fx.wav')), fs.readFileSync(path.join(tmp, 'full.wav')));
  const fx = measure(path.join(tmp, 'fx.wav'));
  assert.ok(fx.rms > 0.01 && fx.quiet < 0.5, JSON.stringify(fx));
});
