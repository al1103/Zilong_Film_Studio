#!/usr/bin/env node
// review-look.mjs — the look check before a full render (docs/habit.md, "Mô tả hình
// trước khi render"). Every shot of a habit brief says in one line what its frame
// shows ("see"). This tool takes one rendered frame per shot (habit.py --preview)
// and checks them against those lines:
//   1. code: the look plan (checkLook), each frame's brightness, and for a day-100
//      body3d shot a clear pixel difference from the same set on day 1;
//   2. agent: a second model that can see pictures looks at each frame beside its "see" line and scores
//      how well it matches (0-10), naming what is off.
//
//   node tools/review-look.mjs BRIEF.json PREVIEW_DIR [--report OUT.look.md] [--no-agent]
//
// Exit 0: passes, render the whole video. Exit 1: fails (the report says which shot).
// Exit 2: the code checks pass but the agent could not run (no Claude or DeepSeek credentials,
// network): a person looks at PREVIEW_DIR/sheet.jpg and the report, and the full
// render waits for their OK (make-habit.sh: LOOK_APPROVED=1).
// Credentials: `ant auth login`, ANTHROPIC_API_KEY or DEEPSEEK_API_KEY (tools/llm.mjs); OPUSCRAFT_MODEL
// overrides the model.
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { loadQualityConfig } from './quality-config.mjs';
import { checkLook, genreOf, rulesFor } from './retention-rules.mjs';
import { makeClient } from './llm.mjs';
import { DEFAULT_MODEL, responseText } from './review-script.mjs';

const LOOKER = 'You check frames of a short vertical video before it is rendered in full. For each frame you get the line that says what it must show. You are strict about what is visibly there: the character pose, the camera, the light and any body change the line names. You do not judge taste, only whether the frame shows what the line says and reads at a glance on a phone. Two things weigh most: the opening frames must make a viewer curious about what happens inside the body without showing it yet, and every 3D close-up inside the body must be understood at once: a clear organ label, one idea, and the day-1 against day-100 difference plain to see.';

export function lookSchema() {
  return {
    type: 'object',
    additionalProperties: false,
    required: ['shots', 'summary'],
    properties: {
      shots: {
        type: 'array',
        items: {
          type: 'object',
          additionalProperties: false,
          required: ['shot', 'score', 'problem'],
          properties: { shot: { type: 'integer' }, score: { type: 'integer' }, problem: { type: 'string' } },
        },
      },
      summary: { type: 'string' },
    },
  };
}

// Code checks on the brief and the measured frames: a list of plain sentences.
export function frameChecks(brief, measured, rules = rulesFor(genreOf(brief))) {
  const look = rules.look || {};
  const [lo, hi] = look.lumaBand || [20, 225];
  const issues = [...checkLook(brief, rules)];
  for (const s of measured.shots || []) {
    if (s.luma < lo || s.luma > hi) issues.push(`Shot ${s.shot} is ${s.luma < lo ? 'too dark' : 'too bright'} (average ${s.luma}/255, keep ${lo}-${hi}).`);
  }
  for (const c of measured.changes || []) {
    if (c.diff < (look.changeDiff ?? 6)) issues.push(`Shot ${c.shot} should show the day-100 change but looks almost the same as shot ${c.against} (difference ${c.diff}, need ${look.changeDiff ?? 6}).`);
  }
  return issues;
}

export function buildContent(brief, measured) {
  const content = [{ type: 'text', text: `Video: "${brief.title || brief.name}". ${brief.habit?.days}-day habit Short, ${brief.habit?.shots?.length} shots, one frame from the middle of each. Score each frame 0-10 for how well it shows its line (10: everything the line names is clearly visible; below 8: something named is missing, wrong or unreadable on a phone). Name the problem in one short sentence, or leave it empty.` }];
  brief.habit.shots.forEach((shot, i) => {
    const small = measured.shots[i]?.small;
    content.push({ type: 'text', text: `Shot ${i + 1}. Words on screen: "${String(shot.text).replace(/\s*\/\s*/g, ' ')}". Must show: ${shot.see || '(no line)'}${shot.change ? ` Body change to show: ${[].concat(shot.change).join(', ')}.` : ''}` });
    if (small) content.push({ type: 'image', source: { type: 'base64', media_type: 'image/jpeg', data: fs.readFileSync(small).toString('base64') } });
  });
  return content;
}

