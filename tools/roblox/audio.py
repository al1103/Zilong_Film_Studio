#!/usr/bin/env python3
"""audio.py SPEC OUT.wav [--no-music] [--music-stem=PATH] — music and sound effects for a
Roblox-style Short, made in code. --no-music (the delivered file) keeps only ambience, foley
and hard SFX; --music-stem=PATH writes the music alone.

No voice (the owner records their own from the .srt). A 150 BPM minor-key pulse that ducks
and goes muffled in the slow-motion shot, footsteps in the run shot, and the spec's `sfx`
hits (hit, whoosh, thud, crumble, ding, drop). The track ends hard on the last frame so the
Short loops. Original sound, no samples, no licence needed. Loudness is set afterwards
(tools/comic-history/loudness.sh, -14 LUFS).
"""
import json
import sys
import wave

import numpy as np

SR = 48000
BPM = 150
rng = np.random.default_rng(7)


def t_axis(sec):
    return np.arange(int(sec * SR)) / SR


def env(n, a=0.002, d=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def lowpass(x, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc = (1 - a) * v + a * acc
        y[i] = acc
    return y


def over(*parts):
    """Sum signals of different lengths (each part is (signal, gain))."""
    n = max(len(p) for p, _ in parts)
    out = np.zeros(n)
    for p, g in parts:
        out[:len(p)] += p * g
    return out


def add(buf, at, sig, gain=1.0):
    i = int(at * SR)
    if i >= len(buf):
        return
    sig = sig[: len(buf) - i]
    buf[i:i + len(sig)] += sig * gain


def kick(d=0.35):
    t = t_axis(d)
    f = 45 + 110 * np.exp(-t * 28)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.001, 0.12)


def noise(d, cut=None):
    n = rng.standard_normal(int(d * SR))
    return lowpass(n, cut) if cut else n


def hat(d=0.05):
    n = noise(d)
    n = n - lowpass(n, 6000)
    return n * env(len(n), 0.0005, 0.015)


def saw(f, d):
    t = t_axis(d)
    return 2 * ((t * f) % 1.0) - 1


def bass_note(f, d):
    s = saw(f, d) * 0.6 + np.sin(2 * np.pi * f * t_axis(d)) * 0.6
    return lowpass(s, 500) * env(len(s), 0.004, d * 0.5)


def bell(d=1.0):
    t = t_axis(d)
    s = sum(np.sin(2 * np.pi * f * t) * g for f, g in ((1318.5, 1.0), (1976, 0.6), (2637, 0.35), (3951, 0.15)))
    return s * env(len(t), 0.001, 0.35)


def whoosh(d=0.45):
    n = noise(d)
    t = t_axis(d)
    shape = np.sin(np.pi * t / d) ** 2
    lo = lowpass(n, 900)
    hi = n - lowpass(n, 2500)
    return (lo * 0.8 + hi * 0.25 * (t / d)) * shape


def thud():
    return over((kick(0.4), 1.3), (lowpass(noise(0.25), 300) * env(int(0.25 * SR), 0.001, 0.05), 1.5))


def crumble(d=0.6):
    out = np.zeros(int(d * SR))
    for k in range(26):
        at = rng.uniform(0, d - 0.05)
        g = rng.uniform(0.2, 0.8) * (1 - at / d)
        grain = lowpass(noise(0.04), rng.uniform(1200, 4000)) * env(int(0.04 * SR), 0.0005, 0.008)
        add(out, at, grain, g)
    return out


def drop(d=0.75):
    t = t_axis(d)
    f = 70 * np.exp(-t * 2.2) + 32
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, t / 0.01)
    return sub * 1.4 + lowpass(noise(d), 400) * np.exp(-t * 5) * 0.6


def hit():
    return over((kick(0.4), 1.2), (noise(0.2, 3000) * env(int(0.2 * SR), 0.0005, 0.04), 0.7))


