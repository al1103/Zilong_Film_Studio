#!/usr/bin/env node
// Sổ dự án của studio nhiều agent (docs/studio-agents.md). Đạo diễn điều phối (studio-director) dùng nó để
// nhận dự án, biết agent nào được chạy tiếp, ghi cổng đạt/trượt và báo 3 dòng sau mỗi cổng.
//
//   node tools/studio.mjs profiles
//   node tools/studio.mjs intake <thư mục dự án> (--brief B.json | --genre G | --profile P) [--title T] [--dimension 2d|3d]
//   node tools/studio.mjs next <thư mục dự án>            # các agent chạy được ngay (song song được)
//   node tools/studio.mjs gate <thư mục> <A0..A10> pass|fail --done "..." --measure "..." --blocked "..." [--to A2] [--brief B.json]
//   node tools/studio.mjs decide <thư mục> "<quyết định của đạo diễn hoặc chủ repo>"
//   node tools/studio.mjs status <thư mục>
//
// Trạng thái nằm ở <thư mục>/studio.json; studio.md được viết lại sau mỗi lệnh để người đọc.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const PROFILES_PATH = path.join(ROOT, 'shotcraft', 'studio-profiles.json');
export const ORDER = ['A0', 'A1', 'A2', 'A3', 'A4', 'A5', 'A6', 'A7', 'A8', 'A9', 'A10'];

export function loadStudio(file = PROFILES_PATH) {
  return JSON.parse(fs.readFileSync(file, 'utf8'));
}

export function studioConfig() {
  try {
    return JSON.parse(fs.readFileSync(path.join(ROOT, 'opuscraft.config.json'), 'utf8')).studio ?? {};
  } catch {
    return {};
  }
}

// Chọn hồ sơ: --profile thắng, rồi khớp "match" của hồ sơ (vd look: roblox), rồi format long, rồi genre.
export function profileFor({ brief, genre, profile } = {}, studio = loadStudio()) {
  const ids = Object.keys(studio.profiles);
  if (profile) {
    if (!ids.includes(profile)) throw new Error(`Không có hồ sơ "${profile}". Có: ${ids.join(', ')}`);
    return profile;
  }
  if (brief) {
    for (const id of ids) {
      const match = studio.profiles[id].match;
      if (match && Object.entries(match).every(([k, v]) => brief[k] === v || brief.comic?.[k] === v)) return id;
    }
    if (brief.format === 'long') return 'longform';
    genre = genre ?? brief.genre ?? 'history';
  }
  const hit = ids.find((id) => studio.profiles[id].genre === genre && !studio.profiles[id].match);
  if (!hit) throw new Error(`Thể loại "${genre}" chưa có hồ sơ: chạy A1 đo ≥ 3 video mẫu và thêm hồ sơ mới (docs/studio-agents.md, "Thể loại mới").`);
  return hit;
}

export function intake({ name, title, brief, briefPath, genre, profile, dimension } = {}, studio = loadStudio()) {
  const id = profileFor({ brief, genre, profile }, studio);
  const p = studio.profiles[id];
  const dim = (dimension ?? brief?.studio?.dimension ?? (brief?.comic?.look === '3d' ? '3d' : p.dimension.default)).toLowerCase();
  if (!p.dimension.allowed.includes(dim)) {
    throw new Error(`Hồ sơ ${id} chỉ cho ${p.dimension.allowed.join('/')}, không cho ${dim}.`);
  }
  const realFacts = p.a0 === 'required' || Boolean(brief?.studio?.realFacts);
  const gates = {};
  for (const a of ORDER) gates[a] = { status: a === 'A0' && !realFacts ? 'skipped' : 'open', rounds: 0, log: [] };
  return {
    version: 1,
    name: name ?? brief?.name ?? 'du-an',
    title: title ?? brief?.title ?? name ?? '',
    profile: id,
    genre: p.genre,
    dimension: dim,
    brief: briefPath ?? null,
    pipeline: p.pipeline,
    createdAt: new Date().toISOString(),
    needsOwner: p.pipeline ? null : (p.status ?? 'Hồ sơ chưa có khuôn dựng: chủ repo quyết.'),
    decisions: [],
    gates,
  };
}

const done = (state, a) => ['pass', 'skipped'].includes(state.gates[a].status);

export function readyAgents(state, studio = loadStudio()) {
  return ORDER.filter((a) => state.gates[a].status === 'open' || state.gates[a].status === 'fail')
    .filter((a) => studio.agents[a].needs.every((n) => done(state, n)));
}

function dependents(agent, studio) {
  const out = new Set();
  let grew = true;
  while (grew) {
    grew = false;
    for (const a of ORDER) {
      if (out.has(a)) continue;
      if (studio.agents[a].needs.some((n) => n === agent || out.has(n))) { out.add(a); grew = true; }
    }
  }
  return [...out];
}

