import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawn, spawnSync } from 'node:child_process';
import { CLAUDE_MODEL, deepseekClient, fitSchema, llmConfig, meter, parseJsonReply, resolveProvider, toDeepSeek, usageSummary } from '../tools/llm.mjs';
import { AREAS, reviewScript } from '../tools/review-script.mjs';
import { agentReview } from '../tools/review-look.mjs';
import { BATCH, collect, lookAt } from '../tools/look-at.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const config = { provider: 'auto', cache: true, deepseek: llmConfig({}).deepseek };
const choose = (env, over = {}) => resolveProvider({ env, config: { ...config, ...over }, hasProfile: false });
const cannae = JSON.parse(fs.readFileSync(path.join(root, 'examples/comic-history/cannae.json'), 'utf8'));

// A stand-in for api.deepseek.com: answers each request with the next reply, as a stream.
async function fakeDeepSeek(replies) {
  const seen = [];
  const server = http.createServer((req, res) => {
    let body = '';
    req.on('data', (d) => { body += d; }).on('end', () => {
      seen.push({ url: req.url, auth: req.headers.authorization, body: JSON.parse(body) });
      const r = replies.shift() ?? { status: 500, text: 'no more replies' };
      if (r.status) { res.writeHead(r.status); res.end(r.text || ''); return; }
      res.writeHead(200, { 'content-type': 'text/event-stream' });
      res.write(': keep-alive\n\n');
      const text = typeof r.json === 'string' ? r.json : JSON.stringify(r.json);
      res.write(`data: ${JSON.stringify({ choices: [{ delta: { reasoning_content: 'thinking' } }] })}\n\n`);
      for (let i = 0; i < text.length; i += 37) res.write(`data: ${JSON.stringify({ choices: [{ delta: { content: text.slice(i, i + 37) } }] })}\n\n`);
      res.write(`data: ${JSON.stringify({ choices: [{ delta: {}, finish_reason: r.finish || 'stop' }] })}\n\n`);
      res.write(`data: ${JSON.stringify({ choices: [], usage: { prompt_tokens: 100, prompt_cache_hit_tokens: 60, completion_tokens: 20 } })}\n\n`);
      res.end('data: [DONE]\n\n');
    });
  });
  await new Promise((r) => { server.listen(0, '127.0.0.1', r); });
  const baseUrl = `http://127.0.0.1:${server.address().port}`;
  return { seen, baseUrl, client: (extra) => deepseekClient({ key: 'sk-test', config: { ...config.deepseek, baseUrl }, wait: async () => {}, ...extra }), close: () => new Promise((r) => { server.close(r); }) };
}

const review = { waits: [], guessed: false, verdict: 'pass', scores: Object.fromEntries(AREAS.map((a) => [a, 9])), dropOff: { beat: 1, why: 'ổn' }, weakLink: { beat: 2, why: 'ổn' }, fixes: [] };

test('Claude stays the default; DeepSeek needs its key or an explicit choice', () => {
  assert.equal(choose({}).provider, 'claude');
  assert.equal(choose({ ANTHROPIC_API_KEY: 'a' }).provider, 'claude');
  assert.equal(choose({ ANTHROPIC_API_KEY: 'a', DEEPSEEK_API_KEY: 'd' }).provider, 'claude', 'both keys: nothing changes for a Claude user');
  assert.equal(resolveProvider({ env: { DEEPSEEK_API_KEY: 'd' }, config, hasProfile: true }).provider, 'claude', 'ant auth login counts as Claude credentials');
  assert.equal(choose({ DEEPSEEK_API_KEY: 'd' }).provider, 'deepseek');
  assert.equal(choose({ OPUSCRAFT_PROVIDER: 'deepseek', ANTHROPIC_API_KEY: 'a', DEEPSEEK_API_KEY: 'd' }).provider, 'deepseek');
  assert.equal(choose({ OPUSCRAFT_PROVIDER: 'claude', DEEPSEEK_API_KEY: 'd' }).provider, 'claude');
  assert.equal(choose({ OPUSCRAFT_MODEL: 'deepseek-v4-pro', ANTHROPIC_API_KEY: 'a' }).provider, 'deepseek');
  assert.equal(choose({ DEEPSEEK_API_KEY: 'd' }, { provider: 'claude' }).provider, 'claude', 'the config can pin one');
  assert.throws(() => choose({ OPUSCRAFT_PROVIDER: 'gpt' }), /claude, deepseek or auto/);
});

