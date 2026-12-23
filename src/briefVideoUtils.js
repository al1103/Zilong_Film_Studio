export function getBriefMetadata(script, fps = 30) {
  if (!script || !Array.isArray(script.beats) || script.beats.length === 0) {
    throw new Error('Brief video requires at least one beat.');
  }
  const defaultShot = Number(script.brief?.shot ?? 4.5);
  const beatFrames = script.beats.map((beat) => {
    const seconds = Number(beat.durationSeconds ?? beat.shotSeconds ?? defaultShot);
    if (!Number.isFinite(seconds) || seconds <= 0) {
      throw new Error(`Beat "${beat.id || beat.title || '?'}" must have a positive duration.`);
    }
    return Math.max(1, Math.round(seconds * fps));
  });
  const vertical = script.brief?.vertical ?? (script.brief?.format === '9:16');
  return {
    fps,
    durationInFrames: beatFrames.reduce((total, duration) => total + duration, 0),
    width: vertical ? 1080 : 1280,
    height: vertical ? 1920 : 720,
    beatFrames,
  };
}

// File-safe name for a title; Vietnamese marks are dropped.
export function slugify(title) {
  const slug = String(title)
    .normalize('NFD').replace(/[̀-ͯ]/g, '')
    .replace(/[đĐ]/g, 'd')
    .toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '')
    .slice(0, 48).replace(/-+$/g, '');
  return slug || 'brief';
}

export function getContainedImageSize(imageWidth, imageHeight, maxWidth, maxHeight) {
  const validSourceSize = Number.isFinite(imageWidth) && imageWidth > 0
    && Number.isFinite(imageHeight) && imageHeight > 0;
  const aspect = validSourceSize ? imageWidth / imageHeight : 16 / 9;
  const width = Math.min(maxWidth, maxHeight * aspect);
  const height = width / aspect;
  return { width: Math.floor(width), height: Math.floor(height) };
}

// One id rule for every stage (analysis, research, render) so a beat without
// an explicit id resolves to the same key everywhere.
export function briefBeatId(beat, index) {
  return beat?.id || `beat-${String(index + 1).padStart(2, '0')}`;
}

export function getSceneOverlayText(beat = {}) {
  return beat.title || beat.id || beat.narration || beat.summary || beat.description || '';
}

const clamp01 = (value) => Math.min(1, Math.max(0, value));

export function getBlueprintStage(beatIndex, beatCount, progress = 0) {
  const count = Math.max(1, Math.floor(Number(beatCount) || 1));
  const index = Math.min(count - 1, Math.max(0, Math.floor(Number(beatIndex) || 0)));
  const localProgress = clamp01(Number.isFinite(progress) ? progress : 0);
  const stage = (index + localProgress) / count;
  const reveal = (from, to) => clamp01((stage - from) / (to - from));
  return {
    stage,
    outline: reveal(0, 0.18),
    fortress: reveal(0.1, 0.3),
    trenches: reveal(0.28, 0.62),
    command: reveal(0.55, 0.76),
    timeline: reveal(0.56, 0.78),
    geneva: reveal(0.84, 1),
    impact: clamp01(1 - stage / 0.16),
  };
}

export function getBraceExpandState(localFrame, fps = 30) {
  const safeFps = Number.isFinite(fps) && fps > 0 ? fps : 30;
  const frame = Number.isFinite(localFrame) ? Math.max(0, localFrame) : 0;
  const timedFrame = Math.max(0, frame - 3);
  const t = clamp01(timedFrame / (safeFps * 0.8));
  const spring = t === 1 ? 1 : 1 - Math.exp(-7 * t) * Math.cos(t * Math.PI * 2.4);
  const spread = 27 * spring;
  const left = 50 - spread;
  const right = 50 + spread;
  const settle = 1 - (1 - t) ** 3;
  return {
    t,
    left,
    right,
    captionLeft: left + 0.7,
    captionWidth: Math.max(0, right - left - 1.4),
    tracking: -4 + settle * 5,
    braceScale: 0.58 + Math.min(1.15, spring) * 0.42,
    reveal: spring,
  };
}

