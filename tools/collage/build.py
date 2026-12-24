#!/usr/bin/env python3
"""build.py — phim cắt giấy dán (comic.look "collage") từ brief lịch sử. Chi tiết: docs/collage.md.

  python3 tools/collage/build.py assets  BRIEF.json [--assets DIR]          liệt kê ảnh còn thiếu + prompt (thoát 1)
  python3 tools/collage/build.py prepare BRIEF.json WORK [--assets DIR]     cắt ảnh, ghi WORK/web + WORK/timeline.json
  python3 tools/collage/build.py captions WORK                              in phụ đề lên WORK/frames -> WORK/final

Engine giấy 3D và bộ cắt ảnh là của skill paper-collage-film (@Aygramm_), không nằm trong repo: đặt ở
$COLLAGE_SKILL_DIR, ~/.claude/skills/paper-collage-film hoặc /mnt/project-files/opuscraft/skills/paper-collage-film.
"""
import json
import math
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
W, H, FPS = 1080, 1920, 30
WPM = 185                       # giọng chủ repo, cùng mức với retention-rules.json "stage"
CAM_FAR, CAM_NEAR = 13.0, 11.7  # khoảng cách máy quay đầu và cuối một nhịp
# Real camera angles (the collage is a 3D set): degrees to the side, degrees up. Owner 24/12 "góc cam các kiểu thì sao".
ANGLES = {'level': (0, 0), 'low': (0, -22), 'high': (0, 24), 'left': (-24, 0), 'right': (24, 0)}
# One per beat, in turn: (angle it starts at, angle it ends at, push in or pull out). Left to right circles the set.
MOVES = [('left', 'right', 'push'), ('high', 'high', 'pull'), ('right', 'left', 'push'), ('low', 'low', 'push')]
LOOK_Z = 0.6                    # an angled camera looks between the pictures and the words, so neither slides off frame
ROLL = 3                        # degrees: the set tips on the turn of the story
CAM_CLOSE = 11.2                # where a push ends (and a pull starts) on an angled shot
DIVE = 14.0                     # cảnh sau cú xé nằm sau bức tường chừng này
CAPTION_PX, CAPTION_Y = 66, 0.75
# Quality limits checked before anything is drawn (owner 23/12: "lần sau render phải tốt luôn từ khâu đầu")
LONG_SIDE = 900                 # pixels: a smaller picture prints soft
MAX_GAP = 3.0                   # seconds without anything new on screen
MAX_BEAT_WORDS = 30             # longer than about 10 s: split the beat
LENGTH = (43, 65)               # seconds, the history Short rule (docs/rules/lich-su.md)
CUT_EVERY, CUT_D = 2.6, 7.0     # a close cut lands when nothing else has for this long
WORD_Y = 2.35
IMAGE_EXT = ('.png', '.jpg', '.jpeg', '.webp')
STYLE_END = ('Black-and-white press photograph of the period, glass-plate camera: slightly soft focus, visible grain, '
             'strong contrast, flat daylight. No text, no border, no colour, no flag or political symbol. '
             'Faces are invented and recognisable as nobody.')


def q(t):
    """Round to the 15 fps stop-motion clock, so a scene switch lands exactly under its paper wipe."""
    return round(t * 15) / 15


def beat_seconds(beat):
    words = len((beat.get('narration') or '').split())
    return q(max(2.8, words * 60 / WPM + 0.3))


def caption_chunks(text, most=4):
    """2-4 words a line, cut at punctuation."""
    out, line = [], []
    for word in text.split():
        line.append(word)
        if len(line) >= most or (len(line) >= 2 and re.search(r'[.!?,;:]$', word)):
            out.append(' '.join(line))
            line = []
    if line:
        if len(line) == 1 and out:
            out[-1] += ' ' + line[0]
        else:
            out.append(line[0] if len(line) == 1 else ' '.join(line))
    return out


