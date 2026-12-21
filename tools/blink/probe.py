#!/usr/bin/env python3
"""probe.py WORK [--full] [--min 1.5] — read what kitchen.py's probes saw and say it plainly (docs/blink.md).

kitchen.py --preview measures, without rendering, every shot flagged "letter": true each 0.1 s: is the gold
letter's box inside the camera view (>= half of it), how tall it is at 1920x1080, and whether something in
front covers it (a ray from the camera). It also checks every shot at 10/50/90 % for actors standing in each other: each person's floor footprint
is a box turned with them (torso 1 deep x 2 wide, with the arms 1.2 x 4, all x scale); torsos that overlap
(or roots nearer than 1.2 x scale) are "inside", arm boxes that overlap are "tight".
It writes WORK/letters.json and WORK/overlap.json; the full render writes WORK/probe/render-*.json per job.
Readable seconds count only samples that are in frame, >= 40 px tall AND at most half covered (readable()); the
preview seconds are re-counted here from the samples letters.json keeps ("rows").

This script prints the letter shots that are off screen or smaller than 40 px, the occluded ones and the close
actor pairs, and exits 1 when the letter is readable for less than --min seconds (make-blink.sh stops there).
Overlaps are warnings only. --full reads the full render's per-frame probes instead (report only) and writes
WORK/letters-full.json.
"""
import argparse
import glob
import json
import os
import sys

MAX_COVER = 0.5   # a letter more than half covered (share of its probe rays blocked) does not read


def readable(r, px=40):
    """One probe sample: the letter reads when it is in frame, >= px tall and at most half covered."""
    return bool(r and r.get('inFrame') and r.get('heightPx', 0) >= px and r.get('occluded', 0) <= MAX_COVER)


def covered(r, px=40):
    return bool(r and r.get('inFrame') and r.get('occluded', 0) > MAX_COVER)


def recount(s, px):
    """Re-derive a shot's seconds from its samples (letters.json "rows"), so the rule above is the one used."""
    rows = s.get('rows')
    if not rows:
        return s
    dt = (s['end'] - s['start']) / len(rows)
    return dict(s, visibleSec=round(sum(readable(r, px) for r in rows) * dt, 2),
                occludedSec=round(sum(covered(r, px) for r in rows) * dt, 2))


def preview(work, need):
    lf, of = os.path.join(work, 'letters.json'), os.path.join(work, 'overlap.json')
    if not os.path.exists(lf):
        print(f'[blink-probe] no {lf}: run kitchen.py --preview first')
        return 1
    L = json.load(open(lf))
    px = L.get('minPx', 40)
    L['shots'] = [recount(s, px) for s in L['shots']]
    for s in L['shots']:
        d = s['end'] - s['start']
        p = s['preview']
        bad = []
        if s['offscreenSec'] > 0.05:
            bad.append(f"off screen {s['offscreenSec']:.1f} s")
        if s['smallSec'] > 0.05:
            bad.append(f"under {px} px {s['smallSec']:.1f} s (max {s['maxHeightPx']:.0f} px)")
        if s['occludedSec'] > 0.05:
            bad.append(f"covered {s['occludedSec']:.1f} s")
        mark = '✓' if not bad else '✗'
        what = ', '.join(bad) if bad else f"{s['maxHeightPx']:.0f} px tall"
        print(f"[blink-probe] {mark} letter shot {s['n']:02d} {s['id']} ({d:.1f} s): readable {s['visibleSec']:.1f} s; {what}; "
              f"preview frame {'in' if p['inFrame'] else 'OUT of'} frame {p['heightPx']:.0f} px")
    total = round(sum(s['visibleSec'] for s in L['shots']), 2)
    if os.path.exists(of):
        pairs = json.load(open(of)).get('pairs', [])
        for w in pairs:
            if w['kind'] == 'inside':
                print(f"[blink-probe] ! shot {w['n']:02d} {w['id']}: {w['a']} and {w['b']} stand INSIDE each other "
                      f"({w['dist']:.2f} apart, bodies overlap {w.get('torso', 0):.2f}, at {w['at'] * 100:.0f} % of the shot): "
                      f"move one with \"off\" (side by side about 2.4 apart, 1.7 is too close)")
        tight = [f"{w['n']:02d} {w['a']}+{w['b']}" for w in pairs if w['kind'] == 'tight']
        if tight:
            print(f"[blink-probe] · arms may touch (check the frame): shot {', '.join(tight)}")
    if total < need:
        print(f'[blink-probe] ✗ the gold letter is readable on screen {total:.2f} s, needs >= {need} s '
              f'(fix the letter shots above: camera az/shift/size, or a prop insert on the letter place)')
        return 1
    print(f'[blink-probe] ✓ gold letter readable {total:.2f} s (>= {need} s)')
    return 0


def full(work, need):
    files = sorted(glob.glob(os.path.join(work, 'probe', 'render-*.json')))
    if not files:
        print('[blink-probe] no full-render probes')
        return 0
    frames, step, fps, px = [], 2, 30, 40
    for f in files:
        d = json.load(open(f))
        frames += d['frames']
        step, fps, px = d.get('step', step), d.get('fps', fps), d.get('minPx', px)
    dt = step / fps
    shots = {}
    close = {}
    for r in frames:
        if 'letter' in r:
            s = shots.setdefault(r['n'], {'id': r['id'], 'vis': 0, 'all': 0, 'covered': 0})
            s['all'] += 1
            s['vis'] += readable(r['letter'], px)
            s['covered'] += covered(r['letter'], px)
        for w in r.get('overlap', []):
            k = (r['n'], w['a'], w['b'])
            if k not in close or w['dist'] < close[k]['dist']:
                close[k] = dict(w, id=r['id'])
    total = sum(s['vis'] for s in shots.values()) * dt
    for n, s in sorted(shots.items()):
        print(f"[blink-probe] letter shot {n:02d} {s['id']}: readable {s['vis'] * dt:.1f} of {s['all'] * dt:.1f} s"
              + (f", covered {s['covered'] * dt:.1f} s" if s['covered'] else ''))
    for (n, a, b), w in sorted(close.items()):
        if w['kind'] == 'inside':
            print(f"[blink-probe] ! shot {n:02d} {w['id']}: {a} and {b} stand inside each other ({w['dist']:.2f} apart)")
    json.dump({'visibleTotal': round(total, 2), 'shots': shots, 'pairs': list(close.values())},
              open(os.path.join(work, 'letters-full.json'), 'w'), indent=1)
    print(f"[blink-probe] {'✓' if total >= need else '✗'} full render: gold letter readable {total:.2f} s (needs {need} s)")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('work')
    ap.add_argument('--full', action='store_true')
    ap.add_argument('--min', type=float, default=1.5)
    a = ap.parse_args()
    sys.exit(full(a.work, a.min) if a.full else preview(a.work, a.min))


if __name__ == '__main__':
    main()
