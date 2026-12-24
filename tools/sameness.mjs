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
// Chủ repo 24/12 ("viết config sau không bị lặp và không bị đánh giá là nội dung ai"), mức ở opuscraft.config.json
// "originality":
//
//   4. mở đầu cùng khuôn:                từ đầu tiên đã mở quá nhiều video ("This ...");
//   5. bố cục lặp (phim vẽ):             thứ tự nơi chốn từng nhịp gần y hệt một video đã có;
//   6. câu sáo:                          cụm ai cũng nói, đúng với mọi video;
//   7. góc riêng của chủ kênh:           publish.take (chỉ chặn khi ownerTake là "require").
//
// Số đổi thành "#" nên "DAY 30 ALMOST QUIT" và "DAY 40 ALMOST QUIT" là một câu. Mức và câu chào được phép nằm ở
// shotcraft/retention-rules.json "sameness". brief-gate.mjs tự gọi; chạy tay: node tools/sameness.mjs BRIEF.json
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadRetentionRules, storyUnits } from './retention-rules.mjs';
import { similarity } from './variety-check.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
// story-drafts are rewrites that were never published: not part of what the channel has shown.
const FOLDERS = ['blink', 'body3d', 'collage', 'comic-history', 'counter', 'drawn-stories', 'longform', 'roblox', 'town'];

export function loadOriginality(root = ROOT) {
  return JSON.parse(fs.readFileSync(path.join(root, 'opuscraft.config.json'), 'utf8')).originality || {};
}

// The first line a viewer hears, unless it is a series greeting. Shot lists (habit) have their own format rules.
function openingLine(brief, signature) {
  if (brief?.habit) return '';
  const line = normalize(storyUnits(brief)[0]?.text.split(/(?<=[.!?…])\s+/)[0] || '');
  return signature.some((s) => line.startsWith(s)) ? '' : line;
}

// First words that already open too many films. The same film rendered twice (same opening line) counts once.
export function wornOpeners(corpus = loadCorpus(), rules = loadRetentionRules(), config = loadOriginality()) {
  if (!config.opener) return [];
  const signature = (rules.sameness?.signature || []).map(normalize);
  const lines = [...new Set(corpus.map((c) => openingLine(c.brief, signature)).filter(Boolean))];
  const count = new Map();
  for (const line of lines) count.set(line.split(' ')[0], (count.get(line.split(' ')[0]) || 0) + 1);
  return [...count].filter(([, n]) => n >= config.opener.videos && n / lines.length >= config.opener.share).map(([word]) => word);
}

// Where each beat is drawn, as staged (camera.panel "walls-3") or as written in a story (place "walls").
const layoutOf = (brief) => {
  const places = (brief?.beats || []).map((b) => String(b.camera?.panel || b.place || '').replace(/-\d+$/, ''));
  return places.every(Boolean) ? places : [];
};

export function originalityProblems(brief, rules = loadRetentionRules(), corpus = loadCorpus(), config = loadOriginality()) {
  const issues = [];
  const others = corpus.filter((c) => c.name !== brief.name);
  const signature = (rules.sameness?.signature || []).map(normalize);

  const first = openingLine(brief, signature).split(' ')[0];
  if (first && !config.opener?.before?.includes(brief.name) && wornOpeners(others, rules, config).includes(first)) {
    issues.push(`Mở đầu cùng khuôn: nhiều video đã mở bằng "${first}...". Mở câu đầu theo cách khác (một hành động, một con số, một người).`);
  }

  const mine = layoutOf(brief);
  if (config.layout && mine.length >= config.layout.minBeats) {
    for (const other of others) {
      const theirs = layoutOf(other.brief);
      const alike = theirs.length >= config.layout.minBeats ? similarity(mine, theirs) : 0;
      if (alike >= config.layout.max) {
        issues.push(`Bố cục lặp: ${Math.round(alike * 100)}% thứ tự nơi chốn giống video "${other.name}" (${mine.join(', ')}). Đổi nơi hoặc thứ tự cảnh.`);
        break;
      }
    }
  }

  const said = storyUnits(brief).map((u) => u.text).join(' ').toLowerCase().replace(/’/g, "'");
  const stock = (config.stockPhrases || []).filter((p) => said.includes(p));
  if (stock.length) issues.push(`Câu sáo, video nào cũng nói được: ${stock.map((p) => `"${p}"`).join(', ')}. Thay bằng chi tiết chỉ có trong chuyện này.`);

  if (config.ownerTake === 'require' && !String(brief.publish?.take || '').trim()) {
    issues.push('Thiếu góc riêng của chủ kênh: chủ kênh tự viết một câu ý kiến hoặc trải nghiệm vào "publish.take" (model không viết hộ).');
  }
  return issues;
}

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

export function templateProblems(brief, rules = loadRetentionRules(), corpus = loadCorpus(), config = loadOriginality()) {
  const rule = rules.sameness || {};
  const mine = linesOf(brief, rule);
  if (!mine.length) return [];
  const others = corpus.filter((c) => c.name !== brief.name).map((c) => ({ name: c.name, lines: new Set(linesOf(c.brief, rule)) }));
  const issues = originalityProblems(brief, rules, corpus, config);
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
