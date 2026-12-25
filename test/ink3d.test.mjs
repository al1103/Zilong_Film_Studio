// Người vẽ mực 2D trên nền 3D (chủ repo 25/12: "Thêm kiểu này vào repo", "mỗi 1 cốt truyện vẫn vẽ đẹp được như thế chứ"): file cảnh sai
// thì chặn trước khi vẽ, đòn chạm người, từ nào trong danh sách cũng có hình, và model viết được cảnh mà không đụng tới hình.
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import test from 'node:test';
import { resolvePick } from '../tools/suggest-style.mjs';
import { STYLES, checkScene, scenePrompt, sceneSchema, writeScene } from '../tools/write-anime3d.mjs';

const env = { ...process.env, PYTHONUTF8: '1' };
const can = (code) => spawnSync('python3', ['-c', code]).status === 0;
const hasLibs = can('import numpy, numba, scipy, skimage, cv2, skia, moderngl');
const py = (code) => {
  const r = spawnSync('python3', ['-c', `import sys, json; sys.path.insert(0, 'tools/ink3d')\n${code}`], { encoding: 'utf8', env });
  assert.equal(r.status, 0, r.stderr);
  return JSON.parse(r.stdout.trim().split('\n').pop());
};
const INK = STYLES.ink3d;
const FILE = `examples/ink3d/${INK.example}`;
const scene = () => JSON.parse(fs.readFileSync(FILE, 'utf8'));
const edit = (change) => { const s = scene(); change(s); return s; };
const check = (s) => checkScene(s, { style: INK }).problems;

test('ink3d: mỗi nơi, màu trời, người và vũ khí trong bộ từ vựng đều có code vẽ', { skip: !hasLibs }, () => {
  const has = py(`import places, weapons, people, fight, director
print(json.dumps({'sets': sorted(places.PLACES), 'lights': sorted(places.SKIES), 'weapons': sorted(weapons.WEAPONS), 'hair': sorted(people.HAIR_AT),
  'colors': sorted(people.COLORS), 'cast': sorted(people.CAST), 'cameras': sorted(director.CAMERA), 'merged': fight.CATALOG}))`);
  for (const s of Object.keys(INK.catalog.sets)) assert.ok(has.sets.includes(s), s);
  assert.deepEqual(Object.keys(INK.catalog.lights).sort(), has.lights);
  assert.deepEqual(Object.keys(INK.catalog.cast).sort(), has.cast);
  assert.deepEqual(Object.keys(INK.catalog.cameras).sort(), has.cameras);
  for (const [name, { kind, look }] of Object.entries(INK.catalog.cast)) {
    if (kind !== 'human') continue;
    assert.ok(has.weapons.includes(look.weapon) && has.hair.includes(look.hair), name);
    for (const c of Object.keys(look.colors || {})) assert.ok(has.colors.includes(c), `${name}: ${c}`);
  }
  const { about: _, ...mine } = INK.catalog;
  const { about: __, ...theirs } = has.merged;
  assert.deepEqual(mine, theirs, 'write-anime3d.mjs và fight.py phải ghép bộ từ vựng như nhau');
});

