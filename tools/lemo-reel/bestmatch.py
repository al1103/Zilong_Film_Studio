"""How close a clip looks to a film when their timelines don't line up.

For each frame of the clip (sampled at --fps), take the best SSIM against any sampled
frame of the film, then average: "the clip's frames look like frames of the film".
Used for the repo's own style-reel clips, which render a different scene from the
Lemo demo films. Prints a percent. Needs numpy and ffmpeg.
Usage: python3 bestmatch.py <clip.mp4> <film.mp4> [--fps 2] [--size 192x108]
See docs/lemo-reel.md.
"""
import subprocess
import sys

import numpy as np


def frames(path, fps, w, h):
    raw = subprocess.run(
        ['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', path, '-vf',
         f'fps={fps},scale={w}:{h}:flags=area,format=gray', '-f', 'rawvideo', '-'],
        check=True, capture_output=True).stdout
    n = len(raw) // (w * h)
    return np.frombuffer(raw[: n * w * h], np.uint8).reshape(n, h, w).astype(np.float64)


def box(x, k=7):
    """Mean over k x k windows (valid part), for a stack of images."""
    c = np.cumsum(np.cumsum(np.pad(x, ((0, 0), (1, 0), (1, 0))), 1), 2)
    s = c[:, k:, k:] - c[:, :-k, k:] - c[:, k:, :-k] + c[:, :-k, :-k]
    return s / (k * k)


def ssim_matrix(a, b):
    """SSIM of every frame of a against every frame of b -> (len(a), len(b))."""
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    ma, mb = box(a), box(b)
    va, vb = box(a * a) - ma * ma, box(b * b) - mb * mb
    out = np.empty((len(a), len(b)))
    for i in range(len(a)):
        cov = box(a[i:i + 1] * b) - ma[i:i + 1] * mb
        num = (2 * ma[i:i + 1] * mb + c1) * (2 * cov + c2)
        den = (ma[i:i + 1] ** 2 + mb ** 2 + c1) * (va[i:i + 1] + vb + c2)
        out[i] = (num / den).mean(axis=(1, 2))
    return out


def best_match(clip, film, fps=2.0, w=192, h=108):
    a, b = frames(clip, fps, w, h), frames(film, fps, w, h)
    if not len(a) or not len(b):
        raise ValueError('no frames')
    return float(ssim_matrix(a, b).max(axis=1).mean() * 100)


if __name__ == '__main__':
    args = sys.argv[1:]
    fps, size = 2.0, '192x108'
    if '--fps' in args:
        i = args.index('--fps'); fps = float(args[i + 1]); del args[i:i + 2]
    if '--size' in args:
        i = args.index('--size'); size = args[i + 1]; del args[i:i + 2]
    w, h = (int(v) for v in size.split('x'))
    if len(args) != 2:
        sys.exit('usage: bestmatch.py <clip.mp4> <film.mp4> [--fps 2] [--size 192x108]')
    print(f'{best_match(args[0], args[1], fps, w, h):.1f}')
