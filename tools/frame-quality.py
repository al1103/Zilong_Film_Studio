#!/usr/bin/env python3
"""frame-quality.py — measures the picture quality of frames for the video reviewer
(.claude/agents/video-reviewer.md, docs/video-reviewer.md).

Usage:
  python3 tools/frame-quality.py PREVIEW_DIR            shot-NN.png from habit.py --preview
  python3 tools/frame-quality.py a.png b.jpg ...        any frames
  python3 tools/frame-quality.py VIDEO.mp4 [--fps 2]    samples the video with ffmpeg
  [--json OUT.json] [--md OUT.md] [--width 1080 --height 1920]

Per frame it prints: size, average brightness (luma 0-255), contrast (luma spread),
blown highlights and crushed blacks (% of pixels), sharpness (variance of the
Laplacian in the middle band, where the subject is), noise (Immerkaer sigma), JPEG
or codec blockiness (8x8 seam ratio, robust to 2x/4x upscaled frames), and how much it differs from the frame before.
Each frame gets a list of flags. A flag is a reason for the reviewer to look at that
frame at full size, not a verdict: a calendar card is meant to be flat, a white
flash is meant to be bright. The reviewer decides from the picture.

Exit 0 always (it measures, the reviewer judges); exit 2 on bad input.
"""
import glob
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

# Where a frame earns a flag. Tuned on the 1080x1920 habit previews (18/12).
LIMITS = {
    'luma': (35, 225),        # docs/output-rubric.md row 3 asks 35-90 for video; 3D shots run brighter
    'contrast_min': 28,       # luma standard deviation below this reads washed out on a phone
    'blown_max': 6.0,         # % of pixels at 250+ in all three channels
    'crushed_max': 25.0,      # % of pixels at 6 or less
    'sharp_min': 60.0,        # Laplacian variance in the middle band
    'noise_max': 6.0,         # Immerkaer sigma on 0-255
    'blocky_max': 1.35,       # seam energy on the 8 px grid against off-grid
    'blank_std': 6.0,         # a frame this flat is blank or a solid card
    'same_diff': 1.5,         # mean abs difference to the frame before: a repeated frame
}


def laplacian_var(gray):
    g = gray.astype(np.float32)
    lap = -4 * g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]
    return float(lap.var())


def noise_sigma(gray):
    # Immerkaer 1996: fast noise variance estimation, on the whole frame.
    g = gray.astype(np.float32)
    k = (g[:-2, :-2] - 2 * g[:-2, 1:-1] + g[:-2, 2:]
         - 2 * g[1:-1, :-2] + 4 * g[1:-1, 1:-1] - 2 * g[1:-1, 2:]
         + g[2:, :-2] - 2 * g[2:, 1:-1] + g[2:, 2:])
    h, w = gray.shape
    return float(np.sqrt(np.pi / 2) * np.abs(k).sum() / (6 * (w - 2) * (h - 2)))


def blockiness(gray):
    """Edge energy on the 8 px codec grid against off the grid (1.0 = no grid).

    Two references, and the frame scores the smaller ratio: every off-grid column (the original measure), and only
    the off-grid columns in the same phase of a 2x and 4x pixel grid (column % 8 == 3). A frame scaled up 4x or 2x
    (the Blink previews render at 480x270 or 960x540 and are drawn up to 1920x1080) puts more edge energy on
    columns 3 and 7 of every 8 (4x) or on every odd column (2x). Column 7 is one of them, so against all off-grid
    columns clean low-poly previews read as codec blocks (1.6-2.1, review 18/12). Column 3 shares that phase, so
    the upscale cancels there, while real 8x8 codec blocks still stand out against it (mid-block columns are
    smooth). So this only drops flags that a 2x or 4x upscale explains; other frames score as before or higher.
    """
    g = gray.astype(np.float32)
    dx = np.abs(np.diff(g, axis=1))
    cols = np.arange(dx.shape[1])
    seam = dx[:, cols % 8 == 7].mean()
    off = dx[:, cols % 8 != 7].mean()
    if off <= 0.5:
        return 1.0
    ratio = float(seam / off)
    same = dx[:, cols % 8 == 3].mean()   # same phase as the seam on a 2x / 4x pixel grid
    if same > 0.5:
        ratio = min(ratio, float(seam / same))
    return ratio


