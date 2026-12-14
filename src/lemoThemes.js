import { FAMILY_META, getLemoFamily } from './lemoFamilies.js';

const COLOR_KEYS = ['background', 'fog', 'stage', 'grid', 'accent', 'warm', 'text', 'muted', 'title'];

const MATERIAL_PROFILE = {
  'flat-graphic': { ei: 0, rough: 0.95, metal: 0 },
  'paper-hand': { ei: 0, rough: 1, metal: 0 },
  'print-ink': { ei: 0, rough: 1, metal: 0 },
  'stage-3d': { ei: 0.18, rough: 0.55, metal: 0.12 },
  'screen-type': { ei: 0.7, rough: 0.45, metal: 0.15 },
  'camera-real': { ei: 0, rough: 0.85, metal: 0.05 },
  'toon-sprite': { ei: 0, rough: 0.9, metal: 0 },
};

const BASE_THEME = {
  'flat-graphic': {
    colors: {
      background: '#f3eee1', fog: '#f3eee1', stage: '#e9e1cf', grid: '#d9cfb8',
      accent: '#d9472b', warm: '#1f6f8b', text: '#1d1b18', muted: '#6f685b', title: '#141210',
    },
    palette: ['#d9472b', '#1f6f8b', '#e8b04b', '#2f2b28'],
    orthographic: true,
    cameraZoom: 34,
    flatShading: true,
    showGrid: false,
    ambient: { intensity: 0.9, color: '#fff8e8' },
    keyLight: { intensity: 1.4, color: '#fff4dd' },
    accentLight: { intensity: 12, color: '#f0b06a' },
    heroLight: { intensity: 8, flash: 12, distance: 16 },
  },
  'paper-hand': {
    colors: {
      background: '#f4ecd9', fog: '#f4ecd9', stage: '#ece2ca', grid: '#ded2b7',
      accent: '#355e4e', warm: '#a3402f', text: '#2b251d', muted: '#7b6e59', title: '#241f18',
    },
    palette: ['#355e4e', '#a3402f', '#c9a227', '#6f7f8c'],
    orthographic: true,
    cameraZoom: 32,
    flatShading: true,
    showGrid: false,
    ambient: { intensity: 0.95, color: '#fff7e6' },
    keyLight: { intensity: 1.3, color: '#fff1d8' },
    accentLight: { intensity: 8, color: '#c9a227' },
    heroLight: { intensity: 6, flash: 10, distance: 14 },
  },
  'print-ink': {
    colors: {
      background: '#f2ead9', fog: '#f2ead9', stage: '#e7dcc6', grid: '#d8cab0',
      accent: '#c23a22', warm: '#1f3a5f', text: '#221f1a', muted: '#73685a', title: '#1b1916',
    },
    palette: ['#c23a22', '#1f3a5f', '#d9a441', '#2b2621'],
    orthographic: true,
    cameraZoom: 32,
    flatShading: true,
    showGrid: false,
    ambient: { intensity: 0.9, color: '#fff6e4' },
    keyLight: { intensity: 1.25, color: '#ffefd2' },
    accentLight: { intensity: 8, color: '#c23a22' },
    heroLight: { intensity: 6, flash: 9, distance: 14 },
  },
  'stage-3d': {
    colors: {
      background: '#0f1216', fog: '#121619', stage: '#171b20', grid: '#262c33',
      accent: '#f2c46d', warm: '#7fc8c0', text: '#f5f1e8', muted: '#a6a093', title: '#ffffff',
    },
    palette: ['#3d4650', '#b9aa8b', '#6f8f86', '#c97a5a'],
    orthographic: false,
    cameraZoom: 1,
    flatShading: false,
    showGrid: false,
    ambient: { intensity: 0.45, color: '#cfd8e2' },
    keyLight: { intensity: 1.9, color: '#fff1d4' },
    accentLight: { intensity: 48, color: '#f2c46d' },
    heroLight: { intensity: 22, flash: 42, distance: 22 },
  },
  'screen-type': {
    colors: {
      background: '#080b11', fog: '#080b11', stage: '#10141b', grid: '#1b2430',
      accent: '#7c8cff', warm: '#ff5a3c', text: '#f4f6fa', muted: '#98a4b2', title: '#ffffff',
    },
    palette: ['#18202c', '#bcc7d4', '#25263a', '#303448'],
    orthographic: false,
    cameraZoom: 1,
    flatShading: false,
    showGrid: true,
    ambient: { intensity: 0.25, color: '#aab8d0' },
    keyLight: { intensity: 1.25, color: '#dce7ff' },
    accentLight: { intensity: 80, color: '#7c8cff' },
    heroLight: { intensity: 24, flash: 60, distance: 24 },
  },
  'camera-real': {
    colors: {
      background: '#0a0b0c', fog: '#0c0d0f', stage: '#121416', grid: '#22262a',
      accent: '#d8d2c2', warm: '#b23a2c', text: '#f1ede4', muted: '#9b968a', title: '#f7f3ea',
    },
    palette: ['#2a2c2f', '#8f8a7f', '#4a4640', '#b23a2c'],
    orthographic: false,
    cameraZoom: 1,
    flatShading: false,
    showGrid: false,
    ambient: { intensity: 0.3, color: '#c9c4b8' },
    keyLight: { intensity: 1.1, color: '#f4efe2' },
    accentLight: { intensity: 22, color: '#d8d2c2' },
    heroLight: { intensity: 10, flash: 18, distance: 18 },
  },
  'toon-sprite': {
    colors: {
      background: '#f7e8d2', fog: '#f7e8d2', stage: '#efdcc0', grid: '#e2cfb1',
      accent: '#e0432f', warm: '#2b6cb0', text: '#1a1511', muted: '#6e5f4b', title: '#120f0c',
    },
    palette: ['#e0432f', '#2b6cb0', '#f0b429', '#1a1511'],
    orthographic: true,
    cameraZoom: 30,
    flatShading: true,
    showGrid: false,
    ambient: { intensity: 1, color: '#fff8ec' },
    keyLight: { intensity: 1.35, color: '#fff2da' },
    accentLight: { intensity: 10, color: '#f0b429' },
    heroLight: { intensity: 8, flash: 14, distance: 15 },
  },
};

