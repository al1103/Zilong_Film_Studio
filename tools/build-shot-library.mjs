#!/usr/bin/env node
// Chuẩn hoá gallery/api/library.json (124 card / 150 style) thành catalog chấm điểm được.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const raw = JSON.parse(fs.readFileSync(path.join(ROOT, 'shotcraft/source-library.json'), 'utf8'));

const SUBJECT_TERMS = {
  data: ['数据', '图表', '指标', '数值', '数字', '曲线', '统计', '波形', '计数器', '排名', '进度', '读数', '信息图'],
  ui: ['界面', '页面', '组件', '卡片', '按钮', '列表', '导航', '面板', '弹窗', '表单', '输入', '菜单', '布局', 'UI'],
  text: ['文字', '标题', '字卡', '排版', '字幕', '关键词', '文案', '字体', '字形'],
  '3d': ['3D', '空间', '透视', '立体', '景深', '环绕', '纵深', '三维'],
  motion: ['运动', '节奏', '冲击', '转场', '卡点', '蒙太奇', '镜头', '飞行'],
  object: ['产品', '实物', '材质', '零件', '设备', '硬件', '包装'],
};

const ARCHETYPE_TERMS = {
  explainer: ['讲解', '说明', '信息', '科普', '数据', '教程', '流程', '解释'],
  promo: ['产品', '宣传', '功能', '卖点', '发布', '品牌', '官网', '营销'],
  teardown: ['拆解', '结构', '层级', '内部', '组件', '分解', '零件'],
  title: ['开场', '片头', '标题', '字卡', '品牌', 'logo', 'LOGO'],
  demo: ['演示', '示例', '展示', '功能'],
  story: ['叙事', '故事', '旅程', '章节'],
};

const ENERGY_MAP = [
  ['中高', 'high'],
  ['低中', 'calm'],
  ['高', 'high'],
  ['中', 'mid'],
  ['低', 'calm'],
];

const parseSeconds = (text) => {
  if (!text) return null;
  const s = String(text);
  const sec = s.match(/(\d+(?:\.\d+)?)\s*(?:s|秒)/);
  if (sec) return Number(sec[1]);
  const frames = s.match(/(\d+)\s*f/i);
  if (frames) return Math.round((Number(frames[1]) / 30) * 10) / 10;
  return null;
};

const parseEnergy = (text) => {
  const s = String(text || '');
  for (const [needle, value] of ENERGY_MAP) {
    if (s.startsWith(needle) || s.includes(needle)) return value;
  }
  return 'mid';
};

const tagOf = (text, table) =>
  Object.entries(table)
    .filter(([, terms]) => terms.some((t) => text.includes(t)))
    .map(([key]) => key);

const ROLE_BY_CATEGORY = {
  opening: ['open'],
  outro: ['outro'],
  transition: ['transition'],
  effects: ['body'],
  camera: ['body'],
  data: ['body'],
  typography: ['body'],
  rhythm: ['body'],
  'ui-entrance': ['body'],
  interaction: ['body'],
};

const REBLOCK = new Set(['ui-entrance', 'interaction', 'data', 'typography']);

const styles = [];
for (const card of raw.cards) {
  const text = [card.summary, card.use, card.intention, ...(card.styles || []).map((s) => s.description)]
    .filter(Boolean)
    .join(' ');
  const subjects = tagOf(text, SUBJECT_TERMS);
  const archetypes = tagOf(text, ARCHETYPE_TERMS);
  const rhythm = new Set(['vo']);
  if (['节拍', '卡点', '音乐', 'BGM', '鼓点'].some((t) => text.includes(t))) rhythm.add('beat');
  if (['静默', '无字', '静音'].some((t) => text.includes(t))) rhythm.add('silent');

  for (const style of card.styles || []) {
    const styleText = `${text} ${style.description || ''} ${style.label || ''}`;
    styles.push({
      id: style.key || card.name,
      card: card.name,
      label: style.label || style.key || card.name,
      category: card.category,
      summary: card.summary,
      use: card.use,
      description: style.description || card.summary,
      energy: parseEnergy(card.energy),
      seconds: parseSeconds(card.duration),
      subjects: tagOf(styleText, SUBJECT_TERMS),
      archetypes: tagOf(styleText, ARCHETYPE_TERMS),
      rhythm: [...rhythm],
      vertical: REBLOCK.has(card.category) ? 'reblock' : 'ok',
      roles: ROLE_BY_CATEGORY[card.category] || ['body'],
      source: card.source,
    });
  }
}

const out = {
  version: 1,
  source: 'https://vincentwei1021.github.io/video-shotcraft/#library',
  rawRevision: raw.revision,
  generatedAt: raw.generatedAt,
  counts: { cards: raw.cards.length, styles: styles.length },
  styles,
};

fs.writeFileSync(path.join(ROOT, 'shotcraft/library.json'), JSON.stringify(out, null, 2));

const bySubject = {};
for (const s of styles) for (const k of s.subjects) bySubject[k] = (bySubject[k] || 0) + 1;
const byCategory = {};
for (const s of styles) byCategory[s.category] = (byCategory[s.category] || 0) + 1;
console.log(`styles ${styles.length} / cards ${raw.cards.length}`);
console.log('by category', JSON.stringify(byCategory));
console.log('by subject', JSON.stringify(bySubject));
const untagged = styles.filter((s) => !s.subjects.length).length;
console.log('untagged subjects', untagged);
