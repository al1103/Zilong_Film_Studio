import assert from 'node:assert/strict';
import { existsSync, mkdtempSync, readFileSync } from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { test } from 'node:test';
import {
  isReusableLicense,
  runBriefResearch,
  selectCommonsCandidate,
  selectWikipediaContext,
} from '../tools/research-brief.mjs';

const response = (body, { type = 'application/json', bytes } = {}) => ({
  ok: true,
  status: 200,
  headers: { get: (name) => (name.toLowerCase() === 'content-type' ? type : null) },
  json: async () => body,
  arrayBuffer: async () => bytes ?? new Uint8Array([1, 2, 3]).buffer,
});

const commonsBody = (page) => ({
  query: {
    pages: {
      1: {
        pageid: 1,
        title: 'Content Credentials icon.svg',
        imageinfo: [{
          thumburl: 'https://upload.wikimedia.org/wikipedia/commons/thumb/a.jpg/960px-a.jpg',
          url: 'https://upload.wikimedia.org/wikipedia/commons/a.jpg',
          descriptionurl: 'https://commons.wikimedia.org/wiki/File:Content_Credentials_icon.svg',
          width: 1200,
          height: 800,
          mime: 'image/jpeg',
          extmetadata: {
            LicenseShortName: { value: page.license },
            UsageTerms: { value: page.usageTerms || '' },
            Artist: { value: '<a href="#">Example Author</a>' },
            ImageDescription: { value: 'Content Credentials icon' },
          },
        }],
      },
    },
  },
});

const script = (overrides = {}) => ({
  name: 'research-test',
  title: 'Research test',
  researchSources: [{
    id: 'tiktok',
    title: 'TikTok AI-generated content',
    publisher: 'TikTok Help Center',
    url: 'https://support.tiktok.com/en/using-tiktok/creating-videos/ai-generated-content',
    note: 'Official help page.',
  }],
  beats: [{
    id: 'b1',
    title: 'AI labels',
    focus: ['AI label'],
    researchQuery: 'content credentials C2PA',
    sourceIds: ['tiktok'],
    narration: 'Line one,\nline two.',
    ...overrides,
  }],
});

test('isReusableLicense allows only reusable Commons licenses', () => {
  for (const license of ['CC0', 'Public domain', 'CC BY 4.0', 'CC BY-SA 3.0']) {
    assert.equal(isReusableLicense(license), true, license);
  }
  for (const license of ['CC BY-NC 4.0', 'CC BY-ND 4.0', 'All rights reserved', 'Unknown', 'Fair use']) {
    assert.equal(isReusableLicense(license), false, license);
  }
});

test('downloads a reusable Commons image and preserves attribution', async () => {
  const assets = mkdtempSync(path.join(os.tmpdir(), 'opuscraft-assets-'));
  const calls = [];
  const fetchImpl = async (url) => {
    calls.push(String(url));
    if (String(url).startsWith('https://commons.wikimedia.org/')) return response(commonsBody({ license: 'CC BY 4.0' }));
    return response(null, { type: 'image/jpeg', bytes: new Uint8Array([9, 8, 7]).buffer });
  };

  const result = await runBriefResearch(script(), { fetchImpl, assetsDirectory: assets, publicPrefix: 'brief-assets/research-test' });
  const beat = result.beats.b1;

  assert.ok(beat.image);
  assert.equal(beat.image.license, 'CC BY 4.0');
  assert.match(beat.image.author, /Example Author/);
  assert.match(beat.image.sourcePage, /commons\.wikimedia\.org/);
  assert.match(beat.image.path, /^brief-assets\/research-test\/b1\.(jpg|jpeg|png|webp)$/);
  assert.ok(existsSync(path.join(assets, beat.image.path)));
  assert.equal(calls.filter((url) => url.includes('upload.wikimedia.org')).length, 1);
});

test('rejects NC images before downloading and falls back to generated SVG', async () => {
  const assets = mkdtempSync(path.join(os.tmpdir(), 'opuscraft-assets-'));
  const calls = [];
  const fetchImpl = async (url) => {
    calls.push(String(url));
    if (String(url).startsWith('https://commons.wikimedia.org/')) return response(commonsBody({ license: 'CC BY-NC 4.0' }));
    return response(null, { type: 'image/jpeg' });
  };

  const result = await runBriefResearch(script(), { fetchImpl, assetsDirectory: assets });
  assert.equal(result.beats.b1.image.kind, 'generated');
  assert.match(result.beats.b1.image.path, /\.svg$/);
  assert.ok(result.beats.b1.warnings.some((warning) => /license|image/i.test(warning)));
  assert.equal(calls.filter((url) => url.includes('upload.wikimedia.org')).length, 0);
});

test('drops unapproved external source hosts', async () => {
  const assets = mkdtempSync(path.join(os.tmpdir(), 'opuscraft-assets-'));
  const fetchImpl = async () => response({ query: { pages: {} } });
  const bad = script();
  bad.researchSources.push({ id: 'evil', title: 'Evil', url: 'https://evil.example/steal', note: 'bad' });
  bad.beats[0].sourceIds = ['tiktok', 'evil'];

  const result = await runBriefResearch(bad, { fetchImpl, assetsDirectory: assets });
  assert.deepEqual(result.beats.b1.sources.map((source) => source.id), ['tiktok']);
  assert.ok(result.beats.b1.warnings.some((warning) => /allowlist|host|source/i.test(warning)));
});

