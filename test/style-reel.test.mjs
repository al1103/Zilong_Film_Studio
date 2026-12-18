import test from 'node:test';
import assert from 'node:assert/strict';
import { allStyles, selectStyles, shardStyles, groupParts, partSrt, clipName } from '../tools/style-reel/reel.mjs';

test('style reel covers all 99 Lemo styles once, in a fixed order', () => {
  const styles = allStyles();
  assert.equal(styles.length, 99);
  assert.equal(new Set(styles.map((s) => s.id)).size, 99);
  assert.deepEqual(styles.map((s) => s.n), styles.map((_, i) => i + 1));
});

test('shards split the styles with nothing lost or repeated', () => {
  const shards = shardStyles(allStyles(), 12);
  assert.equal(shards.length, 12);
  const ids = shards.flat().map((s) => s.id).sort();
  assert.deepEqual(ids, allStyles().map((s) => s.id).sort());
  const sizes = shards.map((s) => s.length);
  assert.ok(Math.max(...sizes) - Math.min(...sizes) <= 1);
  assert.equal(shardStyles(selectStyles('neon-tubes,art-deco'), 12).length, 2);
});

test('a subset keeps reel numbers and rejects unknown ids', () => {
  const picked = selectStyles('neon-tubes, art-deco');
  assert.deepEqual(picked.map((s) => s.id), ['art-deco', 'neon-tubes']);
  assert.equal(clipName(picked[1]), '099-neon-tubes.mp4');
  assert.throws(() => selectStyles('art-deco,nope'), /unknown style: nope/);
  assert.throws(() => selectStyles("x';rm"), /unknown style/);
});

test('parts stay under the size limit and the srt lists each clip', () => {
  const MB = 1024 * 1024;
  const clips = [40, 40, 40, 120, 10].map((mb, i) => ({ id: `s${i}`, n: i + 1, bytes: mb * MB, seconds: 7 }));
  const parts = groupParts(clips, 95 * MB);
  assert.deepEqual(parts.map((p) => p.map((c) => c.id)), [['s0', 's1'], ['s2'], ['s3'], ['s4']]);
  const srt = partSrt(parts[0]);
  assert.match(srt, /00:00:00,000 --> 00:00:07,000\n#1 s0/);
  assert.match(srt, /00:00:07,000 --> 00:00:14,000\n#2 s1/);
});

test('a black clip is flagged as blank', async () => {
  const { looksBlank } = await import('../tools/style-reel/clip-stats.mjs');
  assert.equal(looksBlank({ avg: 16, contrast: 0, change: 0 }), true);
  assert.equal(looksBlank({ avg: 60, contrast: 180, change: 8 }), false);
});
