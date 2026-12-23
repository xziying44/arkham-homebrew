// Shared by the template gallery and per-face editor. The stored value is language-independent.
const factions = [
  ['blue', '星辰（蓝）', 'Stars (blue)'],
  ['green', '孵化（绿）', 'Brood (green)'],
  ['red', '虫群（红）', 'Swarm (red)'],
] as const;

const storyFactions = [
  ['guardian', '守护者（蓝）', 'Guardian (blue)'],
  ['seeker', '探求者（黄）', 'Seeker (orange)'],
  ['rogue', '流浪者（绿）', 'Rogue (green)'],
  ['mystic', '潜修者（紫）', 'Mystic (purple)'],
  ['survivor', '生存者（红）', 'Survivor (red)'],
] as const;

const storyAssetFactions = new Set(['守护者', '守卫者', '探求者', '流浪者', '潜修者', '生存者']);

export const seasonOneTypes = ['密谋卡', '密谋卡-大画', '敌人卡', '诡计卡', '故事卡'] as const;

export function seasonOneFrames(type: string, back = false, cardClass = '') {
  const frames: (readonly [string, string, string])[] = [];
  switch (type) {
    case '密谋卡':
      if (back) frames.push(['blob', '软泥吞噬', 'Devoured by the Blob']);
      break;
    case '密谋卡-大画':
      frames.push(['hotel', '酒店大画', 'Hotel panorama']);
      break;
    case '敌人卡':
      frames.push(['wide_enemy', '横版敌人', 'Landscape enemy'],
        ['inverted_enemy', '反向拼图敌人', 'Inverted panorama enemy']);
      break;
    case '故事卡':
      return [...storyFactions];
    case '支援卡':
      if (!cardClass || storyAssetFactions.has(cardClass)) {
        return [['story_asset', '剧情支援（双徽章）', 'Story Asset (Dual Badge)']] as const;
      }
      return [];
    case '诡计卡': break;
    default: return [];
  }
  return [...frames, ...factions];
}