export function getBraceTitleFontSize(text, width, minDimension) {
  const preferred = minDimension * 0.048;
  const normalized = String(text ?? '').replace(/\s+/g, ' ').trim();
  const characters = Array.from(normalized).length;
  if (characters === 0 || preferred <= 0) return preferred;
  const maxWidth = Math.max(1, width * 0.46);
  return Math.min(preferred, maxWidth / (characters * 0.66));
}

const normalizeText = (value) => String(value ?? '')
  .normalize('NFKD')
  .replace(/[\u0300-\u036f]/g, '')
  .replace(/đ/g, 'd')
  .replace(/Đ/g, 'D')
  .toLowerCase()
  .replace(/[^a-z0-9]+/g, ' ')
  .replace(/\s+/g, ' ')
  .trim();

const phraseIn = (source, cue) => {
  const normalizedCue = normalizeText(cue);
  if (!normalizedCue) return false;
  if (!/[a-z]/.test(normalizedCue)) return source.includes(normalizedCue);
  const escaped = normalizedCue.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  return new RegExp(`(?:^|[^a-z0-9])${escaped}(?:[^a-z0-9]|$)`).test(source);
};

const beatTerms = (beat = {}) => [
  beat.title, beat.id, beat.summary, beat.narration, beat.description,
  ...(Array.isArray(beat.focus) ? beat.focus : []),
  ...(Array.isArray(beat.categories) ? beat.categories : []),
].filter((item) => typeof item === 'string');

const scriptTerms = (script = {}) => [
  script.title,
  script.brief?.title, script.brief?.summary, script.brief?.description,
  ...(Array.isArray(script.beats) ? script.beats.flatMap(beatTerms) : []),
].filter((item) => typeof item === 'string');

// History cues alone are ambiguous ("marketing campaign", "price war",
// "chiến dịch quảng cáo"), so a brief also needs a military/era context cue or
// a pre-2000 year before it is treated as historical.
const HISTORY_TERMS = ['battle', 'war', 'campaign', 'siege', 'chien dich', 'tran chien', 'cuoc chien', 'khang chien'];
const HISTORY_CONTEXT_TERMS = [
  'army', 'armies', 'troops', 'soldier', 'soldiers', 'artillery', 'infantry', 'regiment',
  'fortress', 'fortified', 'garrison', 'invasion', 'surrender', 'occupation', 'colonial',
  'quan doi', 'bo doi', 'quan dich', 'linh', 'phao binh', 'cu diem', 'dau hang',
  'xam luoc', 'thuc dan', 'chien thang', 'tuong',
];
const PRE_2000_YEAR = /(?:^|[^0-9])1[0-9]{3}(?:[^0-9]|$)/;
const VALLEY_SETTING_TERMS = ['dien bien phu', 'muong thanh', 'thung lung', 'valley'];
const TERRAIN_SETTING_TERMS = [
  'mountain', 'nui', 'ridge', 'hill', 'doi', 'jungle', 'rung', 'plain', 'dong bang',
  'river', 'song', 'coast', 'bien', 'desert', 'sa mac', 'terrain', 'dia hinh',
];
const NEGOTIATION_TERMS = ['geneva', 'treaty', 'negotiation', 'dam phan', 'hoi nghi', 'hiep dinh'];
// "thất thủ" names a command post falling, not necessarily the capture itself,
// so it stays out of the capture cues; "bị bắt"/17:30 remain explicit captures.
const CAPTURE_TERMS = ['captured', 'capture', '17:30', 'failed', 'defeat', 'bi bat', 'chiem duoc'];
const COMMAND_TERMS = ['command post', 'command', 'bunker', 'so chi huy', 'chi huy', 'ham'];
const TRENCH_TERMS = ['trench', 'trenches', 'encircle', 'encirclement', 'siege', 'dao hao', 'vong vay', 'bao vay'];
const AIR_SUPPLY_TERMS = ['air supply', 'aerial supply', 'airdrop', 'air drop', 'tiep te duong khong'];
const DURATION_TERMS = ['56', 'day', 'days', 'ngay', 'ngay dem'];
const OPENING_TERMS = ['opening', '13 march', '13/3', 'mo man', 'assault', 'tan cong', 'khai hoa', 'mo dau'];

