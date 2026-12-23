#!/usr/bin/env python3
"""
Batch re-crop high-resolution investigator mini-cards (a-mini & b-mini)
from the left portrait region of investigator main cards.

Usage:
  # 1. Dry-run to inspect matched investigator cards and output paths
  .venv/bin/python bin/recrop_investigator_minis.py --dry-run

  # 2. Sample 5 investigators into tmp-mini-preview/ for visual inspection
  .venv/bin/python bin/recrop_investigator_minis.py --sample 5 --preview-dir tmp-mini-preview

  # 3. Apply & overwrite (automatically backs up existing mini-card directories)
  .venv/bin/python bin/recrop_investigator_minis.py --apply
"""

from __future__ import annotations

import argparse
import re
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

from PIL import Image, ImageEnhance, ImageOps

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


@dataclass
class InvestigatorPair:
    card_id: str          # e.g. "19" or "1" or "01001"
    front_path: Path      # main card front (e.g. 19a.png)
    a_mini_path: Path     # target colored mini-card (e.g. 19a-mini.jpg)
    b_mini_path: Path     # target grayscale exhausted mini-card (e.g. 19b-mini.jpg)
    mini_dir: Path        # directory containing mini-cards


def parse_aspect(aspect_str: str) -> Optional[float]:
    if not aspect_str or aspect_str.lower() == "none":
        return None
    if ":" in aspect_str:
        w_s, h_s = aspect_str.split(":", 1)
        return float(w_s) / float(h_s)
    return float(aspect_str)


