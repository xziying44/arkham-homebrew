import type { GlossaryEntry } from './glossary';

export interface TextSuggestion {
  start: number;
  end: number;
  line: number;
  original: string;
  replacement: string;
  kind: 'heading' | 'macro' | 'class';
}

// These six tags already include bold and the separator in fonts/language_config.json.
// Keep the input tags independent of glossary overrides and translated labels.
const headings = [
  ['forced', '强制', 'for'], ['revelation', '显现', 'rev'], ['prey', '猎物', 'pre'],
  ['spawn', '生成', 'spa'], ['haunted', '闹鬼', 'hau'], ['objective', '目标', 'obj'],
] as const;

const escapePattern = (value: string) => value.replace(/[.*+?^$()|[\]\\]/g, '\\$&');

export function createCardTextChecker(entries: GlossaryEntry[], language: string) {
  const lang = language.toLowerCase() === 'zh-cht' ? 'zh-CHT' : 'zh';
  const terms = new Map(entries.map(entry => [entry.id, entry.texts]));
  const labels = new Map<string, string>();
  const tags = new Set<string>();
  for (const [key, original, code] of headings) {
    const texts = terms.get('keyword:' + key);
    for (const alias of [original, texts?.zh, texts?.['zh-CHT'], texts?.en, texts?.[lang]]) {
      if (alias) labels.set(alias, texts?.[lang] || original);
    }
    tags.add('<' + original + '>');
    tags.add('<' + code + '>');
  }
  const words = [...labels.keys()].sort((a,b) => b.length - a.length).map(escapePattern).join('|');
  const heading = new RegExp(
    '(?:^|[。！？]|<p>|<br\\s*/?>)[ \\t　]*' +
    '(' + [...tags].join('|') + '|【(?:' + words + ')】|<b>(?:' + words + ')</b>|' + words + ')' +
    '([ \\t　]*(?:[-—–－:：﹣]+[ \\t　]*)?)', 'g'
  );
  const factions = new Map<string, string>();
  for (const [id, previous] of [['guardian', '守护者'], ['survivor', '生存者'], ['mystic', '潜修者']]) {
    const texts = terms.get('class:' + id);
    const preferred = texts?.[lang];
    if (!preferred) continue;
    for (const name of [previous, texts.zh, texts['zh-CHT']]) {
      if (name && name !== preferred) factions.set(name, preferred);
    }
  }

  return (text: string): TextSuggestion[] => {
    const issues: TextSuggestion[] = [];
    if (language.toLowerCase() !== 'zh' && language.toLowerCase() !== 'zh-cht') return issues;
    let offset = 0;
    for (const [i, line] of text.split('\n').entries()) {
      const add = (index: number, original: string, replacement: string, kind: TextSuggestion['kind']) => {
        if (original === replacement) return;
        const start = offset + index;
        issues.push({ start, end: start + original.length, line: i + 1, original, replacement, kind });
      };
      for (const match of line.matchAll(heading)) {
        const [whole, token, gap] = match;
        // Never absorb the sign of a numeric effect, even after another separator.
        const separator = /^\d/.test(line.slice(match.index + whole.length)) ? gap.replace(/[-－]$/, '') : gap;
        const end = match.index + whole.length - gap.length + separator.length;
        const start = end - token.length - separator.length;
        const rest = line.slice(end);
        if (tags.has(token)) {
          add(start, token + separator, token, 'macro');
          continue;
        }
        const plain = token.replace(/^【|】$|^<b>|<\/b>$/g, '');
        const label = labels.get(plain);
        if (!label) continue;
        if (!separator.trim()) {
          // Do not treat ordinary uses like 强制效果, 目标敌人 or 猎物（仅对…） as headers.
          const trigger = (plain === '强制' || plain === '強制' || token !== plain) && /^(当|當|在|如果|若|每当|每當|每轮|每輪|每回合|游戏|遊戲)/.test(rest);
          if (!trigger && (token === plain && !separator || !rest || /^[（(，。！？」”]|^(效果|能力|关键词|關鍵詞)/.test(rest))) continue;
        }
        const bold = token.startsWith('<b>') ? '<b>' + label + '</b>' : '【' + label + '】';
        add(start, token + separator, bold + ' - ', 'heading');
      }
      // Only flag outdated class names next to explicit card/deck terms. Skip card references and tags.
      for (const match of line.matchAll(/<[^>]*>|\[[^\]]*\]|【[^】]*】|\{[^}]*\}|(守护者|守卫者|守衛者|生存者|求生者|潜修者|潛修者)(?=卡牌|职阶|職階)/g)) {
        const replacement = factions.get(match[1]);
        if (replacement) add(match.index, match[1], replacement, 'class');
      }
      offset += line.length + 1;
    }
    return issues.sort((a,b) => a.start - b.start);
  };
}

export function applySuggestions(text: string, suggestions: TextSuggestion[]) {
  let result = '';
  let cursor = 0;
  for (const {start, end, original, replacement} of suggestions) {
    if (start < cursor || text.slice(start, end) !== original) continue;
    result += text.slice(cursor, start) + replacement;
    cursor = end;
  }
  return result + text.slice(cursor);
}