def beat_word(beat):
    """The ransom-note word of a beat: collage.word, else its stamp or number, else a short title."""
    own = beat.get('collage', {})
    if 'word' in own:
        return (own['word'] or '').upper()
    for kind in ('stamp', 'number'):
        for event in beat.get('events', []):
            if event.get('do') == kind and 0 < len(str(event.get('text') or '')) <= 14:
                return str(event['text']).upper()
    title = beat.get('title') or ''
    return title.upper() if 0 < len(title) <= 14 else ''


def word_lines(text):
    """[(line, letter height)] for at most 3.3 world units; long phrases take two lines."""
    words = text.split()
    lines = [text]
    if len(text.replace(' ', '')) > 7 and len(words) > 1:
        cut = min(range(1, len(words)), key=lambda i: abs(len(' '.join(words[:i])) - len(' '.join(words[i:]))))
        lines = [' '.join(words[:cut]), ' '.join(words[cut:])]
    out = []
    for line in lines:
        letters = line.replace(' ', '')
        out.append((letters, round(min(0.82, 3.3 / (len(letters) * 0.9)), 3)))
    return out


def beat_pieces(beat, index):
    """Pictures of a beat: collage.pieces, else one picture "beat-N" described by visualContext."""
    own = beat.get('collage', {})
    if own.get('tear'):
        return [{'image': own['tear'], 'as': 'tear'}] + own.get('pieces', [])
    return own.get('pieces') or [{'image': f'beat-{index + 1}'}]


def image_spec(brief, image):
    return (brief.get('collage', {}).get('images') or {}).get(image, {})


def find_image(assets, brief, image, mask=False):
    name = image_spec(brief, image).get('mask' if mask else 'file')
    names = [name] if name else [f'{image}{".mask" if mask else ""}{ext}' for ext in IMAGE_EXT]
    for n in names:
        p = os.path.join(assets, n)
        if os.path.isfile(p):
            return p
    return None


def prompt_for(brief, beat, image):
    spec = image_spec(brief, image)
    if spec.get('prompt'):
        return spec['prompt']
    seen = beat.get('visualContext', {})
    what = '. '.join(x.strip().rstrip('.') for x in (seen.get('composition'), seen.get('action')) if x)
    what = what or beat.get('narration', '')
    place = brief.get('collage', {}).get('when') or ''
    return f'{what}. {place + ". " if place else ""}{STYLE_END}'


def missing_images(brief, assets):
    out, seen = [], set()
    for i, beat in enumerate(brief['beats']):
        for piece in beat_pieces(beat, i):
            image = piece['image']
            if image in seen:
                continue
            seen.add(image)
            if not find_image(assets, brief, image):
                out.append({'beat': i + 1, 'file': image_spec(brief, image).get('file') or f'{image}.png',
                            'prompt': prompt_for(brief, beat, image)})
            if piece.get('as') == 'tear' and not find_image(assets, brief, image, mask=True):
                out.append({'beat': i + 1, 'file': image_spec(brief, image).get('mask') or f'{image}.mask.png',
                            'prompt': 'Mặt nạ của ảnh trên: phần bị xé ra màu trắng, còn lại màu đen, cùng kích thước.'})
    return out


def place_letters(widths, height, most=3.3):
    """(x of each letter's centre, letter height): side by side with a small overlap, shrunk to fit."""
    total = sum(widths) - 0.06 * height * (len(widths) - 1)
    k = min(1.0, most / total)
    x, out = -total * k / 2, []
    for w in widths:
        out.append(round(x + w * k / 2, 3))
        x += (w - 0.06 * height) * k
    return out, round(height * k, 3)


def camera_move(beat, i, last, straight):
    """(start angle, end angle, 'push'|'pull') of a beat. collage.angle: a name or [from, to] overrides. A torn
    picture, and the set reached through it, stay level: the camera has to fly straight through the hole."""
    if straight:
        return 'level', 'level', 'push'
    own = beat.get('collage', {}).get('angle')
    a, b, move = ('low', 'low', 'push') if i == 0 else MOVES[(i - 1) % len(MOVES)]
    if i and i == last:
        a, b, move = 'high', 'level', 'pull'
    if own:
        a, b = (own, own) if isinstance(own, str) else own
    return a, b, move


