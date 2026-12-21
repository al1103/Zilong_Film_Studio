#!/usr/bin/env node
// episode.mjs — the "Ở thị trấn này..." story format (docs/town-stories.md).
//
// One brief (examples/town/*.json) holds the rule, the seven beats as narration lines and the
// shots under each line. This tool:
//   1. checks the episode: the three rule questions, the seven beats in order, seeds planted in
//      the first half and paid at the reveal, kid-safe words, nothing borrowed from another channel,
//      60-100 s, no shot held too long, a new rule (not one an earlier episode used);
//   2. times it: a line lasts its syllable count at the narration pace (Vietnamese syllables are
//      the space-separated tokens), shots split their line, captions come in 2-4 syllable chunks
//      timed word by word;
//   3. writes <name>.timeline.json for Blender (tools/town/town.py), the sound (tools/blocky/audio.py)
//      and the captions (tools/blocky/compose.py).
//
// Usage: node tools/town/episode.mjs brief.json [--write timeline.json] [--beats beats.md]
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { tokens, syllables, chunkLine, planTimeline as planShared, plain, lower } from '../blocky/timeline.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
export const BEATS = ['luat', 'canh-bao', 'den', 'manh-moi', 'cai-gia', 'lat', 'chot'];
// Where each beat should start, as a share of the whole video (docs/town-stories.md, "7 nhịp").
export const BEAT_WINDOWS = {
  luat: [0, 0.02], 'canh-bao': [0.08, 0.26], den: [0.14, 0.34], 'manh-moi': [0.28, 0.5],
  'cai-gia': [0.38, 0.6], lat: [0.55, 0.8], chot: [0.72, 0.92],
};
export const BEAT_LABELS = {
  luat: 'Luật + tour cách lách', 'canh-bao': 'Cái giá (lời đồn)', den: 'Đến nơi, lỡ phá luật',
  'manh-moi': 'Gieo manh mối', 'cai-gia': 'Nạn nhân chứng minh cái giá', lat: 'Lật: lý do thật',
  chot: 'Giải bằng chính điều bị cấm + loop',
};
export const DEFAULTS = {
  syllablesPerSecond: 4.4, pause: 0.25, sentencePause: 0.15, lead: 0.1, tail: 0.6,
  duration: [60, 100], maxRuleWords: 10, minGags: 5, minSeeds: 3, maxHookWords: 5,
  shotMax: 3.2, shotHardMax: 4.6, shotMin: 0.7, pace: [3.6, 5.2], protagonistAfter: 0.1,
};
export const UNSAFE = ['chết', 'máu', 'giết', 'hẹn hò', 'bạn gái', 'bạn trai', 'người yêu', 'tự tử', 'súng', 'dao găm', 'ma quỷ', 'xác'];
const SIZES = ['xclose', 'close', 'mid', 'wide', 'top', 'ots', 'low', 'sign'];
// what town.py can build and do (read from the Python so the two never drift)
const readPy = (rel) => { try { return fs.readFileSync(path.join(ROOT, rel), 'utf8'); } catch { return ''; } };
export const THING_KINDS = [...readPy('tools/town/things.py').matchAll(/@kind\('([\w-]+)'/g)].map((m) => m[1]);
export const DOS = [...new Set([...readPy('tools/blocky/kit.py').matchAll(/do (?:==|in) \(?'([\w-]+)'(?:, '([\w-]+)')?/g)].flatMap((m) => [m[1], m[2]]).filter(Boolean))];
export const ANIMS = ['spin', 'bob', 'sway', 'fall', 'rise', 'pop', 'shake', 'roll', 'pulse'];
export const EXTRAS = ['cook', 'granny', 'young-woman', 'boy', 'girl', 'old-man', 'postman', 'farmer', 'guard'];
const MOVES = ['push', 'pull', 'still', 'drift', 'orbit-l', 'orbit-r', 'crane-up', 'crane-down', 'shake'];

export function config(brief) {
  try {
    const c = JSON.parse(fs.readFileSync(path.join(ROOT, 'opuscraft.config.json'), 'utf8')).town || {};
    // a brief may declare its own length window (e.g. a 30 s short: town.duration [25, 40]); default 60-100 s
    return { ...DEFAULTS, ...c, ...(brief?.town?.duration ? { duration: brief.town.duration } : {}) };
  } catch {
    return { ...DEFAULTS };
  }
}

export function loadBible() {
  return JSON.parse(fs.readFileSync(path.join(ROOT, 'shotcraft/town-bible.json'), 'utf8'));
}

export { tokens, syllables, chunkLine };
/** Start and end of every line, shot and caption chunk (shared timing, town defaults). */
export function planTimeline(brief, cfg = config(brief)) {
  return planShared(brief, { ...cfg, syllablesPerSecond: brief.town?.syllablesPerSecond || cfg.syllablesPerSecond });
}


function protagonist(bible) {
  return Object.entries(bible.cast).find(([, c]) => /chính/.test(c.role))?.[0] || 'bi';
}

/** Every problem with the episode, as readable lines (empty = clean). */
export function checkEpisode(brief, { bible = loadBible(), cfg = config(brief), others = [] } = {}) {
  const errors = [];
  const town = brief.town || {};
  if (brief.format !== 'town') errors.push('format phải là "town"');
  if (!Array.isArray(brief.lines) || !brief.lines.length) return [...errors, 'thiếu lines'];
  // the three questions (docs/town-stories.md)
  const ruleWords = tokens(town.rule || '').length;
  if (!ruleWords) errors.push('Câu 1: thiếu town.rule');
  else if (ruleWords > cfg.maxRuleWords) errors.push(`Câu 1: luật ${ruleWords} từ, phải dưới ${cfg.maxRuleWords + 1} ("${town.rule}")`);
  if (!town.frame) errors.push('Câu 2: thiếu town.frame (luật nhìn thấy được trong một khung)');
  if (!brief.lines[0].shots?.[0]?.see) errors.push('Câu 2: khung đầu phải có "see"');
  if ((town.gags || []).length < cfg.minGags) errors.push(`Câu 3: cần ít nhất ${cfg.minGags} cách lách luật (town.gags), có ${(town.gags || []).length}`);
  if (!brief.hook || tokens(brief.hook).length > cfg.maxHookWords) errors.push(`hook phải 1-${cfg.maxHookWords} từ`);
  if (!/^ở thị trấn này/.test(lower(plain(brief.lines[0].text)))) errors.push('câu đầu phải mở bằng "Ở thị trấn này"');
  for (const k of ['exception', 'cost', 'reveal', 'resolve']) if (!town[k]) errors.push(`thiếu town.${k}`);
  if (!town.comment) errors.push('thiếu town.comment (câu hỏi bình luận gắn với luật)');

  const tl = planTimeline(brief, cfg);
  const [dmin, dmax] = cfg.duration;
  if (tl.duration < dmin || tl.duration > dmax) errors.push(`dài ${tl.duration.toFixed(1)} s, cần ${dmin}-${dmax} s`);
  const syl = tl.lines.reduce((s, l) => s + l.syllables, 0);
  const pace = syl / tl.lines.reduce((s, l) => s + (l.end - l.start), 0);
  if (pace < cfg.pace[0] || pace > cfg.pace[1]) errors.push(`nhịp đọc ${pace.toFixed(2)} âm tiết/s, cần ${cfg.pace[0]}-${cfg.pace[1]}`);

  // seven beats, in order, each starting inside its window
  const firstOf = {};
  let last = -1;
  tl.lines.forEach((l) => {
    const bi = BEATS.indexOf(l.beat);
    if (bi === -1) errors.push(`câu ${l.n}: beat "${l.beat}" không có trong ${BEATS.join(', ')}`);
    else if (bi < last) errors.push(`câu ${l.n}: beat "${l.beat}" quay lại sau "${BEATS[last]}"`);
    else last = bi;
    if (!(l.beat in firstOf)) firstOf[l.beat] = l.start;
  });
  for (const b of BEATS) {
    if (!(b in firstOf)) { errors.push(`thiếu nhịp "${b}" (${BEAT_LABELS[b]})`); continue; }
    const share = firstOf[b] / tl.duration;
    const [lo, hi] = BEAT_WINDOWS[b];
    if (share < lo - 1e-9 || share > hi + 1e-9) errors.push(`nhịp "${b}" bắt đầu ở ${(share * 100).toFixed(0)}%, cần ${lo * 100}-${hi * 100}%`);
  }

  // seeds: planted in the first half, paid back after the reveal starts
  const seeds = town.seeds || [];
  if (seeds.length < cfg.minSeeds) errors.push(`cần ít nhất ${cfg.minSeeds} manh mối (town.seeds), có ${seeds.length}`);
  const revealAt = tl.lines.find((l) => l.beat === 'lat')?.n ?? Infinity;
  for (const s of seeds) {
    const p = tl.lines[s.plant - 1];
    const q = tl.lines[s.pay - 1];
    if (!p || !q) { errors.push(`manh mối "${s.id}": câu gieo/trả không có`); continue; }
    if (p.start / tl.duration > 0.55) errors.push(`manh mối "${s.id}" gieo muộn (câu ${s.plant})`);
    if (s.pay < revealAt) errors.push(`manh mối "${s.id}" trả trước lúc lật (câu ${s.pay})`);
  }

  // the protagonist shows up after the rule stands
  const hero = protagonist(bible);
  const firstHero = tl.shots.find((s) => (s.actors || []).some((a) => a.id === hero));
  if (firstHero && firstHero.start / tl.duration < cfg.protagonistAfter) errors.push(`${hero} xuất hiện quá sớm (${firstHero.start.toFixed(1)} s): để luật đứng vững trước`);

  // the last line loops into the first: short and repeats a word of the hook line
  const lastLine = plain(brief.lines.at(-1).text);
  const firstWords = new Set(tokens(lower(brief.lines[0].text)).map((w) => w.replace(/[.,!?:]/g, '')));
  if (tokens(lastLine).length > 12) errors.push('câu cuối phải ≤12 từ');
  if (!tokens(lower(lastLine)).some((w) => firstWords.has(w.replace(/[.,!?:]/g, '')) && w.length > 2)) errors.push('câu cuối phải lặp một từ của câu đầu để loop');

  // the episode's own things (tools/town/things.py)
  const thingIds = new Set();
  for (const th of town.things || []) {
    if (!/^[a-z0-9-]+$/.test(th.id || '')) errors.push(`town.things: id "${th.id}" phải là chữ thường, số, gạch nối`);
    else if (thingIds.has(th.id)) errors.push(`town.things: trùng id "${th.id}"`);
    thingIds.add(th.id);
    if (!THING_KINDS.includes(th.kind)) errors.push(`town.things "${th.id}": kind "${th.kind}" không có (có: ${THING_KINDS.join(', ')})`);
    if (typeof th.at === 'string' && !bible.town.places[th.at]) errors.push(`town.things "${th.id}": at "${th.at}" không phải địa điểm`);
  }
  if (town.stools === false) {
    for (const s of tl.shots) {
      if ((s.actors || []).some((a) => a.at === 'gap' || a.slot != null)) errors.push(`shot ${s.id}: tập không có ghế (town.stools false) mà đặt người vào ghế`);
      if (s.props?.chains === 'falling' || s.props?.blue_stool) errors.push(`shot ${s.id}: tập không có ghế mà dùng xích/ghế xanh`);
    }
  }

  // shots
  const castIds = new Set(Object.keys(bible.cast));
  tl.shots.forEach((s) => {
    const d = s.end - s.start;
    const moving = s.cam?.move && s.cam.move !== 'still';
    if (d > cfg.shotHardMax) errors.push(`shot ${s.id} dài ${d.toFixed(1)} s, tối đa ${cfg.shotHardMax} s: tách thêm shot`);
    else if (d > cfg.shotMax && !moving) errors.push(`shot ${s.id} dài ${d.toFixed(1)} s mà máy đứng yên`);
    if (d < cfg.shotMin) errors.push(`shot ${s.id} chỉ ${d.toFixed(2)} s`);
    if (!s.see) errors.push(`shot ${s.id}: thiếu "see" (tả khung hình để duyệt)`);
    if (!s.cam || !SIZES.includes(s.cam.size)) errors.push(`shot ${s.id}: cam.size phải là ${SIZES.join('|')}`);
    if (s.cam && !MOVES.includes(s.cam.move || 'still')) errors.push(`shot ${s.id}: cam.move "${s.cam.move}" không có`);
    const staged = new Set((s.actors || []).map((a) => a.id));
    const on = s.cam?.on;
    if (Array.isArray(on) && (on.length !== 2 || !on.every((v) => typeof v === 'number'))) errors.push(`shot ${s.id}: cam.on là mảng thì phải là toạ độ [x, y], không phải danh sách tên`);
    if (s.props?.calendar_spin && !town.board?.spin && (town.board || town.stools === false)) errors.push(`shot ${s.id}: dùng calendar_spin mà town.board.spin chưa có (bảng sẽ hiện số của tập khác)`);
    if (on && !bible.town.places[on] && !Array.isArray(on) && !staged.has(on) && !thingIds.has(on)) errors.push(`shot ${s.id}: máy nhắm "${on}" nhưng "${on}" không có trong actors của shot, cũng không phải địa điểm hay đồ vật (town.things)`);
    for (const a of s.actors || []) {
      if (!castIds.has(a.id) && !a.extra) errors.push(`shot ${s.id}: "${a.id}" không có trong dàn nhân vật và không có "extra"`);
      if (typeof a.extra === 'string' && !EXTRAS.includes(a.extra)) errors.push(`shot ${s.id}: extra "${a.extra}" không có (có: ${EXTRAS.join(', ')}, hoặc một object màu áo)`);
      if (a.do && DOS.length && !DOS.includes(a.do)) errors.push(`shot ${s.id}: "${a.id}" do "${a.do}" không có (có: ${DOS.join(', ')})`);
      if (typeof a.at === 'string' && !bible.town.places[a.at] && !thingIds.has(a.at)) errors.push(`shot ${s.id}: "${a.id}" at "${a.at}" không phải địa điểm`);
    }
    const p = s.props || {};
    for (const key of ['show', 'hide']) for (const id of p[key] || []) if (!thingIds.has(id)) errors.push(`shot ${s.id}: props.${key} "${id}" không có trong town.things`);
    for (const key of ['anim', 'move', 'text']) for (const id of Object.keys(p[key] || {})) if (!thingIds.has(id)) errors.push(`shot ${s.id}: props.${key} "${id}" không có trong town.things`);
    for (const [id, a] of Object.entries(p.anim || {})) if (!ANIMS.includes(a)) errors.push(`shot ${s.id}: anim "${a}" không có (có: ${ANIMS.join(', ')})`);
    for (const [who, id] of Object.entries(p.hold || {})) {
      if (!thingIds.has(id)) errors.push(`shot ${s.id}: props.hold "${id}" không có trong town.things`);
      if (!staged.has(who)) errors.push(`shot ${s.id}: props.hold "${who}" không có trong actors của shot`);
    }
  });

  // kid-safe words, nothing borrowed from another channel
  const allText = lower([brief.title, town.rule, ...brief.lines.map((l) => plain(l.text)), ...(town.gags || [])].join(' \n '));
  for (const w of UNSAFE) if (new RegExp(`(^|[^\\p{L}])${w}($|[^\\p{L}])`, 'u').test(allText)) errors.push(`từ không hợp trẻ em: "${w}"`);
  const avoid = bible.avoid || {};
  for (const p of avoid.phrases || []) if (allText.includes(lower(p))) errors.push(`không dùng cụm của kênh khác: "${p}"`);
  for (const r of avoid.rules || []) if (lower(town.rule || '').includes(lower(r))) errors.push(`luật trùng luật đã nổi của kênh khác: "${r}"`);
  const looks = lower(JSON.stringify(bible.cast));
  for (const l of avoid.looks || []) if (looks.includes(lower(l))) errors.push(`nhân vật dùng nhận diện của kênh khác: "${l}"`);

  // a new rule per episode
  for (const o of others) {
    if (o.name !== brief.name && o.town?.rule && lower(o.town.rule) === lower(town.rule || '')) errors.push(`luật đã dùng ở tập "${o.name}"`);
  }
  return errors;
}

/** The beat list sent to the owner for approval before the full render. */
export function beatList(brief, tl) {
  const out = [`# ${plain(brief.title)}`, '', `Luật: ${brief.town.rule}  `, `Dài: ${tl.duration.toFixed(1)} s, ${tl.shots.length} shot`, ''];
  let beat = null;
  for (const l of tl.lines) {
    if (l.beat !== beat) { beat = l.beat; out.push('', `## ${BEAT_LABELS[beat]}`); }
    out.push(`${l.n}. [${l.start.toFixed(1)}s] ${l.text}`);
    for (const s of tl.shots.filter((x) => x.line === l.n)) out.push(`   - ${s.id} (${(s.end - s.start).toFixed(1)} s, ${s.cam.size}/${s.cam.move || 'still'}): ${s.see}`);
  }
  out.push('', '## Manh mối', ...brief.town.seeds.map((s) => `- ${s.what}: gieo câu ${s.plant}, trả câu ${s.pay}`));
  return out.join('\n') + '\n';
}

function othersBesides(file) {
  const dir = path.join(ROOT, 'examples/town');
  if (!fs.existsSync(dir)) return [];
  return fs.readdirSync(dir).filter((f) => f.endsWith('.json') && path.join(dir, f) !== path.resolve(file))
    .map((f) => JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8')));
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2);
  const opt = (k) => { const i = args.indexOf(k); return i === -1 ? null : args.splice(i, 2)[1]; };
  const write = opt('--write');
  const beats = opt('--beats');
  const file = args[0];
  if (!file) { console.error('Usage: node tools/town/episode.mjs brief.json [--write timeline.json] [--beats beats.md]'); process.exit(1); }
  const brief = JSON.parse(fs.readFileSync(file, 'utf8'));
  const errors = checkEpisode(brief, { others: othersBesides(file) });
  const tl = planTimeline(brief);
  console.log(`[town] ${brief.name}: ${tl.duration.toFixed(1)} s, ${tl.lines.length} câu, ${tl.shots.length} shot`);
  if (write) { fs.mkdirSync(path.dirname(path.resolve(write)), { recursive: true }); fs.writeFileSync(write, JSON.stringify({ ...tl, brief }, null, 1)); }
  if (beats) fs.writeFileSync(beats, beatList(brief, tl));
  if (errors.length) { for (const e of errors) console.log(`  ✗ ${e}`); process.exit(1); }
  console.log('  ✓ ba câu hỏi luật, 7 nhịp, manh mối, an toàn trẻ em, nhịp shot');
}