const hasAnyTerm = (source, terms) => terms.some((term) => phraseIn(source, term));

// Recognises an explicitly historical brief from the user's own text. It does
// not infer history from images, research results, or the selected style.
export function isHistoricalBrief(script) {
  const text = normalizeText(scriptTerms(script).join(' '));
  if (!hasAnyTerm(text, HISTORY_TERMS)) return false;
  return hasAnyTerm(text, HISTORY_CONTEXT_TERMS) || PRE_2000_YEAR.test(text);
}

// The native blueprint sheet is a drawing of one battle: its labels (Mường Thanh, 13/3, 7/5,
// Geneva) are part of the picture. On any other topic it would state facts the brief never made.
export function fitsBlueprintSheet(script) {
  return phraseIn(normalizeText(scriptTerms(script).join(' ')), 'dien bien phu');
}

const detectSetting = (source) => {
  if (hasAnyTerm(source, VALLEY_SETTING_TERMS)) return 'fortified-mountain-valley';
  if (hasAnyTerm(source, TERRAIN_SETTING_TERMS)) return 'terrain';
  return 'battlefield';
};

const detectAction = (source) => {
  if (hasAnyTerm(source, NEGOTIATION_TERMS)) return 'negotiation';
  if (hasAnyTerm(source, CAPTURE_TERMS)) return 'capture';
  if (hasAnyTerm(source, COMMAND_TERMS)) return 'command-post';
  if (hasAnyTerm(source, TRENCH_TERMS)) return 'trench-advance';
  if (hasAnyTerm(source, AIR_SUPPLY_TERMS)) return 'air-supply';
  if (hasAnyTerm(source, DURATION_TERMS)) return 'duration';
  if (hasAnyTerm(source, OPENING_TERMS)) return 'opening';
  return 'campaign';
};

// Deterministic, content-derived descriptor for the procedural historical
// diorama. Every field comes from the brief; the renderer adds no names,
// dates, or claims that were not supplied.
export function getHistoricalScenePlan(script, beat = {}) {
  const beats = Array.isArray(script?.beats) ? script.beats : [];
  const beatIndex = Math.max(0, beats.indexOf(beat));
  const beatText = normalizeText(beatTerms(beat).join(' '));
  const scriptText = normalizeText(scriptTerms(script).join(' '));
  const historical = isHistoricalBrief(script);
  // The action comes from this beat's own fields; the setting also reads the
  // script title so one named valley keeps a consistent terrain all film.
  return {
    historical,
    action: historical ? detectAction(beatText) : 'campaign',
    setting: historical ? detectSetting(`${scriptText} ${beatText}`) : 'generic',
    title: getSceneOverlayText(beat),
    beatId: briefBeatId(beat, beatIndex),
    beatIndex,
    beatCount: Math.max(1, beats.length),
    disclosure: 'TÁI DỰNG 3D MINH HOẠ',
    visualContext: beat.visualContext || null,
  };
}

export function findActiveBeat(script, frame, fps = 30) {
  const { beatFrames } = getBriefMetadata(script, fps);
  let start = 0;
  for (let index = 0; index < beatFrames.length; index++) {
    const end = start + beatFrames[index];
    if (frame < end || index === beatFrames.length - 1) {
      return { beat: script.beats[index], index, start, end, localFrame: frame - start };
    }
    start = end;
  }
  throw new Error('Could not find the active brief beat.');
}

// Maps a beat-local frame onto the baked simulation range. Endpoints are
// inclusive, so every beat replays the full sim once instead of freezing after
// the 10-second track.
export function mapBeatFrameToSceneFrame(localFrame, beatFrameCount, sceneFrameCount) {
  if (!Number.isFinite(localFrame)) {
    throw new Error('mapBeatFrameToSceneFrame requires a finite localFrame.');
  }
  if (!Number.isFinite(beatFrameCount) || beatFrameCount < 1) {
    throw new Error('mapBeatFrameToSceneFrame requires beatFrameCount >= 1.');
  }
  if (!Number.isFinite(sceneFrameCount) || sceneFrameCount < 1) {
    throw new Error('mapBeatFrameToSceneFrame requires sceneFrameCount >= 1.');
  }
  const lastBeatFrame = Math.max(0, Math.floor(beatFrameCount) - 1);
  const lastSceneFrame = Math.max(0, Math.floor(sceneFrameCount) - 1);
  if (lastBeatFrame === 0 || lastSceneFrame === 0) return 0;
  const clamped = Math.min(lastBeatFrame, Math.max(0, Math.floor(localFrame)));
  return Math.round((clamped / lastBeatFrame) * lastSceneFrame);
}

