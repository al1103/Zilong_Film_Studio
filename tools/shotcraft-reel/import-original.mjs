// Copy the original shotcraft Remotion demos (github.com/Vincentwei1021/video-shotcraft,
// Apache-2.0) into shotcraft/remotion/ and write the style registry.
//
//   node tools/shotcraft-reel/import-original.mjs <path to a video-shotcraft clone>
//
// Only the demos behind the 150 styles in shotcraft/library.json are copied, plus the
// shared fixtures, the textures they load and the template scenes flash-cut needs.
// Source files are copied unchanged; see shotcraft/remotion/NOTICE.md.
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const OUT = path.join(ROOT, 'shotcraft/remotion');
const SRC = path.resolve(process.argv[2] || '');
if (!fs.existsSync(path.join(SRC, 'gallery/api/library.json'))) {
  console.error('usage: node tools/shotcraft-reel/import-original.mjs <video-shotcraft clone>');
  process.exit(2);
}

// Cards whose folder holds several demos and no file matches the style name.
const OVERRIDES = {
  'crash-zoom-punch': 'CrashZoomReal.tsx',
  'whip-pan': 'WhipBrakeReal.tsx',
  'mask-wipe': 'PortalWipeV2.tsx',
  'input-morph-assemble': 'InputMorphsIntoLogo.tsx',
};
// flash-cut has no demo of its own: its gallery clip is the table-to-detail cut of
// the template film. zilong/FlashCutSample.tsx rebuilds that window.
const OWN = { 'flash-cut': { file: 'zilong/FlashCutSample.tsx', stem: 'FlashCutSample', duration: 'FLASH_CUT_SAMPLE_DURATION' } };

const ours = JSON.parse(fs.readFileSync(path.join(ROOT, 'shotcraft/library.json'), 'utf8')).styles;
const lib = JSON.parse(fs.readFileSync(path.join(SRC, 'gallery/api/library.json'), 'utf8'));
const pascal = (k) => k.split('-').map((w) => w[0].toUpperCase() + w.slice(1)).join('');
const norm = (s) => s.replace(/(V2|V1|Real|After)$/, '').toLowerCase();

const byKey = new Map();
for (const card of lib.cards) {
  const md = fs.readFileSync(path.join(SRC, 'gallery/source', `${card.name}.md`), 'utf8');
  const dir = (md.match(/demos\/[\w-]+\/[\w-]+/) || [])[0];
  for (const s of card.styles) byKey.set(s.key, { card: card.name, category: card.category, dir });
}

const rev = execFileSync('git', ['-C', SRC, 'rev-parse', 'HEAD'], { encoding: 'utf8' }).trim();
fs.rmSync(OUT + '/demos', { recursive: true, force: true });
fs.rmSync(OUT + '/template', { recursive: true, force: true });
fs.rmSync(OUT + '/public', { recursive: true, force: true });
fs.rmSync(OUT + '/LICENSE', { force: true });
const copied = new Set();
function copy(rel, to = rel) {
  if (copied.has(to)) return;
  const dst = path.join(OUT, to);
  fs.mkdirSync(path.dirname(dst), { recursive: true });
  fs.copyFileSync(path.join(SRC, rel), dst);
  copied.add(to);
}
// Copy a source file and, recursively, the relative files it imports.
function copyTree(rel, to = rel) {
  if (copied.has(to)) return;
  copy(rel, to);
  const text = fs.readFileSync(path.join(SRC, rel), 'utf8');
  for (const m of text.matchAll(/from\s+['"](\.{1,2}\/[^'"]+)['"]/g)) {
    let dep = path.posix.join(path.posix.dirname(rel), m[1]);
    const toDep = path.posix.join(path.posix.dirname(to), m[1]);
    const ext = ['', '.tsx', '.ts', '.json'].find((e) => fs.existsSync(path.join(SRC, dep + e)) && fs.statSync(path.join(SRC, dep + e)).isFile());
    if (ext === undefined) throw new Error(`${rel}: cannot resolve ${m[1]}`);
    copyTree(dep + ext, toDep + ext);
  }
}

