import type { CardTypeConfig, FormField } from './cardTypeConfigs';

// 两种界面语言使用相同的存档字段和选项值。大画玩家卡会继承原卡型配置。
export function addSignatureFields(configs: Record<string, CardTypeConfig>, locale: 'zh' | 'en') {
  const zh = locale === 'zh';
  for (const [type, config] of Object.entries(configs)) {
    if (type === '调查员背面' || type === '调查员小卡' || type === '遭遇小卡') continue;
    const fields: FormField[] = [
      {
        key: 'signature_variant', name: zh ? '签名卡变体' : 'Signature variant',
        type: 'select', layout: 'half', defaultValue: '',
        options: [
          { label: zh ? '普通' : 'Normal', value: '' },
          { label: zh ? '进阶（Advanced）' : 'Advanced', value: '进阶' },
          { label: zh ? '替换（Replacement）' : 'Replacement', value: '替换' },
        ],
        helpText: zh ? '导出到 arkham.build 时，进阶或替换卡会作为可选签名卡。'
          : 'Advanced and replacement cards are optional signatures in arkham.build.'
      },
      {
        key: 'signature_base', name: zh ? '基础签名卡' : 'Base signature',
        type: 'card-select', layout: 'full',
        helpText: zh ? '选择被替换的原签名卡。改回普通会清除此关联。'
          : 'Choose the original signature. Selecting Normal clears this link.'
      }
    ];
    const at = config.fields.findIndex(field => field.key === 'body');
    config.fields.splice(at < 0 ? config.fields.length : at, 0, ...fields);
  }
}
