import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { allLemo, kindOf, leftOut, parseScores, summary, similarityNotes, registry } from '../tools/lemo-reel/reel.mjs';
import { keepDemoFile, windowFor, EXCLUDED } from '../tools/lemo-reel/import-original.mjs';
import { prepPrefix, outsideQuotes } from '../tools/lemo-reel/prep.mjs';
import { selectStyles, shardStyles } from '../tools/style-reel/reel.mjs';

const DIR = 'shotcraft/lemo-opuscar/original';
const reg = registry();

function walk(dir) {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) =>
    e.isDirectory() ? walk(path.join(dir, e.name)) : [path.join(dir, e.name).replaceAll('\\', '/')]);
}

test('98 styles imported in gallery order, living-screencast left out', () => {
  assert.equal(reg.styles.length, 98);
  assert.deepEqual(reg.excluded.map((s) => s.id), ['living-screencast']);
  assert.ok(EXCLUDED['living-screencast']);
  assert.ok(!fs.existsSync(`${DIR}/styles/living-screencast`));
  const ns = reg.styles.map((s) => s.n);
  assert.deepEqual(ns, [...ns].sort((a, b) => a - b));
  for (const s of reg.styles) {
    assert.ok(fs.existsSync(`${DIR}/styles/${s.id}/style.json`), `${s.id} style.json`);
    assert.ok(s.window[0] >= 0 && s.window[1] <= s.dur + 1e-9 && s.window[0] < s.window[1], `${s.id} window`);
    if (s.demo) assert.ok(fs.existsSync(`${DIR}/${s.demo}/index.html`), `${s.id} demo page`);
  }
});

test('licence files and attribution sit next to the code', () => {
  for (const f of ['LICENSE', 'REUSE.toml', 'NOTICE.md', 'LICENSES']) assert.ok(fs.existsSync(`${DIR}/${f}`), f);
  assert.match(fs.readFileSync(`${DIR}/NOTICE.md`, 'utf8'), /Lemo-Opuscar by Lemomo \(LemoLab\)/);
  assert.match(fs.readFileSync(`${DIR}/LICENSE`, 'utf8'), /MIT/);
});

