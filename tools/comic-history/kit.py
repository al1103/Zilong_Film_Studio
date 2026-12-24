#!/usr/bin/env python3
"""kit.py — the publishing kit for a finished comic-history film (Shorts lessons,
shotcraft/retention-rules.json "kit").

Usage: python3 tools/comic-history/kit.py BRIEF.json TIMELINE.json VIDEO.mp4 [OUT_BASE]

OUT_BASE defaults to the video path without .mp4. Writes:
  OUT_BASE.srt            the captions as shown (for the voice you record yourself)
  OUT_BASE.kit.md         title, description and tags to paste when publishing
  OUT_BASE-thumb-1.png    three thumbnails: a frame with 2-4 big words that add to
  OUT_BASE-thumb-2.png    the title instead of repeating it, readable when small
  OUT_BASE-thumb-3.png
  OUT_BASE.kit.json       what was made and any problems (tools/qa-video.mjs --kit reads it)

The brief may carry "publish": {"title", "description", "tags": [...],
"thumbnails": [{"text": "2-4 WORDS", "at": seconds}, ...]}. Whatever it leaves
out is made from the brief: the hook, the twist and the payoff beats give the
frames, and the film's own cards (numbers, stamps) give the words.
Prints JSON with the files and any problems. Needs Pillow and ffmpeg.

--text-only writes the .srt, .kit.md and .kit.json before there is any video (no
thumbnails; VIDEO is only used for the file names), for tools/preflight checks.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, 'fonts')
RULES_PATH = os.path.join(HERE, '..', '..', 'shotcraft', 'retention-rules.json')
INK = (43, 34, 25)
CARD = (245, 233, 196)
STOP = {'the', 'a', 'an', 'of', 'at', 'in', 'on', 'to', 'and', 'or', 'how', 'did', 'does', 'why', 'what',
        'is', 'was', 'its', 'it', 'one', 'by', 'for', 'with', 'vs'}



def caps(text):
    """Upper-case for cards and thumbnails, but keep micro units: "µs".upper() is "ΜS"."""
    # a unit written after the micro sign stays as written: "38 µs" -> "38 µs", not "38 µS" (siemens)
    return ' '.join(w if w.startswith('\u00b5') else w.upper() for w in str(text).split(' '))

def srt_time(t):
    ms = int(round(max(0.0, t) * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f'{h:02d}:{m:02d}:{s:02d},{ms:03d}'


def srt(captions):
    out = []
    for n, (a, b, text) in enumerate(captions, start=1):
        out.append(f'{n}\n{srt_time(a)} --> {srt_time(b)}\n{text}\n')
    return '\n'.join(out)


def words(text):
    return {w for w in re.findall(r"[a-z0-9][a-z0-9',]*", text.lower()) if w not in STOP}


def title_overlap(text, title):
    """Share of the thumbnail's words that the title already says."""
    w = words(text)
    if not w:
        return 0.0
    tw = {re.sub(r'(ing|ed|es|s)$', '', x) for x in words(title)}
    return sum(1 for x in w if re.sub(r'(ing|ed|es|s)$', '', x) in tw) / len(w)


def beat_index(brief, role, default):
    for i, beat in enumerate(brief['beats']):
        if beat.get('role') == role:
            return i
    return default


def card_words(brief, beat):
    """Short words the film already shows in a beat: number pairs, then stamps."""
    events = brief['beats'][beat].get('events', [])
    nums = [e['text'] for e in events if e.get('do') == 'number']
    out = []
    if len(nums) >= 2:
        out.append(f'{nums[0]} vs {nums[1]}')
    out += [e['text'] for e in events if e.get('do') == 'stamp']
    out += nums
    return [t for t in out if 1 <= len(t.split()) <= 4]


