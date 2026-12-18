#!/usr/bin/env python3
"""audio.py TIMELINE.json OUT.wav [--stems DIR] — the sound of an "Every Time I BLINK" chapter, made in code.

The owner dubs the voice later (18/12: "video không có tiếng chỉ có âm thanh Ambience, Foley, Hard SFX
và srt"), so the mix has no music and no voice, only three layers:

- ambience: the room the scene is in (kitchen room tone, the fridge hum, birds through the window), a
  tight dry tone under the wrist-counter insert, dipped 4 dB under every line so the dub sits on top;
- foley: what the people and props touch (chair scrape when Toby stands, cloth stretching as he grows,
  steps, plate and cup clinks, the match and the candle flames, the camera's shutter);
- hard SFX: the story's beats (camera flash, confetti popper bang + paper rain, the blink poof +
  sparkle, the counter tick-beep, a whoosh into each new beat, a heartbeat and a hit to black at the end).

Synth helpers are the blocky channel's (tools/blocky/audio.py); every sound is generated, deterministic
per chapter name. --stems writes ambience.wav, foley.wav and sfx.wav beside the mix.
"""
import argparse
import hashlib
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'blocky'))
import audio as blocky  # noqa: E402
from audio import SR, band, env, t_axis  # noqa: E402


class Foley(blocky.Kit):
    # --- ambience beds
    def room(self, d):
        n = np.cumsum(self.noise(d)) * 0.02            # brown noise: the room
        n -= np.convolve(n, np.ones(4801) / 4801, 'same')
        return band(n, lo=40, hi=700) * 0.5

    def fridge(self, d):
        t = t_axis(d)
        return (np.sin(2 * np.pi * 60 * t) + 0.5 * np.sin(2 * np.pi * 120 * t)) * 0.05 * (1 + 0.1 * np.sin(2 * np.pi * 0.3 * t))

    def bird(self):
        d = self.rng.uniform(0.08, 0.16)
        t = t_axis(d)
        f0 = self.rng.uniform(2800, 4200)
        f = f0 + self.rng.uniform(600, 1400) * np.sin(np.pi * t / d) * self.rng.choice([-1, 1])
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / d) ** 2

    def birds(self, d):
        out = np.zeros(int(d * SR))
        at = self.rng.uniform(0.2, 1.5)
        while at < d - 0.5:
            for k in range(int(self.rng.integers(1, 4))):  # a little phrase of chirps
                c = self.bird() * self.rng.uniform(0.15, 0.35)
                i = int((at + k * 0.13) * SR)
                out[i:i + len(c)] += c[:max(0, len(out) - i)]
            at += self.rng.uniform(1.2, 3.5)
        return band(out, hi=6000)

    # --- foley
    def scrape(self, d=0.45):
        n = self.noise(d)
        t = t_axis(d)
        f = 180 + 90 * np.sin(2 * np.pi * 9 * t)
        tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.4
        return (band(n, lo=300, hi=2500) * 0.6 + tone) * np.sin(np.pi * t / d) ** 1.5

    def cloth(self, d=0.5):
        n = self.noise(d)
        t = t_axis(d)
        am = 0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 7 * t))
        return band(n, lo=1200, hi=6000) * am * np.sin(np.pi * t / d) * 0.6

    def stretch(self, d=0.6):
        """Fabric pulled tight as he grows: a rising creak under the cloth rustle."""
        t = t_axis(d)
        f = 90 + 220 * (t / d) ** 1.5
        creak = np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 31 * t)))
        return (band(creak, hi=1800) * 0.35 + self.cloth(d) * 0.8) * np.sin(np.pi * t / d)

    def shutter(self):
        out = np.zeros(int(0.15 * SR))
        a = self.clack() * 0.7
        out[:len(a)] += a
        b = self.clack() * 0.5
        i = int(0.06 * SR)
        out[i:i + len(b)] += b[:len(out) - i]
        return out

    def match(self):
        n = self.noise(0.5)
        t = t_axis(0.5)
        strike = band(n, lo=2000, hi=7000) * env(len(n), 0.001, 0.06)
        flare = band(self.noise(0.5), lo=200, hi=1500) * np.minimum(1, t / 0.05) * np.exp(-t * 4) * 0.6
        return strike + flare

    def flame(self, d):
        n = self.noise(d)
        t = t_axis(d)
        return band(n, lo=80, hi=600) * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 2.3 * t))) * 0.25

    # --- hard SFX
    def flash(self):
        """Old flash gun: a rising charge whine, then a bright pop."""
        d = 0.45
        t = t_axis(d)
        whine = np.sin(2 * np.pi * np.cumsum(2000 + 5000 * t / d) / SR) * 0.15 * (t / d)
        out = np.concatenate([whine, np.zeros(int(0.4 * SR))])
        p = band(self.noise(0.3), lo=1500) * env(int(0.3 * SR), 0.0005, 0.05) * 1.4
        i = len(whine)
        out[i:i + len(p)] += p
        return out

    def popper(self):
        bang = self.thud() * 0.9
        snap = band(self.noise(0.2), lo=800) * env(int(0.2 * SR), 0.0005, 0.03) * 1.5
        rain = self.crumble(1.2) * 0.5
        out = np.zeros(int(1.4 * SR))
        out[:len(bang)] += bang
        out[:len(snap)] += snap
        i = int(0.1 * SR)
        out[i:i + len(rain)] += band(rain, lo=2500)[:len(out) - i]
        return out

    def sparkle(self):
        out = np.zeros(int(0.9 * SR))
        for k, f in enumerate((1568, 1976, 2349, 2637, 3136)):
            t = t_axis(0.5)
            s = np.sin(2 * np.pi * f * t) * env(len(t), 0.001, 0.12)
            i = int(k * 0.06 * SR)
            out[i:i + len(s)] += s * 0.35
        return out

    def tick(self):
        t = t_axis(0.05)
        return np.sin(2 * np.pi * 2400 * t) * env(len(t), 0.0005, 0.01)

    def heartbeat(self, d):
        out = np.zeros(int(d * SR))
        at = 0.0
        while at < d - 0.3:
            for dt, g in ((0, 1.0), (0.22, 0.7)):
                b = self.kick(0.25) * g
                i = int((at + dt) * SR)
                out[i:i + len(b)] += band(b, hi=200)[:max(0, len(out) - i)]
            at += 0.62
        return out

    def hit(self):
        b = self.thud() * 1.2
        tail = band(self.noise(1.2), hi=400) * env(int(1.2 * SR), 0.002, 0.4) * 0.5
        out = np.zeros(int(1.3 * SR))
        out[:len(b)] += b
        out[:len(tail)] += tail
        return out


