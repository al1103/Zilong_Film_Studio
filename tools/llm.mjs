#!/usr/bin/env node
// llm.mjs — one door for every AI call the repo's own tools make (title-to-brief,
// review-script, review-look, look-at), so they run on Claude or on DeepSeek.
//
//   node tools/llm.mjs which     which provider and model this machine will use, and why
//   node tools/llm.mjs ping      one tiny live call (JSON + a picture) to check the key works
//   node tools/llm.mjs usage     tokens spent so far by these tools, and calls the cache saved
//
// The tools speak one dialect (a Claude Messages body with a JSON schema). makeClient()
// returns either the Anthropic SDK client, called exactly as before, or a DeepSeek client
// with the same shape. DeepSeek has a JSON mode but does not enforce a schema, so that
// client puts the schema in the prompt, validates the reply here and asks for a repair
// when it does not fit. Docs: docs/deepseek.md.
//
// Choice of provider (first match wins): OPUSCRAFT_PROVIDER=claude|deepseek, llm.provider in
// opuscraft.config.json when it is not "auto", OPUSCRAFT_MODEL (deepseek-... or claude-...),
// Claude credentials, ANTHROPIC_BASE_URL pointing at DeepSeek, DEEPSEEK_API_KEY, else Claude.
// Keys are read from the environment only and are never printed, cached or logged.
import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import zlib from 'node:zlib';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const CLAUDE_MODEL = 'claude-opus-5-5';
const DEFAULTS = {
  provider: 'auto',
  cache: true,
  deepseek: { model: 'deepseek-flash', visionModel: 'deepseek-flash', baseUrl: 'https://api.deepseek.com', effort: 'high', maxTokens: 64000 },
};

export function llmConfig(env = process.env) {
  let c = {};
  try {
    c = JSON.parse(fs.readFileSync(env.OPUSCRAFT_CONFIG || path.join(ROOT, 'opuscraft.config.json'), 'utf8')).llm || {};
  } catch { /* no config: the defaults */ }
  return { ...DEFAULTS, ...c, deepseek: { ...DEFAULTS.deepseek, ...c.deepseek } };
}

const onDeepSeek = (url) => { try { return /(^|\.)deepseek\.com$/.test(new URL(url).hostname); } catch { return false; } };

// `ant auth login` leaves its credentials on disk, not in the environment.
function claudeProfileOnDisk(env) {
  const dirs = env.ANTHROPIC_CONFIG_DIR ? [env.ANTHROPIC_CONFIG_DIR]
    : [path.join(env.HOME || env.USERPROFILE || os.homedir(), '.config', 'anthropic'), ...(env.APPDATA ? [path.join(env.APPDATA, 'Anthropic'), path.join(env.APPDATA, 'anthropic')] : [])];
  return dirs.some((d) => { try { return fs.readdirSync(path.join(d, 'credentials')).some((f) => f.endsWith('.json')); } catch { return false; } });
}

export function resolveProvider({ env = process.env, config = llmConfig(env), hasProfile = claudeProfileOnDisk(env) } = {}) {
  const viaDeepSeek = onDeepSeek(env.ANTHROPIC_BASE_URL);
  const key = env.DEEPSEEK_API_KEY || (viaDeepSeek ? env.ANTHROPIC_AUTH_TOKEN || env.ANTHROPIC_API_KEY : '') || '';
  const pick = (provider, why) => ({ provider, why, hasKey: provider === 'deepseek' ? Boolean(key) : undefined, key: provider === 'deepseek' ? key : undefined, config });
  const forced = (value, name) => {
    if (!['claude', 'deepseek'].includes(value)) throw new Error(`${name} must be claude, deepseek or auto, got "${value}".`);
    return pick(value, `${name}=${value}`);
  };
  if (env.OPUSCRAFT_PROVIDER && env.OPUSCRAFT_PROVIDER !== 'auto') return forced(env.OPUSCRAFT_PROVIDER, 'OPUSCRAFT_PROVIDER');
  if (config.provider && config.provider !== 'auto') return forced(config.provider, 'llm.provider');
  if (/^deepseek/.test(env.OPUSCRAFT_MODEL || '')) return pick('deepseek', 'OPUSCRAFT_MODEL is a DeepSeek model');
  if (viaDeepSeek && key) return pick('deepseek', 'ANTHROPIC_BASE_URL points at DeepSeek');
  if (/^claude/.test(env.OPUSCRAFT_MODEL || '')) return pick('claude', 'OPUSCRAFT_MODEL is a Claude model');
  const claudeEnv = Object.keys(env).find((k) => /^ANTHROPIC_(API_KEY|AUTH_TOKEN|PROFILE|FEDERATION|IDENTITY)/.test(k) && env[k]);
  if (claudeEnv) return pick('claude', `${claudeEnv} is set`);
  if (hasProfile) return pick('claude', 'signed in with ant auth login');
  if (key) return pick('deepseek', 'DEEPSEEK_API_KEY is set and there are no Claude credentials');
  return pick('claude', 'default (no credentials found)');
}