def plan_thumbnails(brief, timeline, count):
    pub = brief.get('publish', {})
    title = pub.get('title') or brief.get('title', '')
    beats = timeline['beats']
    picks = [beat_index(brief, 'hook', 0), beat_index(brief, 'twist', len(beats) // 2),
             beat_index(brief, 'payoff', len(beats) - 1)]
    given = pub.get('thumbnails', [])
    plans, used = [], set()
    for k in range(count):
        spec = given[k] if k < len(given) else {}
        beat = picks[k % len(picks)]
        at = float(spec['at']) if 'at' in spec else min(beats[beat] + 1.8, timeline['end'] - 0.2)
        text = spec.get('text')
        if not text:
            pool = card_words(brief, beat) + [w for b in range(len(beats)) for w in card_words(brief, b)]
            text = next((t for t in pool if caps(t) not in used and title_overlap(t, title) <= 0.5), None)
            text = text or ['HOW?', 'THE TRAP', 'THE END'][k % 3]
        used.add(caps(text))
        plan = {'at': round(at, 2), 'text': caps(text)}
        if spec.get('frame'):                   # a clean frame the renderer saved (habit.py: no words, no HUD)
            plan['frame'] = spec['frame']
        plans.append(plan)
    return plans


def fit_font(text, width, start=190, least=90, face='OldStandard-Bold.ttf'):
    size = start
    while size > least:
        f = ImageFont.truetype(os.path.join(FONTS, face), size)
        if ImageDraw.Draw(Image.new('L', (1, 1))).textlength(text, font=f) <= width:
            return f
        size -= 6
    return ImageFont.truetype(os.path.join(FONTS, face), least)


def wrap(text, n):
    w = text.split()
    if n == 1 or len(w) < 2:
        return [text]
    cut = (len(w) + 1) // 2
    return [' '.join(w[:cut]), ' '.join(w[cut:])]


def thumbnail(frame_path, text, out_path, look='paper'):
    """The paper look: ink words on a cream card. The kinetic look (comic.look):
    white and yellow heavy sans on an ink card with rounded corners."""
    img = Image.open(frame_path).convert('RGB')
    W, H = img.size
    kinetic = look in ('kinetic', '3d')
    face = 'Inter-Black.otf' if kinetic else 'OldStandard-Bold.ttf'
    lines = wrap(text, 2 if len(text) > 12 else 1)
    f = min((fit_font(line, W * 0.8, face=face) for line in lines), key=lambda x: x.size)
    d = ImageDraw.Draw(img)
    lh = int(f.size * 1.08)
    box_w = max(d.textlength(line, font=f) for line in lines) + 90
    box_h = lh * len(lines) + 70
    x0, y0 = (W - box_w) / 2, H * 0.24
    if kinetic:
        d.rounded_rectangle((x0 + 16, y0 + 16, x0 + box_w + 16, y0 + box_h + 16), 30, fill=(0, 0, 0))
        d.rounded_rectangle((x0, y0, x0 + box_w, y0 + box_h), 30, fill=(20, 20, 30), outline=(255, 255, 255), width=8)
    else:
        d.rectangle((x0 + 14, y0 + 14, x0 + box_w + 14, y0 + box_h + 14), fill=(40, 30, 22))
        d.rectangle((x0, y0, x0 + box_w, y0 + box_h), fill=CARD, outline=INK, width=8)
    for n, line in enumerate(lines):
        fill = ((255, 214, 60) if n == len(lines) - 1 else (255, 255, 255)) if kinetic else INK
        d.text((W / 2, y0 + 35 + lh * n + lh / 2), line, font=f, fill=fill, anchor='mm')
    img.save(out_path)
    return {'path': out_path, 'textPx': f.size, 'lines': len(lines)}


def frame_at(video, t, path):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.2f}', '-i', video, '-frames:v', '1', path], check=True)


def describe(brief):
    beats = brief['beats']
    hook = beats[0].get('narration', '')
    second = beats[1].get('narration', '') if len(beats) > 1 else ''
    first = re.split(r'(?<=[.!?])\s+', second.strip())[0] if second else ''
    return f'{hook} {first}'.strip()


def tags(brief):
    sides = [str(v.get('name')) for v in brief.get('comic', {}).get('sides', {}).values() if v.get('name')]
    base = [brief.get('name', '').replace('-', ' '), 'history', 'battle', 'map', 'shorts']
    seen, out = set(), []
    for t in base + sides:
        k = t.lower().strip()
        if k and k not in seen:
            seen.add(k)
            out.append(k)
    return out


HEALTH_WORDS = re.compile(r'\b(heart|walk|walking|jog|jogging|run|running|steps|stairs|blood|muscle|health|exercise|'
                          r'calorie|weight|sleep|diet|habit)\b', re.I)


def music_info(brief, timeline):
    """Where the film's music comes from, for the kit and docs/youtube-policy.md."""
    pub = brief.get('publish', {}).get('music')
    if isinstance(pub, dict) and pub.get('source'):
        return {k: pub[k] for k in ('source', 'licence', 'credit', 'variant') if k in pub}
    if isinstance(timeline.get('music'), dict):          # habit.py writes {source, variant}
        return dict(timeline['music'])
    # comic-history timelines keep the score's name there ("march", "mystery", ...)
    score = timeline.get('music') if isinstance(timeline.get('music'), str) else brief.get('comic', {}).get('music', 'march')
    return {'source': 'original, made in code (tools/comic-history/audio.py)', 'variant': score}


