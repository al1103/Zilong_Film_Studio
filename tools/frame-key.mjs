#!/usr/bin/env node
// frame-key.mjs — do the drawn frames already in a work folder still belong to this film? (make-comic.sh)
// Same key: render.py --missing keeps them, so a run stopped half way goes on, and a run that failed late
// (policy, kit, sound) or only changed title / description / tags does not draw them again. Another key:
// the frames are deleted and drawn fresh. FRESH_FRAMES=1 always draws fresh.
//
//   node tools/frame-key.mjs NARRATED.json CHUNKS.json REGION.json PUPPET_DIR
//
// The key covers everything render.py reads: the narrated brief (without the words that are only published),
// captions, map, puppet rigs, 3D sprites, backdrop pictures, renderer code and fonts, rules, config, switches.
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const SWITCHES = ['COMIC_FORMAT', 'COMIC_DETAIL', 'HABIT_DETAIL', 'ACTION3D', 'BACKDROPS'];

function filesUnder(dir) {
  if (!dir || !fs.existsSync(dir)) return [];
  return fs.readdirSync(dir, { withFileTypes: true }).filter((e) => e.name !== '__pycache__').flatMap((e) => {
    const p = path.join(dir, e.name);
    return e.isDirectory() ? filesUnder(p) : [p];
  }).sort();
}

// Title, description and tags are only printed in the kit. render.py does read publish.thumbnails[0].text
// (the hook card's fallback), so thumbnails stay in.
export function drawnBrief(brief) {
  if (!brief.publish) return brief;
  const { title, description, tags, ...rest } = brief.publish;
  return { ...brief, publish: rest };
}

export function frameKey(narratedPath, chunksPath, regionPath, puppetDir, env = process.env) {
  const hash = crypto.createHash('sha256');
  const add = (label, data) => hash.update(`${label}\0${data.length}\0`).update(data);
  const brief = JSON.parse(fs.readFileSync(narratedPath, 'utf8'));
  add('brief', JSON.stringify(drawnBrief(brief)));
  for (const f of [chunksPath, regionPath]) add(path.basename(f), fs.readFileSync(f));
  for (const f of filesUnder(puppetDir)) add(`puppet/${path.relative(puppetDir, f)}`, fs.readFileSync(f));
  for (const f of filesUnder(path.join(ROOT, 'tools', 'comic-history'))) add(path.relative(ROOT, f), fs.readFileSync(f));
  for (const f of filesUnder(path.join(ROOT, 'shotcraft')).filter((p) => p.endsWith('.json'))) add(path.relative(ROOT, f), fs.readFileSync(f));
  add('config', fs.readFileSync(path.join(ROOT, 'opuscraft.config.json')));
  for (const f of filesUnder(env.ACTION3D || path.join(ROOT, 'out', 'action3d'))) add(`action3d/${path.basename(f)}`, fs.readFileSync(f));
  const pictures = [...new Set((brief.comic?.panels || []).map((p) => p?.image).filter(Boolean))].sort();
  for (const name of pictures) {
    const found = [env.BACKDROPS, path.dirname(narratedPath)].filter(Boolean).map((d) => path.resolve(d, name)).find((f) => fs.existsSync(f));
    add(`picture/${name}`, found ? fs.readFileSync(found) : Buffer.alloc(0));
  }
  for (const name of SWITCHES) add(name, String(env[name] ?? ''));
  return hash.digest('hex');
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [narrated, chunks, region, puppets] = process.argv.slice(2);
  if (!region) { console.error('Usage: node tools/frame-key.mjs NARRATED.json CHUNKS.json REGION.json [PUPPET_DIR]'); process.exit(2); }
  console.log(frameKey(narrated, chunks, region, puppets));
}