// Ghi một cổng. pass chỉ được khi mọi đầu vào đã qua. fail trả lỗi về agent chịu trách nhiệm (--to, mặc định
// chính agent đó): agent ấy và mọi agent sau nó mở lại. Quá maxFixRounds vòng thì đạo diễn tự chọn cách sửa tốt
// nhất và đi tiếp (chủ repo 18/12: "tự suy nghĩ cái nào hơn thay vì hỏi tôi"; studio.afterMaxRounds "director").
// Chỉ khi afterMaxRounds là "owner" thì sổ mới ghi "Cần chủ repo quyết".
export function recordGate(state, agent, verdict, { done: did = '', measure = '', blocked = '', to } = {}, studio = loadStudio(), cfg = studioConfig()) {
  if (!ORDER.includes(agent)) throw new Error(`Không có agent ${agent}.`);
  if (!['pass', 'fail'].includes(verdict)) throw new Error('Kết luận cổng là pass hoặc fail.');
  const gate = state.gates[agent];
  if (gate.status === 'skipped') throw new Error(`${agent} được bỏ qua trong dự án này.`);
  const missing = studio.agents[agent].needs.filter((n) => !done(state, n));
  if (missing.length) throw new Error(`${agent} chưa được chạy: còn chờ cổng ${missing.join(', ')}.`);
  if (!did || !measure || !blocked) throw new Error('Báo cáo cổng cần đủ 3 dòng: --done, --measure, --blocked (ghi "không" nếu không vướng).');
  const owner = to ?? agent;
  if (!ORDER.includes(owner)) throw new Error(`Không có agent ${owner}.`);
  const at = new Date().toISOString();
  gate.log.push({ at, verdict, done: did, measure, blocked, ...(verdict === 'fail' ? { to: owner } : {}) });
  if (verdict === 'pass') {
    gate.status = 'pass';
    return state;
  }
  gate.status = 'fail';
  const maxRounds = cfg.maxFixRounds ?? 3;
  for (const a of [owner, ...dependents(owner, studio)]) {
    const g = state.gates[a];
    if (g.status === 'skipped') continue;
    if (a === owner) g.rounds += 1;
    if (a !== agent) g.status = a === owner ? 'fail' : 'open';
  }
  if (state.gates[owner].rounds >= maxRounds) {
    const why = `Cổng ${agent} trượt ${state.gates[owner].rounds} vòng, lỗi trả về ${owner}: ${did} / ${blocked}`;
    if ((cfg.afterMaxRounds ?? 'director') === 'owner') state.needsOwner = why;
    else state.directorDecides = `${why}. Đạo diễn tự chọn cách sửa tốt nhất (đổi hướng, đổi phương án, bỏ chi tiết gây lỗi), ghi bằng \`decide\`, rồi chạy lại ${owner}; không hạ ngưỡng chấm.`;
  }
  return state;
}

export function renderMarkdown(state, studio = loadStudio()) {
  const p = studio.profiles[state.profile];
  const mark = { pass: '✓', fail: '✗', open: '○', skipped: '–' };
  const lines = [
    `# Dự án studio: ${state.title || state.name}`,
    '',
    `- Hồ sơ: **${state.profile}** (${p.label}; prompt ${p.promptProfile}), thể loại brief: ${state.genre ?? 'chưa có'}`,
    `- Chiều hình: **${state.dimension.toUpperCase()}** (${p.dimension.note ?? ''}); giữ nguyên cả phim, đổi là việc của chủ repo`,
    `- Khung ${Array.isArray(p.frame) ? p.frame.join('×') : p.frame}, độ dài ${p.length}`,
    `- Dựng bằng: ${state.pipeline ? '`' + state.pipeline + '`' : 'chưa có khuôn dựng'}`,
    `- Brief: ${state.brief ?? 'chưa có (A2 viết)'}`,
  ];
  if (state.needsOwner) lines.push('', `**Cần chủ repo quyết:** ${state.needsOwner}`);
  if (state.directorDecides) lines.push('', `**Đạo diễn tự quyết:** ${state.directorDecides}`);
  const ready = readyAgents(state, studio);
  lines.push('', `Chạy được ngay: ${ready.length ? ready.map((a) => `${a} ${studio.agents[a].name}`).join(', ') : 'không còn'}`, '');
  lines.push('| Cổng | Agent | Việc | Trạng thái | Vòng sửa |', '|---|---|---|---|---|');
  for (const a of ORDER) {
    const g = state.gates[a];
    lines.push(`| ${a} | ${studio.agents[a].name} | ${studio.agents[a].job} | ${mark[g.status]} ${g.status} | ${g.rounds} |`);
  }
  lines.push('', '## Báo cáo sau mỗi cổng');
  const log = ORDER.flatMap((a) => state.gates[a].log.map((e) => ({ a, ...e }))).sort((x, y) => x.at.localeCompare(y.at));
  if (!log.length) lines.push('', 'Chưa có cổng nào.');
  for (const e of log) {
    lines.push('', `**${e.a} ${e.verdict === 'pass' ? 'ĐẠT' : `TRƯỢT → ${e.to}`}** (${e.at.slice(0, 16).replace('T', ' ')})`,
      `1. Xong: ${e.done}`, `2. Số đo: ${e.measure}`, `3. Vướng: ${e.blocked}`);
  }
  if (state.decisions.length) {
    lines.push('', '## Quyết định đã chốt (không bàn lại)');
    for (const d of state.decisions) lines.push(`- ${d.at.slice(0, 10)}: ${d.text}`);
  }
  return `${lines.join('\n')}\n`;
}