def put(track, at, sig, gain):
    i = int(max(0.0, at) * SR)
    j = min(len(track), i + len(sig))
    if j > i:
        track[i:j] += sig[:j - i] * gain


def events(tl):
    """(time, layer, sound, gain); sound is a Foley method name or (name, duration)."""
    ev = []
    shots, lines = tl['shots'], tl.get('lines', [])
    stood = False
    for i, s in enumerate(shots):
        a, d = s['start'], s['end'] - s['start']
        props = s.get('props') or []
        acts = {x['id']: x for x in s.get('actors', [])}
        blink = next((e for e in tl['ages'].get('events', []) if e.get('shot') == s['id'] and not e.get('instant')), None)
        if i and s.get('beat') != shots[i - 1].get('beat'):
            ev.append((a - 0.25, 'sfx', 'whoosh', 0.35))
        if s.get('id') == 'hook':
            ev.append((0.0, 'sfx', 'pop', 0.7))   # something to hear on frame 0
            for k in range(3):
                ev.append((a + 0.3 + k * 0.7, 'foley', 'clink', 0.25))
        if 'camera' in props and 'dad' in acts and blink:
            ev.append((blink['t'] - 0.45, 'sfx', 'flash', 0.9))
            ev.append((blink['t'], 'foley', 'shutter', 0.7))
        if s.get('fx') == 'confetti':
            ev.append(((blink['t'] if blink else a + d * 0.3) - 0.05, 'sfx', 'popper', 1.0))
        if 'candles' in props and not any('candles' in (p.get('props') or []) for p in shots[:i]):
            ev.append((a + 0.2, 'foley', 'match', 0.8))
        if 'candles' in props:
            ev.append((a, 'amb', ('flame', d), 0.8))
        if blink:
            ev.append((blink['t'] - 0.05, 'sfx', 'poof', 0.8))
            ev.append((blink['t'] + 0.05, 'sfx', 'sparkle', 0.7))
            ev.append((blink['t'] + 0.1, 'foley', 'stretch', 0.9))
        toby = acts.get('toby')
        if toby and toby.get('at') == 'toby-stand' and not stood:
            stood = True
            ev.append((a + 0.05, 'foley', 'scrape', 0.7))
        for who, x in acts.items():
            if x.get('do') in ('wave', 'shout', 'measure', 'talk') and who != 'toby':
                ev.append((a + 0.1, 'foley', 'cloth', 0.35))
            if x.get('do') == 'wave':
                for k in range(2):
                    ev.append((a + 0.15 + k * 0.25, 'foley', 'step', 0.5))
        if s.get('cam', {}).get('on') == 'counter':
            ev.append((a + 0.05, 'sfx', 'beep', 0.6))
            for k in range(3):
                ev.append((a + 0.42 + k * 0.05, 'sfx', 'tick', 0.5))
    last = shots[-1]
    if (last.get('cam') or {}).get('move') == 'shake':
        prev = shots[-2]
        ev.append((prev['start'], 'sfx', ('heartbeat', last['end'] - prev['start']), 0.35))
        ev.append((last['end'] - 0.04, 'sfx', 'hit', 1.0))   # lands on the cut to black
    if tl.get('card'):   # the chapter card after the cut to black: one soft sparkle, then quiet
        ev.append((tl['card']['start'] + 0.3, 'sfx', 'sparkle', 0.4))
    for ln in lines:  # the counter's line gets its own beep, the dub goes on top
        if ln.get('who') == 'counter':
            ev.append((ln['start'] - 0.05, 'sfx', 'beep', 0.5))
    return ev


