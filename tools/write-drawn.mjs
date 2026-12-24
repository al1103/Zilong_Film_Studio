#!/usr/bin/env node
// write-drawn.mjs — từ một đề tài và một nguồn đọc được tới brief phim vẽ đã qua cổng, chạy được bằng DeepSeek.
// Model chỉ viết "story" (lời kể, ai, ở đâu, chuyện gì); code dàn cảnh (tools/stage-brief.mjs), rồi cổng kiểm cốt
// truyện, sân khấu, số và tên so với nguồn. Trượt thì trả lỗi cho model sửa, tối đa 3 lần; vẫn trượt thì dừng.
//
//   node tools/write-drawn.mjs "<title>" --article "London Beer Flood"     (đọc bài Wikipedia tiếng Anh)
//   node tools/write-drawn.mjs "<title>" --source nguon.txt --url https://...
//        [--out out/briefs/ten.json]
//
// Key: DEEPSEEK_API_KEY hoặc đăng nhập Claude (tools/llm.mjs); không lưu trong repo.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { CLAUDE_MODEL, makeClient } from './llm.mjs';
import { EFFECTS, MOODS, OUTFIT_YEARS, PLACES, SETTING_YEARS, SHOWS, missingSet, stageBrief, stagedProblems, tidyStory } from './stage-brief.mjs';
import { BEAT_ROLES, LINKS, SPINE, loadRetentionRules, promptRules } from './retention-rules.mjs';
import { slugify } from '../src/briefVideoUtils.js';
import { loadOriginality, recentlyUsed, wornOpeners } from './sameness.mjs';

const text = { type: 'string' };
const obj = (properties) => ({ type: 'object', additionalProperties: false, required: Object.keys(properties), properties });
const list = (items) => ({ type: 'array', items });
const pick = (values) => ({ type: 'string', enum: values });

export function storySchema(rules = loadRetentionRules()) {
  return obj({
    title: text,
    premise: text,
    shape: pick(Object.keys(rules.shapes || {})),
    spine: obj(Object.fromEntries(SPINE.map((key) => [key, text]))),
    year: { type: 'integer' },
    place: text,
    when: text,
    setting: pick(['', ...Object.keys(SETTING_YEARS)]),
    cast: list(obj({ id: text, name: text, role: text, outfit: pick(Object.keys(OUTFIT_YEARS)), look: pick(['adult', 'old', 'child']) })),
    beats: list(obj({
      role: pick(BEAT_ROLES),
      link: obj({ how: pick(['none', ...LINKS]), why: text }),
      ask: text,
      title: text,
      narration: text,
      place: pick(Object.keys(PLACES)),
      who: list(text),
      mood: pick(MOODS),
      effect: pick(EFFECTS),
      show: list(obj({ kind: pick(SHOWS), text, who: text, value: { type: 'number' }, prefix: text, suffix: text, sub: text })),
    })),
    missing: list(text),
    publish: obj({ title: text, description: text, tags: list(text), thumbnails: list(obj({ text })) }),
  });
}

// Said up front so the first draft passes: openings the channel has worn out, and lines that fit any video.
function freshRules(rules) {
  const config = loadOriginality();
  const worn = wornOpeners(undefined, rules, config);
  const used = recentlyUsed(undefined, config);
  return [
    ...(used.shape.length ? [`- Do not use shape ${used.shape.join(' or ')}: the last films did.`] : []),
    ...(used.setting.length ? [`- Do not use setting ${used.setting.join(' or ')}: the last film did.`] : []),
    ...(worn.length ? [`- The first sentence must not start with: ${worn.map((w) => `"${w}"`).join(', ')} (too many earlier films do).`] : []),
    ...(config.stockPhrases?.length ? [`- Never use a line that fits any video, such as: ${config.stockPhrases.filter((p) => !/[^\x20-\x7e]/.test(p)).join('; ')}.`] : []),
  ];
}

