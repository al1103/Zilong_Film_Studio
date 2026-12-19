// timeline.mjs — shared timing for the blocky story formats (town, counter).
//
// Vietnamese syllables are the space-separated tokens; a line lasts its syllables at the pace,
// plus a pause per sentence and the line's `hold` (seconds left for a visual beat). Captions come
// in 2-4 syllable chunks timed word by word (*word* = highlighted); shots split their line's slot
// by weight `w`. Lines and captions keep `who` (the speaker) for per-speaker caption colours.

// two-syllable words a caption must not split (add more as episodes need them)
const KEEP = new Set(['thị trấn', 'tạp hoá', 'cà phê', 'xe buýt', 'tay vịn', 'loa phường', 'bác lâm', 'cô tư', 'bà sáu',
  'bậc thềm', 'cây đa', 'học sinh', 'cột đèn', 'đan len', 'thứ hai', 'thứ tư', 'tổ trưởng', 'đứng dậy', 'ngồi xuống',
  'nghỉ chân', 'thùng hàng', 'đầu tiên', 'bao giờ', 'đi lại', 'chỗ trống', 'đăng ký', 'mỗi ngày', 'một trăm', 'chín mươi',
  'bốn mươi', 'mười bốn', 'nghìn ngày', 'đi qua', 'thế là', 'bên trong', 'mọi chuyện', 'bắt đầu', 'nhìn thấy', 'nhà bên',
  'dễ thương', 'nhanh lên', 'muộn học', 'đi học', 'xe ôm', 'sân bóng', 'chở đi', 'bánh quy', 'đồng hồ', 'bà ngoại', 'chiều cao', 'ăn sáng', 'mẹ ơi', 'nhà mình', 'từ giờ', 'cái bàn', 'cái bánh',
  'anh bin', 'nhất nhà', 'một lần', 'nồi cơm', 'không ai']);