def viewpoint(angle, dist, tx, ty, z):
    """Camera keyframe values (position, point looked at, depth to it) seen from `angle` at `dist`."""
    side, up = (math.radians(v) for v in angle)
    depth = dist * math.cos(side) * math.cos(up)
    return [round(v, 3) for v in (tx + dist * math.sin(side) * math.cos(up), ty + dist * math.sin(up), z + depth, tx, ty, depth)]


def plan(brief, aspects=None):
    """Timing and layout of the whole film. aspects: image id -> width/height (1.0 when unknown)."""
    aspects = aspects or {}
    beats = brief['beats']
    scenes, captions, camera, wipes, sounds, hits, starts = [], [], [], [], [], [], []
    t, z, after_dive, smallest = 0.0, 0.0, False, CAPTION_PX
    changes = []                                    # every moment something new is on screen
    for i, beat in enumerate(beats):
        own = beat.get('collage', {})
        dur = beat_seconds(beat)
        if own.get('tear'):
            dur = max(dur, q(5.4))
        start, end = t, q(t + dur)
        t = end
        starts.append(start)
        side = 1 if i % 2 else -1
        scene = {'start': start, 'end': end, 'z': z, 'items': [], 'words': [], 'scraps': [], 'tear': None,
                 'wall': ['#1b1817', '#3b100e', '#2a241c'][i % 3],
                 'crowd': None, 'from': -9 if i == 0 else start, 'to': 999 if i == len(beats) - 1 else end}
        if after_dive:
            scene['from'] = q(start - 1.2)
        dive = bool(own.get('tear')) and i < len(beats) - 1
        pieces = beat_pieces(beat, i)
        tear_at = None
        others = [p for p in pieces if p.get('as') != 'tear']
        if pieces[0].get('as') == 'tear':
            tear_at = q(start + max(0.6, dur * 0.3))
            aspect = aspects.get(pieces[0]['image'], 0.75)
            height = min(3.2, 2.8 / aspect)
            scene['tear'] = {'h': round(height, 3), 'w': round(height * aspect, 3), 'at': tear_at}
            sounds += [['rip', q(tear_at + d)] for d in (0, 0.3, 0.45, 0.78)]
            sounds.append(['boom', q(tear_at + 1.6)])
            hits += [[tear_at, 0.03], [q(tear_at + 1.6), 0.03]]
        slots = [(0.0, 0.25, 3.35, 3.15, 0.2), (0.95, -0.45, 1.55, 1.7, 0.7), (-0.95, -0.5, 1.5, 1.6, 0.95)]
        if tear_at is not None:
            slots = slots[1:]
        for k, piece in enumerate(others[:len(slots)]):
            x, y, max_h, max_w, depth = slots[k]
            aspect = aspects.get(piece['image'], 1.0)
            height = round(min(max_h, max_w / aspect), 3)
            at = q(start + (0.1 if k == 0 else dur * (0.3 + 0.25 * k)))
            if tear_at is not None:
                at = q(tear_at + 1.7 + 0.35 * k)
            kin = 'none' if (i == 0 or after_dive) and k == 0 else ['fold', 'slap', 'up'][(i + k) % 3]
            scene['items'].append({'file': piece['image'] + '.png', 'h': height, 'x': x, 'y': y - (height / 2 if kin == 'fold' else 0),
                                   'z': depth, 'r': round(0.035 * side * (1 if k == 0 else -2), 3), 'in': -9 if kin == 'none' else at,
                                   'kin': kin, 'pivot': 'bottom' if kin == 'fold' else None, 'd': 0.34 if kin == 'fold' else 0.2})
            if kin != 'none':
                sounds.append(['slap' if kin == 'slap' else 'flick', q(at + 0.17)])
        if tear_at is None and len(others) == 1:
            at = q(start + dur * 0.58)
            scene['items'].append({'file': others[0]['image'] + '_close.png', 'h': 1.4, 'x': 0.95 * side, 'y': -0.5, 'z': 0.8,
                                   'r': round(-0.07 * side, 3), 'in': at, 'kin': 'slap', 'pivot': None, 'd': 0.2})
            sounds.append(['slap', q(at + 0.17)])
        text = beat_word(beat)
        if text:
            at = q(start + (dur * 0.35 if i else 0.15))
            y = WORD_Y
            if tear_at is not None:
                at, y = q(tear_at + 1.35), -0.45
            for n, (letters, height) in enumerate(word_lines(text)):
                smallest = min(smallest, height / (CAM_FAR * 0.5735) * H * 0.7)
                scene['words'].append({'pre': f'w{i}l{n}_', 'text': letters, 'h': height, 'z': 1.0,
                                       'y': round(y - n * height * 1.05, 3),
                                       't0': q(at + 0.2 * n), 'out': q(end - 0.6) if dive else 999})
                sounds += [['slap', q(at + 0.2 * n + 0.07 * c + 0.15)] for c in range(min(len(letters), 6))]
        if own.get('crowd'):
            scene['crowd'] = {'leave': q((tear_at - 0.7) if tear_at is not None else start + dur * 0.75)}
        ring = [(-1.75, 2.95, 2.6), (1.8, 3.15, 2.5), (-2.0, 1.0, 2.0), (2.0, 0.85, 2.1), (-1.9, -1.2, 2.4),
                (1.9, -1.6, 2.5), (-1.0, -2.9, 2.8), (1.3, -2.75, 2.7), (0.1, 4.0, 3.0), (0.0, -3.8, 3.2)]
        backs = ['paper0', 'red', 'black', 'paper1', 'red', 'paper2', 'black', 'cream', 'paper3', 'black']
        for n, (x, y, width) in enumerate(ring):
            x += ((n * 13 + i * 7) % 5 - 2) * 0.09
            y += ((n * 11 + i * 3) % 7 - 3) * 0.12
            depth = 0.06 + 0.012 * ((n * 7 + i) % 9)
            if tear_at is not None:                     # round a torn picture every scrap stays behind its sheet
                depth = -0.04 + 0.006 * (n % 9)
            scene['scraps'].append({'file': backs[(n + i * 3) % len(backs)] + '.png', 'w': width, 'x': x, 'y': y,
                                    'z': round(depth, 3), 'r': round(0.11 * (((n * 5 + i * 2) % 5) - 2) / 2, 3)})
        for n, (x, y, width) in enumerate([(-0.6, 1.3, 3.6), (0.7, -0.4, 3.7), (-0.5, -2.0, 3.6)] if tear_at is None else []):   # behind the picture, never behind a hole
            scene['scraps'].append({'file': ['black', f'paper{i % 4}', 'red'][(n + i) % 3] + '.png', 'w': width, 'x': x, 'y': y,
                                    'z': -0.02 - 0.005 * n, 'r': round(0.07 * (n - 1) * side, 3)})
        scenes.append(scene)
        drift = 0.22 * side
        hold = q(end - 0.9) if dive else end - 0.002
        first, last, move = camera_move(beat, i, len(beats) - 1, bool(own.get('tear')) or after_dive)
        scene['camera'] = [first, last, move]
        if beat.get('role') == 'twist' and not own.get('tear') and not after_dive:
            scene['roll'] = ROLL
        # a push ends much closer than it starts, a pull the other way; level shots by a torn picture stay as they were
        near, far = (CAM_FAR, CAM_NEAR) if first == 'level' == last else (CAM_FAR, CAM_CLOSE) if move == 'push' else (CAM_CLOSE, CAM_FAR)

        def pose(at, z=z, start=start, hold=hold, drift=drift, a=ANGLES[first], b=ANGLES[last], near=near, far=far):
            k = (at - start) / max(0.001, hold - start)
            angle = [a[n] + (b[n] - a[n]) * k for n in (0, 1)]
            look = LOOK_Z if any(angle) else 0
            x, y, depth_z, _, _, depth = viewpoint(angle, near + (far - near) * k - look, 0, 0, z + look)
            x += drift + (-drift * 1.4) * k
            return [round(at, 4), round(x, 3), round(y - 0.05 + 0.1 * k, 3), depth_z, 0, 0, depth, 'lin']

        busy = (tear_at - 0.3, tear_at + 2.6) if tear_at is not None else None
        events = sorted({start, hold} | {max(start, c['in']) for c in scene['items']} | {w['t0'] for w in scene['words']}
                        | ({tear_at, q(tear_at + 1.6)} if tear_at is not None else set()))
        cuts = []
        for a, b in zip(events, events[1:] + [hold]):
            while b - a > MAX_GAP - 0.2:
                at = q(a + min(CUT_EVERY, (b - a) / 2))
                until = q(min(b, at + 1.6))
                if not (busy and busy[0] < at < busy[1]):
                    cuts.append((at, until))
                a = until
        camera.append(pose(start))
        for n, (at, until) in enumerate(cuts):
            x = 0.3 if (i + n) % 2 else -0.3
            half = 1 / (2 * FPS)                        # cut between two frames, or motion blur shows both
            # a close cut is seen from somewhere else than the shot it interrupts
            close = ANGLES['level' if after_dive or own.get('tear') else 'low' if first != 'low' else 'right' if x > 0 else 'left']
            camera.append(pose(at - half - 0.0005))
            camera.append([round(at - half + 0.0005, 4), *viewpoint(close, CUT_D, x, -0.1, z), 'lin'])
            camera.append([round(until - half - 0.0005, 4), *viewpoint(close, CUT_D * 0.94, x * 0.8, -0.1, z), 'lin'])
            camera.append([round(until - half + 0.0005, 4)] + pose(until - half + 0.0005)[1:])
            sounds.append(['flick', at])
        camera.append(pose(hold))
        changes += [start, *(c['in'] for c in scene['items'] if c['in'] > 0), *(w['t0'] for w in scene['words']),
                    *(x for cut in cuts for x in cut)]
        if tear_at is not None:
            changes += [tear_at, q(tear_at + 0.8), q(tear_at + 1.6)]
        if dive:
            changes.append(hold)
        chunks = caption_chunks(beat.get('narration') or '')
        total = sum(len(c.split()) for c in chunks) or 1
        at = start
        for chunk in chunks:
            stop = at + (end - start) * len(chunk.split()) / total
            captions.append([round(at, 3), round(stop, 3), chunk])
            at = stop
        if dive:
            z -= DIVE
            sounds.append(['whoosh', q(end - 0.5)])
        elif i < len(beats) - 1:
            wipes.append({'file': ['wipe_red.png', 'wipe_cream.png', 'wipe_black.png'][i % 3], 't': end, 'z': round(z + 5.5, 3)})
            sounds.append(['whoosh', q(end - 0.05)])
        after_dive = dive
    return {'fps': FPS, 'end': t, 'scenes': scenes, 'camera': camera, 'wipes': wipes, 'hits': hits, 'beats': starts,
            'captions': captions, 'sounds': sorted(sounds, key=lambda s: s[1]), 'smallestTextPx': round(smallest),
            'changes': sorted({round(c, 3) for c in changes} | {0.0})}