CEIL = 10 ** (-2 / 20)


def make(tl):
    seed = int(hashlib.sha1(tl.get('name', 'blink').encode()).hexdigest()[:8], 16)
    kit = Foley(seed)
    dur = tl['duration']
    n = int(dur * SR)
    amb, foley, sfx = np.zeros(n), np.zeros(n), np.zeros(n)
    # ambience bed: room + fridge + birds, a dry tone under the counter insert
    bed = kit.room(dur) * 0.6 + kit.fridge(dur) + kit.birds(dur) * 0.5
    gate = np.ones(n)
    for s in tl['shots']:
        if (s.get('cam') or {}).get('on') == 'counter':
            gate[int(s['start'] * SR):int(s['end'] * SR)] = 0.25
    dip = np.ones(n)
    for ln in tl.get('lines', []):
        dip[int(max(0, ln['start'] - 0.1) * SR):int(min(dur, ln['end'] + 0.15) * SR)] = 0.63   # -4 dB under lines
    k = int(0.1 * SR)
    sm = lambda g: np.convolve(g, np.ones(k) / k, 'same')  # noqa: E731
    amb += bed * sm(gate) * sm(dip)
    fade = np.minimum(1, t_axis(dur) / 0.05)          # opens loud at frame 0, no fade-in
    for at, layer, what, gain in events(tl):
        sig = getattr(kit, what[0])(what[1]) if isinstance(what, tuple) else getattr(kit, what)()
        sig = sig / max(1.0, float(np.max(np.abs(sig))))   # hot synth hits (flash, popper) clip into square edges
        if isinstance(what, tuple) and what[0] == 'heartbeat':   # under the last line: the heartbeat sits low
            beat = np.zeros(n)
            put(beat, at, sig, gain)
            sfx += beat * sm(dip) ** 2
            continue
        put({'amb': amb, 'foley': foley, 'sfx': sfx}[layer], at, sig, gain)
    end = int(max(0, (tl['card']['start'] if tl.get('card') else dur) - 0.4) * SR)
    amb[end:] *= np.clip(np.linspace(1, -4, n - end), 0.2, 1)   # ambience dips under the hit, room tone stays
    stems = {'ambience': amb * fade * 0.7, 'foley': foley * 0.9, 'sfx': sfx}
    mix = np.tanh(sum(stems.values()) * 0.9)
    # sample peak at -2 dBFS keeps the AAC true peak under -1 dBTP (review 18/12)
    mix *= CEIL / (np.max(np.abs(mix)) + 1e-9)
    # the stems share one gain (no clipping) so the dub mixer gets them at the same balance as the mix
    g = CEIL / max(np.max(np.abs(v)) + 1e-9 for v in stems.values())
    return mix, {k2: v * g for k2, v in stems.items()}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('timeline')
    ap.add_argument('out')
    ap.add_argument('--stems')
    a = ap.parse_args()
    tl = json.load(open(a.timeline))
    mix, stems = make(tl)
    blocky.write(a.out, mix)
    if a.stems:
        os.makedirs(a.stems, exist_ok=True)
        for name, x in stems.items():
            blocky.write(os.path.join(a.stems, f'{name}.wav'), x)
    print(f'[blink-audio] {a.out} (ambience + foley + hard SFX, no music, no voice)')
