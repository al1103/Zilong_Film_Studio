#!/usr/bin/env python3
"""compose.py — finish an "Every Time I BLINK" chapter (docs/blink.md).

  python3 tools/blink/compose.py TL.json FRAMES AUDIO.wav OUT_DIR [--step 2]
  python3 tools/blink/compose.py TL.json PREVIEW_DIR --preview OUT_DIR

Reuses the text helpers of the blocky channel (tools/blocky/compose.py: font, card, caption) and adds
what this channel shows on top of the 3D frame:
  * the AGE RULER on the right edge: 9 / 16 / 25 / 40 / 70 / 100, a red marker that climbs at every
    blink, and an age tag under it, so the counter is on screen the whole chapter;
  * "BLINK!" as a sound-effect word at every blink (0.6 s, pops in, tilted);
  * the chapter tag top left, the hook card from frame 0 (no fade-in);
  * English captions word by word in the speaker's colour (shotcraft/blink-bible.json speakers);
  * OUT_DIR/<name>.mp4 (no voice), <name>.srt ("Toby: ..."), <name>.kit.md, 3 thumbnails.
--preview composes the one-frame-per-shot previews (shot-NN.png) so the review sheet shows the frame
as the viewer will see it.
"""
import argparse
import json
import os
import re
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'blocky'))
from compose import INK, WHITE, YELLOW, caption, card, font, line_mid, plain, srt_time  # noqa: E402

BIBLE = json.load(open(os.path.join(ROOT, 'shotcraft', 'blink-bible.json')))
RED = (235, 50, 45)


def age_at(A, t):
    a = A['open']
    for e in A['events']:
        if t < e['t']:
            break
        if e.get('instant') or t >= e['t'] + e.get('dur', 0.35):
            a = e['to']
        else:
            a = e['from'] + (e['to'] - e['from']) * (t - e['t']) / e['dur']
    return a


def ruler_y(v, ruler, top, bot):
    """Ruler marks are evenly spaced; between two marks the age moves linearly."""
    n = len(ruler) - 1
    if v <= ruler[0]:
        k = 0.0
    elif v >= ruler[-1]:
        k = float(n)
    else:
        i = max(j for j in range(n) if ruler[j] <= v)
        k = i + (v - ruler[i]) / (ruler[i + 1] - ruler[i])
    return bot - k / n * (bot - top)


def hud(d, W, H, t, tl):
    ruler = tl.get('ruler') or BIBLE['series']['counter']['ruler']
    top, bot = H * 0.1, H * 0.7
    x = W * 0.93   # inside the 16:9 action-safe area (review 18/12)
    d.rounded_rectangle((x - W * 0.007, top - H * 0.02, x + W * 0.007, bot + H * 0.02), radius=int(W * 0.007),
                        fill=(250, 246, 235), outline=INK, width=4)
    f = font(H * 0.026)
    for v in ruler:
        y = ruler_y(v, ruler, top, bot)
        d.line((x - W * 0.012, y, x + W * 0.012, y), fill=INK, width=4)
        label = str(v)
        d.text((x - W * 0.018 - d.textlength(label, font=f), y - H * 0.016), label, font=f, fill=WHITE,
               stroke_width=4, stroke_fill=INK)
    a = age_at(tl['ages'], t)
    y = ruler_y(a, ruler, top, bot)
    tri = [(x + W * 0.009, y), (x + W * 0.03, y - H * 0.022), (x + W * 0.03, y + H * 0.022)]
    d.polygon(tri, fill=RED, outline=INK, width=3)
    tag = f'AGE {round(a)}'
    ft = font(H * 0.034)
    tw = d.textlength(tag, font=ft)
    bx, by = x + W * 0.02 - tw, bot + H * 0.05
    d.rounded_rectangle((bx - W * 0.008, by - H * 0.006, bx + tw + W * 0.008, by + H * 0.046), radius=10,
                        fill=RED, outline=INK, width=4)
    d.text((bx, by), tag, font=ft, fill=WHITE, stroke_width=2, stroke_fill=INK)
    ch = tl.get('brief', {}).get('blink', {}).get('chapter')
    if ch:
        d.text((W * 0.02, H * 0.03), f'CHAPTER {ch}', font=font(H * 0.034), fill=WHITE, stroke_width=5, stroke_fill=INK)


