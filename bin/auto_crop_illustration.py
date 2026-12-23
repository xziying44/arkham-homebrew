#!/usr/bin/env python3
"""Extract card illustrations with aligned print masks and subject-aware framing."""
from argparse import ArgumentParser
from importlib import import_module
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
IMAGE_SUFFIXES = {".avif", ".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff"}
FACE = re.compile(r"(\d{5,6}[a-z]*(?:[-_][A-Za-z0-9-]+)?)(?=$|[._ -])")
TYPES = {
    "调查员": "investigator", "调查员卡": "investigator",
    "调查员正面": "investigator", "调查员卡背": "investigator", "调查员背面": "investigator",
    "支援": "asset", "支援卡": "asset", "事件": "event", "事件卡": "event",
    "技能": "skill", "技能卡": "skill", "敌人": "enemy", "敌人卡": "enemy",
    "诡计": "treachery", "诡计卡": "treachery", "地点": "location", "地点卡": "location",
    "场景卡": "act", "场景卡-大画": "act", "密谋卡": "agenda", "密谋卡-大画": "agenda",
    "冒险参考卡": "scenario", "故事卡": "story", "密钥卡": "key",
    "敌人地点": "enemy_location", "遭遇小卡": "mini", "塔罗": "tarot",
    "campaign_side": "campaign_side",
}


class Review(ValueError):
    """The card could not be safely cropped with the available evidence."""


