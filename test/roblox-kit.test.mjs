import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { buildKit, checkSpec, rbxmx, shotDataLua } from '../tools/roblox/studio-kit.mjs';

const read = (rel) => fs.readFileSync(new URL(`../${rel}`, import.meta.url), 'utf8');
const spec = JSON.parse(read('examples/roblox/last-jump.json'));

test('the last-jump spec is a clean 6 s, five-shot Short with a hook at 0 s', () => {
  assert.deepEqual(checkSpec(spec), []);
  assert.equal(spec.shots[0].start, 0);
  assert.equal(spec.shots.at(-1).end, 6);
  assert.ok(spec.hook.split(' ').length <= 4);
});

test('checkSpec catches gaps, unknown cameras and long captions', () => {
  const bad = structuredClone(spec);
  bad.shots[1].start = 1.0;
  bad.shots[2].camera = 'drone';
  bad.shots[3].caption = 'this caption is far too long';
  const errors = checkSpec(bad).join(' | ');
  assert.match(errors, /starts at 1/);
  assert.match(errors, /drone/);
  assert.match(errors, /1-4 words/);
});

test('ShotData carries every shot, the set layout and the face slots', () => {
  const lua = shotDataLua(spec, { faces: { happy: '123' } });
  for (const s of spec.shots) assert.ok(lua.includes(`caption = ${JSON.stringify(s.caption)}`));
  assert.match(lua, /finish = 6,/);
  assert.match(lua, /tiles = \{ -13\.5, -9\.5, -5\.5, -1\.5 \}/);
  assert.match(lua, /happy = "rbxassetid:\/\/123"/);
  assert.match(lua, /determined = ""/);
});

test('the Studio scripts and the Blender preview use the same cameras and timing', () => {
  const py = read('tools/roblox/obby_short.py');
  const client = read('roblox/studio-kit/CutscenePlayer.client.lua');
  for (const kind of ['hook', 'track', 'low', 'edge']) {
    assert.ok(py.includes(`kind == '${kind}'`), `python camera ${kind}`);
    assert.ok(client.includes(`kind == "${kind}"`), `luau camera ${kind}`);
  }
  for (const k of ['3.95', '900', '2.52', '2.399']) {
    assert.ok(py.includes(k) && client.includes(k), `shared constant ${k}`);
  }
});

test('the .rbxmx model holds the three scripts and stays valid XML-ish', () => {
  const xml = rbxmx(spec, { shotData: 'return {}', server: 'print("a]]>b")', client: '-- c' });
  assert.equal((xml.match(/<Item /g) || []).length, 4);
  assert.ok(xml.includes('class="LocalScript"') && xml.includes('class="Script"') && xml.includes('class="ModuleScript"'));
  assert.ok(!/print\("a\]\]>b"\)/.test(xml), 'a CDATA terminator inside a script is split');
  assert.equal((xml.match(/<Item/g) || []).length, (xml.match(/<\/Item>/g) || []).length);
});

test('buildKit writes the model, the loose scripts and the Vietnamese guide', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'roblox-kit-'));
  buildKit(spec, dir);
  for (const f of ['last-jump-kit.rbxmx', 'ShotData.lua', 'ObbySet.server.lua', 'CutscenePlayer.client.lua', 'HUONG-DAN.md']) {
    assert.ok(fs.existsSync(path.join(dir, f)), f);
  }
  assert.match(fs.readFileSync(path.join(dir, 'HUONG-DAN.md'), 'utf8'), /Cách dùng/);
  fs.rmSync(dir, { recursive: true });
});

test('the kit never asks for a Roblox cookie or key', () => {
  for (const f of ['roblox/studio-kit/ObbySet.server.lua', 'roblox/studio-kit/CutscenePlayer.client.lua', 'tools/roblox/studio-kit.mjs']) {
    const src = read(f);
    assert.ok(!/HttpService|GetAsync|PostAsync/.test(src), `${f} makes no web calls`);
  }
});

test('the lava crust picture stays in the preview: the Studio kit only copies faces', () => {
  const faces = fs.mkdtempSync(path.join(os.tmpdir(), 'faces-'));
  const out = fs.mkdtempSync(path.join(os.tmpdir(), 'kit-'));
  for (const f of ['happy.png', 'crust.png']) fs.writeFileSync(path.join(faces, f), 'x');
  buildKit(spec, out, { facesDir: faces });
  assert.deepEqual(fs.readdirSync(path.join(out, 'faces')), ['happy.png']);
});
