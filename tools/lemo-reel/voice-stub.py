"""Voice timings for oscilloscope-math without its TTS voice.

The demo's subtitles read out/voice/words.json and dur.json, which its build writes from Kokoro
voice clips (not in git). This rebuilds both from the style's own .srt so the picture's subtitles
land where they do in the upstream film; film.py reads them from XPM_VOICE.
Usage: python3 voice-stub.py <styles/oscilloscope-math> <out dir>
       python3 voice-stub.py --dur <styles/colored-pencil> <demo/out/voice>
"""
import json, os, re, sys

def srt_cues(path):
    t = lambda h, m, s, ms: int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000
    pat = re.compile(r'(\d+):(\d+):(\d+),(\d+)\s*-->\s*(\d+):(\d+):(\d+),(\d+)')
    return [(t(*m.groups()[:4]), t(*m.groups()[4:])) for m in pat.finditer(open(path, encoding='utf-8').read())]

def stub(style_dir):
    demo = os.path.join(style_dir, 'demo')
    vo = json.load(open(os.path.join(demo, 'timeline.json')))['vo']
    subs = json.load(open(os.path.join(demo, 'voice', 'subs.json')))
    srt = [f for f in os.listdir(style_dir) if f.endswith('.srt')][0]
    cues = srt_cues(os.path.join(style_dir, srt))
    if len(cues) != len(subs) or any(c['from'] != 0 for c in subs):
        raise SystemExit('subs.json and the .srt no longer line up one cue per line')
    words, dur = {}, {}
    for i, (c, (a, b)) in enumerate(zip(subs, cues)):
        L = c['line']
        words[L] = [['w', 0.0, 0.0] for _ in range(c['to'] + 1)]
        # film.py: cue end = max(start + 1.8, t0 + dur + 0.25 + 0.35), capped by the next cue
        dur[L] = round(max(0.1, b - 0.6 - vo[L]), 3)
    return words, dur

def dur_only(style_dir):
    """out/voice/dur.json for a page that times each subtitle as max(1.8, dur + 0.6) from its start,
    capped by the next one (colored-pencil): voice/lines.json ids in order, one .srt cue per line."""
    lines = json.load(open(os.path.join(style_dir, 'demo', 'voice', 'lines.json')))
    srt = [f for f in os.listdir(style_dir) if f.endswith('.srt')][0]
    cues = srt_cues(os.path.join(style_dir, srt))
    if len(cues) != len(lines):
        raise SystemExit('voice/lines.json and the .srt do not line up one cue per line')
    return {l['id']: round(max(0.1, b - a - 0.6), 3) for l, (a, b) in zip(lines, cues)}

if __name__ == '__main__':
    if sys.argv[1] == '--dur':
        os.makedirs(sys.argv[3], exist_ok=True)
        json.dump(dur_only(sys.argv[2]), open(os.path.join(sys.argv[3], 'dur.json'), 'w'))
        print('voice stub: dur.json'); sys.exit(0)
    words, dur = stub(sys.argv[1])
    os.makedirs(sys.argv[2], exist_ok=True)
    json.dump(words, open(os.path.join(sys.argv[2], 'words.json'), 'w'))
    json.dump(dur, open(os.path.join(sys.argv[2], 'dur.json'), 'w'))
    print('voice stub: %d lines' % len(dur))
