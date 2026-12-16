import { concealedBack } from './encounterMini';
import { cardTypeConfigs, cardBackConfigs, getDefaultBackType } from './cardTypeConfigs';
import { cardTypeConfigs as englishTypes, cardBackConfigs as englishBacks } from './cardTypeConfigsEn';
import type { TemplateSummary } from '@/api/template-service';

export type TemplateVersion = '2.0' | '1.0';
export type TemplateCard = Record<string, any>;
export interface TemplateDraft {
  name: string;
  card: TemplateCard;
  original?: TemplateSummary;
}
export interface CardTemplate {
  id: string;
  category: string;
  type: string;
  label: string;
  labelEn: string;
  defaults: TemplateCard;
  thumb?: string;
}

const thumbs = import.meta.glob<string>('../assets/templates/*.png', { eager: true, import: 'default' });
const classes: Record<string, string> = {
  守护者: 'Guardian', 探求者: 'Seeker', 流浪者: 'Rogue',
  潜修者: 'Mystic', 生存者: 'Survivor', 中立: 'Neutral'
};
const classLabels: Record<string, string> = { 守护者: '守卫者', 生存者: '求生者' };
const classTypes = ['事件卡', '技能卡', '支援卡', '调查员', '大画-支援卡', '大画-事件卡', '大画-技能卡'];
const names = { ...englishTypes, ...englishBacks };
export const typeName = (type: string, en: boolean) =>
  en ? names[type]?.field_type_display?.replace(/^[^a-z]+/i, '') || type : type === '密钥卡' ? '钥匙卡' : type;

function defaults(type: string, cls = ''): TemplateCard {
  const card: TemplateCard = { type, version: '2.0', language: 'zh' };
  const fields = cardTypeConfigs[type]?.fields || [];
  for (const field of fields) {
    if (field.key.includes('.') || field.showCondition) continue;
    if (field.defaultValue !== undefined) card[field.key] = field.defaultValue;
    if (['traits', 'submit_icon'].includes(field.key)) card[field.key] = [];
    if (['body', 'flavor'].includes(field.key)) card[field.key] = '';
    if (['cost', 'level'].includes(field.key)) card[field.key] = 0;
  }
  if (cls) card.class = cls;
  if (cls === '弱点') card.weakness_type = '基础弱点';
  if (type === '敌人卡') Object.assign(card, {
    enemy_health: '1', attack: '1', evade: '1', enemy_damage: 0, enemy_damage_horror: 0
  });
  if (type === '调查员背面') Object.assign(card, { class: '中立', card_back: { size: 30 } });
  if (type === '调查员') Object.assign(card, { attribute: [3, 3, 3, 3], health: 7, horror: 7 });
  if (type === '地点卡') Object.assign(card, { location_type: '已揭示', shroud: '1', clues: '1' });
  if (type === '密谋卡' || type === '场景卡') Object.assign(card, { serial_number: '1', threshold: '1' });
  if (type === '规则小卡') card.page_number = 1;
  if (type === '冒险参考卡') card.scenario_card = {};
  const back = getDefaultBackType(type);
  if (back) card.back = { ...back, language: card.language };
  else if (!cardBackConfigs[type] && type !== '调查员背面') card.back = { type: '遭遇卡背' };
  else card.version = '1.0'; // 独立卡背本身只有一面
  if (type === '密钥卡') {
    card.traits = ['稳定'];
    Object.assign(card.back, { traits: ['动荡'], body: '', flavor: '', share_front_picture: 1, image_filter: 'normal' });
  }
  if (type === '调查员') Object.assign(card.back, { class: cls, card_back: { size: 30 } });
  if (type === '调查员小卡') Object.assign(card.back, { image_filter: 'grayscale', share_front_picture: 1 });
  if (type === '规则小卡') card.back.page_number = 2;
  if (type === '遭遇小卡') Object.assign(card.back, concealedBack(card.language));
  if (type === '冒险参考卡') Object.assign(card.back, { scenario_type: 0, scenario_card: {} });
  if (card.serial_number) card.back.serial_number = card.serial_number;
  return card;
}

function preset(type: string, cls = ''): CardTemplate {
  const weakness = cls === '弱点';
  const category = weakness ? 'weakness' : type;
  const klass = classes[cls]?.toLowerCase();
  const art = type === '事件卡' ? 'event' : type === '技能卡' ? 'skill' : '';
  const thumb = weakness ? ({ 事件卡: 'weakness-event', 敌人卡: 'weakness-enemy' } as Record<string,string>)[type]
    : art && klass ? art + '-' + klass : undefined;
  return {
    id: category + '-' + type + '-' + cls, type, category, thumb, defaults: defaults(type, cls),
    label: weakness ? '弱点' + type : cls ? type + ' · ' + (classLabels[cls] ?? cls) : typeName(type, false),
    labelEn: (weakness ? 'Weakness ' : '') + typeName(type, true) + (classes[cls] ? ' · ' + classes[cls] : '')
  };
}

function miniPreset(style: 'framed' | 'decoy', label: string, labelEn: string): CardTemplate {
  const item = preset('遭遇小卡');
  item.defaults.mini_style = style;
  return { ...item, id: item.id + style, label, labelEn };
}

// 跟随新建编辑器的卡型表，新增卡型时自动提供基础模板。
export const cardTemplates = [
  ...classTypes.flatMap(type => Object.keys(classes).map(cls => preset(type, cls))),
  ...Object.keys(cardTypeConfigs).filter(type => !classTypes.includes(type) && type !== '遭遇小卡').map(type => preset(type)),
  miniPreset('framed', '标准小卡 · 隐匿背面', 'Encounter mini · Concealed back'),
  miniPreset('decoy', '诱饵 · 隐匿背面', 'Decoy · Concealed back'),
  ...Object.keys(cardTypeConfigs).filter(type => !type.startsWith('大画-') &&
    cardTypeConfigs[type].fields.some(f => f.key === 'weakness_type')).map(type => preset(type, '弱点')),
  ...Object.keys(cardBackConfigs).map(type => preset(type))
];
export const templateGroups = [
  { key: 'player', types: ['事件卡', '技能卡', '支援卡', 'weakness', '调查员', '调查员小卡', '定制卡'] },
  { key: 'encounter', types: ['敌人卡', '诡计卡', '地点卡', '密谋卡', '场景卡', '密钥卡', '故事卡', '冒险参考卡', '规则小卡', '遭遇小卡'] },
  { key: 'large', types: Object.keys(cardTypeConfigs).filter(type => type.includes('大画')) },
  { key: 'backs', types: ['调查员背面', ...Object.keys(cardBackConfigs)] }
];
export function templateThumbnail(item: CardTemplate, version: TemplateVersion) {
  return item.thumb && thumbs['../assets/templates/' + item.thumb + (version === '1.0' ? '-1.0' : '') + '.png'];
}

export function instantiate(data: TemplateCard, name: string, version?: TemplateVersion): TemplateCard {
  const card = JSON.parse(JSON.stringify(data));
  const oldName = card.name;
  card.name = name;
  if (version) card.art_version = version;
  if (card.back) {
    if (version) card.back.art_version = version;
    if (!cardBackConfigs[card.back.type] && (!card.back.name || card.back.name === oldName)) {
      card.back.name = name;
    }
  }
  return card;
}
