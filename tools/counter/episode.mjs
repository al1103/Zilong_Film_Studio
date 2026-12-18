#!/usr/bin/env node
// episode.mjs — the "truyện có bộ đếm" story format (docs/counter-stories.md).
//
// One mechanic ("mỗi lần bị giục nhanh lên, Bin bé đi một nửa"); every time it fires the counter
// moves one rung of the ladder and the world around the hero changes scale. The state is always on
// screen three ways: the HUD ruler (compose), the device on the hero's wrist (a beep line + an insert
// shot) and the environment (a low shot where props tower over the hero).
//
// This tool checks a chapter brief (examples/counter/*.json) and times it:
//   - the mechanic shows inside the first 15 s, and a first chapter fires it 3 times in its first 60 s;
//   - every trigger is followed, within 3 shots, by the device (insert + beep line) and a scale shot;
//   - each chapter uses all four shot sizes (face, mid, wide, prop/device), ~3 s per image;
//   - each chapter hides one yellow letter of the series word, on screen >= 1.5 s;
//   - lines name their speaker (caption colour), kid-safe words, nothing borrowed from the avoid list.
// It writes <name>.timeline.json with `heights` (the counter over time) for Blender
// (tools/counter/house.py), the sound (tools/blocky/audio.py) and compose (tools/blocky/compose.py).
//
// Usage: node tools/counter/episode.mjs brief.json [--write timeline.json] [--beats beats.md]
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { planTimeline as planShared, plain, lower, syllables } from '../blocky/timeline.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
export const DEFAULTS = {
  syllablesPerSecond: 3.6, pause: 0.5, sentencePause: 0.25, lead: 0.1, tail: 0.8,
  chapterDuration: [35, 150], firstTrigger: 15, firstMinuteTriggers: 3, followShots: 3,
  shotTarget: 3.0, shotAvg: [2.0, 4.0], shotHardMax: 5.5, letterMin: 1.5, shrinkTime: 0.45,
};
export const UNSAFE = ['chết', 'máu', 'giết', 'hẹn hò', 'người yêu', 'tự tử', 'súng', 'dao găm', 'xác', 'ngu', 'đồ béo'];
export const SIZE_KIND = { close: 'face', xclose: 'face', mid: 'mid', wide: 'wide', low: 'wide', prop: 'prop' };
const MOVES = ['push', 'pull', 'still', 'drift', 'crane-up', 'crane-down', 'shake'];

export function config() {
  try {
    const c = JSON.parse(fs.readFileSync(path.join(ROOT, 'opuscraft.config.json'), 'utf8')).counter || {};
    return { ...DEFAULTS, ...c };
  } catch {
    return { ...DEFAULTS };
  }
}

export function loadBible() {
  return JSON.parse(fs.readFileSync(path.join(ROOT, 'shotcraft/counter-bible.json'), 'utf8'));
}

/** The counter over time: a list of {t, from, to, instant} events, sorted. */
export function heightEvents(brief, shots, bible, cfg = config()) {
  const c = bible.series.counter;
  let h = brief.counter?.open ?? c.start;
  const ev = [];
  for (const s of shots) {
    if (s.set != null) { ev.push({ t: s.start, from: h, to: s.set, instant: true, shot: s.id }); h = s.set; }
    if (s.shrink) {
      const t = s.start + (s.end - s.start) * (s.shrink.at ?? 0.5);
      ev.push({ t: r3(t), from: h, to: s.shrink.to, dur: cfg.shrinkTime, shot: s.id });
      h = s.shrink.to;
    }
  }
  return { open: brief.counter?.open ?? c.start, events: ev };
}

export function heightAt(H, t) {
  let h = H.open;
  for (const e of H.events) {
    if (t < e.t) break;
    if (e.instant || t >= e.t + e.dur) h = e.to;
    else { const k = (t - e.t) / e.dur; h = e.from * Math.pow(e.to / e.from, k); }
  }
  return h;
}

export function planTimeline(brief, cfg = config(), bible = loadBible()) {
  const tl = planShared(brief, cfg);
  tl.heights = heightEvents(brief, tl.shots, bible, cfg);
  tl.format = 'counter';
  return tl;
}