def heartbeat():
    b = kick(0.25) * 0.9
    out = np.zeros(int(0.5 * SR))
    add(out, 0, lowpass(b, 180))
    add(out, 0.2, lowpass(b, 180), 0.7)
    return out


SFX = {'hit': hit, 'whoosh': whoosh, 'thud': thud, 'crumble': crumble, 'ding': bell, 'drop': drop}


def make(spec, with_music=True, stem=None):
    """The mix. with_music=False (the delivered file, owner 18/12: delivery.audio in
    opuscraft.config.json) leaves the bass line, drums and riser out and lays a wind ambience
    under the foley and hard SFX instead; stem, when given, gets the music alone."""
    total = spec['shots'][-1]['end']
    n = int(total * SR)
    music = np.zeros(n)
    beat = 60 / BPM
    # D minor bass line on eighths, one bar loop: D D F D | C C A, D
    roots = [73.4, 73.4, 87.3, 73.4, 65.4, 65.4, 55.0, 73.4]
    k = 0
    while k * beat / 2 < total:
        at = k * beat / 2
        add(music, at, bass_note(roots[k % 8], beat / 2), 0.55)
        if k % 2 == 0:
            add(music, at, kick(), 0.8)
        add(music, at + beat / 4, hat(), 0.18)
        k += 1
    # a riser that climbs through the run and the jump
    t = np.arange(n) / SR
    rise = np.clip((t - 0.9) / 2.7, 0, 1) * (t < 3.6)
    music += np.sin(2 * np.pi * np.cumsum(220 + 660 * rise) / SR) * rise ** 2 * 0.12
    # slow motion: muffle and duck the music (or the wind), add a heartbeat
    slow = next((s for s in spec['shots'] if s['camera'] == 'low'), None)
    if stem:
        write(stem, music / (np.max(np.abs(music)) + 1e-9) * 0.9)
    if with_music:
        mix = music.copy()
    else:                                     # ambience: wind across the obby, a little stronger mid-jump
        mix = lowpass(np.random.default_rng(11).standard_normal(n), 900) * (0.10 + 0.08 * rise)
    if slow:                                  # the music (or the wind) goes muffled in slow motion
        i0, i1 = int(slow['start'] * SR), int(slow['end'] * SR)
        mix[i0:i1] = lowpass((music if with_music else mix)[i0:i1], 380 if with_music else 300) * 0.8
        add(mix, slow['start'] + 0.15, heartbeat(), 0.9)
        add(mix, slow['start'] + 0.7, heartbeat(), 0.9)
    # footsteps in the run shot (two per stride, matching the run cycle of obby_short.py)
    run = next((s for s in spec['shots'] if s['camera'] == 'track'), None)
    if run:
        a0, a1 = run['action']
        step = 1 / 6.4
        a = step
        while a < a1:
            at = run['start'] + (a - a0) / (a1 - a0) * (run['end'] - run['start'])
            add(mix, at, lowpass(noise(0.06), 1800) * env(int(0.06 * SR), 0.0005, 0.02), 0.9)
            add(mix, at, kick(0.12), 0.25)
            a += step
    for s in spec.get('sfx', []):
        add(mix, s['at'], SFX[s['kind']](), s.get('gain', 1.0))
    # last 40 ms: a hard stop, no fade, so the loop snaps back to the hook
    mix = np.tanh(mix * 0.9)
    return mix / (np.max(np.abs(mix)) + 1e-9) * 0.9


def write(path, x):
    st = np.stack([x, x], axis=1)
    data = (st * 32767).astype('<i2').tobytes()
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data)


if __name__ == '__main__':
    flags = [a for a in sys.argv[1:] if a.startswith('--')]
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    spec = json.load(open(args[0]))
    stem = next((a.split('=', 1)[1] for a in flags if a.startswith('--music-stem=')), None)
    write(args[1], make(spec, with_music='--no-music' not in flags, stem=stem))
    print(f'[audio] {sys.argv[2]}')
