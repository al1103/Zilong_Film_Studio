#!/usr/bin/env python3
"""compose.py TL.json FRAMES AUDIO.wav OUT_DIR [--bible BIBLE.json] [--step 2] — finish a blocky story.

Shared by the two blocky formats (docs/town-stories.md, docs/counter-stories.md):
  * holds frames rendered "on twos" (FRAMES/00000.png, 00002.png ...) and scales them to the
    brief's size;
  * the hook card is on screen, full size, from frame 0 (no fade-in);
  * word-level captions: each word appears as it is spoken, *highlight* words pop.
    town (9:16 Short): white, highlights yellow, above the bottom 20% and left of the button column.
    counter (16:9): the speaker's fixed colour from the bible (bible.speakers), at the bottom;
  * counter HUD: a ruler on the right with the ladder of sizes and a pointer that follows
    timeline.heights, plus the chapter tag, so the state is on screen at all times;
  * OUT_DIR/<name>.mp4 (no voice: music + SFX), <name>.srt (one cue per line, speaker in front for
    counter, to record the voice by), <name>.kit.md and three thumbnails.
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
from collections import deque
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
FONT = os.path.join(ROOT, 'tools', 'comic-history', 'fonts', 'Inter-Black.otf')
YELLOW = (255, 214, 40)
WHITE = (255, 255, 255)
INK = (15, 10, 20)
_fonts = {}


def font(px):
    px = max(12, int(px))
    if px not in _fonts:
        _fonts[px] = ImageFont.truetype(FONT, px)
    return _fonts[px]



def plain(text):
    return re.sub(r'\*([^*]+)\*', r'\1', text)


# ---------------------------------------------------------------- finish look (23/12)
# Owner 23/12: "render sao cho video sau mạch truyện nào cũng đẹp hơn". Applied once per rendered
# frame, after the Blender frame is scaled to the brief's size and before any text (so captions and
# the hook card stay crisp):
#   * a light unsharp mask puts back the crispness lost in the 2x upscale from 540x960;
#   * soft bloom: areas brighter than ~190 glow a little (lamps at night, sunlit walls);
#   * a gentle vignette pulls the eye to the middle of the frame.
LOOK_SHARPEN, LOOK_BLOOM, LOOK_VIGNETTE = 65, 0.32, 0.26
LOOK_GRAIN = (int(os.environ.get('LOOK_GRAIN', '1')) != 0) and 2.8
_vignettes = {}


def finish(im, seed=0):
    W, H = im.size
    if LOOK_SHARPEN:
        im = im.filter(ImageFilter.UnsharpMask(radius=2.2, percent=LOOK_SHARPEN, threshold=2))
    if LOOK_BLOOM:
        a = np.asarray(im, dtype=np.float32)
        lum = a @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
        hi = np.clip((lum - 190.0) / 65.0, 0.0, 1.0)[..., None] * a
        hl = Image.fromarray(np.clip(hi, 0, 255).astype(np.uint8))
        glow = hl.resize((max(1, W // 4), max(1, H // 4)), Image.BILINEAR).filter(ImageFilter.GaussianBlur(7))
        glow = glow.resize((W, H), Image.BILINEAR).point(lambda v: int(v * LOOK_BLOOM))
        im = ImageChops.screen(im, glow)
    if LOOK_VIGNETTE:
        if (W, H) not in _vignettes:
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / np.sqrt(2.0)
            f = 1.0 - LOOK_VIGNETTE * np.clip((r - 0.45) / 0.55, 0.0, 1.0) ** 1.8
            _vignettes[(W, H)] = Image.fromarray((np.stack([f, f, f], -1) * 255).astype(np.uint8))
        im = ImageChops.multiply(im, _vignettes[(W, H)])
    if LOOK_GRAIN:
        # fine film grain, a little stronger in the shadows: hides the flatness of pure CG gradients and
        # makes the upscaled frame feel photographed (deterministic per frame, applied before the text)
        a = np.asarray(im, dtype=np.float32)
        n = np.random.default_rng(0x9E3779B1 ^ int(seed)).normal(0.0, LOOK_GRAIN, size=a.shape[:2]).astype(np.float32)
        lum = a @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
        n *= (1.18 - 0.5 * (lum / 255.0))
        im = Image.fromarray(np.clip(a + n[..., None], 0, 255).astype(np.uint8))
    return im


# ---------------------------------------------------------------- text
def card(d, W, H, text, cy, px, color=WHITE, max_w=0.8, cx=0.5):
    size = int(px * W / 1080) if W < H else int(px * H / 1080)
    f = font(size)
    while d.textlength(text, font=f) > W * max_w and size > 20:
        size -= 4
        f = font(size)
    w = d.textlength(text, font=f)
    x, y = cx * W - w / 2, cy * H - size / 2
    stroke = max(4, size // 9)
    d.text((x + size * 0.05, y + size * 0.07), text, font=f, fill=(0, 0, 0), stroke_width=stroke, stroke_fill=(0, 0, 0))
    d.text((x, y), text, font=f, fill=color, stroke_width=stroke, stroke_fill=INK)


def gap(d, size):
    # Inter Black's space is narrow and the stroke eats into it, so words need a wider gap
    return d.textlength(' ', font=font(size)) + size * 0.22


def layout(d, words, size, max_w):
    """Break the chunk into at most two lines that fit max_w; returns [(line_words, width)]."""
    space = gap(d, size)
    widths = [d.textlength(w['w'], font=font(size * (1.12 if w['hi'] else 1))) for w in words]
    total = sum(widths) + space * (len(words) - 1)
    if total <= max_w or len(words) < 2:
        return [(list(range(len(words))), total)]
    best = None
    for k in range(1, len(words)):
        a = sum(widths[:k]) + space * (k - 1)
        b = sum(widths[k:]) + space * (len(words) - k - 1)
        score = max(a, b)
        if best is None or score < best[0]:
            best = (score, k, a, b)
    _, k, a, b = best
    return [(list(range(k)), a), (list(range(k, len(words))), b)]


def caption(d, W, H, cap, t, fmt, colors, top=False):
    vertical = H > W
    base = 92 if vertical else 64
    size = int(base * (W / 1080 if vertical else H / 1080))
    max_w = W * (0.74 if vertical else 0.72)
    cx = W * (0.46 if vertical else 0.5)          # town: keep clear of the right-hand buttons
    cy = H * (0.66 if vertical else 0.865)         # town: above the bottom 20%
    if top and vertical:                           # a sign fills the middle: go to the sky above it
        cy = H * 0.24
    who = cap.get('who')
    color = WHITE if fmt == 'town' or not who else colors.get(who, WHITE)
    hi_color = YELLOW if fmt == 'town' else WHITE
    words = cap['words']
    lines = layout(d, words, size, max_w)
    lh = size * 1.18
    y0 = cy - lh * len(lines) / 2
    space = gap(d, size)
    for li, (idx, width) in enumerate(lines):
        x = cx - width / 2
        y = y0 + li * lh
        for i in idx:
            w = words[i]
            hi = w['hi']
            fs = size * (1.12 if hi else 1)
            f = font(fs)
            ww = d.textlength(w['w'], font=f)
            if t >= w['start']:
                age = t - w['start']
                pop = 1 + 0.1 * max(0.0, 1 - age / 0.1)
                fp = font(fs * pop)
                dx = (d.textlength(w['w'], font=fp) - ww) / 2
                yy = y - (fs - size) / 2 - (fs * pop - fs) / 2
                stroke = max(3, int(fs * pop) // 8)
                d.text((x - dx + fs * 0.04, yy + fs * 0.06), w['w'], font=fp, fill=(0, 0, 0), stroke_width=stroke, stroke_fill=(0, 0, 0))
                d.text((x - dx, yy), w['w'], font=fp, fill=hi_color if hi else color, stroke_width=stroke, stroke_fill=INK)
            x += ww + space


# ---------------------------------------------------------------- counter HUD
def height_at(heights, t):
    h = heights.get('open') or (heights['events'][0]['from'] if heights.get('events') else 0)
    for e in heights.get('events', []):
        if t < e['t']:
            break
        if e.get('instant') or t >= e['t'] + e.get('dur', 0.45):
            h = e['to']
        else:
            u = (t - e['t']) / e['dur']
            h = e['from'] * (e['to'] / e['from']) ** u
    return h


def hud(d, W, H, t, tl, colors, series):
    heights = tl.get('heights') or {}
    ladder = series.get('counter', {}).get('ladder') or [128, 64, 32, 16, 8, 4, 2, 1]
    unit = series.get('counter', {}).get('unit', 'cm')
    top, bot = H * 0.12, H * 0.70
    x = W * 0.945
    lo, hi_ = math.log2(min(ladder)), math.log2(max(ladder))

    def ypos(v):
        return bot - (math.log2(max(v, 1e-3)) - lo) / (hi_ - lo) * (bot - top)
    d.rounded_rectangle((x - W * 0.008, top - H * 0.02, x + W * 0.008, bot + H * 0.02), radius=int(W * 0.008),
                        fill=(30, 24, 40), outline=(0, 0, 0), width=3)
    f = font(H * 0.024)
    for v in ladder:
        y = ypos(v)
        d.line((x - W * 0.016, y, x + W * 0.016, y), fill=WHITE, width=3)
        label = str(v)
        d.text((x - W * 0.022 - d.textlength(label, font=f), y - H * 0.014), label, font=f, fill=WHITE,
               stroke_width=3, stroke_fill=INK)
    h = height_at(heights, t)
    y = ypos(h)
    who = series.get('counter', {}).get('who', 'bin')
    c = colors.get(who, YELLOW)
    small = h <= series.get('counter', {}).get('danger', 16) + 0.5
    if small and int(t * 4) % 2:
        c = (255, 70, 60)
    tri = [(x + W * 0.012, y), (x + W * 0.03, y - H * 0.018), (x + W * 0.03, y + H * 0.018)]
    d.polygon(tri, fill=c, outline=INK)
    tag = f'{h:.0f} {unit.upper()}' if h >= 1 else f'{h:.1f} {unit.upper()}'
    ft = font(H * 0.03)
    tw = d.textlength(tag, font=ft)
    bx = W - tw - W * 0.018
    by = bot + H * 0.05
    d.rounded_rectangle((bx - W * 0.008, by - H * 0.006, bx + tw + W * 0.008, by + H * 0.042), radius=8,
                        fill=c, outline=INK, width=3)
    d.text((bx, by), tag, font=ft, fill=INK)
    ch = tl.get('brief', {}).get('counter', {}).get('chapter')
    if ch:
        d.text((W * 0.02, H * 0.03), f'CHƯƠNG {ch}', font=font(H * 0.032), fill=WHITE, stroke_width=4, stroke_fill=INK)


# ---------------------------------------------------------------- outputs
def srt_time(t):
    ms = int(round(t * 1000))
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'


def write_srt(tl, path, names):
    out = []
    for i, line in enumerate(tl['lines'], 1):
        who = line.get('who')
        text = plain(line['text'])
        if tl.get('format') == 'counter' and who:
            text = f'{names.get(who, who)}: {text}'
        out += [str(i), f'{srt_time(line["start"])} --> {srt_time(line["end"])}', text, '']
    open(path, 'w').write('\n'.join(out))


def line_mid(tl, n):
    line = tl['lines'][max(0, min(len(tl['lines']), n) - 1)]
    return (line['start'] + line['end']) / 2


def write_kit(tl, base, thumbs, bible):
    b = tl['brief']
    name = tl['name']
    fmt = tl.get('format') or b.get('format')
    if fmt == 'counter':
        story = b.get('premise', '')
        comment = b.get('counter', {}).get('comment', '')
        tags = 'truyện thiếu nhi, hoạt hình 3D, nhà Bin, truyện gia đình, hoạt hình khối, truyện cười, blocky, 3d animation'
    else:
        town = bible.get('town', {}).get('name', 'thị trấn')
        story = f"Ở {town} có một luật lạ: {b.get('town', {}).get('rule', '')}"
        comment = b.get('town', {}).get('comment', '')
        tags = 'ở thị trấn này, truyện thiếu nhi, hoạt hình 3D, hoạt hình khối, truyện cười, blocky, 3d animation, shorts'
    kit = f"""# {b['title']}

