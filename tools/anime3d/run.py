#!/usr/bin/env python3
"""Dựng cảnh hành động kiểu anime 3D viền đen (docs/anime3d.md). Chạy bằng CPU, không cần Blender hay Remotion.

  python3 tools/anime3d/run.py CANH.json --check            chỉ kiểm file cảnh, vài giây
  python3 tools/anime3d/run.py CANH.json --beats            một khung giữa mỗi cảnh và mỗi cú đòn, ghép thành sheet.jpg
  python3 tools/anime3d/run.py CANH.json --draft            cả phim ở 270x480
  python3 tools/anime3d/run.py CANH.json                    cả phim, cỡ ở opuscraft.config.json "anime3d"
  python3 tools/anime3d/run.py examples/anime3d/danh-nhau-5s   phim viết tay: thư mục có film.py và sound.py

  --music   thêm trống và đàn (chỉ phim viết tay có); mặc định không nhạc, theo luật giao file
  --jobs N  số tiến trình; --work DIR nơi để kết quả, mặc định out/work/anime3d/<tên>/

Ra <tên>.mp4 (tiếng động, không lời). Thoát 1 khi file cảnh sai, 2 khi dùng sai lệnh hoặc thiếu thư viện.
"""

import argparse
import importlib.util
import json
import multiprocessing as mp
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
NEEDS = {'numpy': 'numpy', 'numba': 'numba', 'scipy': 'scipy', 'skimage': 'scikit-image', 'cv2': 'opencv-python-headless'}


def config():
    with open(os.path.join(ROOT, 'opuscraft.config.json'), encoding='utf-8') as f:
        return json.load(f)['anime3d']


def missing():
    return [pip for mod, pip in NEEDS.items() if importlib.util.find_spec(mod) is None]


def _module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load(path):
    """File cảnh JSON hoặc thư mục phim viết tay -> đối tượng phim (render.py nói phim cần có gì)."""
    if os.path.isdir(path):
        return _module(os.path.join(path, 'film.py'), 'anime3d_film').make()
    import director

    with open(path, encoding='utf-8') as f:
        return director.Film(json.load(f))


def _worker_start(path):
    global FILM
    FILM = load(path)


def _worker_frame(job):
    import cv2

    from render import frame

    f, out, size, ssaa = job
    ok, data = cv2.imencode('.png', frame(FILM, f, *size, ssaa)[..., ::-1])
    with open(out, 'wb') as fh:  # không dùng cv2.imwrite: trên Windows nó hỏng với đường dẫn có dấu
        fh.write(data)
    return f


def draw(path, wanted, folder, size, ssaa, jobs):
    """Vẽ các khung `wanted` vào folder/NNNN.png. Dùng 'spawn' để chạy giống nhau trên Windows, macOS và Linux."""
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)
    work = [(f, os.path.join(folder, f'{f:04d}.png'), size, ssaa) for f in wanted]
    t = time.time()
    if jobs <= 1 or len(work) < 3:
        _worker_start(path)
        for w in work:
            _worker_frame(w)
    else:
        with mp.get_context('spawn').Pool(min(jobs, len(work)), _worker_start, (path,)) as pool:
            for n, _ in enumerate(pool.imap_unordered(_worker_frame, work), 1):
                if n % 24 == 0 or n == len(work):
                    print(f'[anime3d] {n}/{len(work)} khung, {time.time() - t:.0f} giây', flush=True)
    return [w[1] for w in work]


