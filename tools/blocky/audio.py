#!/usr/bin/env python3
"""audio.py TIMELINE.json OUT.wav — music and sound effects for the blocky story formats, made in code.

Shared by "Ở thị trấn này" (tools/town) and the counter story (tools/counter). No voice: the owner
records one narrator voice from the .srt. What it makes:

- music by `music` style, deterministic per episode name, so two episodes never share a track:
  xom (bright pentatonic pluck, 112 BPM), nha (soft home waltz-feel, 96 BPM), phieu (quirky
  bassoon-ish staccato, 120 BPM); each beat of the story sets the mood (full, pad only, bright);
- the music ducks under every spoken line and comes back between lines;
- an SFX layer on its own bus, from each shot's `sfx` list ({kind, at?}) and from props the
  scenes show (the ward loudspeaker singing, chains falling, goods spilling, the counter's beep);
- a hard stop on the last frame so a Short loops.

Loudness is set afterwards with tools/comic-history/loudness.sh (-14 LUFS). Original sound, no
samples, no licence needed.
"""
import hashlib
import json
import sys
import wave

import numpy as np

SR = 48000


def t_axis(sec):
    return np.arange(int(max(sec, 0.0) * SR)) / SR


def env(n, a=0.002, d=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / max(d, 1e-4))


def band(x, lo=None, hi=None):
    """Gentle FFT filter: lowpass at hi, highpass at lo (first-order slopes)."""
    if len(x) < 8:
        return x
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = np.ones_like(f)
    if hi:
        g /= np.sqrt(1 + (f / hi) ** 4)
    if lo:
        g *= 1 - 1 / np.sqrt(1 + (np.maximum(f, 1e-3) / lo) ** 4)
    return np.fft.irfft(X * g, len(x))


class Kit:
    def __init__(self, seed):
        self.rng = np.random.default_rng(seed)

    def noise(self, d):
        return self.rng.standard_normal(int(d * SR))

    # --- instruments
    def pluck(self, f, d, bright=1.0):
        t = t_axis(d)
        s = sum(np.sin(2 * np.pi * f * k * t) * (0.6 ** (k - 1)) * np.exp(-t * (3 + k * 2.5 / bright)) for k in range(1, 5))
        return s * np.minimum(1, t / 0.003)

    def bass(self, f, d):
        t = t_axis(d)
        return (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)) * env(len(t), 0.005, d * 0.6)

    def pad(self, freqs, d):
        t = t_axis(d)
        s = sum(np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 0.2 * t)) for f in freqs) / len(freqs)
        shape = np.minimum(1, t / 0.6) * np.minimum(1, (d - t) / 0.6)
        return s * np.clip(shape, 0, 1)

    def reed(self, f, d):
        t = t_axis(d)
        s = np.sign(np.sin(2 * np.pi * f * t)) * 0.5 + np.sin(2 * np.pi * f * t)
        return band(s, hi=1400) * env(len(t), 0.01, d * 0.5)

    def block(self):
        n = self.noise(0.05)
        return band(n, lo=1500, hi=5000) * env(len(n), 0.0005, 0.012)

    def kick(self, d=0.3):
        t = t_axis(d)
        f = 48 + 100 * np.exp(-t * 30)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.001, 0.1)

    def shaker(self):
        n = self.noise(0.08)
        return band(n, lo=4000) * env(len(n), 0.01, 0.03)

    # --- sound effects
    def beep(self):
        out = np.zeros(int(0.32 * SR))
        b = np.sin(2 * np.pi * 1760 * t_axis(0.09)) * env(int(0.09 * SR), 0.002, 0.08)
        out[:len(b)] += b
        out[int(0.14 * SR):int(0.14 * SR) + len(b)] += b
        return out * 0.8

    def poof(self):
        n = self.noise(0.5)
        t = t_axis(0.5)
        return band(n, hi=900) * np.minimum(1, t / 0.01) * np.exp(-t * 7) * 1.6

    def whoosh(self, d=0.45):
        n = self.noise(d)
        t = t_axis(d)
        return band(n, lo=200, hi=1500) * np.sin(np.pi * t / d) ** 2

    def pop(self):
        t = t_axis(0.12)
        f = 900 * np.exp(-t * 18) + 250
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.001, 0.04)

    def clack(self):
        n = self.noise(0.08)
        t = t_axis(0.08)
        return (band(n, lo=600, hi=3500) * 0.8 + np.sin(2 * np.pi * 820 * t) * 0.6) * env(len(t), 0.0005, 0.02)

    def clink(self):
        t = t_axis(0.35)
        f0 = self.rng.uniform(1800, 3200)
        s = sum(np.sin(2 * np.pi * f0 * r * t) * g for r, g in ((1, 1), (2.76, 0.5), (5.4, 0.25)))
        return s * env(len(t), 0.0005, 0.07)

    def chains(self):
        out = np.zeros(int(1.2 * SR))
        for _ in range(16):
            at = self.rng.uniform(0, 0.9)
            i = int(at * SR)
            c = self.clink() * self.rng.uniform(0.2, 0.6)
            out[i:i + len(c)] += c[:len(out) - i]
        return out

    def thud(self):
        n = self.noise(0.25)
        out = self.kick(0.35) * 1.2
        out[:len(n)] += band(n, hi=300) * env(len(n), 0.001, 0.05) * 1.4
        return out

    def crumble(self, d=0.8):
        out = np.zeros(int(d * SR))
        for _ in range(22):
            at = self.rng.uniform(0, d - 0.06)
            g = band(self.noise(0.05), hi=self.rng.uniform(1200, 4000)) * env(int(0.05 * SR), 0.0005, 0.01)
            i = int(at * SR)
            out[i:i + len(g)] += g * self.rng.uniform(0.2, 0.8)
        return out

    def ding(self):
        t = t_axis(1.0)
        s = sum(np.sin(2 * np.pi * f * t) * g for f, g in ((1318.5, 1.0), (1976, 0.6), (2637, 0.35)))
        return s * env(len(t), 0.001, 0.35) * 0.7

    def crowd(self, d):
        n = self.noise(d)
        t = t_axis(d)
        am = 0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * t + 3 * np.sin(2 * np.pi * 0.23 * t))
        return band(n, lo=250, hi=1400) * am * np.clip(np.minimum(t / 0.3, (d - t) / 0.3), 0, 1) * 0.5

    def step(self):
        n = self.noise(0.06)
        out = self.kick(0.1) * 0.2
        out[:len(n)] += band(n, hi=1600) * env(len(n), 0.0005, 0.02)
        return out

    def horn(self, melody, d, rate=0.25):
        """The town loudspeaker: a tinny, slightly broken square-wave tune."""
        out = np.zeros(int(d * SR))
        k = 0
        while k * rate < d:
            f = melody[k % len(melody)]
            t = t_axis(rate * 0.92)
            s = np.sign(np.sin(2 * np.pi * f * t)) * env(len(t), 0.004, rate * 0.8)
            i = int(k * rate * SR)
            out[i:i + len(s)] += s[:len(out) - i]
            k += 1
        out = band(out, lo=500, hi=2800)
        return np.tanh(out * 2.2) * 0.6


