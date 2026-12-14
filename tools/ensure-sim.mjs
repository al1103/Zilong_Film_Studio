import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { validateSim } from '../src/validateSim.js';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

const readSim = (filePath) => {
  try {
    return { ok: true, sim: validateSim(JSON.parse(fs.readFileSync(filePath, 'utf8'))) };
  } catch (error) {
    return { ok: false, error: error.message };
  }
};

export function ensureSim(filePath, bake) {
  const existing = readSim(filePath);
  if (existing.ok) return { status: 'valid', sim: existing.sim };

  if (typeof bake !== 'function') {
    throw new Error(`Sim file is missing or invalid and no bake callback was supplied: ${filePath} (${existing.error})`);
  }
  try {
    bake();
  } catch (error) {
    throw new Error(`Sim bake failed: ${error.message}`);
  }

  const repaired = readSim(filePath);
  if (!repaired.ok) {
    throw new Error(`Sim bake did not produce a valid sim at ${filePath}: ${repaired.error}`);
  }
  return { status: 'baked', sim: repaired.sim };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const filePath = path.resolve(ROOT, 'public', 'sim.json');
  try {
    const result = ensureSim(filePath, () => {
      console.log('Sim missing or invalid; running bake.mjs once...');
      const baked = spawnSync(process.execPath, ['bake.mjs'], { cwd: ROOT, stdio: 'inherit' });
      if (baked.error) throw baked.error;
      if (baked.status !== 0) throw new Error(`bake.mjs exited with ${baked.status}`);
    });
    console.log(`Sim ${result.status}: public/sim.json (${result.sim.objects.length} objects, ${result.sim.frames} frames)`);
  } catch (error) {
    console.error(error.message);
    process.exit(1);
  }
}
