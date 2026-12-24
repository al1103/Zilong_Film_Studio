import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { checkFormat, formatRules, loadFormats, pickNext, secondsOf } from '../tools/habit-format.mjs';
import { checkSoundFormat, checkVariety, fingerprint } from '../tools/variety-check.mjs';
import { checkLook, checkHabit, checkArc } from '../tools/retention-rules.mjs';

// Repo owner 18/12: "mỗi 1 video âm thanh khác nhau và format làm khác nhau của 100day".
const read = (f) => JSON.parse(fs.readFileSync(new URL(`../examples/comic-history/${f}`, import.meta.url), 'utf8'));

test('six sound profiles and five formats, each different, with tempos that keep shots under 1.8 s', () => {
  const t = loadFormats();
  assert.ok(Object.keys(t.sounds).length >= 6);
  assert.ok(Object.keys(t.formats).length >= 5);
  const grooves = Object.values(t.sounds).map((s) => `${s.drums}/${s.dayHit}/${s.end}`);
  assert.equal(new Set(grooves).size, grooves.length, 'no two profiles share groove, day hit and ending');
  for (const s of Object.values(t.sounds)) assert.ok(s.bpm >= 115 && s.bpm <= 160, `${s.label}: ${s.bpm} BPM`);
  const shapes = Object.values(t.formats).map((f) => `${f.opening}/${f.ending}`);
  assert.equal(new Set(shapes).size, shapes.length, 'no two formats open and end the same way');
  const looks = Object.values(t.formats).map((f) => `${f.layout.hud}/${f.layout.words}/${f.layout.cut}`);
  assert.equal(new Set(looks).size, looks.length, 'no two formats share a layout');
});

test('the 18/12 briefs are the old rewind format and pass it; versus rules do not fit them', () => {
  const jog = read('jogging-100-days.json');
  assert.deepEqual(checkFormat(jog), []);
  const v = structuredClone(jog);
  v.habit.format = 'versus';
  const issues = checkFormat(v).join(' ');
  assert.match(issues, /no rewind/);
  assert.match(issues, /shot 1 is a "split"/);
  assert.match(issues, /back and forth/);
});

test('a slower sound stretches the video: 27 shots at 124 BPM run past 25 s', () => {
  const jog = read('jogging-100-days.json');
  const slow = structuredClone(jog);
  slow.habit.sound = 'synthwave';
  delete slow.habit.bpm;
  assert.ok(secondsOf(slow) > 25);
  assert.match(checkFormat(slow).join(' '), /124 BPM .* keep 15-25 s/);
});

test('the same sound or format as the last videos fails; the picker hands out an unused pair', () => {
  const log = [
    { name: 'a', sound: 'drive', format: 'rewind' },
    { name: 'b', sound: 'halftime', format: 'versus' },
    { name: 'c' },                                   // logged before 18/12: the old defaults
  ];
  const mine = (sound, format) => ({ name: 'new', sound, format });
  assert.match(checkSoundFormat(mine('drive', 'checkpoints'), log).join(' '), /Same sound "drive" as "c"/);
  assert.match(checkSoundFormat(mine('strings', 'rewind'), log).join(' '), /Same format "rewind" as "c"/);
  assert.deepEqual(checkSoundFormat(mine('strings', 'checkpoints'), log), []);
  const next = pickNext(log);
  assert.ok(!['drive', 'halftime'].includes(next.sound));
  assert.ok(!['rewind', 'versus'].includes(next.format));
  assert.deepEqual(checkSoundFormat({ name: 'n', ...next }, log), []);
});

test('the QA rules follow the format: no loop question for a verdict, day 1 and day 100 may take turns in versus', () => {
  const jog = read('jogging-100-days.json');
  assert.equal(formatRules(jog).loop, undefined);
  const myth = structuredClone(jog);
  myth.habit.format = 'myth';
  const last = myth.habit.shots[myth.habit.shots.length - 1];
  last.text = 'MYTH: / BUSTED.';
  last.scene = 'street';
  delete last.set;
  last.tone = 'reward';
  const look = checkLook(myth, { look: { required: true, organWords: ['lung', 'heart', 'bone'] } }).join(' ');
  assert.doesNotMatch(look, /Loop:/);
  const vs = structuredClone(jog);
  vs.habit.format = 'versus';
  vs.habit.shots[4].day = 100;
  vs.habit.shots[5].day = 2;
  assert.doesNotMatch(checkHabit(vs, { insideScenes: ['body3d'] }).join(' '), /go backwards/);
  const rw = structuredClone(vs);
  rw.habit.format = 'rewind';
  assert.match(checkHabit(rw, { insideScenes: ['body3d'] }).join(' '), /go backwards/);
  const io = structuredClone(jog);
  io.habit.format = 'inside-out';
  assert.equal(formatRules(io).insideRun, 5);
  assert.ok(Array.isArray(checkArc(io)));
});

test('variety fingerprints carry the sound and format, and habit.py uses the profile tempo', () => {
  const jog = read('jogging-100-days.json');
  const fp = fingerprint(jog);
  assert.equal(fp.sound, 'drive');
  assert.equal(fp.format, 'rewind');
  const b = { ...structuredClone(jog), habit: { ...structuredClone(jog.habit), sound: 'clock' } };
  delete b.habit.bpm;
  const tmp = `${fs.mkdtempSync(path.join(os.tmpdir(), 'hf-'))}/b.json`;
  fs.writeFileSync(tmp, JSON.stringify(b));
  const bpm = execFileSync('python3', ['tools/comic-history/habitstyle.py', tmp], { cwd: new URL('..', import.meta.url) }).toString().trim();
  assert.equal(Number(bpm), 128);
  assert.ok(Array.isArray(checkVariety(b, { log: [] })));
});