test('Claude Code pointed at DeepSeek: the tools use the same key, and never send it elsewhere', () => {
  const env = { ANTHROPIC_BASE_URL: 'https://api.deepseek.com/anthropic', ANTHROPIC_AUTH_TOKEN: 'ds-key' };
  assert.deepEqual([choose(env).provider, choose(env).key], ['deepseek', 'ds-key']);
  assert.equal(choose({ ...env, ANTHROPIC_BASE_URL: 'https://api.deepseek.com.evil.example' }).provider, 'claude');
  assert.throws(() => deepseekClient({ key: 'k', config: { ...config.deepseek, baseUrl: 'http://example.com' } }), /https/);
  assert.throws(() => deepseekClient({ key: '' }), /DEEPSEEK_API_KEY/);
});

test('fitSchema: drops extra keys, names every mismatch', () => {
  const schema = { type: 'object', additionalProperties: false, required: ['n', 'tag'], properties: { n: { type: 'integer' }, tag: { type: 'string', enum: ['a', 'b'] }, list: { type: 'array', items: { type: 'string' } } } };
  assert.deepEqual(fitSchema({ n: 1, tag: 'a', extra: 1 }, schema), { value: { n: 1, tag: 'a' }, errors: [] });
  const { errors } = fitSchema({ n: 1.5, tag: 'c', list: [1] }, schema);
  assert.equal(errors.length, 3);
  assert.match(errors.join(' '), /\$\.n must be an integer.*\$\.tag must be one of a, b.*\$\.list\[0\] must be a string/);
  assert.match(fitSchema({}, schema).errors.join(' '), /\$\.n is missing.*\$\.tag is missing/);
  assert.deepEqual(parseJsonReply('```json\n{"a":1}\n```'), { a: 1 });
  assert.throws(() => parseJsonReply('   '), /empty/);
});

test('a request with pictures goes to the vision model even when v4-pro is chosen', () => {
  const body = { model: 'deepseek-v4-pro', max_tokens: 10, messages: [{ role: 'user', content: [{ type: 'text', text: 'x' }, { type: 'image', source: { type: 'base64', media_type: 'image/jpeg', data: 'AAAA' } }] }] };
  const sent = toDeepSeek(body, config.deepseek);
  assert.equal(sent.model, 'deepseek-flash');
  assert.equal(sent.messages[0].content[1].image_url.url, 'data:image/jpeg;base64,AAAA');
  assert.equal(toDeepSeek({ ...body, messages: [{ role: 'user', content: 'x' }] }, config.deepseek).model, 'deepseek-v4-pro');
  assert.equal(toDeepSeek({ ...body, model: CLAUDE_MODEL, messages: [{ role: 'user', content: 'x' }] }, config.deepseek).model, 'deepseek-flash', 'a Claude model name is never sent to DeepSeek');
});

const cold = { who: 'Hannibal', trouble: 'outnumbered', stay5: true, why5: 'x', stay12: true, why12: 'x', ending: 'he loses' };
test('review-script runs on DeepSeek: JSON mode, schema in the prompt, key only in the header', async () => {
  const ds = await fakeDeepSeek([{ json: review }]);
  try {
    const result = await reviewScript(cannae, { client: ds.client(), cold: false });
    assert.equal(result.pass, true);
    const [{ url, auth, body }] = ds.seen;
    assert.equal(url, '/chat/completions');
    assert.equal(auth, 'Bearer sk-test');
    assert.deepEqual(body.response_format, { type: 'json_object' });
    assert.match(body.messages[0].content, /JSON Schema/);
    assert.ok(!JSON.stringify(body).includes('sk-test'));
    for (const claudeOnly of ['betas', 'fallbacks', 'output_config', 'system']) assert.ok(!(claudeOnly in body), claudeOnly);
  } finally { await ds.close(); }
});