const styles = ours.map((s, i) => {
  const n = i + 1;
  if (OWN[s.id]) return { n, id: s.id, category: s.category, ...OWN[s.id] };
  const info = byKey.get(s.id);
  if (!info?.dir) throw new Error(`no demo folder for ${s.id}`);
  const files = fs.readdirSync(path.join(SRC, info.dir)).filter((f) => f.endsWith('.tsx'));
  let pick = OVERRIDES[s.id] ? [OVERRIDES[s.id]] : files.filter((f) => norm(f.slice(0, -4)) === pascal(s.id).toLowerCase());
  if (!pick.length) pick = files.filter((f) => s.id.split('-').every((w) => f.toLowerCase().includes(w)));
  if (!pick.length && files.length === 1) pick = files;
  if (pick.length !== 1) throw new Error(`${s.id}: cannot pick a demo from ${files.join(', ')}`);
  const rel = `${info.dir}/${pick[0]}`;
  copyTree(rel);
  const stem = pick[0].slice(0, -4);
  const text = fs.readFileSync(path.join(SRC, rel), 'utf8');
  if (!new RegExp(`export const ${stem}\\b`).test(text)) throw new Error(`${rel} does not export ${stem}`);
  const dur = (text.match(/export const (\w*DUR(?:ATION)?\w*)\s*(?::\s*number)?\s*=/) || [])[1] || null;
  return { n, id: s.id, category: s.category, file: rel, stem, duration: dur };
});

// Gallery clip lengths are the reference frame counts (and the fallback duration).
const media = path.join(SRC, 'gallery/media');
for (const s of styles) {
  const mp4 = path.join(media, `${s.id}.mp4`);
  if (fs.existsSync(mp4)) {
    const sec = Number(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', mp4], { encoding: 'utf8' }));
    s.frames = Math.round(sec * 30);
  }
}

// flash-cut's scenes come from the template film.
for (const f of ['FlashCut.tsx', 'Caption.tsx', 'live/SceneFlyIn.tsx', 'live/SceneDetail.tsx']) copyTree(`template/src/aifl/${f}`);

// Textures: every textures/live/<file> named in what was copied (and in live-layout.json).
const used = new Set();
for (const rel of copied) {
  const text = fs.readFileSync(path.join(OUT, rel), 'utf8');
  for (const m of text.matchAll(/textures\/live\/([\w.-]+\.(?:png|jpe?g|webp))/g)) used.add(m[1]);
  for (const m of text.matchAll(/"file"\s*:\s*"([\w.-]+\.(?:png|jpe?g|webp))"/g)) used.add(m[1]);
  for (const m of text.matchAll(/['"`]([\w.-]+\.(?:png|jpe?g|webp))['"`]/g)) {
    if (fs.existsSync(path.join(SRC, 'template/public/textures/live', m[1]))) used.add(m[1]);
  }
}
for (const f of [...used].sort()) {
  const from = path.join('template/public/textures/live', f);
  if (fs.existsSync(path.join(SRC, from))) copy(from, `public/textures/live/${f}`);
}
copy('LICENSE');

fs.writeFileSync(path.join(OUT, 'styles.json'), JSON.stringify({ source: 'https://github.com/Vincentwei1021/video-shotcraft', revision: rev, width: 1920, height: 1080, fps: 30, styles }, null, 1) + '\n');

// Root.jsx: one Composition per style, id = style id.
const imports = [];
const comps = [];
styles.forEach((s, i) => {
  const from = './' + s.file.replace(/\.tsx$/, '');
  const names = [s.stem, s.duration].filter(Boolean);
  imports.push(`import { ${names.map((x) => `${x} as C${i}${x === s.stem ? '' : 'D'}`).join(', ')} } from '${from}';`);
  const dur = s.duration ? `C${i}D` : String(s.frames || 150);
  comps.push(`    <Composition id="${s.id}" component={C${i}} durationInFrames={${dur}} fps={30} width={1920} height={1080} />`);
});
fs.writeFileSync(path.join(OUT, 'Root.jsx'), `// Generated by tools/shotcraft-reel/import-original.mjs. Do not edit by hand.
import React from 'react';
import { Composition } from 'remotion';
${imports.join('\n')}

export const ShotcraftRoot = () => (
  <>
${comps.join('\n')}
  </>
);
`);
console.log(`${styles.length} styles, ${copied.size} files, ${used.size} textures, revision ${rev.slice(0, 7)}`);
