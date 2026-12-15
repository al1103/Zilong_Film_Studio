#!/usr/bin/env python3
"""Split a finished comic film into hooked parts (docs/longform.md, "Parts").

A brief may carry
    "parts": {"at": 14, "tease": {beat}, "opener": {beat}}
"at" is the beat that opens part 2; an optional "publish": [{...}, {...}] gives
each part its own publish fields (thumbnails with "at" in that part's seconds). "tease" is one extra beat that closes part 1
(a one-line pull into part 2) and "opener" one extra beat that opens part 2 (a
"Part 2" card and a one-line hook recap, so a viewer who missed part 1 is not
dropped into the middle of the story). Both are ordinary beats with narration,
camera and events; the full film never shows them.

    parts.py briefs <brief.json> <dir>
        writes <dir>/tease.json and <dir>/opener.json, one-beat briefs that
        tools/comic-history/parts.sh renders like any other film.
    parts.py join <brief.json> <full-work> <tease-work> <opener-work> <film.mp4> <out-base>
        cuts the full film at beat "at" (frame exact) and writes
        <out-base>-part1.mp4 / -part2.mp4 (picture and sound of film.mp4),
        <out-base>-no-voice-part1.mp4 / -part2.mp4 (the music-only cut, when
        film-no-voice.mp4 exists), and for each part a narrated brief and a
        timeline (for kit.py and qa-video), so the .srt follows the part.
"""
import copy
import json
import os
import subprocess
import sys

FPS = 30


def load(path):
    with open(path) as fh:
        return json.load(fh)


def save(path, data):
    with open(path, 'w') as fh:
        json.dump(data, fh, indent=1, ensure_ascii=False)
        fh.write('\n')


def mini_brief(brief, beat, name):
    out = copy.deepcopy(brief)
    out.pop('parts', None)
    out['name'] = f"{brief.get('name', 'film')}-{name}"
    out['beats'] = [copy.deepcopy(beat)]
    return out


def briefs(brief_path, out_dir):
    brief = load(brief_path)
    parts = brief.get('parts')
    if not parts:
        print('[parts] the brief has no "parts"', file=sys.stderr)
        return 1
    os.makedirs(out_dir, exist_ok=True)
    for key in ('tease', 'opener'):
        save(os.path.join(out_dir, f'{key}.json'), mini_brief(brief, parts[key], key))
    return 0


def shift_captions(captions, offset, lo=None, hi=None):
    out = []
    for a, b, text in captions:
        if lo is not None and a < lo - 1e-6:
            continue
        if hi is not None and a >= hi - 1e-6:
            continue
        if hi is not None:
            b = min(b, hi)
        out.append([a + offset, b + offset, text])
    return out


def part_timeline(full, pieces):
    """pieces: (timeline, start, end, offset) in order; returns a timeline for the part."""
    beats, segments, vo, captions, transitions = [], [], [], [], []
    for tl, start, end, offset in pieces:
        for i, seg in enumerate(tl['segments']):
            if start - 1e-6 <= seg < end - 1e-6:
                segments.append(seg - start + offset)
                beats.append(tl['beats'][i] - start + offset)
                vo.append(tl['vo'][i])
        captions += shift_captions(tl['captions'], offset - start, start, end)
        transitions += [{**tr, 't': tr['t'] - start + offset} for tr in tl.get('transitions', []) if start - 1e-6 <= tr['t'] < end - 1e-6]
    last = pieces[-1]
    end = last[2] - last[1] + last[3]
    out = {k: v for k, v in full.items() if k not in ('events',)}
    out.update(beats=beats, segments=segments, vo=vo, captions=captions, transitions=transitions,
               end=end, frames=int(round(end * FPS)), dark=[])
    return out


def has_audio(path):
    probe = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index',
                            '-of', 'csv=p=0', path], capture_output=True, text=True)
    return bool(probe.stdout.strip())