def blink_burst(im, W, H, t, tl):
    """BLINK! pops in at each blink and leaves after 0.6 s; top left under the chapter tag, so it never covers
    the face that blinks (review 18/12) or the captions."""
    sfx = BIBLE['series']['counter'].get('sfx', 'BLINK!')
    for e in tl['ages']['events']:
        if e.get('instant') or not (e['t'] - 0.05 <= t < e['t'] + 0.6):
            continue
        u = (t - e['t'] + 0.05) / 0.65
        pop = 1.25 if u < 0.12 else 1.0
        size = int(H * 0.1 * pop)
        f = font(size)
        layer = Image.new('RGBA', (int(size * 4.2), int(size * 1.6)), (0, 0, 0, 0))
        dl = ImageDraw.Draw(layer)
        w = dl.textlength(sfx, font=f)
        x0, y0 = (layer.width - w) / 2, size * 0.2
        stroke = max(6, size // 10)
        dl.text((x0 + size * 0.05, y0 + size * 0.07), sfx, font=f, fill=(0, 0, 0, 255), stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
        dl.text((x0, y0), sfx, font=f, fill=(*YELLOW, 255), stroke_width=stroke, stroke_fill=(*INK, 255))
        layer = layer.rotate(8, resample=Image.BICUBIC, expand=True)
        im.paste(layer, (int(W * 0.01), int(H * 0.07)), layer)


def camera_flash(im, tl, t):
    """Dad's photo flash: a white pop over the whole frame that fades in 0.3 s (shots with fx flash)."""
    for e in tl['ages']['events']:
        s = next((x for x in tl['shots'] if x.get('id') == e.get('shot')), None)
        if s and s.get('fx') == 'flash' and e['t'] - 0.06 <= t < e['t'] + 0.3:
            a = 0.7 * (1 - max(0.0, t - e['t']) / 0.3)
            im.paste(Image.blend(im, Image.new('RGB', im.size, WHITE), a))


def overlay(im, tl, t, colors, caps_state):
    W, H = im.size
    camera_flash(im, tl, t)
    d = ImageDraw.Draw(im)
    hud(d, W, H, t, tl)
    blink_burst(im, W, H, t, tl)
    d = ImageDraw.Draw(im)
    hook = tl['brief'].get('hook')
    hook_end = min(2.5, max(1.2, tl['shots'][0]['end']))
    if hook and t < hook_end:
        card(d, W, H, hook, 0.2, 120, YELLOW, max_w=0.72, cx=0.46)   # clear of the age ruler
    caps = tl['captions']
    i = caps_state[0]
    while i < len(caps) - 1 and caps[i]['end'] <= t:
        i += 1
    while i > 0 and caps[i]['start'] > t:
        i -= 1
    caps_state[0] = i
    cap = caps[i]
    if cap['start'] <= t < cap['end']:
        caption(d, W, H, cap, t, 'counter', colors)


def names():
    n = {k: v.get('name', k.title()) for k, v in BIBLE['cast'].items()}
    n['counter'] = 'Counter'
    return n


def write_srt(tl, path):
    nm = names()
    out = []
    for i, line in enumerate(tl['lines'], 1):
        who = line.get('who')
        text = plain(line['text'])
        if who:
            text = f'{nm.get(who, who)}: {text}'
        end = min(line['end'], tl['card']['start']) if tl.get('card') else line['end']   # never over the end card
        out += [str(i), f'{srt_time(line["start"])} --> {srt_time(end)}', text, '']
    open(path, 'w').write('\n'.join(out))


def write_kit(tl, base, thumbs):
    b = tl['brief']
    bl = b.get('blink', {})
    # brief "kit": {"notes": [...]}: extra description lines, e.g. a safety line under a gag kids could copy
    notes = ''.join(f'{n.strip()}\n\n' for n in (b.get('kit') or {}).get('notes', []))
    kit = f"""# {b['title']}

## Title
{b['title']}

## Description
{b.get('premise', '')}

{notes}3D block-style animation made in code in Blender. The family, the town and the story belong to this channel; it is not affiliated with or endorsed by Roblox.

Find the gold letters hidden in every chapter. Can you spell the secret word?

## Tags
kids story, 3d animation, family story, blocky animation, funny kids cartoon, growing up, every blink

## Pinned comment
{bl.get('comment', 'Which age would YOU stop at? Did you spot the gold letter in this chapter?')}

## Thumbnails
""" + ''.join(f'{i}. "{t["text"]}" (frame at {t["at"]:.1f} s): {tl["name"]}-thumb-{i}.png\n' for i, t in enumerate(thumbs, 1)) + f"""
## Captions
{tl['name']}.srt (one cue per line, speaker in front) for recording the voices. {tl['name']}-no-voice.mp4 has no voice and no music: ambience, foley and hard SFX only
(stems in stems/ to remix under the dub).

## YouTube upload
- AI use / altered or synthetic content: No (animation made in code, clearly not real; no real people, places or events)
- Music and sound: no music; original ambience, foley and SFX made in code; no licence or credit needed
- Made for kids: the owner chooses. Written for children, so YouTube (COPPA) may treat it as made for kids; Yes turns off comments and personalised ads.
- Paid promotion: No
- No Roblox logo or the word Roblox in the title or thumbnail (trademark)
"""
    open(base + '.kit.md', 'w').write(kit)


def chapter_card(W, H, tl, t):
    """Black end card: CHAPTER N in yellow, the next chapter's title in white, popping in."""
    c = tl['card']
    im = Image.new('RGB', (W, H), INK)
    d = ImageDraw.Draw(im)
    k = min(1.0, max(0.0, (t - c['start']) / 0.25))
    s = 0.85 + 0.15 * k
    f1, f2 = font(int(H * 0.07 * s)), font(int(H * 0.11 * s))
    for txt, f, y, col in ((f'CHAPTER {c["chapter"]}', f1, 0.38, YELLOW), (c['title'].upper(), f2, 0.54, WHITE)):
        w = d.textlength(txt, font=f)
        d.text(((W - w) / 2, H * y), txt, font=f, fill=col, stroke_width=max(2, int(H * 0.006)), stroke_fill=INK)
    return im


def preview(tl, src, out, colors):
    os.makedirs(out, exist_ok=True)
    W, H = tl.get('size', [1920, 1080])
    for i, s in enumerate(tl['shots'], 1):
        p = os.path.join(src, f'shot-{i:02d}.png')
        if not os.path.exists(p):
            continue
        meta = os.path.join(src, f'shot-{i:02d}.json')
        t = json.load(open(meta))['t'] if os.path.exists(meta) else s['start'] + (s['end'] - s['start']) * 0.6
        im = Image.open(p).convert('RGB').resize((W, H), Image.LANCZOS)
        overlay(im, tl, t, colors, [0])
        im.save(os.path.join(out, f'shot-{i:02d}.png'))
    print(f'[blink-compose] preview {out}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('timeline')
    ap.add_argument('frames')
    ap.add_argument('audio', nargs='?')
    ap.add_argument('out', nargs='?')
    ap.add_argument('--preview')
    ap.add_argument('--step', type=int, default=2)
    a = ap.parse_args()
    tl = json.load(open(a.timeline))
    colors = {k: tuple(int(c * 255) for c in v) for k, v in BIBLE['speakers'].items()}
    if a.preview:
        preview(tl, a.frames, a.preview, colors)
        return
    if not (a.audio and a.out):
        sys.exit('usage: compose.py TL FRAMES AUDIO OUT')
    fps = tl.get('fps', 30)
    W, H = tl.get('size', [1920, 1080])
    name = tl['name']
    os.makedirs(a.out, exist_ok=True)
    base = os.path.join(a.out, name)
    total = round(tl['duration'] * fps)
    endcard = tl.get('card')
    shot_frames = round(endcard['start'] * fps) if endcard else total
    have = sorted(int(f[:-4]) for f in os.listdir(a.frames) if re.fullmatch(r'\d{5}\.png', f))
    if not have:
        sys.exit('[blink-compose] no frames')
    if shot_frames - 1 - have[-1] > a.step:
        sys.exit(f'[blink-compose] last frame is {have[-1]}, needs {shot_frames - 1}')
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                           '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-i', a.audio,
                           '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19',
                           '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest',
                           '-movflags', '+faststart', base + '-no-voice.mp4'], stdin=subprocess.PIPE)
    cache, state = (None, None), [0]
    for i in range(total):
        t = (i + 0.5) / fps
        if endcard and t >= endcard['start']:
            ff.stdin.write(chapter_card(W, H, tl, t).tobytes())
            continue
        k = max(f for f in have if f <= i) if have[0] <= i else have[0]
        if cache[0] != k:
            im = Image.open(os.path.join(a.frames, f'{k:05d}.png')).convert('RGB')
            if im.size != (W, H):
                im = im.resize((W, H), Image.LANCZOS)
            cache = (k, im)
        im = cache[1].copy()
        overlay(im, tl, t, colors, state)
        ff.stdin.write(im.tobytes())
    ff.stdin.close()
    if ff.wait():
        sys.exit('[blink-compose] ffmpeg failed')
    write_srt(tl, base + '.srt')
    thumbs = []
    for i, th in enumerate(tl['brief'].get('thumbnails', [])[:3], 1):
        at = th.get('at', line_mid(tl, th.get('line', 1)))
        k = max([f for f in have if f <= at * fps] or have[:1])
        im = Image.open(os.path.join(a.frames, f'{k:05d}.png')).convert('RGB').resize((W, H), Image.LANCZOS)
        card(ImageDraw.Draw(im), W, H, th['text'], 0.18, 150, YELLOW, max_w=0.86)
        im.save(f'{base}-thumb-{i}.png')
        thumbs.append({'text': th['text'], 'at': at})
    write_kit(tl, base, thumbs)
    print(f'[blink-compose] {base}-no-voice.mp4')


if __name__ == '__main__':
    main()
