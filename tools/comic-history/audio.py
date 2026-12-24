#!/usr/bin/env python3
"""audio.py — the sound of a comic-history film (STYLE.md §7), made from the
events in timeline.json that render.py wrote:
- a score chosen by comic.music: "march" (the default), a light comic march
  under the comic beats, or "mystery", a low minor drone with a slow heartbeat,
  sonar pings and a distant wash, for curiosities and quiet places, or "pulse",
  a bright electronic loop (kick, hats, bass arpeggio) for the kinetic look; low strings
  and slow timpani under dark panels either way (no comic sounds there);
- one instrument per side, played when that side's paper lands
  (comic.sides.X.instrument: tuba, reed, horn, drum, pipe, bell);
- paper foley: slaps, rubbing flat, stamps, a brass pin click, scissors on every
  snip, tears, page slides on every transition, rain;
- a Short opens on a hit: a stamp, a low boom and a paper slap on frame 0, with
  the march already playing (no fade-in);
- a thin tremolo near-silence before the biggest slap (an event with "big": true);
- a music-box line and a held chord over the pull back to the page.
The narration (narrate-brief's narration.wav) sits about 10 dB over the bed,
which ducks while it speaks. Loudness is set afterwards with ffmpeg loudnorm.
With --no-voice the narration is left out but the bed still ducks where it
would speak, so a voice recorded later to the .srt sits on top.
With --no-music (the delivered cut, owner 18/12: delivery.music in
opuscraft.config.json) the score and the sides' instrument stings are left out
too: the bed is only ambience (a quiet paper-room tone), foley and hard SFX.
--music-stem=PATH also writes the score alone (ducked the same way) to PATH.

Usage: python3 tools/comic-history/audio.py [--no-voice] [--no-music] [--music-stem=PATH] TIMELINE.json NARRATION.wav OUT.wav
Needs numpy.

Speed (measured 24/12 on a 50 s film, 4 cores): envelopes stop once they are silent, running averages are
sums instead of long convolutions, and the noise bands are filtered at an FFT-friendly length.
"""
import json
import sys
import wave

import numpy as np

SR = 48000
# comic.music: the score's name -> (music-box line, held chord) for the pull back
SCORES = {
    'march': ((523.3, 659.3, 784.0, 659.3, 587.3, 523.3, 392.0, 523.3), (130.8, 196.0, 261.6, 329.6)),
    'mystery': ((587.3, 698.5, 880.0, 698.5, 659.3, 587.3, 440.0, 587.3), (73.4, 146.8, 220.0, 349.2)),
    'pulse': ((880.0, 1046.5, 1318.5, 1046.5, 987.8, 880.0, 659.3, 880.0), (110.0, 220.0, 261.6, 329.6)),
}


def fast_length(n):
    """The next length with no prime factor above 5: an FFT of an awkward length is several times slower."""
    while True:
        m = n
        for p in (2, 3, 5):
            while m % p == 0:
                m //= p
        if m == 1:
            return n
        n += 1


def boxsum(x, width):
    """np.convolve(x, np.ones(width), 'same') for len(x) >= width, without the len(x) * width work."""
    n = len(x)
    total = np.concatenate(([0.0], np.cumsum(x, dtype=np.float64)))
    end = np.arange(n) + (width - 1) // 2 + 1
    return total[np.minimum(end, n)] - total[np.clip(end - width, 0, n)]


