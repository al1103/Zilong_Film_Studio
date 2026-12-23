#!/usr/bin/env node
// youtube-stats.mjs — số liệu YouTube thật của từng video, để kịch bản sau học theo (docs/so-lieu-youtube.md).
//
//   node tools/youtube-stats.mjs add <brief.json|tên> --stayed 45 --views 1200 --seconds 55 \
//        --curve "0:100,4:90,8:60,12:45,20:30,55:18" [--avg 38] [--subs 3] [--published 2026-12-18] [--title "..."]
//   node tools/youtube-stats.mjs import <file.csv>      bảng xuất từ YouTube Studio (Analytics > Advanced mode > Export)
//   node tools/youtube-stats.mjs report [--out file.md]  người xem bỏ đi ở câu nào, và điều rút ra
//
// Số cần chép tay: Studio > video > Analytics > Engagement. "Stayed to watch" là --stayed, đường giữ chân là --curve
// (giây:phần trăm, 6 đến 12 điểm là đủ). Chạy lại "add" cùng tên để cập nhật; số cũ được giữ trong "history".
//
// Đây là số riêng của kênh, repo thì công khai: file mặc định data/youtube-stats.json nằm trong .gitignore. Để chỗ khác
// bằng YOUTUBE_STATS=/đường/dẫn.json. title-to-brief và review-script tự đọc file này khi có (learned()).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { timeline } from './story-timeline.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const statsFile = (env = process.env) => env.YOUTUBE_STATS || path.join(ROOT, 'data', 'youtube-stats.json');
export function loadStats(file = statsFile()) {
  try { return JSON.parse(fs.readFileSync(file, 'utf8')).videos || []; } catch (error) { if (error.code === 'ENOENT') return []; throw new Error(`${file}: ${error.message}`); }
}
function saveStats(videos, file) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, `${JSON.stringify({ videos }, null, 1)}\n`);
}

export function parseCurve(text) {
  const points = String(text).split(/[,;\s]+/).filter(Boolean).map((p) => p.split(':').map(Number));
  if (points.length < 3 || points.some((p) => p.length !== 2 || !p.every(Number.isFinite) || p[0] < 0 || p[1] < 0)) throw new Error('--curve cần ít nhất 3 điểm "giây:phần trăm", ví dụ "0:100,5:80,10:55".');
  return points.sort((a, b) => a[0] - b[0]);
}
const at = (curve, t) => {
  const i = curve.findIndex((p) => p[0] >= t);
  if (i < 0) return curve.at(-1)[1];
  if (!i) return curve[0][1];
  const [[a, x], [b, y]] = [curve[i - 1], curve[i]];
  return b === a ? y : x + ((t - a) / (b - a)) * (y - x);
};

// The stretches where viewers left fastest: four-second windows, worst first, never overlapping.
export function drops(curve, { width = 4, count = 2 } = {}) {
  const end = curve.at(-1)[0];
  const all = [];
  for (let t = 0; t + width <= end; t += 1) all.push({ from: t, to: t + width, start: at(curve, t), stop: at(curve, t + width) });
  all.sort((a, b) => (b.start - b.stop) - (a.start - a.stop) || a.from - b.from);
  const out = [];
  for (const d of all) if (d.start - d.stop >= 5 && out.length < count && !out.some((o) => d.from < o.to && o.from < d.to)) out.push(d);
  return out.map((d) => ({ ...d, start: Math.round(d.start), stop: Math.round(d.stop) }));
}

const briefDirs = ['examples', 'daily', 'out/briefs'];
export function findBrief(entry, root = ROOT) {
  if (entry.brief && fs.existsSync(path.resolve(root, entry.brief))) return JSON.parse(fs.readFileSync(path.resolve(root, entry.brief), 'utf8'));
  const walk = (dir, depth = 0) => {
    if (depth > 4 || !fs.existsSync(dir)) return null;
    for (const f of fs.readdirSync(dir, { withFileTypes: true })) {
      if (f.isFile() && f.name === `${entry.name}.json`) return path.join(dir, f.name);
      if (f.isDirectory()) { const hit = walk(path.join(dir, f.name), depth + 1); if (hit) return hit; }
    }
    return null;
  };
  for (const d of briefDirs) { const hit = walk(path.join(root, d)); if (hit) return JSON.parse(fs.readFileSync(hit, 'utf8')); }
  return null;
}

// What was being said while they left.
export const saidDuring = (script, { from, to }) => {
  const rows = timeline(script);
  return rows.filter((r, i) => r.at < to && (rows[i + 1]?.at ?? Infinity) > from).map((r) => r.says).join(' ');
};

