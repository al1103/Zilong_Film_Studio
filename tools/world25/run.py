#!/usr/bin/env python3
"""run.py CANH.json [--stills | --beats | --draft] — dựng phim "2D trên map 3D" (docs/world25.md).

Dựng cả phim (và --draft) thì file cảnh phải có "brief": brief qua được tools/brief-gate.mjs. Truyện chưa đạt thì chưa dựng
(chủ repo 25/12: "quan trọng là cốt truyện mỗi 1 video"). Chưa có truyện vẫn xem khung được bằng --stills.
--beats   một khung giữa mỗi cảnh, đủ nét, ghép thành sheet.png
--stills  một khung mỗi giây, ghép thành sheet.png để duyệt     --draft  cả phim ở nửa độ phân giải
Ra out/work/world25/<tên>/. Chỉ ra hình không tiếng: chưa phải khuôn giao (chưa có tiếng, .srt, kit, thumbnail).
Mức mặc định ở opuscraft.config.json "world25". Blender: biến BLENDER, PATH, hoặc thư mục cài mặc định của Windows.
"""
import glob
import json
import math
import os
import re
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
MOODS = {'calm', 'blink', 'talk', 'shock', 'worry', 'happy'}
PEOPLE = ('reeve', 'mother', 'child', 'elder', 'healer', 'girl', 'girlcup')
POSES = {**{p: MOODS | {'reach'} for p in PEOPLE}, 'hero': MOODS | {f'{m}-free' for m in MOODS} | {'point', 'rat', 'rat-talk'}, 'cow': {'calm', 'look', 'tail'}}


def config():
    return json.load(open(os.path.join(ROOT, 'opuscraft.config.json'), encoding='utf-8'))['world25']


def blender():
    found = os.environ.get('BLENDER') or shutil.which('blender')
    return found or next(iter(sorted(glob.glob('C:/Program Files/Blender Foundation/*/blender.exe'), reverse=True)), None)


def problems(spec):
    """Lỗi trong file cảnh, trước khi mở Blender."""
    bad = []
    if not re.fullmatch(r'[a-z0-9-]+', str(spec.get('name', ''))):
        bad.append('name: chỉ chữ thường, số, gạch nối')
    if not os.path.exists(os.path.join(HERE, 'sets', f"{spec.get('set')}.py")):
        bad.append(f"set \"{spec.get('set')}\" không có trong tools/world25/sets/")
    if spec.get('light', 'day') not in ('day', 'dusk', 'night'):
        bad.append('light: day | dusk | night')
    for n, s in enumerate(spec.get('shots') or [], 1):
        ids = [a.get('id') for a in s.get('actors', [])]
        if not ids:
            bad.append(f'cảnh {n}: cần ít nhất một nhân vật')
        if len(set(ids)) != len(ids):
            bad.append(f'cảnh {n}: trùng id nhân vật')
        if not s.get('dur', 0) > 0 or 'from' not in s.get('camera', {}):
            bad.append(f'cảnh {n}: cần dur và camera.from')
        if s.get('camera', {}).get('follow') not in [None, *ids]:
            bad.append(f"cảnh {n}: máy quay bám \"{s['camera']['follow']}\" không có trong cảnh")
        for a in s.get('actors', []):
            who = a.get('cast', a.get('id'))
            if who not in POSES:
                bad.append(f'cảnh {n}: chưa có hình "{who}" trong cast.py (có: {", ".join(sorted(POSES))})')
                continue
            for _, mood in a.get('mood', []):
                if mood not in POSES[who]:
                    bad.append(f'cảnh {n}: {who} không có dáng "{mood}"')
    if not spec.get('shots'):
        bad.append('thiếu shots')
    return bad


def story_ready(spec, path):
    if not spec.get('brief'):
        print('[world25] chưa có truyện: thêm "brief" (đường dẫn tới brief đã viết). Chỉ xem khung thì dùng --stills.', file=sys.stderr)
        return False
    brief = os.path.join(os.path.dirname(os.path.abspath(path)), spec['brief'])
    return subprocess.run(['node', os.path.join(ROOT, 'tools', 'brief-gate.mjs'), brief], cwd=ROOT).returncode == 0


def cut_off(log, margin):
    """Nhân vật bị cắt mép: từ các dòng BOX của scene.py. "mayLeave" cho phép đi ra khỏi khung."""
    seen = {}
    for f, shot, who, lo, hi, leave in re.findall(r'^BOX (\d+) (\d+) (\S+) (-?[\d.]+) (-?[\d.]+) ([01])', log, re.M):
        if leave == '0' and (float(lo) < margin or float(hi) > 1 - margin):
            seen.setdefault((shot, who), []).append(int(f))
    return [f'cảnh {s}: {w} bị cắt mép ở khung {v[0]}–{v[-1]}' for (s, w), v in seen.items()]