test('ink3d: cảnh mẫu đạt; người và nơi của anime3d hay đòn đánh từ xa thì bị chặn', { skip: !hasLibs }, () => {
  assert.deepEqual(check(scene()), []);
  const bad = check(edit((s) => { s.set = 'temple-yard'; s.actors[1].cast = 'stone-giant'; })).join('\n');
  assert.match(bad, /set: "temple-yard".*lamp-court/);
  assert.match(bad, /chưa có hình "stone-giant" \(có: .*red-guard/);
  assert.match(check(edit((s) => { s.shots[3].acts.shift(); })).join('\n'), /đòn "strike" cần từ [\d.]+ đến [\d.]+ m: thêm việc "run"/);
});

test('ink3d: đòn trúng thì vũ khí chạm người', { skip: !hasLibs }, () => {
  const touch = py(`import fight, numpy as np
film, out = fight.load('${FILE}'), []
for e in film.events:
    if e['kind'] == 'blow' and e['result'] != 'miss':
        j = film.joints(e['on'], e['f'])
        spots = [j[k] for k in ('head', 'neck', 'chest', 'waist', 'pel', 'hal', 'har', 'ell', 'elr')]
        at = np.array(e['at'], float)
        out.append([f"{e['who']} {e['do']}", min(float(np.linalg.norm(at - p)) for p in spots)])
print(json.dumps(out))`);
  assert.equal(touch.length, 4);
  for (const [move, metres] of touch) assert.ok(metres < 0.6, `${move}: ${metres.toFixed(2)} m`);
});

test('ink3d: dáng người chỉ phụ thuộc file cảnh và số khung, vẽ theo thứ tự nào cũng như nhau', { skip: !hasLibs }, () => {
  const [same, inked] = py(`import fight, numpy as np
def one(order):
    film, got = fight.load('${FILE}'), {}
    for f in order:
        j = film.joints('linh', f)
        got[f] = np.concatenate([np.ravel(j[k]) for k in ('head', 'hal', 'har', 'anl', 'anr')])
    return got
a, b = one([30, 200]), one([200, 30])
print(json.dumps([all(np.allclose(a[f], b[f]) for f in a), float(np.ptp(a[30] - a[200]))]))`);
  assert.ok(same && inked > 0.1);
});

test('ink3d: phim mẫu viết tay vẫn nạp được: 60 giây, đòn kết quét ngang mặt nạ, có tiếng', { skip: !hasLibs }, () => {
  const [frames, gap, peak, music] = py(`import run, numpy as np
from bones import solve
film = run.load('examples/ink3d/giu-lua')
s = next(s for s in film.shots if s.name == 'đòn kết')
broom, mask = solve(s.pose('bac', 15), 'bac'), solve(s.pose('up', 15), 'up')['head']
gap = min(float(np.linalg.norm(broom['grip'] + broom['wd'] * k - mask)) for k in np.linspace(0.8, 1.32, 12))
mix, synth = run.by_path('s', 'examples/ink3d/giu-lua/sound.py').mix, run.by_path('m', 'tools/anime3d/sound.py')
a, b = synth.Mixer(60), synth.Mixer(60)
mix(a); mix(b, True)
print(json.dumps([film.frames, gap, float(np.abs(a.dry).max()), bool(np.abs(b.dry - a.dry).max() > .1)]))`);
  assert.equal(frames, 1440);
  assert.ok(gap < 0.45, `chổi cách mặt nạ ${gap.toFixed(2)} m`);
  assert.ok(peak > 0.3 && music);
});

// ---- phía model: không gọi mạng, không cần key
test('ink3d: đề bài và khuôn trả lời dùng danh sách của ink3d, không lộ số liệu vẽ', () => {
  const prompt = scenePrompt('hai người đấu kiếm', { style: INK });
  for (const word of [...Object.keys(INK.catalog.sets), ...Object.keys(INK.catalog.cast), 'dawn', 'leap-strike', 'canh-tre-luc-rang-dong']) assert.ok(prompt.includes(word), word);
  assert.ok(!prompt.includes('stone-giant') && !prompt.includes('"look"') && !prompt.includes('temple-yard'));
  assert.deepEqual(sceneSchema(INK.catalog).properties.actors.items.properties.cast.enum, Object.keys(INK.catalog.cast));
});

test('ink3d: file cảnh trượt thì lỗi quay lại model, sửa xong mới nhận', { skip: !hasLibs }, async () => {
  const reply = (s) => JSON.stringify({ missing: [], ...s, shots: s.shots.map((x) => ({ speed: 1, ...x })) });
  const asked = [];
  const replies = [reply(edit((s) => { s.shots[3].acts.shift(); })), reply(scene())];
  const client = { beta: { messages: { stream: (body) => ({ finalMessage: async () => {
    asked.push(body.messages[0].content);
    return { stop_reason: 'end_turn', content: [{ type: 'text', text: replies[asked.length - 1] }] };
  } }) } } };
  const r = await writeScene('chặn đường', { client, style: INK, name: scene().name, log: () => {} });
  assert.equal(r.attempts, 2);
  assert.match(asked[1], /thêm việc "run"/);
});

test('ink3d: chọn nhầm ở make-title thì chỉ sang đúng công cụ', () => {
  assert.throws(() => resolvePick('ink3d', 'x', { looks: [] }), /--style ink3d.*docs\/ink3d\.md/);
  assert.ok(fs.existsSync('docs/ink3d.md'));
});
