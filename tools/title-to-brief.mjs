#!/usr/bin/env node
// title-to-brief.mjs — writes a full video brief (beats, narration, focus,
// categories, research queries, shot notes) from just a title, using Claude or DeepSeek.
// The result is checked by tools/analyze-brief.mjs; one corrected retry is
// asked for if the analyzer rejects it.
//
// Usage: node tools/title-to-brief.mjs "<title>" [out.json] [--beats N] [--lang vi|en] [--genre history|story|explainer|challenge] [--style N|id] [--no-review]
// --style: a style id, or the number of a suggestion from tools/suggest-style.mjs for the same title
// (its genre is used too when --genre is not given). The brief keeps it as pickedStyle.
// After writing, the retention reviewer (tools/review-script.mjs) reads the brief, fixes the
// weak lines it names and leaves its feedback in <out>.review.md. --no-review or REVIEW=0 skips it.
// Credentials: `ant auth login`, ANTHROPIC_API_KEY or DEEPSEEK_API_KEY (tools/llm.mjs;
// never stored in the repo). OPUSCRAFT_MODEL overrides the model.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { CLAUDE_MODEL, makeClient } from './llm.mjs';
import { narrationLanguage, slugify } from '../src/briefVideoUtils.js';
import { BEAT_ROLES, GENRES, LINKS, SPINE, STORY_TAGS, checkBriefRetention, checkCoherence, loadRetentionRules, promptRules, rulesFor } from './retention-rules.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export { slugify };
export const DEFAULT_MODEL = CLAUDE_MODEL;

function readJson(relative) {
  return JSON.parse(fs.readFileSync(path.join(ROOT, relative), 'utf8'));
}

export function briefVocabulary() {
  const catalog = readJson('shotcraft/catalog.json');
  const library = readJson('shotcraft/library.json');
  return {
    subjects: catalog.subjects,
    archetypes: catalog.archetypes,
    energies: catalog.energies,
    categories: [...new Set(library.styles.map((style) => style.category))].sort(),
  };
}

export function briefSchema(vocab = briefVocabulary(), { genre = 'history' } = {}) {
  const text = { type: 'string' };
  const list = { type: 'array', items: { type: 'string' } };
  const schema = {
    type: 'object',
    additionalProperties: false,
    required: ['premise', 'spine', 'brief', 'beats', 'publish'],
    properties: {
      premise: text,
      spine: {
        type: 'object',
        additionalProperties: false,
        required: SPINE,
        properties: Object.fromEntries(SPINE.map((key) => [key, text])),
      },
      publish: {
        type: 'object',
        additionalProperties: false,
        required: ['title', 'description', 'tags', 'thumbnails'],
        properties: { title: text, description: text, tags: list, thumbnails: list },
      },
      brief: {
        type: 'object',
        additionalProperties: false,
        required: ['subject', 'archetype', 'energy'],
        properties: {
          subject: { type: 'string', enum: vocab.subjects },
          archetype: { type: 'string', enum: vocab.archetypes },
          energy: { type: 'string', enum: vocab.energies },
        },
      },
      beats: {
        type: 'array',
        items: {
          type: 'object',
          additionalProperties: false,
          required: ['role', 'story', 'link', 'title', 'narration', 'focus', 'categories', 'researchQuery', 'imageQuery', 'visualContext'],
          properties: {
            role: { type: 'string', enum: BEAT_ROLES },
            story: { type: 'string', enum: ['none', ...STORY_TAGS] },
            link: {
              type: 'object',
              additionalProperties: false,
              required: ['how', 'why'],
              properties: { how: { type: 'string', enum: ['none', ...LINKS] }, why: text },
            },
            title: text,
            narration: text,
            focus: list,
            categories: { type: 'array', items: { type: 'string', enum: vocab.categories } },
            researchQuery: text,
            imageQuery: text,
            visualContext: {
              type: 'object',
              additionalProperties: false,
              required: ['composition', 'action', 'camera', 'props'],
              properties: { composition: text, action: text, camera: text, props: list },
            },
          },
        },
      },
    },
  };
  if (genre === 'explainer') {
    // docs/explainer.md: the object in hand, named steps, and per beat its step,
    // the question it opens and whether it is the side-by-side test.
    schema.required.push('explainer');
    schema.properties.explainer = {
      type: 'object',
      additionalProperties: false,
      required: ['object', 'steps'],
      properties: { object: text, steps: list },
    };
    const beat = schema.properties.beats.items;
    beat.required.push('step', 'ask', 'test');
    Object.assign(beat.properties, { step: { type: 'integer' }, ask: text, test: { type: 'boolean' } });
  }
  if (genre === 'challenge') {
    // docs/challenge.md: the daily action and the days, and per beat the day it
    // reaches, its milestone (0 for none), the running total ("" for none) and its tone.
    schema.required.push('challenge');
    schema.properties.challenge = {
      type: 'object',
      additionalProperties: false,
      required: ['daily', 'days'],
      properties: { daily: text, days: { type: 'integer' } },
    };
    const beat = schema.properties.beats.items;
    beat.required.push('day', 'milestone', 'total', 'tone');
    Object.assign(beat.properties, {
      day: { type: 'integer' },
      milestone: { type: 'integer' },
      total: text,
      tone: { type: 'string', enum: ['neutral', 'pain', 'mechanism', 'reward'] },
    });
  }
  return schema;
}

