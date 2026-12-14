import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  FAMILY_META,
  LEMO_FAMILY_OF,
  LEMO_STYLE_IDS,
  getLemoFamily,
} from '../src/lemoFamilies.js';
import { makeLemoTheme, normalizePalette, validateTheme } from '../src/lemoThemes.js';
import { STYLE_PRESETS } from '../src/stylePresets.js';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const STYLE_ROOT = path.join(ROOT, 'shotcraft', 'lemo-opuscar', 'styles');
export const EXPECTED_LEMO_STYLES = 99;

const GUIDE_PATH = (id) => `shotcraft/lemo-opuscar/styles/${id}/STYLE.md`;
const BUILT_IN_GRADES = {
  'lowpoly-island': { grade: 'pastel', gradeStyle: 'lowpoly-island' },
  'dark-keynote': { grade: 'clean', gradeStyle: 'dark-keynote' },
  'neon-tubes': { grade: 'glow', gradeStyle: 'neon-tubes' },
};

const compact = (text, limit) => text.replace(/\s+/g, ' ').trim().slice(0, limit);

const sectionsOf = (markdown) => {
  const sections = [];
  let current = { title: 'intro', lines: [] };
  for (const line of markdown.split(/\r?\n/)) {
    const heading = line.match(/^##\s+(.+?)\s*$/);
    if (heading) {
      if (current.lines.length) sections.push(current);
      current = { title: heading[1], lines: [] };
      continue;
    }
    current.lines.push(line);
  }
  if (current.lines.length) sections.push(current);
  return sections;
};

const findSection = (sections, pattern) =>
  sections.find((section) => pattern.test(section.title));

const sectionText = (section) => (section ? section.lines.join('\n') : '');

export const parseGuideText = (markdown) => {
  const sections = sectionsOf(markdown);
  const firstLine = markdown.split(/\r?\n/, 1)[0] || '';
  const titleMatch = firstLine.match(/^#\s+(.+?)\s+—\s+Style Prompt\s*$/);
  const title = titleMatch ? titleMatch[1].trim() : firstLine.replace(/^#\s*/, '').trim();
  const essence = sections[0]?.lines
    .filter((line) => /^>\s?/.test(line))
    .map((line) => line.replace(/^>\s?/, ''))
    .join(' ')
    .trim() || '';
  const colour = findSection(sections, /Colour logic/i);
  const type = findSection(sections, /Type & subtitles/i);
  const native = findSection(sections, /Native moves/i);
  const range = findSection(sections, /Range/i);
  const last = sections[sections.length - 1];

  return {
    title: title || 'Untitled',
    essence,
    colourText: sectionText(colour),
    typeText: sectionText(type),
    nativeText: sectionText(native),
    rangeText: sectionText(range || last),
    palette: normalizePalette((sectionText(colour).match(/#[0-9a-fA-F]{3,8}\b/g) || [])),
  };
};

export const listGuideIds = (root = STYLE_ROOT) =>
  fs.readdirSync(root, { withFileTypes: true })
    .filter((entry) => entry.isDirectory())
    .filter((entry) => fs.existsSync(path.join(root, entry.name, 'STYLE.md')))
    .map((entry) => entry.name)
    .sort();

const readGuide = (id, root) => {
  const guidePath = path.join(root, id, 'STYLE.md');
  if (!fs.existsSync(guidePath)) throw new Error(`Missing Lemo guide: ${GUIDE_PATH(id)}`);
  const markdown = fs.readFileSync(guidePath, 'utf8');
  if (!markdown.trim()) throw new Error(`Empty Lemo guide: ${GUIDE_PATH(id)}`);
  return parseGuideText(markdown);
};

export const buildLemoCatalog = ({ root = STYLE_ROOT, expected = EXPECTED_LEMO_STYLES } = {}) => {
  if (LEMO_STYLE_IDS.length !== new Set(LEMO_STYLE_IDS).size) {
    throw new Error('Lemo family taxonomy contains duplicate ids.');
  }

  const guideIds = listGuideIds(root);
  const missingGuides = LEMO_STYLE_IDS.filter((id) => !guideIds.includes(id));
  const unmappedGuides = guideIds.filter((id) => !LEMO_FAMILY_OF[id]);
  if (missingGuides.length || unmappedGuides.length) {
    throw new Error(
      `Lemo catalog is out of sync with the guide directory. Missing guides: ${missingGuides.join(', ') || 'none'}. ` +
      `Unmapped guides: ${unmappedGuides.join(', ') || 'none'}.`
    );
  }
  if (expected && guideIds.length !== expected) {
    throw new Error(`Expected ${expected} Lemo guides, found ${guideIds.length}.`);
  }

  return LEMO_STYLE_IDS.map((id) => {
    const family = getLemoFamily(id);
    const meta = FAMILY_META[family];
    const grade = BUILT_IN_GRADES[id] || { grade: meta.grade, gradeStyle: meta.gradeStyle };
    const guide = readGuide(id, root);
    const theme = validateTheme(
      ['lowpoly-island', 'dark-keynote', 'neon-tubes'].includes(id)
        ? STYLE_PRESETS[id]
        : makeLemoTheme(id, family, guide.palette)
    );
    return {
      id,
      title: guide.title,
      family,
      adapter: family,
      guide: GUIDE_PATH(id),
      grade: grade.grade,
      gradeStyle: grade.gradeStyle,
      category: meta.category,
      subjects: [...meta.fit.subjects],
      archetypes: [...meta.fit.archetypes],
      categories: [...meta.fit.categories],
      rhythm: [...meta.fit.rhythm],
      fit: {
        subjects: [...meta.fit.subjects],
        archetypes: [...meta.fit.archetypes],
        categories: [...meta.fit.categories],
        rhythm: [...meta.fit.rhythm],
        keywords: [],
      },
      palette: guide.palette,
      theme,
      summary: compact(guide.essence, 900),
      use: compact(guide.rangeText, 600),
      description: compact(`${guide.nativeText} ${guide.typeText} ${guide.colourText}`, 1400),
      label: guide.title,
    };
  });
};

export const guideExists = (id, root = STYLE_ROOT) =>
  Boolean(LEMO_FAMILY_OF[id]) && fs.existsSync(path.join(root, id, 'STYLE.md'));
