// Taxonomy for the 99 Lemo-Opuscar guides.
// A family is a presentation contract for BriefFilm, not a re-implementation of
// the guide's native medium (footage, shaders, stroke engines, rigs, GLTF…).
export const FAMILY_ORDER = [
  'flat-graphic',
  'paper-hand',
  'print-ink',
  'stage-3d',
  'screen-type',
  'camera-real',
  'toon-sprite',
];

export const FAMILY_STYLES = {
  'flat-graphic': [
    'art-deco', 'assembly-line-diagram', 'bauhaus-shapes', 'circuit-board',
    'flat-space-explainer', 'hardcore-info', 'instruction-manual', 'iso-infographic',
    'isometric-picture-book', 'memphis-diorama', 'pictogram-motion', 'pip-simulation',
    'silhouette-rhythm', 'stained-glass', 'stick-explainer', 'swiss-motion', 'transit-map',
  ],
  'paper-hand': [
    'blueprint', 'briefing-board', 'chalkboard', 'colored-pencil', 'crayon-book',
    'crayon-world', 'dataviz', 'gilded-illumination', 'impasto', 'ink-wash', 'ipad-sketch',
    'marker-paper', 'one-line', 'paper-lantern', 'paper-popup', 'papercut-red',
    'pen-plotter', 'sketchnote', 'spy-titles', 'urban-sketch', 'vintage-collage',
    'watercolor', 'whiteboard',
  ],
  'print-ink': [
    'comic-history', 'engraving', 'flow-field', 'halftone-dossier', 'kino-montage',
    'manga-panels', 'one-bit-dither', 'pop-art', 'risograph', 'scratch-film',
    'silent-film', 'silkscreen-poster', 'ukiyoe', 'woodcut',
  ],
  'stage-3d': [
    'brick-toy', 'data-physical', 'desktop-flythrough', 'dark-documentary',
    'firefly-pointillism', 'glass-product', 'hd-2d', 'lidar-survey', 'lowpoly-island',
    'map-explainer', 'neon-tubes', 'precise-mechanism', 'printed-long-take', 'teardown',
    'tilt-shift', 'white-model',
  ],
  'screen-type': [
    'ascii-crt', 'dark-keynote', 'hologram-hud', 'living-screencast', 'news-package',
    'oscilloscope-math', 'spreadsheet', 'text-flash-cuts',
  ],
  'camera-real': [
    'archive-lighttable', 'backrooms', 'caption-news', 'city-symphony', 'countdown',
    'double-exposure', 'microscope', 'newsreel', 'satellite-briefing', 'security-xray',
    'telestrator', 'thermal-camera', 'visual-investigation',
  ],
  'toon-sprite': [
    'cel-anime-80s', 'game-show', 'microgame', 'midcentury-toon', 'pixel-rpg',
    'rubber-hose', 'scifi-toon', 'shadow-puppet',
  ],
};

export const FAMILY_META = {
  'flat-graphic': {
    label: 'Flat graphic',
    grade: 'pastel',
    gradeStyle: 'lowpoly-island',
    category: 'typography',
    fit: {
      subjects: ['text', 'data', 'ui'],
      archetypes: ['explainer', 'title', 'promo'],
      categories: ['typography', 'data', 'interaction'],
      rhythm: ['vo', 'silent'],
    },
  },
  'paper-hand': {
    label: 'Paper & hand',
    grade: 'pastel',
    gradeStyle: 'lowpoly-island',
    category: 'typography',
    fit: {
      subjects: ['text', 'data', 'object'],
      archetypes: ['explainer', 'story', 'title'],
      categories: ['typography', 'opening', 'data'],
      rhythm: ['vo', 'silent'],
    },
  },
  'print-ink': {
    label: 'Print & ink',
    grade: 'pastel',
    gradeStyle: 'lowpoly-island',
    category: 'effects',
    fit: {
      subjects: ['text', 'data', 'object'],
      archetypes: ['story', 'title', 'explainer'],
      categories: ['effects', 'typography', 'opening'],
      rhythm: ['vo', 'silent', 'beat'],
    },
  },
  'stage-3d': {
    label: 'Stage 3D',
    grade: 'pastel',
    gradeStyle: 'lowpoly-island',
    category: 'effects',
    fit: {
      subjects: ['3d', 'object', 'motion'],
      archetypes: ['demo', 'story', 'explainer'],
      categories: ['effects', 'camera', 'opening'],
      rhythm: ['vo', 'beat', 'silent'],
    },
  },
  'screen-type': {
    label: 'Screen & type',
    grade: 'clean',
    gradeStyle: 'dark-keynote',
    category: 'ui-entrance',
    fit: {
      subjects: ['ui', 'text', 'data'],
      archetypes: ['promo', 'explainer', 'demo'],
      categories: ['ui-entrance', 'typography', 'data'],
      rhythm: ['vo', 'silent'],
    },
  },
  'camera-real': {
    label: 'Camera / real',
    grade: 'clean',
    gradeStyle: 'dark-keynote',
    category: 'opening',
    fit: {
      subjects: ['motion', 'object', 'data'],
      archetypes: ['story', 'explainer', 'promo'],
      categories: ['opening', 'interaction', 'data'],
      rhythm: ['vo', 'silent', 'beat'],
    },
  },
  'toon-sprite': {
    label: 'Toon & sprite',
    grade: 'pastel',
    gradeStyle: 'lowpoly-island',
    category: 'rhythm',
    fit: {
      subjects: ['motion', 'object', 'text'],
      archetypes: ['story', 'demo', 'promo'],
      categories: ['rhythm', 'effects', 'opening'],
      rhythm: ['beat', 'vo', 'silent'],
    },
  },
};

export const LEMO_STYLE_IDS = FAMILY_ORDER.flatMap((family) => FAMILY_STYLES[family]);

export const LEMO_FAMILY_OF = Object.freeze(
  LEMO_STYLE_IDS.reduce((map, id) => {
    const owners = FAMILY_ORDER.filter((family) => FAMILY_STYLES[family].includes(id));
    if (owners.length !== 1) {
      throw new Error(`Lemo style "${id}" must belong to exactly one family (found ${owners.length}).`);
    }
    map[id] = owners[0];
    return map;
  }, {})
);

export const getLemoFamily = (id) => {
  const family = LEMO_FAMILY_OF[id];
  if (!family) throw new Error(`Lemo style "${id}" is not in the family taxonomy.`);
  return family;
};