def cut(first, first_range, second, second_range, out, crf):
    """Joins first[a:b] and second[c:d] (seconds, frame exact) with a short audio fade at the seam."""
    def piece(i, rng):
        a, b = rng
        fa, fb = int(round(a * FPS)), int(round(b * FPS))
        v = f'[{i}:v]trim=start_frame={fa}:end_frame={fb},setpts=PTS-STARTPTS,fps={FPS}[v{i}]'
        dur = (fb - fa) / FPS
        aa = f'[{i}:a]atrim=start={fa / FPS}:end={fb / FPS},asetpts=PTS-STARTPTS,' \
             f'afade=t=in:st=0:d=0.15,afade=t=out:st={max(0, dur - 0.25):.3f}:d=0.25[a{i}]'
        return v + ';' + aa
    graph = ';'.join([piece(0, first_range), piece(1, second_range), '[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]'])
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', first, '-i', second, '-filter_complex', graph,
                    '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-preset', 'medium', '-crf', str(crf),
                    '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', out],
                   check=True)


def join(brief_path, full_work, tease_work, opener_work, film, base):
    brief = load(brief_path)
    at = int(brief['parts']['at'])
    crf = int(os.environ.get('GRADE_CRF', 23))
    full = load(os.path.join(full_work, 'timeline.json'))
    tease = load(os.path.join(tease_work, 'timeline.json'))
    opener = load(os.path.join(opener_work, 'timeline.json'))
    narrated = load(os.path.join(full_work, 'narrated.json'))
    tease_beat = load(os.path.join(tease_work, 'narrated.json'))['beats'][0]
    opener_beat = load(os.path.join(opener_work, 'narrated.json'))['beats'][0]
    split = int(round(full['segments'][at] * FPS)) / FPS
    end = full['end']

    stem = film[:-4] if film.endswith('.mp4') else film
    variants = [('', film, os.path.join(tease_work, 'clip.mp4'), os.path.join(opener_work, 'clip.mp4'))]
    if os.path.exists(stem + '-no-voice.mp4'):
        variants.append(('-no-voice', stem + '-no-voice.mp4', os.path.join(tease_work, 'clip-no-voice.mp4'),
                         os.path.join(opener_work, 'clip-no-voice.mp4')))
    written = []
    for tag, whole, tease_clip, opener_clip in variants:
        for clip in (whole, tease_clip, opener_clip):
            if not has_audio(clip):
                raise SystemExit(f'[parts] no audio in {clip}')
        p1, p2 = f'{base}{tag}-part1.mp4', f'{base}{tag}-part2.mp4'
        cut(whole, (0, split), tease_clip, (0, tease['end']), p1, crf)
        cut(opener_clip, (0, opener['end']), whole, (split, end), p2, crf)
        written += [p1, p2]

    def part_brief(n, beats):
        b = copy.deepcopy(narrated)
        b.pop('parts', None)
        b['beats'] = beats
        pub = b.setdefault('publish', {})
        title = pub.get('title') or b.get('title') or b.get('name', '')
        pub['title'] = f'{title} (Part {n})'
        # Thumbnail words picked for the whole film may belong to the other part:
        # let kit.py pick them from this part's own cards.
        pub.pop('thumbnails', None)
        extra = (brief['parts'].get('publish') or [{}, {}])[n - 1] or {}
        pub.update(extra)
        b['part'] = n
        return b

    pieces1 = [(full, 0, split, 0), (tease, 0, tease['end'], split)]
    pieces2 = [(opener, 0, opener['end'], 0), (full, split, end, opener['end'])]
    for n, beats, pieces in ((1, narrated['beats'][:at] + [tease_beat], pieces1),
                             (2, [opener_beat] + narrated['beats'][at:], pieces2)):
        save(f'{base}-part{n}.narrated.json', part_brief(n, beats))
        save(f'{base}-part{n}.timeline.json', part_timeline(full, pieces))
    print(json.dumps({'split': split, 'files': written}))
    return 0


def main(argv):
    if argv[:1] == ['briefs'] and len(argv) == 3:
        return briefs(*argv[1:])
    if argv[:1] == ['join'] and len(argv) == 7:
        return join(*argv[1:])
    print(__doc__)
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
