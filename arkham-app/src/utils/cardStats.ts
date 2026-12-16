import type { FormField } from '../config/cardTypeConfigs';

export const DREAM = -5;
export const perInvestigator = /^(\d+)\s*<(?:调查员人数|调查员|per)>$/;

export function statChoices(field: FormField): (string | number)[] {
  if (field.type === 'select') {
    return (field.options ?? []).map(option => option.value)
      .filter((value): value is number | string => typeof value === 'number' || typeof value === 'string');
  }
  if (field.type === 'text') {
    return [...'0123456789', 'X', '-', '?', '*', ''];
  }
  const vital = field.type === 'stat-badge';
  const first = field.min ?? (vital ? 1 : 0);
  const last = Math.min(field.max ?? (field.key === 'level' ? 5 : 99), vital ? 10 : 9);
  const numbers = Array.from({ length: last - first + 1 }, (_, i) => first + i);
  if (field.key !== 'attribute') numbers.push(-1, -2);
  if (field.key === 'cost') numbers.push(DREAM);
  return numbers;
}

// Text fields store the literal expression used by the renderer, including an empty string.
export function statValue(field: FormField, value: string | number | null | undefined) {
  if (field.type === 'text') return String(value ?? '');
  return value == null || value === '' ? -1 : Number(value);
}