def plan_problems(brief, film):
    """What would make the film weak, found from the brief alone, before any picture is made."""
    out = []
    if not LENGTH[0] <= film['end'] <= LENGTH[1]:
        out.append(f'Phim dài {film["end"]:.0f}s; video lịch sử cần {LENGTH[0]}–{LENGTH[1]}s.')
    marks = film['changes'] + [film['end']]
    for a, b in zip(marks, marks[1:]):
        if b - a > MAX_GAP:
            out.append(f'Từ {a:.1f}s tới {b:.1f}s không có gì mới ({b - a:.1f}s, tối đa {MAX_GAP:.0f}s).')
    for i, beat in enumerate(brief['beats']):
        words = len((beat.get('narration') or '').split())
        if words > MAX_BEAT_WORDS:
            out.append(f'Nhịp {i + 1} dài {words} từ (tối đa {MAX_BEAT_WORDS}): tách làm hai, mỗi nhịp một hình.')
        word = beat.get('collage', {}).get('word') or ''
        if len(word) > 14:
            out.append(f'Nhịp {i + 1}: chữ cắt dán "{word}" dài quá 14 ký tự.')
    if not beat_word(brief['beats'][0]):
        out.append('Nhịp 1 chưa có chữ cắt dán: khung đầu cần 1–2 từ to (collage.word).')
    if sum(1 for b in brief['beats'] if b.get('collage', {}).get('tear')) > 1:
        out.append('Chỉ một nhịp được xé hình.')
    mains = [beat_pieces(b, i)[0]['image'] for i, b in enumerate(brief['beats'])]
    for image in sorted({m for m in mains if mains.count(m) > 1}):
        out.append(f'Ảnh "{image}" làm hình chính ở nhiều nhịp: mỗi nhịp một hình riêng.')
    return out


