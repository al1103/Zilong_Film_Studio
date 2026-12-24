"""Ambience, foley and hard effects of this film (no voice, no music). mix() places them with the engine's sounds."""
import math

import numpy as np


def mix(a, story):
    # morning courtyard
    a.put(a.noise(a.N, 80, 900), 0, 0.022)
    a.put(a.noise(a.N, 1800, 6000) * (0.6 + 0.4 * np.sin(np.arange(a.N) / a.SR * 1.3)), 0, 0.006)
    for at in (0.6, 3.9, 6.6, 11.4, 14.2, 20.4, 23.6):
        a.chirp(at, a.rng.uniform(2800, 4200), a.rng.uniform(-0.7, 0.7))

    # footsteps of the walker: one per half stride
    prev = None
    for i in range(int(1.45 * 200)):
        t = i / 200
        k = math.floor(story.walk_x(t) / story.STRIDE * 2)
        if prev is not None and k != prev:
            a.step(t, 0.22, -0.2)
        prev = k
    a.step(1.55, 0.14)
    # the shadow arrives three seconds later with the same steps, muffled
    prev = None
    for i in range(int(1.45 * 200)):
        t = i / 200
        k = math.floor(story.walk_x(t) / story.STRIDE * 2)
        if prev is not None and k != prev:
            n = int(0.18 * a.SR); a.put(a.noise(n, 80, 420) * a.env(n, 0.004, 0.04), t + story.LAG, 0.2, 0.3)
        prev = k
    n = int(0.18 * a.SR); a.put(a.noise(n, 80, 420) * a.env(n, 0.004, 0.04), 1.55 + story.LAG, 0.16, 0.3)
    # jump, then the shadow's jump three seconds on
    a.whoosh(9.85, 0.4, 0.16, -0.1); a.thud(10.52, 0.4, -0.1)
    a.whoosh(12.85, 0.4, 0.11, 0.4); a.thud(13.52, 0.3, 0.4)
    # the shadow ducks: a low swell
    a.whoosh(15.15, 0.55, 0.14, 0.4); a.thud(15.45, 0.22, 0.4)
    # duck, rope snaps, pot falls and breaks
    a.whoosh(18.12, 0.35, 0.22)
    n = int(0.2 * a.SR); a.put(a.noise(n, 900, 7000) * a.env(n, 0.001, 0.018), story.FALL, 0.55)
    a.whoosh(story.FALL + 0.1, 0.55, 0.2)
    a.thud(story.IMPACT, 0.85)
    n = int(0.9 * a.SR); a.put(a.noise(n, 1200, 9000) * a.env(n, 0.001, 0.11), story.IMPACT, 0.6)
    t = np.arange(int(0.5 * a.SR)) / a.SR
    for k in range(26):
        at = story.IMPACT + abs(a.rng.normal(0, 0.14))
        f = a.rng.uniform(1400, 5200)
        a.put(np.sin(2 * np.pi * f * t) * a.env(len(t), 0.001, a.rng.uniform(0.015, 0.05)), at, a.rng.uniform(0.04, 0.13), a.rng.uniform(-0.6, 0.6))
    # it turns and runs
    a.whoosh(24.95, 0.45, 0.14, 0.3)
    at = 25.4; k = 0
    while at < 27.6:
        fade = max(0.1, 1 - (at - 25.4) / 2.4)
        a.step(at, 0.3 * fade, 0.3 - 1.0 * (at - 25.4) / 2.2); at += 0.17; k += 1
    a.whoosh(25.35, 0.9, 0.22, 0.0)
    # heartbeat to the last frame
    for at in (27.3, 27.95, 28.55, 29.1, 29.55):
        a.thud(at, 0.38); a.thud(at + 0.17, 0.26)
