import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawn, spawnSync } from 'node:child_process';
import { FAMILY_ORDER } from '../src/lemoFamilies.js';
import { STYLE_PRESETS } from '../src/stylePresets.js';
import { fitsBlueprintSheet } from '../src/briefVideoUtils.js';
import { FAMILY_LOOK, cleanPicks, readSuggestions, report, resolvePick, styleLooks, suggestStyles, suggestSystem } from '../tools/suggest-style.mjs';
import { toScript, validateScript } from '../tools/title-to-brief.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const tmp = () => fs.mkdtempSync(path.join(os.tmpdir(), 'suggest-style-'));
const looks = styleLooks();
const TOPIC = 'Vì sao mèo kêu gừ gừ';
const reply = (ids, genre = 'explainer') => ({ genre, picks: ids.map((id) => ({ id, why: `Hợp vì ${id}.` })) });
const GOOD = ['stick-explainer', 'thermal-camera', 'watercolor', 'neon-tubes', 'brace-expand'];

function fakeClient(replies) {
  const calls = [];
  return { calls, beta: { messages: { stream: (body) => { calls.push(structuredClone(body)); return { finalMessage: async () => ({ stop_reason: 'end_turn', content: [{ type: 'text', text: JSON.stringify(replies.shift()) }] }) }; } } } };
}

test('every offered style is one the repo can draw, each once', () => {
  const ids = looks.flatMap((l) => l.ids.map((s) => s.id));
  assert.equal(new Set(ids).size, ids.length);
  assert.deepEqual(ids.filter((id) => !STYLE_PRESETS[id]), ['brace-expand'], 'the only shotcraft style with its own renderer');
  assert.equal(ids.length, Object.keys(STYLE_PRESETS).length + 1);
  for (const family of FAMILY_ORDER) assert.ok(FAMILY_LOOK[family], family);
});

test('the prompt holds the whole catalogue, stays short and does not change with the topic', async () => {
  const system = suggestSystem(looks);
  for (const l of looks) for (const s of l.ids) assert.ok(system.includes(s.id), s.id);
  assert.ok(system.length < 8000, `${system.length} characters`);
  const client = fakeClient([reply(GOOD), reply(GOOD)]);
  await suggestStyles(TOPIC, { client, looks });
  await suggestStyles('How rockets land', { client, looks });
  assert.equal(client.calls[0].system, client.calls[1].system);
  assert.ok(!client.calls[0].system.includes(TOPIC));
});

test('unknown styles and second picks of the same picture are dropped', () => {
  const picks = cleanPicks(reply(['stained-glass', 'art-deco', 'flash-cut', 'neon-tubes', 'neon-tubes']).picks, looks, 5);
  assert.deepEqual(picks.map((p) => p.id), ['stained-glass', 'neon-tubes']);
  assert.ok(picks[0].same.includes('art-deco'));
});

test('a short answer is asked again once, then used as it is', async () => {
  const client = fakeClient([reply(['nope', 'neon-tubes']), reply(GOOD)]);
  assert.equal((await suggestStyles(TOPIC, { client, looks })).picks.length, 5);
  assert.match(client.calls[1].messages[0].content, /only 1 usable/);
  assert.equal((await suggestStyles(TOPIC, { client: fakeClient([reply(['nope']), reply(GOOD.slice(0, 2))]), looks })).picks.length, 2);
  await assert.rejects(suggestStyles(TOPIC, { client: fakeClient([reply([]), reply(['nope'])]), looks }), /no style/);
});

test('--style takes a number from the saved list or a style id', () => {
  const dir = tmp();
  assert.throws(() => resolvePick('1', TOPIC, { dir, looks }), /Run first/);
  fs.writeFileSync(path.join(dir, 'vi-sao-meo-keu-gu-gu.json'), JSON.stringify({ topic: TOPIC, ...reply(GOOD) }));
  assert.equal(resolvePick('2', TOPIC, { dir, looks }), 'thermal-camera');
  assert.equal(resolvePick('ukiyoe', TOPIC, { dir, looks }), 'ukiyoe');
  assert.throws(() => resolvePick('6', TOPIC, { dir, looks }), /5 suggestions/);
  assert.throws(() => resolvePick('flash-cut', TOPIC, { dir, looks }), /cannot be drawn/);
  assert.equal(readSuggestions('Vì sao mèo kêu gừ gừ?', dir), null, 'another title with the same file name');
});

