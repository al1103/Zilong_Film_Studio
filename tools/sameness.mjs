#!/usr/bin/env node
// sameness.mjs — chặn kịch bản "làm bằng khuôn" (chủ repo 23/12: "sao dể không bị ai slop , low effort , low trust score"
// rồi "cải thiện để khong bị dính"). YouTube không kiếm tiền cho nội dung trông như làm bằng khuôn khi xem vài video
// liền nhau (docs/youtube-policy.md mục 1), nhưng cho phép dùng lại câu mở/câu chào của loạt nếu phần thân khác hẳn.
// So lời trên màn hình của brief mới với MỌI brief đã có trong examples/, trước khi dựng:
//
//   1. trùng nhiều câu với một video:    quá `maxShare` số câu (và ít nhất `minShared` câu) giống một video đã có;
//   2. câu cửa miệng của kênh:           một câu đã nằm trong `lineVideos` video trở lên;
//   3. cụm từ rập (văn xuôi):            `phraseWords` từ liền nhau đã nằm trong `phraseVideos` video trở lên.
//
// Số đổi thành "#" nên "DAY 30 ALMOST QUIT" và "DAY 40 ALMOST QUIT" là một câu. Mức và câu chào được phép nằm ở
// shotcraft/retention-rules.json "sameness". brief-gate.mjs tự gọi; chạy tay: node tools/sameness.mjs BRIEF.json
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadRetentionRules, storyUnits } from './retention-rules.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
// story-drafts are rewrites that were never published: not part of what the channel has shown.
const FOLDERS = ['blink', 'body3d', 'comic-history', 'counter', 'longform', 'roblox', 'town'];

export function normalize(text) {
  return String(text).toLowerCase().replace(/\*/g, '').replace(/\d[\d.,:]*%?/g, '#')
    .replace(/[^\p{L}\p{N}#']+/gu, ' ').trim();
}

// What the viewer reads or hears, one entry per line: shot words, narration sentences, number comparisons.
export function linesOf(brief, rule = {}) {
  const shots = brief?.habit?.shots || (!brief?.beats?.length && !brief?.lines?.length ? brief?.shots : null);
  const raw = shots ? shots.map((s) => String(s.text || s.caption || s.say || '').replace(/\//g, ' '))
    : storyUnits(brief).flatMap((u) => u.text.split(/(?<=[.!?…])\s+/));
  const walk = (v, key) => {
    if (Array.isArray(v)) v.forEach((x) => walk(x, key));
    else if (v && typeof v === 'object') Object.entries(v).forEach(([k, x]) => walk(x, k));
    else if (key === 'compare' && typeof v === 'string') raw.push(v);
  };
  walk(brief, '');
  const allowed = new Set((rule.signature || []).map(normalize));
  return [...new Set(raw.map(normalize).filter((l) => {
    const words = l.split(' ').filter((w) => w && w !== '#');
    // "DAY 30" is the frame of the series, not a sentence
    return words.length && l.split(' ').length >= 2 && !/^(day #|# day)$/.test(l) && !allowed.has(l);
  }))];
}

function phrases(lines, size, signature) {
  const out = new Set();
  for (const line of lines) {
    const w = line.split(' ');
    for (let i = 0; i + size <= w.length; i += 1) {
      const gram = w.slice(i, i + size).join(' ');
      if (!signature.some((s) => s.includes(gram) || gram.includes(s))) out.add(gram);
    }
  }
  return out;
}

export function loadCorpus(root = ROOT) {
  const out = [];
  for (const folder of FOLDERS) {
    const dir = path.join(root, 'examples', folder);
    if (!fs.existsSync(dir)) continue;
    for (const file of fs.readdirSync(dir).filter((f) => f.endsWith('.json')).sort()) {
      try {
        const brief = JSON.parse(fs.readFileSync(path.join(dir, file), 'utf8'));
        out.push({ name: brief.name || file.replace(/\.json$/, ''), brief });
      } catch { /* not a brief */ }
    }
  }
  return out;
}

export function templateProblems(brief, rules = loadRetentionRules(), corpus = loadCorpus()) {
  const rule = rules.sameness || {};
  const mine = linesOf(brief, rule);
  if (!mine.length) return [];
  const others = corpus.filter((c) => c.name !== brief.name).map((c) => ({ name: c.name, lines: new Set(linesOf(c.brief, rule)) }));
  const issues = [];
  const quote = (list) => list.slice(0, 5).map((l) => `"${l}"`).join(', ') + (list.length > 5 ? `, +${list.length - 5}` : '');

  let closest = { shared: [] };
  for (const o of others) {
    const shared = mine.filter((l) => o.lines.has(l));
    if (shared.length > closest.shared.length) closest = { name: o.name, shared };
  }
  const share = closest.shared.length / mine.length;
  if (closest.shared.length >= (rule.minShared ?? 3) && share > (rule.maxShare ?? 0.15)) {
    issues.push(`Làm bằng khuôn: ${closest.shared.length}/${mine.length} câu (${Math.round(share * 100)}%) trùng video "${closest.name}" (${quote(closest.shared)}). Viết câu chỉ đúng với video này.`);
  }

  const lineVideos = rule.lineVideos ?? 3;
  const stock = mine.filter((l) => others.filter((o) => o.lines.has(l)).length >= lineVideos);
  if (stock.length) issues.push(`Câu cửa miệng của kênh (đã có trong từ ${lineVideos} video trở lên): ${quote(stock)}. Đổi câu khác.`);

  if (!brief.habit?.shots) {
    const size = rule.phraseWords ?? 5;
    const signature = (rule.signature || []).map(normalize);
    const theirs = others.map((o) => phrases([...o.lines], size, signature));
    const worn = [...phrases(mine, size, signature)].filter((g) => theirs.filter((t) => t.has(g)).length >= (rule.phraseVideos ?? 3));
    if (worn.length) issues.push(`Cụm từ rập lại từ nhiều video: ${quote(worn)}. Nói theo cách khác.`);
  }
  return issues;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const file = process.argv[2];
  if (!file) { console.error('Dùng: node tools/sameness.mjs BRIEF.json'); process.exit(2); }
  const issues = templateProblems(JSON.parse(fs.readFileSync(file, 'utf8')));
  if (!issues.length) console.log('sameness: đạt');
  for (const issue of issues) console.log(`- ${issue}`);
  process.exit(issues.length ? 1 : 0);
}
