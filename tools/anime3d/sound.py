"""Tiếng tổng hợp bằng mã: đòn, đá vỡ, vút, bước chân, nền đêm; và nhạc cụ (trống, dây, ngân) chỉ dùng khi được bảo thêm nhạc."""

import wave

import numpy as np

SR = 48000


def secs(d):
    return np.arange(int(d * SR)) / SR


def env(t, a, d):
    return np.minimum(1, t / a) * np.exp(-t / d)


class Mixer:
    """Bàn trộn hai kênh. at: giây trong phim; g: độ to; pan: -1 trái..1 phải."""

    def __init__(self, seconds, seed=3):
        self.n = int(round(seconds * SR))
        self.rng = np.random.default_rng(seed)
        self.dry = np.zeros((self.n, 2))
        self.wet = np.zeros((self.n, 2))

    def put(self, x, at, g, pan=0.0, rev=0.15):
        i = int(at * SR)
        if i < 0:
            x = x[-i:]
            i = 0
        x = x[: max(0, self.n - i)] * g
        l, r = np.sqrt((1 - pan) / 2) * 1.414, np.sqrt((1 + pan) / 2) * 1.414
        self.dry[i : i + len(x), 0] += x * l
        self.dry[i : i + len(x), 1] += x * r
        self.wet[i : i + len(x), 0] += x * l * rev
        self.wet[i : i + len(x), 1] += x * r * rev

    def noise(self, n, lo, hi):
        s = np.fft.rfft(self.rng.standard_normal(n))
        f = np.fft.rfftfreq(n, 1 / SR)
        s *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4)
        x = np.fft.irfft(s, n)
        return x / (np.abs(x).max() + 1e-9)

    def drum(self, at, g, f0=78, d=0.28, pan=0):
        t = secs(d * 4)
        self.put(
            (
                np.sin(2 * np.pi * (f0 * t + f0 * 0.045 * (1 - np.exp(-t / 0.03)) * 1.0)) * env(t, 0.001, d)
                + 0.35 * self.noise(len(t), 200, 2600) * env(t, 0.001, 0.022)
            ),
            at,
            g,
            pan,
            0.25,
        )

    def boom(self, at, g, f0=48, d=0.5):
        t = secs(d * 3)
        self.put(
            np.tanh(2.2 * np.sin(2 * np.pi * (f0 * t + f0 * 0.12 * (1 - np.exp(-t / 0.06)))) * env(t, 0.001, d)), at, g, 0, 0.2
        )

    def crack(self, at, g, d=0.08, lo=700, hi=9000, pan=0):
        t = secs(d * 5)
        self.put(self.noise(len(t), lo, hi) * env(t, 0.0007, d), at, g, pan, 0.25)

    def rumble(self, at, g, d, lo=35, hi=260):
        t = secs(d * 3)
        self.put(self.noise(len(t), lo, hi) * env(t, 0.02, d), at, g, 0, 0.1)

    def whoosh(self, at, d, g, lo=300, hi=2600, pan=0, peak=0.6):
        n = int(d * SR)
        u = np.arange(n) / n
        e = np.where(u < peak, (u / peak) ** 2.2, ((1 - u) / (1 - peak)) ** 1.5)
        a = self.noise(n, lo, hi * 0.55)
        b = self.noise(n, lo * 2, hi * 1.8)
        self.put((a * (1 - e) + b * e) * e, at - d * peak, g, pan, 0.1)

    def rock(self, at, g, pan=0):
        d = self.rng.uniform(0.03, 0.09)
        t = secs(d * 5)
        f = self.rng.uniform(130, 420)
        self.put(
            self.noise(len(t), f, f * 7) * env(t, 0.0008, d * 0.5) + 0.5 * np.sin(2 * np.pi * f * t) * env(t, 0.001, d * 0.5),
            at,
            g,
            pan,
            0.2,
        )

    def pluck(self, at, f, g, d=1.3, pan=0):  # zither-like string
        n = int(d * SR)
        p = int(SR / f)
        buf = self.rng.uniform(-1, 1, p)
        buf = (buf + np.roll(buf, 1)) / 2
        o = np.empty(n)
        k = 0.4985 if f < 500 else 0.4995
        for s in range(0, n, p):
            m = min(p, n - s)
            o[s : s + m] = buf[:m]
            buf = k * (buf + np.roll(buf, 1))
        self.put(o * np.minimum(1, np.arange(n) / 60), at, g, pan, 0.45)

    def tone(self, at, fs, g, d, a=0.4, pan=0):
        t = secs(d)
        x = sum(np.sin(2 * np.pi * f * t * (1 + q * 0.0012) + q) * 0.5 for f in fs for q in (-1, 0, 1)) / len(fs)
        self.put(x * np.minimum(1, t / a) * np.minimum(1, (d - t) / 0.25), at, g, pan, 0.4)

    def ring(self, at, g):
        """Kim loại ngân khi hai vũ khí chạm nhau."""
        t = secs(1.2)
        x = (
            sum(np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, d in ((1318, 0.30), (1980, 0.22), (2794, 0.16), (4120, 0.08)))
            / 4
        )
        self.put(x, at, g, 0.1, 0.5)

    def knock(self, at, g):
        """Gỗ gõ gỗ."""
        t = secs(0.2)
        x = np.sin(2 * np.pi * 420 * t) * env(t, 0.0008, 0.03) + 0.6 * np.sin(2 * np.pi * 910 * t) * env(t, 0.0008, 0.016)
        self.put(x, at, g, 0, 0.25)

    def night(self):
        """Nền đêm: gió nhẹ và dế."""
        t = secs(self.n / SR)[: self.n]
        self.put(self.noise(self.n, 150, 700) * (0.6 + 0.4 * np.sin(t * 1.7)), 0, 0.035)
        chirp = np.sin(2 * np.pi * 4300 * t) * (np.sin(2 * np.pi * 28 * t) > 0.2) * (np.sin(2 * np.pi * 1.4 * t) > 0.1)
        self.put(chirp, 0, 0.008, 0.5)

    def save(self, path, gain=0.43):
        """Thêm vang của sân, nén nhẹ, hạ đỉnh về 0,86 rồi ghi wav 16 bit."""
        n = int(1.1 * SR)
        tail = lambda: self.noise(n, 200, 5000) * np.exp(-np.arange(n) / SR / 0.28)
        size = 1 << int(np.ceil(np.log2(self.n + n)))
        out = self.dry.copy()
        for c, h in enumerate((tail(), tail())):
            out[:, c] += np.fft.irfft(np.fft.rfft(self.wet[:, c], size) * np.fft.rfft(h, size), size)[: self.n] * 0.045
        out = np.tanh(out * gain)
        fade = int(0.05 * SR)
        out[-fade:] *= np.linspace(1, 0, fade)[:, None]
        out *= 0.86 / max(1e-9, np.abs(out).max())
        with wave.open(path, 'wb') as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((out * 32767).astype(np.int16).tobytes())