test('uses a Wikipedia intro excerpt as context with its page URL', async () => {
  const assets = mkdtempSync(path.join(os.tmpdir(), 'opuscraft-assets-'));
  const fetchImpl = async (url) => {
    if (String(url).includes('wikipedia.org')) {
      return response({
        query: {
          pages: {
            2: {
              title: 'Content Credentials',
              extract: 'Content Credentials are a C2PA provenance record about the origin and edits of content.',
              fullurl: 'https://en.wikipedia.org/wiki/Content_Credentials',
            },
          },
        },
      });
    }
    return response({ query: { pages: {} } });
  };

  const result = await runBriefResearch(script(), { fetchImpl, assetsDirectory: assets });
  const context = result.beats.b1.context;
  assert.ok(context);
  assert.equal(context.language, 'en');
  assert.match(context.title, /Content Credentials/);
  assert.match(context.url, /en\.wikipedia\.org/);
  assert.match(context.excerpt, /provenance/);
});

test('network failure degrades to a generated SVG with warnings', async () => {
  const assets = mkdtempSync(path.join(os.tmpdir(), 'opuscraft-assets-'));
  const fetchImpl = async () => { throw new Error('offline'); };
  const result = await runBriefResearch(script(), { fetchImpl, assetsDirectory: assets });
  assert.equal(result.beats.b1.image.kind, 'generated');
  assert.ok(result.beats.b1.warnings.length > 0);
  assert.deepEqual(result.beats.b1.sources.map((source) => source.id), ['tiktok']);
});

test('rejects irrelevant Commons and Wikipedia title matches', () => {
  assert.deepEqual(
    selectCommonsCandidate([{ title: 'Invisible building', description: 'architecture' }], 'invisible digital watermark'),
    []
  );
  assert.equal(selectWikipediaContext('watermark survives download reupload', [{
    title: 'Nữ hoàng băng giá',
    extract: 'Phim hoạt hình về nữ hoàng băng giá.',
    fullurl: 'https://vi.wikipedia.org/wiki/Nữ_hoàng_băng_giá',
  }]), null);
});

test('accepts a C2PA identifier match and a relevant Wikipedia page', () => {
  const images = selectCommonsCandidate([{
    title: 'C2PA logo',
    description: 'Content Credentials icon',
  }], 'content credentials C2PA');
  assert.equal(images.length, 1);

  const context = selectWikipediaContext('content credentials C2PA', [{
    title: 'Content Credentials',
    extract: 'Content Credentials are provenance metadata.',
    fullurl: 'https://en.wikipedia.org/wiki/Content_Credentials',
  }]);
  assert.ok(context);
  assert.equal(context.title, 'Content Credentials');
});

test('accepts an exact AI plus label visual but not a generic AI icon', () => {
  const matched = selectCommonsCandidate([{
    title: 'EU-LABEL AI GENERATED black.svg',
    description: 'EU AI generated content label',
  }], 'AI generated label');
  assert.equal(matched.length, 1);

  const generic = selectCommonsCandidate([{
    title: 'Artificial intelligence icon',
    description: 'A blue brain icon',
  }], 'AI generated label');
  assert.deepEqual(generic, []);
});

test('generates unique escaped SVG illustrations when Commons has no relevant match', async () => {
  const assets = mkdtempSync(path.join(os.tmpdir(), 'opuscraft-assets-'));
  const fetchImpl = async () => response({ query: { pages: {} } });
  const two = script();
  two.beats = [
    { ...two.beats[0], title: "Watermark <img onload='x'>", focus: ['pixel', 'watermark'] },
    { ...two.beats[0], id: 'b2', title: 'Signature card', focus: ['metadata', 'signature'] },
  ];
  const result = await runBriefResearch(two, { fetchImpl, assetsDirectory: assets });
  const first = result.beats.b1.image;
  const second = result.beats.b2.image;

  assert.equal(first.kind, 'generated');
  assert.equal(second.kind, 'generated');
  assert.notEqual(first.path, second.path);
  assert.match(first.title, /Generated vector illustration/);
  assert.equal(first.attribution, 'Generated by Opuscraft');
  const svg = readFileSync(path.join(assets, first.path), 'utf8');
  assert.match(svg, /viewBox="0 0 1200 660"/);
  assert.match(svg, /&lt;img onload='x'&gt;/);
  assert.doesNotMatch(svg, /<img onload=/);
  assert.notEqual(readFileSync(path.join(assets, second.path), 'utf8'), svg);
});

test('does not reuse one Commons source across scenes', async () => {
  const assets = mkdtempSync(path.join(os.tmpdir(), 'opuscraft-assets-'));
  let imageDownloads = 0;
  const fetchImpl = async (url) => {
    if (String(url).startsWith('https://commons.wikimedia.org/')) {
      return response(commonsBody({ license: 'CC BY 4.0' }));
    }
    if (String(url).includes('upload.wikimedia.org')) {
      imageDownloads += 1;
      return response(null, { type: 'image/jpeg' });
    }
    return response({ query: { pages: {} } });
  };
  const two = script();
  two.beats = [
    { ...two.beats[0] },
    { ...two.beats[0], id: 'b2', title: 'Second scene' },
  ];
  const result = await runBriefResearch(two, { fetchImpl, assetsDirectory: assets });

  assert.equal(result.beats.b1.image.kind, 'commons');
  assert.equal(result.beats.b2.image.kind, 'generated');
  assert.equal(imageDownloads, 1);
});
