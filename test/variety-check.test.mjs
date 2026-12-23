import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { checkMechanism, checkSubjects, checkVariety, fingerprint, habitKind, loadSubjects, readLog, remember, similarity } from '../tools/variety-check.mjs';
import { cameraOf } from '../tools/retention-rules.mjs';

const inside = (set, state, extra = {}) => ({ text: `${set} ${state}`, scene: 'body3d', set, state, label: set.toUpperCase(), ...extra });
const brief = (name, daily, shots, extra = {}) => ({ name, genre: 'habit', habit: { daily, days: 100, shots, ...extra } });
const jog = brief('jog-a', '20-minute jog', [
  inside('lung', 0, { path: 'through' }), { text: 'DAY 7', scene: 'calendar' }, inside('heart', 0, { orbit: 30 }),
  inside('bone', 0, { path: 'crane' }), inside('lung', 1, { path: 'spiral' }), inside('bone', 1, { path: 'top' }), inside('heart', 1, { orbit: 30 }),
]);

test('every habit kind has its own organs and a colour, and the walk stays on heart, vessel, muscle', () => {
  const t = loadSubjects();
  assert.equal(habitKind(jog, t), 'jog');
  assert.equal(habitKind(brief('stairs-100-days', '5 floors of stairs', []), t), 'stairs');
  assert.equal(habitKind(brief('steps-100-days', '10,000 steps', []), t), 'walk');
  assert.equal(habitKind(brief('x', 'sleep by 11 pm', []), t), 'sleep');
  assert.deepEqual(t.habits.walk.sets, ['heart', 'vessel', 'muscle']);
  const accents = Object.values(t.habits).map((h) => h.accent);
  assert.equal(new Set(accents).size, accents.length, 'one colour per habit kind');
  for (const h of Object.values(t.habits)) assert.ok(h.sets.includes(h.lead));
});

test('a jogging brief that shows vessels and muscle like the walking video fails the subject rule', () => {
  const copy = brief('jog-b', '20-minute jog', [inside('heart', 0, { orbit: 30 }), inside('vessel', 0), inside('muscle', 1)]);
  const issues = checkSubjects(copy).join(' ');
  assert.match(issues, /not the vessel/);
  assert.match(issues, /not the muscle/);
  assert.match(issues, /move only 2 way/);
  assert.deepEqual(checkSubjects(jog), []);
});

test('the same inside, shot list or colour as a recent video fails; a different habit passes', () => {
  const again = structuredClone(jog);
  again.name = 'jog-again';
  const issues = checkVariety(again, { recent: [jog] }).join(' ');
  assert.match(issues, /Same inside as "jog-a"/);
  assert.match(issues, /100% the same/);
  assert.match(issues, /Same habit kind \(jog\) and colour \(teal\)/);
  const stairs = brief('stairs-a', 'stairs', [
    { text: 'DAY 1 / OR DAY 100?', scene: 'split' }, inside('knee', 0, { orbit: 30 }), { text: 'UP', scene: 'street' },
    inside('muscle', 0, { path: 'slide' }), inside('bone', 0, { path: 'crane' }), { text: 'FOOT', scene: 'feet' },
    inside('knee', 1, { path: 'spiral' }), inside('bone', 1), { text: 'BOTH', scene: 'split' }, inside('muscle', 1, { path: 'top' }),
  ], { sound: 'clock', format: 'versus', place: 'park', tracker: 'ring' });
  assert.deepEqual(checkVariety(stairs, { recent: [jog] }), []);
  assert.ok(similarity(fingerprint(stairs).seq, fingerprint(jog).seq) < 0.6);
});

test('a body3d camera path counts as its own move; a spiral counts as circling the organ', () => {
  assert.equal(cameraOf(inside('lung', 0, { path: 'spiral' })), 'orbit');
  assert.equal(cameraOf(inside('lung', 0, { path: 'crane' })), 'crane');
  assert.equal(cameraOf(inside('lung', 0, { orbit: 30 })), 'orbit');
});

test('make-habit remembers each rendered video and checks the next one against it', () => {
  const file = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'variety-')), 'log.jsonl');
  assert.ok(remember(jog, file));
  assert.ok(remember(jog, file));
  const log = readLog(file);
  assert.equal(log.length, 1);
  const again = { ...structuredClone(jog), name: 'jog-2' };
  assert.match(checkVariety(again, { log }).join(' '), /Same inside as "jog-a"/);
  assert.equal(remember(brief('short', 'jog', [], { days: 30 }), file), false);
  const sh = fs.readFileSync(new URL('../make-habit.sh', import.meta.url), 'utf8');
  assert.ok(sh.indexOf('variety-check.mjs "$BRIEF"') < sh.indexOf('blender'), 'checked before Blender');
  assert.match(sh, /variety-check\.mjs --log "\$BRIEF"/);
});

test('every inside shot says what the habit does there, in a short line that the facts file backs', () => {
  const b = brief('jog-how', '10-minute jog', [
    inside('lung', 0, { path: 'through', how: 'SHORT, FAST, SHALLOW BREATHS' }),
    inside('heart', 1, { how: 'FULLER SQUEEZE, SLOWER BEAT' }),
  ]);
  const facts = '- Lungs, "SHORT, FAST, SHALLOW BREATHS": Cleveland Clinic ...\n- Heart, "FULLER SQUEEZE, SLOWER BEAT": Cleveland Clinic ...';
  assert.deepEqual(checkMechanism(b, facts), []);
  assert.match(checkMechanism(b, null).join(' '), /facts\.md/);
  assert.match(checkMechanism(b, '- Lungs, "SHORT, FAST, SHALLOW BREATHS"').join(' '), /FULLER SQUEEZE.*not in the facts file/);
  const bare = brief('jog-bare', '10-minute jog', [inside('bone', 0, { path: 'crane' })]);
  assert.match(checkMechanism(bare, '').join(' '), /needs a "how" caption/);
  const long = brief('jog-long', '10-minute jog', [inside('bone', 0, { how: 'EVERY SINGLE STRIDE PUTS A LOAD ON THE BONE' })]);
  assert.match(checkMechanism(long, 'EVERY SINGLE STRIDE PUTS A LOAD ON THE BONE').join(' '), /longer than 6 words/);
  assert.deepEqual(checkMechanism(brief('two-d', '10-minute jog', [inside('bone', 0)], { look: '2d' }), ''), []);
});

test('the re-rendered jogging and stairs briefs pass the subject and mechanism rules', () => {
  for (const name of ['jogging-100-days', 'stairs-100-days']) {
    const file = path.join('examples/comic-history', `${name}.json`);
    const b = JSON.parse(fs.readFileSync(file, 'utf8'));
    const facts = fs.readFileSync(file.replace(/\.json$/, '.facts.md'), 'utf8');
    assert.deepEqual([...checkSubjects(b), ...checkMechanism(b, facts)], [], name);
  }
});