def picture_problems(brief, assets):
    """Pictures that would print badly, found before the render."""
    from PIL import Image, ImageFilter, ImageStat
    out, seen = [], set()
    for i, beat in enumerate(brief['beats']):
        for piece in beat_pieces(beat, i):
            path = find_image(assets, brief, piece['image'])
            if not path or path in seen:
                continue
            seen.add(path)
            with Image.open(path) as im:
                long_side = max(im.size)
                grey = im.convert('L')
                grey.thumbnail((600, 600))
                detail = ImageStat.Stat(grey.filter(ImageFilter.FIND_EDGES).crop((2, 2, grey.width - 2, grey.height - 2))).stddev[0]
            name = os.path.basename(path)
            if long_side < LONG_SIDE:
                out.append(f'{name}: cạnh dài {long_side}px (cần ≥ {LONG_SIDE}px), in ra sẽ mờ.')
            elif detail < 9:
                out.append(f'{name}: ảnh quá mờ hoặc phẳng (độ nét {detail:.0f}, cần ≥ 9).')
    return out


def gate(label, problems, soft=False):
    if not problems:
        print(f'[collage] {label}: đạt')
        return True
    print(f'[collage] {label}: {"CẢNH BÁO" if soft else "TRƯỢT"}', file=sys.stderr)
    for p in problems:
        print(f'  - {p}', file=sys.stderr)
    return soft


