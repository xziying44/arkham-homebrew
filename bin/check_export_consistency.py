#!/usr/bin/env python3
"""核对「homebrew 内容包」与「导出给 arkham.build 的 JSON」是否一一对应。

每个调查员逐项检查：
  1. 卡背写明的牌库张数   → deck_requirements.size
  2. 卡背写明的构筑需求   → deck_requirements.card（签名卡 + 进阶/替换替代项）
  3. 随机基础弱点         → deck_requirements.random
  4. 构筑选项             → deck_options 条数与内容
  5. 携带上限（可选）     → deck_requirements.card_limit
  6. 签名卡本身是否在导出里、且 restrictions 指向该调查员

用法：
  python3 bin/check_export_consistency.py <工作区> <内容包.pack> <导出的 arkhambuild.json>
退出码 0 = 全部通过，1 = 有差异。
"""
import json
import os
import re
import sys
from typing import Any, Dict, List

INVESTIGATOR_TYPE = "调查员"


if __package__:
    from .package_layout import resolve_layout
else:
    from package_layout import resolve_layout


def load_card(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def clean_name(name: Any) -> str:
    return re.sub(r"^<[^>]*>", "", str(name or "")).strip()


def decode_requirements(value: Any) -> Dict[str, Any]:
    """把 'size:42, card:A,B, random:...' 解析成 dict（与 arkham.build 的 decodeDeckRequirements 同构）。"""
    out: Dict[str, Any] = {}
    if isinstance(value, dict):
        return value
    for item in str(value or "").split(", "):
        if ":" not in item:
            continue
        key = item[: item.index(":")]
        entry = item[item.index(":") + 1:]
        if key == "size":
            out["size"] = int(entry) if entry.isdigit() else entry
        elif key == "card":
            codes = [c for c in re.findall(r":?[^:,]+:[^:,]+|[^:,]+", entry)]
            out.setdefault("card", {})[codes[0]] = codes
        elif key == "random":
            parts = entry.split(":")
            if len(parts) == 2:
                out.setdefault("random", []).append({"target": parts[0], "value": parts[1]})
        elif key == "card_limit":
            base, _, myriad = entry.partition("/")
            if base.isdigit():
                out["card_limit"] = {"default": int(base)}
                if myriad.isdigit():
                    out["card_limit"]["myriad"] = int(myriad)
    return out


def main() -> int:
    if len(sys.argv) < 4:
        print(__doc__)
        return 2

    workspace, pack_rel, export_file = sys.argv[1], sys.argv[2], sys.argv[3]
    pack = load_card(os.path.join(workspace, pack_rel))
    export = load_card(export_file)["data"]
    exported = {c["code"]: c for c in export.get("cards", [])}

    # 包内所有 .card（filename -> data / build_code）
    problems: List[str] = []
    cards_by_file: Dict[str, Dict[str, Any]] = {}
    for position, meta in enumerate(pack.get("cards", []), 1):
        fn = meta.get("filename")
        if not fn:
            problems.append(f"第 {position} 项没有文件名")
            continue
        p = os.path.join(workspace, fn)
        if not os.path.isfile(p):
            problems.append(f"找不到源卡 {fn}")
            continue
        cards_by_file[fn] = resolve_layout(load_card(p), meta, pack.get("meta", {}), position)
    code_by_file = {fn: str(d.get("build_code") or "") for fn, d in cards_by_file.items()}

    checked = 0

    for fn, card in cards_by_file.items():
        if card.get("type") != INVESTIGATOR_TYPE:
            continue
        checked += 1
        code = code_by_file.get(fn, "?")
        name = clean_name(card.get("name"))
        back = (card.get("back") or {}).get("card_back") or {}
        exp = exported.get(code)
        if not exp:
            problems.append(f"[{code}] {name}: 调查员不在导出结果里")
            continue
        req = decode_requirements(exp.get("deck_requirements"))

        # 1) 张数
        want_size = back.get("size")
        if not want_size:
            problems.append(f"[{code}] {name}: 卡背没有写牌库张数（导出会用默认值，卡面与 build 不一致）")
        elif req.get("size") != want_size:
            problems.append(f"[{code}] {name}: 张数 期望 {want_size} / 导出 {req.get('size')}")

        # 2) 签名卡组
        sigs = (card.get("tts_config") or {}).get("signatures") or []
        want_codes = []
        for s in sigs:
            p = s.get("path") if isinstance(s, dict) else s
            c = code_by_file.get(p)
            if c:
                want_codes.append(c)
        got_slots = list((req.get("card") or {}).keys())
        for wc in want_codes:
            if wc not in got_slots:
                problems.append(f"[{code}] {name}: 签名卡 {wc} 未出现在 deck_requirements")
            # 签名卡本身要在导出里，且 restrictions 指向本调查员（或其原版）
            sig_card = exported.get(wc)
            if not sig_card:
                problems.append(f"[{code}] {name}: 签名卡 {wc} 不在导出结果里")
            else:
                r = str(sig_card.get("restrictions") or "")
                # 平行版沿 alternate_of 继承原版的 restrictions，所以允许指向原版
                allowed = {code}
                base = exp.get("alternate_of")
                if base:
                    allowed.add(base)
                if not any(f"investigator:{a}" in r for a in allowed):
                    problems.append(
                        f"[{code}] {name}: 签名卡 {wc} restrictions={r or '空'}，未指向本调查员"
                        f"（或其原版 {base or '无'}）"
                    )

        # 3) 随机弱点
        if not req.get("random"):
            problems.append(f"[{code}] {name}: deck_requirements 缺少 random 基础弱点")

        # 4) 构筑选项
        want_opts = card.get("deck_options") or []
        got_opts = exp.get("deck_options") or []
        if len(want_opts) != len(got_opts):
            problems.append(
                f"[{code}] {name}: deck_options 条数 期望 {len(want_opts)} / 导出 {len(got_opts)}"
            )
        else:
            for i, (a, b) in enumerate(zip(want_opts, got_opts)):
                if json.dumps(a, sort_keys=True, ensure_ascii=False) != json.dumps(
                    {k: v for k, v in b.items() if v is not None}, sort_keys=True, ensure_ascii=False
                ):
                    problems.append(f"[{code}] {name}: deck_options 第 {i+1} 条内容不一致")
        # 排除项必须排在授予项之前
        seen_grant = False
        for o in got_opts:
            if o.get("not"):
                if seen_grant:
                    problems.append(f"[{code}] {name}: 排除项排在了授予项之后（会导致规则失效）")
                    break
            else:
                seen_grant = True

        # 5) 携带上限
        want_limit = card.get("card_limit")
        if want_limit:
            got_limit = req.get("card_limit") or {}
            if got_limit.get("default") != want_limit.get("default") or (
                want_limit.get("myriad") and got_limit.get("myriad") != want_limit.get("myriad")
            ):
                problems.append(
                    f"[{code}] {name}: card_limit 期望 {want_limit} / 导出 {got_limit or '无'}"
                )

    print(f"检查调查员 {checked} 名，导出卡牌 {len(exported)} 张")
    if os.environ.get("VERBOSE"):
        for fn, card in cards_by_file.items():
            if card.get("type") != INVESTIGATOR_TYPE:
                continue
            code = code_by_file.get(fn, "?")
            back = (card.get("back") or {}).get("card_back") or {}
            req = decode_requirements((exported.get(code) or {}).get("deck_requirements"))
            sigs = [
                code_by_file.get(s.get("path") if isinstance(s, dict) else s)
                for s in ((card.get("tts_config") or {}).get("signatures") or [])
            ]
            print(
                f"  {code} {clean_name(card.get('name'))}: "
                f"张数 {req.get('size')} | 签名 {[c for c in sigs if c]} | "
                f"选项 {len(req.get('card') or {})} 槽 {len((exported.get(code) or {}).get('deck_options') or [])} 条"
                f"{' | 上限 ' + str(req.get('card_limit')) if req.get('card_limit') else ''}"
            )
    if not problems:
        print("✅ 全部一致")
        return 0
    print(f"❌ 发现 {len(problems)} 处差异：")
    for p in problems:
        print("  -", p)
    return 1


if __name__ == "__main__":
    sys.exit(main())
