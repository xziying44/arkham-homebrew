export interface FieldGroup {
  // group id used for i18n key: cardEditor.groups.<key>
  key: string;
  // field keys from cardTypeConfigs
  fields: string[];
}

export interface CardFieldGroupConfig {
  // default groups for all card types
  default: FieldGroup[];
}

// Keep stats together within Basic even when a template defines them before traits.
export const dialKeys = new Set([
  'attribute', 'cost', 'level', 'health', 'horror',
  'enemy_health', 'enemy_damage', 'enemy_damage_horror', 'attack', 'evade',
  'shroud', 'clues', 'threshold'
]);

export const statKeys = new Set([...dialKeys, 'slots', 'slots2']);

export const cardFieldGroups: CardFieldGroupConfig = {
  default: [
    {
      key: 'basic',
      fields: [
        'name',
        'build_code',
        'subtitle',
        'class',
        'weakness_type',
        'subtype',
        'victory',
        'victory_text',
        'signature_variant',
        'signature_base',
        'card_limit.default',
        'card_limit.myriad',
        'card_back.size',
        'duplicate_of',
        'scenario_type',
        'scenario_card.resource_name',
        'mini_style',
        'location_type',
        'serial_number',
        'page_number',
        'is_back',
        'traits',
        ...statKeys,
        'submit_icon'
      ]
    },
    {
      key: 'text',
      fields: [
        'body',
        'flavor',
        'scenario_card.skull',
        'scenario_card.cultist',
        'scenario_card.tablet',
        'scenario_card.elder_thing',
        'card_back.option',
        'card_back.other',
        'card_back.requirement',
        'card_back.story'
      ]
    },
    {
      key: 'location',
      fields: ['location_icon', 'location_link']
    },
    {
      key: 'art',
      fields: [
        'encounter_group',
        'picture_base64',
        'use_external_image',
        'external_image',
        'image_filter',
        'share_front_picture'
      ]
    }
  ]
};
