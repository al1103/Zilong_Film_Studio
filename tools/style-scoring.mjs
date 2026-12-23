const FOCUS = {
  'phổ': ['波形', '声纹', '数据'],
  'tần số': ['波形', '曲线', '数据'],
  'đỉnh': ['尖峰', '峰值', '高点', '标记'],
  'sóng': ['波形', '声纹', '声音'],
  'âm thanh': ['声音', '音频', '录音', '声纹', '波形'],
  'giọng': ['声纹', '录音', '语音'],
  'hát': ['语音', '录音', '声纹'],
  'hash': ['代码', '字符', '等宽'],
  'mã': ['代码', '字符', '数字'],
  'dữ liệu': ['数据', '图表', '信息'],
  database: ['列表', '索引', '搜索'],
  'tra cứu': ['搜索', '检索', '列表'],
  quán: ['声音', '场景'],
  'ồn': ['噪声', '噪音'],
  'điện thoại': ['手机', '界面', '设备'],
  'so sánh': ['对比', '前后', '差异'],
  khác: ['对比', '差异', '变化'],
  'vân tay': ['指纹'],
  kết: ['收尾', '结尾'],
  mở: ['开场'],
  vẽ: ['绘制', '线', '画'],
  'đồ hoạ': ['图形', '图表', '图形化'],
};

const STOPWORDS = new Set([
  'the', 'and', 'a', 'an', 'of', 'to', 'in', 'on', 'for', 'with', 'is', 'are', 'be',
  'this', 'that', 'it', 'its', 'as', 'by', 'or', 'from', 'at', 'we', 'you', 'they',
  'our', 'your', 'their', 'not', 'no', 'can', 'will', 'into', 'over', 'under', 'when',
  'cac', 'nhung', 'va', 'la', 'cua', 'cho', 'trong', 'mot', 'voi', 'thi', 'ma', 'nhu',
  'de', 'khi', 'tu', 'den', 'ra', 'vao', 'co', 'khong', 'duoc', 'nay', 'do', 'cung',
  'rat', 'hon', 'nhat', 'cai', 'viet', 'ban', 'nguoi',
]);

// The scorers compare every style with every keyword, so the same few thousand strings come back
// hundreds of times: these pure helpers remember their answers.
const remember = (fn) => {
  const known = new Map();
  return (key) => {
    if (!known.has(key)) known.set(key, fn(key));
    return known.get(key);
  };
};

const normalizeText = remember((value) => String(value ?? '')
  .normalize('NFKD')
  .replace(/[\u0300-\u036f]/g, '')
  .replace(/đ/g, 'd')
  .replace(/Đ/g, 'D')
  .toLowerCase()
  .replace(/[^a-z0-9\u4e00-\u9fff]+/g, ' ')
  .replace(/\s+/g, ' ')
  .trim());

const tokensOf = (value) => normalizeText(value)
  .split(' ')
  .filter((token) => token.length > 1 && !STOPWORDS.has(token));

const escapeRegex = (value) => value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

const wordPattern = remember((normalized) => new RegExp(`(?:^|[^a-z0-9])${escapeRegex(normalized)}(?:[^a-z0-9]|$)`));

const phraseIn = (source, keyword) => {
  const normalizedKeyword = normalizeText(keyword);
  if (!normalizedKeyword) return false;
  if (!/[a-z]/.test(normalizedKeyword)) return source.includes(normalizedKeyword);
  return wordPattern(normalizedKeyword).test(source);
};

const CONCEPTS = [
  ['âm thanh', 'am thanh', 'audio', 'sound', 'music', 'voice', 'noise', 'speech', 'soundtrack', 'giọng', 'hát', 'nhạc', 'ồn', '录音', '声音', '音频', '音乐', '语音', '噪音'],
  ['phổ', 'pho', 'spectrum', 'frequency', 'waveform', 'wave', 'sóng', 'song', 'tần số', 'tan so', '波形', '频谱', '频率', '曲线'],
  ['đỉnh', 'dinh', 'peak', 'peaks', 'spike', 'maximum', '峰值', '尖峰', '高点'],
  ['hash', 'fingerprint', 'vân tay', 'van tay', 'checksum', '指纹', '哈希', 'identity'],
  ['database', 'tra cứu', 'tra cuu', 'search', 'index', 'lookup', 'list', '数据库', '搜索', '索引', '列表'],
  ['so sánh', 'so sanh', 'compare', 'comparison', 'match', 'matching', 'difference', 'contrast', '对比', '比较', '差异', '匹配'],
  ['điện thoại', 'dien thoai', 'phone', 'smartphone', 'device', '界面', '手机', '设备'],
  ['dữ liệu', 'du lieu', 'data', 'chart', 'graph', 'number', 'statistic', 'numbers', '数据', '图表', '信息', '数字'],
  ['mở', 'mo', 'open', 'opening', 'intro', '开场', '开头'],
  ['kết', 'ket', 'close', 'closing', 'ending', 'outro', '收尾', '结尾'],
  ['vẽ', 've', 'draw', 'drawing', 'line', 'sketch', '绘制', '线', '画'],
  ['quán', 'quan', 'scene', 'location', 'place', '场景'],
];

const UNSAFE_ALIASES = new Set(['on', 'hat', 'song', 'mo', 've', 'ban', 'co', 'do', 'ra', 'vao', 'mot', 'no']);

const isSafeAlias = remember((alias) => {
  const normalized = normalizeText(alias);
  if (!normalized || UNSAFE_ALIASES.has(normalized)) return false;
  return normalized.length >= 3 || /\d/.test(normalized) || /[\u4e00-\u9fff]/.test(normalized);
});

const safeTerms = (terms) => terms.filter(isSafeAlias);

