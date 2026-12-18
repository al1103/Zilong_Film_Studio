import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { allShotcraft, similarityNotes } from '../tools/shotcraft-reel/reel.mjs';
import { parseSsim } from '../tools/shotcraft-reel/similarity.mjs';
import { selectStyles, shardStyles } from '../tools/style-reel/reel.mjs';

const DIR = 'shotcraft/remotion';
const registry = JSON.parse(fs.readFileSync(`${DIR}/styles.json`, 'utf8'));
const library = JSON.parse(fs.readFileSync('shotcraft/library.json', 'utf8')).styles;

function walk(dir) {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) =>
    e.isDirectory() ? walk(path.join(dir, e.name)) : [path.join(dir, e.name)]);
}
const sources = walk(DIR).filter((f) => /\.(tsx?|jsx?)$/.test(f));

test('every shotcraft style in the library has a demo, in library order', () => {
  assert.equal(registry.styles.length, 150);
  assert.deepEqual(registry.styles.map((s) => s.id), library.map((s) => s.id));
  assert.deepEqual(allShotcraft().map((s) => s.n), library.map((_, i) => i + 1));
  for (const s of registry.styles) {
    const file = path.join(DIR, s.file);
    assert.ok(fs.existsSync(file), `${s.id}: ${s.file} missing`);
    assert.match(fs.readFileSync(file, 'utf8'), new RegExp(`export const ${s.stem}\\b`), `${s.id} exports ${s.stem}`);
  }
});

test('Root registers one 1920x1080 composition per style', () => {
  const root = fs.readFileSync(`${DIR}/Root.jsx`, 'utf8');
  const ids = [...root.matchAll(/<Composition id="([a-z0-9-]+)"[^>]*width=\{1920\} height=\{1080\}/g)].map((m) => m[1]);
  assert.deepEqual(ids, registry.styles.map((s) => s.id));
  for (const m of root.matchAll(/from '(\.\/[^']+)'/g)) {
    assert.ok(fs.existsSync(path.join(DIR, `${m[1]}.tsx`)) || fs.existsSync(path.join(DIR, `${m[1]}.jsx`)), `Root import ${m[1]}`);
  }
});

test('demo imports resolve inside the tree, packages are dependencies', () => {
  const pkg = JSON.parse(fs.readFileSync('package.json', 'utf8'));
  const deps = new Set(Object.keys(pkg.dependencies));
  for (const file of sources) {
    const text = fs.readFileSync(file, 'utf8');
    for (const m of text.matchAll(/from\s+['"]([^'"]+)['"]/g)) {
      const spec = m[1];
      if (spec.startsWith('.')) {
        const base = path.join(path.dirname(file), spec);
        assert.ok(['', '.tsx', '.ts', '.jsx', '.js', '.json'].some((e) => fs.existsSync(base + e) && fs.statSync(base + e).isFile()),
          `${file}: ${spec}`);
      } else {
        const name = spec.startsWith('@') ? spec.split('/').slice(0, 2).join('/') : spec.split('/')[0];
        assert.ok(deps.has(name), `${file}: ${name} is not in package.json`);
      }
    }
  }
});

test('textures named by the demos are in the public folder', () => {
  for (const file of sources) {
    const text = fs.readFileSync(file, 'utf8');
    for (const m of text.matchAll(/textures\/live\/([\w.-]+\.(?:png|jpe?g|webp))/g)) {
      assert.ok(fs.existsSync(`${DIR}/public/textures/live/${m[1]}`), `${file}: ${m[1]}`);
    }
  }
  const layout = JSON.parse(fs.readFileSync(`${DIR}/demos/_textures/live-layout.json`, 'utf8'));
  for (const m of JSON.stringify(layout).matchAll(/"file":"([^"]+)"/g)) {
    assert.ok(fs.existsSync(`${DIR}/public/textures/live/${m[1]}`), `live-layout: ${m[1]}`);
  }
});

test('the original licence and notice travel with the code', () => {
  assert.match(fs.readFileSync(`${DIR}/LICENSE`, 'utf8'), /Apache License/);
  assert.match(fs.readFileSync(`${DIR}/NOTICE.md`, 'utf8'), /Vincentwei1021\/video-shotcraft/);
});

test('shards cover the 150 styles once', () => {
  const all = allShotcraft();
  const shards = shardStyles(selectStyles('all', all), 10);
  assert.deepEqual(shards.flat().map((s) => s.id).sort(), all.map((s) => s.id).sort());
  assert.deepEqual(selectStyles('flash-cut, blur-slide', all).map((s) => s.n), [10, 101]);
});

test('similarity is read from ffmpeg and listed worst first', () => {
  assert.equal(parseSsim('[Parsed_ssim_4 @ 0x1] SSIM Y:0.95 U:0.98 V:0.98 All:0.962000 (14.2)').toFixed(1), '96.2');
  assert.equal(parseSsim('nothing'), null);
  const notes = similarityNotes(['blur-slide 97.5', 'fracture 81.0', 'junk']);
  assert.match(notes.join('\n'), /trung bình \*\*89\.3%\*\* trên 2 style/);
  assert.ok(notes.indexOf('| fracture | 81.0% |') < notes.indexOf('| blur-slide | 97.5% |'));
});