def main(argv):
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
    args = [a for a in argv[1:] if not a.startswith('--')]
    if len(args) != 1:
        print(__doc__)
        return 2
    spec, cfg = json.load(open(args[0], encoding='utf-8')), config()
    bad = problems(spec)
    if bad:
        print('\n'.join(f'[world25] {b}' for b in bad), file=sys.stderr)
        return 1
    beats, draft = '--beats' in argv, '--draft' in argv
    stills = beats or '--stills' in argv
    if not stills and not story_ready(spec, args[0]):
        return 1
    exe = blender()
    if not exe:
        print('[world25] không thấy Blender: đặt BLENDER=<đường dẫn>', file=sys.stderr)
        return 1
    work = os.path.join(ROOT, 'out', 'work', 'world25', spec['name'])
    frames = os.path.join(work, 'stills' if stills else 'draft' if draft else 'frames')
    shutil.rmtree(frames, ignore_errors=True)
    os.makedirs(frames)
    cast = os.path.join(work, 'cast')
    subprocess.run([sys.executable, os.path.join(HERE, 'cast.py'), cast], check=True)
    fps = spec.get('fps', cfg['fps'])
    total = math.ceil(sum(s['dur'] for s in spec['shots']) * fps - 1e-6)
    w, h = cfg['res'] if beats or not (stills or draft) else [v // 2 for v in cfg['res']]
    if beats:                                         # khung lấy ở 70% cảnh: lúc dáng cuối của cảnh đã hiện
        t, want = 0, []
        for s in spec['shots']:
            want.append(int((t + s['dur'] * .7) * fps))
            t += s['dur']
        jobs = [','.join(map(str, want))]
    elif stills:
        jobs = [','.join(str(f) for f in range(fps // 2, total, fps))]
    else:
        n = max(1, cfg['jobs'])
        jobs = [f'{total * i // n}-{total * (i + 1) // n}' for i in range(n)]
    logs, running = [], []
    for i, want in enumerate(jobs):
        logs.append(os.path.join(work, f'blender-{i}.log'))
        cmd = [exe, '-b', '--factory-startup', '--python-exit-code', '1', '--python', os.path.join(HERE, 'scene.py'), '--',
               os.path.abspath(args[0]), cast, frames, str(w), str(h), str(cfg['samples']), want]
        running.append(subprocess.Popen(cmd, stdout=open(logs[-1], 'w', encoding='utf-8'), stderr=subprocess.STDOUT))
    if any([p.wait() for p in running]):
        print(f'[world25] Blender lỗi, xem {work}/blender-*.log', file=sys.stderr)
        return 1
    log = '\n'.join(open(p, encoding='utf-8', errors='replace').read() for p in logs)
    files = sorted(glob.glob(os.path.join(frames, '*.png')))
    if not stills and len(files) != total:
        print(f'[world25] thiếu khung: {len(files)}/{total}', file=sys.stderr)
        return 1
    if stills:
        cols = min(5 if beats else 6, len(files))
        sheet = Image.new('RGB', (cols * 270, math.ceil(len(files) / cols) * 480))
        for i, f in enumerate(files):
            x, y = i % cols * 270, i // cols * 480
            sheet.paste(Image.open(f).convert('RGB').resize((270, 480)), (x, y))
            if beats:                                  # số cảnh và nhịp của brief
                font = ImageFont.truetype(os.path.join(ROOT, 'tools', 'comic-history', 'fonts', 'Inter-ExtraBold.otf'), 18)
                draw, text = ImageDraw.Draw(sheet), f"{i + 1} · nhịp {spec['shots'][i].get('beat', '?')}"
                draw.rectangle((x, y, x + draw.textlength(text, font=font) + 16, y + 28), fill=(20, 20, 28))
                draw.text((x + 8, y + 4), text, font=font, fill=(255, 255, 255))
        out = os.path.join(work, 'sheet.png')
        sheet.save(out)
    else:
        out = os.path.join(work, f"{spec['name']}{'-draft' if draft else ''}-hinh.mp4")
        subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', os.path.join(frames, '%05d.png'),
                        '-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], check=True)
    print(f'[world25] {out}')
    cuts = cut_off(log, cfg['edge'])
    for c in cuts:
        print(f'[world25] {c}: lùi máy, dời nhân vật, hoặc ghi "mayLeave": true nếu cố ý', file=sys.stderr)
    return 1 if cuts else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