export function buildPrompt(title, { beats = 7, language, genre = 'history', rules: allRules = loadRetentionRules() } = {}) {
  const rules = rulesFor(genre, allRules);
  const story = rules.genre === 'story';
  const explainer = rules.genre === 'explainer';
  const challenge = rules.genre === 'challenge';
  const lang = language || narrationLanguage(title);
  const spoken = lang === 'vi' ? 'Vietnamese' : 'English';
  const [minWpm, maxWpm] = rules.narration.wordsPerMinute;
  const wpm = (minWpm + maxWpm) / 2;
  const [minReveal, maxReveal] = rules.beats.revealSeconds;
  const revealWords = `${Math.round((minReveal * wpm) / 60)} to ${Math.round((Math.min(maxReveal, 13) * wpm) / 60)}`;
  return [
    `Write the brief for a ${beats}-beat vertical (9:16) short video titled: "${title}".`,
    '',
    'It plays as one continuous animated film: each beat is one shot built around a single subject and a single action, and the next shot picks up where the last one ended (same place, the camera keeps moving, or a clear cause and effect).',
    '',
    story
      ? 'Genre: story. It is a short piece of fiction built on one strange rule, told like a village tale.'
      : explainer
        ? 'Genre: explainer. It explains how a real everyday object or mechanism works, starting from the object in hand; every fact must be true.'
        : challenge
          ? 'Genre: challenge. It follows one small daily action kept for a number of days, counted day by day to a big total, and checks the promise against real evidence; every fact must be true.'
          : 'Genre: history. It explains a real event, place or border; every fact must be true.',
    '',
    'Follow the house retention rules (docs/retention-rules.md):',
    ...promptRules(allRules, rules.genre),
    '',
    `premise: the video's one rule or paradox as a plain statement of fact, one sentence of at most ${rules.story?.premiseMaxWords || 20} words, in ${spoken}; the hook states it.`,
    '',
    `spine: the whole story in seven short lines in ${spoken}, written before the beats, each 2 to 25 words: who (the one person, group or thing the story follows; named in the first half), wants (what they are after), against (what stands in the way), turn (the twist), change (what is different at the end), question (what the hook makes the viewer ask) and answer (what the last beat says to it). The narration must really say these things, in the same key words.`,
    '',
    `For each beat:`,
    '- link: how the beat follows from what came before: "so" (it happens because of it), "but" (it goes against it) or "then" (only later in time; at most once in the video, never for the twist), and why: one short clause in the narration\'s language that names the earlier thing it follows from. "none" and "" for beat 1 only. If only "then" fits, the beat does not belong: change it or cut it. Never tell the same idea twice, and never bring in a new name in the last beat.',
    `- role: "hook" for beat 1, "payoff" for the last beat, exactly one "twist" between ${rules.twist.at[0] * 100}% and ${rules.twist.at[1] * 100}% of the narration, and "reveal" for the rest.`,
    story
      ? `- story: "proof" for the one early beat (before the twist) that proves the premise with a small concrete example, "human" for the later beat where a person has to live with the consequence, "none" for the rest.`
      : '- story: "none" for every beat (only story briefs use story tags).',
    ...(explainer ? [
      `- step: the number of the step this beat explains (0 for the hook and the payoff), counting up from 1 to ${rules.explainer?.steps?.[1] || 5}; the twist is the last step.`,
      '- ask: the bigger question this beat opens for the next one, ending with "?"; "" for the last beat.',
      '- test: true for the one beat that shows two results side by side for the viewer to guess, false for the rest.',
      '',
      'explainer: object (the everyday object the hook holds up, a few words) and steps (one or two words per step, in order).',
    ] : []),
    ...(challenge ? [
      '- day: the day of the challenge this beat reaches (1 for the hook), never going back.',
      `- milestone: the day this beat marks as a milestone (${rules.challenge?.milestones?.[0] || 2} to ${rules.challenge?.milestones?.[1] || 4} beats, in order, the last one on the final day), 0 for the rest.`,
      '- total: the running total this beat shows (the daily amount times the days, like "1,000,000 steps"), "" for the rest; exactly one beat has it.',
      '- tone: neutral, pain (what is hard), mechanism (why it works) or reward (the payoff); the captions take its colour.',
      '',
      'challenge: daily (the small daily action, a few words with its number) and days (how many days it runs).',
    ] : []),
    `- title: the on-screen headline, at most 6 words, in ${spoken}; lead with the beat's key number when it has one.`,
    `- narration: what the voice says, in ${spoken}, in short plain spoken sentences. The hook is 8 to 16 words and opens with the premise (as a paradox, a question or a flat statement of the rule); each reveal or twist is ${revealWords} words; ${story
      ? `the payoff ends on one short emotional line, at most ${rules.story?.closingMaxWords || 12} words, that recasts the opening.`
      : `the payoff ends on a punchline whose last sentence, at most ${rules.story?.closingMaxWords || 12} words, repeats a key word of the hook, so the video loops back to its start.`} Together the narration tells the whole story from start to finish.`,
    '- focus: 2 or 3 short keywords for the beat.',
    '- categories: 1 to 3 motion categories from the allowed list; the first beat includes "opening" and the last includes "outro".',
    '- researchQuery and imageQuery: short English search phrases that find a matching Wikipedia article and a Wikimedia Commons image.',
    '- visualContext: composition (what fills the vertical frame), action (what moves during the shot, with a visible change every few seconds), camera (how the camera moves through the whole shot) and props (the concrete objects to build), all in English.',
    '',
    story
      ? 'Real everyday objects, games and customs may appear; the rule and the characters are invented. Do not use real people, and do not cite or invent sources or URLs.'
      : 'Only state facts that are well established. Use dates, names and numbers only where you are sure of them, and leave a detail out rather than guess. Do not cite or invent sources or URLs.',
    '',
    'Pick the brief subject, archetype and energy that fit the story.',
    '',
    `publish: the kit for posting it, in ${spoken}: a title, a two-sentence description, 5 to 8 tags, and exactly 3 thumbnail texts of 2 to 4 words each (for the hook, the twist and the payoff) that add something the title does not say.`,
  ].join('\n');
}

