#!/usr/bin/env python3
"""audio.py TIMELINE.json OUT.wav [--stems DIR] [--events] — the sound of an "Every Time I BLINK" chapter, made in code.

The owner dubs the voice later (18/12: "video không có tiếng chỉ có âm thanh Ambience, Foley, Hard SFX
và srt"), so the mix has no music and no voice, only three layers:

- ambience: the place the chapter is in (tl.set) at its time of day (tl.time), dipped 4 dB under every
  line so the dub sits on top, a tight dry tone under the wrist-counter insert:
    kitchen  room tone, the fridge hum, birds through the window (night: crickets instead of birds);
    (kitchen setfx: toaster-pop = lever latch + pop, steam = the kettle's hiss, lights-dim = a switch click)
    living   room tone, a soft wall-clock tick-tock, faint birds outside by day, the TV's hum only in shots
             whose setfx has tv-on / tv-call;
    bedroom  a quieter room, a small ticking clock, birds by day (a dawn chorus in "morning"); at night
             crickets and a soft wind at the window instead of birds;
    school   classroom air, a distant children's murmur down the hall, a far playground whistle now and then;
    yard     outdoor air, a breeze in the trees, birds, a distant traffic hush; "dusk" fewer birds and
             crickets; "snow" muffled, almost silent, a soft wind only;
- foley: what the people and props touch (chair scrape, cloth, steps or snow crunch, plate clinks, the
  match and candle flames, shutters, chalk on the board, the swing chain, the kite, popcorn, bubbles,
  the lamp switch, the door, the moth, the pepper shaker, a remote's button);
- hard SFX: the story's beats (camera flash, confetti popper, the school bell, a sneeze, pigeons taking
  off, the TV and the video call's ring, chime and frozen-screen glitch, the self-timer's speeding beeps,
  the ball, the blink poof + sparkle, the counter tick-beep, a whoosh into each new beat, a heartbeat and
  a hit to black at the end).

Most triggers come straight from the timeline (shot setfx + the chapter's blink.setfx + the time
variant's setfx, shot fx, held props, walking actors); a brief can add more with a shot's "sfx" list:
["chop", {"kind": "latch", "at": 1.2, "gain": 0.8}] (at = seconds into the shot, kinds in SHOT_SFX).
fx "feathers" brings a few pigeon wing flaps; fx "papers" (flying sheets) a paper rustle and no birds; fx "burst"
(a balloon popping, props.py POP_U) a balloon pop. setfx "timer-noflash" is the self-timer without the white pop.

Synth helpers are the blocky channel's (tools/blocky/audio.py); every sound is generated, deterministic
per chapter name. --stems writes ambience.wav, foley.wav and sfx.wav beside the mix; --events prints the
event list.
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

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))


def edge(x, a=0.003, b=0.012):
    """Short linear ramps at both ends so a new sound never starts or stops on a click."""
    x = np.array(x, dtype=float)
    n = len(x)
    ka, kb = min(n // 2, int(a * SR)), min(n // 2, int(b * SR))
    if ka:
        x[:ka] *= np.linspace(0, 1, ka)
    if kb:
        x[n - kb:] *= np.linspace(1, 0, kb)
    return x


def smooth(x, sec):
    """Moving average over `sec` seconds (cumulative sum: fast on a whole chapter)."""
    k = max(1, int(sec * SR))
    c = np.concatenate([[0.0], np.cumsum(np.asarray(x, dtype=float))])
    y = (c[k:] - c[:-k]) / k
    return np.concatenate([np.full(k // 2, y[0]), y, np.full(len(x) - len(y) - k // 2, y[-1])])


def add(out, at, sig, g=1.0):
    i = int(max(0.0, at) * SR)
    j = min(len(out), i + len(sig))
    if j > i:
        out[i:j] += sig[:j - i] * g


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

    def birds(self, d, gap=(1.2, 3.5)):
        out = np.zeros(int(d * SR))
        at = self.rng.uniform(0.2, 1.5)
        while at < d - 0.5:
            for k in range(int(self.rng.integers(1, 4))):  # a little phrase of chirps
                c = self.bird() * self.rng.uniform(0.15, 0.35)
                i = int((at + k * 0.13) * SR)
                out[i:i + len(c)] += c[:max(0, len(out) - i)]
            at += self.rng.uniform(*gap)
        return band(out, hi=6000)

    def slow(self, d, rate, lo=0.0, hi=1.0):
        """A smooth random curve between lo and hi that changes about `rate` times a second."""
        n = int(d * SR)
        k = max(2, int(d * rate) + 3)
        pts = self.rng.uniform(lo, hi, k)
        x = np.linspace(0, k - 2, n)
        i = np.floor(x).astype(int)
        f = x - i
        f = (1 - np.cos(np.pi * f)) / 2
        return pts[i] * (1 - f) + pts[i + 1] * f

    def crickets(self, d, n=3):
        """Night crickets: each one a pure ~4-5 kHz tone in pulsed chirps, singing in bouts, far off."""
        out = np.zeros(int(d * SR))
        for _ in range(n):
            f = self.rng.uniform(3900, 5100)
            rate = self.rng.uniform(1.3, 2.4)          # chirps a second
            pulses = int(self.rng.integers(2, 5))
            pg = 1 / self.rng.uniform(24, 34)
            g = self.rng.uniform(0.5, 1.0)
            L = 0.014
            t = t_axis(L)
            pulse = np.sin(2 * np.pi * f * t) * np.sin(np.pi * t / L) ** 2
            chirp = np.zeros(int((pulses * pg + L) * SR) + 1)
            for p in range(pulses):
                add(chirp, p * pg, pulse, 1.0 - 0.15 * p)
            bout = self.slow(d, 0.15) > 0.35             # sings for a while, rests for a while
            at = self.rng.uniform(0, 1 / rate)
            while at < d - 0.3:
                if bout[int(at * SR)]:
                    add(out, at, chirp, g * self.rng.uniform(0.8, 1.0))
                at += (1 / rate) * self.rng.uniform(0.93, 1.07)
        return out

    def wind(self, d, lo=120, hi=900, rate=0.12):
        """A soft wind: two bands of noise, each swelling slowly on its own."""
        a = band(self.noise(d), lo=lo, hi=hi) * self.slow(d, rate, 0.25, 1.0)
        b = band(self.noise(d), lo=hi * 0.7, hi=hi * 2.4) * self.slow(d, rate * 1.7, 0.0, 1.0) ** 2 * 0.35
        return a + b

    def tick(self):
        t = t_axis(0.05)
        return np.sin(2 * np.pi * 2400 * t) * env(len(t), 0.0005, 0.01)

    def clocktick(self, f):
        t = t_axis(0.06)
        click = band(self.noise(0.06), lo=1500, hi=6000) * env(len(t), 0.0002, 0.003)
        ping = np.sin(2 * np.pi * f * t) * env(len(t), 0.0005, 0.012) * 0.6
        return edge(click + ping, 0.0005, 0.005)

    def clock(self, d, period=1.0, f=(1900, 1600)):
        """A wall clock: tick ... tock, one a second."""
        out = np.zeros(int(d * SR))
        k = 0
        at = self.rng.uniform(0.1, period)
        while at < d - 0.1:
            add(out, at, self.clocktick(f[k % len(f)]), 1.0)
            at += period
            k += 1
        return out

    def murmur(self, d, voices=7):
        """Children down the hall: pitched, syllable-shaped babble behind a wall, no words."""
        out = np.zeros(int(d * SR))
        t = t_axis(d)
        for _ in range(voices):
            f0 = self.rng.uniform(230, 360) * (1 + 0.08 * (self.slow(d, 1.5) - 0.5))
            ph = np.cumsum(f0) / SR
            buzz = 2 * (ph % 1.0) - 1                                    # a soft sawtooth "voice"
            syl = self.slow(d, self.rng.uniform(3.5, 5.0)) ** 2           # syllables
            phrase = smooth(self.slow(d, 0.4) > 0.45, 0.1)                # talks, pauses
            v = band(buzz, lo=300, hi=1600) * 0.6 + band(self.noise(d), lo=400, hi=1800) * 0.25
            out += v * syl * phrase * self.rng.uniform(0.5, 1.0)
        return band(out, hi=1100) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.05 * t))

    def whistle(self, far=False):
        """A coach's pea whistle: a ~2.9 kHz tone with the pea's fast trill."""
        L = self.rng.uniform(0.45, 0.8) if far else 0.7
        t = t_axis(L)
        tr = self.rng.uniform(24, 32)
        f = 2900 + 160 * np.sin(2 * np.pi * tr * t)
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.65 + 0.35 * np.sin(2 * np.pi * tr * t))
        s += band(self.noise(L), lo=2000, hi=5000) * 0.15
        s *= np.minimum(1, t / 0.02) * np.clip((L - t) / 0.08, 0, 1)
        if far:   # far across the playground: thin, with a little slap-back off the school wall
            s = band(s, lo=1500, hi=3800)
            out = np.zeros(len(s) + int(0.3 * SR))
            add(out, 0, s)
            add(out, 0.11, s, 0.35)
            add(out, 0.23, s, 0.12)
            return edge(out)
        return edge(s)

    def whistles(self, d):
        out = np.zeros(int(d * SR))
        at = self.rng.uniform(4, 9)
        while at < d - 1.2:
            add(out, at, self.whistle(far=True), 1.0)
            if self.rng.random() < 0.4:   # sometimes two short blasts
                add(out, at + 0.9, self.whistle(far=True), 0.8)
            at += self.rng.uniform(9, 17)
        return out

    def traffic(self, d):
        """A town far away: a low hush, and now and then a car passing on a distant road."""
        n = np.cumsum(self.noise(d)) * 0.02
        n -= np.convolve(n, np.ones(4801) / 4801, 'same')
        out = band(n, lo=50, hi=350) * 0.3
        t = t_axis(d)
        swell = np.zeros(len(t))
        at = self.rng.uniform(1, 5)
        while at < d:
            w = self.rng.uniform(1.5, 3.0)
            swell += np.exp(-0.5 * ((t - at) / w) ** 2) * self.rng.uniform(0.5, 1.0)
            at += self.rng.uniform(4, 10)
        out += band(self.noise(d), lo=80, hi=700) * swell * 0.25
        return out

    def leaves(self, d, amount=1.0):
        """A breeze in the trees: soft high rustle, swelling and settling."""
        return band(self.noise(d), lo=1500, hi=6500) * self.slow(d, 0.3, 0.0, 1.0) ** 2 * 0.08 * amount

    def tv_hum(self, d):
        t = t_axis(d)
        hum = np.sin(2 * np.pi * 120 * t) + 0.5 * np.sin(2 * np.pi * 180 * t) + 0.3 * np.sin(2 * np.pi * 60 * t)
        return hum * 0.03 + band(self.noise(d), lo=4000, hi=9000) * 0.006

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

    def resonant_clicks(self, times, rate_f, L, f_res, decay=0.004):
        """Stick-slip friction (a creak): a click train through a short resonance."""
        n = int(L * SR)
        imp = np.zeros(n)
        for x in times:
            i = int(x * SR)
            if 0 <= i < n:
                imp[i] += 1.0
        k = t_axis(0.03)
        ker = np.sin(2 * np.pi * f_res * k) * np.exp(-k / decay)
        return np.convolve(imp, ker)[:n]

    def creak(self, L, f_lo, f_hi, res, decay=0.004):
        t = t_axis(L)
        rate = f_lo + (f_hi - f_lo) * (t / L) + 0.15 * f_lo * (self.slow(L, 12) - 0.5)
        ph = np.cumsum(rate) / SR
        times = np.nonzero(np.diff(np.floor(ph)) > 0)[0] / SR
        s = self.resonant_clicks(times, rate, L, res, decay)
        s = band(s, lo=200, hi=4000)
        return edge(s * np.sin(np.pi * t / L) ** 0.7)

    def swing_creaks(self, d, period=2.4):
        """The swing chain: a squeak at each end of the swing's arc (yard.py swing_angle), a light jingle."""
        out = np.zeros(int((d + 0.6) * SR))
        at, k = period / 4, 0
        while at < d - 0.2:
            up = k % 2 == 0
            s = self.creak(0.38, 380 if up else 520, 520 if up else 360, self.rng.uniform(1300, 1700), 0.003)
            add(out, at - 0.19, s, 0.9)
            if self.rng.random() < 0.6:
                add(out, at - 0.05, self.clink() * 0.15)
            at += period / 2
            k += 1
        return out

    def chalk_stroke(self, L):
        t = t_axis(L)
        grain = (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * self.rng.uniform(25, 45) * t))) ** 2
        s = band(self.noise(L), lo=1500, hi=7000) * grain * np.clip(np.minimum(t / 0.015, (L - t) / 0.04), 0, 1)
        tap = band(self.noise(0.02), lo=1500, hi=6000) * env(int(0.02 * SR), 0.0003, 0.003)
        s[:len(tap)] += tap * 1.2
        if self.rng.random() < 0.15:   # the odd chalk squeak
            ft = self.rng.uniform(2200, 3200) + 60 * np.sin(2 * np.pi * 9 * t)
            s += np.sin(2 * np.pi * np.cumsum(ft) / SR) * np.sin(np.pi * t / L) ** 2 * 0.18
        return edge(s)

    def chalk_write(self, d):
        """Chalk-write (school.py): rows write themselves from 8% to 88% of the shot."""
        out = np.zeros(int((d + 0.4) * SR))
        at = 0.08 * d
        while at < 0.86 * d:
            L = self.rng.uniform(0.12, 0.3)
            add(out, at, self.chalk_stroke(L), self.rng.uniform(0.6, 1.0))
            at += L + self.rng.uniform(0.03, 0.1)
        return edge(out)

    def chalk_snap(self):
        out = np.zeros(int(0.45 * SR))
        t = t_axis(0.04)
        crack = band(self.noise(0.04), lo=1500, hi=9000) * env(len(t), 0.0002, 0.006)
        ping = np.sin(2 * np.pi * 3400 * t) * env(len(t), 0.0003, 0.01) * 0.5
        add(out, 0, crack + ping)
        add(out, 0.012, crack * 0.5)
        for _ in range(4):   # the bits fall on the tray
            g = band(self.noise(0.02), lo=2000, hi=7000) * env(int(0.02 * SR), 0.0002, 0.003)
            add(out, self.rng.uniform(0.08, 0.3), g, self.rng.uniform(0.15, 0.35))
        tt = t_axis(0.3)
        add(out, 0.02, band(self.noise(0.3), hi=1500) * env(len(tt), 0.01, 0.08) * 0.3)   # a little dust puff
        return edge(out)

    def pencil(self, L):
        """A pencil line drawn on the door frame (bedroom "door-mark": drawn over the first 60% of the shot)."""
        t = t_axis(L)
        grain = (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * self.rng.uniform(30, 50) * t))) ** 2
        return edge(band(self.noise(L), lo=2500, hi=8000) * grain * np.sin(np.pi * t / L) ** 0.5 * 0.7, 0.01, 0.03)

    def shake(self):
        """One shake of a pepper shaker: grains rattling in glass."""
        L = 0.12
        s = band(self.noise(L), lo=3000, hi=9000) * np.sin(np.pi * t_axis(L) / L) ** 2
        return edge(s * (0.6 + 0.4 * self.slow(L, 60)))

    def snow_step(self):
        """Boots in snow: a tight crunch of tiny cracks and a soft press."""
        L = 0.16
        out = np.zeros(int(L * SR))
        for _ in range(28):
            x = self.rng.uniform(0, 0.11) ** 1.3 / 0.11 ** 0.3
            g = band(self.noise(0.004), lo=800, hi=5000) * env(int(0.004 * SR), 0.0001, 0.0008)
            add(out, x, g, self.rng.uniform(0.3, 1.0) * (1 - x / 0.14))
        add(out, 0, band(self.noise(0.08), hi=250) * env(int(0.08 * SR), 0.002, 0.03) * 0.6)
        return edge(band(out, hi=4500), 0.001, 0.01)

    def lamp_click(self):
        out = np.zeros(int(0.1 * SR))
        t = t_axis(0.02)
        c = band(self.noise(0.02), lo=1500, hi=7000) * env(len(t), 0.0002, 0.003) + np.sin(2 * np.pi * 2200 * t) * env(len(t), 0.0003, 0.006) * 0.5
        add(out, 0, c)
        add(out, 0.028, c * 0.6)
        return edge(out, 0.0005, 0.01)

    def flicker_tick(self):
        t = t_axis(0.012)
        return edge(band(self.noise(0.012), lo=2500, hi=8000) * env(len(t), 0.0001, 0.0015), 0.0003, 0.003)

    def door_creak(self, L):
        out = np.zeros(int((L + 0.1) * SR))
        add(out, 0, self.clack() * 0.5)                       # the latch
        add(out, 0.06, self.creak(L, 55, 120, self.rng.uniform(650, 900), 0.006), 1.0)
        return out

    def moth(self, d):
        """A moth: soft wing flutter that circles the lamp, taps the shade, then comes at the camera (u > 0.45)."""
        t = t_axis(d)
        u = t / d
        flap = (0.5 + 0.5 * np.sin(2 * np.pi * 32 * t)) ** 2
        near = np.where(u < 0.45, 0.35 + 0.25 * np.sin(4 * t), 0.35 + 0.65 * np.clip((u - 0.45) / 0.45, 0, 1))
        s = band(self.noise(d), lo=150, hi=1400) * flap * near * 0.6
        for _ in range(3):   # taps on the lamp shade
            add(s, self.rng.uniform(0.05, 0.4) * d, self.flicker_tick(), 0.5)
        return edge(s, 0.05, 0.05)

    def steam(self, d):
        return edge(band(self.noise(d), lo=2500, hi=9000) * self.slow(d, 1.0, 0.4, 1.0) * 0.12, 0.2, 0.2)

    def rustle(self, d):
        """Leaves whirling past: crackly high rustle in irregular grains."""
        g = self.slow(d, 18) ** 3
        return edge(band(self.noise(d), lo=1500, hi=7000) * g * np.sin(np.pi * t_axis(d) / d) * 0.5, 0.05, 0.05)

    def kite_flutter(self, d, free=False):
        """A paper kite snapping in the wind; "kite-free" also whips loose at 15% of the shot."""
        t = t_axis(d)
        rate = 10 + 8 * self.slow(d, 2)
        am = np.abs(np.sin(2 * np.pi * np.cumsum(rate) / SR)) ** 3
        s = band(self.noise(d), lo=300, hi=3500) * (0.3 + 0.7 * am) * (0.6 + 0.4 * self.slow(d, 1.5))
        if free:
            w = self.whoosh(0.6)
            add(s, 0.15 * d, w, 1.2)
        return edge(s * 0.5, 0.08, 0.15)

    def crinkle(self):
        """One sheet of paper flexing: a dry crackle of a few tiny grains, 1.5-7 kHz."""
        L = self.rng.uniform(0.05, 0.12)
        out = np.zeros(int(L * SR) + 1)
        for _ in range(int(self.rng.integers(4, 9))):
            g = band(self.noise(0.008), lo=1500, hi=7000) * env(int(0.008 * SR), 0.0003, 0.003)
            add(out, self.rng.uniform(0, L - 0.008), g, self.rng.uniform(0.4, 1.0))
        return edge(out, 0.001, 0.01)

    def paper_rustle(self, d):
        """Papers flying out (fx "papers", props.py burst 20-75 % of the shot): a swish as the sheets spill,
        crackling sheets, then a few soft slaps as they land. No wing flaps (that is "feathers")."""
        out = np.zeros(int((d + 0.4) * SR))
        t = t_axis(0.5)
        add(out, 0.18 * d, band(self.noise(0.5), lo=600, hi=4000) * np.sin(np.pi * t / 0.5) ** 2 * 0.45)   # the spill
        for _ in range(int(10 + 6 * d)):
            add(out, d * (0.2 + 0.55 * self.rng.beta(1.6, 2.0)), self.crinkle(), self.rng.uniform(0.25, 0.7))
        for _ in range(3):   # sheets landing flat
            L = 0.06
            sl = band(self.noise(L), lo=300, hi=2500) * env(int(L * SR), 0.001, 0.02)
            add(out, d * self.rng.uniform(0.6, 0.92), edge(sl, 0.0005, 0.01), self.rng.uniform(0.2, 0.4))
        return out

    def paper(self):
        """A short paper crinkle by name (SHOT_SFX "paper"): a page turned, a sheet picked up."""
        out = np.zeros(int(0.7 * SR))
        t = t_axis(0.35)
        add(out, 0.0, band(self.noise(0.35), lo=900, hi=5000) * np.sin(np.pi * t / 0.35) ** 2 * 0.35)
        for _ in range(7):
            add(out, self.rng.uniform(0.02, 0.5), self.crinkle(), self.rng.uniform(0.4, 0.9))
        return edge(out)

    def sniff(self):
        """Two quick sniffs through the nose (onions, smelling something): airy rising hiss, 0.12 s each."""
        out = np.zeros(int(0.5 * SR))
        for k in range(2):
            L = 0.12 if k == 0 else 0.16
            t = t_axis(L)
            sh = np.sin(np.pi * (t / L) ** 0.7) ** 2
            s = band(self.noise(L), lo=700 + 300 * k, hi=5200) * sh * 0.5 + band(self.noise(L), lo=250, hi=700) * sh * 0.15
            add(out, k * 0.2, edge(s, 0.004, 0.02))
        return out

    def tap(self):
        """A fingertip tap on wood or glass: a tiny click with a short knock under it."""
        t = t_axis(0.06)
        click = band(self.noise(0.06), lo=1800, hi=7000) * env(len(t), 0.0002, 0.003)
        knock = np.sin(2 * np.pi * (320 + 140 * np.exp(-t * 60)) * t) * env(len(t), 0.0005, 0.018)
        return edge(click * 0.7 + knock * 0.8, 0.0002, 0.01)

    def balloon_pop(self):
        """A balloon bursting (fx "burst"): a sharp crack, a low thump and a short flutter of rubber bits."""
        out = np.zeros(int(0.45 * SR))
        t = t_axis(0.12)
        crack = band(self.noise(0.12), lo=700, hi=8000) * env(len(t), 0.0002, 0.025) * 1.3
        thump = np.sin(2 * np.pi * np.cumsum(90 + 140 * np.exp(-t * 50)) / SR) * env(len(t), 0.0005, 0.05) * 0.8
        add(out, 0.0, edge(crack + thump, 0.0002, 0.02))
        for _ in range(5):
            add(out, self.rng.uniform(0.05, 0.3), self.crinkle(), self.rng.uniform(0.08, 0.2))
        return out

    def flap(self):
        t = t_axis(0.07)
        return edge(band(self.noise(0.07), lo=250, hi=2500) * env(len(t), 0.004, 0.025) +
                    band(self.noise(0.07), hi=300) * env(len(t), 0.003, 0.02) * 0.6, 0.002, 0.01)

    def pigeons(self, d, mode='fly', n=8):
        """The flock (yard.py): "fly" bursts up from 5-30% of the shot and flies off; "land" comes in and settles."""
        out = np.zeros(int((d + 0.5) * SR))
        for i in range(n):
            start = 0.05 + 0.035 * ((i * 5) % 8)
            rate = self.rng.uniform(8.5, 11)
            if mode == 'fly':
                a, b = start * d, min(d, start * d + 0.75 * d)
            else:
                a, b = 0.0, max(0.2, (0.85 - start * 0.5) * d)
            at = a
            while at < b:
                f = (at - a) / max(1e-3, b - a)
                g = np.exp(-3 * f) if mode == 'fly' else 0.35 + 0.65 * f
                add(out, at, self.flap(), g * self.rng.uniform(0.6, 1.0))
                at += 1 / rate * self.rng.uniform(0.9, 1.1)
        if mode == 'fly':
            add(out, 0.05 * d, self.whoosh(0.7), 0.6)   # the whole flock lifting at once
        return out

    def popcorn(self, d):
        """Popcorn flying everywhere (props.py burst: 20-75% of the shot): pops, then kernels landing."""
        out = np.zeros(int((d + 0.4) * SR))
        for _ in range(24):
            at = d * (0.18 + 0.55 * self.rng.beta(1.5, 2.2))
            t = t_axis(0.03)
            f = self.rng.uniform(500, 900) * np.exp(-t * 30) + 200
            p = band(self.noise(0.03), lo=800, hi=6000) * env(len(t), 0.0002, 0.004) + np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.0003, 0.012) * 0.7
            add(out, at, edge(p, 0.0002, 0.004), self.rng.uniform(0.4, 1.0))
        for _ in range(10):
            add(out, d * self.rng.uniform(0.55, 0.95), self.flicker_tick(), self.rng.uniform(0.2, 0.5))
        return out

    def bubble_pop(self):
        t = t_axis(0.02)
        f = self.rng.uniform(1200, 2400) * (1 + 0.6 * t / 0.012)
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.0004, 0.005)
        s += band(self.noise(0.02), lo=2000, hi=8000) * env(len(t), 0.0002, 0.002) * 0.4
        return edge(s, 0.0002, 0.004)

    def bubbles(self, d, last=None):
        """Bubbles drifting at him (props.py stream: from 25% of the shot), popping; one on his nose."""
        out = np.zeros(int((d + 0.8) * SR))
        t = t_axis(0.5)
        add(out, 0.2 * d, band(self.noise(0.5), lo=300, hi=2000) * np.sin(np.pi * t / 0.5) ** 2 * 0.25)   # the wand blown
        for _ in range(6):
            add(out, d * self.rng.uniform(0.55, 0.95), self.bubble_pop(), self.rng.uniform(0.3, 0.7))
        if last is not None:
            add(out, last, self.bubble_pop(), 1.0)
        return out

    def remote_click(self):
        t = t_axis(0.02)
        return edge(band(self.noise(0.02), lo=2000, hi=8000) * env(len(t), 0.0002, 0.002) + np.sin(2 * np.pi * 4000 * t) * env(len(t), 0.0002, 0.004) * 0.4, 0.0002, 0.004)

    def drip(self):
        t = t_axis(0.08)
        f = 600 + 900 * np.minimum(1, t / 0.02)
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.001, 0.02)
        return edge(s + band(self.noise(0.08), lo=3000) * env(len(t), 0.0005, 0.004) * 0.2, 0.0005, 0.01)

    def chop(self):
        t = t_axis(0.12)
        s = band(self.noise(0.12), hi=1200) * env(len(t), 0.0005, 0.02) + band(self.noise(0.12), lo=2000, hi=6000) * env(len(t), 0.0002, 0.004) * 0.7
        return edge(s, 0.0003, 0.01)

    def latch(self):
        out = np.zeros(int(0.35 * SR))
        add(out, 0, self.clack() * 0.8)
        add(out, 0.07, self.clack() * 0.8)
        t = t_axis(0.25)
        add(out, 0.08, np.sin(2 * np.pi * 2600 * t) * env(len(t), 0.0005, 0.05) * 0.2)
        return edge(out)

    # --- hard SFX
    def flash(self):
        """Old flash gun: a rising charge whine, then a bright pop."""
        d = 0.45
        t = t_axis(d)
        whine = np.sin(2 * np.pi * np.cumsum(2000 + 5000 * t / d) / SR) * 0.15 * (t / d)
        out = np.concatenate([whine, np.zeros(int(0.4 * SR))])
        p = band(self.noise(0.3), lo=1500, hi=9000) * env(int(0.3 * SR), 0.001, 0.05) * 1.4   # hi/attack: no true-peak overs
        i = len(whine)
        out[i:i + len(p)] += p
        return out

    def flash_pop(self):
        """The flash without its charge whine (a second pop, the self-timer's)."""
        return edge(band(self.noise(0.3), lo=1500, hi=9000) * env(int(0.3 * SR), 0.001, 0.05) * 1.4, 0.0005, 0.02)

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

    def tink(self):
        """A snowflake on an eyelash: one tiny glassy note."""
        t = t_axis(0.4)
        return edge((np.sin(2 * np.pi * 3520 * t) + 0.4 * np.sin(2 * np.pi * 5280 * t)) * env(len(t), 0.0005, 0.08) * 0.6)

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

    def bell(self, d, ring=1.5):
        """The school's electric bell (school.py "bell"): the hammer hits the dome ~17 times a second for `ring` s
        (review 18/12: a bell over the whole 4 s shot was ~-8.5 LUFS short-term, the loudest thing in chapter 4),
        then it stops and the dome rings out (~1 s)."""
        ring = min(d, ring)
        out = np.zeros(int((ring + 1.3) * SR))
        t = t_axis(0.35)
        f0 = self.rng.uniform(1150, 1300)
        parts = ((1, 1.0), (2.32, 0.5), (4.1, 0.3), (5.9, 0.15))
        strike = sum(np.sin(2 * np.pi * f0 * r * t) * g * np.exp(-t * (7 + 9 * k)) for k, (r, g) in enumerate(parts))
        strike += band(self.noise(0.35), lo=2000, hi=7000) * env(len(t), 0.0002, 0.002) * 0.5
        strike = edge(strike, 0.0003, 0.02)
        at = 0.0
        while at < ring:
            g = 0.5 + 0.5 * min(1.0, at / 0.4)
            add(out, at, strike, g * self.rng.uniform(0.85, 1.0))
            at += 1 / 17.5 * self.rng.uniform(0.97, 1.03)
        tt = t_axis(1.2)   # the dome rings on after the last hit, the high partials die first
        tail = sum(np.sin(2 * np.pi * f0 * r * tt) * g * np.exp(-tt * (3.5 + 5 * k)) for k, (r, g) in enumerate(parts))
        add(out, at, edge(tail, 0.002, 0.05), 0.45)
        return edge(band(out, hi=6000), 0.002, 0.05)

    def sneeze(self, scale=1.0):
        """Ah ... ah ... CHOO, all filtered noise. The "ch" lands SNEEZE_LEAD s into the sound."""
        out = np.zeros(int((SNEEZE_LEAD + 0.6) * SR))
        at = 0.0
        for L, g, sc in ((0.32, 0.35, 1.0), (0.38, 0.5, 1.1)):
            t = t_axis(L)
            sh = (t / L) ** 1.5 * np.clip((L - t) / 0.04, 0, 1)
            add(out, at, edge(band(self.noise(L), lo=450 * scale * sc, hi=1600 * scale * sc) * sh * g))
            at += L + (0.1 if g < 0.4 else 0.12)
        t = t_axis(0.09)
        ch = band(self.noise(0.09), lo=2500 * scale, hi=8000) * env(len(t), 0.002, 0.035)
        add(out, SNEEZE_LEAD, edge(ch, 0.001, 0.01), 1.0)
        t = t_axis(0.5)
        oo = band(self.noise(0.5), lo=220 * scale, hi=800 * scale) * env(len(t), 0.01, 0.13)
        add(out, SNEEZE_LEAD + 0.03, edge(oo, 0.002, 0.03), 1.4)
        add(out, SNEEZE_LEAD + 0.01, band(self.kick(0.15), hi=300), 0.25)   # the whole body jolts
        return out

    def tv_on(self):
        out = np.zeros(int(0.6 * SR))
        add(out, 0, self.clack() * 0.4)
        t = t_axis(0.15)
        add(out, 0.01, np.sin(2 * np.pi * 70 * t) * env(len(t), 0.002, 0.05) * 0.8)
        t = t_axis(0.5)
        add(out, 0.03, band(self.noise(0.5), lo=3000, hi=9000) * np.minimum(1, t / 0.08) * np.exp(-t * 6) * 0.35)
        return edge(out)

    def call_ring(self):
        """A video call ringing: three soft rising notes, twice."""
        out = np.zeros(int(1.5 * SR))
        for r in range(2):
            for k, f in enumerate((659.3, 784.0, 987.8)):
                add(out, r * 0.7 + k * 0.13, edge(self.pluck(f, 0.5), 0.002, 0.15), 0.6)
        return edge(out)

    def call_chime(self):
        """The call connects: two bright notes up."""
        out = np.zeros(int(0.9 * SR))
        for k, f in enumerate((784.0, 1174.7)):
            t = t_axis(0.6)
            s = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t)) * env(len(t), 0.003, 0.18)
            add(out, k * 0.12, edge(s), 0.6)
        return out

    def glitch(self):
        """The call freezes: one grain of sound stutters, buzzes, then drops away."""
        out = np.zeros(int(0.75 * SR))
        t = t_axis(0.03)
        grain = edge((np.sign(np.sin(2 * np.pi * 350 * t)) * 0.4 + band(self.noise(0.03), lo=1000, hi=5000)) * 0.8, 0.001, 0.003)
        for k in range(7):
            add(out, k * 0.045, grain, self.rng.uniform(0.5, 1.0))
        t = t_axis(0.12)
        buzz = np.round(np.sin(2 * np.pi * 220 * t) * 3) / 3 * env(len(t), 0.002, 0.08)
        add(out, 0.33, edge(buzz, 0.001, 0.01), 0.5)
        t = t_axis(0.22)
        f = 600 * np.exp(-t * 7) + 140
        add(out, 0.46, edge(np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.003, 0.1)), 0.6)
        return out

    def reconnect(self):
        out = np.zeros(int(0.35 * SR))
        for k, f in enumerate((660, 990)):
            t = t_axis(0.12)
            add(out, k * 0.09, edge(np.sin(2 * np.pi * f * t) * env(len(t), 0.002, 0.04)), 0.6)
        return out

    def timer_beep(self):
        t = t_axis(0.06)
        return edge(np.sin(2 * np.pi * 2900 * t) * env(len(t), 0.002, 0.03), 0.001, 0.008)

    def timer(self, d):
        """The tripod's self-timer (living.py "timer"): beeps that speed up with its light, phase 1.6u + 7u^3."""
        out = np.zeros(int((d + 0.3) * SR))
        u = np.linspace(0, 0.93, 4000)
        ph = 1.6 * u + 7.0 * u ** 3
        for k in range(int(ph[-1]) + 1):
            add(out, float(u[np.searchsorted(ph, k)]) * d, self.timer_beep(), 0.7)
        return out

    def kick_ball(self):
        t = t_axis(0.2)
        f = 50 + 120 * np.exp(-t * 40)
        body = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.0005, 0.05)
        slap = band(self.noise(0.2), lo=300, hi=3000) * env(len(t), 0.0003, 0.012)
        return edge(body + slap * 0.8, 0.0003, 0.02)

    def bonk(self):
        """The ball off his head: a rubbery boing."""
        t = t_axis(0.5)
        f = 180 + 70 * np.exp(-t * 20) + 25 * np.sin(2 * np.pi * 12 * t) * np.exp(-t * 6)
        s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.001, 0.15)
        s += band(self.noise(0.5), lo=400, hi=3000) * env(len(t), 0.0003, 0.01) * 0.6
        return edge(s)

    def gusts(self, d, strong=True):
        """Gusts (yard "wind", bedroom "curtain-wind"): swells of air across the shot."""
        out = np.zeros(int((d + 2.5) * SR))
        at = 0.0
        while at < d:
            L = self.rng.uniform(1.2, 2.4)
            t = t_axis(L)
            sh = np.sin(np.pi * t / L) ** 2
            g = band(self.noise(L), lo=120, hi=900) * sh
            if strong:
                g += band(self.noise(L), lo=900, hi=3000) * sh ** 3 * 0.35
            add(out, at, edge(g, 0.01, 0.05), self.rng.uniform(0.7, 1.0))
            at += L * self.rng.uniform(0.55, 0.8)
        return edge(out)


