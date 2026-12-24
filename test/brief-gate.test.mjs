import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { checkBriefRetention, checkCoherence, coherenceProblems, isLegacy, isVietnamese, loadRetentionRules, storyFlow, promptRules } from '../tools/retention-rules.mjs';
import { pictureProblems, pictureProfile, storyProblems, settingProblems } from '../tools/brief-gate.mjs';

const read = (p) => JSON.parse(fs.readFileSync(new URL(`../${p}`, import.meta.url), 'utf8'));
const spines = read('test/fixtures/spines.json');
// A brief already in the repo, told again as a new one: its own words, with the spine and links the rule asks for.
function told(id) {
  const { spine, links = [], asks = {} } = spines[id];
  const brief = { ...read(`examples/${id}.json`), name: 'new-video', spine };
  const link = ([how, why]) => ({ link: { how, why } });
  if (brief.beats) brief.beats = brief.beats.map((b, i) => (links[i - 1] ? { ...b, ...link(links[i - 1]) } : b));
  if (brief.lines) {
    const seen = new Set();
    brief.lines = brief.lines.map((l) => {
      const first = !seen.has(l.beat);
      seen.add(l.beat);
      return first ? { ...l, ...(links[l.beat] ? link(links[l.beat]) : {}), ...(asks[l.beat] ? { ask: asks[l.beat] } : {}) } : l;
    });
  }
  return brief;
}
const gate = (brief, ...args) => {
  const file = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'gate-')), 'b.json');
  fs.writeFileSync(file, JSON.stringify(brief));
  fs.writeFileSync(file.replace(/\.json$/, '.facts.md'), 'sources');   // the story gate is what these tests measure
  return spawnSync('node', ['tools/brief-gate.mjs', file, ...args], { encoding: 'utf8' });
};

const drafts = fs.readdirSync(new URL('../examples/story-drafts/', import.meta.url)).filter((f) => f.endsWith('.json')).map((f) => `examples/story-drafts/${f}`);

test('good stories pass: every rewritten draft, a town tale and a shot list', () => {
  assert.ok(drafts.length >= 4);
  for (const file of drafts) assert.deepEqual([...storyProblems(read(file)), ...checkBriefRetention(read(file))], [], file);
  for (const id of ['town/chai-nhua', 'roblox/last-jump']) assert.deepEqual(checkCoherence(told(id)), [], id);
});

test('coherent is not enough: the breaks that lose viewers are named', () => {
  const says = (id, ...patterns) => { const out = checkCoherence(told(id)).join('\n'); for (const p of patterns) assert.match(out, p, id); };
  // The published one: result told in the hook, then a sentence of geography over a map, nobody to follow.
  says('comic-history/zanzibar-38-minutes', /Hook kể trước kết quả/, /beat 2 chỉ giải thích/, /chưa có ai để theo dõi/, /chỉ đọc lại câu mở/, /Khung 0 là bản đồ/, /Không để lại câu hỏi nào: beat 1, beat 2/);
  says('comic-history/trenton-christmas-crossing', /chỉ đọc lại câu mở/);
  says('comic-history/dancing-plague-1518', /câu khuôn "nobody knows why"/, /rắc rối phải đến sớm/);
  says('comic-history/stairs-100-days', /câu khuôn "WORTH IT"/, /chưa nói đang làm việc gì/, /tờ lịch ở giây 4\.3/, /Thiếu phép thử lặp lại/);
});

test('each hold check fires on the edit that breaks it', () => {
  const zan = () => read('examples/story-drafts/zanzibar-bluff.json');
  const has = (edit, pattern) => { const b = zan(); edit(b); assert.match(checkCoherence(b).join('\n'), pattern); };
  has((b) => { b.beats[0].narration = "Khalid gets the bill for the shells of the shortest war in history. He thinks they're bluffing."; }, /Hook lộ đáp án/);
  has((b) => { b.beats[3].ask = b.beats[2].ask; }, /vẫn treo đúng câu hỏi/);
  has((b) => { b.beats.at(-1).ask = 'And then?'; }, /đoạn kết: trả lời/);
  has((b) => { b.shape = 'saga'; }, /shape "saga" không có/);
  has((b) => { b.beats[1].narration = `So ${b.beats[1].narration}`; b.beats[5].narration = `But ${b.beats[5].narration}`; }, /5\/6 nhịp mở bằng "So" hoặc "But"/);
  has((b) => { b.beats.slice(1).forEach((x, i) => { x.link.how = i ? 'so' : 'but'; }); }, /Chỉ có 1 lần "but"/);
  has((b) => { b.beats[4].narration += ` ${'The ships wait and the clock runs on. '.repeat(10)}`; }, /Lời dài \d+ từ, quá 65 giây/);
  const test100 = read('examples/story-drafts/stairs-one-sentence-100-days.json');
  test100.habit.shots.at(-2).test = false;
  assert.match(checkCoherence(test100).join('\n'), /đến quá sớm|phải là ngày 100/);
});

