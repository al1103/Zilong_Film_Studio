#!/usr/bin/env node
// brief-gate.mjs — hai cổng bắt buộc cho mọi video sau 23/12 (chủ repo: "sau này các video sau này cũng phải tuân
// theo nguyên tắc mà chất lượng phải tốt. và cốt truyện phải hay mạch lạc"). Chạy trước bước tốn thời gian:
//
//   node tools/brief-gate.mjs BRIEF.json                    mạch truyện (checkCoherence), trước lời đọc và Blender
//   node tools/brief-gate.mjs BRIEF.json --frames DIR       chi tiết hình trên khung xem trước, trước bản đầy đủ
//        [--profile habit|comic|kinetic|town|counter|blink|roblox]
//
// Thoát 0: qua. Thoát 1: trượt, in ra chỗ cần sửa. Thoát 2: không đo được. Brief trong shotcraft/legacy-briefs.json
// (viết trước luật) chỉ cảnh báo. Mức nằm ở shotcraft/retention-rules.json: "coherence" và "picture".
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { checkArc, checkCoherence, isLegacy, loadRetentionRules } from './retention-rules.mjs';
import { templateProblems } from './sameness.mjs';

export function storyProblems(brief, rules = loadRetentionRules()) {
  // A habit Short's struggle, turn and loop (checkArc) used to be scored only on the finished mp4.
  return [...checkCoherence(brief, rules), ...(brief.habit?.shots ? checkArc(brief) : []), ...settingProblems(brief),
    ...templateProblems(brief, rules), ...sourceProblems(brief), ...loopProblems(brief), ...craftProblems(brief, rules), ...whatifProblems(brief)];
}

