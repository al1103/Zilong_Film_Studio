"""Writes every puppet sprite the film needs, once, and frames.json (which sprite stands where)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import base as B  # noqa: E402
import sprites as SP  # noqa: E402


def bake(film, parts, work):
    story = B.module(film, 'story')
    walker = SP.Posed(parts)
    os.makedirs(os.path.join(work, 'sprites'), exist_ok=True)
    index, frames = {}, []
    for i in range(B.frame_count(story)):
        row = {}
        for who in ('actor', 'shadow'):
            s = getattr(story, who)(i / B.FPS)
            k = SP.key(s)
            if k not in index:
                p = os.path.abspath(os.path.join(work, 'sprites', f'{len(index):04d}.png'))
                walker.sprite(s).save(p, compress_level=1)
                index[k] = p
            row[who] = dict(png=index[k], x=s['x'], y=s['y'])
        frames.append(row)
    with open(os.path.join(work, 'frames.json'), 'w') as f:
        json.dump(frames, f)
    return len(index)