def measure(path, size=None):
    img = Image.open(path).convert('RGB')
    w, h = img.size
    rgb = np.asarray(img)
    gray = np.asarray(img.convert('L'))
    band = gray[int(0.25 * h):int(0.80 * h), :]  # below the HUD and words, above the bottom safe zone
    blown = float((rgb.min(axis=2) >= 250).mean() * 100)
    crushed = float((gray <= 6).mean() * 100)
    m = {
        'file': path, 'width': w, 'height': h,
        'luma': round(float(gray.mean()), 1), 'contrast': round(float(gray.std()), 1),
        'blown': round(blown, 2), 'crushed': round(crushed, 2),
        'sharp': round(laplacian_var(band), 1), 'noise': round(noise_sigma(gray), 2),
        'blocky': round(blockiness(gray), 3),
    }
    flags = []
    if size and (w, h) != size:
        flags.append(f'size {w}x{h}, expected {size[0]}x{size[1]}')
    lo, hi = LIMITS['luma']
    if m['luma'] < lo:
        flags.append(f'dark (luma {m["luma"]})')
    if m['luma'] > hi:
        flags.append(f'very bright (luma {m["luma"]})')
    if m['contrast'] < LIMITS['blank_std']:
        flags.append('blank or solid frame')
    elif m['contrast'] < LIMITS['contrast_min']:
        flags.append(f'flat, low contrast ({m["contrast"]})')
    if blown > LIMITS['blown_max']:
        flags.append(f'blown highlights {m["blown"]}%')
    if crushed > LIMITS['crushed_max']:
        flags.append(f'crushed blacks {m["crushed"]}%')
    if m['sharp'] < LIMITS['sharp_min']:
        flags.append(f'soft in the middle band (sharpness {m["sharp"]})')
    if m['noise'] > LIMITS['noise_max']:
        flags.append(f'noisy (sigma {m["noise"]})')
    if m['blocky'] > LIMITS['blocky_max']:
        flags.append(f'compression blocks ({m["blocky"]})')
    m['flags'] = flags
    m['_small'] = np.asarray(img.convert('L').resize((135, 240)), dtype=np.float32)
    return m


def frames_from_video(video, fps):
    tmp = tempfile.mkdtemp(prefix='fq-')
    subprocess.run(['ffmpeg', '-v', 'error', '-i', video, '-vf', f'fps={fps}', os.path.join(tmp, 'f-%04d.png')], check=True)
    return sorted(glob.glob(os.path.join(tmp, 'f-*.png')))


def main(argv):
    args = list(argv)

    def opt(name, default=None):
        if name in args:
            i = args.index(name)
            val = args[i + 1]
            del args[i:i + 2]
            return val
        return default

    json_out, md_out = opt('--json'), opt('--md')
    fps = float(opt('--fps', '2'))
    size = (int(opt('--width', '1080')), int(opt('--height', '1920')))
    if not args:
        print(__doc__.strip().split('\n\n')[1], file=sys.stderr)
        return 2
    files = []
    for a in args:
        if os.path.isdir(a):
            files += sorted(glob.glob(os.path.join(a, 'shot-*.png'))) or sorted(glob.glob(os.path.join(a, '*.png')))
        elif a.lower().endswith(('.mp4', '.mov', '.webm', '.mkv')):
            files += frames_from_video(a, fps)
        else:
            files.append(a)
    if not files:
        print('frame-quality: no frames found', file=sys.stderr)
        return 2
    rows, prev = [], None
    for f in files:
        m = measure(f, size)
        small = m.pop('_small')
        if prev is not None and prev.shape == small.shape:
            m['diff_prev'] = round(float(np.abs(small - prev).mean()), 2)
            if m['diff_prev'] < LIMITS['same_diff']:
                m['flags'].append(f'almost the same as the frame before ({m["diff_prev"]})')
        prev = small
        rows.append(m)
    summary = {'frames': len(rows), 'flagged': sum(1 for r in rows if r['flags']), 'limits': LIMITS, 'rows': rows}
    lines = ['| Frame | Luma | Contrast | Blown % | Sharp | Noise | Flags |', '|---|---|---|---|---|---|---|']
    for r in rows:
        lines.append(f"| {os.path.basename(r['file'])} | {r['luma']} | {r['contrast']} | {r['blown']} | {r['sharp']} | {r['noise']} | {'; '.join(r['flags']) or 'ok'} |")
    table = '\n'.join(lines) + '\n'
    if json_out:
        with open(json_out, 'w') as fh:
            json.dump(summary, fh, indent=1)
    if md_out:
        with open(md_out, 'w') as fh:
            fh.write(table)
    print(table)
    print(f"frame-quality: {summary['flagged']}/{summary['frames']} frames flagged for a closer look")
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