SNEEZE_LEAD = 0.92   # s from the first "ah" to the "ch" of the sneeze

# a shot's "sfx" list may name these (method, layer, gain)
SHOT_SFX = {
    'pop': ('pop', 'sfx', 0.7), 'poof': ('poof', 'sfx', 0.8), 'whoosh': ('whoosh', 'sfx', 0.5), 'sparkle': ('sparkle', 'sfx', 0.6),
    'flash': ('flash', 'sfx', 0.9), 'flash-pop': ('flash_pop', 'sfx', 0.9), 'shutter': ('shutter', 'foley', 0.7),
    'clink': ('clink', 'foley', 0.4), 'step': ('step', 'foley', 0.5), 'thud': ('thud', 'sfx', 0.7), 'ding': ('ding', 'sfx', 0.5),
    'chop': ('chop', 'foley', 0.6), 'latch': ('latch', 'foley', 0.7), 'drip': ('drip', 'foley', 0.5), 'click': ('remote_click', 'foley', 0.5),
    'lamp': ('lamp_click', 'foley', 0.5), 'whistle': ('whistle', 'sfx', 0.6), 'boing': ('bonk', 'sfx', 0.8), 'kick': ('kick_ball', 'sfx', 0.8),
    'tink': ('tink', 'sfx', 0.4), 'sneeze': ('sneeze', 'sfx', 0.8), 'tv-on': ('tv_on', 'sfx', 0.5), 'ring': ('call_ring', 'sfx', 0.5),
    'chime': ('call_chime', 'sfx', 0.5), 'glitch': ('glitch', 'sfx', 0.6), 'beep': ('beep', 'sfx', 0.6), 'shake': ('shake', 'foley', 0.4),
    'snap': ('chalk_snap', 'foley', 0.7), 'scrape': ('scrape', 'foley', 0.6), 'cloth': ('cloth', 'foley', 0.4), 'popper': ('popper', 'sfx', 1.0),
    'sniff': ('sniff', 'foley', 0.5), 'tap': ('tap', 'foley', 0.6), 'paper': ('paper', 'foley', 0.5),
    'balloon-pop': ('balloon_pop', 'sfx', 0.9),
}


