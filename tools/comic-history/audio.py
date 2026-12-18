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

Scene sound (A7, 18/12; only when the brief asks for it, so older films sound the same):
the brief (--brief=PATH, or narrated.json beside timeline.json) may carry
- comic.ambience and a beat's "ambience": the place's bed under that beat, a name or a
  list of names (or {"kind", "level"}): room, river, sea, wind, gale, desert, rain, storm,
  crowd, market, cheer, hall, fire, birds, night, mine;
- a beat's "foley": [{"kind", "at", "until", "level"}], times from the beat's start like
  events: oars, hooves, march, steps, coins, hammer, pick, quill, creak, splash, thunder,
  cheer, whoosh, riser, boom, bell, ding;
and then arrows whoosh, blots sound by colour (water, fire, mud, smoke) and titles and
numbers land with a low thud. These are ambience, foley and hard SFX: they stay in the
delivered no-music cut.

Usage: python3 tools/comic-history/audio.py [--no-voice] [--no-music] [--music-stem=PATH] [--brief=PATH] TIMELINE.json NARRATION.wav OUT.wav
Needs numpy.
"""
import json
import os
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

AMBIENCES = ('room', 'river', 'sea', 'wind', 'gale', 'desert', 'rain', 'storm', 'crowd', 'market', 'cheer',
             'hall', 'fire', 'birds', 'night', 'mine')
FOLEY = ('oars', 'hooves', 'march', 'steps', 'coins', 'hammer', 'pick', 'quill', 'creak', 'splash', 'thunder',
         'cheer', 'whoosh', 'riser', 'boom', 'bell', 'ding')


def _layers(spec):
    """A beat's "ambience": a name, a list of names, or {"kind", "level"} items -> [(kind, level)]."""
    if not spec:
        return []
    out = []
    for item in spec if isinstance(spec, list) else [spec]:
        kind, level = (item.get('kind'), float(item.get('level', 1.0))) if isinstance(item, dict) else (item, 1.0)
        if kind not in AMBIENCES:
            print(f'[audio] unknown ambience "{kind}"; left out', file=sys.stderr)
            continue
        out.append((kind, level))
    return out


def has_scene_sound(brief):
    if not brief:
        return False
    return bool(brief.get('comic', {}).get('ambience')) or any(b.get('ambience') or b.get('foley') for b in brief.get('beats', []))