export function checkEpisode(brief, { bible = loadBible(), cfg = config() } = {}) {
  const errors = [];
  const tl = planTimeline(brief, cfg, bible);
  const ladder = bible.series.counter.ladder;
  const cast = Object.keys(bible.cast);
  const places = Object.keys(bible.house.places);
  const speakers = Object.keys(bible.speakers);
  if (brief.format !== 'counter') errors.push('format phải là "counter"');
  const [lo, hi] = cfg.chapterDuration;
  if (tl.duration < lo || tl.duration > hi) errors.push(`chương dài ${tl.duration.toFixed(1)} s, cần ${lo}-${hi} s`);
  if (!brief.hook || brief.hook.split(/\s+/).length > 5) errors.push('hook (thẻ chữ khung đầu) cần 1-5 chữ');

  // speakers and words
  const allText = lower(brief.lines.map((l) => plain(l.text)).join(' ') + ' ' + (brief.title || ''));
  brief.lines.forEach((l, i) => {
    if (!speakers.includes(l.who)) errors.push(`câu ${i + 1}: "who" phải là một trong ${speakers.join(', ')}`);
  });
  for (const w of UNSAFE) if (new RegExp(`(^|\\s)${w}(\\s|[.,!?]|$)`).test(allText)) errors.push(`từ không hợp trẻ em: "${w}"`);
  for (const p of bible.avoid.phrases) if (allText.includes(lower(p))) errors.push(`câu chữ mượn của kênh khác: "${p}"`);

  // shots: actors, places, sizes
  const kinds = new Set();
  tl.shots.forEach((s) => {
    const cam = s.cam || {};
    if (!SIZE_KIND[cam.size]) errors.push(`${s.id}: cam.size phải là ${Object.keys(SIZE_KIND).join('/')}`);
    else kinds.add(SIZE_KIND[cam.size]);
    if (cam.move && !MOVES.includes(cam.move)) errors.push(`${s.id}: cam.move "${cam.move}" lạ`);
    const staged = (s.actors || []).map((a) => a.id);
    for (const a of s.actors || []) {
      if (!cast.includes(a.id)) errors.push(`${s.id}: diễn viên "${a.id}" không có trong counter-bible`);
      for (const k of ['at', 'from']) if (a[k] && !Array.isArray(a[k]) && !places.includes(a[k])) errors.push(`${s.id}: chỗ "${a[k]}" không có`);
    }
    if (cam.size === 'prop') {
      if (!['meter', ...places].includes(cam.on)) errors.push(`${s.id}: cận vật cần cam.on là meter hoặc một chỗ`);
    } else if (cam.on && !staged.includes(cam.on) && !places.includes(cam.on)) {
      errors.push(`${s.id}: máy quay nhìn "${cam.on}" nhưng không có trong shot`);
    }
    if (s.shrink && !ladder.includes(s.shrink.to)) errors.push(`${s.id}: shrink.to ${s.shrink.to} không nằm trên thang ${ladder.join('/')}`);
    if (s.shrink && !staged.includes(bible.series.counter.who)) errors.push(`${s.id}: lúc nhỏ đi phải thấy ${bible.series.counter.who} trong khung`);
    const d = s.end - s.start;
    if (d > cfg.shotHardMax) errors.push(`${s.id}: shot dài ${d.toFixed(1)} s (tối đa ${cfg.shotHardMax})`);
  });
  for (const k of ['face', 'mid', 'wide', 'prop']) if (!kinds.has(k)) errors.push(`thiếu cỡ cảnh "${k}" (cần đủ mặt / trung / toàn / cận vật)`);
  const avg = tl.duration / tl.shots.length;
  if (avg < cfg.shotAvg[0] || avg > cfg.shotAvg[1]) errors.push(`trung bình ${avg.toFixed(1)} s/hình, cần ${cfg.shotAvg[0]}-${cfg.shotAvg[1]}`);

  // the mechanic: first trigger early, 3 in the first minute of chapter 1, device + scale after each
  const triggers = tl.heights.events.filter((e) => !e.instant);
  if (!triggers.length) errors.push('chương không có lần nào cơ chế xảy ra (shot.shrink)');
  if (triggers.length && triggers[0].t > cfg.firstTrigger && !brief.counter?.open) errors.push(`lần đầu cơ chế xảy ra ở ${triggers[0].t.toFixed(1)} s, cần trước ${cfg.firstTrigger} s`);
  if ((brief.counter?.chapter || 1) === 1) {
    const early = triggers.filter((e) => e.t <= 60).length;
    if (early < cfg.firstMinuteTriggers) errors.push(`chương 1 cần ${cfg.firstMinuteTriggers} lần cơ chế trong 60 s đầu (có ${early})`);
  }
  const beep = (n) => lower(bible.series.counter.beep.replace('{n}', n)).replace(/[!.]/g, '');
  for (const e of triggers) {
    const i = tl.shots.findIndex((s) => s.id === e.shot);
    const next = tl.shots.slice(i, i + 1 + cfg.followShots);
    if (!next.some((s) => s.cam?.size === 'prop' && s.cam.on === 'meter')) errors.push(`${e.shot}: sau khi nhỏ còn ${e.to} cần cận đồng hồ trong ${cfg.followShots} shot`);
    const meterLine = tl.lines.find((l) => l.who === 'meter' && l.start >= e.t - 0.5 && lower(l.text).replace(/[!.]/g, '') === beep(e.to));
    if (!meterLine) errors.push(`${e.shot}: thiếu câu đồng hồ "${bible.series.counter.beep.replace('{n}', e.to)}"`);
    const scale = tl.shots.slice(i, i + 2 + cfg.followShots).some((s) => s.cam?.size === 'low');
    if (!scale) errors.push(`${e.shot}: sau khi nhỏ đi cần một góc thấp cho thấy đồ vật to lên`);
  }
  // the opening counter state must be visible at once when the chapter opens on it
  if (brief.counter?.open && !tl.shots.slice(0, 2).some((s) => s.cam?.size === 'prop' && s.cam.on === 'meter')) {
    errors.push('mở bằng số đo (counter.open) thì shot 1-2 phải có cận đồng hồ');
  }

  // hidden letter
  const L = brief.counter?.letter;
  if (!L) errors.push('mỗi chương giấu một chữ vàng (counter.letter)');
  else {
    if (!bible.series.letters.includes(L.char)) errors.push(`chữ "${L.char}" không thuộc "${bible.series.letters}"`);
    const on = tl.shots.filter((s) => s.letter).reduce((a, s) => a + s.end - s.start, 0);
    if (on < cfg.letterMin) errors.push(`chữ vàng chỉ hiện ${on.toFixed(1)} s, cần ≥ ${cfg.letterMin} s`);
  }
  return errors;
}