// Lines for the writer's and the reviewer's prompt. Few videos is an example, not a law: the count is always said.
export function learned({ genre, videos = loadStats(), root = ROOT, most = 4 } = {}) {
  const known = videos.filter((v) => Number.isFinite(v.stayed) || v.curve);
  if (!known.length) return [];
  const rows = known.map((v) => ({ v, script: findBrief(v, root) })).map((r) => ({ ...r, genre: r.script?.genre || r.v.genre || 'history' }));
  const mine = rows.filter((r) => !genre || r.genre === genre);
  const use = (mine.length ? mine : rows).sort((a, b) => (a.v.stayed ?? 101) - (b.v.stayed ?? 101));
  const pickRows = use.length <= most ? use : [...use.slice(0, most / 2), ...use.slice(-most / 2)];
  const lines = [`Real numbers from this channel's published videos (${use.length} ${mine.length ? `${genre || ''} ` : ''}video${use.length > 1 ? 's' : ''}${use.length < 5 ? '; too few to prove a pattern, so learn from the exact moment, not from the average' : ''}):`];
  for (const { v, script } of pickRows) {
    const first = script && timeline(script)[0]?.says;
    lines.push(`- "${v.title || v.name}"${Number.isFinite(v.stayed) ? `: ${v.stayed}% stayed to watch` : ''}${script?.shape ? ` (told as ${script.shape})` : ''}.${first ? ` First line: "${first}"` : ''}`);
    for (const d of v.curve ? drops(v.curve, { count: 1 }) : []) lines.push(`  Fastest loss: seconds ${d.from} to ${d.to}, from ${d.start}% to ${d.stop}%${script ? `, while it said: "${saidDuring(script, d)}"` : ''}`);
  }
  return lines;
}

export function report(videos = loadStats(), { root = ROOT } = {}) {
  if (!videos.length) return 'Chưa có số liệu nào. Thêm bằng: node tools/youtube-stats.mjs add <tên> --stayed ... --curve ...\n';
  const lines = ['# Số liệu YouTube theo từng video', '', `${videos.length} video${videos.length < 5 ? '. Còn ít: xem từng chỗ rơi, chưa kết luận kiểu nào giữ chân tốt hơn' : ''}.`, ''];
  for (const v of [...videos].sort((a, b) => (b.stayed ?? -1) - (a.stayed ?? -1))) {
    const script = findBrief(v, root);
    lines.push(`## ${v.title || v.name}`, '');
    lines.push(`- **Ở lại xem:** ${v.stayed ?? 'chưa có'}${Number.isFinite(v.stayed) ? '%' : ''}${v.views ? `, ${v.views} lượt xem` : ''}${v.avg ? `, xem trung bình ${v.avg}% video` : ''}`);
    if (script?.shape) lines.push(`- **Kiểu kể:** ${script.shape}`);
    if (v.curve) for (const d of drops(v.curve)) lines.push(`- **Rơi nhanh ở giây ${d.from}–${d.to}:** ${d.start}% xuống ${d.stop}%${script ? `, lúc đó đang nói: "${saidDuring(script, d)}"` : ''}`);
    if (!script) lines.push('- Không tìm thấy brief cùng tên: ghi thêm --brief đường/dẫn.json để biết câu nào.');
    lines.push('');
  }
  const groups = {};
  for (const v of videos) { const shape = findBrief(v, root)?.shape; if (shape && Number.isFinite(v.stayed)) (groups[shape] ||= []).push(v.stayed); }
  const solid = Object.entries(groups).filter(([, x]) => x.length >= 3);
  if (solid.length > 1) lines.push('## Theo kiểu kể (từ 3 video trở lên)', '', ...solid.sort((a, b) => b[1].reduce((p, q) => p + q, 0) / b[1].length - a[1].reduce((p, q) => p + q, 0) / a[1].length).map(([s, x]) => `- **${s}:** trung bình ${(x.reduce((p, q) => p + q, 0) / x.length).toFixed(1)}% ở lại (${x.length} video)`), '');
  return `${lines.join('\n').trim()}\n`;
}

export function upsert(videos, entry, today = new Date().toISOString().slice(0, 10)) {
  const old = videos.find((v) => v.name === entry.name);
  const clean = Object.fromEntries(Object.entries(entry).filter(([, x]) => x !== undefined));
  if (!old) return [...videos, { ...clean, updated: today }];
  const { history = [], ...before } = old;
  return videos.map((v) => (v === old ? { ...before, ...clean, updated: today, history: [...history, { updated: before.updated, stayed: before.stayed, views: before.views }] } : v));
}

