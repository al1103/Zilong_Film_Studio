// Pure, explainable choice between the DOM presentation layer and the
// Three.js backdrop. Any scored scene cue prefers Three when the renderer
// supports it; a no-cue tie falls back to DOM. Every input is deterministic.
const THREE_SUBJECTS = new Set(['3d', 'object']);
const DOM_SUBJECTS = new Set(['data', 'text', 'ui']);
const DOM_FAMILIES = new Set([
  'screen-type', 'flat-graphic', 'paper-hand', 'print-ink', 'camera-real', 'toon-sprite',
]);
const THREE_CATEGORIES = new Map([['camera', 2], ['3d', 2], ['effects', 1], ['motion', 1]]);
const DOM_CATEGORIES = new Set(['data', 'typography', 'interaction', 'ui-entrance', 'opening', 'rhythm']);

const THREE_CUES = [
  '3d', 'three-dimensional', 'spatial', 'space', 'depth', 'perspective', 'orbit', 'rotate',
  'rotation', 'camera', 'model', 'object', 'assembly', 'teardown', 'exploded', 'explode',
  'volume', 'geometry', 'parallax', 'physical', 'không gian', 'mô hình', 'vật thể',
  'xoay', 'chiều sâu', 'lắp ráp', 'tháo',
];

const DOM_CUES = [
  'data', 'table', 'chart', 'graph', 'list', 'label', 'text', 'caption', 'narration',
  'voiceover', 'number', 'statistic', 'typography', 'document', 'bảng', 'chữ', 'số liệu',
  'biểu đồ', 'danh sách', 'nhãn', 'văn bản', 'thuyết minh', 'ghi chú', 'dữ liệu',
];

const asList = (value) => (Array.isArray(value) ? value.filter((item) => typeof item === 'string') : []);

const normalizeText = (value) => String(value ?? '')
  .normalize('NFKD')
  .replace(/[\u0300-\u036f]/g, '')
  .replace(/đ/g, 'd')
  .replace(/Đ/g, 'D')
  .toLowerCase()
  .replace(/[^a-z0-9\u4e00-\u9fff]+/g, ' ')
  .replace(/\s+/g, ' ')
  .trim();

const escapeRegex = (value) => value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

const phraseIn = (source, cue) => {
  const normalizedCue = normalizeText(cue);
  if (!normalizedCue) return false;
  if (!/[a-z]/.test(normalizedCue)) return source.includes(normalizedCue);
  return new RegExp(`(?:^|[^a-z0-9])${escapeRegex(normalizedCue)}(?:[^a-z0-9]|$)`).test(source);
};

export function chooseRenderMode(brief = {}, beats = [], hints = {}) {
  let dom = 0;
  let three = 0;
  const why = [];

  const subject = typeof brief.subject === 'string' ? brief.subject : '';
  if (THREE_SUBJECTS.has(subject)) {
    three += 3;
    why.push(`3D +3: chủ thể ${subject}`);
  }
  if (DOM_SUBJECTS.has(subject)) {
    dom += 3;
    why.push(`DOM +3: chủ thể ${subject}`);
  }

  const family = typeof hints.family === 'string' ? hints.family : '';
  if (family === 'stage-3d') {
    three += 3;
    why.push('3D +3: family stage-3d');
  }
  if (DOM_FAMILIES.has(family)) {
    dom += 2;
    why.push(`DOM +2: family ${family}`);
  }

  const category = typeof hints.category === 'string' ? hints.category : '';
  if (THREE_CATEGORIES.has(category)) {
    const points = THREE_CATEGORIES.get(category);
    three += points;
    why.push(`3D +${points}: category ${category}`);
  }
  if (DOM_CATEGORIES.has(category)) {
    dom += 2;
    why.push(`DOM +2: category ${category}`);
  }

  const hintSubjects = asList(hints.subjects);
  for (const item of THREE_SUBJECTS) {
    if (hintSubjects.includes(item)) {
      three += 1;
      why.push(`3D +1: subject hint ${item}`);
    }
  }
  for (const item of DOM_SUBJECTS) {
    if (hintSubjects.includes(item)) {
      dom += 1;
      why.push(`DOM +1: subject hint ${item}`);
    }
  }

  const beatList = Array.isArray(beats) ? beats : [];
  let beatThree = 0;
  let beatDom = 0;
  for (const beat of beatList) {
    for (const beatCategory of asList(beat?.categories)) {
      if (THREE_CATEGORIES.has(beatCategory) && beatThree < 2) {
        beatThree += 1;
      }
      if (DOM_CATEGORIES.has(beatCategory) && beatDom < 2) {
        beatDom += 1;
      }
    }
  }
  if (beatThree) {
    three += beatThree;
    why.push(`3D +${beatThree}: beat category cue`);
  }
  if (beatDom) {
    dom += beatDom;
    why.push(`DOM +${beatDom}: beat category cue`);
  }

  const text = normalizeText([
    brief.title, brief.summary, brief.description,
    ...beatList.flatMap((beat) => [beat?.title, beat?.summary, beat?.narration, beat?.description, ...(asList(beat?.focus))]),
  ].filter(Boolean).join(' '));

  const matchedThree = THREE_CUES.filter((cue) => phraseIn(text, cue)).slice(0, 3);
  if (matchedThree.length) {
    three += matchedThree.length;
    why.push(`3D +${matchedThree.length}: ${matchedThree.map((cue) => `"${cue}"`).join(', ')}`);
  }
  const matchedDom = DOM_CUES.filter((cue) => phraseIn(text, cue)).slice(0, 3);
  if (matchedDom.length) {
    dom += matchedDom.length;
    why.push(`DOM +${matchedDom.length}: ${matchedDom.map((cue) => `"${cue}"`).join(', ')}`);
  }

  const threeAvailable = hints.threeAvailable !== false;
  if (!threeAvailable) {
    why.push(hints.threeUnavailableReason || 'Three.js không khả dụng cho renderer này → giữ DOM');
  } else if (three > 0) {
    why.push('ưu tiên Three.js: có cue cảnh 3D và renderer khả dụng');
  } else if (three === dom) {
    why.push('hoà điểm → mặc định DOM');
  }
  return {
    mode: threeAvailable && three > 0 ? '3d' : 'dom',
    scores: { dom, three },
    why,
  };
}