export function beatList(brief, tl, bible = loadBible()) {
  const name = (w) => (w === 'meter' ? 'Đồng hồ' : bible.cast[w]?.name || w);
  const out = [`# ${brief.title}`, '', `Cơ chế: ${bible.series.mechanic}`, `Thời lượng: ${tl.duration.toFixed(1)} s, ${tl.lines.length} câu, ${tl.shots.length} shot.`, ''];
  out.push('| # | Lúc | Ai | Câu | Hình | Số đo |', '|---|---|---|---|---|---|');
  let n = 0;
  for (const s of tl.shots) {
    n++;
    const line = tl.lines[s.line - 1];
    const first = tl.shots.find((x) => x.line === s.line) === s;
    const h = Math.round(heightAt(tl.heights, s.end - 0.01));
    out.push(`| ${n} | ${s.start.toFixed(1)} | ${first ? name(line.who) : ''} | ${first ? line.text : ''} | ${s.see || ''} | ${h} cm |`);
  }
  return out.join('\n') + '\n';
}

const r3 = (x) => Math.round(x * 1000) / 1000;

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2);
  const file = args.find((a) => !a.startsWith('--') && !['--write', '--beats'].includes(args[args.indexOf(a) - 1]));
  const opt = (k) => (args.includes(k) ? args[args.indexOf(k) + 1] : null);
  if (!file) { console.error('Usage: node tools/counter/episode.mjs brief.json [--write timeline.json] [--beats beats.md]'); process.exit(1); }
  const brief = JSON.parse(fs.readFileSync(file, 'utf8'));
  const bible = loadBible();
  const errors = checkEpisode(brief, { bible });
  const tl = planTimeline(brief, config(), bible);
  console.log(`[counter] ${brief.name}: ${tl.duration.toFixed(1)} s, ${tl.lines.length} câu, ${tl.shots.length} shot, ${tl.heights.events.length} lần đổi số đo, ${syllables(brief.lines.map((l) => l.text).join(' '))} âm tiết`);
  if (opt('--write')) { fs.mkdirSync(path.dirname(path.resolve(opt('--write'))), { recursive: true }); fs.writeFileSync(opt('--write'), JSON.stringify({ ...tl, brief }, null, 1)); }
  if (opt('--beats')) fs.writeFileSync(opt('--beats'), beatList(brief, tl, bible));
  if (errors.length) { for (const e of errors) console.log(`  ✗ ${e}`); process.exit(1); }
  console.log('  ✓ cơ chế sớm, đồng hồ + góc thấp sau mỗi lần, đủ 4 cỡ cảnh, chữ vàng, an toàn trẻ em');
}
