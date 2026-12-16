import type { FormField } from './cardTypeConfigs';

export function concealedBack(language = 'zh') {
  const en = language === 'en';
  return {
    type: '遭遇小卡', is_back: true, mini_style: 'concealed', shroud: 'X',
    name: en ? 'Concealed Card' : '隐匿卡',
    body: en
      ? 'You may expose this card instead of damaging it, evading it, or discovering a clue at this location.'
      : '你可以揭露此卡牌，以代替对其造成伤害、躲避它，或在此地点发现一个线索。'
  };
}

export function encounterMiniFields(en: boolean): FormField[] {
  const withText = {field: 'mini_style', operator: 'not-equals' as const, value: 'full'};
  return [
    {
      key: 'mini_style', name: en ? 'Mini layout' : '小卡样式', type: 'select', layout: 'half',
      defaultValue: 'framed',
      options: [
        {label: en ? 'Framed' : '标准牌面', value: 'framed'},
        {label: en ? 'Concealed' : '隐匿牌背', value: 'concealed'},
        {label: en ? 'Decoy' : '诱饵', value: 'decoy'},
        {label: en ? 'Full art' : '纯图片', value: 'full'}
      ]
    },
    {key: 'name', name: en ? 'Title' : '标题', type: 'text', layout: 'half', showCondition: withText},
    {key: 'subtitle', name: en ? 'Subtitle or letter' : '副标题或编号', type: 'text', layout: 'half', showCondition: withText},
    {key: 'shroud', name: en ? 'Shroud' : '隐藏值', type: 'text', layout: 'half', defaultValue: 'X',
      showCondition: {field: 'mini_style', value: 'concealed'}},
    {key: 'body', name: en ? 'Rules' : '规则文本', type: 'textarea', rows: 4, layout: 'full', showCondition: withText},
    {key: 'picture_base64', name: en ? 'Illustration' : '插画', type: 'image', layout: 'full', maxSize: 50 * 1024 * 1024}
  ];
}