// Studio's export changes its column names with the language and the year: match what each one is about.
export function parseCsv(text) {
  const rows = []; let row = []; let cell = ''; let quoted = false;
  for (let i = 0; i < text.length; i += 1) {
    const c = text[i];
    if (quoted) { if (c === '"' && text[i + 1] === '"') { cell += '"'; i += 1; } else if (c === '"') quoted = false; else cell += c; }
    else if (c === '"') quoted = true;
    else if (c === ',') { row.push(cell); cell = ''; }
    else if (c === '\n') { row.push(cell.replace(/\r$/, '')); rows.push(row); row = []; cell = ''; }
    else cell += c;
  }
  if (cell || row.length) { row.push(cell); rows.push(row); }
  return rows.filter((r) => r.some(Boolean));
}
export function fromCsv(text) {
  const [head, ...rows] = parseCsv(text.replace(/^\uFEFF/, ''));
  const col = (re) => head.findIndex((h) => re.test(h.trim()));
  const cols = { id: col(/^(content|video|nội dung)$/i), title: col(/title|tiêu đề/i), published: col(/publish|xuất bản|đăng/i), views: col(/^(views|số lượt xem|lượt xem)$/i), stayed: col(/stayed to watch|đã ở lại|ở lại xem|tiếp tục xem/i), avg: col(/average percentage viewed|phần trăm xem trung bình|tỷ lệ.*xem trung bình/i) };
  if (cols.title < 0) throw new Error('Không thấy cột tiêu đề video trong file CSV.');
  const num = (r, i) => { if (i < 0 || r[i] === undefined || r[i] === '') return undefined; const n = Number(String(r[i]).replace(/[%\s,]/g, '')); return Number.isFinite(n) ? n : undefined; };
  return rows.filter((r) => r[cols.title]).map((r) => ({ id: cols.id >= 0 ? r[cols.id] : undefined, title: r[cols.title], published: cols.published >= 0 ? r[cols.published] : undefined, views: num(r, cols.views), stayed: num(r, cols.stayed), avg: num(r, cols.avg) }));
}

const slug = (s) => s.normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 60);

function main(argv) {
  const [cmd, ...rest] = argv;
  const flag = (name) => { const i = rest.indexOf(`--${name}`); return i < 0 ? undefined : rest.splice(i, 2)[1]; };
  const file = statsFile();
  if (cmd === 'add') {
    const n = (name, max) => {
      const x = flag(name); if (x === undefined) return undefined;
      const v = Number(String(x).replace('%', ''));
      if (!Number.isFinite(v) || v < 0 || (max && v > max)) throw new Error(`--${name} phải là số${max ? ` từ 0 đến ${max}` : ''}, đang là "${x}".`);
      return v;
    };
    const c = flag('curve');
    const entry = { stayed: n('stayed', 100), views: n('views'), avg: n('avg'), subs: n('subs'), seconds: n('seconds'), title: flag('title'), published: flag('published'), brief: flag('brief'), genre: flag('genre'), curve: c ? parseCurve(c) : undefined };
    const [who] = rest;
    if (!who) throw new Error('Thiếu tên video hoặc đường dẫn brief.');
    if (who.endsWith('.json')) { entry.brief ||= path.relative(ROOT, path.resolve(who)); const b = JSON.parse(fs.readFileSync(who, 'utf8')); entry.name = b.name; entry.title ||= b.publish?.title || b.title; } else entry.name = who;
    if (entry.stayed === undefined && !entry.curve && entry.views === undefined) throw new Error('Cần ít nhất --stayed, --curve hoặc --views.');
    const videos = upsert(loadStats(file), entry);
    saveStats(videos, file);
    console.log(`Đã ghi ${entry.name} (${videos.length} video).`);
    console.log(report([videos.find((v) => v.name === entry.name)]));
  } else if (cmd === 'import') {
    let videos = loadStats(file);
    const rows = fromCsv(fs.readFileSync(rest[0], 'utf8'));
    for (const r of rows) { const old = videos.find((v) => (r.id && v.id === r.id) || v.title === r.title); videos = upsert(videos, { ...r, name: old?.name || slug(r.title) }); }
    saveStats(videos, file);
    console.log(`Đã nhập ${rows.length} video.`);
  } else if (cmd === 'report') {
    const out = flag('out');
    const text = report(loadStats(file));
    if (out) fs.writeFileSync(out, text); else console.log(text);
  } else throw new Error('Dùng: add | import | report (xem đầu file tools/youtube-stats.mjs).');
}
if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try { main(process.argv.slice(2)); } catch (error) { console.error(`[stats] ${error.message}`); process.exitCode = 1; }
}