// Turns the model's JSON into a script the analyzer accepts.
export function toScript(title, generated, { genre = 'history' } = {}) {
  const name = slugify(title);
  const beats = generated.beats.map((beat, index) => ({
    id: `${String(index + 1).padStart(2, '0')}-${slugify(beat.title).slice(0, 32)}`,
    ...(beat.role ? { role: beat.role } : {}),
    ...(STORY_TAGS.includes(beat.story) ? { story: beat.story } : {}),
    ...(LINKS.includes(beat.link?.how) ? { link: { how: beat.link.how, why: String(beat.link.why || '').trim() } } : {}),
    ...(Number.isInteger(beat.step) && beat.step > 0 ? { step: beat.step } : {}),
    ...(beat.ask && String(beat.ask).trim() ? { ask: String(beat.ask).trim() } : {}),
    ...(beat.test === true ? { test: true } : {}),
    ...(Number.isInteger(beat.day) && beat.day > 0 ? { day: beat.day } : {}),
    ...(Number.isInteger(beat.milestone) && beat.milestone > 0 ? { milestone: beat.milestone } : {}),
    ...(beat.total && String(beat.total).trim() ? { total: String(beat.total).trim() } : {}),
    ...(['pain', 'mechanism', 'reward'].includes(beat.tone) ? { tone: beat.tone } : {}),
    title: beat.title.trim(),
    narration: beat.narration.trim(),
    focus: beat.focus.slice(0, 4),
    categories: [...new Set(beat.categories)].slice(0, 3),
    researchQuery: beat.researchQuery,
    imageQuery: beat.imageQuery,
    visualContext: beat.visualContext,
  }));
  return {
    name,
    title,
    genre: GENRES.includes(genre) ? genre : 'history',
    ...(generated.premise ? { premise: generated.premise.trim() } : {}),
    ...(generated.spine ? { spine: Object.fromEntries(SPINE.map((key) => [key, String(generated.spine[key] || '').trim()])) } : {}),
    ...(generated.explainer ? { explainer: { object: generated.explainer.object.trim(), steps: generated.explainer.steps.map((step) => step.trim()) } } : {}),
    ...(generated.challenge ? { challenge: { daily: generated.challenge.daily.trim(), days: generated.challenge.days } } : {}),
    brief: { ...generated.brief, rhythm: 'vo', shot: 4, format: '9:16', vertical: true },
    beats,
    ...(generated.publish ? {
      publish: {
        title: generated.publish.title.trim(),
        description: generated.publish.description.trim(),
        tags: generated.publish.tags.map((tag) => tag.trim()).filter(Boolean).slice(0, 12),
        thumbnails: generated.publish.thumbnails.slice(0, 3).map((text) => ({ text: text.trim() })),
      },
    } : {}),
  };
}

