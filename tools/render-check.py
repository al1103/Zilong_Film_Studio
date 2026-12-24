#!/usr/bin/env python3
"""render-check.py — kiểm FILE VIDEO ĐÃ DỰNG trước khi giao (chủ repo 23/12: "cải thiện workflow để sau render video
không bị" và "cải thiện workflow và hình ảnh để không loop"). Mọi make-*.sh gọi ở bước cuối; trượt thì không giao.

  python3 tools/render-check.py VIDEO.mp4 [--brief BRIEF.json] [--layout timeline.json] [--library DIR]... [--write R.md]

  đứng yên   một đoạn hình không đổi quá `staticRun` giây, hoặc tổng quá `staticShare`;
  trống      khung trống theo mức "picture" của thể loại (brief-gate), đo trên file thật;
  lặp trong  quá `repeatShare` số khung chiếu lại hình đã hiện trước đó ít nhất `repeatGap` giây;
  bản sao    quá `copyShare` số khung gần như trùng một video đã làm trong thư viện;
  chữ nhỏ    cỡ chữ nhỏ nhất mà bộ dựng ghi trong timeline, dưới `minTextPx` (không có timeline thì ghi "không đo").

Thư viện video cũ: --library, hoặc VIDEO_LIBRARY, hoặc /mnt/project-files/opuscraft và ./out. Mức nằm ở
shotcraft/retention-rules.json "render". Thoát 0 qua, 1 trượt, 2 không đo được.
"""
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RULES_PATH = os.path.join(ROOT, 'shotcraft', 'retention-rules.json')
# Fingerprints of old videos are kept beside the shared library where there is one (a fresh clone would
# otherwise measure every old video again), else in the repo.
SHARED = '/mnt/project-files/opuscraft'
CACHE = os.environ.get('RENDER_CHECK_CACHE',
                       os.path.join(SHARED, '.render-check-cache') if os.path.isdir(SHARED) else os.path.join(ROOT, '.cache', 'render-check'))
FPS = 2
# not finished videos: previews, tests, parts of a build
SKIP = re.compile(r'preview|[-_]test|test[-_]|\bbuild\b|ghep-thu|before-after|comic-history-test', re.I)

_spec = importlib.util.spec_from_file_location('frame_quality', os.path.join(HERE, 'frame-quality.py'))
FQ = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(FQ)


def identity(path):
    """The video a file is a cut of: "x-no-voice.mp4", "x-comic-history.mp4" and v2/x.mp4 are all "x"."""
    name = os.path.splitext(os.path.basename(path))[0].lower()
    name = re.sub(r'-(lemo|shotcraft)-.*$|-part-?\d+$|^\d+-', '', name)
    return re.sub(r'(-(no-voice|narrated-reference|reference-voice|comic-history|short|part-?\d+))+$', '', name)


def frames(path):
    """The video at FPS as 432x768 (or 768x432) RGB pictures."""
    probe = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
                            '-of', 'csv=p=0:s=x', path], capture_output=True, text=True, check=True)
    w, h = (int(x) for x in probe.stdout.strip().split('x')[:2])
    k = 432 / min(w, h)
    w, h = round(w * k / 2) * 2, round(h * k / 2) * 2
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-vf', f'fps={FPS},scale={w}:{h}:flags=area',
                            '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    while True:
        data = dec.stdout.read(w * h * 3)
        if len(data) < w * h * 3:
            break
        yield Image.frombytes('RGB', (w, h), data)
    if dec.wait() != 0:
        raise RuntimeError(f'ffmpeg could not decode {path}')


def fingerprint(img):
    """256-bit difference hash, and the grey spread (a flat frame matches any flat frame, so it is not compared)."""
    grey = img.convert('L')
    small = np.asarray(grey.resize((17, 16), Image.BOX), np.int16)
    return (small[:, 1:] > small[:, :-1]).ravel(), float(np.asarray(grey.resize((68, 120), Image.BOX)).std())