test('a mystery is told cold: words that announce the fear stop, in a mystery only (owner 24/12)', () => {
  const told = (shape, line) => {
    const b = read('examples/story-drafts/zanzibar-bluff.json');
    b.shape = shape;
    b.beats[2].narration += ` ${line}`;
    return checkCoherence(b).join('\n');
  };
  for (const line of ['It is a chilling sight.', 'What really happened that night?', 'Some say he ran.']) {
    assert.match(told('mystery', line), /truyện bí ẩn kể lạnh/, line);
    assert.doesNotMatch(told('bluff', line), /truyện bí ẩn kể lạnh/, line);
  }
  assert.doesNotMatch(told('mystery', 'The lamp is still warm.'), /truyện bí ẩn kể lạnh/);
  assert.match(promptRules(undefined, 'history').join('\n'), /shape is "mystery"/);
});

test('a new brief with no spine or links stops; the same brief from before the rule only warns', () => {
  const old = read('examples/comic-history/trenton-christmas-crossing.json');
  assert.ok(isLegacy(old));
  assert.deepEqual(coherenceProblems(old), []);
  const warned = spawnSync('node', ['tools/brief-gate.mjs', 'examples/comic-history/trenton-christmas-crossing.json'], { encoding: 'utf8' });
  assert.equal(warned.status, 0);
  assert.match(warned.stderr, /CẢNH BÁO/);
  const fresh = gate({ ...old, name: 'new-video' });
  assert.equal(fresh.status, 1);
  assert.match(fresh.stderr, /TRƯỢT[\s\S]*xương sống/);
  assert.equal(gate(read('examples/story-drafts/zanzibar-bluff.json')).status, 0);
});

test('every committed example is on the legacy list or passes, so approved queue entries keep rendering', () => {
  for (const line of fs.readFileSync(new URL('../render-queue/blocky.txt', import.meta.url), 'utf8').split('\n')) {
    const file = line.replace(/#.*/, '').trim();
    if (file) assert.deepEqual(coherenceProblems(read(file)), [], file);
  }
});

test('the breaks in a story are named', () => {
  const id = 'comic-history/trenton-christmas-crossing';
  const has = (edit, pattern) => {
    const b = told(id);
    edit(b);
    assert.match(checkCoherence(b).join('\n'), pattern);
  };
  has((b) => { delete b.beats[3].link; }, /beat 4 chưa nối/);
  has((b) => { b.beats[3].link = { how: 'so', why: 'because of the submarine torpedo' }; }, /beat 4 .*không nhắc tới điều gì/);
  has((b) => { b.beats[1].link.how = 'then'; b.beats[2].link.how = 'then'; }, /2 chỗ nối bằng "và rồi"/);
  has((b) => { b.beats[5].link.how = 'then'; }, /Cú lật \(beat 6\)/);
  has((b) => { b.beats.at(-1).narration = 'The weather in New Jersey is mild in spring.'; }, /chưa được trả/);
  has((b) => { b.spine.turn = 'a secret tunnel collapses'; }, /spine\.turn/);
  has((b) => { b.beats.at(-1).narration += ' Colonel Glover smiled at Marblehead.'; }, /mà trước đó chưa giới thiệu/);
  has((b) => { b.beats[4].narration = b.beats[1].narration; }, /beat 5 kể lại ý của beat 2/);
  has((b) => { delete b.spine.answer; }, /answer \(câu trả lời ở cuối\)/);
});

test('storyFlow leaves names explained on the spot and paid-back clues alone', () => {
  assert.deepEqual(storyFlow(read('examples/comic-history/zanzibar-38-minutes.json')), []);
  assert.deepEqual(storyFlow(read('examples/town/chai-nhua.json')), []);
  assert.ok(isVietnamese('Ở thị trấn này, không ai được ngồi.'));
  assert.ok(!isVietnamese('The café in Zanzibar opens.'));
});

test('a habit brief is held to its arc before Blender, not only on the finished mp4', () => {
  const b = told('comic-history/stairs-100-days');
  b.habit = { ...b.habit, shots: b.habit.shots.map((s) => ({ ...s, tone: 'neutral' })) };
  assert.match(storyProblems(b).join('\n'), /Struggle/);
});

test('picture limits: a bare or burnt set stops, a detailed one passes, a new kind only warns', () => {
  const rows = (empty, burnt, n = 8) => Array.from({ length: n }, (_, i) => ({ file: `shot-${i}.png`, empty, burnt }));
  assert.match(pictureProblems(rows(42, 3), 'habit').join('\n'), /Cảnh còn trống: trung bình 42%/);
  assert.deepEqual(pictureProblems(rows(17, 2), 'habit'), []);
  assert.match(pictureProblems(rows(24, 20), 'roblox').join('\n'), /Cháy sáng/);
  assert.deepEqual(pictureProblems([...rows(10, 0), ...rows(70, 0, 1)], 'habit'), [], 'one plain card is a choice');
  assert.equal(pictureProfile(read('examples/town/chai-nhua.json')), 'town');
  assert.equal(pictureProfile(read('examples/roblox/last-jump.json')), 'roblox');
  assert.equal(pictureProfile(read('examples/comic-history/stairs-100-days.json')), 'habit');
  assert.equal(pictureProfile(read('examples/comic-history/trenton-christmas-crossing.json')), 'comic');
  const { picture } = loadRetentionRules();
  for (const kind of ['habit', 'roblox', 'town', 'counter']) assert.ok(picture[kind].emptyMean && !picture[kind].warnOnly, kind);
});

test('the gate measures real frames: a flat set fails, a textured one passes', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'gate-frames-'));
  const make = spawnSync('python3', ['-c', `
import sys, numpy as np
from PIL import Image
rng = np.random.default_rng(1)
for kind in ('flat', 'rich'):
    import os; os.makedirs(f'{sys.argv[1]}/{kind}')
    for i in range(3):
        y = np.linspace(40, 120, 960)[:, None, None]
        a = np.broadcast_to(y + np.array([0, 10, 30]), (960, 540, 3)).copy()      # a bare gradient sky
        if kind == 'rich':
            a += np.kron(rng.uniform(-14, 14, (160, 90, 1)), np.ones((6, 6, 1)))
        Image.fromarray(a.clip(0, 255).astype('uint8')).save(f'{sys.argv[1]}/{kind}/shot-{i}.png')`, dir], { encoding: 'utf8' });
  assert.equal(make.status, 0, make.stderr);
  const brief = told('comic-history/stairs-100-days');
  const flat = gate(brief, '--frames', path.join(dir, 'flat'));
  assert.equal(flat.status, 1);
  assert.match(flat.stderr, /chi tiết hình: TRƯỢT \(habit, 3 khung: trống 100%/);
  const rich = gate(brief, '--frames', path.join(dir, 'rich'));
  assert.equal(rich.status, 0, rich.stderr);
});

