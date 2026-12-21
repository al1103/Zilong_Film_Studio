#!/usr/bin/env python3
"""loudness.py IN.wav OUT.wav [--target -14] [--tol 0.2] [--tp -1.0] — the blink delivery's loudness (docs/blink.md).

The chapters are sound effects over a quiet room (loudness range ~13-18 LU), so a gain + peak limiter measured
three times (tools/comic-history/loudness.sh) stopped short: the limiter eats most of each step and the mp4s
landed at -14.9 to -15.3 LUFS. This one keeps going until it lands:

  1. gain + look-ahead limiter (ffmpeg alimiter) at the ceiling, measure the integrated loudness (ebur128);
  2. next gain by the secant through the last two passes (the limiter flattens the slope), up to 12 passes,
     until the WAV is within --tol of --target;
  3. encode it the way compose.py does (AAC 192k) and measure that: if the AAC true peak is above --tp, lower
     the ceiling by the excess and go again; if the AAC integrated drifted, nudge the target by the drift.

--check FILE measures a delivered file (wav or mp4) and exits 1 when it is outside target +- 0.5 LU or its true
peak is above --tp (make-blink.sh prints it after the mux).
"""
import argparse
import os
import re
import subprocess
import sys
import tempfile


def measure(path):
    """Integrated loudness (LUFS) and true peak (dBTP) of a file's audio."""
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-map', 'a:0', '-af',
                        'ebur128=peak=true:framelog=quiet', '-f', 'null', '-'], capture_output=True, text=True, check=False)
    s = r.stderr[r.stderr.rfind('Summary:'):]
    i = re.search(r'I:\s+(-?[\d.]+|-inf) LUFS', s)
    p = re.search(r'Peak:\s+(-?[\d.]+|-inf) dBFS', s)
    if not i or not p:
        sys.exit(f'[blink-loudness] could not measure {path}:\n{r.stderr[-800:]}')
    return float(i.group(1)), float(p.group(1))


def render(src, dst, gain, ceil_db):
    lim = 10 ** (ceil_db / 20)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-af',
                    f'volume={gain:.3f}dB,alimiter=limit={lim:.4f}:attack=5:release=60:level=false',
                    '-ar', '48000', '-c:a', 'pcm_s16le', dst], check=True)


def aac(src, dst):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-c:a', 'aac', '-b:a', '192k', dst], check=True)


def land(src, dst, target, tol, ceil_db, passes=12):
    """Gain + limiter passes until the integrated loudness is within tol of target. Returns (gain, I)."""
    i0, _ = measure(src)
    pts = []
    g = target - i0
    for _ in range(passes):
        render(src, dst, g, ceil_db)
        i, _tp = measure(dst)
        pts.append((g, i))
        if abs(i - target) <= tol:
            break
        if len(pts) >= 2 and abs(pts[-1][0] - pts[-2][0]) > 1e-3:
            slope = (pts[-1][1] - pts[-2][1]) / (pts[-1][0] - pts[-2][0])
        else:
            slope = 0.6
        slope = min(1.0, max(0.15, slope))
        g = min(40.0, g + (target - i) / slope)
    return pts[-1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('dst', nargs='?')
    ap.add_argument('--target', type=float, default=-14.0)
    ap.add_argument('--tol', type=float, default=0.2)
    ap.add_argument('--tp', type=float, default=-1.0, help='true peak ceiling of the AAC delivery (dBTP)')
    ap.add_argument('--check', action='store_true', help='measure SRC only; exit 1 outside target +- 0.5 or over --tp')
    a = ap.parse_args()
    if a.check:
        i, tp = measure(a.src)
        ok = abs(i - a.target) <= 0.5 and tp <= a.tp
        print(f"[blink-loudness] {'✓' if ok else '✗'} {os.path.basename(a.src)}: {i:.1f} LUFS integrated "
              f"(target {a.target} +- 0.5), true peak {tp:.1f} dBTP (max {a.tp})")
        sys.exit(0 if ok else 1)
    if not a.dst:
        ap.error('OUT.wav is needed unless --check')
    ceil_db, aim = a.tp - 1.5, a.target   # AAC adds ~0.5-1.5 dB of inter-sample peak over the PCM ceiling
    with tempfile.TemporaryDirectory() as tmp:
        m4a = os.path.join(tmp, 'test.m4a')
        for _ in range(4):
            g, i = land(a.src, a.dst, aim, a.tol, ceil_db)
            aac(a.dst, m4a)
            ai, atp = measure(m4a)
            print(f'[blink-loudness] gain {g:+.1f} dB, ceiling {ceil_db:.1f} dBFS: wav {i:.2f} LUFS, AAC {ai:.2f} LUFS {atp:.1f} dBTP')
            again = False
            if atp > a.tp - 0.1:
                ceil_db -= atp - a.tp + 0.3
                again = True
            if abs(ai - a.target) > a.tol:
                aim += a.target - ai
                again = True
            if not again:
                break
    print(f'[blink-loudness] {a.dst}: {ai:.1f} LUFS, true peak {atp:.1f} dBTP after AAC (target {a.target}, max {a.tp})')
    if abs(ai - a.target) > 0.5 or atp > a.tp:
        sys.exit('[blink-loudness] ✗ could not land the target')


if __name__ == '__main__':
    main()
