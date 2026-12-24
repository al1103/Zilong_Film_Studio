import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { stageBrief, stagedProblems } from '../tools/stage-brief.mjs';
import { checkReaders, loadRetentionRules } from '../tools/retention-rules.mjs';

const dir = new URL('../examples/drawn-stories/', import.meta.url);

test('every saved drawn story still stages into a brief that passes the gates', () => {
  const files = fs.readdirSync(dir).filter((f) => f.endsWith('.story.json'));
  assert.equal(files.length, 4);
  for (const file of files) {
    const { brief, problems } = stageBrief(JSON.parse(fs.readFileSync(new URL(file, dir), 'utf8')));
    assert.deepEqual(problems, [], file);
    assert.deepEqual(stagedProblems(brief), [], file);
    assert.ok(fs.existsSync(new URL(file.replace('.story.json', '.facts.md'), dir)), `${file} has its facts`);
  }
});

test('a date opening a sentence and two beats in a row on So or But are sent back', () => {
  const readers = loadRetentionRules().hold.readers;
  const brief = (...lines) => ({ name: 'new-video', genre: 'history', beats: lines.map((narration) => ({ narration })) });
  assert.match(checkReaders(brief('A man waits.', 'In 390 BCE, the Gauls win.'), readers).join('\n'), /ngày tháng/);
  assert.match(checkReaders(brief('A man waits.', 'So on this Monday in 1814, he runs.'), readers).join('\n'), /ngày tháng/);
  assert.match(checkReaders(brief('A man waits.', 'But the door shuts.', 'So he knocks.'), readers).join('\n'), /liền nhau/);
  assert.deepEqual(checkReaders(brief('A man waits.', 'The bakery burned in the night.', 'But the wind turns.', 'He runs.'), readers), []);
});
