// Cảnh hành động anime 3D viền đen (chủ repo 25/12: "Thêm style này vào repo", "deepseek làm được chứ"): file cảnh sai thì bị chặn
// trước khi vẽ với lỗi sửa được, đòn chạm người, không ai bị cắt khung, và model chỉ viết được những gì bộ từ vựng có.
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import { resolvePick } from '../tools/suggest-style.mjs';
import { CATALOG, lookAndFix, reviewScene, scenePrompt, sceneSchema, toScene, writeScene } from '../tools/write-anime3d.mjs';

const env = { ...process.env, PYTHONUTF8: '1' };
const hasPython = spawnSync('python3', ['-c', 'pass']).status === 0;
const hasLibs = spawnSync('python3', ['-c', 'import numpy, numba, scipy, skimage, cv2']).status === 0;
const py = (code) => {
  const r = spawnSync('python3', ['-c', `import sys, json; sys.path.insert(0, 'tools/anime3d')\n${code}`], { encoding: 'utf8', env });
  assert.equal(r.status, 0, r.stderr);
  return JSON.parse(r.stdout.trim().split('\n').pop());
};
const scene = (name) => JSON.parse(fs.readFileSync(`examples/anime3d/${name}.json`, 'utf8'));
const DUEL = 'dau-kiem-rung-tre';
const GIANT = 'nguoi-da-tinh-day';
const problems = (...scenes) => py(`import check\nprint(json.dumps([check.full(s)[0] for s in json.loads(${JSON.stringify(JSON.stringify(scenes))})]))`);
const edit = (name, change) => { const s = scene(name); change(s); return s; };