def put(track, at, sig, gain):
    i = int(max(0.0, at) * SR)
    j = min(len(track), i + len(sig))
    if j > i:
        track[i:j] += sig[:j - i] * gain


def set_data(name):
    p = os.path.join(ROOT, 'shotcraft', 'blink-sets', f'{name}.json')
    try:
        return json.load(open(p))
    except (OSError, ValueError):
        return {}


def as_list(x):
    return [x] if isinstance(x, str) else list(x or [])


def dress(tl):
    """Chapter-wide setfx: the brief's blink.setfx + the time variant's setfx (as kitchen.py dresses every shot)."""
    vt = set_data(tl.get('set', 'kitchen')).get('variants', {}).get(tl.get('time', ''), {})
    return set(as_list(tl.get('setfx'))) | set(as_list(vt.get('setfx')))


def shot_fx(s, chapter):
    return set(as_list(s.get('setfx'))) | chapter


def fx_kind(s):
    f = s.get('fx')
    if isinstance(f, dict):
        return f.get('kind'), f.get('from')
    return f, ('pip' if f == 'dust' else None)


def blink_of(tl, s):
    return next((e for e in tl['ages'].get('events', []) if e.get('shot') == s['id'] and not e.get('instant')), None)


def is_photo(s):
    """Someone takes a picture in this shot (Dad's party camera or the photographer's big camera)."""
    acts = s.get('actors', [])
    return (('camera' in (s.get('props') or []) and any(a['id'] == 'dad' for a in acts))
            or any(a.get('hold') == 'big-camera' for a in acts) or s.get('fx') == 'flash')


