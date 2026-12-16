/**
 * BuildQL 子集求值器 —— 只用于 homebrew 里的「可选卡牌」预览。
 *
 * 支持：
 *   字段 运算 值   （= != == !== ? !? <= >= < >）
 *   值可以是 /正则/、"字符串"、数字、true/false/null
 *   & | () 组合
 *
 * 不支持的写法会抛错，由调用方提示「该写法需在 arkham.build 里验证」。
 * 语义尽量对齐 arkham.build 的 buildql.md：
 *   - 字符串比较大小写不敏感
 *   - text / trait / name 在非英文环境下同时比对中文与英文原文（§19）
 *   - 多值字段（trait/slot）按「任一命中即算命中」
 */

export interface BuildqlCard {
  [key: string]: unknown;
}

const TEXT_LIKE = new Set(["text", "trait", "name", "subname", "flavor", "slot"]);
const FIELD_ALIASES: Record<string, string> = {
  txt: "text",
  x: "text",
  tr: "trait",
  k: "trait",
  ty: "type",
  t: "type",
  cls: "faction",
  class: "faction",
  f: "faction",
  lvl: "level",
  p: "level",
  na: "name",
  sl: "slot",
  z: "slot",
  pe: "permanent",
  perm: "permanent",
  my: "myriad",
  xp: "xp",
  code: "id",
  id: "id",
};

type Token =
  | { t: "ident"; v: string }
  | { t: "op"; v: string }
  | { t: "regex"; v: string }
  | { t: "string"; v: string }
  | { t: "number"; v: number }
  | { t: "bool"; v: boolean }
  | { t: "null" }
  | { t: "lp" }
  | { t: "rp" }
  | { t: "and" }
  | { t: "or" };

const OPS = ["!==", "!??", "??", "!?", "==", "!=", "<=", ">=", "=", "<", ">", "?"];

function tokenize(input: string): Token[] {
  const out: Token[] = [];
  let i = 0;
  while (i < input.length) {
    const ch = input[i];
    if (/\s/.test(ch)) { i += 1; continue; }
    if (ch === "&") { out.push({ t: "and" }); i += 1; continue; }
    if (ch === "|") { out.push({ t: "or" }); i += 1; continue; }
    if (ch === "(") { out.push({ t: "lp" }); i += 1; continue; }
    if (ch === ")") { out.push({ t: "rp" }); i += 1; continue; }
    if (ch === "/") {
      let j = i + 1;
      let buf = "";
      while (j < input.length && input[j] !== "/") {
        if (input[j] === "\\" && j + 1 < input.length) { buf += input[j] + input[j + 1]; j += 2; continue; }
        buf += input[j]; j += 1;
      }
      if (j >= input.length) throw new Error("正则缺少收尾的 /");
      out.push({ t: "regex", v: buf });
      i = j + 1;
      continue;
    }
    if (ch === '"' || ch === "'") {
      const quote = ch;
      let j = i + 1;
      let buf = "";
      while (j < input.length && input[j] !== quote) { buf += input[j]; j += 1; }
      if (j >= input.length) throw new Error("字符串缺少收尾引号");
      out.push({ t: "string", v: buf });
      i = j + 1;
      continue;
    }
    const op = OPS.find((o) => input.startsWith(o, i));
    if (op) { out.push({ t: "op", v: op }); i += op.length; continue; }
    const num = /^-?\d+(\.\d+)?/.exec(input.slice(i));
    if (num) { out.push({ t: "number", v: Number(num[0]) }); i += num[0].length; continue; }
    const ident = /^[A-Za-z_][A-Za-z0-9_]*/.exec(input.slice(i));
    if (ident) {
      const w = ident[0];
      const lower = w.toLowerCase();
      if (lower === "true" || lower === "false") out.push({ t: "bool", v: lower === "true" });
      else if (lower === "null") out.push({ t: "null" });
      else out.push({ t: "ident", v: lower });
      i += w.length;
      continue;
    }
    throw new Error(`无法识别的字符：${ch}`);
  }
  return out;
}

type Node =
  | { k: "and" | "or"; l: Node; r: Node }
  | { k: "cmp"; field: string; op: string; rhs: Token };

