// The part of a Lemo demo's build.sh that fetches what the picture needs (fonts, font
// subsets, HDRIs, small data), cut before the first voice, music, render or mix step.
// The reel renders only a picture window, so it runs this prefix instead of the whole
// build (no TTS, no sample libraries). Usage: node prep.mjs <build.sh>  -> prints the prefix.
// See docs/lemo-reel.md.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

// First command line that starts the heavy part of a build.
const STOP = /(tts(_zh)?\.py|asr_check|\bscore\.py|\bmix\.py|events\.mjs|video\.mjs|mux\.sh|still\.mjs|readcheck|film\.py\s+render|render\.mjs|gen_image|fetch\.sh (voice|instruments)|sampler\.py|make_voices|\bvoice\.py)/;
// Lines dropped on the way: checks that stop a build when the voice or music tier is missing.
const GUARD = /(import numba|import kokoro|faster_whisper|setup\.sh deps)/;

const opens = (l) => (l.match(/(^|[;\s])(if|for|while|until|case)\s/g) || []).length + (/\{\s*$/.test(l) && !/\$\{[^}]*$/.test(l) ? 1 : 0);
const closes = (l) => (l.match(/(^|[;\s])(fi|done|esac)\b/g) || []).length + (/^\s*\}\s*$/.test(l) ? 1 : 0);

export function prepPrefix(text) {
  const out = [];
  let depth = 0;
  let cont = false;
  let blockStart = 0; // where the top-level statement now being read began in out
  for (const raw of text.split('\n')) {
    const code = raw.replace(/\s+#.*$/, '').trim();
    const top = depth === 0 && !cont;
    if (top) blockStart = out.length;
    if (code && !code.startsWith('#') && !GUARD.test(code) && STOP.test(code.replace(/\[\s[^\]]*\]/g, ''))) {
      out.length = blockStart; // drop the whole if/for block that holds it
      depth = 0;
      break;
    }
    if (top && GUARD.test(code)) { cont = /\\$/.test(code); continue; }
    out.push(raw);
    if (!code.startsWith('#')) {
      depth = Math.max(0, depth + opens(code) - closes(code));
      cont = /\\$/.test(code);
    }
  }
  return out.join('\n').replace(/\n+$/, '') + '\n';
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const f = process.argv[2];
  if (!f || !fs.existsSync(f)) { console.error('usage: prep.mjs <build.sh>'); process.exit(2); }
  process.stdout.write(prepPrefix(fs.readFileSync(f, 'utf8')));
}
