import { compileBuildql, type BuildqlCard } from './buildql-eval.ts';

type Range = { min: number; max: number };
export interface DeckRule {
  id?: string;
  name?: string;
  type?: string[];
  faction?: string[];
  faction_select?: string[];
  option_select?: DeckRule[];
  deck_size_select?: unknown[];
  trait?: string[];
  slot?: string[];
  uses?: string[];
  tag?: string[];
  text?: string[];
  text_exact?: string[];
  level?: Range;
  base_level?: Range;
  permanent?: boolean | null;
  buildql_query?: string;
  not?: boolean;
  virtual?: boolean;
  limit?: number;
  exclusive_group?: string;
}

export interface PoolCard extends BuildqlCard {
  code: string;
  name: string;
  type_code: string;
  factions: string[];
  level: number;
  traitsList: string[];
  requiredTraits: string[];
  slots: string[];
  tagsList: string[];
  usesList: string[];
  texts: string[];
  search: string;
}

const lower = (value: unknown) => String(value ?? '').toLowerCase().trim();
const split = (...fields: unknown[]) => fields.flat().flatMap(v => lower(v).split(/[.,。，;；、|]+/)).map(v => v.trim()).filter(Boolean);
const slotNames: Record<string, string> = { 手部: 'hand', 法术: 'arcane', 饰品: 'accessory', 身体: 'body', 盟友: 'ally', 头部: 'head', 塔罗: 'tarot' };
const useNames: Record<string, string> = { 子弹: 'ammo', 弹药: 'ammo', 充能: 'charge', 补给: 'supply', 秘密: 'secret', 资源: 'resource', 证据: 'evidence', 供品: 'offering' };

function uses(card: BuildqlCard, texts: string[]) {
  const result = split(card.uses);
  for (const text of texts) {
    const unit = /(?:uses|使用)\s*[(（]\s*[\dx]+\s*([^）)]+)[)）]/i.exec(text)?.[1];
    if (unit) result.push(lower(unit));
  }
  return result.map(unit => useNames[unit] ?? unit.replace(/ies$/, 'y').replace(/s$/, ''));
}

// arkham.build stores restrictions as an object, some cards.json snapshots
// serialize them as "trait:artist, trait:performer". Localized names are in
// the deck-only clause, not every highlighted trait in the rules text.
function requiredTraits(card: any): string[] {
  const r = card.restrictions;
  if (!r) return [];
  const original = typeof r === 'string'
    ? [...r.matchAll(/trait:([^,]+)/gi)].map(m => m[1])
    : r.trait;
  const clause = String(card.text ?? '').match(/^([^。\n]+)牌库专用/);
  const localized = [...(clause?.[1] ?? '').matchAll(/\[\[([^\]]+)\]\]/g)].map(m => m[1]);
  return split(original, localized);
}

// A missing XP is not level zero. Story assets, weaknesses, signatures and
// taboo variants do not belong to the ordinary player-card pool.
export function readCardPool(input: any): PoolCard[] {
  const payload = input?.data ?? input;
  const records = payload?.cards ?? payload?.all_card ?? payload;
  const cards = new Map<string, PoolCard>();
  const entries = Array.isArray(records) ? records : Object.values(records ?? {});
  for (const card of entries) {
    if (!card || typeof card !== 'object') continue;
    const code = String(card.code ?? card.id ?? '').trim();
    const name = card.name || card.real_name;
    const type = lower(card.type_code ?? card.type);
    const xp = card.xp ?? card.level;
    if (!code || typeof name !== 'string' || !['asset', 'skill', 'event'].includes(type) ||
      xp == null || xp === '' || !Number.isInteger(Number(xp)) || Number(xp) < 0 ||
      card.hidden || card.taboo_set_id || card.encounter_code || card.investigator_bound ||
      card.subtype_code || card.deck_limit === 0 || card.restrictions?.investigator ||
      /investigator:/i.test(String(card.restrictions))) continue;
    const factions = split(card.faction_code ?? card.faction, card.faction2_code, card.faction3_code);
    if (factions.includes('mythos')) continue;
    const texts = [card.text, card.real_text].filter((v): v is string => typeof v === 'string');
    const traitsList = split(card.traits, card.trait, card.real_traits);
    const slots = split(card.slot, card.real_slot).map(s => slotNames[s] ?? s);
    cards.set(code, {
      ...card, code, name, type_code: type, factions, xp: Number(xp), level: Number(xp),
      texts, slots, traitsList, requiredTraits: requiredTraits(card), tagsList: split(card.tags, card.tag), usesList: uses(card, texts),
      search: lower([code, name, card.real_name, card.subname, card.pack_name, ...texts, ...traitsList].join(' ')),
    });
  }
  if (!cards.size) throw new Error('cards.json');
  return [...cards.values()];
}

