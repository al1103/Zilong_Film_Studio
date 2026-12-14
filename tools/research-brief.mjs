import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { briefBeatId } from '../src/briefVideoUtils.js';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const USER_AGENT = 'Opuscraft/0.1 (local video research)';
const IMAGE_HOSTS = new Set(['upload.wikimedia.org', 'thumb.wikimedia.org']);
const SOURCE_HOSTS = new Set([
  'support.tiktok.com', 'www.tiktok.com', 'tiktok.com',
  'c2pa.org', 'www.c2pa.org', 'spec.c2pa.org',
  'contentcredentials.org', 'deepmind.google',
  'mod.gov.vn', 'www.mod.gov.vn',
  'qdnd.vn', 'www.qdnd.vn', 'media.qdnd.vn',
  'govietnam.travel', 'www.govietnam.travel',
  'history.state.gov',
]);
const MAX_IMAGE_BYTES = 8 * 1024 * 1024;
const FETCH_TIMEOUT_MS = 20000;
const timeoutSignal = () => (typeof AbortSignal.timeout === 'function' ? AbortSignal.timeout(FETCH_TIMEOUT_MS) : undefined);

const stripHtml = (value) => String(value ?? '')
  .replace(/<[^>]*>/g, ' ')
  .replace(/&amp;/g, '&')
  .replace(/&quot;/g, '"')
  .replace(/&#39;/g, "'")
  .replace(/&lt;/g, '<')
  .replace(/&gt;/g, '>')
  .replace(/&#(\d+);/g, (_, code) => String.fromCharCode(Number(code)))
  .replace(/\s+/g, ' ')
  .trim();

const escapeXml = (value) => String(value ?? '')
  .replace(/&/g, '&amp;')
  .replace(/</g, '&lt;')
  .replace(/>/g, '&gt;')
  .replace(/"/g, '&quot;');

const normalize = (value) => String(value ?? '')
  .normalize('NFKD')
  .replace(/[\u0300-\u036f]/g, '')
  .replace(/đ/g, 'd')
  .toLowerCase()
  .replace(/[^a-z0-9\u4e00-\u9fff]+/g, ' ')
  .replace(/\s+/g, ' ')
  .trim();

const tokensOf = (value) => [...new Set(normalize(value).split(' ').filter((token) => token.length > 2))];
const rawTokensOf = (value) => [...new Set(normalize(value).split(' ').filter(Boolean))];

const RELEVANCE_STOPWORDS = new Set([
  'the', 'and', 'for', 'with', 'from', 'into', 'that', 'this', 'image', 'images',
  'photo', 'picture', 'media', 'file', 'content', 'generated', 'automatic', 'standard',
  'policy', 'survives', 'download', 'reupload', 'classification', 'detection', 'model',
  'estimate', 'signal', 'anomaly', 'invisible', 'imperceptible', 'visible', 'specific',
]);

const distinctiveTokens = (value) => tokensOf(value).filter((token) => !RELEVANCE_STOPWORDS.has(token));

const DOMAIN_PHRASES = [
  'c2pa', 'content credentials', 'content authenticity', 'synthid',
];

const phrasePresent = (text, phrase) => {
  const normalizedText = normalize(text);
  const normalizedPhrase = normalize(phrase);
  if (!normalizedPhrase) return false;
  return new RegExp(`(?:^|[^a-z0-9])${normalizedPhrase.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?:[^a-z0-9]|$)`).test(normalizedText);
};

const strongMatch = (query, candidate) => {
  const rawQueryTokens = new Set(tokensOf(query));
  const rawQueryWords = new Set(rawTokensOf(query));
  const rawTitleWords = new Set(rawTokensOf(candidate.title));
  const queryTokens = new Set(distinctiveTokens(query));
  const titleTokens = new Set(distinctiveTokens(candidate.title));
  const titleMatches = [...queryTokens].filter((token) => titleTokens.has(token)).length;
  const domainPhrase = DOMAIN_PHRASES.find((phrase) => {
    const phraseTokens = distinctiveTokens(phrase);
    return phraseTokens.length > 0
      && phraseTokens.every((token) => rawQueryTokens.has(token))
      && phrasePresent(`${candidate.title} ${candidate.description || candidate.extract || ''}`, phrase);
  });
  if (domainPhrase) return true;
  if (rawQueryWords.has('ai') && rawTitleWords.has('ai')
    && rawQueryWords.has('label') && rawTitleWords.has('label')) return true;
  return titleMatches >= 2;
};

export const selectCommonsCandidate = (candidates, query) =>
  candidates.filter((candidate) => strongMatch(query, candidate));

export const selectWikipediaContext = (query, pages) =>
  pages
    .filter((page) => page.extract && page.fullurl)
    .sort((a, b) => distinctiveTokens(b.title).filter((token) => distinctiveTokens(query).includes(token)).length
      - distinctiveTokens(a.title).filter((token) => distinctiveTokens(query).includes(token)).length)
    .find((page) => strongMatch(query, { title: page.title, extract: page.extract })) || null;

const safeUrl = (value, hosts) => {
  try {
    const url = new URL(String(value));
    return url.protocol === 'https:' && hosts.has(url.hostname) ? url : null;
  } catch {
    return null;
  }
};

export const isApprovedSourceUrl = (value) => Boolean(safeUrl(value, SOURCE_HOSTS));

export function isReusableLicense(licenseShortName, usageTerms = '') {
  const value = `${licenseShortName ?? ''} ${usageTerms ?? ''}`.toLowerCase();
  if (!value.trim()) return false;
  if (/(non[- ]?commercial|\bnc\b|no[- ]?deriv|\bnd\b|fair use|all rights reserved|copyright)/.test(value)) {
    return false;
  }
  return /(public domain|\bcc0\b|cc[- ]?by|creative commons attribution|\bpd\b)/.test(value);
}

const rankCandidate = (candidate, query) => {
  const queryTokens = tokensOf(query);
  const text = normalize(`${candidate.title} ${candidate.description}`);
  return queryTokens.reduce((score, token) => score + (text.includes(token) ? 1 : 0), 0);
};

const motifFor = (beat) => {
  const text = normalize(`${beat.title || ''} ${(beat.focus || []).join(' ')} ${beat.imageQuery || ''}`);
  if (/watermark|synthid|pixel|invisible/.test(text)) return 'watermark';
  if (/metadata|signature|c2pa|file|hash|provenance|credential/.test(text)) return 'document';
  if (/screenshot|camera|photo|image|viewfinder/.test(text)) return 'camera';
  if (/audio|sound|wave|frequency|signal/.test(text)) return 'wave';
  if (/scan|detect|model|estimate|probability|anomaly/.test(text)) return 'scan';
  if (/network|database|search|label|classif/.test(text)) return 'network';
  return 'steps';
};

const motifSvg = (motif, accent) => {
  if (motif === 'watermark') {
    return `<g transform="translate(140 230)">
      <rect width="520" height="260" rx="18" fill="#e9e1cf" stroke="#1d1b18" stroke-opacity=".22"/>
      ${Array.from({ length: 36 }, (_, i) => {
        const x = 42 + (i % 9) * 50;
        const y = 38 + Math.floor(i / 9) * 48;
        return `<rect x="${x}" y="${y}" width="30" height="30" rx="5" fill="${i % 7 === 3 ? accent : '#c9bfa8'}" opacity="${i % 7 === 3 ? 0.95 : 0.7}"/>`;
      }).join('')}
      <circle cx="420" cy="106" r="74" fill="none" stroke="#1d1b18" stroke-width="6"/>
      <path d="M472 158l54 54" stroke="#1d1b18" stroke-width="10" stroke-linecap="round"/>
      <rect x="374" y="72" width="92" height="68" rx="10" fill="#fffaf0" stroke="${accent}" stroke-width="4"/>
    </g>`;
  }
  if (motif === 'document') {
    return `<g transform="translate(150 205)">
      ${[0, 24, 48].map((offset, index) => `<rect x="${offset}" y="${offset}" width="300" height="300" rx="16" fill="${index === 2 ? '#fffaf0' : '#e9e1cf'}" stroke="#1d1b18" stroke-opacity=".24"/>`).join('')}
      <rect x="300" y="70" width="290" height="250" rx="18" fill="#fffaf0" stroke="#1d1b18" stroke-opacity=".28"/>
      <path d="M336 126h196M336 166h160M336 206h182" stroke="#1d1b18" stroke-width="6" stroke-linecap="round" opacity=".55"/>
      <path d="M338 266c26-26 44 22 70-4s42 18 74-8 36 10 58-8" fill="none" stroke="${accent}" stroke-width="7" stroke-linecap="round"/>
      <circle cx="552" cy="294" r="24" fill="${accent}" opacity=".9"/>
    </g>`;
  }
  if (motif === 'camera') {
    return `<g transform="translate(180 210)">
      <rect width="560" height="310" rx="20" fill="#1d1b18" opacity=".08"/>
      <path d="M34 70V34h36M526 34h36v36M34 240v36h36M562 240v36h-36" fill="none" stroke="${accent}" stroke-width="9" stroke-linecap="round"/>
      <circle cx="280" cy="155" r="84" fill="#fffaf0" stroke="#1d1b18" stroke-width="6"/>
      <circle cx="280" cy="155" r="46" fill="${accent}" opacity=".82"/>
      <path d="M280 60v28M280 222v28M185 155h28M347 155h28" stroke="#1d1b18" stroke-width="5"/>
    </g>`;
  }
  if (motif === 'wave') {
    return `<g transform="translate(130 250)">
      <path d="M0 100h110l30-78 38 156 34-120 28 84 40-52 34 72 30-94 36 132 30-68 40 18 34-54 26 52h58" fill="none" stroke="#1d1b18" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M148 100h44M304 100h44M458 100h44" stroke="${accent}" stroke-width="12" stroke-linecap="round"/>
      <circle cx="170" cy="100" r="9" fill="${accent}"/><circle cx="326" cy="100" r="9" fill="${accent}"/><circle cx="480" cy="100" r="9" fill="${accent}"/>
      <path d="M0 100h620" stroke="#1d1b18" stroke-opacity=".2"/>
    </g>`;
  }
  if (motif === 'scan') {
    return `<g transform="translate(170 205)">
      <rect width="560" height="300" rx="20" fill="#1d1b18" opacity=".1"/>
      ${[0, 1, 2, 3, 4, 5, 6, 7].map((index) => `<rect x="46" y="${54 + index * 25}" width="${index % 3 === 2 ? 300 : 470}" height="9" rx="4" fill="${index === 4 ? accent : '#1d1b18'}" opacity="${index === 4 ? 0.95 : 0.42}"/>`).join('')}
      <circle cx="430" cy="150" r="74" fill="none" stroke="${accent}" stroke-width="5" stroke-dasharray="12 9"/>
      <path d="M430 150V76M430 150l54 42" stroke="#1d1b18" stroke-width="5"/>
      <circle cx="430" cy="150" r="8" fill="#1d1b18"/>
    </g>`;
  }
  if (motif === 'network') {
    return `<g transform="translate(160 220)">
      <path d="M80 140L280 60 480 150 300 270 80 140M280 60L300 270M80 140L480 150" fill="none" stroke="#1d1b18" stroke-width="5" opacity=".55"/>
      ${[[80, 140], [280, 60], [480, 150], [300, 270]].map(([x, y], index) => `<circle cx="${x}" cy="${y}" r="${index === 2 ? 30 : 22}" fill="${index === 2 ? accent : '#fffaf0'}" stroke="#1d1b18" stroke-width="5"/>`).join('')}
      <rect x="352" y="184" width="150" height="48" rx="12" fill="#fffaf0" stroke="${accent}" stroke-width="4"/>
    </g>`;
  }
  return `<g transform="translate(150 230)">
    ${[0, 1, 2].map((index) => `<g transform="translate(${index * 210} 0)">
      <rect width="170" height="220" rx="16" fill="#fffaf0" stroke="#1d1b18" stroke-opacity=".3"/>
      <circle cx="46" cy="52" r="22" fill="${index === 1 ? accent : '#e9e1cf'}"/>
      <text x="36" y="60" font-family="monospace" font-size="20" fill="#1d1b18">${index + 1}</text>
      <path d="M28 128h114M28 158h88M28 188h104" stroke="#1d1b18" stroke-width="6" stroke-linecap="round" opacity=".45"/>
    </g>`).join('')}
  </g>`;
};

export const createSceneIllustration = (beat = {}) => {
  const title = String(beat.title || beat.id || 'Scene').slice(0, 90);
  const motif = motifFor(beat);
  const accent = ['#e4572e', '#1f6f8b', '#b23a2c', '#2f5bff'][String(beat.id || title).length % 4];
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="660" viewBox="0 0 1200 660" role="img" aria-label="${escapeXml(title)}">
  <defs>
    <linearGradient id="paper" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#f8f1e4"/><stop offset="1" stop-color="#ece1cb"/>
    </linearGradient>
    <pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1.4" fill="#1d1b18" opacity=".12"/>
    </pattern>
  </defs>
  <rect width="1200" height="660" fill="url(#paper)"/>
  <rect width="1200" height="660" fill="url(#dots)"/>
  <rect x="42" y="42" width="1116" height="576" rx="26" fill="#fffaf0" stroke="#1d1b18" stroke-opacity=".22"/>
  ${motifSvg(motif, accent)}
</svg>`;
  return { svg, title: `Generated vector illustration: ${title}`, alt: `Generated vector illustration for ${title}`, motif };
};

const parsePages = (body) => {
  const pages = body?.query?.pages;
  if (!pages) return [];
  return Array.isArray(pages) ? pages : Object.values(pages);
};

const commonsSearchUrl = (query) => {
  const url = new URL('https://commons.wikimedia.org/w/api.php');
  url.searchParams.set('action', 'query');
  url.searchParams.set('generator', 'search');
  url.searchParams.set('gsrnamespace', '6');
  url.searchParams.set('gsrlimit', '8');
  url.searchParams.set('gsrsearch', query);
  url.searchParams.set('prop', 'imageinfo');
  url.searchParams.set('iiprop', 'url|mime|size|extmetadata');
  url.searchParams.set('iiurlwidth', '960');
  url.searchParams.set('format', 'json');
  return url;
};

const wikipediaSearchUrl = (lang, query) => {
  const url = new URL(`https://${lang}.wikipedia.org/w/api.php`);
  url.searchParams.set('action', 'query');
  url.searchParams.set('generator', 'search');
  url.searchParams.set('gsrsearch', query);
  url.searchParams.set('gsrlimit', '3');
  url.searchParams.set('prop', 'extracts|info');
  url.searchParams.set('exintro', '1');
  url.searchParams.set('explaintext', '1');
  url.searchParams.set('inprop', 'url');
  url.searchParams.set('format', 'json');
  return url;
};

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

const fetchJson = async (fetchImpl, url, retries = 2) => {
  let lastError;
  for (let attempt = 0; attempt <= retries; attempt++) {
    try {
      const response = await fetchImpl(url, { headers: { 'User-Agent': USER_AGENT }, signal: timeoutSignal() });
      if (response.status === 429 && attempt < retries) {
        await sleep(1200 * (attempt + 1));
        continue;
      }
      if (!response.ok) throw new Error(`HTTP ${response.status} for ${url}`);
      return response.json();
    } catch (error) {
      lastError = error;
      if (attempt < retries) await sleep(500 * (attempt + 1));
    }
  }
  throw lastError;
};

const findImage = async (beat, fileStem, fetchImpl, assetsDirectory, publicPrefix, warnings, usedSources) => {
  const query = String(beat.imageQuery || beat.imageQueryVi || beat.researchQuery || beat.title || (beat.focus || []).join(' ') || '').trim();
  if (!query) {
    warnings.push('No Commons query available.');
    return null;
  }

  let body;
  try {
    body = await fetchJson(fetchImpl, commonsSearchUrl(query));
  } catch (error) {
    warnings.push(`Commons search failed: ${error.message}`);
    return null;
  }

  const candidates = parsePages(body).map((page) => {
    const info = Array.isArray(page.imageinfo) ? page.imageinfo[0] || {} : {};
    const metadata = info.extmetadata || {};
    return {
      title: page.title || 'Commons file',
      description: stripHtml(metadata.ImageDescription?.value),
      license: stripHtml(metadata.LicenseShortName?.value),
      usageTerms: stripHtml(metadata.UsageTerms?.value),
      licenseUrl: stripHtml(metadata.LicenseUrl?.value),
      author: stripHtml(metadata.Artist?.value) || 'Unknown author',
      thumbUrl: info.thumburl,
      url: info.url,
      sourcePage: info.descriptionurl,
      mime: info.mime || '',
      width: info.width,
      height: info.height,
    };
  }).sort((a, b) => rankCandidate(b, query) - rankCandidate(a, query));
  const relevant = selectCommonsCandidate(candidates, query);

  for (const candidate of relevant) {
    if (/watermark/i.test(query) && /(no digital watermark|without watermark|no watermark)/i.test(candidate.title)) {
      continue;
    }
    if (!isReusableLicense(candidate.license, candidate.usageTerms)) continue;
    if (!candidate.mime.startsWith('image/')) continue;
    const sourceKey = normalize(candidate.sourcePage || candidate.title);
    if (usedSources.has(sourceKey)) {
      warnings.push(`Duplicate Commons source avoided: ${candidate.title}`);
      continue;
    }
    const imageUrl = safeUrl(candidate.thumbUrl || candidate.url, IMAGE_HOSTS);
    if (!imageUrl) continue;
    try {
      const response = await fetchImpl(imageUrl, { headers: { 'User-Agent': USER_AGENT }, signal: timeoutSignal() });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const declared = Number(response.headers?.get?.('content-length'));
      if (Number.isFinite(declared) && declared > MAX_IMAGE_BYTES) throw new Error('image exceeds size limit');
      const type = String(response.headers?.get?.('content-type') || candidate.mime).split(';')[0];
      if (!type.startsWith('image/')) throw new Error(`not an image (${type})`);
      const bytes = Buffer.from(await response.arrayBuffer());
      if (!bytes.length) throw new Error('empty image');
      if (bytes.length > MAX_IMAGE_BYTES) throw new Error('image exceeds size limit');
      const extension = {
        'image/jpeg': 'jpg', 'image/png': 'png', 'image/webp': 'webp', 'image/gif': 'gif',
      }[type] || 'jpg';
      const fileName = `${fileStem}.${extension}`;
      const relativePath = path.posix.join(publicPrefix, fileName);
      const target = path.join(assetsDirectory, relativePath);
      fs.mkdirSync(path.dirname(target), { recursive: true });
      fs.writeFileSync(target, bytes);
      usedSources.add(sourceKey);
      return {
        kind: 'commons',
        path: relativePath,
        alt: candidate.description || candidate.title,
        title: candidate.title,
        author: candidate.author,
        license: candidate.license,
        licenseUrl: candidate.licenseUrl,
        sourcePage: candidate.sourcePage,
        mime: type,
        width: candidate.width,
        height: candidate.height,
        sourceKey,
      };
    } catch (error) {
      warnings.push(`Commons image download failed for ${candidate.title}: ${error.message}`);
    }
  }

  warnings.push(`No relevant reusable Commons image found for "${query}".`);
  return null;
};

const writeGeneratedIllustration = (beat, fileStem, assetsDirectory, publicPrefix, warnings) => {
  const generated = createSceneIllustration(beat);
  const fileName = `${fileStem}.svg`;
  const relativePath = path.posix.join(publicPrefix, fileName);
  try {
    const target = path.join(assetsDirectory, relativePath);
    fs.mkdirSync(path.dirname(target), { recursive: true });
    fs.writeFileSync(target, generated.svg);
    return {
      kind: 'generated',
      path: relativePath,
      title: generated.title,
      alt: generated.alt,
      author: 'Opuscraft',
      attribution: 'Generated by Opuscraft',
      license: 'Original vector illustration',
      licenseUrl: null,
      sourcePage: null,
      mime: 'image/svg+xml',
      width: 1200,
      height: 660,
      motif: generated.motif,
    };
  } catch (error) {
    warnings.push(`Generated illustration write failed: ${error.message}`);
    return null;
  }
};

const findContext = async (beat, fetchImpl, warnings) => {
  const queries = [
    beat.researchQueryVi ? { lang: 'vi', query: beat.researchQueryVi } : null,
    beat.researchQuery ? { lang: 'en', query: beat.researchQuery } : null,
  ].filter(Boolean);

  for (const { lang, query } of queries) {
    try {
      const body = await fetchJson(fetchImpl, wikipediaSearchUrl(lang, query));
      const pages = parsePages(body);
      const page = selectWikipediaContext(query, pages);
      if (!page) continue;
      return {
        title: page.title,
        url: page.fullurl,
        language: lang,
        excerpt: stripHtml(page.extract).slice(0, 600),
      };
    } catch (error) {
      warnings.push(`Wikipedia context failed (${lang}): ${error.message}`);
    }
  }
  warnings.push('No relevant Wikipedia context found.');
  return null;
};

// File stems come from the beat id; ids that sanitize to the same stem get a
// numeric suffix so no two beats share (and overwrite) one asset file.
const uniqueFileStem = (beatId, usedStems) => {
  const base = String(beatId).replace(/[^a-z0-9_-]+/gi, '-').replace(/^-+|-+$/g, '') || 'beat';
  let stem = base;
  for (let suffix = 2; usedStems.has(stem.toLowerCase()); suffix++) stem = `${base}-${suffix}`;
  usedStems.add(stem.toLowerCase());
  return stem;
};

const sanitizeSources = (script, warnings) => {
  const sources = new Map();
  for (const source of Array.isArray(script.researchSources) ? script.researchSources : []) {
    const url = safeUrl(source.url, SOURCE_HOSTS);
    if (!url || !source.id || !source.title) {
      warnings.push(`Ignored unapproved or malformed research source: ${source.id || source.url || '?'}`);
      continue;
    }
    sources.set(source.id, {
      id: source.id,
      title: source.title,
      publisher: source.publisher || url.hostname,
      url: url.toString(),
      note: source.note || '',
    });
  }
  return sources;
};

export async function runBriefResearch(script, {
  fetchImpl = fetch,
  assetsDirectory = path.join(ROOT, 'public'),
  publicPrefix = `brief-assets/${script.name || 'brief'}`,
  requestDelayMs = 0,
} = {}) {
  const warnings = [];
  const sources = sanitizeSources(script, warnings);
  const usedSources = new Set();
  const beats = {};
  const provider = 'wikimedia+generated';

  const usedStems = new Set();

  for (const [index, beat] of (Array.isArray(script.beats) ? script.beats : []).entries()) {
    const beatWarnings = [];
    const beatId = briefBeatId(beat, index);
    if (Object.hasOwn(beats, beatId)) {
      warnings.push(`Duplicate beat id "${beatId}"; only the first beat keeps its research.`);
      continue;
    }
    const fileStem = uniqueFileStem(beatId, usedStems);
    let image = await findImage(beat, fileStem, fetchImpl, assetsDirectory, publicPrefix, beatWarnings, usedSources);
    if (!image) {
      image = writeGeneratedIllustration(beat, fileStem, assetsDirectory, publicPrefix, beatWarnings);
      if (image) beatWarnings.push('Generated local SVG fallback (no approved unique Commons image).');
    }
    const context = await findContext(beat, fetchImpl, beatWarnings);
    const selectedSources = (Array.isArray(beat.sourceIds) ? beat.sourceIds : [])
      .map((id) => sources.get(id))
      .filter(Boolean);
    for (const id of Array.isArray(beat.sourceIds) ? beat.sourceIds : []) {
      if (!sources.has(id)) beatWarnings.push(`Unknown or unapproved source id: ${id}`);
    }

    beats[beatId] = {
      query: beat.researchQuery || beat.title || '',
      imageQuery: beat.imageQuery || '',
      image,
      context,
      sources: selectedSources,
      supplement: typeof beat.supplement === 'string' ? beat.supplement : '',
      warnings: beatWarnings,
    };
    if (requestDelayMs) await sleep(requestDelayMs);
  }

  return {
    scriptName: script.name,
    provider,
    generatedAt: new Date().toISOString(),
    sourceWarnings: warnings,
    beats,
  };
}

const toMarkdown = (research) => {
  const lines = [
    `# Brief research — ${research.scriptName}`,
    '',
    `Provider: ${research.provider}`,
    `Generated: ${research.generatedAt}`,
    '',
    '> Ảnh Commons chỉ được tải khi giấy phép tái sử dụng (CC0, CC BY, CC BY-SA, public domain).',
    '> Khi không có ảnh Commons phù hợp/không trùng lặp, tool tạo SVG vector cục bộ (không phải AI sinh ảnh).',
    '',
  ];
  for (const [id, beat] of Object.entries(research.beats)) {
    lines.push(
      `## ${id}`,
      '',
      `Research query: \`${beat.query || '—'}\``,
      `Image query: \`${beat.imageQuery || '—'}\``,
      ''
    );
    if (beat.image) {
      if (beat.image.kind === 'generated') {
        lines.push(
          `- Image: \`${beat.image.path}\` — ${beat.image.title}`,
          `- Attribution: ${beat.image.attribution}`,
          '- Origin: Original vector illustration (not a Creative Commons asset).',
        );
      } else {
        lines.push(
          `- Image: \`${beat.image.path}\` — ${beat.image.title}`,
          `- Author: ${beat.image.author}`,
          `- License: ${beat.image.license}${beat.image.licenseUrl ? ` (${beat.image.licenseUrl})` : ''}`,
          `- Source: ${beat.image.sourcePage}`,
        );
      }
    } else {
      lines.push('- Image: **none** (Commons unavailable and SVG write failed).');
    }
    if (beat.context) {
      lines.push(`- Context (${beat.context.language}): [${beat.context.title}](${beat.context.url}) — ${beat.context.excerpt}`);
    } else {
      lines.push('- Context: **none**.');
    }
    for (const source of beat.sources) {
      lines.push(`- Source [${source.publisher}](${source.url}) — ${source.note}`);
    }
    if (beat.supplement) lines.push(`- Supplement: ${beat.supplement}`);
    for (const warning of beat.warnings) lines.push(`- Warning: ${warning}`);
    lines.push('');
  }
  return lines.join('\n');
};

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const [scriptPath, outputPath] = process.argv.slice(2);
  if (!scriptPath) {
    console.error('Usage: node tools/research-brief.mjs <script.json> [research.json]');
    process.exit(1);
  }
  try {
    const script = JSON.parse(fs.readFileSync(path.resolve(ROOT, scriptPath), 'utf8'));
    const out = path.resolve(ROOT, outputPath || `out/${script.name}-research.json`);
    const research = await runBriefResearch(script, { requestDelayMs: 450 });
    fs.mkdirSync(path.dirname(out), { recursive: true });
    fs.writeFileSync(out, `${JSON.stringify(research, null, 2)}\n`);
    const report = out.replace(/\.json$/i, '.md');
    fs.writeFileSync(report, `${toMarkdown(research)}\n`);
    console.log(`Research: ${Object.keys(research.beats).length} beats, ${Object.values(research.beats).filter((beat) => beat.image).length} image(s)`);
    console.log(`Wrote ${path.relative(ROOT, out)} and ${path.relative(ROOT, report)}`);
  } catch (error) {
    console.error(error.message);
    process.exit(1);
  }
}