def read_rows(path):
    raw = path.read_text(encoding="utf-8-sig")
    if raw.lstrip().startswith("["):
        rows = json.loads(raw)
    else:
        rows = []
        for number, line in enumerate(raw.splitlines(), 1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                rows.append({"input_error": f"清单第 {number} 行 JSON 无效：{exc.msg}"})
    if not isinstance(rows, list):
        raise ValueError("批清单必须为 JSONL 对象或 JSON 对象数组")
    return [
        row if isinstance(row, dict) else {"input_error": f"清单第 {index} 条不是对象"}
        for index, row in enumerate(rows, 1)
    ]


def parse_aspect(value):
    parts = str(value).split(":")
    ratio = float(parts[0]) / float(parts[1]) if len(parts) == 2 else float(value)
    if not .35 <= ratio <= 3.0:
        raise ValueError("目标宽高比必须在 0.35 至 3.0 之间")
    return ratio


def parse_season(value):
    if str(value) in ("1", "1.0", "第一季"):
        return 1
    if str(value) in ("2", "2.0", "第二季"):
        return 2
    raise ValueError("季别必须为 1 或 2")


class Catalog:
    def __init__(self, project, data):
        self.project = project
        path = data or project / "data/cards.json"
        self.cards = {}
        if path.is_file():
            rows = json.loads(path.read_text(encoding="utf-8-sig"))
            if isinstance(rows, dict):
                rows = rows.get("cards", [])
            self.cards = {str(row["code"]): row for row in rows if "code" in row}

    def get(self, row, source):
        match = FACE.match(source.stem)
        code = str(row.get("id") or row.get("code") or (match.group(1) if match else ""))
        if re.match(r"c\d", code):
            code = code[1:]
        base = code.split("_", 1)[0].split("-", 1)[0]
        record = self.cards.get(code) or self.cards.get(base) or (
            self.cards.get(base[:-1]) or self.cards.get(base[:-1] + "a")
            if base.endswith("b") else self.cards.get(base + "a") if base.isdecimal() else None)
        meta = dict(record or {})
        meta.update({key: value for key, value in row.items() if value is not None})
        meta["code"] = code
        meta["id"] = code
        if row.get("variant"):
            meta["templateVariant"] = row["variant"]
        if row.get("side") is not None:
            meta["is_back"] = row["side"] == "back"
        kind = row.get("type") or row.get("type_code")
        normalized = TYPES.get(str(kind), str(kind).lower())
        if normalized in TYPES.values() or normalized in {"act_large", "agenda_large", "investigator_back"}:
            meta["type_code"] = normalized
        elif not meta.get("type_code") and kind:
            meta["type_code"] = normalized
        if row.get("season") is not None or row.get("art_version") is not None:
            season = parse_season(row.get("season") or row["art_version"])
        else:
            pack = meta.get("pack_code", "")
            second_pack = pack in {"core_2026", "tom", "car", "and", "mar", "mig", "potd"}
            chapter_two_deck = bool(re.fullmatch(r"60[1-5](?:5[1-9]|[67]\d|8[0-4])", base))
            season = 2 if second_pack or chapter_two_deck or bool(re.match(r"(?:12|13)\d{3}", base)) else 1
            if season == 1 and code and not (row.get("template") or row.get("mask")) and (self.project / "images").is_dir():
                catalog_has_face = getattr(import_module("illustration_crop.season_two"), "has_card", None)
                if catalog_has_face and catalog_has_face(code, self.project):
                    season = 2
        meta["season"] = season
        meta["art_version"] = f"{season}.0"
        if "side" not in meta:
            meta["side"] = "back" if base.endswith("b") else "front"
        return meta


def explicit_candidate(template, mask_path):
    from PIL import Image, ImageOps
    import numpy as np
    if template:
        with Image.open(template) as image:
            raw = ImageOps.exif_transpose(image)
            if "A" not in raw.getbands() and "transparency" not in raw.info:
                raise Review("显式模板需包含真实的 Alpha 画窗")
            frame = np.array(raw.convert("RGBA"))
        return {"name": Path(template).name, "frame": frame, "mask": frame[:, :, 3] <= 10,
                "rotation": 0}
    if mask_path:
        with Image.open(mask_path) as image:
            mask = np.array(ImageOps.exif_transpose(image).convert("L")) >= 250
        return {"name": Path(mask_path).name, "mask": mask, "rotation": 0}
    raise Review("未提供显式模板或掩码")


def find_alignment(rgb, meta, project, min_score):
    import numpy as np
    from illustration_crop.align import aligned_mask, register

    if meta.get("template") and meta.get("mask"):
        raise Review("透明模板和显式掩码请二选一")
    if meta.get("template") or meta.get("mask"):
        options = [explicit_candidate(meta.get("template"), meta.get("mask"))]
    else:
        if not meta.get("type_code") and meta["season"] != 2:
            raise Review("没有可判定的印刷卡型，请传入卡号、卡型或显式模板")
        module = import_module(f"illustration_crop.season_{'one' if meta['season'] == 1 else 'two'}")
        options = module.candidates(meta, rgb, project)
    if not options:
        raise Review("没有适用的带画模板，或该牌面没有独立插画")

    results = []
    failures = []
    for candidate in options:
        rotation = int(meta.get("rotation") if meta.get("rotation") is not None else candidate.get("rotation", 0))
        if rotation not in (0, 90, 180, 270):
            raise Review("旋转只支持 0、90、180、270 度")
        upright = np.ascontiguousarray(np.rot90(rgb, rotation // 90))
        try:
            aligned = (register(candidate, upright, min_score) if "frame" in candidate
                       else aligned_mask(candidate["mask"], upright))
        except ValueError as exc:
            failures.append(str(exc))
            continue
        results.append((aligned, upright, rotation))
    if not results:
        raise Review("；".join(dict.fromkeys(failures)) or "未能配准卡框")

    results.sort(key=lambda item: item[0].score, reverse=True)
    best, upright, rotation = results[0]
    for alternate, _, alt_rotation in results[1:]:
        if best.score - alternate.score > .022:
            break
        if alt_rotation != rotation:
            raise Review("无法区分两种相近的牌面方向，请显式指定旋转")
        overlap = np.count_nonzero(best.mask & alternate.mask)
        union = np.count_nonzero(best.mask | alternate.mask)
        if overlap < .80 * union:
            raise Review("两个近似匹配模板的净区有显著差别，请指定印刷变体")
        best.mask &= alternate.mask
    return best, upright, rotation


def _original_box(box, original, rotation):
    x, y, w, h = box
    original_h, original_w = original.shape[:2]
    if rotation == 90:
        return [original_w - y - h, x, h, w]
    if rotation == 180:
        return [original_w - x - w, original_h - y - h, w, h]
    if rotation == 270:
        return [y, original_h - x - w, h, w]
    return [x, y, w, h]


def _original_point(point, original, rotation):
    if point is None:
        return None
    x, y = point
    original_h, original_w = original.shape[:2]
    if rotation == 90:
        return [original_w - 1 - y, x]
    if rotation == 180:
        return [original_w - 1 - x, original_h - 1 - y]
    if rotation == 270:
        return [y, original_h - 1 - x]
    return [x, y]


def draw_overlay(rgb, output, safe=None, box=None, focus=None, note=""):
    from PIL import Image, ImageDraw
    import numpy as np
    image = Image.fromarray(rgb)
    if safe is not None:
        tinted = Image.new("RGB", image.size, "#ba2233")
        blocked = Image.fromarray(np.where(safe, 0, 105).astype(np.uint8))
        image = Image.composite(tinted, image, blocked)
    pen = ImageDraw.Draw(image)
    if box:
        x, y, w, h = box
        pen.rectangle((x, y, x + w - 1, y + h - 1), outline="#63ffb0",
                      width=max(2, round(min(image.size) / 300)))
    if focus:
        x, y = focus
        mark = max(5, round(min(image.size) / 75))
        pen.ellipse((x - mark, y - mark, x + mark, y + mark), outline="#f6d770", width=3)
        pen.line((x - mark - 4, y, x + mark + 4, y), fill="#f6d770", width=2)
        pen.line((x, y - mark - 4, x, y + mark + 4), fill="#f6d770", width=2)
    if note:
        pen.rectangle((0, 0, 96, 18), fill="#6d1121")
        pen.text((4, 3), note, fill="white")
    image.save(output)


def run_one(row, source, key, output, args, catalog):
    from PIL import Image, ImageOps
    import numpy as np
    from illustration_crop.align import contains_text_panel
    from illustration_crop.subject import select

    frame_png = output / "对照" / f"{key}.png"
    result = {"source": str(source), "id": row.get("id"), "key": key}
    original = None
    safe_original = None
    try:
        meta = catalog.get({**row, "source": str(source)}, source)
        result.update(id=meta["code"], season=meta["season"], type=meta.get("type_code"))
        with Image.open(source) as image:
            original = np.array(ImageOps.exif_transpose(image).convert("RGB"))
        result["source_size"] = [int(x) for x in original.shape[:2][::-1]]
        if min(original.shape[:2]) < 125:
            raise Review("原卡尺寸过小，无法可靠判断插画与卡框边界")
        aligned, upright, rotation = find_alignment(original, meta, args.project, args.min_alignment)
        safe_original = np.rot90(aligned.mask, -rotation // 90)
        result.update(rotation=rotation, aligned_size=[int(x) for x in upright.shape[:2][::-1]],
                      template=aligned.name, alignment_score=round(aligned.score, 5),
                      alignment_support=round(aligned.support, 5), template_transform=aligned.transform,
                      registration_method=aligned.method)
        subject = select(upright, aligned.mask, args.project, parse_aspect(meta.get("aspect", args.aspect)))
        x, y, w, h = [int(number) for number in subject["box"]]
        if min(w, h) < 24 or min(x, y) < 0 or x + w > upright.shape[1] or y + h > upright.shape[0]:
            raise Review("主体候选窗越界或太小")
        if not bool(aligned.mask[y:y + h, x:x + w].all()):
            raise Review("像素复核发现候选窗触及卡框，拒绝导出")
        art = upright[y:y + h, x:x + w]
        if contains_text_panel(art):
            raise Review("候选窗含疑似多行印刷规则文字，拒绝导出")
        box = [x, y, w, h]
        original_box = _original_box(box, original, rotation)
        focus = subject.get("focus")
        original_focus = _original_point(focus, original, rotation)
        crop = output / "净插画" / f"{key}.png"
        Image.fromarray(art).save(crop)
        draw_overlay(original, frame_png, safe_original, original_box, original_focus)
        result.update(status="ready", crop=str(crop.relative_to(output)),
                      overlay=str(frame_png.relative_to(output)), box=original_box,
                      box_upright=box, focus=original_focus, focus_upright=focus,
                      faces_upright=subject.get("faces", []), objects_upright=subject.get("objects", []),
                      subject_method=subject.get("method"), subject_score=subject.get("score"),
                      mask_clean_fraction=1.0)
    except (Review, ValueError) as exc:
        result.update(status="review", reason=str(exc))
        if original is not None:
            draw_overlay(original, frame_png, safe_original, note="REVIEW")
            result["overlay"] = str(frame_png.relative_to(output))
    except (OSError, RuntimeError, ImportError, KeyError, TypeError) as exc:
        result.update(status="error", reason=str(exc))
    return result


def options(argv):
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", type=Path, help="整卡图或图片目录")
    parser.add_argument("--manifest", type=Path, help="JSONL/JSON 批清单，每条提供 source")
    parser.add_argument("--output", required=True, type=Path, help="新的或空的输出目录")
    parser.add_argument("--project", default=ROOT, type=Path, help="工坊根目录，仅在自动模板模式使用")
    parser.add_argument("--metadata", type=Path, help="工坊 cards.json 或兼容卡表")
    parser.add_argument("--id", help="精确卡图编号。默认从文件名匹配")
    parser.add_argument("--season", choices=("1", "2"), help="显式指定印刷季别")
    parser.add_argument("--type", help="印刷卡型，如 investigator、asset、地点卡")
    parser.add_argument("--side", choices=("front", "back"), help="显式指定牌面")
    parser.add_argument("--variant", help="显式指定工坊印刷变体")
    parser.add_argument("--template", type=Path, help="显式真值透明 PNG 模板，不需要卡号")
    parser.add_argument("--mask", type=Path, help="显式黑白 PNG 掩码，白色为插画净区")
    parser.add_argument("--rotation", type=int, choices=(0, 90, 180, 270), help="源图逆时针旋转至正向的度数")
    parser.add_argument("--aspect", default="16:9", help="裁切宽高比，例如 16:9、4:3 或 1")
    parser.add_argument("--min-alignment", type=float, default=.20, help="允许的最低配准分数，范围 0.20–1.0")
    args = parser.parse_args(argv)
    if bool(args.input) == bool(args.manifest):
        parser.error("请提供一个输入路径或 --manifest")
    if args.template and args.mask:
        parser.error("--template 和 --mask 请二选一")
    if not .20 <= args.min_alignment <= 1:
        parser.error("--min-alignment 必须在 0.20 至 1.0 之间")
    try:
        parse_aspect(args.aspect)
    except (ValueError, ZeroDivisionError):
        parser.error("--aspect 不是有效的宽高比")
    return args


def jobs(args):
    if args.manifest:
        manifest = args.manifest.resolve()
        for row in read_rows(manifest):
            image = row.get("source") or row.get("input") or row.get("path")
            if not image:
                yield {"input_error": row.get("input_error") or "批清单条目缺少 source"}, manifest
                continue
            for name in ("template", "mask"):
                if row.get(name):
                    row[name] = (manifest.parent / row[name]).resolve()
            yield row, (manifest.parent / image).resolve()
    elif args.input.is_dir():
        for path in sorted(args.input.iterdir()):
            if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES:
                yield {}, path.resolve()
    else:
        yield {}, args.input.resolve()


def main(argv=None):
    args = options(argv)
    try:
        import cv2
        import numpy
        from PIL import Image
    except ImportError:
        print("缺少图像依赖。请运行 python -m pip install -r bin/requirements-illustration-crop.txt。",
              file=sys.stderr)
        return 2
    cv2.setNumThreads(1)
    try:
        pending = list(jobs(args))
        if not pending:
            raise ValueError("没有找到支持的图片文件")
        output = args.output.resolve()
        if output.exists() and any(output.iterdir()):
            raise ValueError("请选择一个新的或空的输出目录")
        catalog = Catalog(args.project, args.metadata)
        (output / "净插画").mkdir(parents=True)
        (output / "对照").mkdir()
    except (ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    cli = {key: getattr(args, key) for key in
           ("id", "season", "type", "side", "variant", "template", "mask", "rotation")
           if getattr(args, key) is not None}
    for key in ("template", "mask"):
        if key in cli:
            cli[key] = cli[key].resolve()
    counts = {}
    with (output / "坐标.jsonl").open("w", encoding="utf-8") as report:
        for index, (row, source) in enumerate(pending, 1):
            key = re.sub(r"[^\w.-]+", "_", str(row.get("id") or cli.get("id") or source.stem)).strip(".")[:68]
            key = f"{index:04d}-{key or 'card'}"
            try:
                if row.get("input_error"):
                    raise ValueError(row["input_error"])
                result = run_one({**cli, **row}, source, key, output, args, catalog)
            except Exception as exc:  # Isolate unexpected errors to this card.
                result = {"source": str(source), "key": key, "status": "error", "reason": str(exc)}
            counts[result["status"]] = counts.get(result["status"], 0) + 1
            report.write(json.dumps(result, ensure_ascii=False) + "\n")
            report.flush()
            print(f"{key} {result['status']}" + (f" · {result['reason']}" if "reason" in result else ""))
    print(json.dumps(counts, ensure_ascii=False))
    return 0 if counts.get("ready") else 1


if __name__ == "__main__":
    raise SystemExit(main())
