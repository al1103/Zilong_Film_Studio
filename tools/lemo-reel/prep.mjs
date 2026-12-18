// The part of a Lemo demo's build.sh that fetches what the picture needs (fonts, font
// subsets, HDRIs, small data): everything before the picture render, minus the voice, music
// and mix steps. The reel renders only a picture window (no TTS, no sample libraries). Usage: node prep.mjs <build.sh>  -> prints the prefix.
// See docs/lemo-reel.md.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

// The picture is made from here on: the prep ends at the first of these.
const STOP = /(video\.mjs|render\.mjs(?!\s+events)|mux\.sh|still\.mjs|readcheck|film\.py\s+render)/;
// Sound and voice steps (TTS, speech check, sample libraries, music, mix, image models): dropped,
// with the whole if/for block that holds them; the steps after them still run.
const SKIP = /(tts(_zh)?\.py|asr_check|\bscore\.py|\bmix\.py|events\.mjs|gen_image|gen_all|fetch\.sh (voice|instruments)|sampler\.py|make_voices|\bvoice\.(py|sh)|\baudio\.py|\bmusic\.py|compose\.py|foley\.py|muzak\.py|\bedit\.py|music\/check|check_mix|loudnorm|\bsrt\.py)/;
// Lines dropped on the way: checks that stop a build when the voice or music tier is missing.
const GUARD = /(import numba|import kokoro|faster_whisper|setup\.sh deps)/;

const opens = (l) => (l.match(/(^|[;\s])(if|for|while|until|case)\s/g) || []).length + (/\{\s*$/.test(l) && !/\$\{[^}]*$/.test(l) ? 1 : 0);
const closes = (l) => (l.match(/(^|[;\s])(fi|done|esac)\b/g) || []).length + (/^\s*\}\s*$/.test(l) ? 1 : 0);
const bare = (l) => l.replace(/\s+#.*$/, '').replace(/\[\s[^\]]*\]/g, '');

// One top-level statement at a time (an if/for/case block or a line with its continuations):
// kept, dropped (SKIP) or the end (STOP). `set -e` becomes `set +e`, so a step that needs the
// voice (a timeline from real durations) fails alone and the committed file is used instead.
export function prepPrefix(text) {
  const out = [];
  let block = [];
  let depth = 0;
  let cont = false;
  const flush = () => {
    const code = block.filter((l) => !l.trim().startsWith('#')).map(bare).join('\n');
    if (STOP.test(code)) return true;
    if (!SKIP.test(code)) out.push(...block);
    block = [];
    return false;
  };
  for (const raw of text.split('\n')) {
    const code = raw.replace(/\s+#.*$/, '').trim();
    if (depth === 0 && !cont && GUARD.test(code)) { cont = /\\$/.test(code); continue; }
    block.push(/^\s*set -e\s*$/.test(raw) ? raw.replace('set -e', 'set +e') : raw);
    if (code && !code.startsWith('#')) {
      depth = Math.max(0, depth + opens(code) - closes(code));
      cont = /\\$/.test(code);
    }
    if (depth === 0 && !cont && flush()) break;
  }
  if (depth || cont) block = [];
  return out.join('\n').replace(/\n+$/, '') + '\n';
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const f = process.argv[2];
  if (!f || !fs.existsSync(f)) { console.error('usage: prep.mjs <build.sh>'); process.exit(2); }
  process.stdout.write(prepPrefix(fs.readFileSync(f, 'utf8')));
}