const FOCUS_NORMALIZED = Object.fromEntries(
  Object.entries(FOCUS).map(([key, values]) => [normalizeText(key), values])
);

const conceptFor = remember((term) => CONCEPTS.find((terms) =>
  safeTerms(terms).some((candidate) => phraseIn(normalizeText(term), candidate))
));

const textOf = (style) =>
  [style.summary, style.use, style.description, style.label].filter(Boolean).join(' ');

export function createShotcraftScorer(styles) {
  const texts = styles.map(textOf);
  const normalizedTexts = texts.map(normalizeText);
  const tokenSets = normalizedTexts.map((text) => new Set(tokensOf(text)));
  const tokenSetByStyle = new Map(styles.map((style, index) => [style, tokenSets[index]]));
  const df = new Map();
  const tokenDf = new Map();
  const dfOf = (keyword) => {
    const normalized = normalizeText(keyword);
    if (!df.has(normalized)) {
      df.set(normalized, Math.max(1, normalizedTexts.filter((text) => phraseIn(text, normalized)).length));
    }
    return df.get(normalized);
  };
  const keywordWeight = (keyword) => Math.min(4, Math.log(1 + styles.length / dfOf(keyword)));
  const tokenWeight = (token) => {
    if (!tokenDf.has(token)) {
      tokenDf.set(token, Math.max(1, tokenSets.filter((set) => set.has(token)).length));
    }
    return Math.min(1.5, Math.log(1 + styles.length / tokenDf.get(token)) * 0.35);
  };
  const keywordsFor = (term) => {
    const concept = conceptFor(term);
    if (concept) return safeTerms(concept);
    const normalized = normalizeText(term);
    const key = Object.keys(FOCUS_NORMALIZED).find((candidate) =>
      phraseIn(normalized, candidate) || phraseIn(candidate, normalized)
    );
    return key ? FOCUS_NORMALIZED[key] : safeTerms([term]);
  };

  return (style, brief, terms = []) => {
    let score = 0;
    const why = [];
    const matchedTerms = [];
    const categoryMatches = [];
    let lexicalScore = 0;
    const text = textOf(style);
    const normalizedText = normalizeText(text);
    const styleCategories = new Set([
      style.category,
      ...(Array.isArray(style.categories) ? style.categories : []),
      ...(style.fit?.categories || []),
    ].filter(Boolean));
    const briefCategories = Array.isArray(brief.categories) ? brief.categories : [];
    const matchedCategories = [...new Set(briefCategories.filter((category) => styleCategories.has(category)))];

    if ((style.subjects || []).includes(brief.subject)) {
      score += 2.5;
      why.push(`chủ thể ${brief.subject}`);
    }
    if ((style.archetypes || []).includes(brief.archetype)) {
      score += 1.5;
      why.push(`thể loại ${brief.archetype}`);
    }
    if (matchedCategories.length) {
      const points = 3 + Math.min(2, matchedCategories.length - 1);
      score += points;
      categoryMatches.push(...matchedCategories);
      why.push(`đúng nhóm ${matchedCategories.join(', ')}`);
    }
    if (style.energy === brief.energy) {
      score += 1;
      why.push(`năng lượng ${brief.energy}`);
    }
    if ((style.rhythm || []).includes(brief.rhythm)) {
      score += 0.5;
      why.push(`nhịp ${brief.rhythm}`);
    }
    if (style.seconds && brief.shot >= style.seconds * 0.6 && brief.shot <= style.seconds * 1.6) {
      score += 0.5;
      why.push('vừa độ dài shot');
    }
    if (brief.vertical && style.vertical === 'reblock') {
      score -= 1;
      why.push('phạt 9:16');
    }

    const used = new Set();
    const variantText = normalizeText(`${style.description || ''} ${style.label || ''}`);
    const cardText = normalizeText(`${style.summary || ''} ${style.use || ''}`);
    const pickKeyword = (source, term) =>
      keywordsFor(term)
        .map((keyword) => ({ keyword, normalized: normalizeText(keyword) }))
        .filter(({ normalized }) => phraseIn(source, normalized) && !used.has(normalized))
        .map(({ keyword, normalized }) => ({ keyword, normalized, weight: keywordWeight(normalized) }))
        .sort((a, b) => b.weight - a.weight || a.keyword.localeCompare(b.keyword))[0];
    let matched = 0;
    for (const term of terms) {
      if (matched >= 6) break;
      let candidate = pickKeyword(variantText, term);
      let fromCard = false;
      if (!candidate) {
        candidate = pickKeyword(cardText, term);
        fromCard = Boolean(candidate);
      }
      if (candidate) {
        used.add(candidate.normalized);
        const points = fromCard ? candidate.weight * 0.5 : candidate.weight;
        score += points;
        lexicalScore += points;
        matchedTerms.push({ term, keyword: candidate.keyword, weight: points, fromCard });
        matched += 1;
        why.push(`khớp "${candidate.keyword}"${fromCard ? ' (card)' : ''}`);
      }
    }
    const termTokens = [...new Set(terms.flatMap((term) => tokensOf(term)))];
    const usedTokens = new Set();
    let tokenMatches = 0;
    for (const token of termTokens) {
      if (tokenMatches >= 4) break;
      if (!tokenSetByStyle.get(style)?.has(token) || usedTokens.has(token)) continue;
      const points = tokenWeight(token);
      score += points;
      lexicalScore += points;
      usedTokens.add(token);
      tokenMatches += 1;
      matchedTerms.push({ term: token, keyword: token, weight: points, fromCard: false, token: true });
      why.push(`khớp từ "${token}"`);
    }
    return {
      score,
      why,
      matchedTerms,
      matchedTermCount: matchedTerms.length,
      categoryMatches,
      categoryMatchCount: categoryMatches.length,
      lexicalScore,
    };
  };
}