def measure(path, empties=False):
    prev, diffs, hashes, flat, empty = None, [], [], [], []
    for img in frames(path):
        small = np.asarray(img.convert('L').resize((135, 240), Image.BOX), np.float32)
        if prev is not None:
            diffs.append(float(np.abs(small - prev).mean()))
        prev = small
        h, std = fingerprint(img)
        hashes.append(h)
        flat.append(std < 6)
        if empties:
            empty.append(FQ.plain_areas(img)[0])
    if not hashes:
        raise RuntimeError(f'no frames in {path}')
    return {'diffs': diffs, 'hashes': np.array(hashes), 'flat': np.array(flat), 'empty': empty}


def cached_prints(path):
    """A library video's hashes, measured once."""
    st = os.stat(path)
    key = hashlib.sha256(f'{os.path.abspath(path)}|{st.st_size}|{int(st.st_mtime)}|{FPS}'.encode()).hexdigest()[:24]
    saved = os.path.join(CACHE, f'{key}.npz')
    if os.path.exists(saved):
        data = np.load(saved)
        return data['hashes'], data['flat']
    m = measure(path)
    os.makedirs(CACHE, exist_ok=True)
    part = f'{saved}.{os.getpid()}.part.npz'             # two runs may share the folder: never a half file
    np.savez_compressed(part, hashes=m['hashes'], flat=m['flat'])
    os.replace(part, saved)
    return m['hashes'], m['flat']


def library(dirs, me):
    mine = identity(me)
    for d in dirs:
        for root, _, files in os.walk(d):
            for f in sorted(files):
                p = os.path.join(root, f)
                if f.lower().endswith('.mp4') and not SKIP.search(os.path.relpath(p, d)) and identity(p) != mine \
                        and os.path.abspath(p) != os.path.abspath(me):
                    yield p


def longest_static(diffs, limit):
    best = run = still = 0
    for d in diffs:
        run = run + 1 if d < limit else 0
        still += d < limit
        best = max(best, run)
    return best / FPS, still / max(1, len(diffs))


def distances(a, b):
    return (a[:, None, :] != b[None, :, :]).sum(2)


def repeated_share(hashes, flat, bits, gap_seconds):
    """Share of frames that show again a picture seen at least gap_seconds before."""
    n = len(hashes)
    later = np.subtract.outer(np.arange(n), np.arange(n)) >= int(gap_seconds * FPS)
    return float((((distances(hashes, hashes) <= bits) & later).any(1) & ~flat).mean())


def copied_share(hashes, flat, other_hashes, other_flat, bits):
    if not len(other_hashes):
        return 0.0
    return float((((distances(hashes, other_hashes) <= bits) & ~other_flat[None, :]).any(1) & ~flat).mean())


def picture_profile(brief):
    """The same choice as tools/brief-gate.mjs pictureProfile()."""
    run = subprocess.run(['node', '--input-type=module', '-e',
                          "import {pictureProfile} from './tools/brief-gate.mjs'; import fs from 'node:fs';"
                          "console.log(pictureProfile(JSON.parse(fs.readFileSync(process.argv[1],'utf8'))))",
                          os.path.abspath(brief)], cwd=ROOT, capture_output=True, text=True)
    return run.stdout.strip() if run.returncode == 0 else None