def sheet(files, labels, out, width=216, cols=6):
    import cv2
    import numpy as np

    cells = []
    for p, label in zip(files, labels):
        img = cv2.imdecode(np.fromfile(p, np.uint8), 1)
        img = cv2.resize(img, (width, width * img.shape[0] // img.shape[1]), interpolation=cv2.INTER_AREA)
        cv2.putText(img, label, (6, 20), 0, 0.5, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(img, label, (6, 20), 0, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
        cells.append(img)
    cols = min(cols, len(cells))
    while len(cells) % cols:
        cells.append(cells[0] * 0)
    img = np.vstack([np.hstack(cells[k : k + cols]) for k in range(0, len(cells), cols)])
    cv2.imencode('.jpg', img, [1, 90])[1].tofile(out)


def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding='utf-8')
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('scene')
    p.add_argument('--check', action='store_true')
    p.add_argument('--beats', action='store_true')
    p.add_argument('--draft', action='store_true')
    p.add_argument('--music', action='store_true')
    p.add_argument('--jobs', type=int)
    p.add_argument('--work')
    a = p.parse_args(argv)
    path = os.path.abspath(a.scene)
    if not os.path.exists(path):
        print(f'[anime3d] không thấy {a.scene}', file=sys.stderr)
        return 2
    lack = missing()
    if lack:
        print(f'[anime3d] thiếu thư viện Python: python3 -m pip install {" ".join(lack)}', file=sys.stderr)
        return 2
    by_hand = os.path.isdir(path)
    if not by_hand:
        import check

        bad, notes = check.report(path)
        for x in notes:
            print(f'[anime3d] lưu ý: {x}')
        if bad:
            print('\n'.join(f'[anime3d] {x}' for x in bad), file=sys.stderr)
            return 1
        print('[anime3d] file cảnh đạt')
    if a.check:
        return 0
    cfg = config()
    jobs = a.jobs or cfg['jobs'] or os.cpu_count() or 1
    name = os.path.basename(path) if by_hand else os.path.splitext(os.path.basename(path))[0]
    work = os.path.abspath(a.work or os.path.join(ROOT, 'out', 'work', 'anime3d', name))
    os.makedirs(work, exist_ok=True)
    film = load(path)
    wide = getattr(film, 'format', '9:16') == '16:9'
    size, ssaa = (cfg['draftRes'], 1) if a.draft or a.beats else (cfg['res'], cfg['ssaa'])
    if a.beats:
        size = [size[0] * 3 // 2, size[1] * 3 // 2]
    size = tuple(size[::-1] if wide else size)
    if a.beats:
        beats = film.beats() if hasattr(film, 'beats') else [(f, str(f)) for f in range(0, film.frames, 8)]
        files = draw(path, [f for f, _ in beats], os.path.join(work, 'beats'), size, ssaa, jobs)
        sheet(files, [label for _, label in beats], os.path.join(work, 'sheet.jpg'))
        if not by_hand:  # cho tools/write-anime3d.mjs biết khung nào thuộc cảnh nào
            rows = [
                {'file': os.path.basename(p), 'label': label, 'shot': film.shot_of(f) + 1} for p, (f, label) in zip(files, beats)
            ]
            with open(os.path.join(work, 'beats.json'), 'w', encoding='utf-8') as fh:
                json.dump(rows, fh, ensure_ascii=False)
        print(f'[anime3d] xem {os.path.join(work, "sheet.jpg")}')
        return 0
    if not shutil.which('ffmpeg'):
        print('[anime3d] thiếu ffmpeg trong PATH', file=sys.stderr)
        return 2
    folder = os.path.join(work, 'draft' if a.draft else 'frames')
    draw(path, range(film.frames), folder, size, ssaa, jobs)
    import sound

    mixer = sound.Mixer(film.frames / 24)
    if by_hand:
        _module(os.path.join(path, 'sound.py'), 'anime3d_sound').mix(mixer, a.music)
    else:
        film.sound(mixer)
    wav = os.path.join(work, 'sound.wav')
    mixer.save(wav)
    out = os.path.join(work, f'{name}{"-draft" if a.draft else ""}.mp4')
    cmd = ['ffmpeg', '-v', 'error', '-y', '-framerate', '24', '-i', os.path.join(folder, '%04d.png'), '-i', wav]
    cmd += ['-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k']
    subprocess.run([*cmd, '-shortest', '-movflags', '+faststart', out], check=True)
    print(f'[anime3d] xong {out}')
    if not a.draft:
        return subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'render-check.py'), out], cwd=ROOT).returncode
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
