import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { existsSync, readdirSync } from 'node:fs';
import path from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { STYLE_PRESETS, getStylePreset } from '../src/stylePresets.js';
import { FAMILY_META, FAMILY_ORDER, LEMO_STYLE_IDS } from '../src/lemoFamilies.js';
import { validateTheme } from '../src/lemoThemes.js';
import { STYLE_ROOT, buildLemoCatalog, listGuideIds } from '../tools/lemo-catalog.mjs';
import { resolveStyle } from '../tools/resolve-style.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const ALIASES = ['lowpoly-island', 'dark-keynote', 'neon-tubes'];

test('resolveStyle returns a registered preset and its Lemo guide', () => {
  const style = resolveStyle('lowpoly-island');

  assert.equal(style.id, 'lowpoly-island');
  assert.match(style.guide, /shotcraft[\\/]lemo-opuscar[\\/]styles[\\/]lowpoly-island[\\/]STYLE\.md$/);
  assert.equal(style.grade, 'pastel');
  assert.equal(style.gradeStyle, 'lowpoly-island');
  assert.equal(style.family, 'stage-3d');
});

test('every Lemo guide has a resolver entry and a valid family theme', () => {
  const guides = listGuideIds();
  assert.equal(guides.length, 99);
  assert.equal(Object.keys(STYLE_PRESETS).length, 99);
  assert.deepEqual(Object.keys(STYLE_PRESETS).sort(), guides);

  for (const id of guides) {
    const style = resolveStyle(id);
    assert.equal(style.id, id);
    assert.ok(existsSync(style.guide), `${id} guide missing`);
    assert.ok(FAMILY_ORDER.includes(style.family), `${id} has unknown family`);
    assert.ok(ALIASES.includes(style.gradeStyle), `${id} has unknown grade alias`);
    if (!ALIASES.includes(id)) {
      assert.equal(style.gradeStyle, FAMILY_META[style.family].gradeStyle);
    }
    assert.doesNotThrow(() => validateTheme(getStylePreset(id)));
  }
});

test('catalog builder returns 99 deterministic guide rows rich enough for scoring', () => {
  const first = buildLemoCatalog();
  const second = buildLemoCatalog();

  assert.equal(first.length, 99);
  assert.deepEqual(first.map((row) => row.id), LEMO_STYLE_IDS);
  assert.equal(new Set(first.map((row) => row.id)).size, 99);
  assert.deepEqual(first, second);
  assert.equal(listGuideIds(STYLE_ROOT).length, 99);
  assert.deepEqual(readdirSync(STYLE_ROOT, { withFileTypes: true })
    .filter((entry) => entry.isDirectory())
    .map((entry) => entry.name)
    .sort(), listGuideIds());

  for (const row of first) {
    assert.ok(row.title && row.title !== 'Untitled', `${row.id} has no title`);
    assert.ok(existsSync(path.join(ROOT, row.guide)), `${row.id} guide missing`);
    assert.ok(FAMILY_ORDER.includes(row.family));
    assert.ok(row.guide.endsWith(`${row.id}/STYLE.md`));
    assert.ok(row.subjects.length > 0 && row.archetypes.length > 0);
    assert.ok(row.rhythm.length > 0);
    assert.ok(row.summary.length > 0, `${row.id} has no essence text`);
    assert.ok(row.description.length > 0, `${row.id} has no native-move text`);
    assert.ok(Array.isArray(row.palette));
    assert.doesNotThrow(() => validateTheme(row.theme));
    assert.equal(row.theme.family, row.family);
    if (!ALIASES.includes(row.id)) {
      assert.equal(row.gradeStyle, FAMILY_META[row.family].gradeStyle);
    }
  }
});

test('catalog parses guide hex palettes when the colour section has them', () => {
  const rows = buildLemoCatalog();
  const engraving = rows.find((row) => row.id === 'engraving');
  const newsPackage = rows.find((row) => row.id === 'news-package');

  assert.ok(engraving.palette.every((hex) => /^#[0-9a-f]{6}$/.test(hex)));
  assert.equal(newsPackage.palette.length, 0);
});

test('resolveStyle exposes the same parsed guide theme as the catalog', () => {
  const row = buildLemoCatalog().find((entry) => entry.id === 'assembly-line-diagram');
  const style = resolveStyle('assembly-line-diagram');

  assert.ok(row.palette.length > 0);
  assert.deepEqual(style.theme, row.theme);
  assert.deepEqual(style.theme.palette.map((entry) => entry.col), row.theme.palette.map((entry) => entry.col));
});

test('resolver CLI serializes the parsed guide theme for Film props', () => {
  const result = spawnSync(
    process.execPath,
    [path.join(ROOT, 'tools', 'resolve-style.mjs'), 'assembly-line-diagram'],
    { encoding: 'utf8' }
  );
  assert.equal(result.status, 0, result.stderr);
  const payload = JSON.parse(result.stdout);
  const row = buildLemoCatalog().find((entry) => entry.id === 'assembly-line-diagram');

  assert.equal(payload.style, 'assembly-line-diagram');
  assert.equal(payload.gradeStyle, 'lowpoly-island');
  assert.deepEqual(payload.theme, row.theme);
  assert.deepEqual(payload.theme.palette.map((entry) => entry.col), row.palette.slice(0, 4));
});

test('hero material presets use Three.js material property names', () => {
  const style = resolveStyle('lowpoly-island');

  assert.deepEqual(Object.keys(style.hero).sort(), [
    'color', 'emissive', 'emissiveIntensity', 'metalness', 'roughness',
  ]);
});

test('resolveStyle rejects ids outside the 99-style taxonomy', () => {
  assert.throws(() => resolveStyle('not-a-lemo-style'), /does not have a renderer adapter/);
});