# ---------- prepare (needs the skill, numpy, opencv, scipy, Pillow)
def skill_dir():
    for d in (os.environ.get('COLLAGE_SKILL_DIR'), os.path.expanduser('~/.claude/skills/paper-collage-film'),
              '/mnt/project-files/opuscraft/skills/paper-collage-film'):
        if d and os.path.isfile(os.path.join(d, 'template', 'web', 'engine.js')):
            return d
    sys.exit('[collage] không thấy skill paper-collage-film. Giải nén paper-collage-film.zip vào '
             '~/.claude/skills/paper-collage-film hoặc đặt COLLAGE_SKILL_DIR.')


def assets_dir(brief_path, brief, given=None):
    if given or os.environ.get('COLLAGE_ASSETS'):
        return given or os.environ['COLLAGE_ASSETS']
    beside = os.path.join(os.path.dirname(os.path.abspath(brief_path)), f'{brief["name"]}-assets')
    shared = os.path.join('/mnt/project-files/opuscraft/collage-assets', brief['name'])
    return shared if not os.path.isdir(beside) and os.path.isdir(shared) else beside


def newsprint(collage, name, seed):
    """A torn page of grey column lines: texture for the background, with no invented words."""
    import numpy as np
    r = np.random.default_rng(seed)
    w, h = 1000, 760
    page = np.full((h, w), 118.0, np.float32)
    page[40:110, 60:int(w * r.uniform(0.6, 0.9))] = 38
    page[135:150, 60:w - 60] = 56
    for x in range(60, w - 250, 225):
        y = 185
        while y < h - 40:
            if r.random() < 0.08:
                box = int(r.uniform(90, 170))
                page[y:min(y + box, h - 40), x:x + 195] = 88 + collage.noise(min(box, h - 40 - y), 195, (40, 8), seed + y) * 36
                y += box + 14
                continue
            page[y:y + 7, x:x + int(195 * r.uniform(0.55, 1.0))] = 70
            y += 17
    collage.torn(np.clip(page, 0, 255).astype(np.uint8), name, size=1000, seed=seed, gam=1.0)


