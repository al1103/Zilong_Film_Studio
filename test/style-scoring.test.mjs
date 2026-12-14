import assert from 'node:assert/strict';
import { test } from 'node:test';
import { createShotcraftScorer } from '../tools/style-scoring.mjs';

const style = {
  summary: 'audio waveform spectrum and peaks on a data chart',
  use: 'sound and voice analysis',
  description: 'music, audio, waveform, spectrum, peaks',
  label: 'audio spectrum',
  subjects: ['data', 'text'],
  archetypes: ['explainer', 'demo'],
  category: 'typography',
  categories: ['data', 'interaction'],
  rhythm: ['vo'],
  energy: 'mid',
};

const brief = {
  subject: 'data',
  archetype: 'explainer',
  rhythm: 'vo',
  energy: 'mid',
  shot: 4.5,
  categories: ['data', 'interaction'],
};

test('scorer matches any category in the plural category list', () => {
  const withoutCats = { ...style, categories: [] };
  const withCats = { ...style };
  const scorer = createShotcraftScorer([withoutCats, withCats]);
  const plain = scorer(withoutCats, brief, []);
  const plural = scorer(withCats, brief, []);

  assert.ok(plural.score > plain.score);
  assert.deepEqual(plural.categoryMatches, ['data', 'interaction']);
  assert.equal(plural.categoryMatches.length, 2);
});

test('scorer carries lexical evidence for Vietnamese concepts matched in English guide text', () => {
  const scorer = createShotcraftScorer([style]);
  const result = scorer(style, brief, ['âm thanh', 'phổ', 'tần số']);

  assert.ok(result.matchedTerms.length > 0);
  assert.ok(result.matchedTermCount > 0);
  assert.ok(result.why.some((reason) => reason.includes('khớp')));
  assert.ok(result.matchedTerms.some((match) =>
    /sound|audio|spectrum|waveform|frequency|voice|music/.test(match.keyword)
  ));
});

test('short normalized aliases do not match English prepositions', () => {
  const onScreen = {
    ...style,
    summary: 'lights on screen',
    use: '',
    description: '',
    label: 'lights',
  };
  const scorer = createShotcraftScorer([onScreen]);
  const result = scorer(onScreen, brief, ['ồn']);

  assert.equal(result.matchedTerms.filter((match) => match.term === 'ồn').length, 0);
  assert.equal(result.why.some((reason) => reason.includes('khớp')), false);
});