test('a reply that breaks the schema is sent back with the exact errors, then accepted', async () => {
  const ds = await fakeDeepSeek([{ json: { ...review, verdict: 'maybe' } }, { json: '   ' }, { json: review }]);
  try {
    assert.equal((await reviewScript(cannae, { client: ds.client(), cold: false })).pass, true);
    assert.equal(ds.seen.length, 3);
    assert.match(ds.seen[1].body.messages.at(-1).content, /\$\.verdict must be one of pass, revise/);
    assert.equal(ds.seen[2].body.messages.at(-1).role, 'user', 'a blank reply is simply asked again');
    assert.deepEqual(ds.seen[2].body.messages, ds.seen[0].body.messages);
  } finally { await ds.close(); }
});

test('gives up with the reason after the repairs; a gate never passes on bad JSON', async () => {
  const ds = await fakeDeepSeek([{ json: '{"a":' }, { json: '{"a":' }, { json: '{"a":' }]);
  try { await assert.rejects(reviewScript(cannae, { client: ds.client(), cold: false }), /did not return JSON that fits after 3 tries/); } finally { await ds.close(); }
});

test('busy servers are retried; a bad key or an empty balance is not, and the key never shows', async () => {
  const busy = await fakeDeepSeek([{ status: 503 }, { status: 429 }, { json: review, finish: 'insufficient_system_resource' }, { json: review }]);
  try { assert.equal((await reviewScript(cannae, { client: busy.client(), cold: false })).pass, true); assert.equal(busy.seen.length, 4); } finally { await busy.close(); }
  for (const [status, why] of [[401, /DEEPSEEK_API_KEY/], [402, /balance/]]) {
    const ds = await fakeDeepSeek([{ status, text: 'bad key sk-test' }]);
    try {
      await assert.rejects(reviewScript(cannae, { client: ds.client(), cold: false }), (e) => { assert.match(e.message, why); assert.ok(!e.message.includes('sk-test')); return true; });
      assert.equal(ds.seen.length, 1);
    } finally { await ds.close(); }
  }
});

test('a filtered or cut-off reply is an error, not a score', async () => {
  const ds = await fakeDeepSeek([{ json: '', finish: 'content_filter' }, { json: '{"verdict"', finish: 'length' }]);
  try {
    await assert.rejects(reviewScript(cannae, { client: ds.client(), cold: false }), /declined.*content filter/s);
    await assert.rejects(reviewScript(cannae, { client: ds.client(), cold: false }), /token limit/);
  } finally { await ds.close(); }
});

const tiny = Buffer.from('/9j/4AAQSkZJRg==', 'base64');

test('review-look sends its frames to DeepSeek as pictures', async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'look-'));
  const small = path.join(dir, 's.jpg');
  fs.writeFileSync(small, tiny);
  const ds = await fakeDeepSeek([{ json: { shots: [{ shot: 1, score: 9, problem: '' }], summary: 'ổn' } }]);
  try {
    const got = await agentReview({ name: 'x', habit: { days: 100, shots: [{ text: 'GO', see: 'a runner' }] } }, { shots: [{ small }] }, { client: ds.client() });
    assert.equal(got.shots[0].score, 9);
    const parts = ds.seen[0].body.messages[1].content;
    assert.equal(parts.filter((p) => p.type === 'image_url').length, 1);
    assert.equal(ds.seen[0].body.model, 'deepseek-flash');
  } finally { await ds.close(); fs.rmSync(dir, { recursive: true }); }
});

test('look-at: batches frames, keeps their order, and fails when a frame got no answer', async () => {
  const frames = Array.from({ length: BATCH + 2 }, (_, i) => ({ n: i + 1, name: `f${i + 1}`, jpeg: tiny }));
  const answer = (n) => ({ frame: n, shows: `frame ${n}`, text: '', problems: [], matches: 'not asked', answer: '' });
  const reply = (body) => ({ frames: body.messages[0].content.filter((c) => /^Frame \d+/.test(c.text || '')).map((c) => answer(Number(c.text.match(/\d+/)[0]))).reverse() });
  const client = (cut) => ({ beta: { messages: { stream: (body) => ({ finalMessage: async () => { const r = reply(body); if (cut) r.frames.pop(); return { stop_reason: 'end_turn', content: [{ type: 'text', text: JSON.stringify(r) }] }; } }) } } });
  const seen = await lookAt(frames, { client: client(false) });
  assert.deepEqual(seen.map((s) => s.name), frames.map((f) => f.name));
  await assert.rejects(lookAt(frames, { client: client(true) }), /no answer for/);
  assert.throws(() => collect(['nope.png']), /no such file/);
});

