import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { test } from 'node:test';
import { checkBriefRetention } from '../tools/retention-rules.mjs';

const dir = 'examples/comic-history';
const examples = readdirSync(dir).filter((f) => f.endsWith('.json'));

test('comic-history examples follow the retention rules', () => {
  assert.ok(examples.length >= 3);
  for (const file of examples) {
    const brief = JSON.parse(readFileSync(path.join(dir, file), 'utf8'));
    assert.deepEqual(checkBriefRetention(brief), [], file);
    assert.ok(brief.comic?.panels?.length, `${file} has panels`);
    const ids = new Set(brief.comic.panels.map((p) => p.id));
    for (const beat of brief.beats) assert.ok(ids.has(beat.camera.panel), `${file}: ${beat.camera.panel}`);
  }
});

test('region.py shifts western shapes for views across the 180th meridian', () => {
  const tmp = mkdtempSync(path.join(os.tmpdir(), 'region-'));
  try {
    const square = (x, y) => [[[x, y], [x + 1, y], [x + 1, y + 1], [x, y + 1], [x, y]]];
    const countries = { type: 'FeatureCollection', features: [
      { properties: { ADM0_A3: 'WST' }, geometry: { type: 'Polygon', coordinates: square(-178, 28) } },
      { properties: { ADM0_A3: 'FAR' }, geometry: { type: 'Polygon', coordinates: square(10, 50) } },
    ] };
    const brief = { comic: { panels: [{ id: 'p', kind: 'atlas', center: [182, 28.5], spanDeg: 6 }] } };
    writeFileSync(path.join(tmp, 'c.geojson'), JSON.stringify(countries));
    writeFileSync(path.join(tmp, 'b.json'), JSON.stringify(brief));
    const run = spawnSync('python3', ['tools/comic-history/region.py', path.join(tmp, 'b.json'), path.join(tmp, 'r.json'), path.join(tmp, 'c.geojson')], { encoding: 'utf8' });
    assert.equal(run.status, 0, run.stderr);
    const region = JSON.parse(readFileSync(path.join(tmp, 'r.json'), 'utf8'));
    assert.deepEqual(Object.keys(region), ['WST']);
    const xs = region.WST.coordinates.flat(2).map(([x]) => x);
    assert.ok(Math.min(...xs) >= 182);
  } finally {
    rmSync(tmp, { recursive: true, force: true });
  }
});