def photo_pops(s, fx):
    """school.py: the softbox pops at the shot's blink (blink.at, else 45%), "twice": 0.3 of the shot before it too."""
    at = (s.get('blink') or {}).get('at', 0.45)
    if 'photo-light-twice' in fx:
        return [max(0.08, at - 0.3), at]
    if 'photo-light' in fx:
        return [at]
    return []


def events(tl):
    """(time, layer, sound, gain); sound is a Foley method name or (name, *args)."""
    ev = []
    shots, lines = tl['shots'], tl.get('lines', [])
    chapter = dress(tl)
    stood = False
    for i, s in enumerate(shots):
        a, d = s['start'], s['end'] - s['start']
        props = s.get('props') or []
        acts = {x['id']: x for x in s.get('actors', [])}
        blink = blink_of(tl, s)
        fx = shot_fx(s, chapter)
        if i and s.get('beat') != shots[i - 1].get('beat'):
            ev.append((a - 0.25, 'sfx', 'whoosh', 0.35))
        if s.get('id') == 'hook':
            ev.append((0.0, 'sfx', 'pop', 0.7))   # something to hear on frame 0
            if tl.get('set', 'kitchen') == 'kitchen':   # plates on the birthday table
                for k in range(3):
                    ev.append((a + 0.3 + k * 0.7, 'foley', 'clink', 0.25))
        # the camera: the softbox's pops where the set draws them, else a flash that lands on the blink
        pops = photo_pops(s, fx)
        if pops and not fx & TIMERS:
            for k, p in enumerate(pops):
                tp = a + d * p
                if k == 0 or tp - (a + d * pops[k - 1]) >= 0.6:
                    ev.append((tp - 0.45, 'sfx', 'flash', 0.9))
                else:
                    ev.append((tp, 'sfx', 'flash_pop', 0.9))
                ev.append((tp, 'foley', 'shutter', 0.7))
        elif is_photo(s) and blink and not fx & TIMERS:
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
    return ev + story_events(tl)


