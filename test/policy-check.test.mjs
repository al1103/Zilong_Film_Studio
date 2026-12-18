import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { checkPolicy, parseKit, claimNumbers } from '../tools/policy-check.mjs';

const UPLOAD = `## YouTube upload
- AI use / altered or synthetic content: No (animated and clearly not real)
- Music and sound: original, made in code (tools/comic-history/habit.py) (D minor · Am Dm F E · shuffle hats · saw stab); no licence or credit needed
- Made for kids: No
`;

function kit({ title = '100 Days of Jogging 10 Minutes', description, thumbs = ['ALMOST QUIT', 'NEW ENGINE?'], upload = UPLOAD, tags = '100 days, running, heart' } = {}) {
  const desc = description ?? 'A study of 55,137 adults linked running to a 45% lower risk. This video is not medical advice.';
  return parseKit(`# ${title}\n\n## Title\n${title}\n\n## Description\n${desc}\n\n## Tags\n${tags}\n\n` +
    `## Thumbnails\n${thumbs.map((t, i) => `${i + 1}. "${t}" on the frame at 1s: x-thumb-${i + 1}.png`).join('\n')}\n\n` +
    `## Captions\nx.srt\n\n${upload}`);
}
const FACTS = '- 45% lower risk: Lee et al. 2014, 55,137 adults.\n';
const SRT = '1\n00:00:00,000 --> 00:00:01,000\nNEW ENGINE?\n\n2\n00:00:01,000 --> 00:00:02,000\nALMOST QUIT ON DAY 40\n';
const level = (r, area) => r.checks.find((c) => c.area === area)?.level;

test('a clean health kit passes every check', () => {
  const r = checkPolicy({ kit: kit(), srt: SRT, facts: FACTS });
  assert.equal(r.verdict, 'PASS', JSON.stringify(r.checks));
});

test('the upload section must answer the AI question and name the music', () => {
  const r = checkPolicy({ kit: kit({ upload: '' }), srt: SRT, facts: FACTS });
  assert.equal(level(r, 'disclosure'), 'fail');
  assert.equal(level(r, 'music'), 'fail');
  const cc = kit({ upload: UPLOAD.replace(/- Music.*\n/, '- Music and sound: "Track" by Someone, Creative Commons CC BY\n') });
  assert.equal(level(checkPolicy({ kit: cc, srt: SRT, facts: FACTS }), 'music'), 'fail');
});

test('health promises, expert personas and unsourced numbers fail', () => {
  assert.equal(level(checkPolicy({ kit: kit({ title: 'Walking Cures Diabetes in 100 Days' }), srt: SRT, facts: FACTS }), 'health'), 'fail');
  assert.equal(level(checkPolicy({ kit: kit({ description: "I'm a doctor. This video is not medical advice." }), srt: SRT, facts: FACTS }), 'health'), 'fail');
  assert.equal(level(checkPolicy({ kit: kit({ description: 'Runners had a 60% lower risk. Not medical advice.' }), srt: SRT, facts: FACTS }), 'health'), 'fail');
  assert.equal(level(checkPolicy({ kit: kit({ description: 'Linked to a 45% lower risk.' }), srt: SRT, facts: FACTS }), 'health'), 'fail');
  assert.equal(level(checkPolicy({ kit: kit(), srt: SRT, facts: '' }), 'health'), 'fail');
});

test('claim numbers skip years and keep percentages and large counts', () => {
  assert.deepEqual(claimNumbers('In 2014, 55,137 adults had 45% lower risk over 100 days'), ['45%', '55137']);
});

test('clickbait and graphic thumbnail words fail, a thumbnail off the film warns', () => {
  assert.equal(level(checkPolicy({ kit: kit({ title: "You Won't Believe Day 100" }), srt: SRT, facts: FACTS }), 'clickbait'), 'fail');
  const battle = kit({ title: 'How 300 Spartans Held the Pass', thumbs: ['BLOODBATH', 'THE PASS'], description: 'The battle of Thermopylae, 480 BC.', tags: 'history, battle' });
  assert.equal(level(checkPolicy({ kit: battle, srt: SRT }), 'clickbait'), 'fail');
  assert.equal(level(checkPolicy({ kit: kit({ thumbs: ['SECRET PILL'] }), srt: SRT, facts: FACTS }), 'clickbait'), 'warn');
});