def scene_sound(TL, brief, N, t, env, window, tone):
    """Place ambience, beat foley and event SFX from the brief. Returns (amb, fx), each length N.
    Uses its own random stream, so the older layers of the film do not change. Short sounds
    are written into their own slice of the film, so hundreds of drops and clicks stay fast."""
    rng = np.random.default_rng(11)
    cache = {}
    T = N / SR

    def band(lo, hi, key=0):
        if (lo, hi, key) not in cache:
            n = rng.standard_normal(N)
            f = np.fft.rfft(n)
            fr = np.fft.rfftfreq(N, 1 / SR)
            f[(fr < lo) | (fr > hi)] = 0
            n = np.fft.irfft(f, N)
            cache[(lo, hi, key)] = n / (np.sqrt(np.mean(n ** 2)) + 1e-9)     # unit RMS
        return cache[(lo, hi, key)]

    def lfo(rate, key):
        """A smooth random 0..1 curve that wanders at about `rate` Hz."""
        k = ('lfo', rate, key)
        if k not in cache:
            pts = rng.random(int(T * rate) + 4)
            x = t * rate
            i = np.floor(x).astype(int)
            u = x - i
            u = u * u * (3 - 2 * u)
            cache[k] = pts[i] * (1 - u) + pts[i + 1] * u
        return cache[k]

    def hits(rate, a, b, jitter=0.5):
        """Times of random events about `rate` per second between a and b."""
        out, x = [], a + rng.random() / max(rate, 1e-3)
        while x < b:
            out.append(x)
            x += (1 + jitter * (rng.random() * 2 - 1)) / rate
        return out

    def span(at, dur):
        i0 = max(0, int(at * SR))
        i1 = min(N, int((at + dur) * SR))
        return i0, i1, (np.arange(i0, i1) / SR - at)

    def put(buf, at, dur, fn):
        """buf[at:at+dur] += fn(u, i0, i1), u = seconds since `at` (may start below 0 when at < 0)."""
        i0, i1, u = span(at, dur)
        if i1 > i0:
            buf[i0:i1] += fn(u, i0, i1)

    def shape(u, attack, decay):
        return np.minimum(1, np.maximum(u, 0) / attack) * np.exp(-np.maximum(u, 0) / decay) * (u >= 0)

    def click(buf, at, lo, hi, decay, g, key=7):
        put(buf, at, decay * 7, lambda u, i0, i1: g * band(lo, hi, key)[i0:i1] * shape(u, 0.0005, decay))

    def note(buf, at, f0, dur, g, harm=(1,), attack=0.002, release=0.1, vib=0.0):
        def fn(u, i0, i1):
            ph = 2 * np.pi * np.cumsum(f0 * (1 + vib * np.sin(2 * np.pi * 5.5 * u))) / SR
            sig = sum(a * np.sin((k + 1) * ph) for k, a in enumerate(harm))
            e = np.minimum(1, np.maximum(u, 0) / attack) * np.where(u < dur, 1.0, np.exp(-(u - dur) / (release / 3)))
            return g * sig * e
        put(buf, at, dur + release, fn)

    def ping(buf, at, freqs, decay, g):
        for f, a in freqs:
            note(buf, at, f, 0.004, g * a, (1,), 0.0008, decay)

    def thump(buf, at, f_lo, f_hi, fall, decay, g):
        def fn(u, i0, i1):
            ph = 2 * np.pi * np.cumsum(f_lo + f_hi * np.exp(-np.maximum(u, 0) / fall)) / SR
            return g * np.sin(ph) * shape(u, 0.002, decay)
        put(buf, at, decay * 6, fn)

    def noise_env(buf, at, lo, hi, attack, decay, g, key, extra=None):
        def fn(u, i0, i1):
            x = g * band(lo, hi, key)[i0:i1] * shape(u, attack, decay)
            return x * extra(u) if extra else x
        put(buf, at, attack + decay * 6, fn)

    # --- one bed per ambience name, about the same loudness each (RMS ~0.05 before levels)
    def bed(kind):
        x = np.zeros(N)
        if kind == 'room':
            return (0.05 * band(90, 700) + 0.015 * band(700, 3000)) * 0.22 * (0.8 + 0.2 * np.sin(2 * np.pi * t / 9.0))
        if kind == 'river':                       # flowing water: mid wash that gurgles, a little hiss, bubbles
            g = 0.6 + 0.4 * lfo(2.5, 1) * lfo(0.7, 2)
            x += 0.035 * band(180, 1400, 1) * g + 0.012 * band(1400, 6000, 1) * (0.5 + 0.5 * lfo(1.3, 3))
            for at in hits(5, 0, T):
                note(x, at, 500 + 900 * rng.random(), 0.03, 0.012, (1, 0.2), 0.003, 0.05)
            return x
        if kind == 'sea':                         # tide: slow swells that wash in and draw back
            sw = 0.25 + 0.75 * np.sin(np.pi * t / 7.0) ** 2
            return 0.045 * band(80, 1000, 2) * sw + 0.02 * band(1500, 8000, 2) * sw ** 2
        if kind in ('wind', 'gale', 'desert'):
            gust = 0.35 + 0.65 * lfo(0.25, 4) * (0.6 + 0.4 * lfo(0.9, 5))
            if kind == 'wind':
                return 0.05 * band(120, 900, 3) * gust + 0.008 * band(900, 2600, 3) * gust ** 2
            if kind == 'gale':                    # mountain pass: stronger, with a whistle on the gusts
                g2 = 0.3 + 0.7 * lfo(0.35, 6)
                return 0.06 * band(100, 1100, 4) * g2 + 0.02 * band(1100, 3200, 4) * g2 ** 3 + 0.01 * band(600, 760, 4) * g2 ** 2
            return 0.035 * band(400, 4000, 5) * gust + 0.012 * band(4000, 11000, 5) * gust ** 2   # desert: dry sand hiss
        if kind in ('rain', 'storm'):
            x += 0.035 * band(1800, 10000, 6) * (0.85 + 0.15 * lfo(0.5, 7)) + 0.015 * band(300, 1500, 6)
            for at in hits(30, 0, T):
                click(x, at, 2000, 7000, 0.004, 0.05 * rng.random())
            if kind == 'storm':
                x += 0.6 * bed('wind')
                for at in hits(0.14, 1.5, T):
                    noise_env(x, at, 25, 180, 0.25, 2.2, 0.12, 8)
            return x
        if kind in ('crowd', 'market', 'cheer'):  # murmur: many voices, each a syllable rhythm on a formant band
            for v in range(8):
                lo = 250 + 60 * v
                syl = np.clip(np.sin(2 * np.pi * (3.2 + 0.4 * v) * t + v) * 0.5 + 0.2 + 0.5 * lfo(1.5, 20 + v), 0, 1)
                x += 0.012 * band(lo, lo + 1400, 20 + v) * syl
            if kind == 'cheer':
                x *= 1.8
                x += 0.02 * band(800, 4000, 30) * (0.5 + 0.5 * lfo(2, 31))
            if kind == 'market':                  # a coin now and then, footsteps, a call across the square
                for at in hits(0.5, 0.5, T):
                    ping(x, at, ((2800, 1), (4100, 0.6), (5300, 0.3)), 0.25, 0.02)
                for at in hits(1.6, 0, T):
                    click(x, at, 300, 2500, 0.03, 0.03)
                for at in hits(0.12, 2, T):
                    note(x, at, 330 + 80 * rng.random(), 0.5, 0.015, (1, 0.6, 0.4, 0.3), 0.05, 0.2, 0.02)
            return x
        if kind == 'hall':                        # a stone hall: low air, a faint hum, a creak far off
            x += 0.04 * band(50, 400, 9) * (0.8 + 0.2 * lfo(0.2, 9)) + 0.006 * band(400, 1600, 9)
            for at in hits(0.15, 2, T):
                note(x, at, 140 + 50 * rng.random(), 0.35, 0.02, (1, 0.7, 0.5, 0.4), 0.05, 0.15, 0.03)
            return x
        if kind == 'fire':                        # campfire: low roar and crackles
            x += 0.03 * band(70, 400, 10) * (0.7 + 0.3 * lfo(1.5, 10))
            for at in hits(9, 0, T):
                click(x, at, 1500, 7000, 0.003 + 0.006 * rng.random(), 0.04 + 0.12 * rng.random() ** 3)
            return x
        if kind == 'birds':                       # summer fields: soft air and chirps
            x += 0.02 * band(150, 900, 11) * (0.6 + 0.4 * lfo(0.3, 11))
            for at in hits(0.8, 0.2, T):
                f0, n = 2600 + 2200 * rng.random(), 2 + int(rng.random() * 4)
                for k in range(n):
                    note(x, at + k * 0.09, f0 * (1 + 0.08 * (k % 2)), 0.05, 0.018, (1, 0.15), 0.004, 0.03, 0.04)
            return x
        if kind == 'night':                       # crickets in bursts
            chirp = (np.sin(2 * np.pi * 30 * t) > 0.3) * (np.sin(2 * np.pi * 0.9 * t) > -0.2)
            return 0.012 * np.sin(2 * np.pi * 4500 * t) * chirp + 0.02 * band(100, 700, 12)
        if kind == 'mine':                        # deep rumble, water dripping, picks far off in the rock
            x += 0.045 * band(35, 220, 13) * (0.8 + 0.2 * lfo(0.3, 13))
            for at in hits(0.8, 0.3, T):
                note(x, at, 1100 + 900 * rng.random(), 0.01, 0.03, (1, 0.2), 0.001, 0.12)
            for at in hits(0.9, 0.5, T):
                ping(x, at, ((2300, 1), (3500, 0.6), (5100, 0.3)), 0.12, 0.018)
                click(x, at, 300, 1500, 0.03, 0.02)
            return x
        return x

    seg = TL.get('segments', TL['beats'])
    END = TL['end']
    beats = brief.get('beats', [])
    default = _layers(brief.get('comic', {}).get('ambience'))
    amb = np.zeros(N)
    beds = {}
    for i in range(len(seg)):
        a = seg[i] - (0.0 if i == 0 else 0.15)
        b = (seg[i + 1] + 0.15) if i + 1 < len(seg) else END + 1
        spec = beats[i].get('ambience') if i < len(beats) else None
        for kind, level in (_layers(spec) if spec else default) or [('room', 1.0)]:
            if kind not in beds:
                beds[kind] = bed(kind)
            amb += level * beds[kind] * (window(a, b, 0.15) if i else np.clip((b - t) / 0.15, 0, 1))

    fx = np.zeros(N)
    starts = TL['beats']
    for i, beat in enumerate(beats[:len(starts)]):
        for f in beat.get('foley') or []:
            kind = f.get('kind')
            if kind not in FOLEY:
                print(f'[audio] unknown foley "{kind}"; left out', file=sys.stderr)
                continue
            a = starts[i] + float(f.get('at', 0))
            b = starts[i] + float(f['until']) if 'until' in f else a + 2.0
            g = float(f.get('level', 1.0))
            if kind == 'oars':                    # a stroke: the blade pushes water, the oarlock knocks
                x = a
                while x < b:
                    noise_env(fx, x, 250, 1600, 0.06, 0.3, 0.22 * g, 40)
                    click(fx, x + 0.02, 300, 1200, 0.03, 0.15 * g, 41)
                    note(fx, x, 170, 0.04, 0.05 * g, (1, 0.7, 0.5), 0.003, 0.08)
                    x += 1.35
            elif kind == 'hooves':                # gallop: three hits a stride
                x = a
                while x < b:
                    for d in (0.0, 0.09, 0.2):
                        click(fx, x + d, 200, 1400, 0.035, 0.28 * g, 42)
                        thump(fx, x + d, 110, 0, 1, 0.05, 0.2 * g)
                    x += 0.42
            elif kind in ('march', 'steps'):      # many feet a little out of step, or one walker
                x, n = a, (4 if kind == 'march' else 1)
                while x < b:
                    for k in range(n):
                        d = 0.03 * k * (1 + rng.random())
                        gg = (0.16 if n > 1 else 0.25) * g
                        click(fx, x + d, 400, 3000, 0.04, gg, 43)
                        thump(fx, x + d, 85, 0, 1, 0.06, 0.8 * gg)
                    x += 0.5 if kind == 'march' else 0.55
            elif kind == 'coins':                 # a pour of coins
                for at in hits(14, a, max(a + 0.4, min(b, a + 1.2))):
                    ping(fx, at, ((2800 + 400 * rng.random(), 1), (4100, 0.6), (5300, 0.3)), 0.3, 0.07 * g)
            elif kind == 'hammer':                # mallet on a wooden stake
                x = a
                while x < b:
                    thump(fx, x, 80, 60, 0.02, 0.12, 0.5 * g)
                    click(fx, x, 400, 2000, 0.05, 0.3 * g, 44)
                    x += 0.8
            elif kind == 'pick':                  # a pick on rock
                x = a
                while x < b:
                    ping(fx, x, ((2200, 1), (3400, 0.6), (4900, 0.3)), 0.18, 0.2 * g)
                    click(fx, x, 300, 2000, 0.04, 0.2 * g, 45)
                    x += 0.9
            elif kind == 'quill':                 # a pen scratching paper
                fx += g * 0.08 * band(2500, 8000, 46) * (0.5 + 0.5 * np.sin(2 * np.pi * 9 * t)) ** 2 * window(a, b, 0.05)
            elif kind == 'creak':                 # ship timbers
                d = max(0.2, b - a)

                def creak(u, i0, i1, d=d, g=g):
                    ph = 2 * np.pi * np.cumsum(110 + 70 * np.clip(u / d, 0, 1) + 15 * np.sin(2 * np.pi * 23 * u)) / SR
                    saw = sum(np.sin(k * ph) / k for k in range(1, 8))      # band-limited: no hiss above ~1.5 kHz
                    fade = np.clip(np.minimum(u, d - u) / 0.08, 0, 1)
                    return g * 0.05 * saw * fade * (0.5 + 0.5 * lfo(12, 47)[i0:i1])
                put(fx, a, d, creak)
            elif kind == 'splash':
                noise_env(fx, a, 300, 6000, 0.005, 0.35, 0.4 * g, 48)
                noise_env(fx, a, 80, 400, 0.01, 0.2, 0.25 * g, 48)
                for at in hits(12, a + 0.15, a + 0.9):
                    note(fx, at, 900 + 1200 * rng.random(), 0.02, 0.05 * g, (1,), 0.002, 0.06)
            elif kind == 'thunder':
                noise_env(fx, a, 25, 200, 0.06, 1.8, 0.45 * g, 49, lambda u: 0.6 + 0.4 * np.sin(2 * np.pi * 7 * u) ** 2)
                noise_env(fx, a, 200, 1200, 0.01, 0.4, 0.2 * g, 49)
            elif kind == 'cheer':
                if 'cheer' not in beds:
                    beds['cheer'] = bed('cheer')
                fx += g * 0.6 * beds['cheer'] * window(a, b, 0.4)
            elif kind == 'whoosh':
                d = max(0.25, b - a) if 'until' in f else 0.45
                put(fx, a, d, lambda u, i0, i1: g * 0.3 * (band(300, 1500, 50)[i0:i1] * (1 - u / d) + band(1500, 6000, 50)[i0:i1] * u / d) * np.sin(np.pi * u / d) ** 2)
            elif kind == 'riser':                 # rising noise and pitch into the twist
                d = max(0.3, b - a)

                def rise(u, i0, i1, d=d, g=g):
                    v = np.clip(u / d, 0, 1)
                    ph = 2 * np.pi * np.cumsum(220 + 660 * v ** 2) / SR
                    fade = np.clip((d - u) / 0.03, 0, 1)
                    return g * (0.12 * band(800, 7000, 51)[i0:i1] * v ** 2 + 0.05 * np.sin(ph) * v) * fade
                put(fx, a, d, rise)
            elif kind == 'boom':
                thump(fx, a, 40, 50, 0.08, 0.9, 0.6 * g)
                noise_env(fx, a, 40, 300, 0.002, 0.5, 0.25 * g, 52)
            elif kind == 'bell':                  # a far church bell
                for r, w in ((0.5, 0.6), (1, 1), (1.19, 0.5), (1.5, 0.4), (2, 0.3), (2.7, 0.2)):
                    note(fx, a, 220 * r, 0.02, 0.06 * w * g, (1,), 0.002, 3.0)
            elif kind == 'ding':
                ping(fx, a, ((1760, 1), (3520, 0.3), (5280, 0.15)), 0.8, 0.25 * g)

    # events read with the brief: arrows whoosh, blots by colour, a low thud under titles and numbers
    colours = {}
    for i, beat in enumerate(beats):
        for k, e in enumerate([e for e in beat.get('events', []) if e.get('do') == 'blot']):
            colours[(i, e.get('id') or k)] = e.get('colour')
    blot_n = {}
    for e in TL['events']:
        at, kind = e['t'], e['do']
        if kind == 'arrow':
            put(fx, at, 0.5, lambda u, i0, i1: 0.22 * (band(300, 1500, 60)[i0:i1] * (1 - u / 0.5) + band(1500, 6000, 60)[i0:i1] * u / 0.5) * np.sin(np.pi * u / 0.5) ** 2)
        elif kind == 'blot':
            k = blot_n.get(e.get('beat'), 0)
            blot_n[e.get('beat')] = k + 1
            c = colours.get((e.get('beat'), e.get('id') or k))
            if c == 'water':
                noise_env(fx, at, 200, 3000, 0.08, 0.6, 0.3, 61)
            elif c == 'fire':
                noise_env(fx, at, 150, 2500, 0.05, 0.5, 0.25, 62)
                for x in hits(12, at, at + 1.2):
                    click(fx, x, 1500, 7000, 0.004, 0.12 * rng.random())
            elif c == 'mud':
                noise_env(fx, at, 80, 600, 0.02, 0.25, 0.35, 63, lambda u: 0.5 + 0.5 * np.sin(2 * np.pi * 14 * u))
            elif c == 'smoke':
                noise_env(fx, at, 200, 2000, 0.15, 0.8, 0.15, 64)
        elif kind in ('title', 'number'):
            thump(fx, at, 45, 40, 0.06, 0.35, 0.45 if kind == 'title' else 0.3)
    return amb, fx