def crop_investigator_portrait(
    img: Image.Image,
    left_pct: float = 0.0,
    top_pct: float = 16.5,
    width_pct: float = 51.5,
    height_pct: float = 81.5,
    target_aspect: Optional[float] = 5.0 / 7.0,
) -> Image.Image:
    if img.width < img.height:
        img = img.rotate(90, expand=True)
    w, h = img.size
    x0 = int(round(w * (left_pct / 100.0)))
    y0 = int(round(h * (top_pct / 100.0)))
    cw = int(round(w * (width_pct / 100.0)))
    ch = int(round(h * (height_pct / 100.0)))

    x1 = min(w, x0 + cw)
    y1 = min(h, y0 + ch)
    cropped = img.crop((x0, y0, x1, y1))

    if target_aspect is not None:
        rw, rh = cropped.size
        cur_aspect = rw / rh
        if abs(cur_aspect - target_aspect) > 1e-3:
            if cur_aspect > target_aspect:
                # Too wide -> crop width centered
                new_w = int(round(rh * target_aspect))
                dx = max(0, (rw - new_w) // 2)
                cropped = cropped.crop((dx, 0, dx + new_w, rh))
            else:
                # Too tall -> crop height centered slightly upward (42% from top)
                new_h = int(round(rw / target_aspect))
                max_dy = max(0, rh - new_h)
                dy = int(round(max_dy * 0.42))
                dy = max(0, min(max_dy, dy))
                cropped = cropped.crop((0, dy, rw, dy + new_h))

    return cropped


def make_exhausted_back(
    portrait: Image.Image,
    brightness: float = 0.82,
    contrast: float = 1.05,
) -> Image.Image:
    gray = ImageOps.grayscale(portrait).convert("RGB")
    if contrast != 1.0:
        gray = ImageEnhance.Contrast(gray).enhance(contrast)
    if brightness != 1.0:
        gray = ImageEnhance.Brightness(gray).enhance(brightness)
    return gray


def discover_investigator_pairs(root: Path, out_ext: str = ".jpg") -> list[InvestigatorPair]:
    """
    Scan `root` for investigator main cards (e.g. *a.png / *a.jpg with a matching *b.* back)
    and existing mini-card directories (`迷你卡/`, `mini/`, etc.).
    Only matches investigator cards; skips regular player/encounter cards.
    """
    pairs: dict[str, InvestigatorPair] = {}

    # 1. Find all *a.<ext> files that have a sibling *b.<ext> (investigator front/back pair)
    for front in sorted(root.rglob("*")):
        if not front.is_file() or front.suffix.lower() not in IMAGE_EXTS:
            continue
        # Skip preview/backup/mini directories
        parts_lower = [p.lower() for p in front.parts]
        if any(
            skip in parts_lower
            for skip in ("tmp-mini-preview", "迷你卡", "mini", "原图", "对照", "并排", "净插画", "插画")
        ) or any("_backup_" in p for p in front.parts):
            continue

        m = re.match(r"^(.+?)a$", front.stem, re.IGNORECASE)
        if not m:
            continue
        card_id = m.group(1)

        # Verify sibling *b.<ext> exists in the same directory (confirms double-sided investigator card)
        has_back = any(
            (front.parent / f"{card_id}b{ext}").exists()
            for ext in IMAGE_EXTS
        )
        if not has_back:
            continue

        # Determine mini_dir: sibling `迷你卡` or `mini` if parent is `中文成品`/`成品`, else parent/迷你卡
        if front.parent.name in ("中文成品", "成品"):
            base_dir = front.parent.parent
        else:
            base_dir = front.parent

        mini_dir = base_dir / "迷你卡"
        if not mini_dir.exists() and (base_dir / "mini").exists():
            mini_dir = base_dir / "mini"

        a_mini = mini_dir / f"{card_id}a-mini{out_ext}"
        b_mini = mini_dir / f"{card_id}b-mini{out_ext}"

        key = str(front.resolve())
        pairs[key] = InvestigatorPair(
            card_id=card_id,
            front_path=front,
            a_mini_path=a_mini,
            b_mini_path=b_mini,
            mini_dir=mini_dir,
        )

    return list(pairs.values())


def discover_portraits_dir_pairs(
    portraits_dir: Path, cards_dir: Path, out_ext: str = ".jpg"
) -> list[InvestigatorPair]:
    """
    Scan `portraits_dir` for `<id>.jpg` (ignoring `<id>b.jpg`), and match each
    to `<id>.{jpg,png,webp,jpeg}` in `cards_dir`.
    """
    pairs: list[InvestigatorPair] = []
    for p_file in sorted(portraits_dir.iterdir()):
        if not p_file.is_file() or p_file.suffix.lower() not in IMAGE_EXTS:
            continue
        stem = p_file.stem
        if stem.endswith("b"):
            continue

        # Find matching main card in cards_dir
        front_path: Optional[Path] = None
        for ext in (".jpg", ".png", ".webp", ".jpeg"):
            cand = cards_dir / f"{stem}{ext}"
            if cand.exists():
                front_path = cand
                break
        if front_path is None:
            continue

        pairs.append(
            InvestigatorPair(
                card_id=stem,
                front_path=front_path,
                a_mini_path=portraits_dir / f"{stem}{out_ext}",
                b_mini_path=portraits_dir / f"{stem}b{out_ext}",
                mini_dir=portraits_dir,
            )
        )
    return pairs


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Re-crop investigator mini-cards (a-mini & b-mini) from main cards."
    )
    parser.add_argument(
        "--src-dir",
        type=Path,
        default=Path("output"),
        help="Root directory to scan for investigator main cards (default: output)",
    )
    parser.add_argument(
        "--portraits-dir",
        type=Path,
        default=None,
        help="Existing portraits directory (e.g. ArkhamHorror/.../portraits) to overwrite",
    )
    parser.add_argument(
        "--cards-dir",
        type=Path,
        default=None,
        help="Main cards directory (e.g. ArkhamHorror/.../cards) used with --portraits-dir",
    )
    parser.add_argument(
        "--aspect",
        type=str,
        default="5:7",
        help="Target aspect ratio for mini-cards, e.g. '5:7' or 'none' (default: 5:7)",
    )
    parser.add_argument(
        "--format",
        choices=["jpg", "webp"],
        default="jpg",
        help="Output image format (default: jpg)",
    )
    parser.add_argument(
        "--quality",
        type=int,
        default=92,
        help="Output quality 1-100 (default: 92)",
    )
    parser.add_argument(
        "--brightness",
        type=float,
        default=0.82,
        help="Brightness factor for exhausted b-mini (default: 0.82)",
    )
    parser.add_argument(
        "--sample",
        type=int,
        default=0,
        help="Process only N sample investigators into --preview-dir",
    )
    parser.add_argument(
        "--preview-dir",
        type=Path,
        default=Path("tmp-mini-preview"),
        help="Preview output directory when --sample > 0 (default: tmp-mini-preview)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="List matched investigator cards and target paths without writing files",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Overwrite target mini-card files (with automatic directory backup)",
    )

    args = parser.parse_args()
    out_ext = f".{args.format}"
    target_aspect = parse_aspect(args.aspect)

    if args.portraits_dir is not None:
        if args.cards_dir is None:
            parser.error("--cards-dir is required when --portraits-dir is set")
        pairs = discover_portraits_dir_pairs(
            args.portraits_dir, args.cards_dir, out_ext=out_ext
        )
    else:
        pairs = discover_investigator_pairs(args.src_dir, out_ext=out_ext)
    if not pairs:
        print(f"No investigator main card pairs (*a + *b) found under: {args.src_dir}")
        return

    print(f"Discovered {len(pairs)} investigator(s) under {args.src_dir}:")
    for p in pairs:
        print(f"  [{p.card_id}] {p.front_path} -> {p.a_mini_path.name}, {p.b_mini_path.name}")

    if args.dry_run:
        print("\n[dry-run] No files written.")
        return

    if args.sample > 0:
        selected = pairs[: args.sample]
        args.preview_dir.mkdir(parents=True, exist_ok=True)
        print(f"\n[sample] Generating {len(selected)} pair(s) into {args.preview_dir}/ ...")
        for p in selected:
            with Image.open(p.front_path) as im:
                rgb = im.convert("RGB")
                portrait = crop_investigator_portrait(rgb, target_aspect=target_aspect)
                exhausted = make_exhausted_back(portrait, brightness=args.brightness)

                out_a = args.preview_dir / p.a_mini_path.name
                out_b = args.preview_dir / p.b_mini_path.name
                portrait.save(out_a, quality=args.quality)
                exhausted.save(out_b, quality=args.quality)
                print(f"  Saved {out_a} ({portrait.size[0]}x{portrait.size[1]}) & {out_b}")
        return

    if not args.apply:
        print("\nSpecify --dry-run, --sample N, or --apply to execute.")
        return

    # Backup existing mini_dirs before overwriting
    backed_up: set[Path] = set()
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    for p in pairs:
        if p.mini_dir.exists() and p.mini_dir not in backed_up:
            backup_dir = p.mini_dir.parent / f"{p.mini_dir.name}_backup_{ts}"
            shutil.copytree(p.mini_dir, backup_dir)
            print(f"[backup] {p.mini_dir} -> {backup_dir}")
            backed_up.add(p.mini_dir)

    for p in pairs:
        p.mini_dir.mkdir(parents=True, exist_ok=True)
        with Image.open(p.front_path) as im:
            rgb = im.convert("RGB")
            portrait = crop_investigator_portrait(rgb, target_aspect=target_aspect)
            exhausted = make_exhausted_back(portrait, brightness=args.brightness)
            portrait.save(p.a_mini_path, quality=args.quality)
            exhausted.save(p.b_mini_path, quality=args.quality)
            print(f"  [apply] {p.a_mini_path} & {p.b_mini_path}")


if __name__ == "__main__":
    main()