const expandHex = (hex) => {
  const value = String(hex || '').trim().toLowerCase();
  const short = value.match(/^#([0-9a-f])([0-9a-f])([0-9a-f])$/);
  if (short) return `#${short[1]}${short[1]}${short[2]}${short[2]}${short[3]}${short[3]}`;
  return /^#[0-9a-f]{6}$/.test(value) ? value : null;
};

const rgbOf = (hex) => {
  const value = expandHex(hex);
  if (!value) return null;
  return {
    r: parseInt(value.slice(1, 3), 16),
    g: parseInt(value.slice(3, 5), 16),
    b: parseInt(value.slice(5, 7), 16),
  };
};

export const normalizePalette = (palette = []) => {
  const seen = new Set();
  const out = [];
  for (const candidate of palette) {
    const hex = expandHex(candidate);
    if (!hex || seen.has(hex)) continue;
    seen.add(hex);
    out.push(hex);
  }
  return out;
};

const accentScore = (hex) => {
  const rgb = rgbOf(hex);
  if (!rgb) return -1;
  const max = Math.max(rgb.r, rgb.g, rgb.b);
  const min = Math.min(rgb.r, rgb.g, rgb.b);
  const chroma = (max - min) / 255;
  const luminance = (0.2126 * rgb.r + 0.7152 * rgb.g + 0.0722 * rgb.b) / 255;
  if (luminance < 0.08 || luminance > 0.94) return -1;
  return chroma - Math.abs(luminance - 0.55) * 0.55;
};

export const pickAccent = (palette = [], fallback) => {
  const ranked = normalizePalette(palette)
    .map((hex) => ({ hex, score: accentScore(hex) }))
    .filter((entry) => entry.score > 0.06)
    .sort((a, b) => b.score - a.score || a.hex.localeCompare(b.hex));
  return ranked[0]?.hex || fallback;
};

const materialFor = (hex, family, base) => {
  const profile = MATERIAL_PROFILE[family];
  return {
    col: hex,
    emi: family === 'stage-3d' || family === 'screen-type' ? hex : base,
    ei: profile.ei,
    rough: profile.rough,
    metal: profile.metal,
  };
};

export const makeLemoTheme = (id, family = getLemoFamily(id), palette = []) => {
  const meta = FAMILY_META[family];
  if (!meta) throw new Error(`Unknown Lemo family "${family}" for style "${id}".`);
  const base = BASE_THEME[family];
  const parsed = normalizePalette(palette);
  const accent = pickAccent(parsed, base.colors.accent);
  const warm = pickAccent(parsed.filter((hex) => hex !== accent), base.colors.warm);
  const paletteSource = [...parsed, ...base.palette].filter(
    (hex, index, all) => all.indexOf(hex) === index
  ).slice(0, 4);
  const heroColor = family === 'stage-3d' || family === 'screen-type' ? accent : base.colors.title;

  return {
    id,
    family,
    guide: `shotcraft/lemo-opuscar/styles/${id}/STYLE.md`,
    grade: meta.grade,
    gradeStyle: meta.gradeStyle,
    colors: { ...base.colors, accent, warm },
    palette: paletteSource.map((hex) => materialFor(hex, family, accent)),
    hero: {
      color: heroColor,
      emissive: accent,
      emissiveIntensity: family === 'stage-3d' ? 0.5 : family === 'screen-type' ? 1.6 : 0,
      roughness: family === 'stage-3d' ? 0.4 : 0.85,
      metalness: family === 'stage-3d' ? 0.12 : 0,
    },
    heroLight: { ...base.heroLight },
    orthographic: base.orthographic,
    cameraZoom: base.cameraZoom,
    flatShading: base.flatShading,
    showGrid: base.showGrid,
    ambient: { ...base.ambient },
    keyLight: { ...base.keyLight },
    accentLight: { ...base.accentLight },
  };
};

export const validateTheme = (theme) => {
  if (!theme || typeof theme !== 'object') throw new Error('Theme must be an object.');
  if (typeof theme.id !== 'string' || !theme.id) throw new Error('Theme must have a string id.');
  if (!FAMILY_META[theme.family]) throw new Error(`Theme "${theme.id}" has unknown family "${theme.family}".`);
  if (!theme.colors || typeof theme.colors !== 'object') {
    throw new Error(`Theme "${theme.id}" must have colors.`);
  }
  for (const key of COLOR_KEYS) {
    if (!expandHex(theme.colors[key])) {
      throw new Error(`Theme "${theme.id}" color "${key}" must be a hex colour.`);
    }
  }
  if (!Array.isArray(theme.palette) || theme.palette.length === 0) {
    throw new Error(`Theme "${theme.id}" must have a non-empty palette.`);
  }
  for (const entry of theme.palette) {
    if (!entry || !expandHex(entry.col)) {
      throw new Error(`Theme "${theme.id}" palette entries must have a hex col.`);
    }
  }
  return theme;
};
