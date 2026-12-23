#!/usr/bin/env python3
"""Ambience, foley and hard SFX for a collage film, synthesised here: no music, no downloaded files
(delivery rule, docs/rules/giao-file.md). Usage: audio.py WORK/timeline.json OUT.wav"""
import json
import sys
import wave

import numpy as np

SR = 48000
rng = np.random.default_rng(7)


def band(x, lo, hi):
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    spec *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4)
    return np.fft.irfft(spec, len(x))


def times(d):
    return np.arange(int(d * SR)) / SR


def rip(d=0.3):
    x = times(d)
    grain = np.zeros(len(x))
    for i in rng.integers(0, len(x) - 300, 420):
        grain[i:i + rng.integers(40, 260)] += rng.random()
    return band(rng.standard_normal(len(x)) * (grain + 0.15), 900, 9000) * np.minimum(1, x / 0.004) * np.exp(-x * 7)


def slap():
    x = times(0.2)
    return band(rng.standard_normal(len(x)), 300, 4500) * np.exp(-x * 38) + 0.7 * np.sin(2 * np.pi * 110 * x) * np.exp(-x * 30)


def boom():
    x = times(1.0)
    return np.sin(2 * np.pi * (62 * x - 14 * x * x)) * np.exp(-x * 4) + 0.2 * band(rng.standard_normal(len(x)), 40, 200) * np.exp(-x * 9)


def whoosh():
    x = times(0.6)
    return band(rng.standard_normal(len(x)), 200, 2600) * np.sin(np.pi * x / 0.6) ** 3


def flick():
    x = times(0.14)
    return band(rng.standard_normal(len(x)), 1800, 8000) * np.exp(-x * 30)


MAKE = {'rip': (rip, 0.55, 0.0), 'slap': (slap, 0.4, 0.0), 'boom': (boom, 0.8, 0.0), 'whoosh': (whoosh, 0.35, 0.3), 'flick': (flick, 0.3, 0.0)}


def mix(timeline):
    n = int(timeline['end'] * SR)
    out = band(rng.standard_normal(n), 60, 500)                  # room tone, so there is never dead air
    out *= 0.018 / max(1e-9, np.sqrt((out ** 2).mean()))
    for kind, at in timeline['sounds']:
        make, level, lead = MAKE[kind]
        a = make()
        a *= level / max(1e-9, np.abs(a).max())
        i = max(0, int((at - lead) * SR))
        out[i:i + len(a)] += a[:max(0, n - i)]
    return np.clip(out, -1, 1)


if __name__ == '__main__':
    data = mix(json.load(open(sys.argv[1])))
    with wave.open(sys.argv[2], 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((data * 32767).astype(np.int16).tobytes())
