import assert from 'node:assert/strict';
import fs from 'node:fs';
import { test } from 'node:test';
import { AREAS, applyPatches, buildColdPrompt, buildReviewPrompt, buildRevisePrompt, needsNewStory, openingWindows, pipelineChecks, reviewLoop, reviewReport, reviewScript, scriptForReview } from '../tools/review-script.mjs';

const cannae = JSON.parse(fs.readFileSync(new URL('../examples/comic-history/cannae.json', import.meta.url), 'utf8'));

function fakeClient(replies) {
  const calls = [];
  return {
    calls,
    beta: {
      messages: {
        stream(body) {
          calls.push(structuredClone(body));
          const reply = replies.shift();
          return { finalMessage: async () => ({ stop_reason: 'end_turn', content: [{ type: 'text', text: JSON.stringify(reply) }] }) };
        },
      },
    },
  };
}

const scores = (value, low = {}) => Object.fromEntries(AREAS.map((area) => [area, low[area] ?? value]));
const weak = {
  verdict: 'revise',
  scores: scores(9, { hook: 5, ending: 6 }),
  dropOff: { beat: 1, why: 'The first line explains before it surprises.' },
  fixes: [
    { beat: 1, field: 'narration', index: 0, problem: 'Câu mở giải thích trước khi gây tò mò.', fix: 'Rome brought twice the men. Rome lost them all in one afternoon.' },
    { beat: 0, field: 'hook', index: 0, problem: 'Thẻ hook không nói ai thắng.', fix: 'Half the army. Won.' },
    { beat: 3, field: 'events', index: 0, problem: 'Bản đồ đứng yên 6 giây.', fix: 'Cho cánh kỵ binh vòng ra sau ở giây 2.' },
  ],
};
const stays = { who: 'Hannibal', trouble: 'half the men', stay5: true, why5: 'Muốn biết.', stay12: true, why12: 'Vẫn chờ.', ending: 'Anh ta thua.' };
const strong = { verdict: 'pass', scores: scores(9), dropOff: { beat: 5, why: 'Fine.' }, fixes: [] };

test('the Cannae example passes the pipeline checks the reviewer starts from', () => {
  assert.deepEqual(pipelineChecks(cannae), []);
});

test('the review prompt carries the genre rules, the areas and the beats, and asks for exact spots', () => {
  const prompt = buildReviewPrompt(cannae, { checks: ['Beat 3 is too long.'] });
  assert.match(prompt, /"history" genre/);
  assert.match(prompt, /Frame 0/);
  for (const area of AREAS) assert.match(prompt, new RegExp(`- ${area}:`));
  assert.match(prompt, /Beat 3 is too long\./);
  assert.match(prompt, /Do not invent numbers/);
  assert.match(prompt, /in Vietnamese/);
  const view = scriptForReview(cannae);
  assert.equal(view.beats.length, cannae.beats.length);
  assert.equal(view.beats[0].beat, 1);
  assert.equal(view.hookCard, 'Outnumbered. Still won.');
  assert.ok(view.beats[1].startsAt > 0);
});

test('reviewScript calls Claude with structured output and decides the verdict itself', async () => {
  const client = fakeClient([stays, { ...weak, verdict: 'pass' }]);
  const review = await reviewScript(cannae, { client });
  const [, body] = client.calls;
  assert.equal(body.model, 'claude-opus-5-5');
  assert.equal(body.output_config.format.type, 'json_schema');
  assert.equal(body.fallbacks, 'default');
  assert.equal(review.pass, false, 'scores under 8 fail even when the model says pass');
  assert.deepEqual(review.low, ['hook', 'ending']);
  assert.equal(review.fixes.length, 3);
});

test('applyPatches changes only the named text and skips the rest', () => {
  const { script, applied, skipped } = applyPatches(cannae, [
    { beat: 1, field: 'narration', index: 0, value: 'New first line.' },
    { beat: 0, field: 'hook', index: 0, value: 'Half the army. Won.' },
    { beat: 0, field: 'thumbnail', index: 1, value: 'TRAPPED' },
    { beat: 99, field: 'narration', index: 0, value: 'nowhere' },
    { beat: 2, field: 'events', index: 0, value: 'move' },
    { beat: 2, field: 'title', index: 0, value: '' },
  ]);
  assert.equal(script.beats[0].narration, 'New first line.');
  assert.equal(script.comic.hook.text, 'Half the army. Won.');
  assert.deepEqual(script.beats[0].events, cannae.beats[0].events);
  assert.deepEqual(applied, ['beat 1 narration', 'hook card', 'thumbnail 2']);
  assert.equal(skipped.length, 3);
  assert.notEqual(cannae.beats[0].narration, 'New first line.', 'the original is not touched');
  const thumb = script.publish.thumbnails[1];
  assert.equal(typeof thumb === 'object' ? thumb.text : thumb, 'TRAPPED');
});