SCALE = {'xom': [261.6, 293.7, 329.6, 392.0, 440.0], 'nha': [261.6, 293.7, 329.6, 349.2, 392.0, 440.0, 493.9],
         'phieu': [220.0, 246.9, 261.6, 293.7, 329.6, 349.2, 392.0]}
BPM = {'xom': 112, 'nha': 96, 'phieu': 120}
QUIET_BEATS = {'lat'}                    # pad only: the reveal
BRIGHT_BEATS = {'chot'}                  # bells on top: the payoff


def compose_music(tl, kit, style, n):
    bpm = BPM.get(style, 110)
    beat = 60 / bpm
    scale = SCALE.get(style, SCALE['xom'])
    total = n / SR
    music = np.zeros(n)
    phrase = [int(x) for x in kit.rng.integers(0, len(scale), 16)]
    roots = [scale[0] / 2, scale[3 % len(scale)] / 2, scale[4 % len(scale)] / 2, scale[0] / 2]
    beat_at = {}
    for ln in tl.get('lines', []):
        beat_at[(ln['start'], ln['end'])] = ln.get('beat', '')

    def mood(t):
        for (a, b), bt in beat_at.items():
            if a - 0.3 <= t < b + 0.4:
                return bt
        return ''
    k = 0
    while k * beat / 2 < total:
        at = k * beat / 2
        m = mood(at)
        i = int(at * SR)
        quiet = m in QUIET_BEATS

        def put(sig, g):
            j = min(len(music), i + len(sig))
            music[i:j] += sig[:j - i] * g
        if k % 8 == 0:
            r = roots[(k // 8) % 4]
            if quiet:
                put(kit.pad([r * 2, r * 2.5, r * 3], beat * 4), 0.35)
            else:
                put(kit.bass(r, beat * 1.8), 0.5)
        if not quiet:
            if k % 4 == 2:
                put(kit.bass(roots[(k // 8) % 4] * 1.5, beat * 0.9), 0.3)
            if style == 'phieu':
                if k % 2 == 0:
                    put(kit.reed(scale[phrase[k % 16]] / 2, beat * 0.45), 0.3)
            else:
                if k % 2 == 0 or kit.rng.random() < 0.3:
                    f = scale[phrase[k % 16]]
                    put(kit.pluck(f, beat * 1.5), 0.32)
            if k % 4 == 0:
                put(kit.kick(), 0.45)
            put(kit.block() if k % 2 else kit.shaker(), 0.22)
            if m in BRIGHT_BEATS and k % 4 == 0:
                put(kit.ding(), 0.18)
        k += 1
    return music


def duck_curve(tl, n):
    """1.0 between lines, 0.5 under a spoken line, 80 ms ramps."""
    g = np.ones(n)
    for ln in tl.get('lines', []):
        a, b = int(max(0, ln['start'] - 0.08) * SR), int(min(n / SR, ln['end'] + 0.12) * SR)
        g[a:b] = np.minimum(g[a:b], 0.5)
    k = int(0.08 * SR)
    c = np.concatenate([[0.0], np.cumsum(g)])
    sm = (c[k:] - c[:-k]) / k
    return np.concatenate([sm, np.full(n - len(sm), sm[-1])])


def sfx_events(tl, kit):
    ev = []
    loa_tune = [kit.rng.choice([523.3, 587.3, 659.3, 784.0, 880.0]) for _ in range(12)]
    for i, s in enumerate(tl['shots']):
        d = s['end'] - s['start']
        props = s.get('props', {})
        for e in s.get('sfx', []):
            kind = e if isinstance(e, str) else e['kind']
            at = s['start'] + (0 if isinstance(e, str) else e.get('at', 0))  # seconds into the shot
            ev.append((at, kind, 1.0 if isinstance(e, str) else e.get('gain', 1.0)))
        if props.get('loa_wave'):
            ev.append((s['start'], ('horn', loa_tune, d), 0.9))
        if props.get('chains') == 'falling':
            ev.append((s['start'] + 0.1, 'chains', 0.8))
        if props.get('spill'):
            ev.append((s['start'] + 0.05, 'thud', 0.7))
            ev.append((s['start'] + 0.2, 'crumble', 0.8))
        if s.get('trigger'):
            ev.append((s['start'] + 0.05, 'beep', 0.9))
            ev.append((s['start'] + 0.35, 'poof', 0.9))
        if (s.get('crowd') or {}).get('do') == 'dance' or (s.get('crowd') or {}).get('n', 0) > 30:
            ev.append((s['start'], ('crowd', None, d), 0.5))
        if props.get('rewind'):
            ev.append((s['start'], 'whoosh', 0.9))
        if i and s['beat'] != tl['shots'][i - 1]['beat']:
            ev.append((s['start'] - 0.2, 'whoosh', 0.35))
    # counter stories: a poof on every change of size, a beep when the meter speaks
    for e in (tl.get('heights') or {}).get('events', []):
        if not e.get('instant'):
            ev.append((e['t'], 'poof', 1.0))
    for line in tl.get('lines', []):
        if line.get('who') == 'meter':
            ev.append((line['start'] - 0.05, 'beep', 0.9))
    return ev


def make(tl, style=None):
    name = tl.get('name', 'episode')
    seed = int(hashlib.sha1(name.encode()).hexdigest()[:8], 16)
    kit = Kit(seed)
    brief = tl.get('brief', {})
    style = (style or brief.get('town', {}).get('music') or brief.get('counter', {}).get('music')
             or tl.get('music') or 'xom')
    n = int(tl['duration'] * SR)
    music = compose_music(tl, kit, style, n) * duck_curve(tl, n)
    fx = np.zeros(n)
    for at, kind, gain in sfx_events(tl, kit):
        if isinstance(kind, tuple):
            what, arg, d = kind
            sig = kit.horn(arg, d) if what == 'horn' else kit.crowd(d)
            if what == 'horn':  # the town's song replaces the score while it plays
                a, b = int(at * SR), int(min(n / SR, at + d) * SR)
                music[a:b] *= 0.25
        else:
            sig = getattr(kit, kind)()
        i = int(max(0, at) * SR)
        j = min(n, i + len(sig))
        fx[i:j] += sig[:j - i] * gain
    mix = np.tanh((music * 0.8 + fx) * 0.9)
    return mix / (np.max(np.abs(mix)) + 1e-9) * 0.9


def write(path, x):
    st = np.stack([x, x], axis=1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype('<i2').tobytes())


if __name__ == '__main__':
    tl = json.load(open(sys.argv[1]))
    write(sys.argv[2], make(tl, sys.argv[3] if len(sys.argv) > 3 else None))
    print(f'[audio] {sys.argv[2]}')
