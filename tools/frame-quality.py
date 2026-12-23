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

A video's result is kept in .cache/frame-quality (keyed by the file's content, this script and the options),
with the flagged frames beside it as full-size PNGs: the reviewer, the approver and A10 all measure the same
file, so only the first of them pays for it. --fresh measures again.

Exit 0 always (it measures, the reviewer judges); exit 2 on bad input.
"""
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
from multiprocessing import Pool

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


def measure(path, size=None, img=None):
    img = img or Image.open(path).convert('RGB')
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


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.environ.get('FRAME_QUALITY_CACHE', os.path.join(ROOT, '.cache', 'frame-quality'))
KEEP = 8          # how many videos' results stay in the cache


def jobs():
    return max(1, int(os.environ.get('JOBS', os.cpu_count() or 2)))


def sha256(*parts):
    h = hashlib.sha256()
    for p in parts:
        if isinstance(p, str) and os.path.isfile(p):
            with open(p, 'rb') as fh:
                for block in iter(lambda: fh.read(1 << 20), b''):
                    h.update(block)
        else:
            h.update(str(p).encode())
        h.update(b'\0')
    return h.hexdigest()[:24]


def _video_frame(task):
    """One decoded frame: its numbers, and a PNG in out_dir when it is flagged."""
    n, w, h, data, size, out_dir = task
    img = Image.frombytes('RGB', (w, h), data)
    path = os.path.join(out_dir, f'f-{n:04d}.png')
    m = measure(path, size, img)
    if m['flags']:
        img.save(path, compress_level=1)
    return m


def video_rows(video, fps, size, out_dir):
    """Measures a video's frames straight from the decoder (no PNG round trip), in parallel."""
    probe = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0:s=x', video],
                           check=True, capture_output=True, text=True)
    w, h = (int(x) for x in probe.stdout.strip().split('x')[:2])
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-noautorotate', '-i', video, '-vf', f'fps={fps}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    workers = jobs()
    rows = []

    def batches():
        n, batch = 0, []
        while True:
            data = dec.stdout.read(w * h * 3)
            if len(data) < w * h * 3:
                break
            n += 1
            batch.append((n, w, h, data, size, out_dir))
            if len(batch) == workers * 2:      # a few frames in memory at a time, not the whole film
                yield batch
                batch = []
        if batch:
            yield batch

    with Pool(workers) as pool:
        for batch in batches():
            rows += pool.map(_video_frame, batch, chunksize=1)
    if dec.wait() != 0:
        raise subprocess.CalledProcessError(dec.returncode, 'ffmpeg')
    return rows


def measure_video(video, fps, size, fresh=False):
    key = sha256(video, os.path.abspath(__file__), fps, size)
    out_dir = os.path.join(CACHE, key)
    saved = os.path.join(out_dir, 'rows.json')
    if not fresh and os.path.exists(saved):
        os.utime(out_dir)
        with open(saved) as fh:
            return json.load(fh)
    shutil.rmtree(out_dir, ignore_errors=True)
    os.makedirs(out_dir)
    rows = link(video_rows(video, fps, size, out_dir), None)
    with open(saved, 'w') as fh:
        json.dump(rows, fh)
    old = sorted((d for d in glob.glob(os.path.join(CACHE, '*')) if os.path.isdir(d)), key=os.path.getmtime)[:-KEEP]
    for d in old:
        shutil.rmtree(d, ignore_errors=True)
    return rows


def link(rows, prev):
    """Adds each frame's difference to the frame before it."""
    for m in rows:
        small = m.pop('_small')
        if prev is not None and prev.shape == small.shape:
            m['diff_prev'] = round(float(np.abs(small - prev).mean()), 2)
            if m['diff_prev'] < LIMITS['same_diff']:
                m['flags'].append(f'almost the same as the frame before ({m["diff_prev"]})')
        prev = small
    return rows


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
    fresh = '--fresh' in args
    args = [a for a in args if a != '--fresh']
    if not args:
        print(__doc__.strip().split('\n\n')[1], file=sys.stderr)
        return 2
    files, rows = [], []
    for a in args:
        if os.path.isdir(a):
            files += sorted(glob.glob(os.path.join(a, 'shot-*.png'))) or sorted(glob.glob(os.path.join(a, '*.png')))
        elif a.lower().endswith(('.mp4', '.mov', '.webm', '.mkv')):
            rows += measure_video(a, fps, size, fresh)
        else:
            files.append(a)
    if not files and not rows:
        print('frame-quality: no frames found', file=sys.stderr)
        return 2
    if len(files) > 3 and jobs() > 1:
        with Pool(min(jobs(), len(files))) as pool:
            rows += link(pool.starmap(measure, [(f, size) for f in files], chunksize=1), None)
    else:
        rows += link([measure(f, size) for f in files], None)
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