// ---------------------------------------------------------------- JSON schema
// The small part of JSON Schema the tools use. Drops unknown keys (the schemas say
// additionalProperties: false) and returns every mismatch as a readable line.
export function fitSchema(value, schema, at = '$') {
  const errors = [];
  const walk = (v, s, p) => {
    if (s.type === 'object') {
      if (v === null || typeof v !== 'object' || Array.isArray(v)) { errors.push(`${p} must be an object`); return v; }
      const out = {};
      for (const k of s.required || []) if (!(k in v)) errors.push(`${p}.${k} is missing`);
      for (const [k, x] of Object.entries(v)) {
        if (s.properties?.[k]) out[k] = walk(x, s.properties[k], `${p}.${k}`);
        else if (s.additionalProperties !== false) out[k] = x;
      }
      return out;
    }
    if (s.type === 'array') {
      if (!Array.isArray(v)) { errors.push(`${p} must be an array`); return v; }
      return v.map((x, i) => walk(x, s.items || {}, `${p}[${i}]`));
    }
    const ok = { string: typeof v === 'string', boolean: typeof v === 'boolean', number: Number.isFinite(v), integer: Number.isInteger(v) }[s.type];
    if (ok === false) errors.push(`${p} must be ${s.type === 'integer' ? 'an integer' : `a ${s.type}`}, got ${JSON.stringify(v)?.slice(0, 60)}`);
    else if (s.enum && !s.enum.includes(v)) errors.push(`${p} must be one of ${s.enum.join(', ')}, got ${JSON.stringify(v)}`);
    return v;
  };
  return { value: walk(value, schema, at), errors };
}

export function parseJsonReply(text) {
  const t = String(text || '').trim().replace(/^```(?:json)?\s*/i, '').replace(/\s*```$/, '');
  if (!t) throw new Error('the reply was empty');
  return JSON.parse(t);
}

// ------------------------------------------------------------------- DeepSeek
const SCHEMA_ASK = 'Reply with one JSON object and nothing else. Use exactly the keys of this JSON Schema, fill every required key, and pick enum values from the list:';

export function toDeepSeek(body, cfg = DEFAULTS.deepseek) {
  const schema = body.output_config?.format?.schema;
  const hasImages = body.messages.some((m) => Array.isArray(m.content) && m.content.some((b) => b.type === 'image'));
  const model = hasImages ? cfg.visionModel : /^deepseek/.test(body.model || '') ? body.model : cfg.model;
  const part = (b) => (b.type === 'image'
    ? { type: 'image_url', image_url: { url: b.source.type === 'base64' ? `data:${b.source.media_type};base64,${b.source.data}` : b.source.url } }
    : { type: 'text', text: b.text });
  // System and schema first and unchanged between calls: DeepSeek's disk cache bills a repeated prefix at a fraction.
  const system = [body.system, schema ? `${SCHEMA_ASK}\n${JSON.stringify(schema)}` : ''].filter(Boolean).join('\n\n');
  return {
    model,
    messages: [...(system ? [{ role: 'system', content: system }] : []),
      ...body.messages.map((m) => ({ role: m.role, content: Array.isArray(m.content) ? m.content.map(part) : m.content }))],
    max_tokens: Math.max(body.max_tokens || 0, cfg.maxTokens),
    reasoning_effort: cfg.effort,
    ...(schema ? { response_format: { type: 'json_object' } } : {}),
    stream: true,
    stream_options: { include_usage: true },
  };
}

