import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { suggestUpgrades, toMarkdown, CATALOG } from '../tools/suggest-upgrades.mjs';

const body = JSON.parse(fs.readFileSync(new URL('../examples/comic-history/body-change-100-days.json', import.meta.url)));

test('the 18/12 upgrades count as used in the 100-day example, the rest are suggested', () => {
  const res = suggestUpgrades(body);
  for (const id of ['steps', 'countdown', 'split-end', 'spark', 'sky', 'breath', 'beat-drop', 'ghost']) assert.ok(res.used.includes(id), id);
  assert.ok(res.suggestions.length >= 3 && res.suggestions.length <= 5);
  assert.ok(res.suggestions.every((u) => !res.used.includes(u.id)));
});

test('only free upgrades are picked without asking; new art never is', () => {
  const b = structuredClone(body);
  b.habit.upgrades = { steps: false };
  const res = suggestUpgrades(b, { max: CATALOG.length });
  assert.equal(res.suggestions.find((u) => u.id === 'steps').pick, true);
  assert.equal(res.suggestions.find((u) => u.id === 'new-character').pick, false);
  assert.equal(res.suggestions.find((u) => u.id === 'freeze').pick, false);
  assert.match(toMarkdown(res), /## Gợi ý nâng cấp[\s\S]*không đẩy video/);
});
