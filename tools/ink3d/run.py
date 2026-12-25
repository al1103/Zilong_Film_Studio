#!/usr/bin/env python3
"""Dựng cảnh "nhân vật mực 2D trên nền 3D" (docs/ink3d.md). Cần Blender (bpy) một lần cho mỗi bối cảnh, sau đó chỉ cần CPU.

  python3 tools/ink3d/run.py CANH.json --check            chỉ kiểm file cảnh, vài giây
  python3 tools/ink3d/run.py CANH.json --beats            một khung giữa mỗi cảnh và mỗi cú đòn, ghép thành sheet.jpg
  python3 tools/ink3d/run.py CANH.json --draft            cả phim cỡ nhỏ, kèm strip*.jpg để soi chuyển động
  python3 tools/ink3d/run.py CANH.json                    cả phim, cỡ ở opuscraft.config.json "ink3d"
  python3 tools/ink3d/run.py examples/ink3d/giu-lua       phim viết tay: thư mục có film.py (SHOTS, FORMAT) và sound.py nếu có
  python3 tools/ink3d/run.py --place bamboo-grove [--light dusk]   nướng sáng và xem một bối cảnh trống

  --frames 12,40-60   chỉ vẽ các khung này ở cỡ đủ, ra frames/, để soi hay vẽ lại sau khi sửa
  --music   thêm trống và đàn (chỉ phim viết tay có); --silent không ghép tiếng
  --jobs N  số tiến trình; --work DIR nơi để kết quả, mặc định out/work/ink3d/<tên>/

Ra <tên>.mp4. Thoát 1 khi file cảnh sai, 2 khi dùng sai lệnh hoặc thiếu thư viện.
"""

import argparse
import importlib.util
import json
import math
import multiprocessing as mp
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ANIME = os.path.join(ROOT, 'tools', 'anime3d')
sys.path.insert(0, HERE)
sys.path.append(ANIME)
NEEDS = {
    'numpy': 'numpy', 'cv2': 'opencv-python-headless', 'skia': 'skia-python', 'moderngl': 'moderngl',
    'numba': 'numba', 'scipy': 'scipy', 'skimage': 'scikit-image',
}  # fmt: skip


def config():
    with open(os.path.join(ROOT, 'opuscraft.config.json'), encoding='utf-8') as f:
        return json.load(f)['ink3d']


def by_path(name, path):
    """Nạp một file .py theo đường dẫn: phim viết tay cũng có film.py, sound.py nên không import theo tên được."""
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class ByHand:
    """Phim viết tay: nối các Shot, cho cùng mặt với fight.Fight."""

    def __init__(self, path):
        import places

        sys.path.insert(0, path)
        mod = by_path('ink3d_film', os.path.join(path, 'film.py'))
        self.shots, self.format = mod.SHOTS, getattr(mod, 'FORMAT', '16:9')
        self.starts = [0]
        for s in self.shots:
            self.starts.append(self.starts[-1] + s.n)
        self.frames, self.set = self.starts[-1], places.NOW['place']

    def shot_of(self, f):
        return max(i for i in range(len(self.shots)) if self.starts[i] <= f)

    def render(self, f, stage):
        i = self.shot_of(f)
        return self.shots[i].render(f - self.starts[i], stage, self.starts[i])

    def beats(self):
        out = {}
        for i, s in enumerate(self.shots):
            out[self.starts[i] + s.n // 2] = str(i + 1)
            for f in s.mono:
                out[min(self.starts[i] + s.n - 1, self.starts[i] + f + 3)] = f'{i + 1} chop'
        return sorted(out.items())


def load(path):
    if os.path.isdir(path):
        return ByHand(path)
    import fight

    film = fight.load(path)
    film.set = film.spec['set']
    return film


def ready(place, quality):
    """Nướng sáng và vẽ mặt sân nếu chưa có."""
    import bake
    import floors
    import places

    folder = bake.ensure(place, quality['res'], quality['samples'], lambda t: print(t, flush=True))
    floors.ensure(places.PLACES[place]['floor'], folder)
    return folder


def _start(path, folder, size, small):
    global FILM, STAGE
    from glview import Stage

    FILM = load(path)
    STAGE = Stage(*size, folder, ms=0 if small else 4, k3=1.0 if small else config()['background'])


def _write(out, rgb):
    import cv2

    ok, data = cv2.imencode('.jpg', rgb[..., ::-1], [1, 95])
    with open(out, 'wb') as fh:  # không dùng cv2.imwrite: trên Windows nó hỏng với đường dẫn có dấu
        fh.write(data)


def _frame(job):
    f, out = job
    _write(out, FILM.render(f, STAGE))
    return f


def draw(path, folder, wanted, out, size, small, jobs, keep=False):
    """Vẽ các khung `wanted` vào out/NNNNN.jpg. 'spawn' để chạy giống nhau trên Windows, macOS và Linux."""
    if not keep:
        shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out, exist_ok=True)
    work = [(f, os.path.join(out, f'{f:05d}.jpg')) for f in wanted]
    t, n = time.time(), min(jobs, len(work))
    if n <= 1:
        _start(path, folder, size, small)
        for w in work:
            _frame(w)
    else:
        for k in ('LP_NUM_THREADS', 'OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS'):  # mỗi tiến trình một luồng, khỏi tranh nhau
            os.environ[k] = '1'
        with mp.get_context('spawn').Pool(n, _start, (path, folder, size, small)) as pool:
            for i, _ in enumerate(pool.imap_unordered(_frame, work, chunksize=1), 1):
                if i % 48 == 0 or i == len(work):
                    print(f'[ink3d] {i}/{len(work)} khung, {time.time() - t:.0f} giây', flush=True)
    return [w[1] for w in work]