export const plain = (text) => text.replace(/\*/g, '');
export const tokens = (text) => plain(text).split(/\s+/).filter(Boolean);
/** Spoken syllables of one token: "xăng-ti-mét" is 3, "64" is "sáu mươi tư" (3). */
export function sylOf(tok) {
  const t = tok.replace(/[.,!?:;…"“”()]/g, '');
  if (/^\d[\d.]*$/.test(t)) return numberSyllables(Number(t.replace(/\./g, '')));
  return Math.max(1, t.split('-').filter(Boolean).length);
}
export function numberSyllables(n) {
  if (n < 10) return 1;
  if (n < 20) return 2;                                   // mười sáu
  if (n < 100) return n % 10 ? 3 : 2;                     // sáu mươi tư / sáu mươi
  if (n < 1000) return 2 + (n % 100 ? numberSyllables(n % 100) + (n % 100 < 10 ? 1 : 0) : 0); // một trăm (linh) ...
  return 2 + numberSyllables(n % 1000 || 1) + numberSyllables(Math.floor(n / 1000));
}
export const syllables = (text) => tokens(text).reduce((s, t) => s + sylOf(t), 0);
export const lower = (s) => s.toLocaleLowerCase('vi');

/** Caption chunks of 2-4 syllables, broken at punctuation; *word* marks a highlighted word. */
export function chunkLine(text) {
  const raw = text.split(/\s+/).filter(Boolean).map((w) => ({ w, hi: false }));
  let open = false;
  for (const t of raw) {
    const starts = t.w.startsWith('*');
    if (starts) open = true;
    t.hi = open;
    if (t.w.replace(/[.,!?:;…]+$/, '').endsWith('*')) open = false;
    t.w = t.w.replace(/\*/g, '');
  }
  // phrases end at punctuation; a phrase of 5+ syllables splits into even pieces of 2-4
  const phrases = [];
  let cur = [];
  raw.forEach((t) => {
    cur.push(t);
    if (/[.,!?:;…]$/.test(t.w)) { phrases.push(cur); cur = []; }
  });
  if (cur.length) phrases.push(cur);
  // a one-syllable phrase ("Nhạc tắt." is two) joins its neighbour
  for (let i = phrases.length - 1; i >= 0 && phrases.length > 1; i--) {
    if (phrases[i].length === 1) {
      const j = i > 0 ? i - 1 : i + 1;
      const [a, b] = [Math.min(i, j), Math.max(i, j)];
      phrases.splice(a, 2, [...phrases[a], ...phrases[b]]);
    }
  }
  // split long phrases near even sizes, never inside a two-syllable word ("thị trấn")
  const glued = (a, b) => KEEP.has(`${lower(a.w)} ${lower(b.w).replace(/[.,!?:;…]+$/, '')}`);
  const chunks = [];
  for (const p of phrases) {
    let rest = p;
    while (rest.length > 4) {
      const n = Math.ceil(rest.length / 4);
      const ideal = Math.ceil(rest.length / n);
      const cuts = [ideal, ideal - 1, ideal + 1, ideal - 2].filter((c) => c >= 2 && c <= 4 && rest.length - c >= 2);
      const cut = cuts.find((c) => !glued(rest[c - 1], rest[c])) ?? cuts[0];
      chunks.push(rest.slice(0, cut));
      rest = rest.slice(cut);
    }
    chunks.push(rest);
  }
  for (let i = chunks.length - 1; i > 0; i--) {
    if (chunks[i].length === 1 && chunks[i - 1].length < 4) chunks.splice(i - 1, 2, [...chunks[i - 1], ...chunks[i]]);
  }
  return chunks;
}

/** Start and end of every line, shot and caption chunk. */
export function planTimeline(brief, cfg) {
  const rate = cfg.syllablesPerSecond;
  let t = cfg.lead;
  const lines = [];
  const shots = [];
  const captions = [];
  brief.lines.forEach((line, li) => {
    const toks = tokens(line.text);
    const syl = syllables(line.text);
    const breaks = (plain(line.text).match(/[.!?:](?=\s)/g) || []).length;
    const speech = syl / rate + breaks * cfg.sentencePause;
    const start = t;
    const end = start + speech;
    const next = end + cfg.pause + (line.hold || 0);
    lines.push({ n: li + 1, beat: line.beat, who: line.who, text: plain(line.text), start: r3(start), end: r3(end), syllables: syl });
    // captions: each chunk gets time in proportion to its syllables, punctuation adds the pause
    const chunks = chunkLine(line.text);
    const weight = (c) => c.reduce((n, w) => n + sylOf(w.w), 0) + (/[.!?:]$/.test(c.at(-1).w) ? cfg.sentencePause * rate : 0);
    const total = chunks.reduce((s, c) => s + weight(c), 0);
    let ct = start;
    chunks.forEach((c, ci) => {
      const d = (weight(c) / total) * speech;
      const words = [];
      let wt = ct;
      const cs = c.reduce((n, w) => n + sylOf(w.w), 0);
      for (const w of c) {
        const wd = (sylOf(w.w) / cs) * d;
        words.push({ w: w.w, hi: w.hi, start: r3(wt) });
        wt += wd;
      }
      captions.push({ line: li + 1, who: line.who, start: r3(ct), end: r3(ci === chunks.length - 1 ? next : ct + d), words });
      ct += d;
    });
    // shots split the whole slot of the line (speech + pause) by weight
    const slotEnd = li === brief.lines.length - 1 ? end + cfg.tail : next;
    const ws = line.shots.map((s) => s.w || 1);
    const wsum = ws.reduce((a, b) => a + b, 0);
    let st = start === cfg.lead && li === 0 ? 0 : start;
    const span = slotEnd - st;
    line.shots.forEach((s, si) => {
      const d = (ws[si] / wsum) * span;
      shots.push({ ...s, id: s.id || `l${li + 1}s${si + 1}`, line: li + 1, beat: line.beat, start: r3(st), end: r3(st + d) });
      st += d;
    });
    t = next;
  });
  const duration = r3(shots.at(-1).end);
  return { name: brief.name, fps: brief.fps || 30, size: brief.size || [1080, 1920], duration, rate, lines, shots, captions };
}

const r3 = (x) => Math.round(x * 1000) / 1000;