// ---- Narration and captions -------------------------------------------------
// Narration audio starts NARRATION_LEAD seconds into its beat; captions use the
// same lead so the words on screen follow the voice.
export const NARRATION_LEAD = 0.25;
export const NARRATION_TAIL = 0.45;

const VIETNAMESE_MARKS = /[ăâđêôơưàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]/i;

export function narrationLanguage(text = '') {
  return VIETNAMESE_MARKS.test(String(text)) ? 'vi' : 'en';
}

// Seconds a beat needs so its narration fits: lead + speech + tail, never shorter
// than the duration the brief already asked for, rounded up to a whole frame.
export function narratedBeatSeconds(requestedSeconds, speechSeconds, fps = 30) {
  const requested = Number(requestedSeconds);
  const speech = Number(speechSeconds);
  const needed = Number.isFinite(speech) && speech > 0 ? NARRATION_LEAD + speech + NARRATION_TAIL : 0;
  const seconds = Math.max(Number.isFinite(requested) && requested > 0 ? requested : 0, needed);
  if (seconds <= 0) throw new Error('A beat needs a requested duration or narration audio.');
  return Math.ceil(seconds * fps - 1e-6) / fps;
}

// Fit mode (docs/longform.md): a beat lasts as long as its narration plus a
// short tail, never a fixed grid, so the film has no silent stretches. The
// beat's own event times (at, until, then[].at) are scaled by the same factor,
// so the picture keeps its place against the words. A beat marked "hold" keeps
// its requested length (a deliberate pause the brief wants).
export const FIT_TAIL = 1.0;
export const FIT_MIN_SECONDS = 4;

export function fitsBeats(script) {
  if (typeof script?.fitBeats === 'boolean') return script.fitBeats;
  return script?.genre === 'longform';
}

const scaleTime = (value, k) => (typeof value === 'number' ? Number((value * k).toFixed(3)) : value);

export function scaleBeatEvents(events, k) {
  if (!Array.isArray(events) || k === 1) return events;
  return events.map((event) => {
    if (!event || typeof event !== 'object') return event;
    const out = { ...event };
    for (const key of ['at', 'until']) if (key in out) out[key] = scaleTime(out[key], k);
    if (Array.isArray(out.then)) out.then = out.then.map((step) => (step && typeof step === 'object' && 'at' in step ? { ...step, at: scaleTime(step.at, k) } : step));
    return out;
  });
}

export function fitBeatToNarration(beat, requestedSeconds, speechSeconds, { fps = 30, tail = FIT_TAIL, min = FIT_MIN_SECONDS } = {}) {
  const requested = Number(requestedSeconds);
  const speech = Number(speechSeconds);
  if (beat?.hold || !(speech > 0)) {
    return { ...beat, durationSeconds: Number(narratedBeatSeconds(requested, speech, fps).toFixed(4)) };
  }
  const want = Math.max(Number(beat?.minSeconds ?? min), NARRATION_LEAD + speech + (beat?.tail ?? tail));
  const seconds = Math.ceil(want * fps - 1e-6) / fps;
  const k = requested > 0 ? seconds / requested : 1;
  return { ...beat, durationSeconds: Number(seconds.toFixed(4)), events: scaleBeatEvents(beat.events, k) };
}

