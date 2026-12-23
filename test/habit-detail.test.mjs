import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { spawnSync } from 'node:child_process';

// The detailed sets of the 100-day videos (habit.detail, tools/comic-history/backdrop.py, owner 23/12).
const cwd = new URL('..', import.meta.url);
const py = (code, env = {}) => spawnSync('python3', ['-c', `import sys\nsys.path.insert(0, 'tools/comic-history')\n${code}`], { cwd, encoding: 'utf8', env: { ...process.env, ...env } });
const probe = py('import numpy, PIL');
const skip = probe.status !== 0 && 'needs python3 with numpy and Pillow';

test('habit.detail is on by default and HABIT_DETAIL turns it off for one run', { skip }, () => {
  const config = JSON.parse(fs.readFileSync(new URL('../opuscraft.config.json', import.meta.url), 'utf8'));
  assert.equal(config.habit.detail, true);
  const run = py("import backdrop as B\nprint(B.enabled({}), B.enabled({'HABIT_DETAIL': '0'}), B.enabled({'HABIT_DETAIL': '1'}))");
  assert.equal(run.stdout.trim(), 'True False True', run.stderr);
});

test('the scrolling strips wrap without a seam and are the same on every build', { skip }, () => {
  const run = py(`
import json
import numpy as np, backdrop as B
out = {}
for name, make in (('far', lambda: B.far_city('day')), ('near', lambda: B.near_city('dusk')), ('shops', lambda: B.shops('day')),
                   ('pave', lambda: B.pavement('day', 182, 140)), ('road', lambda: B.road('day', 500)), ('verge', lambda: B.verge('day'))):
    a = np.asarray(make()).astype(float)
    B._CACHE.clear()
    same = bool((np.asarray(make()) == a).all())
    a = a[..., :3] * a[..., 3:] / 255
    step = np.abs(np.diff(a, axis=1)).mean((0, 2))
    out[name] = [same, float(np.abs(a[:, 0] - a[:, -1]).mean()), float(step.max())]
print(json.dumps(out))`);
  assert.equal(run.status, 0, run.stderr);
  for (const [name, [same, seam, most]] of Object.entries(JSON.parse(run.stdout))) {
    assert.ok(same, `${name} changes from one build to the next`);
    assert.ok(seam <= most * 1.05, `${name}: seam ${seam.toFixed(1)} against ${most.toFixed(1)} inside the strip`);
  }
});

test('the detailed stairs loop with the climb, and the set stays calmer than the walker', { skip }, () => {
  const run = py(`
import json
import numpy as np, figure as F
from PIL import Image
S = F.Scenes(True)
def st(t):
    im = Image.new('RGBA', (F.W, F.H), (200, 200, 200, 255))
    S.stairs(im, t, 0.34 * F.H, 0.69 * F.H, 500, False, True, 1.2, 'day')
    return np.asarray(im)[..., :3].astype(float)
e = 1e-4
wrap, frame = np.abs(st(1.2 - e) - st(1.2 + e)).mean(), np.abs(st(0.6) - st(0.6 + 1 / 30)).mean()
def spread(detail):                                   # contrast of the set around the walker, no walker drawn
    im = Image.new('RGBA', (F.W, F.H), (0, 0, 0, 255))
    keep, F.walker = F.walker, lambda *a, **k: {}
    F.Scenes(detail).street(im, 1.0, 1.0, {'sky': 'day', 'mood': 'steady', 'sky_f': 0.3})
    F.walker = keep
    g = np.asarray(im.convert('L')).astype(float)[int(0.40 * F.H):int(0.66 * F.H), int(0.25 * F.W):int(0.7 * F.W)]
    return float(g.std()), float(np.abs(np.diff(g, axis=1)).mean())
print(json.dumps(dict(wrap=wrap, frame=frame, new=spread(True), old=spread(False))))`);
  assert.equal(run.status, 0, run.stderr);
  const r = JSON.parse(run.stdout);
  assert.ok(r.wrap < 0.15 * r.frame, `stairs jump at the end of a cycle: ${r.wrap} against ${r.frame} a frame`);
  assert.ok(r.new[1] > 2 * r.old[1], `the detailed street should carry more detail: ${r.new[1]} against ${r.old[1]}`);
  assert.ok(r.new[0] < 45, `the street behind the walker is too contrasty: spread ${r.new[0]}`);
});