function parseTokens(tokens: Token[]): Node {
  let pos = 0;
  const peek = () => tokens[pos];

  const parsePrimary = (): Node => {
    const tok = peek();
    if (!tok) throw new Error("表达式为空");
    if (tok.t === "lp") {
      pos += 1;
      const inner = parseOr();
      if (!peek() || (peek() as any).t !== "rp") throw new Error("括号不配对");
      pos += 1;
      return inner;
    }
    if (tok.t !== "ident") throw new Error("表达式应以字段名开头");
    pos += 1;
    const opTok = peek();
    if (!opTok || opTok.t !== "op") throw new Error(`字段 ${tok.v} 后缺少运算符`);
    pos += 1;
    const rhsTok = peek();
    if (!rhsTok) throw new Error(`运算符 ${opTok.v} 后缺少值`);
    pos += 1;
    const field = FIELD_ALIASES[tok.v] || tok.v;
    if (!TEXT_LIKE.has(field) && !["type", "faction", "level", "xp", "id", "cost", "permanent", "exceptional", "myriad", "unique", "pack", "uses", "tag"].includes(field))
      throw new Error(`暂不支持字段 ${tok.v}`);
    if (rhsTok.t === "regex") new RegExp(rhsTok.v, "i");
    if (!["string", "number", "bool", "null", "regex", "ident"].includes(rhsTok.t))
      throw new Error("缺少查询值");
    return { k: "cmp", field, op: opTok.v, rhs: rhsTok.t === "ident" ? {t: "string", v: rhsTok.v} : rhsTok };
  };

  const parseAnd = (): Node => {
    let left = parsePrimary();
    while (peek() && (peek() as any).t === "and") {
      pos += 1;
      left = { k: "and", l: left, r: parsePrimary() };
    }
    return left;
  };

  function parseOr(): Node {
    let left = parseAnd();
    while (peek() && (peek() as any).t === "or") {
      pos += 1;
      left = { k: "or", l: left, r: parseAnd() };
    }
    return left;
  }

  const node = parseOr();
  if (pos !== tokens.length) throw new Error("表达式末尾有多余内容");
  return node;
}

function fieldValues(card: BuildqlCard, field: string): unknown[] {
  const fields: Record<string, unknown> = {
    type: card.type_code ?? card.type, faction: card.factions ?? [card.faction_code ?? card.faction, card.faction2_code, card.faction3_code].filter(Boolean),
    level: card.level ?? card.xp, trait: card.traitsList ?? card.traits ?? card.trait, id: card.code ?? card.id,
    slot: card.slots ?? card.slot, uses: card.usesList ?? card.uses, tag: card.tagsList ?? card.tags,
    pack: card.pack_code, unique: card.is_unique,
  };
  const raw = fields[field] ?? card[field];
  const en = card[`real_${field}`];
  const vals = [raw].flat();
  if (TEXT_LIKE.has(field) && en != null && en !== raw) vals.push(en);
  if (field !== "trait" && field !== "slot") return vals;
  return vals.flatMap((v) => (typeof v === "string" && /[.;,]/.test(v) ? [v, ...v.split(/[.;,]\s*/)] : [v]));
}

function asString(v: unknown): string {
  return v == null ? "" : String(v);
}

function compare(values: unknown[], op: string, rhs: Token, field: string): boolean {
  const negate = op.startsWith("!");
  const base = negate ? op.slice(1) : op;

  const matchOne = (v: unknown): boolean => {
    if (rhs.t === "null") return v == null;
    if (v == null && rhs.t !== "bool") return false;
    if (base === "<" || base === "<=" || base === ">" || base === ">=") {
      const n = Number(v);
      const m = rhs.t === "number" ? rhs.v : Number(rhs.t === "string" ? rhs.v : NaN);
      if (!Number.isFinite(n) || !Number.isFinite(m)) return false;
      if (base === "<") return n < m;
      if (base === "<=") return n <= m;
      if (base === ">") return n > m;
      return n >= m;
    }
    if (rhs.t === "bool") {
      const b = v === true;
      return base === "==" ? b === rhs.v : b === rhs.v;
    }
    if (rhs.t === "number") return Number(v) === rhs.v;
    if (rhs.t === "regex") {
      const re = new RegExp(rhs.v, "i");
      return re.test(asString(v));
    }
    const needle = rhs.t === "string" ? rhs.v : "";
    const hay = asString(v).toLowerCase();
    const needleLower = needle.toLowerCase();
    if ((base === "==" || base === "??") && field !== "text") return hay === needleLower;
    // 多值列表里的任一命中
    return hay.includes(needleLower);
  };

  const hit = values.some(matchOne);
  return negate ? !hit : hit;
}

function evaluateNode(node: Node, card: BuildqlCard): boolean {
  if (node.k === "cmp") return compare(fieldValues(card, node.field), node.op, node.rhs, node.field);
  if (node.k === "and") return evaluateNode(node.l, card) && evaluateNode(node.r, card);
  return evaluateNode(node.l, card) || evaluateNode(node.r, card);
}

/** 编译一条查询，返回 (card) => boolean；语法不支持时抛错 */
export function compileBuildql(query: string): (card: BuildqlCard) => boolean {
  const ast = parseTokens(tokenize(query));
  return (card) => evaluateNode(ast, card);
}

/** 对一批卡牌求值，返回命中数；出错时返回 error */
export function countMatches(
  query: string,
  cards: BuildqlCard[],
): { count: number; error?: string } {
  try {
    const fn = compileBuildql(query);
    return { count: cards.filter((c) => fn(c)).length };
  } catch (e) {
    return { count: 0, error: (e as Error).message };
  }
}
