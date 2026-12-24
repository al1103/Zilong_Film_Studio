#!/usr/bin/env python3
"""Builds a 3D scene film with the owner's puppet (docs/scene3d.md).

    python3 tools/scene3d/run.py examples/scene3d/cai-bong-den-muon --sheet walker.png [--draft] [--stills]

  --sheet PNG | --parts DIR   the puppet sheet, or its already cut pieces (env WALKER_SHEET / WALKER_PARTS)
  --draft                     960x540 and few samples, to check the picture first
  --stills                    only the middle frame of every shot, as PNG (look at them before the long render)
  --work DIR                  default out/work/scene3d/<film>[-draft]

With <film>/brief.json the story gate (tools/brief-gate.mjs) runs first. Without one the output is a test
(*-thu.mp4) and is not to be delivered. Every finished mp4 goes through tools/render-check.py.
Needs numpy, pillow, scipy, ffmpeg, and Blender (env BLENDER, `blender` on PATH, or the bpy module).
"""
import argparse
import glob
import hashlib
import importlib.util
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.append(os.path.join(HERE, '..', 'comic-history'))  # after HERE: it has its own modules
import base as B  # noqa: E402


def blender_command():
    exe = os.environ.get('BLENDER') or shutil.which('blender')
    if exe:
        return [exe, '-b', '--factory-startup', '--python-exit-code', '1', '--python', os.path.join(HERE, 'render.py'), '--']
    if importlib.util.find_spec('bpy'):
        return [sys.executable, os.path.join(HERE, 'render.py')]
    raise SystemExit('[scene3d] không thấy Blender: đặt BLENDER=/đường/dẫn/blender hoặc pip install bpy')


def fingerprint(film, parts, draft):
    """Changes when anything the renders depend on changes."""
    h = hashlib.sha256(str(draft).encode())
    files = [os.path.join(film, 'story.py'), os.path.join(film, 'set.py')]
    files += [os.path.join(HERE, f) for f in ('base.py', 'blocks.py', 'render.py', 'sprites.py')]
    files += sorted(glob.glob(os.path.join(parts, '*.png'))) + [os.path.join(parts, 'rig.json')]
    for p in files:
        with open(p, 'rb') as f:
            h.update(f.read())
    return h.hexdigest()


def drop_stale(work, key):
    mark = os.path.join(work, 'key.txt')
    old = open(mark).read() if os.path.exists(mark) else ''
    if old != key:
        for p in glob.glob(os.path.join(work, 'plates', '*.png')) + glob.glob(os.path.join(work, 'render', '*.png')):
            os.remove(p)
        with open(mark, 'w') as f:
            f.write(key)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('film')
    p.add_argument('--sheet', default=os.environ.get('WALKER_SHEET'))
    p.add_argument('--parts', default=os.environ.get('WALKER_PARTS'))
    p.add_argument('--work')
    p.add_argument('--draft', action='store_true')
    p.add_argument('--stills', action='store_true')
    a = p.parse_args(argv)
    film = os.path.abspath(a.film)
    name = os.path.basename(film)
    work = os.path.abspath(a.work or os.path.join(ROOT, 'out', 'work', 'scene3d', name + ('-draft' if a.draft else '')))
    os.makedirs(work, exist_ok=True)

    brief = os.path.join(film, 'brief.json')
    if os.path.exists(brief):
        subprocess.run(['node', os.path.join(ROOT, 'tools', 'brief-gate.mjs'), brief], check=True)

    parts = a.parts
    if not parts:
        if not a.sheet:
            raise SystemExit('[scene3d] cần tờ nhân vật: --sheet <png> hoặc --parts <thư mục đã cắt>')
        import sheetwalker
        parts = os.path.join(work, 'parts')
        sheetwalker.cut(a.sheet, parts)

    from synth import make as make_audio
    from bake import bake
    from compose import Composer

    story = B.module(film, 'story')
    drop_stale(work, fingerprint(film, parts, a.draft))
    print('[scene3d] sprite:', bake(film, parts, work))
    render = blender_command() + ['--film', film, '--work', work] + (['--draft'] if a.draft else [])
    subprocess.run(render + ['--mode', 'plates'], check=True, stdout=subprocess.DEVNULL)
    composer = Composer(story, work, (960, 540) if a.draft else (1920, 1080))
    total = B.frame_count(story)

    if a.stills:
        os.makedirs(os.path.join(work, 'stills'), exist_ok=True)
        for n, shot in enumerate(story.SHOTS):
            i = int(sum(shot['t']) / 2 * B.FPS)
            if B.is_full(story, i / B.FPS):
                continue                              # seen in the draft render
            composer.frame(i).save(os.path.join(work, 'stills', f'{n:02d}.png'))
        print('[scene3d] xem khung trong', os.path.join(work, 'stills'))
        return 0

    subprocess.run(render + ['--mode', 'frames'], check=True, stdout=subprocess.DEVNULL)
    out = os.path.join(work, 'frames')
    os.makedirs(out, exist_ok=True)
    for i in range(total):
        composer.frame(i).save(os.path.join(out, f'{i:04d}.jpg'), quality=94)

    stem = os.path.join(work, name + ('-no-voice' if os.path.exists(brief) else '-thu'))
    wav = os.path.join(work, 'sfx.wav')
    make_audio(film, wav, stem + '.srt')
    trim = getattr(story, 'TRIM', 0.0)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(B.FPS), '-start_number', str(int(trim * B.FPS)),
                    '-i', os.path.join(out, '%04d.jpg'), '-ss', str(trim), '-i', wav, '-c:v', 'libx264',
                    '-preset', 'slow', '-crf', '19', '-pix_fmt', 'yuv420p', '-af', 'loudnorm=I=-18:TP=-1.5:LRA=11',
                    '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart',
                    stem + '.mp4'], check=True)
    print('[scene3d]', stem + '.mp4')
    check = [sys.executable, os.path.join(ROOT, 'tools', 'render-check.py'), stem + '.mp4']
    if os.path.exists(brief):
        check += ['--brief', brief]
    else:
        print('[scene3d] BẢN THỬ: chưa có brief.json nên chưa qua cổng cốt truyện, không được giao')
    return subprocess.run(check).returncode


if __name__ == '__main__':
    sys.exit(main())