// Reads a streamed chat completion (server-sent events, with ": keep-alive" comment lines).
async function readStream(response) {
  let text = '';
  let finish = null;
  let usage = {};
  let buffer = '';
  const decoder = new TextDecoder();
  const line = (raw) => {
    const l = raw.trim();
    if (!l.startsWith('data:')) return;
    const data = l.slice(5).trim();
    if (data === '[DONE]') return;
    const event = JSON.parse(data);
    if (event.error) throw new Error(`DeepSeek: ${event.error.message || 'stream error'}`);
    const choice = event.choices?.[0];
    if (choice?.delta?.content) text += choice.delta.content;
    if (choice?.finish_reason) finish = choice.finish_reason;
    if (event.usage) usage = event.usage;
  };
  for await (const chunk of response.body) {
    buffer += decoder.decode(chunk, { stream: true });
    const lines = buffer.split('\n');
    buffer = lines.pop();
    lines.forEach(line);
  }
  if (buffer) line(buffer);
  return { text, finish, usage };
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const HTTP_HELP = {
  400: 'the request was not accepted',
  401: 'the key was not accepted; check DEEPSEEK_API_KEY',
  402: 'the DeepSeek balance is used up',
};

export function deepseekClient({ key, config = DEFAULTS.deepseek, fetchImpl = fetch, wait = sleep, tries = 4, repairs = 2 } = {}) {
  if (!key) throw new Error('No DeepSeek key: set DEEPSEEK_API_KEY in the environment of this terminal (docs/deepseek.md).');
  const base = new URL(config.baseUrl);
  if (base.protocol !== 'https:' && !['127.0.0.1', 'localhost'].includes(base.hostname)) throw new Error('llm.deepseek.baseUrl must be https.');
  const url = `${config.baseUrl.replace(/\/+$/, '')}/chat/completions`;

  async function once(body) {
    for (let n = 1; ; n += 1) {
      let retry;
      try {
        const res = await fetchImpl(url, { method: 'POST', headers: { 'content-type': 'application/json', authorization: `Bearer ${key}` }, body: JSON.stringify(body) });
        if (res.ok) {
          const out = await readStream(res);
          // Busy servers end a request with this reason, and a cut stream has none at all: both are worth another go.
          if (out.finish && !['insufficient_system_resource', 'aborted'].includes(out.finish)) return out;
          retry = new Error(`DeepSeek stopped early (${out.finish || 'connection closed'}).`);
        } else {
          const detail = (await res.text().catch(() => '')).slice(0, 300).replaceAll(key, '***');
          const error = new Error(`DeepSeek ${res.status}: ${HTTP_HELP[res.status] || 'request failed'}${detail ? ` (${detail})` : ''}`);
          if (res.status !== 429 && res.status < 500) { error.final = true; throw error; }
          retry = error;
        }
      } catch (error) {
        if (error.final) throw error;
        retry = error;
      }
      if (n >= tries) throw retry;
      await wait(1000 * 2 ** (n - 1));
    }
  }

  // One Claude-shaped request, answered in the Claude shape. Invalid JSON or a schema
  // mismatch goes back to the model with the exact errors, at most `repairs` times.
  async function create(body) {
    const request = toDeepSeek(body, config);
    const schema = body.output_config?.format?.schema;
    const usage = { input_tokens: 0, cache_read_input_tokens: 0, output_tokens: 0 };
    let problem = '';
    for (let round = 0; round <= repairs; round += 1) {
      const out = await once(request);
      const hit = out.usage.prompt_cache_hit_tokens ?? out.usage.prompt_tokens_details?.cached_tokens ?? 0;
      usage.input_tokens += (out.usage.prompt_tokens || 0) - hit;
      usage.cache_read_input_tokens += hit;
      usage.output_tokens += out.usage.completion_tokens || 0;
      const done = (stop_reason, text, extra = {}) => ({ model: request.model, stop_reason, content: text ? [{ type: 'text', text }] : [], usage, ...extra });
      if (out.finish === 'content_filter') return done('refusal', '', { stop_details: { category: 'content filter', explanation: 'the DeepSeek content filter stopped the reply' } });
      if (out.finish === 'length') return done('max_tokens', out.text);
      if (!schema) return done('end_turn', out.text);
      let errors;
      try {
        const fit = fitSchema(parseJsonReply(out.text), schema);
        if (!fit.errors.length) return done('end_turn', JSON.stringify(fit.value));
        errors = fit.errors.slice(0, 12);
      } catch (error) {
        errors = [`not valid JSON: ${error.message}`];
      }
      problem = errors.join('; ');
      const base = toDeepSeek(body, config).messages;
      request.messages = out.text.trim()
        ? [...base, { role: 'assistant', content: out.text.slice(0, 60000) }, { role: 'user', content: `That JSON does not fit the schema:\n- ${errors.join('\n- ')}\nReply with the whole corrected JSON object.` }]
        : base;
    }
    throw new Error(`DeepSeek did not return JSON that fits after ${repairs + 1} tries: ${problem}`);
  }
  return { provider: 'deepseek', beta: { messages: { stream: (body) => ({ finalMessage: () => create(body) }) } } };
}

// ---------------------------------------------------------- cache and usage log
const cacheDir = (env) => env.LLM_CACHE_DIR || path.join(ROOT, '.cache', 'llm');

function logUsage(dir, entry) {
  try {
    fs.mkdirSync(dir, { recursive: true });
    fs.appendFileSync(path.join(dir, 'usage.jsonl'), `${JSON.stringify(entry)}\n`);
  } catch { /* a log line is never worth failing a run */ }
}

// Counts tokens for every call. With cache on, the same request (same model, prompt, pictures
// and schema) is answered from disk: reviewing an unchanged script or preview again costs nothing.
export function meter(client, { provider, task, cache = false, dir, identity = '' }) {
  return { provider, beta: { messages: { stream: (body) => ({ finalMessage: async () => {
    const file = path.join(dir, `${crypto.createHash('sha256').update(JSON.stringify([provider, identity, body])).digest('hex')}.json`);
    const base = { at: new Date().toISOString(), task, provider };
    if (cache && fs.existsSync(file)) {
      try {
        const saved = JSON.parse(fs.readFileSync(file, 'utf8'));
        const u = saved.usage || {};
        logUsage(dir, { ...base, model: saved.model, reused: true, savedInput: (u.input_tokens || 0) + (u.cache_read_input_tokens || 0), savedOutput: u.output_tokens || 0 });
        return saved;
      } catch { /* unreadable entry: ask again */ }
    }
    const started = Date.now();
    const message = await client.beta.messages.stream(body).finalMessage();
    const u = message.usage || {};
    logUsage(dir, { ...base, model: message.model || body.model, input: u.input_tokens || 0, cached: u.cache_read_input_tokens || 0, output: u.output_tokens || 0, ms: Date.now() - started });
    if (cache && message.stop_reason === 'end_turn') {
      const keep = { model: message.model || body.model, stop_reason: message.stop_reason, content: message.content.filter((b) => b.type === 'text').map(({ type, text }) => ({ type, text })), usage: u };
      const tmp = `${file}.${process.pid}`;
      try { fs.mkdirSync(dir, { recursive: true }); fs.writeFileSync(tmp, JSON.stringify(keep)); fs.renameSync(tmp, file); } catch { /* cache is optional */ }
    }
    return message;
  } }) } } };
}

// The client a tool should use. task: a short name for the usage log. cache: true for
// reviews (same input, same verdict), false for writing (a rerun should write something new).
export async function makeClient({ task = 'tool', cache = false, env = process.env, log = console.error } = {}) {
  const choice = resolveProvider({ env });
  const cfg = choice.config;
  let client;
  if (choice.provider === 'deepseek') {
    client = deepseekClient({ key: choice.key, config: cfg.deepseek });
    log(`[llm] ${task}: DeepSeek (${choice.why})`);
  } else {
    const { default: Anthropic } = await import('@anthropic-ai/sdk');
    client = new Anthropic();
  }
  return meter(client, { provider: choice.provider, task, dir: cacheDir(env), cache: cache && cfg.cache !== false && env.LLM_CACHE !== '0',
    identity: choice.provider === 'deepseek' ? JSON.stringify(cfg.deepseek) : '' });
}

export function usageSummary(rows) {
  const by = {};
  for (const r of rows) {
    const s = (by[`${r.task} · ${r.model}`] ??= { calls: 0, input: 0, cached: 0, output: 0, reused: 0, savedInput: 0, savedOutput: 0 });
    if (r.reused) { s.reused += 1; s.savedInput += r.savedInput || 0; s.savedOutput += r.savedOutput || 0; } else { s.calls += 1; s.input += r.input; s.cached += r.cached; s.output += r.output; }
  }
  return by;
}

// A solid square PNG, for the ping.
function squarePng([r, g, b], size = 64) {
  const crc = (buf) => { let c = ~0; for (const x of buf) { c ^= x; for (let k = 0; k < 8; k += 1) c = (c >>> 1) ^ (0xedb88320 & -(c & 1)); } return ~c >>> 0; };
  const chunk = (type, data) => { const body = Buffer.concat([Buffer.from(type), data]); const len = Buffer.alloc(4); len.writeUInt32BE(data.length); const sum = Buffer.alloc(4); sum.writeUInt32BE(crc(body)); return Buffer.concat([len, body, sum]); };
  const head = Buffer.alloc(13); head.writeUInt32BE(size, 0); head.writeUInt32BE(size, 4); head[8] = 8; head[9] = 2;
  const row = Buffer.concat([Buffer.from([0]), Buffer.concat(Array.from({ length: size }, () => Buffer.from([r, g, b])))]);
  return Buffer.concat([Buffer.from('89504e470d0a1a0a', 'hex'), chunk('IHDR', head), chunk('IDAT', zlib.deflateSync(Buffer.concat(Array(size).fill(row)))), chunk('IEND', Buffer.alloc(0))]);
}

async function main([cmd = 'which']) {
  if (cmd === 'which') {
    const c = resolveProvider();
    const model = c.provider === 'deepseek' ? (/^deepseek/.test(process.env.OPUSCRAFT_MODEL || '') ? process.env.OPUSCRAFT_MODEL : c.config.deepseek.model) : process.env.OPUSCRAFT_MODEL || CLAUDE_MODEL;
    console.log(`Provider: ${c.provider} (${c.why})\nModel: ${model}${c.provider === 'deepseek' ? `; pictures: ${c.config.deepseek.visionModel}\nKey: ${c.hasKey ? 'found in the environment' : 'MISSING, set DEEPSEEK_API_KEY'}` : ''}`);
    return c.provider === 'deepseek' && !c.hasKey ? 1 : 0;
  }
  if (cmd === 'ping') {
    const client = await makeClient({ task: 'ping' });
    const schema = { type: 'object', additionalProperties: false, required: ['color'], properties: { color: { type: 'string', enum: ['red', 'green', 'blue', 'cannot see'] } } };
    const message = await client.beta.messages.stream({ model: process.env.OPUSCRAFT_MODEL || CLAUDE_MODEL, max_tokens: 4000, output_config: { format: { type: 'json_schema', schema } }, system: 'You check pictures.',
      messages: [{ role: 'user', content: [{ type: 'text', text: 'What colour is this square? Answer "cannot see" if no picture reached you.' }, { type: 'image', source: { type: 'base64', media_type: 'image/png', data: squarePng([20, 60, 230]).toString('base64') } }] }] }).finalMessage();
    const { color } = JSON.parse(message.content.filter((b) => b.type === 'text').map((b) => b.text).join(''));
    console.log(`${client.provider}, ${message.model}: JSON ok, pictures ${color === 'blue' ? 'ok' : `NOT ok (it said "${color}")`}`);
    return color === 'blue' ? 0 : 1;
  }
  if (cmd === 'usage') {
    const file = path.join(cacheDir(process.env), 'usage.jsonl');
    const rows = fs.existsSync(file) ? fs.readFileSync(file, 'utf8').trim().split('\n').filter(Boolean).map((l) => JSON.parse(l)) : [];
    if (!rows.length) console.log('No AI calls logged yet.');
    for (const [k, s] of Object.entries(usageSummary(rows))) console.log(`${k}: ${s.calls} calls, ${s.input} new + ${s.cached} cached input, ${s.output} output tokens; reused ${s.reused} times (saved ${s.savedInput} input, ${s.savedOutput} output)`);
    return 0;
  }
  console.error('Usage: node tools/llm.mjs which | ping | usage');
  return 2;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main(process.argv.slice(2)).then((code) => { process.exitCode = code; }).catch((error) => { console.error(`[llm] ${error.message}`); process.exitCode = 2; });
}
