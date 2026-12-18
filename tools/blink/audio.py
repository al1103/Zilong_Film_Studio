#!/usr/bin/env python3
"""audio.py TIMELINE.json OUT.wav — music and sound for an "Every Time I BLINK" chapter, made in code.

Reuses the blocky channel's synth and mixer (tools/blocky/audio.py) and maps this channel onto it:
a poof + sparkle chime at every blink (the age events), a beep before the wrist counter speaks,
a whoosh under the sneeze dust. The music style is brief.blink.music (BPM and scale from the blocky
table; an unknown name falls back to the default), deterministic per chapter name.
"""
import copy
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'blocky'))
import audio as blocky  # noqa: E402


def adapt(tl):
    t = copy.deepcopy(tl)
    t['heights'] = t.get('ages', {})                # poof on every blink
    for line in t.get('lines', []):
        if line.get('who') == 'counter':
            line['who'] = 'meter'                     # beep before the counter speaks
    for s in t.get('shots', []):
        props = s.get('props') or []
        s['props'] = {p: True for p in props} if isinstance(props, list) else props
        sfx = list(s.get('sfx', []))
        if s.get('fx') == 'dust':
            sfx.append({'kind': 'whoosh', 'at': 0.3, 'gain': 0.8})
        if s.get('blink'):
            sfx.append({'kind': 'ding', 'at': max(0.0, (s['end'] - s['start']) * s['blink'].get('at', 0.5)), 'gain': 0.7})
        s['sfx'] = sfx
    t['music'] = t.get('brief', {}).get('blink', {}).get('music')
    return t


if __name__ == '__main__':
    tl = adapt(json.load(open(sys.argv[1])))
    blocky.write(sys.argv[2], blocky.make(tl, sys.argv[3] if len(sys.argv) > 3 else None))
    print(f'[blink-audio] {sys.argv[2]}')
