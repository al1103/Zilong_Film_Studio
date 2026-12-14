import { mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';

export function writeSim(filePath, sim) {
  mkdirSync(path.dirname(filePath), { recursive: true });
  writeFileSync(filePath, JSON.stringify(sim));
}
