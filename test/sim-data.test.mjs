import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { test } from 'node:test';
import { writeSim } from '../tools/write-sim.mjs';
import { validateSim } from '../src/validateSim.js';

test('writeSim creates the parent directory before writing simulation data', () => {
  const cwd = mkdtempSync(path.join(os.tmpdir(), 'opuscraft-sim-'));
  try {
    const outputPath = path.join(cwd, 'public', 'sim.json');
    const sim = {
      fps: 30,
      frames: 1,
      objects: [{ kind: 'box', size: 1, hue: 0.2, spawn: 0 }],
      track: [[[0, 1, 2, 0, 0, 0, 1]]],
    };

    writeSim(outputPath, sim);

    assert.deepEqual(JSON.parse(readFileSync(outputPath, 'utf8')), sim);
  } finally {
    rmSync(cwd, { recursive: true, force: true });
  }
});

test('validateSim accepts a complete track with pre-spawn null poses', () => {
  const sim = {
    fps: 30,
    frames: 2,
    objects: [{ kind: 'box', size: 1, hue: 0.2, spawn: 1 }],
    track: [[null], [[0, 1, 2, 0, 0, 0, 1]]],
  };

  assert.equal(validateSim(sim), sim);
});

test('validateSim rejects frame and object count mismatches', () => {
  const sim = {
    fps: 30,
    frames: 1,
    objects: [{ kind: 'box', size: 1, hue: 0.2, spawn: 0 }],
    track: [[]],
  };

  assert.throws(() => validateSim(sim), /frame 0 must contain 1 poses/);
  assert.throws(() => validateSim({ ...sim, track: [sim.track[0], sim.track[0]] }), /track length/);
});

test('validateSim rejects malformed or non-finite transforms', () => {
  const sim = {
    fps: 30,
    frames: 1,
    objects: [{ kind: 'box', size: 1, hue: 0.2, spawn: 0 }],
    track: [[[0, 1, 2, 0, 0, 0, Number.NaN]]],
  };

  assert.throws(() => validateSim(sim), /finite 7-value transform/);
});
