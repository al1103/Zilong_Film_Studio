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
// Làm nhiều video (chủ repo 24/12: "config để sau này tạo video nhiều không bị"): video đã giao tự vào sổ channel-log/
// (giao-check.mjs ghi) và cũng nằm trong kho so sánh;
//
//   8. trùng tiêu đề:                    tiêu đề đã dùng cho video khác;
//   9. xoay vòng:                        kiểu truyện ("shape") hoặc bối cảnh vẽ giống video vừa giao.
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

  const title = titleOf(brief);
  const twin = title && others.find((c) => titleOf(c.brief) === title);
  if (twin) issues.push(`Trùng tiêu đề với video "${twin.name}". Đặt tiêu đề chỉ đúng với video này.`);

  // Rotation is about what comes next: a re-render of a delivered film is not next.
  if (!corpus.some((c) => c.delivered && c.name === brief.name)) {
    const used = recentlyUsed(others, config);
    if (brief.shape && used.shape.includes(brief.shape)) issues.push(`Kiểu truyện "${brief.shape}" vừa dùng ở ${config.rotate.shape} video giao gần nhất: chọn shape khác (${used.shape.join(', ')} đang nghỉ).`);
    if (used.setting.includes(settingOf(brief))) issues.push(`Bối cảnh "${settingOf(brief)}" vừa dùng ở video giao gần nhất: xen một thời và nơi khác.`);
  }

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

export const logDir = (root = ROOT) => process.env.OPUSCRAFT_LOG_DIR || path.join(root, 'channel-log');

// Every film already delivered, oldest first.
export function deliveredFilms(dir = logDir()) {
  if (!fs.existsSync(dir)) return [];
  return fs.readdirSync(dir).filter((f) => f.endsWith('.json')).sort().flatMap((file) => {
    try {
      const brief = JSON.parse(fs.readFileSync(path.join(dir, file), 'utf8'));
      return brief.delivered ? [{ name: brief.name || file.replace(/\.json$/, ''), brief, delivered: brief.delivered }] : [];
    } catch { return []; }
  }).sort((a, b) => String(a.delivered.at).localeCompare(String(b.delivered.at)));
}

// The first date from today with room under `perDay` uploads.
export function uploadDate(taken, perDay, today) {
  const day = new Date(`${today}T00:00:00Z`);
  for (;;) {
    const date = day.toISOString().slice(0, 10);
    if (taken.filter((d) => d === date).length < perDay) return date;
    day.setUTCDate(day.getUTCDate() + 1);
  }
}

const localDay = (now) => `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;

// Called once a film passes giao-check. A render of the same name keeps its first date and upload slot.
export function rememberDelivery(brief, { dir = logDir(), config = loadOriginality(), now = new Date() } = {}) {
  const films = deliveredFilms(dir);
  const name = String(brief.name || '').replace(/[^\p{L}\p{N}._-]+/gu, '-');
  if (!name) return null;
  const before = films.find((f) => f.name === brief.name)?.delivered;
  const perDay = Math.max(1, Number(config.pace?.videosPerDay) || 1);
  const delivered = before || { at: now.toISOString(), publishAfter: uploadDate(films.map((f) => f.delivered.publishAfter), perDay, localDay(now)) };
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, `${name}.json`), `${JSON.stringify({ ...brief, delivered }, null, 1)}\n`);
  return delivered;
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
  // A delivered film that was also copied into examples/ counts once.
  const delivered = deliveredFilms(logDir(root));
  const logged = new Set(delivered.map((f) => f.name));
  return [...out.filter((c) => !logged.has(c.name)), ...delivered];
}

const titleOf = (brief) => normalize(brief?.publish?.title || brief?.title || '');
const settingOf = (brief) => {
  const style = brief?.comic?.setting?.style ?? (typeof brief?.setting === 'string' ? brief.setting : '');
  return style === 'plain' ? '' : style || '';
};
// What the last delivered films used, so the next one takes something else.
export function recentlyUsed(corpus = loadCorpus(), config = loadOriginality()) {
  const films = corpus.filter((c) => c.delivered);
  const last = (of, n) => (n ? [...new Set(films.map((f) => of(f.brief)).filter(Boolean).slice(-n))] : []);
  return { shape: last((b) => b.shape, config.rotate?.shape), setting: last(settingOf, config.rotate?.setting) };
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