test('anime3d: sai khuôn hay ngoài bộ từ vựng thì báo từng chỗ, không cần thư viện vẽ', { skip: !hasPython }, () => {
  const [bad, odd] = problems(
    edit(DUEL, (s) => {
      s.set = 'mars';
      s.shots[0].camera.type = 'drone';
      s.shots[2].acts[1].do = 'shoot';
      s.shots[4].acts[0].result = 'shatter';
      s.shots[5].acts[0].who = 'kiem';
    }),
    edit(DUEL, (s) => { s.light = ['night']; s.actors[0].cast = {}; s.shots = 'none'; }),   // model trả về sai kiểu
  );
  assert.equal(bad.length, 5, bad.join('\n'));
  assert.match(bad.join('\n'), /set: "mars".*temple-yard/);
  assert.match(bad.join('\n'), /cảnh 3, việc 2: kiem không biết "shoot" \(có: .*strike/);
  assert.match(bad.join('\n'), /"tip-hat" chỉ dành cho wanderer/);
  assert.equal(odd.length, 3, odd.join('\n'));
});

test('anime3d: mỗi từ trong bộ từ vựng đều có code vẽ', { skip: !hasLibs }, () => {
  const has = py(`import director, moves, stage, shade
print(json.dumps({'human': sorted([*moves.HUMAN, 'walk', 'run', 'leap', 'dodge', 'leap-strike']), 'giant': sorted([*moves.GIANT, 'walk']),
  'sets': sorted(stage.SETS), 'lights': sorted(set(shade.SKIES) & set(director.LIGHTS)), 'cameras': sorted(director.CAMERA),
  'sides': sorted(director.SIDE), 'skins': sorted(director.SKINS)}))`);
  for (const kind of ['human', 'giant']) for (const move of Object.keys(CATALOG.moves[kind])) assert.ok(has[kind].includes(move), `${kind} ${move}`);
  for (const [k, words] of [['sets', CATALOG.sets], ['lights', CATALOG.lights], ['cameras', CATALOG.cameras]]) assert.deepEqual(Object.keys(words).sort(), has[k]);
  assert.deepEqual([...CATALOG.cameraSides].sort(), has.sides);
  assert.deepEqual(Object.keys(CATALOG.cast).filter((c) => CATALOG.cast[c].kind === 'human').sort(), has.skins);
});

test('anime3d: lỗi dàn cảnh kèm con số để sửa; cảnh mẫu đạt', { skip: !hasLibs }, () => {
  const [duel, giant, far, busy, still, late, gone] = problems(
    scene(DUEL),
    scene(GIANT),
    edit(DUEL, (s) => { s.shots[2].acts.shift(); }),                          // chém khi còn ở xa
    edit(DUEL, (s) => { s.shots[2].acts[1].at = 0.1; }),                      // chém khi đang chạy
    edit(DUEL, (s) => { s.shots[3].acts.pop(); }),                            // ghi hụt mà không ai né
    edit(DUEL, (s) => { s.shots.pop(); s.shots[4].acts[0].at = 1.6; }),       // hết phim trước khi đòn chạm
    edit(DUEL, (s) => { s.shots[5].acts.unshift({ who: 'kiem', do: 'guard', at: 0.1 }); }),   // ngã rồi còn đứng thủ
  );
  assert.deepEqual([duel, giant], [[], []]);
  assert.match(far.join('\n'), /cách linh 3\.4 m, đòn "strike" cần từ [\d.]+ đến [\d.]+ m: thêm việc "run"/);
  assert.match(busy.join('\n'), /kiem còn đang "run" tới giây 0\.\d+ của cảnh 3/);
  assert.match(still.join('\n'), /đòn ghi "miss" nhưng linh vẫn đứng đó/);
  assert.match(late.join('\n'), /phim hết trước khi đòn chạm/);
  assert.match(gone.join('\n'), /kiem đã ngã trước đó/);
});

test('anime3d: đòn trúng thì vũ khí chạm người, và người được quay không lọt ra ngoài khung', { skip: !hasLibs }, () => {
  const [touch, out] = py(`import director, numpy as np
touch, out = [], []
for name in ('${DUEL}', '${GIANT}'):
    film = director.Film(json.load(open(f'examples/anime3d/{name}.json', encoding='utf-8')))
    for e in film.events:
        if e['kind'] == 'blow' and e['result'] != 'miss':
            d = film.pose(e['on'], e['f'])
            spots = [d[k] for k in ('P', 'c', 'h', 'KL', 'KR', 'gem', 'WR', 'neck') if k in d]
            touch.append([f"{e['who']} {e['do']}", 0.8 if e['on'] == 'da' else 0.6, min(float(np.linalg.norm(e['at'] - p)) for p in spots)])
    for v in film.cams:
        for f in range(v['f0'], v['f1'] + 1, 3):
            for w in v['who']:
                if v['kind'] != 'over':
                    part = v['kind'] if v['kind'] in ('close', 'medium') else 'all'
                    q = film.camera(f).proj(np.array(film.outline(w, f, part)), 270, 480)
                    if not (q[:, 0].min() >= -3 and q[:, 0].max() <= 273 and q[:, 1].min() >= -3 and q[:, 1].max() <= 483):
                        out.append([name, v['kind'], f, w])
print(json.dumps([touch, out]))`);
  assert.ok(touch.length >= 4);
  for (const [move, most, metres] of touch) assert.ok(metres < most, `${move}: ${metres.toFixed(2)} m`);   // tới xương gần nhất: đá dày hơn người
  assert.deepEqual(out, []);
});

test('anime3d: một khung chỉ phụ thuộc file cảnh và số khung, vẽ theo thứ tự nào cũng như nhau', { skip: !hasLibs }, () => {
  const same = py(`import director, render
spec = json.load(open('examples/anime3d/${GIANT}.json', encoding='utf-8'))
size = (90, 160)
a = director.Film(spec)
first = [render.frame(a, f, *size, 1) for f in (118, 282)]
b = director.Film(spec)
second = [render.frame(b, f, *size, 1) for f in (282, 118)][::-1]
print(json.dumps([bool((x == y).all()) for x, y in zip(first, second)] + [float(first[0].std())]))`);
  assert.deepEqual(same.slice(0, 2), [true, true]);
  assert.ok(same[2] > 20, 'khung trống');
});

test('anime3d: phim mẫu viết tay vẫn nạp được, có đủ 120 khung và tiếng', { skip: !hasLibs }, () => {
  const [frames, peak, music] = py(`import run, sound, numpy as np
film = run.load('examples/anime3d/danh-nhau-5s')
mix = run._module('examples/anime3d/danh-nhau-5s/sound.py', 'anime3d_sound').mix
a, b = sound.Mixer(5), sound.Mixer(5)
mix(a); mix(b, True)
print(json.dumps([film.frames, float(np.abs(a.dry).max()), bool(np.abs(b.dry - a.dry).max() > .1)]))`);
  assert.equal(frames, 120);
  assert.ok(peak > 0.3 && music);
});

// ---- phía model: không gọi mạng, không cần key
const fakeClient = (...replies) => {
  const asked = [];
  return { asked, beta: { messages: { stream: (body) => ({ finalMessage: async () => {
    asked.push(body.messages[0].content);
    return { stop_reason: 'end_turn', content: [{ type: 'text', text: replies[Math.min(asked.length, replies.length) - 1] }] };
  } }) } } };
};
const asReply = (s, missing = []) => JSON.stringify({
  title: s.title, format: s.format || '9:16', set: s.set, light: s.light, missing,
  actors: s.actors.map((a) => ({ face: '', pose: 'guard', ...a })),
  shots: s.shots.map((x) => ({
    speed: 1, ...x, camera: { side: 'front', move: 'still', ...x.camera },
    acts: x.acts.map((a) => ({ to: '', target: '', side: '', result: '', heavy: false, ...a })),
  })),
});
const quiet = () => {};

test('anime3d: khuôn trả lời chỉ cho chọn trong bộ từ vựng, và đề bài liệt kê đủ', () => {
  const act = sceneSchema().properties.shots.items.properties.acts.items;
  assert.ok(act.properties.do.enum.includes('leap-strike') && !act.properties.do.enum.includes('hurt'));
  assert.deepEqual([...act.required].sort(), Object.keys(act.properties).sort());
  const prompt = scenePrompt('hai người đấu kiếm');
  for (const word of [...Object.keys(CATALOG.moves.human), ...Object.keys(CATALOG.moves.giant), ...Object.keys(CATALOG.cameras), ...Object.keys(CATALOG.marks)]) assert.ok(prompt.includes(word), word);
  assert.ok(prompt.trimEnd().endsWith('IDEA: hai người đấu kiếm'), 'phần thay đổi đứng cuối để DeepSeek tính giá bộ nhớ đệm');
});

test('anime3d: bỏ các ô trống mà model phải điền', () => {
  const s = toScene(JSON.parse(asReply(scene(DUEL))), DUEL);
  assert.deepEqual(s.shots[2].acts, scene(DUEL).shots[2].acts.map((a) => ({ ...a })));
  assert.ok(!('speed' in s.shots[0]) && s.shots[3].speed === 0.6);
});

test('anime3d: file cảnh trượt thì lỗi quay lại model, sửa xong mới nhận', { skip: !hasLibs }, async () => {
  const client = fakeClient(asReply(edit(DUEL, (s) => { s.shots[2].acts.shift(); })), 'không phải JSON', asReply(scene(DUEL)));
  const result = await writeScene('đấu kiếm', { client, name: DUEL, log: quiet });
  assert.equal(result.attempts, 3);
  assert.match(client.asked[1], /kiem cách linh 3\.4 m/);
  assert.match(client.asked[2], /không phải JSON/);
  assert.ok(result.timeline.some((t) => /leap-strike -> kiem: down/.test(t.what)));
  await assert.rejects(writeScene('x', { client: fakeClient(asReply(edit(DUEL, (s) => { s.shots[2].acts.shift(); }))), name: 'x', log: quiet }), /sau 3 lần/);
});

test('anime3d: ý tưởng cần hình chưa có thì dừng ngay, không hỏi lại tốn tiền', async () => {
  const client = fakeClient(asReply(scene(DUEL), ['con rồng']));
  await assert.rejects(writeScene('đánh rồng', { client, name: 'x', check: () => ({ problems: [] }), log: quiet }), /chưa vẽ được: con rồng/);
  assert.equal(client.asked.length, 1);
});

test('anime3d: xem khung: khung không khớp thì sửa, tối đa 2 vòng, giữ bản ít lỗi nhất', async () => {
  const first = { scene: { ...scene(DUEL), title: 'A' }, timeline: [] };
  const faults = [['shot 5: sai', 'shot 1: sai'], ['shot 5: sai'], ['shot 5: sai', 'shot 2: sai', 'shot 3: sai']];
  const saved = [];
  let n = 0;
  const best = await lookAndFix('x', first, {
    log: quiet, save: (s) => { saved.push(s.title); return 'f.json'; },
    review: async () => ({ faults: faults[n++], sheet: 's.jpg' }),
    write: async (idea, o) => { assert.match(o.before, /shot 5: sai/); return { scene: { ...first.scene, title: 'BC'[n - 1] }, timeline: [] }; },
  });
  assert.equal(n, 3);
  assert.equal(best.scene.title, 'B');
  assert.equal(saved.at(-1), 'B');
});

test('anime3d: xem khung: mỗi khung đi kèm câu "see" của đúng cảnh', async () => {
  const file = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'anime3d-')), 'x.json');
  fs.writeFileSync(file, JSON.stringify({ ...scene(DUEL), name: 'test-look' }));
  const work = path.join('out', 'work', 'anime3d', 'test-look');
  try {
    const r = await reviewScene(file, {
      render: () => { fs.mkdirSync(work, { recursive: true }); fs.writeFileSync(path.join(work, 'beats.json'), JSON.stringify([{ file: '0001.png', label: '1', shot: 1 }, { file: '0099.png', label: '3 strike', shot: 3 }])); return { status: 0 }; },
      look: async (frames) => frames.map((f) => ({ name: f.name, shows: f.see, matches: f.n === 1 ? 'yes' : 'no', problems: [] })),
    });
    assert.equal(r.seen[1].shows, scene(DUEL).shots[2].see);
    assert.equal(r.faults.length, 1);
    assert.match(r.faults[0], /^shot 3/);
  } finally {
    fs.rmSync(work, { recursive: true, force: true });
  }
});

test('anime3d: chọn nhầm ở make-title thì chỉ sang đúng công cụ', () => {
  assert.throws(() => resolvePick('anime3d', 'x', { looks: [] }), /write-anime3d\.mjs/);
  assert.ok(fs.existsSync('docs/anime3d.md'));
});