export function storyPrompt(title, source, rules = loadRetentionRules()) {
  return [
    // Everything that is the same for every film comes first: DeepSeek bills a repeated opening at a fraction.
    'Write the story of a 45 to 60 second vertical history film, in English, about the title and SOURCE at the end. You write only the story; code draws it.',
    'Every date, number, name and event must be in the SOURCE below. If it is not there, leave it out. Do not add up or convert numbers yourself.',
    '',
    'Follow these rules:',
    ...promptRules(rules, 'history'),
    ...freshRules(rules),
    '',
    '- year: the year the story happens; when: how the source dates it ("1814", "about 390 BC", "11th century"), shown on screen.',
    '- A number of 1,000 or more needs an everyday comparison with no digits in the same line ("enough to fill a stadium"), or leave the number out.',
    '- 6 to 8 beats, 110 to 160 words of narration in all. Beat 1 is role "hook" (first sentence at most 10 words), the last is "payoff", exactly one "twist" after the middle. No beat over 30 words.',
    '- link: "none" and "" for beat 1; after that "so" or "but" and why, one clause that repeats a key word of the earlier thing it follows from.',
    '- spine: eight short lines; the narration says them in the same key words.',
    `- place: where the beat is drawn (${Object.keys(PLACES).join(', ')}). "brewery" has a giant beer vat. Buildings, ships and tents need "setting".`,
    `- setting: the researched style for that time, or "": ${Object.entries(SETTING_YEARS).map(([k, [a, b]]) => `${k} (${a}..${b})`).join(', ')}.`,
    `- cast: 2 to 6 people with short ids. outfit by year: ${Object.entries(OUTFIT_YEARS).map(([k, [a, b]]) => `${k} (${a}..${b})`).join(', ')}.`,
    '- who: ids of at most 3 people seen in the beat; [] for a shot of the disaster alone.',
    '- Monks wear monk-benedictine, townspeople townsman-/townswoman-, Roman citizens and priests roman-civilian: never put them in armour.',
    '- effect: "geese" draws a flock on screen (alarmed in the twist or when mood is "shock"), "fire" burns the buildings behind, "fly" puts the first person in "who" on wings in the air (use place field or walls), "fall" drops them to the ground.',
    `- effect: what physically happens (${EFFECTS.join(', ')}). Use it in the beat where it happens.`,
    '- show: 1 to 3 things that pop up while the line is said, in the order they are said. kind "stamp" (a short label, at most 22 letters), "says" (a speech bubble, at most 16 letters, "who" = the speaker), "number" (value from the source, sub = what it counts), "clock" (text like 4:30, only if the source gives the time), "letter" (a written note, text = a few words), "calendar". Use "" and 0 for fields a kind does not need. At least two beats show a number, clock, letter or calendar.',
    '- missing: everything the story cannot be told without that the lists above cannot draw (an animal, a kind of dress such as a monk\'s habit, a machine, wings, an action such as flying). [] only if the picture can really show the story. Never leave something out to get through.',
    '- publish: title, a two-sentence description, 5 to 8 tags, 3 thumbnail texts of 2 to 4 words.',
    '',
    `TITLE: ${title}`,
    'SOURCE:',
    String(source).slice(0, 24000),
  ].join('\n');
}

export async function fetchArticle(name, fetchImpl = fetch) {
  const url = new URL('https://en.wikipedia.org/w/api.php');
  for (const [k, v] of Object.entries({ action: 'query', prop: 'extracts', explaintext: '1', redirects: '1', titles: name, format: 'json' })) url.searchParams.set(k, v);
  const response = await fetchImpl(url, { headers: { 'User-Agent': 'Opuscraft/0.1 (local video research)' } });
  if (!response.ok) throw new Error(`Wikipedia answered ${response.status}`);
  const page = Object.values((await response.json()).query?.pages || {})[0];
  if (!page?.extract) throw new Error(`No Wikipedia article "${name}"`);
  return { text: page.extract, url: `https://en.wikipedia.org/wiki/${encodeURIComponent(page.title.replace(/ /g, '_'))}` };
}

export async function writeDrawn(title, source, { client, model = CLAUDE_MODEL, sourceUrl, tries = 3, unlike, log = console.error } = {}) {
  client ||= await makeClient({ task: 'title-to-brief' });
  const prompt = storyPrompt(title, source) + (unlike ? `\n\nAnother writer already followed "${unlike.spine.who}" as a "${unlike.shape}", opening on: "${unlike.beats[0].narration}". Find a different way into the same true events: another person or moment, another question, another shape.` : '');
  let content = prompt;
  let problems = [];
  const used = [];
  for (let attempt = 1; attempt <= tries; attempt += 1) {
    const started = Date.now();
    const message = await client.beta.messages.stream({
      model,
      max_tokens: 16000,
      output_config: { effort: 'high', format: { type: 'json_schema', schema: storySchema() } },
      system: 'You write short, accurate history films. A program reads your JSON and draws it.',
      messages: [{ role: 'user', content }],
    }).finalMessage();
    const u = message.usage || {};
    used.push({ input: u.input_tokens || 0, cached: u.cache_read_input_tokens || 0, output: u.output_tokens || 0, seconds: Math.round((Date.now() - started) / 100) / 10 });
    log(`[drawn] attempt ${attempt}: ${used.at(-1).input} input + ${used.at(-1).cached} cached, ${used.at(-1).output} output tokens, ${used.at(-1).seconds}s`);
    if (message.stop_reason === 'refusal') throw new Error('The model declined to write this story.');
    const reply = message.content.filter((b) => b.type === 'text').map((b) => b.text).join('');
    let story;
    try {
      story = JSON.parse(reply);
    } catch {
      problems = ['The reply was not valid JSON.'];
    }
    if (story) {
      story.name = slugify(title);
      story.sources = sourceUrl ? [sourceUrl] : [];
      story.beats = (story.beats || []).map((b) => ({ ...b, link: b.link?.how === 'none' ? undefined : b.link }));
      const lacking = (story.missing || []).filter(Boolean);
      const stuck = lacking.length ? `The drawings cannot show this story yet: ${lacking.join(', ')}. Draw these first, or pick another topic.` : missingSet(story);
      if (stuck) throw new Error(stuck);                  // stop here: asking again only spends tokens
      const tidy = tidyStory(story);
      for (const note of tidy.fixed) log(`[drawn] put right by code: ${note}`);
      const staged = stageBrief(tidy.story);
      problems = staged.brief ? stagedProblems(staged.brief, source) : staged.problems;
      if (!problems.length) return { story: tidy.story, brief: staged.brief, attempts: attempt, used };
    }
    log(`[drawn] attempt ${attempt} rejected:\n${problems.map((p) => `  - ${p}`).join('\n')}`);
    content = `${prompt}\n\nYour last story was rejected:\n${problems.map((p) => `- ${p}`).join('\n')}\n\nIt was:\n${reply.slice(0, 20000)}\n\nWrite the corrected story.`;
  }
  throw new Error(`No story passed the gates after ${tries} tries:\n${problems.join('\n')}`);
}