def main(timeline_path, voice_path, out_path, with_voice=True, with_music=True, music_stem=None):
    TL = json.load(open(timeline_path))
    B, END = TL['beats'], TL['end']
    events = TL['events']
    dark = set(TL.get('dark', []))
    sides = TL.get('sides', {})
    N = int(SR * END)
    t = np.arange(N) / SR
    rng = np.random.default_rng(4)

    def env(start, attack, decay):
        e = np.zeros(N)
        i0 = max(0, min(N, int(start * SR)))
        i1 = min(N, i0 + int((attack + 40 * decay) * SR))     # past 40 decays it is below 1e-17
        u = t[i0:i1] - start
        e[i0:i1] = np.minimum(1, u / attack) * np.exp(-u / decay)
        return e

    def window(a, b, fade=0.05):
        return np.clip(np.minimum((t - a) / fade, (b - t) / fade), 0, 1)

    noise = {}
    M = fast_length(N)
    waves = {}

    def hum(f0):                                 # the fixed low sines under every slap and stamp
        if f0 not in waves:
            waves[f0] = np.sin(2 * np.pi * f0 * t)
        return waves[f0]

    def bandnoise(lo, hi):
        if (lo, hi) not in noise:
            n = rng.standard_normal(N)
            f = np.fft.rfft(n, M)
            fr = np.fft.rfftfreq(M, 1 / SR)
            f[(fr < lo) | (fr > hi)] = 0
            n = np.fft.irfft(f, M)[:N]
            noise[(lo, hi)] = n / (np.abs(n).max() + 1e-9)
        return noise[(lo, hi)]

    def tone(f0, start, dur, harm=(1, 0.5, 0.3), attack=0.01, release=0.08, vib=0.0):
        out = np.zeros(N)
        i0, i1 = int(start * SR), min(N, int((start + dur + release) * SR))
        if i0 >= N or i1 <= i0:
            return out
        u = t[i0:i1] - start
        ph = 2 * np.pi * np.cumsum(f0 * (1 + vib * np.sin(2 * np.pi * 5.5 * u))) / SR
        sig = sum(a * np.sin((k + 1) * ph) for k, a in enumerate(harm))
        e = np.minimum(1, u / attack) * np.where(u < dur, 1.0, np.exp(-(u - dur) / (release / 3)))
        out[i0:i1] = sig * e
        return out

    seg = TL.get('segments', B)
    def beat_span(i):
        return seg[i], (seg[i + 1] if i + 1 < len(seg) else END)

    music = np.zeros(N)
    fx = np.zeros(N)
    stings = np.zeros(N)                          # the sides' instruments: music, so not in a no-music cut
    comic_mask = np.ones(N)
    for i in dark:
        a, b = beat_span(i)
        comic_mask *= 1 - window(a - 0.2, b + 0.2, 0.4)
    pull = TL.get('pull')
    last_comic = pull[0] if pull else END

    opening = TL.get('opening') or {}
    punch = opening.get('enter') == 'punch'
    style = TL.get('music', 'march')
    if style not in SCORES:
        print(f'[audio] unknown comic.music "{style}"; using march', file=sys.stderr)
        style = 'march'
    x0 = 0.0 if punch else 0.4                    # a Short's score is already playing on frame 0
    if style == 'march':
        # the comic march: bass on every beat, glockenspiel ticks on the off beats
        beat = 60 / 112
        notes = [98.0, 146.8, 110.0, 146.8, 98.0, 146.8, 123.5, 146.8]
        x, k = x0, 0
        score = np.zeros(N)
        while x < last_comic - 0.3:
            score += 0.22 * tone(notes[k % 8], x, beat * 0.45, (1, 0.6, 0.35, 0.2), 0.01, 0.12)
            if k % 2:
                score += 0.05 * tone(784.0 if (k // 2) % 2 else 659.3, x, 0.05, (1, 0.2), 0.002, 0.4)
            x += beat
            k += 1
    elif style == 'pulse':
        # pulse: a bright electronic loop for kinetic type: four-on-the-floor kick,
        # off-beat hats, an A minor bass arpeggio and a chord stab every two bars
        beat = 60 / 118
        bass = [110.0, 110.0, 130.8, 110.0, 164.8, 110.0, 196.0, 164.8]
        x, k = x0, 0
        score = np.zeros(N)
        while x < last_comic - 0.3:
            ph = 2 * np.pi * np.cumsum(50 + 110 * np.exp(-np.maximum(0, t - x) / 0.035)) / SR
            score += 0.30 * np.sin(ph) * env(x, 0.002, 0.16)
            score += 0.035 * bandnoise(6000, 12000) * env(x + beat / 2, 0.001, 0.03)
            for h in (0, 1):                       # two bass plucks a beat, a little square
                f = bass[(2 * k + h) % 8]
                score += 0.06 * tone(f, x + h * beat / 2, beat * 0.3, (1, 0.0, 0.33, 0.0, 0.2), 0.004, 0.06)
            if k % 8 == 0:
                for f in (440.0, 523.3, 659.3):
                    score += 0.025 * tone(f, x, beat * 0.5, (1, 0.5, 0.3), 0.005, 0.3)
            x += beat
            k += 1
    else:
        # mystery: a D minor drone that swells and breathes, a soft heartbeat,
        # a sonar ping with its echo, high bell notes now and then, a far wash
        beat = 60 / 64
        swell = 0.7 + 0.3 * np.sin(2 * np.pi * t / 8.0 - np.pi / 2)
        score = np.zeros(N)
        for f0, a in ((73.4, 1.0), (110.0, 0.55), (146.8, 0.45), (174.6, 0.3), (220.0, 0.18)):
            for detune in (-0.0025, 0.0025):     # two voices a hair apart: a slow chorus
                ph = 2 * np.pi * np.cumsum(f0 * (1 + detune + 0.002 * np.sin(2 * np.pi * 0.3 * t))) / SR
                score += 0.05 * a * (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph))
        score *= swell
        x, k = x0, 0
        bells = (587.3, 698.5, 880.0, 1046.5, 784.0)
        while x < last_comic - 0.3:
            if k % 2 == 0:                        # heartbeat: two soft low thumps
                for d, g in ((0.0, 1.0), (0.24, 0.6)):
                    w = x + d
                    ph = 2 * np.pi * np.cumsum(48 + 30 * np.exp(-np.maximum(0, t - w) / 0.05)) / SR
                    score += 0.22 * g * np.sin(ph) * env(w, 0.004, 0.22)
            if k % 4 == 1:                        # sonar ping and its echo
                for d, g in ((0.0, 1.0), (0.62, 0.35), (1.24, 0.12)):
                    score += 0.045 * g * tone(1174.7, x + d, 0.02, (1, 0.1), 0.002, 1.6)
            if k % 6 == 3:                        # a far bell from the minor pentatonic
                score += 0.03 * tone(bells[(k // 6) % len(bells)], x, 0.05, (1, 0.3, 0.1), 0.004, 2.2)
            x += beat
            k += 1
        score += 0.05 * bandnoise(150, 900) * (0.5 + 0.5 * np.sin(2 * np.pi * t / 6.5)) ** 2
    music += score * window(-1.0 if punch else 0, last_comic, 0.4) * comic_mask

    # serious register under dark panels
    if dark:
        strings = np.zeros(N)
        for f0, a in ((55.0, 1.0), (82.4, 0.7), (110.0, 0.5), (130.8, 0.3)):
            ph = 2 * np.pi * np.cumsum(f0 * (1 + 0.004 * np.sin(2 * np.pi * 5.2 * t))) / SR
            for h in range(1, 6):
                strings += a / h * np.sin(h * ph)
        for i in sorted(dark):
            a, b = beat_span(i)
            music += 0.09 * strings * window(a - 0.2, b + 0.6, 0.6)
            for when in np.arange(a + 0.3, b, 2.2):
                ph = 2 * np.pi * np.cumsum(62 + 22 * np.exp(-np.maximum(0, t - when) / 0.08)) / SR
                music += 0.4 * np.sin(ph) * env(when, 0.004, 1.0)

    # payoff: music box and a held chord over the pull back
    if pull:
        box, chord = SCORES[style]
        for i, f in enumerate(box):
            music += 0.05 * tone(f, B[-1] + 0.5 + i * 0.42, 0.06, (1, 0.25), 0.002, 0.6)
        for f in chord:
            music += 0.06 * tone(f, pull[0], END - pull[0] - 0.6, (1, 0.4, 0.2), 0.6, 0.6)

    # tremolo near-silence before the biggest slap
    for e in events:
        if e.get('big'):
            at = e['t']
            music *= 1 - 0.85 * window(at - 1.3, at + 0.05, 0.25)
            fx += 0.035 * np.sin(2 * np.pi * 440 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 11 * t)) * window(at - 1.2, at - 0.02, 0.2)

    # instruments, one per side
    def instrument(name, at, big=False):
        if name == 'tuba':
            return sum(tone(73.4 if i % 2 == 0 else 110.0, at + i * 0.2, 0.14, (1, 0.8, 0.5, 0.3, 0.2), 0.015, 0.08) for i in range(4 if big else 2))
        if name == 'reed':
            return sum(tone(f, at, 0.35, (1, 0.7, 0.5, 0.4, 0.3), 0.03, 0.15, 0.006) for f in (196.0, 246.9, 293.7))
        if name == 'horn':
            return sum(tone(f, at, 0.9 if big else 0.6, (1, 0.5, 0.25), 0.06, 0.25, 0.004) for f in (174.6, 261.6))
        if name == 'drum':
            return sum(np.sin(2 * np.pi * np.cumsum(90 + 60 * np.exp(-np.maximum(0, t - (at + i * 0.18)) / 0.04)) / SR) * env(at + i * 0.18, 0.002, 0.25)
                       for i in range(3 if big else 2))
        if name == 'pipe':
            return sum(tone(f, at + i * 0.12, 0.1, (1, 0.15), 0.01, 0.1, 0.01) for i, f in enumerate((880.0, 987.8, 1174.7)))
        if name == 'bell':
            return tone(523.3, at, 0.05, (1, 0.0, 0.4, 0.0, 0.2), 0.002, 1.2)
        return np.zeros(N)

    gains = {'tuba': 0.11, 'reed': 0.07, 'horn': 0.10, 'drum': 0.25, 'pipe': 0.05, 'bell': 0.08}

    def slap(at, g=1.0):
        return g * (0.5 * bandnoise(2500, 7000) * env(at, 0.001, 0.012) + 0.6 * bandnoise(300, 1500) * env(at, 0.002, 0.05)
                    + 0.5 * hum(95) * env(at, 0.002, 0.08))

    def stamp(at, g=1.0):
        return g * (0.9 * hum(70) * env(at, 0.001, 0.12) + 0.5 * bandnoise(150, 900) * env(at, 0.001, 0.05)
                    + 0.2 * bandnoise(2000, 6000) * env(at, 0.001, 0.01))

    def slide(a, b, g=0.12):
        return g * bandnoise(700, 3500) * window(a, b, 0.12) * (0.6 + 0.4 * np.sin(np.pi * np.clip((t - a) / max(0.05, b - a), 0, 1)))

    def tear(at, dur, g=0.25):
        crackle = (rng.random(N) < 0.02) * rng.standard_normal(N)
        return g * (bandnoise(1500, 8000) * 0.6 + crackle) * window(at, at + dur, 0.03)

    def quiet(e):
        return 0.35 if e.get('beat') in dark else 1.0

    for e in events:
        at, kind, q = e['t'], e['do'], quiet(e)
        side = e.get('side')
        inst = sides.get(side, {}).get('instrument') if side else None
        if kind in ('tag', 'slip', 'number', 'title'):
            fx += slap(at, {'tag': 0.6, 'slip': 0.35, 'number': 0.55, 'title': 0.6}[kind] * q)
            fx += 0.06 * q * bandnoise(800, 4000) * window(at + 0.06, at + 0.25, 0.05)
        elif kind in ('patch', 'band', 'arrow'):
            if kind == 'arrow' and e.get('advance'):
                fx += slide(at, e.get('t_end', at + 1.0), 0.08 * q)
            else:
                fx += slap(at, (1.25 if e.get('big') else 0.75) * q)
                fx += 0.06 * q * bandnoise(800, 4000) * window(at + 0.06, at + 0.25, 0.05)
            if e.get('big'):
                fx += stamp(at, 0.6)
            if inst and q == 1.0:
                stings += gains.get(inst, 0.08) * instrument(inst, at - 0.03, bool(e.get('big')))
        elif kind == 'blot':
            fx += 0.5 * q * bandnoise(120, 700) * env(at, 0.003, 0.09)
        elif kind == 'stamp':
            fx += stamp(at, q)
        elif kind == 'prop':                     # a close-up object lands: a soft slap and a paper slide
            fx += slap(at, 0.6 * q) + slide(at - 0.25, at, 0.06 * q)
            if e.get('object') in ('coin', 'key'):
                fx += 0.18 * q * tone(2093.0, at + 0.02, 0.03, (1, 0.4, 0.2), 0.001, 0.6)
            elif e.get('object') == 'cannonball':
                fx += stamp(at, 0.9 * q)
        elif kind == 'counter':                  # the number ticks up, then lands
            dur = float(e.get('count', 1.6))
            for k in range(12):
                x = at + 0.3 + dur * (1 - (1 - k / 12) ** 2)
                fx += 0.16 * q * bandnoise(2500, 7000) * env(x, 0.0005, 0.01)
            fx += slap(at + 0.3 + dur, 0.55 * q)
        elif kind == 'tick':                     # a pen crossing off days: one dry click per X
            for x in e.get('times', []):
                fx += 0.22 * q * bandnoise(2500, 7000) * env(x, 0.0005, 0.012) + 0.12 * q * bandnoise(1200, 3000) * env(x + 0.03, 0.0005, 0.01)
        elif kind == 'bubble':                   # a card bubble pops up: a soft pop and a short bright blip
            fx += slap(at, 0.3 * q) + 0.14 * q * tone(1046.5, at + 0.01, 0.05, (1, 0.35), 0.002, 0.12)
            if inst and q == 1.0:
                stings += 0.6 * gains.get(inst, 0.08) * instrument(inst, at + 0.04)
        elif kind == 'stack':                    # one slap per layer pasted on the pile, a little heavier each time
            times = e.get('times', [at])
            for k, x in enumerate(times):
                fx += slap(x, (0.45 + 0.5 * k / max(1, len(times) - 1)) * q)
            fx += stamp(times[-1], 0.5 * q)
        elif kind == 'pin':
            fx += slap(at, 0.6 * q) + 0.25 * tone(1567.0, at + 0.01, 0.03, (1, 0.3), 0.001, 0.25)
        elif kind == 'route':
            end = e.get('t_end', at + 1.5)
            fx += slide(at, end, 0.05)
            if inst and q == 1.0:
                stings += gains.get(inst, 0.08) * instrument(inst, at, True)
        elif kind == 'cut':
            x, end = at + 0.25, e.get('t_end', at + 1.2)
            while x < end:
                fx += 0.35 * bandnoise(3000, 9000) * env(x, 0.0005, 0.006) + 0.25 * bandnoise(3000, 9000) * env(x + 0.05, 0.0005, 0.006)
                fx += 0.03 * tone(3520, x + 0.05, 0.01, (1,), 0.001, 0.12)
                x += 1 / 6
        elif kind == 'tear':
            fx += tear(at, 0.5, 0.22)
        elif kind == 'puppet':                   # card feet tapping on the paper, a slap on landing
            if e.get('hop', True):
                fx += slap(at - 0.6, 0.25 * q) + slap(at - 0.2, 0.3 * q) + slap(at, 0.55 * q)
            for x in e.get('act_times', [])[1:]:
                fx += slap(x, 0.3 * q)
            if e.get('t_end') is not None:
                fx += slap(e['t_end'] + 0.2, 0.25 * q) + slap(e['t_end'] + 0.6, 0.2 * q)
        elif kind == 'surge':                    # a low rumble and the wash of the liquid arriving
            end = at + float(e.get('dur', 1.4)) + 2.2
            fx += 0.55 * bandnoise(40, 220) * window(at, end, 0.35) + 0.16 * bandnoise(600, 4200) * window(at + 0.1, end - 0.6, 0.45)
            fx += stamp(at + 0.15, 0.7)
        elif kind == 'breach':                   # masonry giving way: a heavy hit and a tumble of bricks
            fx += stamp(at, 1.0) + 0.5 * bandnoise(60, 400) * env(at, 0.004, 0.25)
            for k in range(9):
                fx += slap(at + 0.12 + 0.09 * k, 0.4 - 0.03 * k)
        elif kind == 'geese':                    # honks, quick and loud when the flock is alarmed
            end = min(e.get('t_end', at + 4), at + 4)
            x, step = at + 0.15, 0.26 if e.get('alarm') else 0.9
            while x < end:
                f = 430 + 90 * ((int(x * 37)) % 3)
                fx += (0.3 if e.get('alarm') else 0.14) * tone(f, x, 0.09, (1, 0.8, 0.6, 0.4), 0.004, 0.05)
                x += step
        elif kind == 'blaze':                    # a low roar and crackles
            end = min(e.get('t_end', at + 6), at + 6)
            fx += 0.2 * bandnoise(60, 300) * window(at, end, 0.6)
            for k in range(int((end - at) * 9)):
                fx += 0.12 * bandnoise(2000, 8000) * env(at + k / 9 + 0.05 * ((k * 7) % 3), 0.0005, 0.008)
        elif kind == 'spray':
            fx += 0.14 * bandnoise(1800, 8000) * window(at, at + float(e.get('dur', 1.0)) + 0.5, 0.12)
        elif kind == 'drip':
            end = e.get('t_end', at + 3)
            x = at + 0.45
            while x < end:
                fx += 0.12 * tone(880.0, x, 0.025, (1, 0.3), 0.001, 0.09)
                x += 0.63
        elif kind == 'rain':
            fx += 0.06 * bandnoise(1500, 9000) * window(at, e.get('t_end', at + 2), 0.3)
    if punch:                                    # the opening hit on frame 0: a stamp, a low boom and a paper slap
        fx += stamp(0.0, 0.7) + slap(0.0, 0.6)
        fx += 0.3 * np.sin(2 * np.pi * np.cumsum(48 + 70 * np.exp(-t / 0.06)) / SR) * env(0.0, 0.001, 0.35)
    for tr in TL.get('transitions', []):
        dur = {'page': 1.2, 'slide': 0.55, 'drop': 0.7, 'whip': 0.35}.get(tr['enter'])
        if dur:
            fx += slide(tr['t'] + (0.3 if tr['enter'] == 'page' else 0), tr['t'] + dur)
    if pull:
        fx += slide(pull[0], pull[1])

    # voice and mix
    with wave.open(voice_path) as w:
        rate, ch = w.getframerate(), w.getnchannels()
        v = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768
    if ch == 2:
        v = v.reshape(-1, 2).mean(axis=1)
    if rate != SR:
        v = np.interp(np.arange(int(len(v) * SR / rate)) * rate / SR, np.arange(len(v)), v)
    voice = np.zeros(N)
    voice[:min(N, len(v))] = v[:N]
    level = np.sqrt(np.maximum(boxsum(voice ** 2, 960), 0) / 960)
    speaking = (boxsum(level > 0.01, SR // 10) > 0).astype(float)
    lvl = level + 1e-6
    voice = voice * np.minimum(1, (0.12 / lvl) ** 0.5)
    voice /= np.abs(voice).max() + 1e-9
    duck = boxsum(speaking, SR // 5) / (SR // 5)
    music *= 1 - 0.5 * duck
    fx *= 1 - 0.3 * duck
    stings *= 1 - 0.3 * duck
    # ambience: a quiet paper-room tone under the whole film, slowly breathing, a little lower
    # under speech, so a cut with no music is never dead air between the foley hits
    amb = (0.05 * bandnoise(90, 700) + 0.015 * bandnoise(700, 3000)) * (0.8 + 0.2 * np.sin(2 * np.pi * t / 9.0))
    amb *= 1 - 0.3 * duck

    def rms(x, mask=None):
        x = x if mask is None else x[mask > 0]
        return np.sqrt(np.mean(x ** 2)) + 1e-9

    bed = music + fx + stings if with_music else amb + fx
    gain = rms(voice, speaking) / rms(bed) * 10 ** (-10 / 20)
    bed *= gain
    mix = voice + bed if with_voice else bed
    if music_stem:
        stem = (music + stings) * gain
        stem /= np.abs(stem).max() * 1.05 + 1e-9
        with wave.open(music_stem, 'wb') as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((np.repeat(stem[:, None], 2, axis=1) * 32767).astype(np.int16).tobytes())
    mix /= np.abs(mix).max() * 1.05
    pcm = (np.repeat(mix[:, None], 2, axis=1) * 32767).astype(np.int16)
    with wave.open(out_path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print(json.dumps({'audio': out_path, 'seconds': round(END, 3)}))


if __name__ == '__main__':
    flags = [a for a in sys.argv[1:] if a.startswith('--')]
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    stem = next((a.split('=', 1)[1] for a in flags if a.startswith('--music-stem=')), None)
    if len(args) != 3 or any(a not in ('--no-voice', '--no-music') and not a.startswith('--music-stem=') for a in flags):
        print(__doc__)
        sys.exit(1)
    main(*args, with_voice='--no-voice' not in flags, with_music='--no-music' not in flags, music_stem=stem)