test('no style guide, prompt, still or video was copied; page modules named test.js stay', () => {
  const files = walk(`${DIR}/styles`);
  const md = files.filter((f) => f.endsWith('.md'));
  assert.deepEqual(md, []);
  assert.deepEqual(files.filter((f) => /\/(prompts|stills)\//.test(f)), []);
  assert.deepEqual(files.filter((f) => /\.(mp4|mov|webm|wav|mp3)$/i.test(f)), []);
  assert.ok(files.some((f) => f.endsWith('stained-glass/demo/test.js')), 'stained-glass imports ./test.js');
  const pkg = JSON.parse(fs.readFileSync('package.json', 'utf8'));
  assert.doesNotMatch(pkg.scripts.test, /^node --test$/, 'npm test must not pick up demo test.js files');
});

test('keepDemoFile and windowFor', () => {
  assert.equal(keepDemoFile('index.html'), true);
  assert.equal(keepDemoFile('prompts/a.txt'), false);
  assert.equal(keepDemoFile('stills/frame.png'), false);
  assert.equal(keepDemoFile('notes.md'), false);
  assert.equal(keepDemoFile('test.js'), true);
  assert.equal(keepDemoFile('test/a.js'), false);
  assert.equal(keepDemoFile('out/x.mp4'), false);
  assert.deepEqual(windowFor(22.3, 59.5), [18.3, 26.3]);
  assert.deepEqual(windowFor(1, 59.5), [0, 8]);
  assert.deepEqual(windowFor(59, 59.5), [51.5, 59.5]);
  assert.deepEqual(windowFor(3, 5), [0, 5]);
});

test('paid image styles are skipped and listed, the rest are page or python', () => {
  const kinds = Object.fromEntries(allLemo().map((s) => [s.id, s.kind]));
  assert.equal(kinds['comic-history'], 'skip');
  assert.equal(kinds['manga-panels'], 'skip');
  assert.equal(kinds['text-flash-cuts'], 'skip');
  assert.equal(kinds['firefly-pointillism'], 'python');
  assert.equal(kinds['oscilloscope-math'], 'python');
  assert.equal(kinds['ink-wash'], 'page');
  assert.equal(kindOf({ needs: [], demo: null }), 'python');
  assert.equal(Object.values(kinds).filter((k) => k !== 'skip').length, 95);
  const out = leftOut();
  assert.equal(out.length, 4);
  assert.ok(out.some((l) => l.startsWith('- living-screencast')));
});

test('every style lands in exactly one shard', () => {
  const shards = shardStyles(selectStyles('all', allLemo()), 12);
  assert.equal(shards.flat().length, 98);
  assert.equal(new Set(shards.flat().map((s) => s.id)).size, 98);
});

test('prepPrefix keeps the picture prep, drops voice and sound, ends at the render', () => {
  const sh = [
    '#!/bin/sh', 'set -e', 'sh "$LIB/tools/fonts.sh" a b',
    '[ -f "$LIB/core/render/video.mjs" ] || exit 1',
    'if [ ! -f out/voice.wav ]; then', '  "$PY" tts.py lines.json', 'fi',
    '"$PY" "$HERE/audio.py"',
    'python3 tools/data.py',
    'node "$LIB/core/render/video.mjs" demo out.mp4',
    'python3 tools/after.py',
  ].join('\n');
  const p = prepPrefix(sh);
  assert.match(p, /^set \+e$/m);
  assert.match(p, /fonts\.sh/);
  assert.match(p, /video\.mjs" \] \|\| exit 1/);
  assert.match(p, /tools\/data\.py/);
  assert.doesNotMatch(p, /tts\.py|voice\.wav|audio\.py/);
  assert.doesNotMatch(p, /node "\$LIB\/core\/render\/video\.mjs" demo|after\.py/);
  assert.match(prepPrefix('node render.mjs events\nnode render.mjs video 6\n'), /render\.mjs events/);
  // a python -c string over several lines has its own `for`; a guard hides its module in quotes;
  // a continued line can be nothing but a quoted URL
  const q = prepPrefix([
    'for m in a b; do', "  python3 -c 'import sys", 'for x in sys.argv:', "    print(x)' \"$m\"", 'done',
    "\"$PY\" -c 'import numba' 2>/dev/null || { echo no; exit 1; }",
    '[ -f f.flac ] || curl -o f.flac \\', '  "https://example.org/f.flac"',
    'node fetch_fonts.mjs', 'node core/render/video.mjs x',
  ].join('\n'));
  assert.match(q, /for m in a b/);
  assert.match(q, /example\.org/);
  assert.match(q, /fetch_fonts/);
  assert.doesNotMatch(q, /numba|video\.mjs/);
  assert.equal(outsideQuotes("echo 'a # b' # c").code.trim(), 'echo');
  assert.equal(outsideQuotes("x='open").quote, "'");
  for (const s of reg.styles) {
    const b = `${DIR}/styles/${s.id}/demo/build.sh`;
    if (!fs.existsSync(b)) continue;
    const code = prepPrefix(fs.readFileSync(b, 'utf8')).replace(/(^|\s)#.*$/gm, '').replace(/\[ [^\]]* \]/g, '');
    assert.doesNotMatch(code, /tts(_zh)?\.py|make_voices|film\.py\s+render|video\.mjs|mux\.sh/, s.id);
  }
});

test('prepPrefix keeps a here-document whole: its python for-loop is not shell', () => {
  const sh = [
    'set -e',
    '"$PY" - "$HERE" <<\'PYEOF\'',
    'for line in open("SOURCES.jsonl"):',
    "    print('fetched')",
    'PYEOF',
    '"$PY" src/bake.py',
    'node core/render/video.mjs "$HERE"',
  ].join('\n');
  const p = prepPrefix(sh);
  assert.match(p, /for line in open/);
  assert.match(p, /^PYEOF$/m);
  assert.match(p, /src\/bake\.py/);
  assert.doesNotMatch(p, /video\.mjs/);
  // a here-document that is never closed is dropped, not left open
  assert.doesNotMatch(prepPrefix('cat <<EOF\nhello\n'), /hello/);
});

test('scores parse, summarise and print', () => {
  const lines = ['ink-wash 92.5 95.1 61.2', 'pop-art 70.0 80.0 -', 'comic-history - - 55.5', 'junk', 'x - - -'];
  const rows = parseScores(lines);
  assert.equal(rows.length, 3);
  const a = summary(rows, 'aligned');
  assert.equal(a.n, 2);
  assert.equal(a.under90, 1);
  assert.equal(a.mean.toFixed(2), '81.25');
  assert.equal(a.lowest[0], 'pop-art 70.0%');
  assert.equal(summary(rows, 'current').n, 2);
  assert.equal(summary([], 'aligned'), null);
  const notes = similarityNotes(lines).join('\n');
  assert.match(notes, /\| ink-wash \| 92\.5% \| 95\.1% \| 61\.2% \|/);
  assert.match(notes, /\| pop-art \| 70\.0% \| 80\.0% \| – \|/);
});

test('the workflow renders the original code on GitHub and never commits video', () => {
  const wf = fs.readFileSync('.github/workflows/lemo-reel.yml', 'utf8');
  assert.match(wf, /workflow_dispatch/);
  assert.match(wf, /tools\/lemo-reel\/render-shard\.sh/);
  assert.match(wf, /chromium-headless-shell/);
  assert.doesNotMatch(wf, /git (add|commit|push)/);
  assert.doesNotMatch(wf, /secrets\./);
});
