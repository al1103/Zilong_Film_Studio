import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { test } from 'node:test';
import { ensureSim } from '../tools/ensure-sim.mjs';

const sim = {
  fps: 30,
  frames: 2,
  objects: [{ kind: 'box', size: 1, hue: 0.2, spawn: 1 }],
  track: [[null], [[0, 1, 2, 0, 0, 0, 1]]],
};

const withTempFile = (name, content) => {
  const directory = mkdtempSync(path.join(os.tmpdir(), 'opuscraft-sim-'));
  const file = path.join(directory, name);
  if (content !== undefined) writeFileSync(file, content);
  return { directory, file };
};

test('ensureSim accepts an existing valid sim without baking', () => {
  const { file } = withTempFile('sim.json', JSON.stringify(sim));
  let bakes = 0;
  const result = ensureSim(file, () => { bakes += 1; });

  assert.equal(result.status, 'valid');
  assert.equal(bakes, 0);
  assert.equal(result.sim.frames, 2);
});

test('ensureSim bakes once when the sim file is missing', () => {
  const { file } = withTempFile('sim.json');
  let bakes = 0;
  const result = ensureSim(file, () => {
    bakes += 1;
    writeFileSync(file, JSON.stringify(sim));
  });

  assert.equal(result.status, 'baked');
  assert.equal(bakes, 1);
  assert.deepEqual(result.sim, sim);
});

test('ensureSim bakes once when the sim file is invalid', () => {
  const { file } = withTempFile('sim.json', '{}');
  let bakes = 0;
  const result = ensureSim(file, () => {
    bakes += 1;
    writeFileSync(file, JSON.stringify(sim));
  });

  assert.equal(result.status, 'baked');
  assert.equal(bakes, 1);
  assert.deepEqual(JSON.parse(readFileSync(file, 'utf8')), sim);
});

test('ensureSim reports a bake that does not produce a valid sim', () => {
  const { file } = withTempFile('sim.json');
  assert.throws(
    () => ensureSim(file, () => writeFileSync(file, '{}')),
    /valid sim|bake/i
  );
});
