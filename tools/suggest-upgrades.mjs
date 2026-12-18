#!/usr/bin/env node
// suggest-upgrades.mjs — the upgrade suggester (repo owner 18/12: "sau sẽ là 1 con gợi ý nâng cấp
// và con chính sẽ quyết định thay tôi đẩy config này lên git ko đẩy video lên").
//
// It reads a brief, lists the upgrades from the catalog below that the brief does not use yet
// (each with what it gains and what it costs), and marks the ones the main agent takes without
// asking: those that need no new picture from the owner, keep the video inside its length
// limit and make no new claim. The main agent then applies its picks, saves them as repo
// config (code + docs) and pushes that to git. Videos never go to git.
//
//   node tools/suggest-upgrades.mjs BRIEF.json [--json] [--write BRIEF.review.md]
//
// --write replaces the "## Gợi ý nâng cấp" section of the review file with the list and the picks.
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';

const habitOf = (b) => b?.habit || {};
const daysOf = (b) => Number(habitOf(b).days || 0);
const shotsOf = (b) => habitOf(b).shots || [];
// A built-in upgrade is on for 100-day briefs unless the brief turns it off.
const builtIn = (key) => (b) => daysOf(b) >= 100 && habitOf(b).upgrades?.[key] !== false;

// cost: 'free' (no extra length, no new art), 'length' (adds time), 'art' (needs a new picture
// from the owner: prompt first, never auto), 'claim' (says something new: needs a source).
export const CATALOG = [
  { id: 'steps', name: 'Tiếng bước chân theo ngày', gain: 'nghe được thay đổi từ lê dép đến bước dứt khoát', cost: 'free', built: true, used: builtIn('steps') },
  { id: 'countdown', name: 'Đồng hồ 11:00 đếm ngược', gain: 'áp lực thời gian trong mỗi buổi đi', cost: 'free', built: true, used: builtIn('countdown') },
  { id: 'split-end', name: 'Chia đôi ngày 1 / ngày 100 ở đoạn kết', gain: 'so sánh rõ nhất ngay trước khung lặp', cost: 'free', built: true,
    used: (b) => shotsOf(b).slice(-5, -1).some((s) => s.scene === 'split') },
  { id: 'spark', name: 'Hạt sáng vàng từ bước chân vào ngực', gain: 'nối cảnh ngoài và trong thành một ý', cost: 'free', built: true, used: builtIn('spark') },
  { id: 'sky', name: 'Trời đổi theo tiến độ', gain: 'sáng sớm ngày 1 đến hoàng hôn vàng ngày 100, màu tự kể chuyện', cost: 'free', built: true, used: builtIn('sky') },
  // breath, beat-drop and ghost: picked by the main agent on 18/12 and built in since.
  { id: 'breath', name: 'Hơi thở theo ngày (ngày 1 thở dốc, ngày 100 đều)', gain: 'thêm một tín hiệu cơ thể nghe được', cost: 'free', built: true, used: builtIn('breath') },
  { id: 'beat-drop', name: 'Ngắt nhạc một phách trước khi ngày 100 hiện ra', gain: 'twist rơi đúng chỗ, người xem giật mình', cost: 'free', built: true, used: builtIn('drop') },
  { id: 'ghost', name: 'Bóng mờ ngày 1 đi cạnh nhân vật ngày 100', gain: 'so sánh trong cùng một khung', cost: 'free', built: true, used: builtIn('ghost') },
  { id: 'freeze', name: 'Dừng hình + khoanh đỏ ở lúc suýt bỏ', gain: 'nhấn điểm thấp nhất của truyện', cost: 'length', built: false, used: () => false },
  { id: 'speed-ramp', name: 'Chậm lại ở lúc suýt bỏ rồi bật nhanh', gain: 'nhịp có độ nén và độ bung', cost: 'length', built: false, used: () => false },
  { id: 'route-map', name: 'Bản đồ quãng đường dài dần theo ngày', gain: 'thấy được tổng quãng đã đi', cost: 'claim', built: false, used: () => false },
  { id: 'new-character', name: 'Nhân vật phụ (bạn đi cùng)', gain: 'thêm cảm xúc', cost: 'art', built: false, used: () => false },
];

// The main agent's rule for taking an upgrade without asking the owner.
export const autoPick = (u) => u.cost === 'free';

export function suggestUpgrades(brief, { max = 5 } = {}) {
  const open = CATALOG.filter((u) => !u.used(brief));
  const list = open.slice(0, max).map(({ id, name, gain, cost, built }) => ({ id, name, gain, cost, built, pick: autoPick({ cost }) }));
  return { used: CATALOG.filter((u) => u.used(brief)).map((u) => u.id), suggestions: list };
}

const COST = { free: 'không thêm độ dài, không cần ảnh mới', length: 'thêm thời lượng', claim: 'cần nguồn cho con số mới', art: 'cần ảnh mới của chủ repo (gửi prompt trước)' };

export function toMarkdown(res) {
  const lines = ['## Gợi ý nâng cấp', '', `Đã dùng: ${res.used.join(', ') || 'chưa có'}.`, ''];
  res.suggestions.forEach((u, i) => {
    lines.push(`${i + 1}. ${u.name}: ${u.gain}; đánh đổi: ${COST[u.cost]}${u.built ? '' : ' (cần viết code)'}. ${u.pick ? 'Chọn.' : 'Không tự chọn.'}`);
  });
  lines.push('', 'Con chính tự chọn những mục "Chọn", làm, lưu config vào git (không đẩy video).');
  return lines.join('\n') + '\n';
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const [file, ...rest] = process.argv.slice(2);
  if (!file) { console.error('usage: node tools/suggest-upgrades.mjs BRIEF.json [--json] [--write REVIEW.md]'); process.exit(2); }
  const res = suggestUpgrades(JSON.parse(fs.readFileSync(file, 'utf8')));
  const w = rest.indexOf('--write');
  if (w >= 0) {
    const out = rest[w + 1];
    const old = fs.existsSync(out) ? fs.readFileSync(out, 'utf8') : '';
    const head = old.split(/^## Gợi ý nâng cấp.*$/m)[0].trimEnd();
    fs.writeFileSync(out, (head ? head + '\n\n' : '') + toMarkdown(res));
  }
  console.log(rest.includes('--json') ? JSON.stringify(res, null, 2) : toMarkdown(res));
}