test('the report says what is on screen and how to build; the title is quoted for the shell', () => {
  const text = report({ topic: 'Giá "0 đồng" $5', genre: 'explainer', picks: cleanPicks(reply(GOOD).picks, looks, 5) });
  assert.match(text, /Vì sao: Hợp vì thermal-camera/);
  assert.match(text, /#\d{3} trong style reel/);
  assert.ok(text.includes('bash make-title.sh "Giá \\"0 đồng\\" \\$5" --style 1'));
});

const analyze = (script) => {
  const dir = tmp();
  const file = path.join(dir, 'brief.json');
  fs.writeFileSync(file, JSON.stringify(script));
  const run = spawnSync(process.execPath, [path.join(root, 'tools/analyze-brief.mjs'), file, path.join(dir, 'sel.json')], { encoding: 'utf8' });
  return { ...run, selection: run.status === 0 ? JSON.parse(fs.readFileSync(path.join(dir, 'sel.json'), 'utf8')) : null };
};
const cat = { name: 'cat', title: TOPIC, beats: [{ title: 'Tiếng gừ', narration: 'Mèo gừ khi vui.' }] };

test('the picked style is the one rendered, alone', () => {
  const both = analyze(cat).selection;
  assert.deepEqual(both.variants, ['lemo', 'shotcraft']);
  const picked = analyze({ ...cat, pickedStyle: 'ukiyoe' }).selection;
  assert.deepEqual(picked.variants, ['lemo']);
  assert.equal(picked.lemo.id, 'ukiyoe');
  const brace = analyze({ ...cat, pickedStyle: 'brace-expand' }).selection;
  assert.deepEqual(brace.variants, ['shotcraft']);
  assert.equal(brace.shotcraft.nativeRenderer, true);
  assert.match(analyze({ ...cat, pickedStyle: 'flash-cut' }).stderr, /cannot be drawn/);
});

test('a picked style is not replaced by the history diorama; the default still is', () => {
  const war = JSON.parse(fs.readFileSync(path.join(root, 'shotcraft/scripts/dien-bien-phu-short.json'), 'utf8'));
  assert.equal(analyze(war).selection.lemo.sceneRenderer, 'historical-diorama');
  const picked = analyze({ ...war, pickedStyle: 'ukiyoe' }).selection;
  assert.equal(picked.lemo.sceneRenderer, undefined);
  assert.equal(picked.lemo.id, 'ukiyoe');
});

test('the blueprint sheet with Điện Biên Phủ labels is only drawn for that battle', () => {
  assert.equal(fitsBlueprintSheet(cat), false);
  assert.equal(fitsBlueprintSheet({ ...cat, title: 'Chiến dịch Điện Biên Phủ' }), true);
  assert.equal(analyze({ ...cat, pickedStyle: 'blueprint' }).selection.lemo.nativeRenderer, false);
  assert.match(fs.readFileSync(path.join(root, 'src/BriefFilm.jsx'), 'utf8'), /pickedStyle === 'blueprint' && fitsBlueprintSheet\(script\)/);
});

test('explainer and challenge briefs pass the analyzer', () => {
  const beat = (i) => ({ role: i ? 'reveal' : 'hook', story: 'none', title: `Beat ${i}`, narration: 'A cat purrs.', focus: ['cat'], categories: ['data'], researchQuery: 'cat', imageQuery: 'cat',
    visualContext: { composition: 'a', action: 'b', camera: 'c', props: [] }, step: i, ask: 'Why?', test: i === 1, day: i + 1, milestone: i, total: '10 km', tone: 'pain' });
  const made = { premise: 'p', brief: { subject: 'object', archetype: 'explainer', energy: 'mid' }, beats: [0, 1, 2].map(beat) };
  for (const genre of ['explainer', 'challenge']) assert.equal(validateScript(toScript('Cat', made, { genre })), null, genre);
});

test('on DeepSeek: a topic gives a saved list, and the same topic again costs nothing', async () => {
  const seen = [];
  const server = http.createServer((req, res) => {
    let body = '';
    req.on('data', (d) => { body += d; }).on('end', () => {
      seen.push(JSON.parse(body));
      res.writeHead(200, { 'content-type': 'text/event-stream' });
      res.write(`data: ${JSON.stringify({ choices: [{ delta: { content: JSON.stringify(reply(GOOD)) }, finish_reason: 'stop' }] })}\n\n`);
      res.end(`data: ${JSON.stringify({ choices: [], usage: { prompt_tokens: 3000, completion_tokens: 300 } })}\n\ndata: [DONE]\n\n`);
    });
  });
  await new Promise((r) => { server.listen(0, '127.0.0.1', r); });
  const dir = tmp();
  const config = path.join(dir, 'config.json');
  fs.writeFileSync(config, JSON.stringify({ llm: { provider: 'deepseek', deepseek: { baseUrl: `http://127.0.0.1:${server.address().port}` } } }));
  const topic = `Kiểm thử ${path.basename(dir)}`;
  const saved = path.join(root, 'out/styles', `${topic.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-')}.json`);
  const run = (...args) => new Promise((resolve) => {
    const child = spawn(process.execPath, [path.join(root, 'tools/suggest-style.mjs'), topic, ...args], { env: { PATH: process.env.PATH, HOME: dir, OPUSCRAFT_CONFIG: config, DEEPSEEK_API_KEY: 'sk-test', LLM_CACHE_DIR: path.join(dir, 'cache') } });
    let out = '';
    child.stdout.on('data', (d) => { out += d; });
    child.stderr.on('data', (d) => { out += d; });
    child.on('close', (status) => resolve({ status, out }));
  });
  try {
    const first = await run();
    assert.equal(first.status, 0, first.out);
    assert.match(first.out, /1\. stick-explainer/);
    assert.equal(seen[0].model, 'deepseek-flash');
    assert.equal(JSON.parse(fs.readFileSync(saved, 'utf8')).picks.length, 5);
    await run();
    assert.equal(seen.length, 1, 'answered from the cache');
    await run('--fresh');
    assert.equal(seen.length, 2);
  } finally {
    server.close();
    fs.rmSync(saved, { force: true });
  }
});