def main(timeline_path, voice_path, out_path, with_voice=True, with_music=True, music_stem=None, brief_path=None):
    TL = json.load(open(timeline_path))
    if brief_path is None:                        # make-comic.sh keeps narrated.json beside timeline.json
        near = os.path.join(os.path.dirname(os.path.abspath(timeline_path)), 'narrated.json')
        brief_path = near if os.path.exists(near) else None
    brief = json.load(open(brief_path)) if brief_path else None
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
        u = t[i0:] - start
        e[i0:] = np.minimum(1, u / attack) * np.exp(-u / decay)
        return e

    def window(a, b, fade=0.05):
        return np.clip(np.minimum((t - a) / fade, (b - t) / fade), 0, 1)

    noise = {}

    def bandnoise(lo, hi):
        if (lo, hi) not in noise:
            n = rng.standard_normal(N)
            f = np.fft.rfft(n)
            fr = np.fft.rfftfreq(N, 1 / SR)
            f[(fr < lo) | (fr > hi)] = 0
            n = np.fft.irfft(f, N)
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
                    + 0.5 * np.sin(2 * np.pi * 95 * t) * env(at, 0.002, 0.08))

    def stamp(at, g=1.0):
        return g * (0.9 * np.sin(2 * np.pi * 70 * t) * env(at, 0.001, 0.12) + 0.5 * bandnoise(150, 900) * env(at, 0.001, 0.05)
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
    level = np.sqrt(np.convolve(voice ** 2, np.ones(960) / 960, 'same'))
    speaking = (np.convolve(level > 0.01, np.ones(SR // 10), 'same') > 0).astype(float)
    lvl = level + 1e-6
    voice = voice * np.minimum(1, (0.12 / lvl) ** 0.5)
    voice /= np.abs(voice).max() + 1e-9
    duck = np.convolve(speaking, np.ones(SR // 5) / (SR // 5), 'same')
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

    if has_scene_sound(brief):                    # the place's own ambience, beat foley and event SFX
        scene_amb, scene_fx = scene_sound(TL, brief, N, t, env, window, tone)
        amb = scene_amb * (1 - 0.3 * duck)
        fx = fx + scene_fx * (1 - 0.3 * duck)
        bed = music + fx + stings + 0.6 * amb if with_music else amb + fx
    else:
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
    brief_arg = next((a.split('=', 1)[1] for a in flags if a.startswith('--brief=')), None)
    if len(args) != 3 or any(a not in ('--no-voice', '--no-music') and not a.startswith(('--music-stem=', '--brief=')) for a in flags):
        print(__doc__)
        sys.exit(1)
    main(*args, with_voice='--no-voice' not in flags, with_music='--no-music' not in flags, music_stem=stem, brief_path=brief_arg)