def ai_disclosure(brief):
    """The answer for YouTube Studio's "Altered or synthetic content" question (docs/youtube-policy.md).
    Our films are drawn or rendered in code and look clearly unreal, which YouTube says needs no
    disclosure. publish.realistic true (a lifelike person, place or event that did not happen, or
    AI-made music as the focus) or publish.aiDisclosure "yes" makes it Yes."""
    pub = brief.get('publish', {})
    answer = str(pub.get('aiDisclosure', '')).lower()
    if pub.get('realistic') or answer == 'yes':
        return 'Yes', 'it shows something realistic that did not happen or was made with AI'
    return 'No', 'animated and clearly not real (drawn/rendered in code); no real person, place or event is faked'


def upload_section(brief, timeline, text):
    """What to set in YouTube Studio when uploading (docs/youtube-policy.md)."""
    ai, why = ai_disclosure(brief)
    m = music_info(brief, timeline)
    music = m['source'] + (f" ({m['variant']})" if m.get('variant') else '')
    if m.get('licence'):
        music += f"; licence: {m['licence']}"
    if m.get('credit'):
        music += f"; credit in the description: {m['credit']}"
    elif 'original' in m['source']:
        music += '; no licence or credit needed'
    lines = ['## YouTube upload',
             f'- AI use / altered or synthetic content: {ai} ({why})',
             f'- Music and sound: {music}',
             '- Made for kids: No',
             '- Paid promotion: No',
             '- Upload the no-voice cut with your own voice; never the narrated reference (machine voice)',
             '- Before uploading, add one thing only you would say (your view or experience) to the voice-over and the pinned comment',
             '- Watch it next to your last three uploads: if it looks or sounds like the same video again, do not upload it']
    if HEALTH_WORDS.search(text):
        lines.append('- Health: keep "not medical advice" in the description; every number must be in the .facts.md')
    return '\n'.join(lines) + '\n'


def main(argv):
    text_only = '--text-only' in argv
    argv = [a for a in argv if a != '--text-only']
    if len(argv) < 3:
        print(__doc__)
        return 1
    brief_path, timeline_path, video = argv[:3]
    base = argv[3] if len(argv) > 3 else re.sub(r'\.mp4$', '', video)
    brief = json.load(open(brief_path))
    timeline = json.load(open(timeline_path))
    rules = json.load(open(RULES_PATH)) if os.path.exists(RULES_PATH) else {}
    kit_rules = rules.get('kit', {})
    count = int(kit_rules.get('thumbnails', 3))
    max_overlap = float(kit_rules.get('maxTitleOverlap', 0.5))
    pub = brief.get('publish', {})
    title = pub.get('title') or brief.get('title') or brief.get('name', '')
    problems = []

    with open(base + '.srt', 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(srt(timeline['captions']))

    tag_list = pub.get('tags') or tags(brief)
    desc = pub.get('description') or describe(brief)
    with open(base + '.kit.md', 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(f'# {title}\n\n## Title\n{title}\n\n## Description\n{desc}\n\n## Tags\n{", ".join(tag_list)}\n\n'
                 f'## Thumbnails\n')
        plans = plan_thumbnails(brief, timeline, count)
        for n, p in enumerate(plans, start=1):
            fh.write(f'{n}. "{p["text"]}" on the frame at {p["at"]}s: {os.path.basename(base)}-thumb-{n}.png\n')
        fh.write(f'\n## Captions\n{os.path.basename(base)}.srt\n')
        fh.write('\n' + upload_section(brief, timeline, f'{title} {desc} {" ".join(tag_list)}'))

    thumbs = []
    with tempfile.TemporaryDirectory() as tmp:
        for n, p in enumerate(plans, start=1):
            if not text_only:
                frame = p.get('frame') if p.get('frame') and os.path.isfile(p['frame']) else os.path.join(tmp, f'f{n}.png')
                if frame.startswith(tmp):
                    frame_at(video, p['at'], frame)
                info = thumbnail(frame, p['text'], f'{base}-thumb-{n}.png', timeline.get('look', 'paper'))
            else:
                info = {}
            info.update({k: v for k, v in p.items() if k != 'frame'})
            n_words = len(p['text'].split())
            if not 1 <= n_words <= 4:
                problems.append(f'thumbnail {n} has {n_words} words: keep it to 2-4 big words')
            if title_overlap(p['text'], title) > max_overlap:
                problems.append(f'thumbnail {n} "{p["text"]}" repeats the title: say something the title does not')
            thumbs.append(info)
    result = {'srt': base + '.srt', 'kit': base + '.kit.md', 'thumbnails': thumbs, 'problems': problems,
              'music': music_info(brief, timeline), 'aiDisclosure': ai_disclosure(brief)[0]}
    with open(base + '.kit.json', 'w') as fh:
        json.dump(result, fh, indent=1)
    print(json.dumps(result))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