def check(video, brief=None, layout=None, dirs=(), rules=None, profile=None):
    """[(area, ok, note)] — ok is True, False, or None for "not measured"."""
    all_rules = rules or json.load(open(RULES_PATH))
    rule = all_rules['render']
    profile = profile or (picture_profile(brief) if brief else None)
    limit = all_rules.get('picture', {}).get(profile)
    m = measure(video, empties=bool(limit))
    out = []

    run, share = longest_static(m['diffs'], rule['staticDiff'])
    out.append(('đứng yên', run <= rule['staticRun'] and share <= rule['staticShare'],
                f'đoạn dài nhất {run:.1f}s (tối đa {rule["staticRun"]}s), tổng {share:.0%} (tối đa {rule["staticShare"]:.0%})'))

    if limit:
        e = np.array(m['empty'])
        over = float((e > limit.get('emptyFrame', 100)).mean())
        most = limit.get('emptyMean', 100) + rule.get('encodeMargin', 0)      # mp4 blurs texture: it reads emptier
        ok = e.mean() <= most and over <= 0.25
        note = f'{profile}: trống trung bình {e.mean():.0f}% (tối đa {most}%), {over:.0%} khung trống quá {limit.get("emptyFrame")}%'
        if limit.get('warnOnly') and not ok:
            ok, note = True, note + ' (mức mới, chỉ cảnh báo)'
        out.append(('trống', bool(ok), note))
    else:
        out.append(('trống', None, 'không đo: không có brief hoặc thể loại chưa có mức'))

    again = repeated_share(m['hashes'], m['flat'], rule['repeatBits'], rule['repeatGap'])
    out.append(('lặp trong video', again <= rule['repeatShare'],
                f'{again:.0%} khung chiếu lại hình đã hiện (tối đa {rule["repeatShare"]:.0%})'))

    worst, seen, broken = (0.0, ''), 0, []
    def prints(path):
        try:
            return path, cached_prints(path)
        except (RuntimeError, OSError, subprocess.CalledProcessError):
            return path, None

    with ThreadPoolExecutor(os.cpu_count() or 2) as pool:      # decoding is ffmpeg, one process each
        measured = list(pool.map(prints, list(library(dirs, video))))
    for other, found in measured:
        if found is None:
            broken.append(os.path.basename(other))
            continue
        hashes, flat = found
        seen += 1
        s = copied_share(m['hashes'], m['flat'], hashes, flat, rule['repeatBits'])
        if s > worst[0]:
            worst = (s, other)
    if seen:
        out.append(('bản sao', worst[0] <= rule['copyShare'],
                    f'giống nhất {worst[0]:.0%}' + (f' với {os.path.basename(worst[1])}' if worst[1] else '')
                    + f' trong {seen} video đã làm (tối đa {rule["copyShare"]:.0%})'
                    + (f'; không đọc được: {", ".join(broken[:3])}' if broken else '')))
    else:
        out.append(('bản sao', None, 'không đo: thư viện chưa có video nào để so'))

    size = None
    if layout and os.path.isfile(layout):
        size = (json.load(open(layout)).get('layout') or {}).get('smallestTextPx')
    if size is None:
        out.append(('chữ nhỏ', None, 'không đo: bộ dựng không ghi cỡ chữ'))
    else:
        out.append(('chữ nhỏ', round(size) >= rule['minTextPx'], f'chữ nhỏ nhất {size:.0f}px (tối thiểu {rule["minTextPx"]}px)'))
    return out


def report(video, rows):
    mark = {True: '✓', False: '✗', None: '?'}
    verdict = 'TRƯỢT' if any(ok is False for _, ok, _ in rows) else 'ĐẠT'
    return '\n'.join([f'{os.path.basename(video)}: {verdict}'] + [f'  {mark[ok]} {area:<16} {note}' for area, ok, note in rows])


def main(argv):
    args = list(argv)
    opts = {'--brief': None, '--layout': None, '--write': None, '--profile': None}
    dirs = []
    i = 0
    while i < len(args):
        if args[i] in opts or args[i] == '--library':
            if args[i] == '--library':
                dirs.append(args[i + 1])
            else:
                opts[args[i]] = args[i + 1]
            del args[i:i + 2]
        else:
            i += 1
    if len(args) != 1 or not os.path.isfile(args[0]):
        print('usage: render-check.py VIDEO.mp4 [--brief B.json] [--layout timeline.json] [--library DIR] [--write R.md]', file=sys.stderr)
        return 2
    if not dirs:
        env = os.environ.get('VIDEO_LIBRARY')
        dirs = [env] if env else [d for d in ('/mnt/project-files/opuscraft', os.path.join(ROOT, 'out')) if os.path.isdir(d)]
    try:
        rows = check(args[0], opts['--brief'], opts['--layout'], dirs, profile=opts['--profile'])
    except (RuntimeError, OSError, subprocess.CalledProcessError) as error:
        print(f'[render-check] không đo được: {error}', file=sys.stderr)
        return 2
    text = report(args[0], rows)
    print(text)
    if opts['--write']:
        with open(opts['--write'], 'w', encoding='utf-8') as fh:
            fh.write(f'# Kiểm file đã dựng (tools/render-check.py)\n\n```\n{text}\n```\n')
    return 1 if any(ok is False for _, ok, _ in rows) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