// What-if films (look "world25", owner 25/12: "quan trọng là cốt truyện mỗi 1 video"): the world and the hero stay the
// same from film to film, so the story has to be new each time and is written down before anything is drawn.
const WHATIF = {
  knows: 'điều nhân vật biết mà người ở đó không biết', needs: 'việc phải làm ngay', backfires: 'kiến thức đó gây rắc rối thế nào',
  pays: 'cuối cùng mất gì', duel: 'bản kia kể ra sao và vì sao người đọc mù chọn bản này',
};
function whatifFilms(dirs = ['examples/world25', 'channel-log']) {
  return dirs.flatMap((dir) => (fs.existsSync(dir) ? fs.readdirSync(dir).filter((f) => f.endsWith('.json')).map((f) => {
    try { return JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8')); } catch { return {}; }
  }) : [])).map((x) => (x.brief?.whatif ? x.brief : x)).filter((x) => x.whatif);
}
export function whatifProblems(brief, films = undefined) {
  if (brief.look !== 'world25') return [];
  const plan = brief.whatif || {};
  const words = (s) => new Set(String(s ?? '').toLowerCase().match(/[\p{L}\p{N}]{4,}/gu) || []);
  const issues = Object.entries(WHATIF).filter(([k]) => words(plan[k]).size < 2).map(([k, what]) => `Phim giả thuyết thiếu whatif.${k}: ${what}.`);
  if (!/sources?:/i.test(brief.publish?.description || '')) issues.push('Phim giả thuyết: nhân vật bịa nhưng thế giới phải thật, mô tả cần dòng "Sources: ...".');
  for (const old of (films ?? whatifFilms()).filter((x) => x.name !== brief.name)) {
    const same = ['knows', 'needs', 'backfires', 'pays'].filter((k) => {
      const [a, b] = [words(plan[k]), words(old.whatif[k])];
      return a.size && [...a].filter((w) => b.has(w)).length / a.size >= 0.6;
    });
    if (same.length >= 2) issues.push(`Truyện trùng khung với "${old.name}" (${same.join(', ')}): đổi điều nhân vật cần hoặc cái giá phải trả, không chỉ đổi thời đại.`);
  }
  return issues;
}

// Picture craft, asked of every new drawn film (owner 23/12: "chất lượng phim thế nào phải tốt hơn hiện tại chứ",
// "tại sao ban đầu tạo không chăm chút ngay từ đầu xiết chặt luôn"): every beat moves, faces come close enough to
// read, text is not shrunk below what a phone shows, and the turn is acted, not only stamped. Levels:
// retention-rules.json "craft"; films made before the rule are listed there.
export function craftProblems(brief, rules = loadRetentionRules()) {
  const craft = rules.craft;
  // collage films have their own gates (tools/collage/build.py); these rules are about drawn puppets
  if (!craft || !brief.comic?.panels || ['kinetic', '3d', 'collage'].includes(brief.comic.look || process.env.GATE_LOOK) || craft.before.includes(brief.name)) return [];
  const beats = brief.beats || [];
  const events = beats.flatMap((b) => b.events || []);
  if (!events.some((e) => e.do === 'puppet')) return [];
  const moves = (e) => craft.motion.includes(e.do) || (e.do === 'puppet' && ((e.move || []).length > 0 || (e.then || []).length > 0));
  const issues = [];
  beats.forEach((beat, i) => {
    if (!(beat.events || []).some(moves)) issues.push(`Nhịp ${i + 1}: không có gì chuyển động. Cho nhân vật đổi động tác ("then"), đi hoặc chạy ("move"), hoặc thêm chuyển động (${craft.motion.join(', ')}).`);
    if (beat.role === 'twist' && !(beat.events || []).some((e) => craft.motion.includes(e.do) || (e.do === 'puppet' && (e.move || []).length))) {
      issues.push(`Nhịp ${i + 1} (cú lật): phải có hành động thật (chạy, đi, ${craft.motion.join(', ')}), không chỉ chữ đóng dấu.`);
    }
  });
  if (brief.comic.extras === false) {                       // the renderer's passers-by are off: the brief fills its streets
    const streets = new Set((brief.comic.panels || []).filter((p) => p.kind === 'scene' && !p.indoor && (p.props || []).filter((x) => ['house', 'hill-town'].includes(x.kind)).length >= 2).map((p) => p.id));
    beats.forEach((beat, i) => {
      const people = (beat.events || []).filter((e) => e.do === 'puppet').length;
      if (streets.has(beat.camera?.panel) && people < 2 && !(beat.events || []).some((e) => craft.motion.includes(e.do))) issues.push(`Nhịp ${i + 1}: phố vắng (comic.extras đang tắt): thêm người hoặc bỏ "extras": false.`);
    });
  }
  const close = events.filter((e) => e.do === 'puppet' && (e.close || Number(e.size) >= craft.faceSize)).length;
  if (close < craft.faceShots) issues.push(`Mặt nhân vật nhỏ trên điện thoại: cần ít nhất ${craft.faceShots} lần nhân vật cỡ lớn ("size" >= ${craft.faceSize} hoặc "close": true), mới có ${close}.`);
  for (const e of events) {
    const min = craft.minText[e.do];
    if (min && e.size != null && Number(e.size) < min) issues.push(`Chữ "${e.text}" cỡ ${e.size}, khó đọc trên điện thoại: ${e.do} tối thiểu ${min}.`);
  }
  return issues;
}

// A 100-day video does not end where it began (owner 23/12: "Bỏ đoạn kết lặp"): the last shot shows something
// the first one did not.
export function loopProblems(brief) {
  const shots = brief.habit?.shots || [];
  if (shots.length < 3) return [];
  // the same picture = the same scene, organ and day (a shot without "day" stays on the day before it)
  let day = 1;
  const keys = shots.map((s) => { day = Number(s.day ?? day); return [s.scene || 'street', s.set, `ngày ${day}`].filter(Boolean).join(' '); });
  if (keys[0] !== keys.at(-1)) return [];
  return [`Đoạn kết quay về cảnh đầu (${keys[0]}): kết bằng một cảnh khác, có điều mới.`];
}

// A viewer (and a YouTube reviewer) must be able to check a factual video: its description names where the facts
// come from. Fiction (town tales, comics of genre "story") is exempt.
export function sourceProblems(brief) {
  const factual = brief.habit?.shots || ['history', 'longform', 'explainer'].includes(brief.genre || (brief.comic?.panels ? 'history' : ''));
  if (!factual || /\bsources?\s*:\s*\S/i.test(brief.publish?.description || '')) return [];
  return ['Mô tả chưa nêu nguồn: thêm dòng "Sources: ..." (tên trang, sách hoặc nghiên cứu trong .facts.md) vào "publish.description".'];
}

// Rule 5 (AGENTS.md): every number and event of a factual film has its source in <brief>.facts.md beside the brief.
export function factsProblems(brief, briefPath) {
  const factual = brief.habit?.shots || brief.look === 'world25' || ['history', 'longform', 'explainer'].includes(brief.genre || (brief.comic?.panels ? 'history' : ''));
  if (!factual || fs.existsSync(briefPath.replace(/\.json$/, '.facts.md'))) return [];
  return [`Thiếu ${path.basename(briefPath).replace(/\.json$/, '.facts.md')} cạnh brief: tra cứu và ghi nguồn cho mọi số, tên, sự kiện trước khi dựng.`];
}

// History sets are drawn for a real time and place (owner 18/12: tra trên mạng trước khi vẽ; scenery.py 23/12): a scene
// with buildings, boats, tents or walls names a sourced style, or brings its own sources.
const DATED = ['house', 'vat', 'flood', 'hill-town', 'boat', 'ship', 'tent', 'wall', 'tower', 'palisade', 'trench', 'stakes'];
const stylesFile = path.join(path.dirname(fileURLToPath(import.meta.url)), 'comic-history', 'scene-styles.json');
export function settingProblems(brief) {
  if (!brief.comic?.panels || !['history', 'longform'].includes(brief.genre || 'history')) return [];
  const { styles } = JSON.parse(fs.readFileSync(stylesFile, 'utf8'));
  const issues = [];
  for (const panel of brief.comic.panels) {
    if (panel.kind !== 'scene' || panel.image) continue;
    const dated = (panel.props || []).filter((p) => DATED.includes(p.kind));
    if (!dated.length) continue;
    const setting = { ...brief.comic.setting, ...panel.setting };
    if (setting.style && !styles[setting.style]) { issues.push(`Cảnh "${panel.id}": không có bối cảnh "${setting.style}". Có: ${Object.keys(styles).join(', ')}.`); continue; }
    const own = (setting.sources || []).some((x) => /^https?:\/\//.test(x.url || '') && x.says);
    const sourced = styles[setting.style]?.sources?.length;
    if (!own && !sourced) issues.push(`Cảnh "${panel.id}" có ${[...new Set(dated.map((p) => p.kind))].join(', ')} mà chưa rõ thời và nơi: ghi comic.setting.style (tools/comic-history/scene-styles.json) hoặc tra mạng rồi ghi comic.setting.sources.`);
  }
  return issues;
}

export function pictureProfile(brief) {
  if (brief.habit) return 'habit';
  if (['town', 'counter', 'blink'].includes(brief.format)) return brief.format;
  if (brief.look === 'roblox') return 'roblox';
  return ['kinetic', '3d'].includes(brief.comic?.look) ? 'kinetic' : 'comic';
}

// rows: tools/frame-quality.py's numbers. One plain frame can be a choice (a title card); a plain set is not.
export function pictureProblems(rows, profile, rules = loadRetentionRules()) {
  const limit = rules.picture?.[profile] || {};
  const issues = [];
  if (!rows.length) return ['Không có khung xem trước nào để đo.'];
  const mean = (key) => rows.reduce((sum, r) => sum + r[key], 0) / rows.length;
  const say = (r) => `${path.basename(r.file)} ${r.empty}%`;
  if (limit.emptyMean != null && mean('empty') > limit.emptyMean) {
    const worst = [...rows].sort((a, b) => b.empty - a.empty).slice(0, 4);
    issues.push(`Cảnh còn trống: trung bình ${mean('empty').toFixed(0)}% khung là mảng phẳng (tối đa ${limit.emptyMean}%). Trống nhất: ${worst.map(say).join(', ')}. Thêm lớp nền, vân bề mặt, đồ vật.`);
  }
  if (limit.emptyFrame != null) {
    const bare = rows.filter((r) => r.empty > limit.emptyFrame);
    if (bare.length > rows.length / 4) issues.push(`${bare.length}/${rows.length} khung trống quá ${limit.emptyFrame}%: ${bare.slice(0, 6).map(say).join(', ')}.`);
  }
  if (limit.burntMean != null && mean('burnt') > limit.burntMean) issues.push(`Cháy sáng: trung bình ${mean('burnt').toFixed(0)}% khung mất chi tiết vì quá sáng (tối đa ${limit.burntMean}%). Hạ đèn, giảm phát sáng.`);
  if (limit.burntFrame != null) {
    const burnt = rows.filter((r) => r.burnt > limit.burntFrame);
    if (burnt.length) issues.push(`Khung cháy sáng: ${burnt.slice(0, 6).map((r) => `${path.basename(r.file)} ${r.burnt}%`).join(', ')} (tối đa ${limit.burntFrame}%).`);
  }
  return issues;
}

export function measureFrames(dir) {
  const out = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'brief-gate-')), 'q.json');
  try {
    const run = spawnSync('python3', [path.join(path.dirname(fileURLToPath(import.meta.url)), 'frame-quality.py'), dir, '--json', out], { encoding: 'utf8' });
    if (run.status !== 0) throw new Error(run.stderr.trim() || 'frame-quality.py lỗi');
    return JSON.parse(fs.readFileSync(out, 'utf8')).rows;
  } finally {
    fs.rmSync(path.dirname(out), { recursive: true, force: true });
  }
}