WALK = {'walk': 0.42, 'run': 0.28}
TIMERS = {'timer', 'timer-noflash'}   # living.py self-timer; timer-noflash ends on the shutter alone


def story_events(tl):
    """The season's other triggers, from setfx / fx / held props / walking actors (chapter 1 has none of them)."""
    ev = []
    shots = tl['shots']
    chapter = dress(tl)
    snow = tl.get('time') == 'snow'
    prev = chapter            # what the set looked like going into the first shot
    held_prev = set()
    for i, s in enumerate(shots):
        a, d = s['start'], s['end'] - s['start']
        acts = s.get('actors', [])
        blink = blink_of(tl, s)
        fx = shot_fx(s, chapter)
        kind, src = fx_kind(s)
        new = fx - prev if i else set(as_list(s.get('setfx'))) - chapter   # switched on at this cut
        held = {x.get('hold') for x in acts if x.get('hold')}
        # --- school
        if 'bell' in fx:
            ev.append((a, 'sfx', ('bell', d), 0.25))
        if 'chalk-write' in fx:
            ev.append((a, 'foley', ('chalk_write', d), 0.5))
        if kind == 'chalk':   # the chalk snaps and its dust bursts (props.py burst from 20% of the shot)
            t = a + 0.2 * d
            if blink:
                t = min(t, blink['t'] - 0.15)
            ev.append((t - 0.01, 'foley', 'chalk_snap', 0.8))
        if 'door-mark' in fx:
            ev.append((a + 0.05 * d, 'foley', ('pencil', 0.55 * d), 0.35))
        if 'door-open' in fx:
            ev.append((a + 0.02, 'foley', ('door_creak', min(1.4, 0.5 * d)), 0.55))
        # --- sneezes: dust / pepper streams leave the sneezer at 25-35% of the shot
        if kind in ('pepper', 'dust'):
            who = src or ('pip' if kind == 'dust' else 'toby')
            t = a + (0.33 if s.get('fx') == 'dust' else 0.23) * d
            if blink:
                t = min(t, blink['t'] - 0.2)
            if 'pepper' in held:
                for k in range(3):
                    ev.append((t - SNEEZE_LEAD - 0.5 + k * 0.16, 'foley', 'shake', 0.35))
            ev.append((t - SNEEZE_LEAD, 'sfx', ('sneeze', 1.25 if who in ('pip', 'mia', 'leo') else 1.0), 0.8))
        elif 'pepper' in held and 'pepper' not in held_prev:
            for k in range(3):
                ev.append((a + 0.3 + k * 0.16, 'foley', 'shake', 0.35))
        # --- the yard
        if 'pigeons-fly' in fx:
            ev.append((a, 'sfx', ('pigeons', d, 'fly'), 0.7))
        if 'pigeons-land' in fx:
            ev.append((a, 'sfx', ('pigeons', d, 'land'), 0.5))
        if 'swing' in fx:
            ev.append((a, 'foley', ('swing_creaks', d), 0.45))
        if 'wind' in fx:
            ev.append((a, 'amb', ('gusts', d, True), 0.6))
        if 'curtain-wind' in fx:
            ev.append((a, 'amb', ('gusts', d, False), 0.35))
            ev.append((a, 'foley', ('cloth', min(d, 1.2)), 0.25))
        if fx & {'kite', 'kite-free'}:
            ev.append((a, 'foley', ('kite_flutter', d, 'kite-free' in fx), 0.4))
        if 'ball-kick' in fx:   # yard.py: kicked at the cut, it reaches him at 75% and bounces off
            ev.append((a + 0.02, 'sfx', 'kick_ball', 0.8))
            ev.append((a + 0.75 * d, 'sfx', 'bonk', 0.7))
        # --- particles
        if kind == 'popcorn':
            ev.append((a, 'foley', ('popcorn', d), 0.6))
        if kind == 'bubbles':
            last = (blink['t'] - 0.08 - a) if blink else None
            ev.append((a, 'foley', ('bubbles', d, last), 0.55))
        if kind == 'steam':
            ev.append((a, 'foley', ('steam', d), 0.6))
        if kind == 'leaves':
            ev.append((a, 'foley', ('rustle', d), 0.8))
            if 'wind' not in fx:
                ev.append((a, 'amb', ('gusts', d, True), 0.4))
        if kind == 'feathers':   # real feathers: a few wing flaps go with them
            ev.append((a + 0.18 * d, 'sfx', ('pigeons', 0.4 * d, 'fly', 3), 0.5))
        if kind == 'papers':     # sheets of paper: a paper rustle, no birds
            ev.append((a, 'foley', ('paper_rustle', d), 0.6))
        if kind == 'burst':      # a balloon pops at props.py POP_U of the shot
            ev.append((a + 0.2 * d - 0.01, 'sfx', 'balloon_pop', 0.9))
        if kind == 'smoke':   # the magic puff
            ev.append((a + 0.2 * d, 'sfx', 'poof', 0.7))
            ev.append((a + 0.22 * d, 'sfx', 'sparkle', 0.35))
        if kind == 'snow' and blink:
            ev.append((blink['t'] - 0.15, 'sfx', 'tink', 0.25))
        if kind == 'sparkle' and not blink:
            ev.append((a + 0.25 * d, 'sfx', 'sparkle', 0.3))
        # --- the kitchen (kitchen.py animate_kitchen): lever down + pop at 40 %, the kettle's hiss, a dimming click
        if 'toaster-pop' in fx:
            ev.append((a + 0.05, 'foley', 'latch', 0.4))
            ev.append((a + 0.4 * d, 'sfx', 'pop', 0.6))
            ev.append((a + 0.42 * d, 'sfx', 'tink', 0.3))
        if 'steam' in fx and kind != 'steam':
            ev.append((a, 'foley', ('steam', d), 0.5))
        if 'lights-dim' in fx:
            ev.append((a + 0.05, 'foley', 'lamp_click', 0.5))
        # --- school: the camera flash switched off
        if 'flash-off' in new:
            ev.append((a + 0.1, 'foley', 'remote_click', 0.4))
        # --- the living room: TV, video call, self-timer
        if 'tv-on' in new:
            ev.append((a + 0.05, 'sfx', 'tv_on', 0.5))
        if 'tv-call' in fx and (i == 0 or 'tv-call' in new):
            if 'tv-call' in chapter and i == 0:   # already on the call at frame 0: it connects
                ev.append((a + 0.1, 'sfx', 'call_chime', 0.45))
            else:
                ev.append((a, 'sfx', 'call_ring', 0.45))
                ev.append((a + 1.45, 'sfx', 'call_chime', 0.45))
        if 'call-frozen' in fx and 'call-frozen' not in (prev if i else set()):
            ev.append((a + 0.05, 'sfx', 'glitch', 0.6))
        if i and 'call-frozen' in prev and 'call-frozen' not in fx:
            ev.append((a + 0.02, 'sfx', 'reconnect', 0.35))
        if fx & TIMERS:
            ev.append((a, 'sfx', ('timer', d), 0.5))
            if 'timer' in fx:   # the white pop at the end of the shot (timer-noflash: shutter only)
                ev.append((a + 0.97 * d, 'sfx', 'flash_pop', 0.9))
            ev.append((a + 0.97 * d, 'foley', 'shutter', 0.7))
        # --- lamps: a click where one turns on (or a lamp-off is asked for) at a cut; ticks while it flickers
        lamp = {'lamp-on', 'lamp-flicker'}
        if (new & lamp and not (prev & lamp)) or 'lamp-off' in new:
            ev.append((a + 0.1, 'foley', 'lamp_click', 0.5))
        if 'lamp-flicker' in fx:
            t = np.arange(0, d, 1 / 200)
            on = np.sin(t * 23) * np.sin(t * 7.3) > -0.2      # bedroom.py's flicker
            for x in t[1:][np.diff(on.astype(int)) != 0]:
                ev.append((a + float(x), 'foley', 'flicker_tick', 0.15))
        if 'moth' in fx:
            ev.append((a, 'foley', ('moth', d), 0.45))
        # --- hand props
        if 'remote' in held and 'remote' not in held_prev:
            ev.append((a + 0.35 * d, 'foley', 'remote_click', 0.4))
        if 'eyedrops' in held and 'eyedrops' not in held_prev:
            ev.append((a + 0.55 * d, 'foley', 'drip', 0.4))
        if any(x.get('hold') == 'whistle' and x.get('do') in ('shout', 'talk', 'point', 'wave', 'blow') for x in acts):
            ev.append((a + 0.15, 'sfx', 'whistle', 0.4))
        if any(x.get('hold') == 'big-camera' and x.get('do') == 'photo' for x in acts) and not blink and not photo_pops(s, fx):
            ev.append((a + 0.5 * d, 'foley', 'shutter', 0.35))   # test shots
        if any(x.get('do') == 'sit-struggle' for x in acts) and not any(x.get('do') == 'sit-struggle' for x in shots[i - 1].get('actors', []) if i):
            ev.append((a + 0.2, 'foley', ('creak', 0.5, 40, 90, 450, 0.008), 0.4))   # the tiny desk chair complains
        # --- feet: whoever walks in (actor "from": walks the first 70% of the shot) or walks/runs all shot
        for x in acts:
            gait = 'walk' if x.get('from') else (x.get('do') if x.get('do') in WALK else None)
            if not gait:
                continue
            end = a + (0.7 * d if x.get('from') else d)
            t = a + 0.1
            while t < end - 0.05:
                if snow or 'snow-ground' in fx:
                    ev.append((t, 'foley', 'snow_step', 0.55))
                else:
                    ev.append((t, 'foley', 'step', 0.3 if tl.get('set') == 'yard' else 0.4))
                t += WALK[x.get('do') if x.get('do') == 'run' else 'walk']
        # --- anything the brief asks for by name
        for e in ([s['sfx']] if isinstance(s.get('sfx'), (str, dict)) else (s.get('sfx') or [])):
            k = e if isinstance(e, str) else e.get('kind')
            if k not in SHOT_SFX:
                continue
            meth, layer, g = SHOT_SFX[k]
            at = 0.0 if isinstance(e, str) else float(e.get('at', 0.0))
            g = g if isinstance(e, str) else float(e.get('gain', g))
            ev.append((a + at, layer, meth, g))
        prev = fx
        held_prev = held
    return ev