test('history films need a time on screen; variety catches repeats', () => {
  const k = kit({ title: 'Why Ships Crossed a Hill at Constantinople', thumbs: ['OVER THE HILL'], description: 'The siege of 1453.', tags: 'history, map, shorts' });
  assert.equal(level(checkPolicy({ kit: k, srt: SRT }), 'context'), 'warn');
  const srt1453 = SRT.replace('NEW ENGINE?', 'CONSTANTINOPLE, 1453');
  assert.equal(level(checkPolicy({ kit: k, srt: srt1453 }), 'context'), 'pass');
  const recent = [{ title: 'Another Video', hook: 'constantinople, 1453', lane: 'history' }];
  assert.equal(level(checkPolicy({ kit: k, srt: srt1453, recent }), 'variety'), 'fail');
  const music = { music: { variant: 'march' } };
  const same = [1, 2, 3].map((n) => ({ title: `Old ${n}`, hook: `hook ${n}`, music: 'march', lane: 'history' }));
  assert.equal(level(checkPolicy({ kit: k, kitJson: music, srt: srt1453, recent: same }), 'variety'), 'warn');
});

test('kit.py writes the YouTube upload section and habit music differs per brief', () => {
  const py = `
import sys; sys.path.insert(0, 'tools/comic-history')
import kit, habit
print(kit.upload_section({'name': 'x', 'comic': {'music': 'mystery'}}, {}, 'Battle of Hastings'))
print(kit.upload_section({'name': 'x', 'publish': {'realistic': True}}, {}, '100 days of walking'))
a = habit.music_label(habit.music_variant({'name': 'jogging-100-days', 'habit': {}}))
b = habit.music_label(habit.music_variant({'name': 'stairs-100-days', 'habit': {}}))
c = habit.music_label(habit.music_variant({'name': 'stairs-100-days', 'habit': {'music': 'classic'}}))
print(a == habit.music_label(habit.music_variant({'name': 'jogging-100-days', 'habit': {}})), a != b, c)
`;
  const out = execFileSync('python3', ['-c', py], { encoding: 'utf8' });
  assert.match(out, /AI use \/ altered or synthetic content: No/);
  assert.match(out, /audio\.py\) \(mystery\); no licence or credit needed/);
  assert.match(out, /altered or synthetic content: Yes/);
  assert.match(out, /Health: keep "not medical advice"/);
  assert.match(out, /True True A minor · Am F C G · offbeat hats · saw stab/);
  const parsed = parseKit(`## Title\nT\n\n${out.split('\n\n')[0]}\n`);
  assert.equal(parsed.ai, 'No');
  assert.match(parsed.music, /original/);
});

test('a copy of the same video in the daily folder is not counted as a repeat of itself', async () => {
  const fs = await import('node:fs');
  const os = await import('node:os');
  const path = await import('node:path');
  const { loadRecent } = await import('../tools/policy-check.mjs');
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'policy-'));
  fs.mkdirSync(path.join(dir, 'out'));
  fs.mkdirSync(path.join(dir, 'daily', 'stairs'), { recursive: true });
  const kit = '# 100 Days of Taking the Stairs\n';
  fs.writeFileSync(path.join(dir, 'out', 'stairs.kit.md'), kit);
  fs.writeFileSync(path.join(dir, 'daily', 'stairs', 'stairs.kit.md'), kit);
  fs.writeFileSync(path.join(dir, 'daily', 'stairs', 'other.kit.md'), '# 100 Days of Jogging\n');
  const recent = loadRecent([path.join(dir, 'daily')], path.join(dir, 'out', 'stairs'));
  assert.equal(recent.length, 1);
});