test('an identical review is answered from disk; a changed one, or a failed one, is asked again', async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'llm-cache-'));
  let calls = 0;
  let stop = 'end_turn';
  const inner = { beta: { messages: { stream: () => ({ finalMessage: async () => { calls += 1; return { model: 'm', stop_reason: stop, content: [{ type: 'text', text: '{}' }], usage: { input_tokens: 50, output_tokens: 5 } }; } }) } } };
  const ask = (client, text) => client.beta.messages.stream({ messages: [{ role: 'user', content: text }] }).finalMessage();
  const cached = meter(inner, { provider: 'deepseek', task: 't', cache: true, dir });
  await ask(cached, 'a'); await ask(cached, 'a');
  assert.equal(calls, 1);
  await ask(cached, 'b');
  assert.equal(calls, 2);
  await ask(meter(inner, { provider: 'claude', task: 't', cache: true, dir }), 'a');
  assert.equal(calls, 3, 'another provider has its own answers');
  stop = 'max_tokens';
  await ask(cached, 'c'); await ask(cached, 'c');
  assert.equal(calls, 5, 'only a complete reply is kept');
  const fresh = meter(inner, { provider: 'deepseek', task: 't', cache: false, dir });
  await ask(fresh, 'a');
  assert.equal(calls, 6);
  const [row] = Object.values(usageSummary(fs.readFileSync(path.join(dir, 'usage.jsonl'), 'utf8').trim().split('\n').map(JSON.parse)));
  assert.deepEqual([row.reused, row.savedInput], [1, 50]);
  fs.rmSync(dir, { recursive: true });
});

test('the whole command runs on DeepSeek with only DEEPSEEK_API_KEY set, and the second run is free', async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'llm-cli-'));
  const ds = await fakeDeepSeek([{ json: cold }, { json: review }]);
  try {
    const cfg = JSON.parse(fs.readFileSync(path.join(root, 'opuscraft.config.json'), 'utf8'));
    cfg.llm.deepseek.baseUrl = ds.baseUrl;
    fs.writeFileSync(path.join(dir, 'c.json'), JSON.stringify(cfg));
    const env = { PATH: process.env.PATH, HOME: dir, OPUSCRAFT_CONFIG: path.join(dir, 'c.json'), LLM_CACHE_DIR: path.join(dir, 'cache'), DEEPSEEK_API_KEY: 'sk-test' };
    const run = () => new Promise((resolve) => {
      const p = spawn(process.execPath, ['tools/review-script.mjs', 'examples/comic-history/cannae.json'], { cwd: root, env });
      let err = '';
      p.stderr.on('data', (d) => { err += d; });
      p.on('close', (code) => resolve({ code, err }));
    });
    const first = await run();
    assert.equal(first.code, 0, first.err);
    assert.match(first.err, /review-script: DeepSeek/);
    const second = await run();
    assert.equal(second.code, 0, second.err);
    assert.equal(ds.seen.length, 2, 'the cold read and the review came from disk the second time');
    const files = fs.readdirSync(path.join(dir, 'cache')).map((f) => fs.readFileSync(path.join(dir, 'cache', f), 'utf8')).join('');
    assert.ok(!files.includes('sk-test') && !first.err.includes('sk-test'), 'the key is not written anywhere');
  } finally { await ds.close(); fs.rmSync(dir, { recursive: true }); }
});

test('without any credentials look-at says it could not look (exit 2)', () => {
  const home = fs.mkdtempSync(path.join(os.tmpdir(), 'llm-none-'));
  const run = spawnSync(process.execPath, ['tools/look-at.mjs', 'nope.png'], { cwd: root, encoding: 'utf8', env: { PATH: process.env.PATH, HOME: home } });
  assert.equal(run.status, 2);
  assert.match(run.stderr, /could not look/);
  fs.rmSync(home, { recursive: true });
});
