import { LEMO_STYLE_IDS, getLemoFamily } from './lemoFamilies.js';
import { makeLemoTheme, validateTheme } from './lemoThemes.js';

const BUILT_IN_IDS = ['lowpoly-island', 'dark-keynote', 'neon-tubes'];

const derivedPresets = Object.fromEntries(
  LEMO_STYLE_IDS
    .filter((id) => !BUILT_IN_IDS.includes(id))
    .map((id) => [id, validateTheme(makeLemoTheme(id, getLemoFamily(id)))])
);

export const STYLE_PRESETS = {
  ...derivedPresets,
  'lowpoly-island': {
    id: 'lowpoly-island',
    family: 'stage-3d',
    gradeStyle: 'lowpoly-island',
    guide: 'shotcraft/lemo-opuscar/styles/lowpoly-island/STYLE.md',
    grade: 'pastel',
    fit: {
      subjects: ['3d', 'object', 'motion'],
      archetypes: ['demo', 'story', 'explainer'],
      keywords: ['3d', 'isometric', 'low-poly', 'miniature', 'world', 'geometry', 'landscape', 'hình khối', 'thế giới', 'địa hình'],
    },
    orthographic: true,
    cameraZoom: 34,
    colors: {
      background: '#a9c9df',
      fog: '#a9c9df',
      stage: '#718d78',
      grid: '#819b82',
      accent: '#f5d789',
      warm: '#f2c46d',
      text: '#f5f3e8',
      muted: '#e1e9df',
      title: '#ffffff',
    },
    palette: [
      { col: '#829b79', emi: '#829b79', ei: 0, rough: 0.9, metal: 0 },
      { col: '#d8c79e', emi: '#d8c79e', ei: 0, rough: 0.9, metal: 0 },
      { col: '#8fb8b1', emi: '#8fb8b1', ei: 0, rough: 0.9, metal: 0 },
      { col: '#d98c70', emi: '#d98c70', ei: 0, rough: 0.9, metal: 0 },
    ],
    hero: { color: '#f4d06f', emissive: '#f4d06f', emissiveIntensity: 0.15, roughness: 0.85, metalness: 0 },
    heroLight: { intensity: 18, flash: 24, distance: 18 },
    flatShading: true,
    showGrid: false,
    ambient: { intensity: 0.75, color: '#f5f1dc' },
    keyLight: { intensity: 2.1, color: '#fff3d8' },
    accentLight: { intensity: 25, color: '#91c7bd' },
  },
  'dark-keynote': {
    id: 'dark-keynote',
    family: 'screen-type',
    gradeStyle: 'dark-keynote',
    guide: 'shotcraft/lemo-opuscar/styles/dark-keynote/STYLE.md',
    grade: 'clean',
    fit: {
      subjects: ['ui', 'text', 'data', 'object'],
      archetypes: ['promo', 'demo', 'explainer'],
      keywords: ['software', 'interface', 'product', 'precision', 'grid', 'number', 'launch', 'giao diện', 'phần mềm', 'sản phẩm'],
    },
    orthographic: false,
    cameraZoom: 1,
    colors: {
      background: '#080b11',
      fog: '#080b11',
      stage: '#0d1118',
      grid: '#18212c',
      accent: '#8b7cff',
      warm: '#8b7cff',
      text: '#f3f5f8',
      muted: '#9aa6b5',
      title: '#ffffff',
    },
    palette: [
      { col: '#18202c', emi: '#111a25', ei: 0.2, rough: 0.6, metal: 0.18 },
      { col: '#bcc7d4', emi: '#293444', ei: 0.18, rough: 0.55, metal: 0.12 },
      { col: '#25263a', emi: '#8b7cff', ei: 0.9, rough: 0.4, metal: 0.2 },
      { col: '#303448', emi: '#8b7cff', ei: 0.9, rough: 0.4, metal: 0.2 },
    ],
    hero: { color: '#171321', emissive: '#8b7cff', emissiveIntensity: 2.4, roughness: 0.35, metalness: 0.25 },
    heroLight: { intensity: 24, flash: 60, distance: 24 },
    flatShading: false,
    showGrid: true,
    ambient: { intensity: 0.25, color: '#aab8d0' },
    keyLight: { intensity: 1.25, color: '#dce7ff' },
    accentLight: { intensity: 80, color: '#8b7cff' },
  },
  'neon-tubes': {
    id: 'neon-tubes',
    family: 'stage-3d',
    gradeStyle: 'neon-tubes',
    guide: 'shotcraft/lemo-opuscar/styles/neon-tubes/STYLE.md',
    grade: 'glow',
    fit: {
      subjects: ['motion', 'object', '3d', 'data'],
      archetypes: ['demo', 'story', 'explainer'],
      keywords: ['sound', 'audio', 'music', 'waveform', 'night', 'neon', 'sign', 'glow', 'noise', 'âm thanh', 'phổ', 'tần số', 'sóng', 'giọng', 'hát', 'quán'],
    },
    orthographic: false,
    cameraZoom: 1,
    colors: {
      background: '#05070d',
      fog: '#080b12',
      stage: '#0a101a',
      grid: '#101e2b',
      accent: '#1ff2d9',
      warm: '#ff2a08',
      text: '#eef8fa',
      muted: '#86a6b5',
      title: '#ffffff',
    },
    palette: [
      { col: '#10202b', emi: '#153544', ei: 0.7, rough: 0.4, metal: 0.25 },
      { col: '#9cc8d1', emi: '#4b8797', ei: 0.7, rough: 0.32, metal: 0.18 },
      { col: '#0b3c42', emi: '#1ff2d9', ei: 2.8, rough: 0.22, metal: 0.3 },
      { col: '#4d1721', emi: '#ff2a08', ei: 2.6, rough: 0.22, metal: 0.3 },
    ],
    hero: { color: '#140c1b', emissive: '#1ff2d9', emissiveIntensity: 4.2, roughness: 0.2, metalness: 0.38 },
    heroLight: { intensity: 110, flash: 260, distance: 30 },
    flatShading: false,
    showGrid: true,
    ambient: { intensity: 0.18, color: '#8fb6cf' },
    keyLight: { intensity: 1.35, color: '#cfe6ff' },
    accentLight: { intensity: 145, color: '#1ff2d9' },
  },
};

export function getStylePreset(style = 'lowpoly-island') {
  const preset = STYLE_PRESETS[style];
  if (!preset) {
    throw new Error(`Unsupported Lemo-Opuscar style "${style}". Supported: ${Object.keys(STYLE_PRESETS).join(', ')}`);
  }
  return preset;
}