function save(dir, state, studio) {
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, 'studio.json'), `${JSON.stringify(state, null, 2)}\n`);
  fs.writeFileSync(path.join(dir, 'studio.md'), renderMarkdown(state, studio));
}

const load = (dir) => JSON.parse(fs.readFileSync(path.join(dir, 'studio.json'), 'utf8'));

function main(argv) {
  const [cmd, ...rest] = argv;
  const flag = (name) => {
    const i = rest.indexOf(name);
    if (i < 0) return undefined;
    const [v] = rest.splice(i, 2).slice(1);
    return v;
  };
  const studio = loadStudio();
  if (cmd === 'profiles') {
    for (const [id, p] of Object.entries(studio.profiles)) {
      console.log(`${id.padEnd(11)} ${p.dimension.default}/${p.dimension.allowed.join('|')}  ${p.label}${p.pipeline ? '' : ' (chưa có khuôn dựng)'}`);
    }
    return;
  }
  if (cmd === 'intake') {
    const briefPath = flag('--brief');
    const opts = { genre: flag('--genre'), profile: flag('--profile'), title: flag('--title'), dimension: flag('--dimension') };
    const [dir] = rest;
    if (!dir) throw new Error('Thiếu thư mục dự án.');
    const brief = briefPath ? JSON.parse(fs.readFileSync(briefPath, 'utf8')) : undefined;
    const state = intake({ name: path.basename(path.resolve(dir)), brief, briefPath, ...opts }, studio);
    save(dir, state, studio);
    console.log(renderMarkdown(state, studio));
    return;
  }
  const dir = rest[0];
  if (!dir) throw new Error('Thiếu thư mục dự án.');
  if (cmd === 'next') {
    const state = load(dir);
    const ready = readyAgents(state, studio);
    if (state.needsOwner) console.log(`Cần chủ repo quyết: ${state.needsOwner}`);
    if (state.directorDecides) console.log(`Đạo diễn tự quyết: ${state.directorDecides}`);
    for (const a of ready) {
      const extra = studio.profiles[state.profile].checks?.[a] ?? [];
      console.log(`${a} ${studio.agents[a].name}: ${studio.agents[a].job} → ${studio.agents[a].output}`);
      for (const c of [...studio.gates[a], ...extra]) console.log(`   [ ] ${c}`);
    }
    if (!ready.length) console.log('Không còn agent nào chạy được.');
    return;
  }
  if (cmd === 'gate') {
    const [, agent, verdict] = rest;
    const report = { done: flag('--done'), measure: flag('--measure'), blocked: flag('--blocked'), to: flag('--to') };
    const briefPath = flag('--brief');
    const state = recordGate(load(dir), agent, verdict, report, studio);
    if (briefPath) {
      state.brief = briefPath;
      state.title = JSON.parse(fs.readFileSync(briefPath, 'utf8')).title ?? state.title;
    }
    save(dir, state, studio);
    const e = state.gates[agent].log.at(-1);
    console.log(`${agent} ${verdict === 'pass' ? 'ĐẠT' : `TRƯỢT → ${e.to}`}\n1. Xong: ${e.done}\n2. Số đo: ${e.measure}\n3. Vướng: ${e.blocked}`);
    if (state.needsOwner) console.log(`Cần chủ repo quyết: ${state.needsOwner}`);
    if (state.directorDecides) console.log(`Đạo diễn tự quyết: ${state.directorDecides}`);
    return;
  }
  if (cmd === 'decide') {
    const state = load(dir);
    state.decisions.push({ at: new Date().toISOString(), text: rest.slice(1).join(' ') });
    state.directorDecides = null;               // một quyết định đã chốt: đạo diễn đi tiếp
    save(dir, state, studio);
    return;
  }
  if (cmd === 'status') {
    console.log(renderMarkdown(load(dir), studio));
    return;
  }
  throw new Error('Lệnh: profiles | intake | next | gate | decide | status (xem đầu file tools/studio.mjs).');
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    main(process.argv.slice(2));
  } catch (err) {
    console.error(err.message);
    process.exit(1);
  }
}