def sheet(files, labels, out, width, cols):
    import cv2
    import numpy as np

    cells = []
    for p, label in zip(files, labels):
        img = cv2.imdecode(np.fromfile(p, np.uint8), 1)
        img = cv2.resize(img, (width, width * img.shape[0] // img.shape[1]), interpolation=cv2.INTER_AREA)
        cv2.putText(img, label, (6, 18), 0, 0.5, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(img, label, (6, 18), 0, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
        cells.append(img)
    cols = min(cols, len(cells))
    while len(cells) % cols:
        cells.append(cells[0] * 0)
    img = np.vstack([np.hstack(cells[k : k + cols]) for k in range(0, len(cells), cols)])
    cv2.imencode('.jpg', img, [1, 90])[1].tofile(out)


def strips(files, film, work, wide):
    """Mỗi 4 khung một hình, 24 hình một tấm: chỗ để soi chuyển động."""
    every = list(range(0, film.frames, 4))
    for k in range(0, len(every), 24):
        some = every[k : k + 24]
        name = os.path.join(work, f'strip{k // 24 + 1}.jpg')
        sheet(
            [files[f] for f in some],
            [f'{film.shot_of(f) + 1}: {f}' for f in some],
            name,
            320 if wide else 200,
            6 if wide else 8,
        )
    print(f'[ink3d] soi chuyển động: {os.path.join(work, "strip1.jpg")} tới strip{math.ceil(len(every) / 24)}.jpg')


def sound(film, path, wav, music):
    """Tiếng tổng hợp bằng code của anime3d (tools/anime3d/sound.py). Trả về False khi phim không có tiếng."""
    mixer = by_path('anime3d_sound', os.path.join(ANIME, 'sound.py')).Mixer(film.frames / 24)
    if os.path.isdir(path):
        own = os.path.join(path, 'sound.py')
        if not os.path.exists(own):
            return False
        by_path('ink3d_sound', own).mix(mixer, music)
    else:
        film.sound(mixer)
    mixer.save(wav)
    return True


def numbers(text, top):
    out = []
    for part in text.split(','):
        a, _, b = part.partition('-')
        out += range(int(a), int(b or a) + 1)
    return sorted({f for f in out if 0 <= f < top})


def look_at_place(place, light, cfg, small):
    """Ảnh một bối cảnh trống từ bốn góc."""
    import compose
    import places
    from glview import Cam, Stage

    places.use(place, light)
    size = (960, 540)
    stage = Stage(*size, ready(place, cfg['draftBake'] if small else cfg['bake']), ms=4)
    out = os.path.join(ROOT, 'out', 'work', 'ink3d', f'place-{place}')
    os.makedirs(out, exist_ok=True)
    files = []
    for i, (eye, look, fov) in enumerate(
        (
            ((0, -7, 1.4), (0, 3, 1.6), 50),
            ((-5.5, -2.5, 0.6), (3, 3, 1.8), 52),
            ((4.5, -4, 2.8), (-2, 3, 1.2), 50),
            ((0, 4, 1.1), (0, -6, 2.0), 58),
        )
    ):
        files.append(os.path.join(out, f'{i}.jpg'))
        _write(files[-1], compose.frame(stage, Cam(eye, look, fov, 0, *size), compose.state(stage, light, t=20.0), []))
    sheet(files, [f'{place} {light}', '', '', ''], os.path.join(out, 'sheet.jpg'), 960, 2)
    print(f'[ink3d] xem {os.path.join(out, "sheet.jpg")}')
    return 0


def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding='utf-8')
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('scene', nargs='?')
    for flag in ('--check', '--beats', '--draft', '--music', '--silent'):
        p.add_argument(flag, action='store_true')
    for name in ('--place', '--frames', '--work'):
        p.add_argument(name)
    p.add_argument('--light', default='night')
    p.add_argument('--jobs', type=int)
    a = p.parse_args(argv)
    lack = [pip for mod, pip in NEEDS.items() if importlib.util.find_spec(mod) is None]
    if lack:
        print(f'[ink3d] thiếu thư viện Python: python3 -m pip install {" ".join(lack)}', file=sys.stderr)
        return 2
    cfg = config()
    if a.place:
        return look_at_place(a.place, a.light, cfg, a.draft)
    path = os.path.abspath(a.scene or '')
    if not a.scene or not os.path.exists(path):
        print(f'[ink3d] không thấy {a.scene}' if a.scene else __doc__, file=sys.stderr)
        return 2
    by_hand = os.path.isdir(path)
    if not by_hand:
        import check

        bad, notes = check.anime_check().report(path)
        for x in notes:
            print(f'[ink3d] lưu ý: {x}')
        if bad:
            print('\n'.join(f'[ink3d] {x}' for x in bad), file=sys.stderr)
            return 1
        print('[ink3d] file cảnh đạt')
    if a.check:
        return 0
    film = load(path)
    jobs = a.jobs or cfg['jobs'] or os.cpu_count() or 1
    name = os.path.basename(path) if by_hand else os.path.splitext(os.path.basename(path))[0]
    work = os.path.abspath(a.work or os.path.join(ROOT, 'out', 'work', 'ink3d', name))
    os.makedirs(work, exist_ok=True)
    wide = film.format == '16:9'
    small = a.draft or a.beats
    size = tuple((cfg['draftRes'] if small else cfg['res'])[:: -1 if wide else 1])
    folder = ready(film.set, cfg['draftBake'] if small else cfg['bake'])
    if a.beats:
        beats = film.beats()
        files = draw(path, folder, [f for f, _ in beats], os.path.join(work, 'beats'), size, True, jobs)
        sheet(files, [label for _, label in beats], os.path.join(work, 'sheet.jpg'), 480 if wide else 270, 4 if wide else 6)
        if not by_hand:  # cho tools/write-anime3d.mjs biết khung nào thuộc cảnh nào
            rows = [
                {'file': os.path.basename(q), 'label': label, 'shot': film.shot_of(f) + 1}
                for q, (f, label) in zip(files, beats)
            ]
            with open(os.path.join(work, 'beats.json'), 'w', encoding='utf-8') as fh:
                json.dump(rows, fh, ensure_ascii=False)
        print(f'[ink3d] xem {os.path.join(work, "sheet.jpg")}')
        return 0
    if a.frames:
        draw(
            path,
            folder,
            numbers(a.frames, film.frames),
            os.path.join(work, 'draft' if small else 'frames'),
            size,
            small,
            jobs,
            keep=True,
        )
        print(f'[ink3d] xong {os.path.join(work, "draft" if small else "frames")}')
        return 0
    if not shutil.which('ffmpeg'):
        print('[ink3d] thiếu ffmpeg trong PATH', file=sys.stderr)
        return 2
    shown = os.path.join(work, 'draft' if small else 'frames')
    files = draw(path, folder, range(film.frames), shown, size, small, jobs)
    if small:
        strips(files, film, work, wide)
    wav = os.path.join(work, 'sound.wav')
    heard = not a.silent and sound(film, path, wav, a.music)
    out = os.path.join(work, f'{name}{"-draft" if small else ""}.mp4')
    cmd = ['ffmpeg', '-v', 'error', '-y', '-framerate', '24', '-i', os.path.join(shown, '%05d.jpg')]
    cmd += ['-i', wav, '-c:a', 'aac', '-b:a', '256k', '-shortest'] if heard else []
    cmd += [
        '-c:v',
        'libx264',
        '-preset',
        'slow',
        '-crf',
        '20',
        '-maxrate',
        '18M',
        '-bufsize',
        '36M',
        '-vf',
        'scale=out_range=tv:out_color_matrix=bt709,format=yuv420p',
    ]
    cmd += ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709']
    subprocess.run([*cmd, '-movflags', '+faststart', out], check=True)
    print(f'[ink3d] xong {out}')
    if not small:
        return subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'render-check.py'), out], cwd=ROOT).returncode
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
