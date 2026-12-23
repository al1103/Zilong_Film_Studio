// What makes a new drawn film good on its first render (owner 23/12): soft limbs, a wave that keeps moving,
// streets with people. Each is in the shared renderer, so no brief has to ask for it.
import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';

const py = (code) => {
  const run = spawnSync('python3', ['-c', `import sys; sys.path.insert(0, 'tools/comic-history')\n${code}`], { encoding: 'utf8' });
  assert.equal(run.status, 0, run.stderr);
  return run.stdout.trim();
};

test('a street scene gets passers-by in the film\'s own outfits, unless the brief says no', () => {
  const out = py(`
import json, flatcast
street = {'kind': 'scene', 'id': 's', 'props': [{'kind': 'house'}, {'kind': 'house'}]}
brief = {'comic': {'sides': {'C': {'puppet': {'flat': {'outfit': 'clerk-1814'}}}}, 'panels': [street]}}
on = flatcast.passersby(brief)
brief['comic']['extras'] = False
indoor = {'comic': {'sides': brief['comic']['sides'], 'panels': [dict(street, indoor=True)]}}
print(json.dumps([len(on), sorted({s['puppet']['flat']['outfit'] for _, s in on}), flatcast.passersby(brief), flatcast.passersby(indoor)]))`);
  assert.deepEqual(JSON.parse(out), [4, ['clerk-1814'], [], []]);
});

test('drawn characters bend soft limbs and the liquid is different in every frame', () => {
  const out = py(`
import json, tempfile, os
from PIL import Image, ImageDraw
import flatcast, puppet, motion
d = tempfile.mkdtemp()
flatcast.build('a', {'side': 'C', 'puppet': {'flat': {'outfit': 'clerk-1814'}}}, d)
p = puppet.Puppet(d, 400)
walk = [puppet.pose_at([(0.0, 'walk', None)], t, 400, (100, -40))[0] for t in (0.15, 0.45)]
a, b = (p.draw(s)[0] for s in walk)
frames = []
for age in (4.0, 4.2):
    img = Image.new('RGB', (600, 1000))
    motion.draw(ImageDraw.Draw(img), {'do': 'surge', 'seed': 3, 'level': 0.6}, age, (600, 1000), 1.0)
    frames.append(img.tobytes())
print(json.dumps([bool(p.limbs), a.tobytes() != b.tobytes(), frames[0] != frames[1]]))`);
  assert.deepEqual(JSON.parse(out), [true, true, true]);
});
