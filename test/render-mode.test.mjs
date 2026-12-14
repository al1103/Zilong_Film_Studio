import assert from 'node:assert/strict';
import { test } from 'node:test';
import { chooseRenderMode } from '../src/renderMode.js';

test('spatial product brief chooses the Three.js mode', () => {
  const brief = { subject: 'object', archetype: 'demo', energy: 'mid', rhythm: 'vo', shot: 4.5 };
  const beats = [
    { title: 'Explode the assembly', focus: ['object', 'teardown'], categories: ['effects', 'camera'] },
    { title: 'Orbit the model in depth', focus: ['3d', 'rotation'], categories: ['camera'] },
  ];
  const decision = chooseRenderMode(brief, beats, {
    family: 'stage-3d',
    category: 'effects',
    subjects: ['3d', 'object'],
  });

  assert.equal(decision.mode, '3d');
  assert.ok(decision.scores.three > decision.scores.dom);
  assert.ok(decision.why.length > 0);
  assert.ok(decision.why.every((reason) => typeof reason === 'string' && reason.length > 0));
});

test('text and data heavy brief chooses the DOM mode', () => {
  const brief = { subject: 'data', archetype: 'explainer', energy: 'mid', rhythm: 'vo', shot: 4.5 };
  const beats = [
    { title: 'Read the table', focus: ['data', 'numbers'], categories: ['data', 'typography'] },
    { title: 'Label every row', summary: 'A caption and a chart label', categories: ['data', 'interaction'] },
  ];
  const decision = chooseRenderMode(brief, beats, {
    family: 'print-ink',
    category: 'data',
    subjects: ['data', 'text'],
  });

  assert.equal(decision.mode, 'dom');
  assert.ok(decision.scores.dom > decision.scores.three);
  assert.ok(decision.why.some((reason) => /DOM/.test(reason)));
});

test('any scored 3D cue prefers Three even when the DOM score is larger', () => {
  const brief = { subject: 'text', archetype: 'explainer', energy: 'mid', rhythm: 'vo', shot: 4.5 };
  const beats = [{
    title: 'Camera move over a caption',
    focus: ['text', 'caption'],
    categories: ['camera', 'typography', 'data'],
  }];
  const decision = chooseRenderMode(brief, beats, {
    family: 'paper-hand',
    category: 'typography',
    subjects: ['data', 'text'],
  });

  assert.ok(decision.scores.dom > decision.scores.three);
  assert.ok(decision.scores.three > 0);
  assert.equal(decision.mode, '3d');
  assert.ok(decision.why.some((reason) => /ưu tiên Three\.js/.test(reason)));
});

test('native renderers without Three support stay DOM and explain why', () => {
  const brief = { subject: 'text', archetype: 'explainer', energy: 'mid', rhythm: 'vo', shot: 4.5 };
  const beats = [{
    title: 'Camera move over a caption',
    focus: ['text', 'caption'],
    categories: ['camera', 'typography', 'data'],
  }];
  const decision = chooseRenderMode(brief, beats, {
    family: 'paper-hand',
    category: 'typography',
    subjects: ['data', 'text'],
    threeAvailable: false,
    threeUnavailableReason: 'renderer Blueprint gốc không dùng Three.js',
  });

  assert.equal(decision.mode, 'dom');
  assert.ok(decision.why.some((reason) => /Blueprint gốc không dùng Three\.js/.test(reason)));
});

test('ties default to DOM and the decision is deterministic', () => {
  const brief = { subject: 'motion', archetype: 'story', energy: 'mid', rhythm: 'silent', shot: 4 };
  const first = chooseRenderMode(brief, [], {});
  const second = chooseRenderMode(brief, [], {});

  assert.equal(first.mode, 'dom');
  assert.equal(first.scores.dom, first.scores.three);
  assert.deepEqual(first, second);
});

test('per-variant hints can choose different modes for the same brief', () => {
  const brief = { subject: 'object', archetype: 'explainer', energy: 'mid', rhythm: 'vo', shot: 4.5 };
  const beats = [{ title: 'Inspect the object', categories: ['effects', 'camera'], focus: ['object'] }];

  const lemo = chooseRenderMode(brief, beats, { family: 'stage-3d', subjects: ['3d', 'object'] });
  const shotcraft = chooseRenderMode(
    { ...brief, subject: 'text' },
    [{ title: 'Read the table', categories: ['data', 'typography'], focus: ['data', 'text'] }],
    {
      family: 'screen-type', category: 'typography', subjects: ['data', 'text'],
    });

  assert.equal(lemo.mode, '3d');
  assert.equal(shotcraft.mode, 'dom');
  assert.equal(shotcraft.scores.three, 0);
});

test('whole-word cues do not fire inside workspace or context', () => {
  const decision = chooseRenderMode(
    { subject: 'motion', archetype: 'story' },
    [{ title: 'A workspace with context', focus: ['workspace', 'context'] }],
    {}
  );

  assert.equal(decision.mode, 'dom');
  assert.equal(decision.scores.three, 0);
  assert.equal(decision.scores.dom, 0);
});

test('Vietnamese spatial phrases still match as whole phrases', () => {
  const decision = chooseRenderMode(
    { subject: 'motion', archetype: 'story' },
    [{ title: 'Xoay vật thể trong không gian', focus: ['không gian', 'vật thể'] }],
    {}
  );

  assert.equal(decision.mode, '3d');
  assert.ok(decision.scores.three > 0);
});
