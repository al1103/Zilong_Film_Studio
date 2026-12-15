import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { test } from 'node:test';

const py = (args, env = {}) => spawnSync('python3', args, { encoding: 'utf8', env: { ...process.env, ...env } });
const hasPy = py(['-c', 'import numpy, scipy, PIL']).status === 0;

function withTmp(fn) {
  const tmp = mkdtempSync(path.join(os.tmpdir(), 'puppet-'));
  try {
    return fn(tmp);
  } finally {
    rmSync(tmp, { recursive: true, force: true });
  }
}

test('sheets.py without a key lists the puppets as missing and still succeeds', () => withTmp((tmp) => {
  const brief = { comic: { sides: { A: { puppet: { look: 'a soldier in a red tunic' } }, B: {} } } };
  writeFileSync(path.join(tmp, 'b.json'), JSON.stringify(brief));
  const run = py(['tools/comic-history/sheets.py', path.join(tmp, 'b.json'), path.join(tmp, 'sheets')],
    { GEMINI_API_KEY: '', GOOGLE_API_KEY: '' });
  assert.equal(run.status, 0, run.stderr);
  const out = JSON.parse(run.stdout);
  assert.deepEqual(out.sheets, {});
  assert.deepEqual(out.missing, ['A']);
  const prompts = JSON.parse(readFileSync(path.join(tmp, 'sheets', 'prompts.json'), 'utf8'));
  assert.match(prompts.A, /red tunic/);
  assert.match(prompts.A, /#00FF00/);
}));

for (const green of ['00FF00', '00B140']) {
  test(`extract.py cuts a #${green} test sheet into a full rig that poses`, { skip: !hasPy && 'needs numpy, scipy, Pillow' }, () => withTmp((tmp) => {
    const sheet = path.join(tmp, 'A.png');
    assert.equal(py(['test/fixtures/puppet_sheet.py', sheet, '--green', green]).status, 0);
    const run = py(['tools/comic-history/extract.py', sheet, path.join(tmp, 'pup', 'A')]);
    assert.equal(run.status, 0, run.stderr);
    const index = JSON.parse(readFileSync(path.join(tmp, 'pup', 'A', 'index.json'), 'utf8'));
    assert.deepEqual(index.missing, []);
    for (const role of ['head_calm', 'head_angry', 'head_happy', 'head_shocked', 'hat', 'torso', 'upper_arm', 'forearm', 'leg']) {
      assert.ok(existsSync(path.join(tmp, 'pup', 'A', `${role}.png`)), role);
    }
    const pose = py(['-c', `
import sys; sys.path.insert(0, 'tools/comic-history')
from puppet import Puppet, has_rig, pose_at, ACTS
d = sys.argv[1]
assert has_rig(d)
p = Puppet(d, 380, 'left')
for act in ACTS:
    for tp in (0.0, 0.5, 1.2, 3.0):
        pose, dx = pose_at([(0.0, 'stand', None), (1.0, act, (-200, -150))], tp, p.height, (-100, -40), enter=0.0, leave=3.5)
        img, feet = p.draw(pose)
        assert img.mode == 'RGBA' and img.getbbox(), act
print('ok')
`, path.join(tmp, 'pup', 'A')]);
    assert.equal(pose.status, 0, pose.stderr);
    assert.equal(pose.stdout.trim(), 'ok');
  }));
}

test('extract.py finds the brow of an open-faced helmet so the face shows under it', { skip: !hasPy && 'needs numpy, scipy, Pillow' }, () => withTmp((tmp) => {
  const hatPins = (flags) => {
    const sheet = path.join(tmp, `${flags.length ? 'open' : 'cap'}.png`);
    const dir = path.join(tmp, flags.length ? 'open' : 'cap');
    assert.equal(py(['test/fixtures/puppet_sheet.py', sheet, ...flags]).status, 0);
    const run = py(['tools/comic-history/extract.py', sheet, dir]);
    assert.equal(run.status, 0, run.stderr);
    return { dir, pins: JSON.parse(readFileSync(path.join(dir, 'index.json'), 'utf8')).parts.hat.pins };
  };
  assert.equal(hatPins([]).pins.brow, undefined, 'a closed cap has no brow');
  const open = hatPins(['--open-hat']);
  assert.ok(open.pins.brow, 'an open helmet gets a brow pin');
  assert.ok(open.pins.brow[1] > 0 && open.pins.brow[1] < open.pins.base[1], 'brow sits above the hat base');
  const draw = py(['-c', `
import sys; sys.path.insert(0, 'tools/comic-history')
from puppet import Puppet, pose_at
p = Puppet(sys.argv[1], 380, 'left')
assert p.dome is not None
pose, dx = pose_at([(0.0, 'stand', None)], 0.5, p.height, (-100, -40), enter=0.0, leave=3.5)
img, feet = p.draw(pose)
assert img.getbbox()
print('ok')
`, open.dir]);
  assert.equal(draw.status, 0, draw.stderr);
  assert.equal(draw.stdout.trim(), 'ok');
}));
