import assert from 'node:assert/strict';
import test from 'node:test';
import { loadLemoStyles, rankLemoStyles } from './lemo-style-scorer.mjs';

const style = (id, title, description, overrides = {}) => ({
  id,
  title,
  label: title,
  profileText: `${title} ${description}`.toLowerCase(),
  summary: description,
  use: '',
  description,
  category: 'data',
  family: 'screen-type',
  subjects: ['data'],
  archetypes: ['explainer'],
  categories: ['data'],
  rhythm: ['vo'],
  ...overrides,
});

test('loads all 99 Lemo styles with stable slugs and source paths', () => {
  const styles = loadLemoStyles();

  assert.equal(styles.length, 99);
  assert.ok(styles.some((style) => style.id === 'teardown'));
  assert.ok(styles.every((style) => style.family && style.subjects.length > 0));
});

test('does not treat a style’s explicit exclusions as positive fit cues', () => {
  const style = loadLemoStyles().find((candidate) => candidate.id === 'visual-investigation');

  assert.ok(!style.summary.toLowerCase().includes('data storytelling'));
});

test('ranks teardown above a whiteboard for a teardown brief', () => {
  const styles = [
    style('whiteboard', 'Whiteboard Explainer', 'A whiteboard lesson drawn live with simple diagrams and handwriting.', {
      subjects: ['object'], archetypes: ['explainer'],
    }),
    style('teardown', 'Exploded Teardown', 'A real product is taken apart. Layers separate and close again.', {
      subjects: ['object'], archetypes: ['teardown'],
    }),
  ];

  const ranked = rankLemoStyles(styles, { id: 'product', title: 'Mổ xẻ thiết bị', focus: [] }, {
    archetype: 'teardown',
    subject: 'object',
    vertical: true,
  }, 2);

  assert.equal(ranked[0].style.id, 'teardown');
  assert.ok(ranked[0].score > ranked[1].score);
});

test('maps Vietnamese frequency focus to English style-guide language', () => {
  const styles = [
    style('other', 'Paper Collage', 'Paper cutouts move on a warm background.', { category: 'paper' }),
    style('spectrum', 'Frequency Spectrum', 'A frequency spectrum and signal peaks are plotted over time.', {
      category: 'data', categories: ['data', 'chart'],
    }),
  ];

  const ranked = rankLemoStyles(styles, { title: 'Phổ tần số', focus: ['tần số'] }, {
    archetype: 'explainer',
    subject: 'data',
    vertical: true,
  }, 2);

  assert.equal(ranked[0].style.id, 'spectrum');
  assert.ok(ranked[0].why.some((reason) => reason.includes('frequency')));
});

test('prefers specific subject cues over a generic data mention', () => {
  const styles = [
    style('a-generic', 'Data Note', 'A short note about a product.', { category: 'paper', categories: ['paper'] }),
    style('z-chart', 'Chart Story', 'A chart and graph show a trend.', { category: 'data', categories: ['chart'] }),
  ];

  const ranked = rankLemoStyles(styles, { title: 'Beat', focus: [] }, {
    subject: 'data',
    categories: ['chart'],
  }, 2);

  assert.equal(ranked[0].style.id, 'z-chart');
});

test('selects the oscilloscope guide for a frequency-spectrum beat', () => {
  const styles = loadLemoStyles();
  const ranked = rankLemoStyles(styles, {
    id: 'spectrum',
    title: 'Vẽ phổ tần số',
    focus: ['phổ', 'tần số', 'sóng'],
  }, {
    archetype: 'explainer',
    subject: 'data',
    vertical: true,
  }, 1);

  assert.equal(ranked[0].style.id, 'oscilloscope-math');
});

test('uses stable slug order when style scores tie', () => {
  const styles = [
    style('zeta', 'Shared Style', 'Shared style.'),
    style('alpha', 'Shared Style', 'Shared style.'),
  ];

  const ranked = rankLemoStyles(styles, { title: 'Generic', focus: [] }, {}, 2);

  assert.deepEqual(ranked.map(({ style }) => style.id), ['alpha', 'zeta']);
});
