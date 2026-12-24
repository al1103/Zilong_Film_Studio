"""Shared constants and helpers for the 3D scene builder (docs/scene3d.md). Pure Python: Blender imports it too."""
import importlib.util
import math
import os

FPS = 24
ACTOR_Y = -0.85                  # depth of the puppet card; the wall is the plane y=0, the floor z=0
CANVAS_W, CANVAS_H = 900, 1100   # sprite canvas
FIGURE_H = 820                   # figure height on that canvas
GROUND = 1040                    # ground line on that canvas
SUN_DIR = (0.72, 1.0, -0.34)     # down, right and into the wall, so the shadow lands beside the actor


def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    return a + (b - a) * u


def metres_per_pixel(story):
    return story.HEIGHT / FIGURE_H


def module(film, name):
    """Import <film>/<name>.py under a name that cannot clash with the standard library."""
    path = os.path.join(os.path.abspath(film), name + '.py')
    spec = importlib.util.spec_from_file_location(f'scene3d_film_{name}', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def shot_at(shots, t):
    return next((i for i, s in enumerate(shots) if s['t'][0] <= t < s['t'][1]), len(shots) - 1)


def frame_count(story):
    return int(FPS * story.DUR)


def is_full(story, t):
    """True inside story.FULL = [(start, end)]: something in the set itself moves, so the frame is rendered whole."""
    return any(start <= t < end for start, end in getattr(story, 'FULL', ()))


def needs_plate(story, shot):
    start, end = shot['t']
    return not all(is_full(story, i / FPS) for i in range(math.ceil(start * FPS), math.ceil(end * FPS)))


def shaking(story, t):
    """How hard the camera shakes at t: 0 to 1, from story.SHAKE = [(start, seconds)]."""
    for start, length in getattr(story, 'SHAKE', ()):
        if start <= t < start + length:
            return 1 - (t - start) / length
    return 0.0