## Title
{b['title']}

## Description
{story}

Hoạt hình khối 3D dựng bằng code trong Blender. Thị trấn, nhân vật và câu chuyện là của kênh; không liên quan và không được Roblox bảo trợ.

{comment}

## Tags
{tags}

## Pinned comment
{comment}

## Thumbnails
""" + ''.join(f'{i}. "{t["text"]}" (khung ở {t["at"]:.1f} s): {name}-thumb-{i}.png\n' for i, t in enumerate(thumbs, 1)) + f"""
## Khác ở đâu
{b.get('different') or 'Chưa ghi: thêm trường "different" vào brief (luật kẹt view, docs/view-jail.md).'}

## Captions
{name}.srt (mỗi câu một dòng{', tên người nói ở đầu' if fmt == 'counter' else ''}). Bản mp4 không lời và không nhạc: chỉ tiếng nền, tiếng động tay chân và hiệu ứng; chủ kênh tự lồng giọng theo .srt.

## YouTube upload
- AI use / altered or synthetic content: No (hoạt hình dựng bằng code, nhìn rõ không phải thật; không giả người, nơi, sự kiện có thật)
- Music and sound: original sound effects (ambience, foley, hard SFX) made in code (tools/blocky/audio.py); no music, no licence or credit needed; no voice (owner dubs it from the .srt)
- Made for kids: chủ kênh tự chọn. Truyện này viết cho trẻ em nên YouTube (luật COPPA) có thể coi là nội dung dành cho trẻ em; chọn Yes thì tắt bình luận và quảng cáo cá nhân hoá.
- Paid promotion: No
- Không dùng logo Roblox hay chữ Roblox trong tiêu đề và thumbnail (nhãn hiệu); "hoạt hình khối" là được
"""
    open(base + '.kit.md', 'w').write(kit)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('timeline')
    ap.add_argument('frames')
    ap.add_argument('audio')
    ap.add_argument('out')
    ap.add_argument('--bible')
    ap.add_argument('--step', type=int, default=2)
    a = ap.parse_args()
    tl = json.load(open(a.timeline))
    b = tl['brief']
    fmt = tl.get('format') or b.get('format', 'town')
    bible_path = a.bible or os.path.join(ROOT, 'shotcraft', f'{fmt}-bible.json')
    bible = json.load(open(bible_path)) if os.path.exists(bible_path) else {}
    names = {k: v.get('name', k) for k, v in bible.get('cast', {}).items()}
    names.setdefault('meter', 'Đồng hồ')
    names.update(bible.get('names', {}))
    colors = {k: tuple(int(c * 255) for c in v) for k, v in bible.get('speakers', {}).items()}
    fps = tl.get('fps', 30)
    W, H = tl.get('size', [1080, 1920])
    name = tl['name']
    os.makedirs(a.out, exist_ok=True)
    base = os.path.join(a.out, name)
    total = round(tl['duration'] * fps)
    have = sorted(int(f[:-4]) for f in os.listdir(a.frames) if re.fullmatch(r'\d{5}\.png', f))
    if not have:
        sys.exit('[compose] không có khung hình')
    missing = total - 1 - have[-1]
    if missing > a.step:
        sys.exit(f'[compose] khung cuối là {have[-1]}, cần tới {total - 1}')
    hook = b.get('hook')
    hook_end = min(2.5, max(1.2, tl['shots'][0]['end']))
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                           '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-i', a.audio,
                           '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19',
                           '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest',
                           '-movflags', '+faststart', base + '-no-voice.mp4'], stdin=subprocess.PIPE)
    wanted = [max(f for f in have if f <= i) if have[0] <= i else have[0] for i in range(total)]

    def load(k):
        im = Image.open(os.path.join(a.frames, f'{k:05d}.png')).convert('RGB')
        if im.size != (W, H):
            im = im.resize((W, H), Image.LANCZOS)
        return finish(im, k)

    # The finish look is the slow part and each frame's is independent (grain is seeded by the frame number),
    # so it runs ahead on several threads; a short queue keeps memory flat while ffmpeg drains it in order.
    workers = int(os.environ.get('COMPOSE_JOBS') or os.cpu_count() or 1)
    pool = ThreadPoolExecutor(workers)
    todo, ready = iter(dict.fromkeys(wanted)), deque()

    def refill():
        while len(ready) < workers * 2:
            k = next(todo, None)
            if k is None:
                return
            ready.append((k, pool.submit(load, k)))

    cache = (None, None)
    hi_idx = 0
    caps = tl['captions']
    si, shots = 0, tl['shots']
    for i in range(total):
        t = (i + 0.5) / fps
        if cache[0] != wanted[i]:
            refill()
            k, job = ready.popleft()
            cache = (k, job.result())
        im = cache[1].copy()
        d = ImageDraw.Draw(im)
        if fmt == 'counter':
            hud(d, W, H, t, tl, colors, bible.get('series', {}))
        if hook and t < hook_end:
            card(d, W, H, hook, 0.24 if H > W else 0.2, 150 if H > W else 120, YELLOW)
        while hi_idx < len(caps) - 1 and caps[hi_idx]['end'] <= t:
            hi_idx += 1
        while si < len(shots) - 1 and shots[si]['end'] <= t:
            si += 1
        cam = shots[si].get('cam', {})
        over_sign = (cam.get('on') in ('loa', 'board') and cam.get('size') in ('sign', 'close', 'xclose')) or cam.get('size') == 'xclose'  # a face filling the frame keeps its chin clear
        cap = caps[hi_idx]
        if cap['start'] <= t < cap['end']:
            caption(d, W, H, cap, t, fmt, colors, top=over_sign and not (hook and t < hook_end))
        ff.stdin.write(im.tobytes())
    pool.shutdown()
    ff.stdin.close()
    if ff.wait():
        sys.exit('[compose] ffmpeg lỗi')
    write_srt(tl, base + '.srt', names)
    thumbs = []
    for i, th in enumerate(b.get('thumbnails', [])[:3], 1):
        at = th.get('at', line_mid(tl, th.get('line', 1)))
        k = max([f for f in have if f <= at * fps] or have[:1])
        im = finish(Image.open(os.path.join(a.frames, f'{k:05d}.png')).convert('RGB').resize((W, H), Image.LANCZOS))
        card(ImageDraw.Draw(im), W, H, th['text'], 0.2 if H > W else 0.18, 190 if H > W else 150, YELLOW, max_w=0.86)
        im.save(f'{base}-thumb-{i}.png')
        thumbs.append({'text': th['text'], 'at': at})
    write_kit(tl, base, thumbs, bible)
    print(f'[compose] {base}-no-voice.mp4')


if __name__ == '__main__':
    main()