// Silent stretches between one beat's narration and the next one's, in film
// seconds. Beats marked "hold" are skipped (the pause is deliberate).
export function narrationGaps(beats, fps = 30) {
  const gaps = [];
  let t = 0;
  let lastEnd = null;
  let lastHold = false;
  beats.forEach((beat, index) => {
    const start = t;
    const seconds = Math.max(1, Math.round(Number(beat.durationSeconds) * fps)) / fps;
    const speech = Number(beat.narrationSeconds);
    if (speech > 0) {
      const voiceStart = start + NARRATION_LEAD;
      if (lastEnd !== null && !lastHold && !beat.hold) gaps.push({ beat: index, start: lastEnd, end: voiceStart, seconds: voiceStart - lastEnd });
      lastEnd = voiceStart + speech;
      lastHold = Boolean(beat.hold);
    }
    t = start + seconds;
  });
  return gaps;
}

// Splits narration into short caption chunks: sentences first, then even
// groups of at most maxWords words (2–4 per line, docs/retention-rules.md),
// each within maxChars (one line at 4.5% of a 1080px frame).
export const CAPTION_MAX_WORDS = 4;

export function chunkCaption(text = '', maxChars = 32, maxWords = CAPTION_MAX_WORDS) {
  const sentences = String(text).replace(/\s+/g, ' ').trim().split(/(?<=[.!?…;:])\s+/).filter(Boolean);
  const chunks = [];
  for (const sentence of sentences) {
    const words = sentence.split(' ');
    const lines = Math.ceil(words.length / maxWords);
    let index = 0;
    for (let line = 0; line < lines; line += 1) {
      const size = Math.ceil((words.length - index) / (lines - line));
      let group = words.slice(index, index + size);
      index += size;
      // A group too wide for one line is split greedily by characters.
      let current = '';
      for (const word of group) {
        if (current && current.length + 1 + word.length > maxChars) {
          chunks.push(current);
          current = word;
        } else {
          current = current ? `${current} ${word}` : word;
        }
      }
      if (current) chunks.push(current);
    }
  }
  // Avoid a dangling one-word chunk when it fits on the previous one.
  for (let i = chunks.length - 1; i > 0; i -= 1) {
    const merged = `${chunks[i - 1]} ${chunks[i]}`;
    if (!chunks[i].includes(' ') && merged.split(' ').length <= maxWords && merged.length <= maxChars + 6) {
      chunks[i - 1] = merged;
      chunks.splice(i, 1);
    }
  }
  return chunks;
}

// Caption cues for one beat in beat-local frames. Speech time is shared between
// chunks by character count; without a measured speech length the cues spread
// over the beat between the lead and the tail.
export function getCaptionCues(beat = {}, beatFrames, fps = 30, maxChars = 32) {
  const chunks = chunkCaption(beat.narration, maxChars);
  if (!chunks.length || !(beatFrames > 0)) return [];
  const start = Math.round(NARRATION_LEAD * fps);
  const measured = Number(beat.narrationSeconds);
  const available = Math.max(1, beatFrames - start - Math.round(NARRATION_TAIL * fps));
  const speechFrames = Number.isFinite(measured) && measured > 0
    ? Math.min(available, Math.round(measured * fps))
    : available;
  const total = chunks.reduce((sum, chunk) => sum + chunk.length, 0);
  let consumed = 0;
  return chunks.map((text, index) => {
    const from = start + Math.round((consumed / total) * speechFrames);
    consumed += text.length;
    const to = index === chunks.length - 1
      ? Math.min(beatFrames, start + speechFrames + Math.round(0.2 * fps))
      : start + Math.round((consumed / total) * speechFrames);
    return { text, startFrame: from, endFrame: Math.max(from + 1, to) };
  });
}

export function findActiveCaption(cues, localFrame) {
  return cues.find((cue) => localFrame >= cue.startFrame && localFrame < cue.endFrame) || null;
}

// Narration captions, timed by getCaptionCues. They sit in the 9:16 safe zone:
// above the bottom 22% (platform UI), clear of the right 14% (action buttons),
// white on a dark plate so contrast stays well above 4.5:1 on any frame.
export function captionLayout(width, height) {
  const vertical = height > width;
  return {
    fontSize: Math.round(vertical ? width * 0.05 : height * 0.055),
    left: Math.round(width * (vertical ? 0.08 : 0.1)),
    right: Math.round(width * (vertical ? 0.14 : 0.1)),
    bottom: Math.round(height * (vertical ? 0.22 : 0.1)),
  };
}