def ambience(tl, kit, dur):
    """The bed for the chapter's set and time of day. Chapter 1's kitchen bed is kept exactly as it was."""
    where, when = tl.get('set', 'kitchen'), tl.get('time', '')
    night = when == 'night'
    if where == 'kitchen':
        if not night:
            return kit.room(dur) * 0.6 + kit.fridge(dur) + kit.birds(dur) * 0.5
        return kit.room(dur) * 0.6 + kit.fridge(dur) + kit.crickets(dur, 2) * 0.09
    if where == 'living':
        out = kit.room(dur) * 0.85 + kit.clock(dur, 1.0, (1900, 1600)) * 0.11
        if not night:
            out += band(kit.birds(dur, (2.0, 5.0)), hi=3500) * 0.35   # through the closed window
        else:
            out += kit.crickets(dur, 2) * 0.04
        return out
    if where == 'bedroom':
        out = kit.room(dur) * 0.5 + kit.clock(dur, 1.0, (3000, 2700)) * 0.08
        if night:
            out += kit.crickets(dur, 3) * 0.08 + kit.wind(dur, 150, 700, 0.1) * 0.2
        elif when == 'morning':
            out += kit.birds(dur, (0.5, 1.6)) * 0.55       # dawn chorus
        else:
            out += kit.birds(dur) * 0.42
        return out
    if where == 'school':
        return kit.room(dur) * 0.7 + kit.wind(dur, 200, 1400, 0.08) * 0.06 + kit.murmur(dur) * 0.2 + kit.whistles(dur) * 0.03
    if where == 'yard':
        if when == 'snow':   # muffled: the snow eats the world, a soft wind only
            return kit.room(dur) * 0.2 + kit.wind(dur, 150, 900, 0.1) * 0.2
        out = kit.room(dur) * 0.3 + kit.wind(dur, 60, 450, 0.12) * 0.4 + kit.traffic(dur) * 0.35 + kit.leaves(dur)
        if when == 'dusk':
            out += kit.birds(dur, (4.0, 9.0)) * 0.35 + kit.crickets(dur, 3) * 0.07
        elif when == 'morning':
            out += kit.birds(dur, (0.5, 1.8)) * 0.5
        else:
            out += kit.birds(dur, (0.8, 2.5)) * 0.45
        return out
    return kit.room(dur) * 0.6