export function validateScript(script) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'opuscraft-brief-'));
  try {
    const scriptPath = path.join(dir, 'script.json');
    fs.writeFileSync(scriptPath, JSON.stringify(script));
    const result = spawnSync(process.execPath, [path.join(ROOT, 'tools', 'analyze-brief.mjs'), scriptPath, path.join(dir, 'selection.json')],
      { encoding: 'utf8' });
    return result.status === 0 ? null : (result.stderr || result.stdout || 'analyzer failed').trim().split('\n').slice(-6).join('\n');
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
}

function responseText(message) {
  if (message.stop_reason === 'refusal') {
    const why = message.stop_details?.explanation || message.stop_details?.category || 'no reason given';
    throw new Error(`The model declined to write this brief (${why}).`);
  }
  if (message.stop_reason === 'max_tokens') throw new Error('The brief was cut off at the token limit.');
  return message.content.filter((block) => block.type === 'text').map((block) => block.text).join('');
}

export async function generateBrief(title, { client, model = DEFAULT_MODEL, beats = 7, language, genre = 'history', log = console.error } = {}) {
  if (!GENRES.includes(genre)) throw new Error(`Unknown genre "${genre}"; use ${GENRES.join(' or ')}.`);
  if (genre === "habit") throw new Error("Habit briefs are written by hand as shot lists (docs/habit.md, examples/comic-history/brisk-walk-11-min-100-days.json).");
  if (!title || !String(title).trim()) throw new Error('A title is required.');
  client ||= await makeClient({ task: 'title-to-brief' });
  const schema = briefSchema(briefVocabulary(), { genre });
  const prompt = buildPrompt(title, { beats, language, genre });
  let messages = [{ role: 'user', content: prompt }];
  let lastError = '';
  for (let attempt = 1; attempt <= 2; attempt += 1) {
    const message = await client.beta.messages.stream({
      model,
      max_tokens: 32000,
      betas: ['server-side-fallback-2026-07-01'],
      fallbacks: 'default',
      output_config: { effort: 'high', format: { type: 'json_schema', schema } },
      system: genre === 'story'
        ? 'You write briefs for short animated fiction stories. Your output is read by a rendering pipeline.'
        : 'You write briefs for short, accurate explainer videos. Your output is read by a rendering pipeline.',
      messages,
    }).finalMessage();
    const text = responseText(message);
    let generated;
    try {
      generated = JSON.parse(text);
    } catch {
      lastError = 'The reply was not valid JSON.';
    }
    if (generated) {
      if (!Array.isArray(generated.beats) || generated.beats.length < 3) {
        lastError = `Expected about ${beats} beats, got ${generated.beats?.length ?? 0}.`;
      } else {
        const script = toScript(title, generated, { genre });
        lastError = validateScript(script) || [...checkBriefRetention(script), ...checkCoherence(script)].join('\n');
        if (!lastError) return script;
      }
    }
    log(`[brief] attempt ${attempt} rejected: ${lastError}`);
    // A fresh request (not a replayed assistant turn), so no thinking blocks need to be carried over.
    messages = [{
      role: 'user',
      content: `${prompt}\n\nA previous attempt was rejected by the pipeline:\n${lastError}\n\nThat attempt was:\n${text.slice(0, 20000)}\n\nWrite the corrected brief.`,
    }];
  }
  throw new Error(`Could not get a valid brief: ${lastError}`);
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2);
  const flag = (name) => {
    const i = args.indexOf(name);
    if (i === -1) return undefined;
    const [, value] = args.splice(i, 2);
    return value;
  };
  const beats = Number(flag('--beats') || 7);
  const language = flag('--lang');
  const style = flag('--style');
  const genreFlag = flag('--genre') || process.env.GENRE;
  const noReview = args.includes('--no-review') || process.env.REVIEW === '0';
  if (args.includes('--no-review')) args.splice(args.indexOf('--no-review'), 1);
  const [title, outArg] = args;
  if (!title) {
    console.error('Usage: node tools/title-to-brief.mjs "<title>" [out.json] [--beats N] [--lang vi|en] [--genre history|story|explainer|challenge] [--style N|id] [--no-review]');
    process.exit(1);
  }
  // Checked before any AI call, so a typo in --style costs nothing.
  let pickedStyle;
  let genre = genreFlag || 'history';
  if (style !== undefined) {
    try {
      const { readSuggestions, resolvePick } = await import('./suggest-style.mjs');
      pickedStyle = resolvePick(style, title);
      genre = genreFlag || readSuggestions(title)?.genre || genre;
      console.error(`[brief] style: ${pickedStyle}, genre: ${genre}`);
    } catch (error) {
      console.error(`[brief] ${error.message}`);
      process.exit(1);
    }
  }
  const out = outArg || path.join('out', 'briefs', `${slugify(title)}.json`);
  const model = process.env.OPUSCRAFT_MODEL || DEFAULT_MODEL;
  generateBrief(title, { beats, language, genre, model })
    .then(async (generated) => {
      let script = generated;
      if (!noReview) {
        try {
          const { reviewLoop, reviewReport } = await import('./review-script.mjs');
          const result = await reviewLoop(script, { model, rounds: Number(process.env.REVIEW_ROUNDS || 2), lang: process.env.REVIEW_LANG || 'vi' });
          script = result.script;
          fs.mkdirSync(path.dirname(out), { recursive: true });
          fs.writeFileSync(out.replace(/\.json$/, '') + '.review.md', reviewReport(result, { name: script.name }));
          if (!result.pass) console.error(`[brief] the reviewer still has notes; see ${out.replace(/\.json$/, '')}.review.md`);
        } catch (error) {
          console.error(`[brief] review skipped: ${error.message}`);
        }
      }
      if (pickedStyle) script = { ...script, pickedStyle };
      fs.mkdirSync(path.dirname(out), { recursive: true });
      fs.writeFileSync(out, `${JSON.stringify(script, null, 2)}\n`);
      console.log(out);
    })
    .catch((error) => {
      console.error(`[brief] ${error.message}`);
      process.exit(1);
    });
}
