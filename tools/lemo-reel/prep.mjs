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
const SKIP = /(tts(_zh)?\.py|\btts\/[A-Za-z_]+\.py|asr_check|\bscore\.py|\bmix\.py|events\.mjs|gen_image|gen_all|fetch\.sh (voice|instruments)|sampler\.py|make_voices|\bvoice\.(py|sh)|\baudio\.py|\bmusic\.py|compose\.py|foley\.py|muzak\.py|\bedit\.py|music\/check|check_mix|loudnorm|\bsrt\.py)/;
// Lines dropped on the way: checks that stop a build when the voice or music tier is missing.
const GUARD = /(import numba|import kokoro|faster_whisper|setup\.sh deps)/;

const opens = (l) => (l.match(/(^|[;\s])(if|for|while|until|case)\s/g) || []).length + (/\{\s*$/.test(l) && !/\$\{[^}]*$/.test(l) ? 1 : 0);
const closes = (l) => (l.match(/(^|[;\s])(fi|done|esac)\b/g) || []).length + (/^\s*\}\s*$/.test(l) ? 1 : 0);
const bare = (l) => l.replace(/\s+#.*$/, '').replace(/\[\s[^\]]*\]/g, '');

// The shell code of a line outside quoted text, with the quote still open at its end. A
// `python -c '...'` that runs over several lines has its own `for` and `if`, which are not shell.
export function outsideQuotes(line, quote = '') {
  let code = '';
  for (let i = 0; i < line.length; i++) {
    const c = line[i];
    if (quote === "'") { if (c === "'") quote = ''; continue; }
    if (quote === '"') { if (c === '\\') i++; else if (c === '"') quote = ''; continue; }
    if (c === '\\') { code += c + (line[i + 1] ?? ''); i++; continue; }
    if (c === "'" || c === '"') { quote = c; code += ' '; continue; }
    if (c === '#' && (i === 0 || /\s/.test(line[i - 1]))) break;
    code += c;
  }
  return { code, quote };
}

// One top-level statement at a time (an if/for/case block or a line with its continuations):
// kept, dropped (SKIP) or the end (STOP). `set -e` becomes `set +e`, so a step that needs the
// voice (a timeline from real durations) fails alone and the committed file is used instead.
export function prepPrefix(text) {
  const out = [];
  let block = [];
  let depth = 0;
  let cont = false;
  let quote = '';
  let heredoc = null; // { word, dash } while the lines are a here-document's body
  const body = new Set(); // block lines that are here-document text, not shell
  const flush = () => {
    const code = block.filter((l, i) => !body.has(i) && !l.trim().startsWith('#')).map(bare).join('\n');
    if (STOP.test(code)) return true;
    if (!SKIP.test(code)) out.push(...block);
    block = [];
    body.clear();
    return false;
  };
  for (const raw of text.split('\n')) {
    // a here-document's body (a python script after <<'EOF') is text up to its end word
    if (heredoc) {
      body.add(block.length);
      block.push(raw);
      if ((heredoc.dash ? raw.replace(/^\t+/, '') : raw) === heredoc.word) {
        heredoc = null;
        if (depth === 0 && !cont && !quote && flush()) break;
      }
      continue;
    }
    const inQuote = quote !== '';
    const scan = outsideQuotes(raw, quote);
    quote = scan.quote;
    const code = scan.code.trim();
    const line = raw.trim();
    // a guard names its module inside quotes ("$PY" -c 'import numba'), so it is matched on the whole line
    if (!inQuote && depth === 0 && !cont && GUARD.test(line.replace(/\s+#.*$/, ''))) { cont = /\\$/.test(line); continue; }
    block.push(/^\s*set -e\s*$/.test(raw) ? raw.replace('set -e', 'set +e') : raw);
    // a line of shell (not blank, not a comment), even one that is all quoted text like a URL
    if (inQuote || (line && !line.startsWith('#'))) {
      depth = Math.max(0, depth + opens(code) - closes(code));
      cont = !scan.quote && /\\$/.test(code);
    }
    const hd = inQuote ? null : raw.replace(/\s+#.*$/, '').match(/(?<!<)<<(-?)\s*(['"]?)([A-Za-z_][A-Za-z0-9_]*)\2/);
    if (hd) { heredoc = { word: hd[3], dash: hd[1] === '-' }; continue; }
    if (depth === 0 && !cont && !quote && flush()) break;
  }
  if (depth || cont || quote || heredoc) block = [];
  return out.join('\n').replace(/\n+$/, '') + '\n';
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const f = process.argv[2];
  if (!f || !fs.existsSync(f)) { console.error('usage: prep.mjs <build.sh>'); process.exit(2); }
  process.stdout.write(prepPrefix(fs.readFileSync(f, 'utf8')));
}
