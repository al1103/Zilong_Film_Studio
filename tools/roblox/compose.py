#!/usr/bin/env python3
"""compose.py SPEC FRAMES_DIR AUDIO.wav OUT_DIR — finish a Roblox-style Short.

Burns the hook card and the shot captions onto the Blender frames, muxes the audio and writes
OUT_DIR/<name>.mp4, <name>.srt (on-screen text, to record a voice by), <name>.kit.md
(title, description, tags, upload answers) and three thumbnails.

Text rules (docs/retention-rules.md): the hook card is on screen and full size from frame 0
(no fade-in), captions are bold white, 2-4 words, low-centre but above the bottom ~20%, and
nothing sits in the right-hand button column.
"""
import json
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, '..', 'comic-history', 'fonts', 'Inter-Black.otf')
YELLOW = (255, 214, 40)


def font(px):
    return ImageFont.truetype(FONT, px)


def text_block(im, text, cy, px, color=(255, 255, 255), scale=1.0, max_w=0.78):
    W, H = im.size
    size = int(px * scale * W / 1080)
    f = font(size)
    d = ImageDraw.Draw(im)
    while d.textlength(text, font=f) > W * max_w and size > 20:
        size -= 4
        f = font(size)
    w = d.textlength(text, font=f)
    x = (W - w) / 2
    y = cy * H - size / 2
    stroke = max(4, size // 9)
    d.text((x + size * 0.05, y + size * 0.07), text, font=f, fill=(0, 0, 0, 170), stroke_width=stroke, stroke_fill=(0, 0, 0, 170))
    d.text((x, y), text, font=f, fill=color, stroke_width=stroke, stroke_fill=(15, 10, 20))


def captions(spec):
    """(start, end, text, kind) for every line on screen."""
    out = []
    for s in spec['shots']:
        if s['id'] == spec['shots'][0]['id']:
            out.append((s['start'], s['end'], spec['hook'], 'hook'))
        elif s is spec['shots'][-1]:
            reveal = s['start'] + 0.5
            out.append((reveal, s['end'], s['caption'], 'twist'))
        else:
            out.append((s['start'], s['end'], s['caption'], 'line'))
    return out


def overlay(im, t, spec):
    for start, end, text, kind in captions(spec):
        if not (start <= t < end):
            continue
        age = t - start
        pop = 1.0 + 0.12 * max(0.0, 1 - age / 0.12)   # punch in, never fade in
        if kind == 'hook':
            text_block(im, text, 0.24, 168, scale=pop)
        elif kind == 'twist':
            text_block(im, text, 0.30, 150, color=YELLOW, scale=pop)
        else:
            text_block(im, text, 0.64, 104, scale=pop)
    return im


def srt_time(t):
    ms = int(round(t * 1000))
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'


def write_srt(spec, path):
    lines = []
    for i, (start, end, text, _) in enumerate(captions(spec), 1):
        lines += [str(i), f'{srt_time(start)} --> {srt_time(end)}', text, '']
    open(path, 'w').write('\n'.join(lines))


def write_kit(spec, base, thumbs):
    name = spec['name']
    kit = f"""# {spec['title']}

## Title
{spec['title']}

## Description
A blocky runner sprints over a lava obby as the tiles drop behind him, makes one huge jump to the checkpoint, and finds out it was only stage 1 of 50. A 6-second animation in a blocky game-avatar style, made with code in Blender. Original character and level; not affiliated with or endorsed by Roblox.

## Tags
obby, lava, floor is lava, parkour, blocky, 3d animation, shorts

## Thumbnails
""" + ''.join(f'{i}. "{t["text"]}" on the frame at {t["at"]:.1f}s: {name}-thumb-{i}.png\n' for i, t in enumerate(thumbs, 1)) + f"""
## Captions
{name}.srt

## YouTube upload
- AI use / altered or synthetic content: No (animated and clearly not real (rendered in code); no real person, place or event is faked)
- Music and sound: {spec.get('music', 'original, made in code')}; no licence or credit needed
- Made for kids: No
- Paid promotion: No
- Do not use Roblox logos or the word Roblox in the title or thumbnail (trademark); "blocky obby" is fine
"""
    open(base + '.kit.md', 'w').write(kit)


def thumbnail(frame, text, path):
    im = Image.open(frame).convert('RGB')
    text_block(im, text, 0.22, 200, color=YELLOW, max_w=0.86)
    im.save(path)


def main(spec_path, frames, audio, out_dir):
    spec = json.load(open(spec_path))
    fps = spec.get('fps', 30)
    name = spec['name']
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.join(out_dir, name)
    burned = os.path.join(out_dir, '.burned')
    os.makedirs(burned, exist_ok=True)
    files = sorted(f for f in os.listdir(frames) if f.endswith('.png'))
    total = round(spec['shots'][-1]['end'] * fps)
    if len(files) < total:
        sys.exit(f'[compose] {len(files)} frames, need {total}')
    W, H = spec.get('size', [1080, 1920])
    for i, f in enumerate(files[:total]):
        im = Image.open(os.path.join(frames, f)).convert('RGB')
        if im.size != (W, H):
            im = im.resize((W, H), Image.LANCZOS)
        overlay(im, (i + 0.5) / fps, spec).save(os.path.join(burned, f'{i:04d}.png'))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', os.path.join(burned, '%04d.png'),
                    '-i', audio, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17',
                    '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart',
                    base + '.mp4'], check=True)
    write_srt(spec, base + '.srt')
    thumbs = spec.get('thumbnails', [])
    for i, t in enumerate(thumbs, 1):
        idx = min(total - 1, int(t['at'] * fps))
        thumbnail(os.path.join(frames, files[idx]), t['text'], f'{base}-thumb-{i}.png')
    write_kit(spec, base, thumbs)
    for f in os.listdir(burned):
        os.remove(os.path.join(burned, f))
    os.rmdir(burned)
    print(f'[compose] {base}.mp4')


if __name__ == '__main__':
    main(*sys.argv[1:5])
