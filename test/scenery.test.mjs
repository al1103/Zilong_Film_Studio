import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('..', import.meta.url));
const styles = JSON.parse(fs.readFileSync(path.join(root, 'tools/comic-history/scene-styles.json'), 'utf8')).styles;
const py = (code) => spawnSync('python3', ['-c', `import sys; sys.path.insert(0, ${JSON.stringify(path.join(root, 'tools/comic-history'))})\n${code}`], { encoding: 'utf8' });

test('every scene style but the neutral one names the pages it was drawn from', () => {
  for (const [name, style] of Object.entries(styles)) {
    assert.ok(style.says?.length > 20, name);
    if (name === 'plain') continue;
    assert.ok(style.sources?.length, name);
    for (const s of style.sources) assert.ok(/^https:\/\//.test(s.url) && s.says.length > 10, name);
  }
});

test('the detailed stage draws every prop in every style, the same each time, and is far from flat', () => {
  const run = py(`
import json, numpy as np, histprops, scenery
size = (310, 552)
proj = lambda p: (p[0] * size[0], p[1] * size[1])
kinds = list(histprops.SETPIECES) + ['hill', 'water', 'wheat', 'bush', 'fence', 'desk', 'screen', 'shelf', 'window']
for name, st in scenery.STYLES.items():
    for g, indoor in (((224, 230, 236), False), ((150, 176, 120), False), ((206, 184, 142), False), ((70, 110, 150), False), ((150, 112, 78), True)):
        props = [{'kind': k, 'at': [0.1 + 0.8 * (i % 5) / 4, 0.6 + 0.07 * (i // 5)], 'w': 0.24, 'h': 0.12, **({'side': 'A'} if i % 3 == 0 else {})} for i, k in enumerate(kinds)]
        panel = {'id': 'x', 'sky': (176, 204, 222), 'ground': g, 'horizon': 0.55, 'indoor': indoor, 'props': props}
        img, unknown = scenery.paint(size, panel, st, 5, proj, histprops.setpiece, lambda s: (110, 147, 214))
        assert not unknown, unknown
        a = np.asarray(img, float)
        assert a.std() > 12, (name, g)
bare = {'id': 'y', 'sky': (96, 110, 146), 'ground': (224, 230, 236), 'horizon': 0.58, 'props': []}
one = [np.asarray(scenery.paint(size, bare, scenery.STYLES['plain'], 9, proj, histprops.setpiece, None)[0]) for _ in range(2)]
assert (one[0] == one[1]).all()
print('ok')`);
  assert.equal(run.status, 0, run.stderr);
  assert.match(run.stdout, /ok/);
});

test('comic.detail is the default, and the old flat stage stays one switch away', () => {
  assert.equal(JSON.parse(fs.readFileSync(path.join(root, 'opuscraft.config.json'), 'utf8')).comic.detail, true);
  const src = fs.readFileSync(path.join(root, 'tools/comic-history/render.py'), 'utf8');
  assert.match(src, /COMIC_DETAIL/);
  assert.match(src, /above_caption/);
});