// Two whole stories from two ways in, then a reader who sees only the words chooses (duel in review-script.mjs).
// DUEL=0 writes one. A second story that fails its gates, or a choice that cannot be made, keeps the first.
export async function writeDrawnTwice(title, source, { client, reviewClient, both = true, log = console.error, ...rest } = {}) {
  const first = await writeDrawn(title, source, { client, log, ...rest });
  if (!both) return first;
  try {
    const { duel } = await import('./review-script.mjs');
    const second = await writeDrawn(title, source, { client, log, ...rest, unlike: first.story });
    const vote = await duel(first.brief, second.brief, { client: reviewClient, model: rest.model });
    log(`[drawn] blind choice: ${vote.winner === null ? 'split, keeping the first' : `the ${vote.winner ? 'second' : 'first'} (${vote.why})`}`);
    return vote.winner ? second : first;
  } catch (error) {
    log(`[drawn] kept the first story: ${error.message}`);
    return first;
  }
}

export function factsFile(brief, sourceUrl) {
  return `${[
    `# ${brief.title}: facts`, '',
    'The story was written by a model from the source below. Code checked that its numbers and names stand in that source;',
    'it cannot check what a sentence claims about them, so read these lines against the source before publishing.', '',
    ...(sourceUrl ? ['Sources read:', `- ${sourceUrl}`, ''] : []),
    'Claims on screen and in the captions:',
    ...brief.beats.map((b) => `- ${b.narration}`),
  ].join('\n')}\n`;
}

async function main(argv) {
  const args = argv.slice(2);
  const opt = (name) => { const i = args.indexOf(name); return i >= 0 ? args.splice(i, 2)[1] : undefined; };
  const article = opt('--article');
  const file = opt('--source');
  let url = opt('--url');
  const outArg = opt('--out');
  const [title] = args;
  if (!title || (!article && !(file && url))) {      // the film's description names where its facts come from
    console.error('Dùng: node tools/write-drawn.mjs "<title>" (--article "Tên bài Wikipedia" | --source nguon.txt --url https://...) [--out ten.json]');
    return 2;
  }
  let source;
  if (article) ({ text: source, url } = await fetchArticle(article));
  else source = fs.readFileSync(file, 'utf8');
  const { story, brief } = await writeDrawnTwice(title, source, { sourceUrl: url, model: process.env.OPUSCRAFT_MODEL || CLAUDE_MODEL, both: process.env.DUEL !== '0' });
  const out = outArg || path.join('out', 'briefs', `${brief.name}.json`);
  const base = out.replace(/\.json$/, '');
  fs.mkdirSync(path.dirname(out), { recursive: true });
  fs.writeFileSync(out, `${JSON.stringify(brief, null, 1)}\n`);
  fs.writeFileSync(`${base}.story.json`, `${JSON.stringify(story, null, 1)}\n`);
  fs.writeFileSync(`${base}.facts.md`, factsFile(brief, url));
  console.log(out);
  // REVIEW=0: a rewrite after this point would skip the source check.
  console.error(`[drawn] đạt. Dựng: REVIEW=0 bash make-comic.sh ${out}`);
  return 0;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main(process.argv).then((code) => { process.exitCode = code; }).catch((error) => { console.error(`[drawn] ${error.message}`); process.exitCode = 1; });
}