test('every make script gates the story before its first slow step, and the picture before the full render', () => {
  const at = (sh, text) => { const i = sh.indexOf(text); assert.ok(i >= 0, text); return i; };
  const sh = (n) => fs.readFileSync(new URL(`../make-${n}.sh`, import.meta.url), 'utf8');
  const gates = { comic: 'tools/narrate-brief.mjs "$BRIEF"', habit: '\n  blender ', blocky: '\n  blender ', blink: '\nblender ', roblox: '\n  blender ', brief: 'node tools/narrate-brief.mjs' };
  for (const [name, slow] of Object.entries(gates)) {
    const text = sh(name);
    assert.ok(text.search(/node tools\/brief-gate\.mjs "\$(BRIEF|SPEC|SCRIPT)"\n/) < at(text, slow), name);
  }
  const full = { comic: '\npython3 tools/comic-history/render.py', habit: '\npython3 tools/comic-history/habit.py "$BRIEF"', blocky: '--frames "$a-$b"', blink: '--frames "$a-$b"', roblox: '--out "$WORK/frames"' };
  for (const [name, render] of Object.entries(full)) assert.ok(at(sh(name), '--frames "$WORK/') < at(sh(name), render), name);
});

test('history sets need a sourced time and place on a new brief', () => {
  const panel = { id: 'town', kind: 'scene', props: [{ kind: 'house' }] };
  const brief = (setting) => ({ genre: 'history', comic: { setting, panels: [panel, { id: 'sky', kind: 'scene', props: [{ kind: 'sun' }] }] } });
  assert.equal(settingProblems(brief()).length, 1);
  assert.equal(settingProblems(brief({ style: 'plain' })).length, 1);
  assert.match(settingProblems(brief({ style: 'atlantis' }))[0], /không có bối cảnh/);
  assert.deepEqual(settingProblems(brief({ style: 'rome' })), []);
  assert.deepEqual(settingProblems(brief({ sources: [{ url: 'https://example.org/houses', says: 'low stone houses' }] })), []);
  assert.deepEqual(settingProblems({ ...brief(), genre: 'story' }), []);
});

test('a new drawn film must move in every beat, show faces large and keep text readable (owner 23/12)', async () => {
  const { craftProblems } = await import('../tools/brief-gate.mjs');
  const still = { do: 'puppet', where: [0.5, 0.9], at: 0 };
  const brief = { name: 'new-film', comic: { panels: [] }, beats: [{ role: 'hook', events: [still, { do: 'stamp', text: 'x', size: 40, at: 1 }] }, { role: 'twist', events: [still] }] };
  const issues = craftProblems(brief).join('\n');
  assert.match(issues, /Nhịp 1: không có gì chuyển động/);
  assert.match(issues, /cú lật/);
  assert.match(issues, /Mặt nhân vật nhỏ/);
  assert.match(issues, /tối thiểu 72/);
  const good = { do: 'puppet', where: [0.5, 0.9], at: 0, size: 640, move: [{ at: 1, to: [0.2, 0.9] }] };
  assert.deepEqual(craftProblems({ name: 'new-film', comic: { panels: [] }, beats: [{ role: 'hook', events: [good, good] }, { role: 'twist', events: [good] }] }), []);
  assert.deepEqual(craftProblems({ ...brief, name: 'alesia-two-walls' }), []);
});