export async function agentReview(brief, measured, { client, model = process.env.OPUSCRAFT_MODEL || DEFAULT_MODEL } = {}) {
  client ||= await makeClient({ task: 'review-look', cache: true });
  const message = await client.beta.messages.stream({
    model,
    max_tokens: 16000,
    betas: ['server-side-fallback-2026-07-01'],
    fallbacks: 'default',
    output_config: { effort: 'high', format: { type: 'json_schema', schema: lookSchema() } },
    system: LOOKER,
    messages: [{ role: 'user', content: buildContent(brief, measured) }],
  }).finalMessage();
  return JSON.parse(responseText(message));
}

export function report(brief, measured, issues, agent, min) {
  const lines = [`# Look check: ${brief.name}`, '', `Contact sheet: ${measured.sheet || '(none)'}`, ''];
  lines.push(issues.length ? '## Code checks: fail' : '## Code checks: pass', '', ...issues.map((x) => `- ${x}`), '');
  if (agent) {
    const low = agent.shots.filter((s) => s.score < min);
    lines.push(`## Agent: ${low.length ? 'fail' : 'pass'} (every shot ≥ ${min})`, '', agent.summary, '', '| Shot | Score | Problem |', '|---|---|---|');
    for (const s of agent.shots) lines.push(`| ${s.shot} | ${s.score} | ${String(s.problem || '').replace(/\|/g, '/')} |`);
  } else {
    lines.push('## Agent: not run', '', 'Look at the contact sheet shot by shot against the lines below; the full render waits for a person\'s OK.');
  }
  lines.push('', '## What each shot must show', '');
  brief.habit.shots.forEach((shot, i) => lines.push(`${i + 1}. **${String(shot.text).replace(/\s*\/\s*/g, ' ')}**: ${shot.see || '(no line)'}${shot.change ? ` (change: ${[].concat(shot.change).join(', ')})` : ''}`));
  return lines.join('\n') + '\n';
}

async function main(argv) {
  const args = argv.slice(2);
  const opt = (name) => { const i = args.indexOf(name); return i >= 0 ? args.splice(i, 2)[1] : undefined; };
  const reportPath = opt('--report');
  const noAgent = args.includes('--no-agent');
  const [briefPath, dir] = args.filter((a) => !a.startsWith('--'));
  if (!briefPath || !dir) {
    console.error('Usage: node tools/review-look.mjs BRIEF.json PREVIEW_DIR [--report OUT.look.md] [--no-agent]');
    return 2;
  }
  const brief = JSON.parse(fs.readFileSync(briefPath, 'utf8'));
  const run = spawnSync('python3', [path.join(path.dirname(fileURLToPath(import.meta.url)), 'comic-history', 'look_frames.py'), briefPath, dir], { encoding: 'utf8' });
  if (run.status !== 0) { console.error(run.stderr); return 2; }
  const measured = JSON.parse(run.stdout.trim().split('\n').pop());
  const issues = frameChecks(brief, measured);
  const min = loadQualityConfig().qa.minScore;
  let agent = null;
  let agentError = null;
  if (!noAgent && !issues.length) {
    try { agent = await agentReview(brief, measured); } catch (err) { agentError = err.message; }
  }
  const text = report(brief, measured, issues, agent, min) + (agentError ? `\nAgent could not run: ${agentError}\n` : '');
  if (reportPath) fs.writeFileSync(reportPath, text);
  console.log(text);
  if (issues.length) return 1;
  if (agent) return agent.shots.some((s) => s.score < min) || agent.shots.length < brief.habit.shots.length ? 1 : 0;
  return 2;
}

if (process.argv[1] && fileURLToPath(import.meta.url) === path.resolve(process.argv[1])) {
  main(process.argv).then((code) => process.exit(code));
}