function main(argv) {
  const args = argv.slice(2);
  const opt = (name) => { const i = args.indexOf(name); return i >= 0 ? args.splice(i, 2)[1] : undefined; };
  const frames = opt('--frames');
  const forced = opt('--profile');
  if (args.length !== 1) {
    console.error('Dùng: node tools/brief-gate.mjs BRIEF.json [--frames THƯ_MỤC [--profile tên]]');
    return 2;
  }
  const brief = JSON.parse(fs.readFileSync(args[0], 'utf8'));
  const rules = loadRetentionRules();
  const label = frames ? 'chi tiết hình' : 'mạch truyện';
  let issues;
  let soft = isLegacy(brief) ? 'brief viết trước luật 23/12' : '';
  let measured = '';
  if (frames) {
    const profile = forced || pictureProfile(brief);
    if (!rules.picture?.[profile]) { console.error(`[gate] không có mức cho "${profile}" trong retention-rules.json`); return 2; }
    const rows = measureFrames(frames);
    issues = pictureProblems(rows, profile, rules);
    const mean = (key) => (rows.reduce((sum, r) => sum + r[key], 0) / rows.length).toFixed(0);
    if (rows.length) measured = ` (${profile}, ${rows.length} khung: trống ${mean('empty')}%, cháy ${mean('burnt')}%)`;
    if (rules.picture[profile].warnOnly) soft ||= `mức của "${profile}" mới là cảnh báo`;
  } else {
    // GATE_BRIEF_IN: the brief as given, when the one checked is a reviewed copy in a work folder
    issues = [...storyProblems(brief, rules), ...factsProblems(brief, process.env.GATE_BRIEF_IN || args[0])];
  }
  if (!issues.length) { console.error(`[gate] ${label}: đạt${measured}`); return 0; }
  console.error(`[gate] ${label}: ${soft ? 'CẢNH BÁO' : 'TRƯỢT'}${measured}`);
  for (const issue of issues) console.error(`  - ${issue}`);
  if (soft) { console.error(`  Vẫn dựng: ${soft}.`); return 0; }
  console.error(`  Dừng trước khi dựng. Luật: ${frames ? 'docs/output-rubric.md (Chi tiết hình)' : 'docs/retention-rules.md (Xương sống và móc nối)'}.`);
  return 1;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try { process.exitCode = main(process.argv); } catch (error) { console.error(`[gate] không chấm được: ${error.message}`); process.exitCode = 2; }
}