def prepare(brief_path, work, assets=None):
    brief = json.load(open(brief_path, encoding='utf-8'))
    assets = assets_dir(brief_path, brief, assets)
    if not gate('cổng dàn cảnh', plan_problems(brief, plan(brief))):
        return 1
    gaps = missing_images(brief, assets)
    if gaps:
        report_missing(brief, assets, gaps, work)
        return 1
    if not gate('cổng ảnh nguồn', picture_problems(brief, assets), soft=os.environ.get('COLLAGE_ALLOW_SMALL') == '1'):
        return 1
    skill = skill_dir()
    web = os.path.join(work, 'web')
    tex = os.path.join(web, 'tex')
    shutil.rmtree(web, ignore_errors=True)
    os.makedirs(tex)
    for f in ('engine.js', 'index.html', 'three.module.js'):
        shutil.copy(os.path.join(skill, 'template', 'web', f), web)
    for f in os.listdir(os.path.join(skill, 'assets', 'people')):
        shutil.copy(os.path.join(skill, 'assets', 'people', f), tex)
    shutil.copy(os.path.join(skill, 'assets', 'hand.png'), tex)
    shutil.copy(os.path.join(HERE, 'film.js'), web)
    sys.path.insert(0, os.path.join(skill, 'template', 'scripts'))
    import numpy as np
    from PIL import Image
    import collage
    collage.T = tex + os.sep
    collage.base()
    for n in range(4):
        newsprint(collage, f'paper{n}', 11 + n)
    for n, (name, colour) in enumerate((('wipe_red', (196, 28, 24)), ('wipe_cream', (228, 220, 202)), ('wipe_black', (30, 27, 26)))):
        sheet = collage.flat(colour, 1500, 900, 60 + n, 9)
        for y in range(110, 1420, 26):                       # column lines: a page going past, not a blank flash
            for x0 in (80, 350, 620):
                sheet[y:y + 9, x0:x0 + 200 - (y * 7 + x0) % 60] *= 0.45
        sheet[60:90, 80:820] *= 0.3
        collage.torn(sheet, name, size=1500, seed=60 + n, colour=True)
    aspects, done = {}, set()
    for i, beat in enumerate(brief['beats']):
        for piece in beat_pieces(beat, i):
            image, how = piece['image'], piece.get('as')
            if image in done:
                continue
            done.add(image)
            src = find_image(assets, brief, image)
            im = Image.open(src)
            if how == 'tear':
                mask = find_image(assets, brief, image, mask=True)
                height = min(1800, max(900, im.height * 2))
                collage.tear_set(src, mask, height=height, smooth=max(21, height // 36 | 1), boost=1.0)
                aspects[image] = im.width / im.height
                continue
            clear = im.mode in ('RGBA', 'LA') and im.getchannel('A').getextrema()[0] < 100
            how = how or ('cutout' if clear else 'panel')
            if how == 'cutout':
                collage.cutout(src, image, 1500)
            elif how == 'torn':
                collage.torn(src, image)
            else:
                collage.panel(src, image, box=piece.get('box'))
            box = piece.get('close') or (0.2, 0.08, 0.8, 0.62)
            collage.panel(src, image + '_close', height=900, box=box, oval=True)
            with Image.open(os.path.join(tex, image + '.png')) as made:
                aspects[image] = made.width / made.height
    film = plan(brief, aspects)
    for scene in film['scenes']:
        for word in scene['words']:
            text = word.pop('text')
            collage.word(text, word['pre'])
            widths = []
            for n in range(len(text)):
                with Image.open(os.path.join(tex, f'{word["pre"]}{n}.png')) as letter:
                    widths.append(word['h'] * letter.width / letter.height)
            word['x'], word['h'] = place_letters(widths, word['h'])
    json.dump(film, open(os.path.join(web, 'plan.json'), 'w'), indent=1)
    timeline = {'captions': film['captions'], 'beats': film['beats'], 'end': film['end'], 'look': 'paper', 'sounds': film['sounds'],
                'music': {'source': 'original foley and sound effects, made in code (tools/collage/audio.py); no music'},
                'layout': {'smallestTextPx': film['smallestTextPx'], 'issues': []}}
    json.dump(timeline, open(os.path.join(work, 'timeline.json'), 'w'), indent=1)
    print(f'[collage] {len(film["scenes"])} cảnh, {film["end"]:.1f}s, ảnh từ {assets}')
    return 0


def report_missing(brief, assets, gaps, work=None):
    lines = [f'# Ảnh còn thiếu cho "{brief.get("title", brief["name"])}"', '',
             f'Đặt vào: `{assets}`. Ưu tiên ảnh tư liệu thật có giấy phép (ghi source, licence trong brief.collage.images);',
             'ảnh tư liệu không có thì dán prompt vào app vẽ. Người cắt rời thì xuất PNG nền trong suốt.', '']
    for g in gaps:
        lines += [f'## {g["file"]} (nhịp {g["beat"]})', '', '```', g['prompt'], '```', '']
    text = '\n'.join(lines)
    print(text)
    if work:
        os.makedirs(work, exist_ok=True)
        open(os.path.join(work, 'prompts.md'), 'w', encoding='utf-8').write(text)
    print(f'[collage] thiếu {len(gaps)} ảnh: chưa dựng (luật "cần ảnh thì đưa prompt trước, render sau").', file=sys.stderr)


def captions(work):
    from PIL import Image, ImageDraw, ImageFont
    timeline = json.load(open(os.path.join(work, 'timeline.json')))
    src, dst = os.path.join(work, 'frames'), os.path.join(work, 'final')
    shutil.rmtree(dst, ignore_errors=True)
    os.makedirs(dst)
    font = ImageFont.truetype(os.path.join(ROOT, 'tools', 'comic-history', 'fonts', 'Inter-Black.otf'), CAPTION_PX)
    for name in sorted(os.listdir(src)):
        t = int(name[1:-4]) / FPS
        im = Image.open(os.path.join(src, name)).convert('RGB')
        scale = im.width / W
        text = next((c for a, b, c in timeline['captions'] if a <= t < b), '')
        if text:
            f = font.font_variant(size=round(CAPTION_PX * scale))
            d = ImageDraw.Draw(im)
            while d.textlength(text, font=f) > im.width * 0.8 and f.size > 30 * scale:
                f = f.font_variant(size=f.size - 2)
            d.text((im.width / 2, im.height * CAPTION_Y), text, font=f, fill=(255, 255, 255), anchor='mm',
                   stroke_width=max(2, round(7 * scale)), stroke_fill=(10, 10, 10))
        im.save(os.path.join(dst, name), quality=95)
    return 0


def main(argv):
    args = list(argv)
    assets = None
    if '--assets' in args:
        i = args.index('--assets')
        assets = args[i + 1]
        del args[i:i + 2]
    if len(args) == 2 and args[0] == 'assets':
        brief = json.load(open(args[1], encoding='utf-8'))
        where = assets_dir(args[1], brief, assets)
        ok = gate('cổng dàn cảnh', plan_problems(brief, plan(brief)))       # fix the brief before drawing anything
        gaps = missing_images(brief, where)
        if gaps:
            report_missing(brief, where, gaps)
            return 1
        ok = gate('cổng ảnh nguồn', picture_problems(brief, where)) and ok
        if ok:
            print(f'[collage] đủ ảnh trong {where}')
        return 0 if ok else 1
    if len(args) == 3 and args[0] == 'prepare':
        return prepare(args[1], args[2], assets)
    if len(args) == 2 and args[0] == 'captions':
        return captions(args[1])
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