CEIL = 10 ** (-2 / 20)


def make(tl):
    seed = int(hashlib.sha1(tl.get('name', 'blink').encode()).hexdigest()[:8], 16)
    kit = Foley(seed)
    dur = tl['duration']
    n = int(dur * SR)
    amb, foley, sfx = np.zeros(n), np.zeros(n), np.zeros(n)
    k = int(0.1 * SR)
    sm = lambda g: np.convolve(g, np.ones(k) / k, 'same')  # noqa: E731
    # ambience bed: the set's own (kitchen: room + fridge + birds), a dry tone under the counter insert
    bed = ambience(tl, kit, dur)
    chapter = dress(tl)
    tv = np.zeros(n)
    for s in tl['shots']:
        if shot_fx(s, chapter) & {'tv-on', 'tv-call'}:
            tv[int(s['start'] * SR):int(s['end'] * SR)] = 1.0
    if tv.any():   # the TV hums only while it is on
        bed = bed + kit.tv_hum(dur) * smooth(smooth(tv, 0.1), 0.1)
    gate = np.ones(n)
    for s in tl['shots']:
        if (s.get('cam') or {}).get('on') == 'counter':
            gate[int(s['start'] * SR):int(s['end'] * SR)] = 0.25
    dip = np.ones(n)
    for ln in tl.get('lines', []):
        dip[int(max(0, ln['start'] - 0.1) * SR):int(min(dur, ln['end'] + 0.15) * SR)] = 0.63   # -4 dB under lines
    amb += bed * sm(gate) * sm(dip)
    fade = np.minimum(1, t_axis(dur) / 0.05)          # opens loud at frame 0, no fade-in
    for at, layer, what, gain in events(tl):
        sig = getattr(kit, what[0])(*what[1:]) if isinstance(what, tuple) else getattr(kit, what)()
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
    ap.add_argument('--events', action='store_true', help='print the sound events')
    a = ap.parse_args()
    tl = json.load(open(a.timeline))
    if a.events:
        for at, layer, what, gain in sorted(events(tl), key=lambda e: e[0]):
            name = what if isinstance(what, str) else what[0]
            print(f'  {at:7.2f}  {layer:5s}  {name:14s} {gain:.2f}')
    mix, stems = make(tl)
    blocky.write(a.out, mix)
    if a.stems:
        os.makedirs(a.stems, exist_ok=True)
        for name, x in stems.items():
            blocky.write(os.path.join(a.stems, f'{name}.wav'), x)
    print(f'[blink-audio] {a.out} (ambience + foley + hard SFX, no music, no voice)')
