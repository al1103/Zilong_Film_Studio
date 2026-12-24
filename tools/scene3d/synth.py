"""Synthesised ambience, foley and hard effects (no voice, no music) plus the SRT. The film's sound.py
places the cues: mix(a, story) with a = Audio. All times are story times; story.TRIM is cut from the front."""
import math
import os
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base as B  # noqa: E402

SR = 48000


class Audio:
    SR = SR

    def __init__(self, dur, seed=3):
        self.N = int(dur * SR)
        self.rng = np.random.default_rng(seed)
        self.buf = np.zeros((self.N, 2), np.float64)

    def noise(self, n, lo, hi):
        spec = np.fft.rfft(self.rng.standard_normal(n))
        f = np.fft.rfftfreq(n, 1 / SR)
        spec *= 1 / (1 + (lo / np.maximum(f, 1)) ** 6) / (1 + (f / hi) ** 6)
        x = np.fft.irfft(spec, n)
        return x / (np.abs(x).max() + 1e-9)

    def env(self, n, attack, decay):
        t = np.arange(n) / SR
        return np.minimum(1, t / max(attack, 1e-4)) * np.exp(-t / decay)

    def put(self, x, at, gain, pan=0.0):
        i = int(at * SR)
        if i >= self.N:
            return
        x = x[: self.N - i] * gain
        self.buf[i:i + len(x), 0] += x * (1 - max(0, pan))
        self.buf[i:i + len(x), 1] += x * (1 + min(0, pan))

    def chirp(self, at, f0, pan):
        for k in range(int(self.rng.integers(2, 5))):
            n = int(0.09 * SR)
            t = np.arange(n) / SR
            f = f0 + 900 * np.sin(np.pi * t / 0.09) + self.rng.uniform(-200, 200)
            self.put(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / 0.09) ** 2, at + k * 0.14, 0.028, pan)

    def step(self, at, gain, pan=0.0):
        n = int(0.16 * SR)
        x = self.noise(n, 120, 1400) * self.env(n, 0.003, 0.028) + 0.5 * self.noise(n, 1500, 5000) * self.env(n, 0.001, 0.012)
        self.put(x, at, gain, pan)

    def thud(self, at, gain, pan=0.0):
        n = int(0.4 * SR)
        t = np.arange(n) / SR
        x = np.sin(2 * np.pi * (95 - 60 * t) * t) * self.env(n, 0.002, 0.08) + 0.4 * self.noise(n, 100, 900) * self.env(n, 0.002, 0.05)
        self.put(x, at, gain, pan)

    def whoosh(self, at, dur, gain, pan=0.0):
        n = int(dur * SR)
        self.put(self.noise(n, 400, 2600) * np.sin(np.pi * np.arange(n) / n) ** 2, at, gain, pan)

    def write(self, path):
        buf = self.buf * (0.89 / max(np.abs(self.buf).max(), 1e-9))
        with wave.open(path, 'wb') as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((buf * 32767).astype(np.int16).tobytes())


def stamp(x):
    ms = int(round(x * 1000))
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'


def srt(captions, trim=0.0):
    cues = [(max(0.0, a - trim), b - trim, t) for a, b, t in captions if b > trim]
    return ''.join(f'{i}\n{stamp(a)} --> {stamp(b)}\n{t}\n\n' for i, (a, b, t) in enumerate(cues, 1))


def make(film, wav_path, srt_path):
    story = B.module(film, 'story')
    a = Audio(story.DUR)
    B.module(film, 'sound').mix(a, story)
    a.write(wav_path)
    with open(srt_path, 'w', encoding='utf-8') as f:
        f.write(srt(story.CAPTIONS, getattr(story, 'TRIM', 0.0)))
