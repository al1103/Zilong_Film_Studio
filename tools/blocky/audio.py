#!/usr/bin/env python3
"""audio.py TIMELINE.json OUT.wav [style] [--music|--no-music] — the sound of a blocky story, made in code.

Default (owner 18/12, opuscraft.config.json blocky.music = false): NO music. The delivered video carries
only three layers, and the owner dubs the voice later from the .srt:
- Ambience: a bed that never stops (town: wind, street murmur, birds by day / crickets at night,
  a far motorbike now and then; kitchen: room tone, fridge hum, wall clock, birds outside);
- Foley: what bodies and hands do on screen (footsteps for walking/running/dancing actors and crowds,
  a cloth rustle on gestures, a chair creak when someone sits, the marker on the fridge board,
  the phone ringing);
- Hard SFX: story sounds (poof, beep, whoosh, thud, chains, crumble, the ward loudspeaker singing,
  the crowd), unchanged from below.
With --music (or blocky.music = true) the old music bed comes back instead of ambience + foley:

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

    # --- foley
    def cloth(self):
        n = self.noise(0.22)
        return band(n, lo=900, hi=5000) * env(len(n), 0.03, 0.08) * 0.35

    def creak(self):
        t = t_axis(0.25)
        f = 180 + 60 * np.sin(2 * np.pi * 7 * t)
        sig = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.5
        return band(sig, lo=150, hi=1800) * env(len(t), 0.02, 0.1) * 0.25

    def squeak(self, d=0.8):
        out = np.zeros(int(d * SR))
        k = 0.0
        while k < d - 0.12:
            n = self.noise(0.1)
            sig = band(n, lo=2500, hi=5200) * env(len(n), 0.01, 0.04) * 0.5
            i = int(k * SR)
            out[i:i + len(sig)] += sig[:len(out) - i]
            k += self.rng.uniform(0.12, 0.22)
        return out

    def ring(self, d=1.6):
        t = t_axis(d)
        trill = (np.sin(2 * np.pi * 1320 * t) + np.sin(2 * np.pi * 1660 * t)) * (np.sin(2 * np.pi * 18 * t) > 0)
        gate = (np.mod(t, 0.8) < 0.5).astype(float)
        return band(trill * gate * 0.18, hi=4000)

    def steps(self, d, rate=2.2, heavy=1.0):
        out = np.zeros(int(d * SR))
        k = self.rng.uniform(0, 0.1)
        while k < d:
            sig = self.step() * heavy * self.rng.uniform(0.8, 1.1)
            i = int(k * SR)
            out[i:i + len(sig)] += sig[:max(0, len(out) - i)]
            k += 1 / rate * self.rng.uniform(0.9, 1.1)
        return out

    # --- ambience beds (whole length)
    def wind(self, n):
        x = band(self.rng.standard_normal(n), lo=60, hi=380)
        t = np.arange(n) / SR
        return x * (0.6 + 0.4 * np.sin(2 * np.pi * 0.07 * t + 1.3)) * 0.35

    def murmur(self, n):
        x = band(self.rng.standard_normal(n), lo=220, hi=1100)
        t = np.arange(n) / SR
        return x * (0.5 + 0.5 * np.sin(2 * np.pi * 0.11 * t) ** 2) * 0.12

    def room(self, n):
        x = band(self.rng.standard_normal(n), lo=40, hi=260) * 0.18
        t = np.arange(n) / SR
        hum = (np.sin(2 * np.pi * 50 * t) + 0.4 * np.sin(2 * np.pi * 100 * t) + 0.15 * np.sin(2 * np.pi * 150 * t)) * 0.02
        return x + hum

    def bird(self):
        d = self.rng.uniform(0.08, 0.18)
        t = t_axis(d)
        f0 = self.rng.uniform(2600, 4200)
        f = f0 * (1 + 0.25 * np.sin(2 * np.pi * self.rng.uniform(18, 30) * t)) * (1 + 0.3 * t / d)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.01, d / 2) * 0.12

    def cricket(self):
        t = t_axis(0.35)
        sig = np.sin(2 * np.pi * 4300 * t) * (np.sin(2 * np.pi * 30 * t) > 0.2)
        return sig * env(len(t), 0.01, 0.15) * 0.06

    def tick(self):
        n = self.noise(0.012)
        return band(n, lo=2000) * env(len(n), 0.0003, 0.004) * 0.12

    def moto(self, d=4.0):
        t = t_axis(d)
        f = 85 * (1 + 0.08 * np.tanh((t - d / 2) * 2))
        saw = 2 * np.mod(np.cumsum(f) / SR, 1) - 1
        vol = np.exp(-((t - d / 2) / (d / 4)) ** 2)
        return band(saw, lo=60, hi=700) * vol * 0.12

    def honk(self):
        """A motorbike horn at the gate: two short nasal beeps."""
        out = []
        for d in (0.16, 0.32):
            t = t_axis(d)
            sig = np.sign(np.sin(2 * np.pi * 415 * t)) + 0.6 * np.sign(np.sin(2 * np.pi * 523 * t))
            out += [band(sig, lo=300, hi=3200) * env(len(t), 0.005, 0.4) * 0.55, np.zeros(int(0.07 * SR))]
        return np.concatenate(out)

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


def duck_curve(tl, n, depth=0.5):
    """1.0 between lines, `depth` under a spoken line, 80 ms ramps."""
    g = np.ones(n)
    for ln in tl.get('lines', []):
        a, b = int(max(0, ln['start'] - 0.08) * SR), int(min(n / SR, ln['end'] + 0.12) * SR)
        g[a:b] = np.minimum(g[a:b], depth)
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


def light_at(tl, t):
    for sh in tl['shots']:
        if sh['start'] <= t < sh['end']:
            return sh.get('light') or 'day'
    return 'day'


def ambience(tl, kit, n):
    """A bed that never stops: outdoor town (wind, street murmur, birds or crickets, a motorbike far
    away now and then) or the kitchen (room tone, fridge hum, wall clock, birds outside the window)."""
    dur = n / SR
    indoor = (tl.get('format') or tl.get('brief', {}).get('format')) == 'counter'
    bed = kit.room(n) if indoor else kit.wind(n) + kit.murmur(n)
    k = kit.rng.uniform(0.2, 1.0)
    while k < dur - 0.4:
        night = light_at(tl, k) in ('night', 'dusk')
        sig = (kit.cricket() if night else kit.bird()) * (0.35 if indoor else 1.0)
        i = int(k * SR)
        bed[i:i + len(sig)] += sig[:n - i]
        k += kit.rng.uniform(0.25, 0.6) if night else kit.rng.uniform(1.2, 4.0)
    if indoor:
        for k in np.arange(0.5, dur, 1.0):
            sig = kit.tick()
            i = int(k * SR)
            bed[i:i + len(sig)] += sig[:n - i]
    else:
        k = kit.rng.uniform(6, 12)
        while k < dur - 4:
            sig = kit.moto()
            i = int(k * SR)
            bed[i:i + len(sig)] += sig[:n - i]
            k += kit.rng.uniform(14, 24)
    return bed


GESTURES = {'point', 'wave', 'cover', 'nod', 'phone', 'chin', 'wipe', 'shout', 'laugh', 'shock', 'hold-up', 'pull',
            'carry', 'hand-shoulder', 'rub-back', 'knit'}


def foley_events(tl, kit):
    """(time, signal, gain) for what bodies and hands do on screen."""
    ev = []
    seated = set()  # who was already sitting in the shot before: a chair creaks only when someone sits down
    for s in tl['shots']:
        d = s['end'] - s['start']
        props = s.get('props', {})
        rustled = False
        now_seated = {a['id'] for a in s.get('actors', []) if a.get('do', '').startswith('sit')}
        for a in s.get('actors', []):
            do = a.get('do', '')
            if a.get('from') or do in ('walk', 'run'):
                walk = min(d, 0.7 * d if a.get('from') else d)
                ev.append((s['start'], kit.steps(walk, 3.4 if do == 'run' else 2.2), 0.9))
            elif do == 'dance':
                ev.append((s['start'], kit.steps(d, 3.0, 1.4), 0.8))
            if do.startswith('sit') and a['id'] not in seated and not rustled:
                ev.append((s['start'] + 0.08, kit.creak(), 0.7))
            if do in GESTURES and not rustled:
                ev.append((s['start'] + 0.1, kit.cloth(), 1.0))
                rustled = True
        crowd = s.get('crowd') or {}
        if crowd.get('do') == 'dance':
            ev.append((s['start'], kit.steps(d, 4.5, 1.6), 0.7))
        elif crowd.get('do', '').startswith('sit'):
            ev.append((s['start'] + 0.05, kit.creak(), 0.8))
        if props.get('board') in ('write', 'cross'):
            ev.append((s['start'] + 0.3, kit.squeak(min(1.2, d - 0.3)), 0.9))
        if props.get('phone'):
            ev.append((s['start'] + 0.15, kit.ring(min(2.0, d)), 1.0))
        if (s.get('cam') or {}).get('on') != 'meter':  # the wrist insert cuts away; nobody stood up
            seated = now_seated
    return ev


def make(tl, style=None, music_on=None):
    name = tl.get('name', 'episode')
    seed = int(hashlib.sha1(name.encode()).hexdigest()[:8], 16)
    kit = Kit(seed)
    brief = tl.get('brief', {})
    style = (style or brief.get('town', {}).get('music') or brief.get('counter', {}).get('music')
             or tl.get('music') or 'xom')
    n = int(tl['duration'] * SR)
    if music_on is None:
        music_on = blocky_config().get('music', False)
    if music_on:
        music = compose_music(tl, kit, style, n) * duck_curve(tl, n)
    else:   # owner 18/12: no music, only ambience, foley and hard SFX
        music = np.zeros(n)
    fx = np.zeros(n)
    song = np.zeros(n)   # the loudspeaker's song: on screen, but it leaves room for the dubbed voice
    amb = np.zeros(n) if music_on else ambience(tl, kit, n)
    if not music_on:
        for at, sig, gain in foley_events(tl, kit):
            i = int(max(0, at) * SR)
            j = min(n, i + len(sig))
            fx[i:j] += sig[:j - i] * gain
    for at, kind, gain in sfx_events(tl, kit):
        if isinstance(kind, tuple):
            what, arg, d = kind
            sig = kit.horn(arg, d) if what == 'horn' else kit.crowd(d)
            if what == 'horn':  # the town's song (on screen, from the loudspeaker) replaces the score
                a, b = int(at * SR), int(min(n / SR, at + d) * SR)
                music[a:b] *= 0.25
                amb[a:b] *= 0.6
        else:
            sig = getattr(kit, kind)()
        i = int(max(0, at) * SR)
        j = min(n, i + len(sig))
        (song if isinstance(kind, tuple) and kind[0] == 'horn' else fx)[i:j] += sig[:j - i] * gain
    song *= 0.45 * duck_curve(tl, n, depth=0.3)
    mix = np.tanh((music * 0.8 + amb + fx + song) * 0.9)
    return mix / (np.max(np.abs(mix)) + 1e-9) * 0.9


def blocky_config():
    import os
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'opuscraft.config.json')
    try:
        return json.load(open(p)).get('blocky', {})
    except (OSError, ValueError):
        return {}


def write(path, x):
    st = np.stack([x, x], axis=1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype('<i2').tobytes())


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    on = True if '--music' in sys.argv else (False if '--no-music' in sys.argv else None)
    tl = json.load(open(args[0]))
    write(args[1], make(tl, args[2] if len(args) > 2 else None, on))
    print(f'[audio] {sys.argv[2]}')