test('reviewLoop: review, rewrite the weak spots, review again until it passes', async () => {
  const client = fakeClient([
    stays,
    weak,
    { patches: [{ beat: 1, field: 'narration', index: 0, value: 'Rome brought twice the men. Rome lost them all in one afternoon.' }, { beat: 0, field: 'hook', index: 0, value: 'Half the army. Won.' }] },
    stays,
    strong,
  ]);
  const result = await reviewLoop(cannae, { client, log: () => {} });
  assert.equal(result.pass, true);
  assert.equal(result.reviews.length, 2);
  assert.equal(result.script.beats[0].narration, 'Rome brought twice the men. Rome lost them all in one afternoon.');
  assert.equal(result.script.comic.hook.text, 'Half the army. Won.');
  assert.match(client.calls[2].messages[0].content, /beat 1, narration/);
  assert.doesNotMatch(client.calls[2].messages[0].content, /beat 3, events/, 'picture notes are not sent to the writer');

  const report = reviewReport(result, { name: 'cannae' });
  assert.match(report, /Kết quả: \*\*đạt\*\* sau 2 lượt/);
  assert.match(report, /Beat 1, lời đọc:/);
  assert.match(report, /Người xem dễ bỏ đi nhất ở beat 1/);
  assert.match(report, /Đã sửa: beat 1 narration, hook card/);
});

test('reviewLoop keeps the earlier version when a rewrite breaks a pipeline check', async () => {
  const longHook = 'This is a very long first sentence that goes on and on and never gets to the point at all.';
  const client = fakeClient([stays, weak, { patches: [{ beat: 1, field: 'narration', index: 0, value: longHook }] }]);
  const result = await reviewLoop(cannae, { client, log: () => {} });
  assert.equal(result.pass, false);
  assert.equal(result.script.beats[0].narration, cannae.beats[0].narration);
  assert.match(reviewReport(result), /Cần sửa tay \(phần hình\)/);
});

test('without --fix the loop only reviews, and a refusal is an error', async () => {
  const client = fakeClient([stays, weak]);
  const result = await reviewLoop(cannae, { client, fix: false, log: () => {} });
  assert.equal(client.calls.length, 2);
  assert.equal(result.pass, false);
  const refusing = { beta: { messages: { stream: () => ({ finalMessage: async () => ({ stop_reason: 'refusal', stop_details: { category: 'test' }, content: [] }) }) } } };
  await assert.rejects(reviewScript(cannae, { client: refusing }), /declined/);
  assert.match(buildRevisePrompt(cannae, weak), /change nothing else/i);
});

test('coherence is scored like the other areas and the weakest link reaches the report', async () => {
  const loose = { ...strong, scores: scores(9, { coherence: 6 }), weakLink: { beat: 4, why: 'Không rõ vì sao họ vượt sông.' } };
  const review = await reviewScript(cannae, { client: fakeClient([stays, loose]) });
  assert.equal(review.pass, false);
  assert.deepEqual(review.low, ['coherence']);
  assert.match(reviewReport({ reviews: [review], pass: false }), /Chỗ nối yếu nhất trong truyện là beat 4: Không rõ/);
  assert.match(pipelineChecks({ ...cannae, name: 'new-video' }).join(' '), /xương sống/);
});

test('the cold read gets twelve seconds of words and picture, and nothing that explains them', () => {
  const zanzibar = JSON.parse(fs.readFileSync(new URL('../examples/comic-history/zanzibar-38-minutes.json', import.meta.url), 'utf8'));
  const [five, twelve] = openingWindows(zanzibar);
  assert.match(five, /shortest war in history/);
  assert.match(five, /a map/);
  assert.match(twelve, /Zanzibar, an island off East Africa/);
  const prompt = buildColdPrompt(zanzibar);
  for (const leak of [zanzibar.publish.title, 'Khalid', 'royal yacht']) assert.ok(!prompt.includes(leak), leak);
  const habit = JSON.parse(fs.readFileSync(new URL('../examples/story-drafts/stairs-one-sentence-100-days.json', import.meta.url), 'utf8'));
  assert.match(openingWindows(habit)[0], /\[on screen\] TALK AFTER 5 FLOORS\?/);
});

test('a stranger who swipes, or who guesses the ending, fails a script with perfect scores', async () => {
  const swiped = await reviewScript(cannae, { client: fakeClient([{ ...stays, stay12: false, why12: 'Chỉ là bản đồ.' }, strong]) });
  assert.equal(swiped.pass, false);
  assert.ok(needsNewStory(swiped));
  assert.match(reviewReport({ reviews: [swiped], pass: false }), /Giây 12: LƯỚT ĐI\. Chỉ là bản đồ\./);
  const guessed = await reviewScript(cannae, { client: fakeClient([stays, { ...strong, guessed: true }]) });
  assert.equal(guessed.pass, false);
  const wording = await reviewScript(cannae, { client: fakeClient([stays, { ...strong, scores: scores(9, { clarity: 6 }) }]) });
  assert.equal(needsNewStory(wording), false, 'an unclear line is fixed, not a new story');
  assert.match(buildReviewPrompt(cannae, { cold: { ...stays, stay5: false }, real: ['OUR NUMBERS'] }), /At 5 s SWIPED[\s\S]*OUR NUMBERS/);
});