type Predicate = (card: PoolCard) => boolean;
const intersects = (choices: string[], actual: string[]) => choices.some(key => actual.includes(lower(key)));

function predicate(rule: DeckRule, choice?: string): Predicate {
  const checks: Predicate[] = [];
  const { level, base_level, faction, faction_select, option_select, type, permanent, trait, uses, slot, tag, text, text_exact } = rule;
  const range = base_level ?? level;
  if (range) checks.push(c => c.level >= range.min && c.level <= range.max);
  if (type?.length) checks.push(c => type.includes(c.type_code));
  if (faction?.length) {
    const classes = faction.filter(f => f !== 'multiclass');
    if (classes.length) checks.push(c => intersects(classes, c.factions));
    if (faction.includes('multiclass')) checks.push(c => c.factions.length > 1);
  }
  if (faction_select?.length) checks.push(c => intersects(choice ? [choice] : faction_select, c.factions));
  if (option_select?.length) {
    const branches = option_select.filter(o => !choice || o.id === choice).map(o => predicate(o));
    checks.push(c => branches.some(test => test(c)));
  }
  if (permanent != null) checks.push(c => !!c.permanent === permanent);
  if (trait?.length) checks.push(c => intersects(trait, c.traitsList));
  if (uses?.length) checks.push(c => intersects(uses, c.usesList));
  if (slot?.length) checks.push(c => intersects(slot, c.slots) || (slot.includes('none') && c.type_code === 'asset' && !c.slots.length));
  if (tag?.length) checks.push(c => intersects(tag, c.tagsList));
  else {
    const patterns = text?.map(t => new RegExp(t.replace(/…|\.\.\./g, '.*'), 'i'));
    if (patterns?.length) checks.push(c => c.texts.some(t => patterns.some(re => re.test(t))));
    if (text_exact?.length) checks.push(c => c.texts.some(t => text_exact.some(s => t.includes(s))));
  }
  if (rule.buildql_query?.trim()) checks.push(compileBuildql(rule.buildql_query));
  return c => checks.length > 0 && checks.every(test => test(c));
}

export function evaluatePool(cards: PoolCard[], rules: DeckRule[], choices: Record<number, string> = {}, traits: string[] = []) {
  const investigatorTraits = split(traits);
  const counts = rules.map(() => 0);
  const rows: {card: PoolCard; index: number}[] = [];
  const excluded: typeof rows = [];
  const groups = new Set<string>();
  const tests = rules.map((rule, i) => {
    if (rule.virtual || rule.deck_size_select?.length || rule.tag?.some(t => ['st', 'uc'].includes(t))) return null;
    const selected = rule.option_select?.find(option => option.id === choices[i]);
    if (rule.exclusive_group && selected) {
      const range = selected.level;
      const key = rule.exclusive_group + '/' + (range ? range.min + '-' + range.max : selected.id);
      if (groups.has(key)) throw new Error(rule.exclusive_group + ' · ' + key.split('/').pop());
      groups.add(key);
    }
    try { return predicate(rule, choices[i]); }
    catch (e) { throw new Error((rule.id || '#' + (i + 1)) + ' · ' + (e as Error).message); }
  });
  // A prior grant is an exception to a later exclusion, as in arkham.build.
  // Counts are first matches, so summing grants never double-counts a card.
  for (const card of cards) {
    if (card.requiredTraits.length && !intersects(card.requiredTraits, investigatorTraits)) continue;
    const index = tests.findIndex(test => test?.(card));
    if (index < 0) continue;
    counts[index]++;
    (rules[index].not ? excluded : rows).push({ card, index });
  }
  return { rows, counts, excluded };
}
