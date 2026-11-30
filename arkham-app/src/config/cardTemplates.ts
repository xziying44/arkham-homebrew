// 官网玩家卡模板库：新建卡牌时可直接套用卡型/职阶、卡图版本与默认字段
import eventGuardian20 from '@/assets/templates/event-guardian.png';
import eventGuardian10 from '@/assets/templates/event-guardian-1.0.png';
import eventSeeker20 from '@/assets/templates/event-seeker.png';
import eventSeeker10 from '@/assets/templates/event-seeker-1.0.png';
import eventRogue20 from '@/assets/templates/event-rogue.png';
import eventRogue10 from '@/assets/templates/event-rogue-1.0.png';
import eventMystic20 from '@/assets/templates/event-mystic.png';
import eventMystic10 from '@/assets/templates/event-mystic-1.0.png';
import eventSurvivor20 from '@/assets/templates/event-survivor.png';
import eventSurvivor10 from '@/assets/templates/event-survivor-1.0.png';
import eventNeutral20 from '@/assets/templates/event-neutral.png';
import eventNeutral10 from '@/assets/templates/event-neutral-1.0.png';
import skillGuardian20 from '@/assets/templates/skill-guardian.png';
import skillGuardian10 from '@/assets/templates/skill-guardian-1.0.png';
import skillSeeker20 from '@/assets/templates/skill-seeker.png';
import skillSeeker10 from '@/assets/templates/skill-seeker-1.0.png';
import skillRogue20 from '@/assets/templates/skill-rogue.png';
import skillRogue10 from '@/assets/templates/skill-rogue-1.0.png';
import skillMystic20 from '@/assets/templates/skill-mystic.png';
import skillMystic10 from '@/assets/templates/skill-mystic-1.0.png';
import skillSurvivor20 from '@/assets/templates/skill-survivor.png';
import skillSurvivor10 from '@/assets/templates/skill-survivor-1.0.png';
import skillNeutral20 from '@/assets/templates/skill-neutral.png';
import skillNeutral10 from '@/assets/templates/skill-neutral-1.0.png';
import weaknessEvent20 from '@/assets/templates/weakness-event.png';
import weaknessEvent10 from '@/assets/templates/weakness-event-1.0.png';
import weaknessEnemy20 from '@/assets/templates/weakness-enemy.png';
import weaknessEnemy10 from '@/assets/templates/weakness-enemy-1.0.png';

export type TemplateCategory = 'event' | 'skill' | 'weakness';
export type TemplateVersion = '2.0' | '1.0';

export interface CardTemplate {
  id: string;
  category: TemplateCategory;
  label: string;
  labelEn: string;
  /** 2.0 / 1.0 卡图缩略图 */
  thumb20: string;
  thumb10: string;
  /** 新建 .card 时写入的默认 JSON 字段（不含 art_version，由模板库选择版本注入） */
  defaults: Record<string, unknown>;
}

/** 6 职阶顺序与卡图/表单保持一致 */
const CLASSES = ['守护者', '探求者', '流浪者', '潜修者', '生存者', '中立'];
const EN_CLASS: Record<string, string> = {
  守护者: 'Guardian',
  探求者: 'Seeker',
  流浪者: 'Rogue',
  潜修者: 'Mystic',
  生存者: 'Survivor',
  中立: 'Neutral',
};

const eventThumbs20: Record<string, string> = {
  守护者: eventGuardian20,
  探求者: eventSeeker20,
  流浪者: eventRogue20,
  潜修者: eventMystic20,
  生存者: eventSurvivor20,
  中立: eventNeutral20,
};
const eventThumbs10: Record<string, string> = {
  守护者: eventGuardian10,
  探求者: eventSeeker10,
  流浪者: eventRogue10,
  潜修者: eventMystic10,
  生存者: eventSurvivor10,
  中立: eventNeutral10,
};
const skillThumbs20: Record<string, string> = {
  守护者: skillGuardian20,
  探求者: skillSeeker20,
  流浪者: skillRogue20,
  潜修者: skillMystic20,
  生存者: skillSurvivor20,
  中立: skillNeutral20,
};
const skillThumbs10: Record<string, string> = {
  守护者: skillGuardian10,
  探求者: skillSeeker10,
  流浪者: skillRogue10,
  潜修者: skillMystic10,
  生存者: skillSurvivor10,
  中立: skillNeutral10,
};

/** 事件卡共用默认字段 */
function eventDefaults(cls: string): Record<string, unknown> {
  return {
    type: '事件卡',
    class: cls,
    level: 0,
    cost: 0,
    submit_icon: [],
    traits: [],
    body: '',
    flavor: '',
  };
}

/** 技能卡共用默认字段 */
function skillDefaults(cls: string): Record<string, unknown> {
  return {
    type: '技能卡',
    class: cls,
    level: 0,
    submit_icon: [],
    traits: [],
    body: '',
    flavor: '',
  };
}

export const cardTemplates: CardTemplate[] = [
  ...CLASSES.map((cls) => ({
    id: `event-${cls}`,
    category: 'event' as const,
    label: `事件卡 · ${cls}`,
    labelEn: `Event · ${EN_CLASS[cls]}`,
    thumb20: eventThumbs20[cls],
    thumb10: eventThumbs10[cls],
    defaults: eventDefaults(cls),
  })),
  ...CLASSES.map((cls) => ({
    id: `skill-${cls}`,
    category: 'skill' as const,
    label: `技能卡 · ${cls}`,
    labelEn: `Skill · ${EN_CLASS[cls]}`,
    thumb20: skillThumbs20[cls],
    thumb10: skillThumbs10[cls],
    defaults: skillDefaults(cls),
  })),
  {
    id: 'weakness-event',
    category: 'weakness',
    label: '弱点事件卡',
    labelEn: 'Weakness Event',
    thumb20: weaknessEvent20,
    thumb10: weaknessEvent10,
    defaults: {
      type: '事件卡',
      class: '弱点',
      weakness_type: '基础弱点',
      level: 0,
      cost: 0,
      submit_icon: [],
      traits: [],
      body: '',
      flavor: '',
    },
  },
  {
    id: 'weakness-enemy',
    category: 'weakness',
    label: '弱点敌人卡',
    labelEn: 'Weakness Enemy',
    thumb20: weaknessEnemy20,
    thumb10: weaknessEnemy10,
    defaults: {
      type: '敌人卡',
      class: '弱点',
      weakness_type: '基础弱点',
      enemy_health: '1',
      attack: '1',
      evade: '1',
      enemy_damage: 0,
      enemy_damage_horror: 0,
      traits: [],
      body: '',
      flavor: '',
    },
  },
];

/** 模板分类元数据（模板库左侧/顶部筛选） */
export const templateCategories: Array<{ key: TemplateCategory; label: string; labelEn: string }> = [
  { key: 'event', label: '事件卡', labelEn: 'Event' },
  { key: 'skill', label: '技能卡', labelEn: 'Skill' },
  { key: 'weakness', label: '弱点卡', labelEn: 'Weakness' },
];
