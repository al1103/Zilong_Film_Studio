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

test('comic-history: scene ambience and beat foley from the brief stay in the no-music cut; a brief without them sounds as before', { skip: !hasNumpy }, () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'comic-sound-'));
  const timeline = {
    beats: [0.25, 3.25], segments: [0, 3], end: 6, pull: null, opening: { enter: 'punch' }, music: 'mystery',
    transitions: [{ t: 0, enter: 'punch' }, { t: 3, enter: 'cut' }], dark: [], sides: {},
    events: [{ do: 'arrow', t: 1, t_end: 2, beat: 0 }, { do: 'blot', t: 3.5, beat: 1, id: 'f' }, { do: 'title', t: 4.5, beat: 1 }],
  };
  fs.writeFileSync(path.join(tmp, 'timeline.json'), JSON.stringify(timeline));
  const voice = spawnSync('python3', ['-c', `import wave,sys,numpy as np
t=np.arange(6*48000)/48000;v=(0.2*np.sin(2*np.pi*180*t)*((t%3)<1.5)*32767).astype(np.int16)
w=wave.open(sys.argv[1],'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(48000);w.writeframes(v.tobytes())`, path.join(tmp, 'v.wav')], { encoding: 'utf8' });
  assert.equal(voice.status, 0, voice.stderr);
  const brief = {
    comic: { ambience: 'room' },
    beats: [
      { ambience: ['river', { kind: 'wind', level: 0.5 }], foley: [{ kind: 'oars', at: 0.2, until: 2.5 }, { kind: 'riser', at: 1.5, until: 2.7 }], events: [] },
      { ambience: 'market', foley: [{ kind: 'coins', at: 0.3 }, { kind: 'creak', at: 1, until: 2 }], events: [{ do: 'blot', id: 'f', colour: 'fire' }] },
    ],
  };
  fs.writeFileSync(path.join(tmp, 'brief.json'), JSON.stringify(brief));
  const run = (out, ...flags) => {
    const r = spawnSync('python3', ['tools/comic-history/audio.py', '--no-voice', '--no-music', ...flags, path.join(tmp, 'timeline.json'), path.join(tmp, 'v.wav'), path.join(tmp, out)], { encoding: 'utf8' });
    assert.equal(r.status, 0, r.stderr);
    return path.join(tmp, out);
  };
  const plain = run('plain.wav');
  const scene = run('scene.wav', `--brief=${path.join(tmp, 'brief.json')}`);
  fs.copyFileSync(path.join(tmp, 'brief.json'), path.join(tmp, 'narrated.json'));     // make-comic.sh keeps it beside timeline.json
  const beside = run('beside.wav');
  assert.deepEqual(fs.readFileSync(beside), fs.readFileSync(scene));
  assert.notDeepEqual(fs.readFileSync(scene), fs.readFileSync(plain));
  const m = measure(scene);
  assert.ok(m.rms > 0.01 && m.quiet < 0.5, JSON.stringify(m));
  fs.writeFileSync(path.join(tmp, 'narrated.json'), JSON.stringify({ comic: {}, beats: [{}, {}] }));   // no sound design: the old bed
  assert.deepEqual(fs.readFileSync(run('old.wav')), fs.readFileSync(plain));
});
