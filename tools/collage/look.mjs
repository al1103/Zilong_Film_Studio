// The look a brief is built with: its own comic.look; else, for a vertical history Short, comic.historyLook from
// opuscraft.config.json. Films drawn before the collage default (comic.drawnFilms) stay on "page".
//   node tools/collage/look.mjs BRIEF.json
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';

const config = () => JSON.parse(fs.readFileSync(new URL('../../opuscraft.config.json', import.meta.url), 'utf8')).comic || {};

export function lookOf(brief, comic = config()) {
  if (brief.comic?.look) return brief.comic.look;
  if ((brief.genre || 'history') !== 'history' || (brief.format || 'short') !== 'short' || brief.habit) return '';
  return (comic.drawnFilms || []).includes(brief.name) ? 'page' : comic.historyLook || '';
}

if (process.argv[1] === fileURLToPath(import.meta.url)) console.log(lookOf(JSON.parse(fs.readFileSync(process.argv[2], 'utf8'))));
