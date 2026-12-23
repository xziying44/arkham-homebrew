"""Export arkham-homebrew content packages into ARKPACK1 (.pack) archives.

The binary container format, manifest schema, SHA-256 digest algorithm, and
story/investigator directory rules match ArkhamCore (src/arkham/asset-packs.ts)
and ArkhamDesktop (local-asset-packs.mjs) byte-for-byte.
"""
from __future__ import annotations

import argparse
import base64
from collections import Counter
from copy import deepcopy
import hashlib
import io
import json
import os
import re
import struct
import sys
import tempfile
import unicodedata
import zlib
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import unquote, urlparse

from PIL import Image, ImageOps

from bin.card2arkhamdb import Card2ArkhamDBConverter
from bin.card_icons import IconStore, png_url, read_svg
from bin.incremental_export import (
    DEFAULT_BACK_TYPES,
    export_images,
    export_lock,
    path_component,
    write_json,
)

PACK_MAGIC = b"ARKPACK\x01"
PACK_HEADER_FMT = "<8sIIIIQ"
PACK_HEADER_BYTES = 32
MAX_INDEX_STORED_BYTES = 16 * 1024 * 1024
MAX_INDEX_RAW_BYTES = 32 * 1024 * 1024
MAX_ENTRY_RAW_BYTES = 64 * 1024 * 1024
MAX_COVER_RAW_BYTES = 8 * 1024 * 1024
MAX_MANIFEST_FILES = 100_000
MAX_IMAGE_PATH_LENGTH = 1024
CODEC_STORE = 0
CODEC_DEFLATE_RAW = 1

VALID_PACK_ID = re.compile(r"^[a-zA-Z0-9_-]+(?:\.[a-zA-Z0-9_-]+)*$")
VALID_MOUNT_PREFIX = re.compile(r"^[a-zA-Z0-9_-]+(?:/[a-zA-Z0-9_-]+)*$")
VALID_DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
VALID_LANG_SEGMENT = re.compile(r"^[a-z]{2,3}(?:-[a-zA-Z0-9]{2,8})*$")
CONTROL_OR_UNSAFE = re.compile(r"[\x00-\x1f\x7f\\?#%]")
WINDOWS_DRIVE = re.compile(r"^[a-zA-Z]:")

VALID_PACK_KINDS = frozenset({"story", "investigator"})
VALID_STORY_SUBKINDS = frozenset({"campaign", "standalone", "challenge", "variant"})
FORBIDDEN_TOP_LEVEL_DIRS = frozenset({"boxes", "sets", "gallery"})
IMAGE_EXTENSIONS = frozenset({".avif", ".jpeg", ".jpg", ".png", ".svg", ".webp"})

STORY_TOP_LEVEL_DIRS = frozenset({
    "covers",
    "icons",
    "encounter-sets",
    "cards",
    "backs",
    "portraits",
    "mini-cards",
    "location-lower",
    "chaos-tokens",
    "keys",
    "seals",
    "tarot",
    "use-icons",
    "extra",
})
STORY_LANG_DIRS = frozenset({"cards", "tarot"})

INVESTIGATOR_TOP_LEVEL_DIRS = frozenset({
    "cards",
    "portraits",
    "customizations",
    "use-icons",
    "icons",
    "covers",
    "mini-cards",
    "backs",
})
INVESTIGATOR_LANG_DIRS = frozenset({"cards", "customizations"})


def is_arkpack1_file(path: str | Path) -> bool:
    """Return True if *path* starts with the ARKPACK1 binary magic header."""
    try:
        p = Path(path)
        if p.is_symlink() or not p.is_file():
            return False
        with p.open("rb") as fh:
            return fh.read(len(PACK_MAGIC)) == PACK_MAGIC
    except OSError:
        return False


def is_valid_asset_path(file_path: str) -> bool:
    """Validate a relative image path against traversal, hidden segments, and legacy prefixes."""
    if (
        not isinstance(file_path, str)
        or not file_path
        or len(file_path) > MAX_IMAGE_PATH_LENGTH
        or file_path.startswith("/")
        or file_path.endswith("/")
        or CONTROL_OR_UNSAFE.search(file_path)
    ):
        return False
    segments = file_path.split("/")
    if segments[0].lower() in FORBIDDEN_TOP_LEVEL_DIRS:
        return False
    for i, segment in enumerate(segments):
        if (
            not segment
            or segment in (".", "..")
            or segment.startswith(".")
            or segment.endswith(".")
            or (i == 0 and WINDOWS_DRIVE.match(segment))
        ):
            return False
    file_name = segments[-1]
    ext = os.path.splitext(file_name)[1].lower()
    return bool(ext and ext in IMAGE_EXTENSIONS and len(file_name) > len(ext))


def is_valid_pack_asset_path(file_path: str, kind: str) -> bool:
    """Validate a relative image path against the story/investigator directory whitelist."""
    if kind not in VALID_PACK_KINDS or not is_valid_asset_path(file_path):
        return False
    segments = file_path.split("/")
    if len(segments) < 2:
        return False
    allowed_top = STORY_TOP_LEVEL_DIRS if kind == "story" else INVESTIGATOR_TOP_LEVEL_DIRS
    if segments[0] in allowed_top:
        return True
    if len(segments) >= 3 and VALID_LANG_SEGMENT.match(segments[0]):
        allowed_lang = STORY_LANG_DIRS if kind == "story" else INVESTIGATOR_LANG_DIRS
        return segments[1] in allowed_lang
    return False


def normalize_encounter_slug(raw: str, fallback: str = "") -> str:
    """Normalize an encounter_code or icon stem into lowercase ASCII kebab-case."""
    text = unicodedata.normalize("NFD", str(raw or ""))
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    text = text.lower().replace("_", "-")
    text = re.sub(r"[^a-z0-9-]+", "-", text)
    text = re.sub(r"-+", "-", text).strip("-")
    if text:
        return text
    if fallback:
        fb = re.sub(r"[^a-z0-9-]+", "-", fallback.lower()).strip("-")
        if fb:
            return fb
    return ""


def _deflate_raw(data: bytes) -> bytes:
    compressor = zlib.compressobj(level=9, wbits=-15)
    return compressor.compress(data) + compressor.flush()


def _inflate_raw(data: bytes, max_output_length: int) -> bytes:
    decompressor = zlib.decompressobj(wbits=-15)
    out = decompressor.decompress(data, max_output_length + 1)
    if len(out) > max_output_length or decompressor.unconsumed_tail:
        raise ValueError("Decompressed data exceeded expected size limit")
    out += decompressor.flush()
    if len(out) > max_output_length:
        raise ValueError("Decompressed data exceeded expected size limit")
    return out


def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _validate_manifest_meta(meta: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(meta, dict):
        raise ValueError("manifest must be a dict")
    pack_id = meta.get("id")
    version = meta.get("version")
    kind = meta.get("kind")
    story_kind = meta.get("storyKind")
    mount = meta.get("mount")
    series = meta.get("series")
    cover = meta.get("cover")

    if not isinstance(pack_id, str) or not VALID_PACK_ID.match(pack_id):
        raise ValueError(f"Invalid asset pack id: {pack_id!r}")
    if not isinstance(version, str) or not version or len(version) > 64:
        raise ValueError(f"Invalid asset pack version: {version!r}")
    if kind not in VALID_PACK_KINDS:
        raise ValueError(f"Invalid asset pack kind: {kind!r}")
    if story_kind is not None:
        if kind != "story" or story_kind not in VALID_STORY_SUBKINDS:
            raise ValueError(f"Invalid storyKind {story_kind!r} for kind={kind!r}")
    if not isinstance(mount, str) or (mount != "" and not VALID_MOUNT_PREFIX.match(mount)):
        raise ValueError(f"Invalid asset mount prefix: {mount!r}")
    if series is not None and (not isinstance(series, str) or not VALID_PACK_ID.match(series)):
        raise ValueError(f"Invalid asset pack series: {series!r}")

    if "cover" in meta and (
        not is_valid_pack_asset_path(cover, kind)
        or Path(cover).suffix.lower() == ".svg"
    ):
        raise ValueError("Invalid asset manifest cover path")

    out: Dict[str, Any] = {
        "schema": 1,
        "id": pack_id,
        "version": version,
        "kind": kind,
        "mount": mount,
    }
    if story_kind is not None:
        out["storyKind"] = story_kind
    if series is not None:
        out["series"] = series
    if cover is not None:
        out["cover"] = cover
    return out


def pack_arkpack1(out_file: str | Path, manifest_meta: Dict[str, Any], file_map: Dict[str, bytes]) -> Dict[str, Any]:
    """Write an ARKPACK1 (.pack) archive atomically and return its summary."""
    meta = _validate_manifest_meta(manifest_meta)
    kind = meta["kind"]
    story_kind = meta.get("storyKind")
    if len(file_map) > MAX_MANIFEST_FILES:
        raise ValueError(f"Too many files in asset pack: {len(file_map)}")

    cover = meta.get("cover")
    if cover is not None and (cover not in file_map or len(file_map[cover]) > MAX_COVER_RAW_BYTES):
        raise ValueError("Asset manifest cover is missing from the archive or exceeds 8 MiB")

    sorted_paths = sorted(file_map.keys())
    has_cover = False
    has_encounter_set = False
    digest_hash = hashlib.sha256()
    entries: List[List[Any]] = []
    chunks: List[bytes] = []
    offset = 0

    for rel in sorted_paths:
        if not is_valid_pack_asset_path(rel, kind):
            raise ValueError(f"Path not allowed for {kind} asset pack: {rel}")
        raw = bytes(file_map[rel])
        if len(raw) > MAX_ENTRY_RAW_BYTES:
            raise ValueError(f"Entry exceeds max raw size (64 MiB): {rel}")
        if rel.startswith("covers/"):
            has_cover = True
        elif rel.startswith("encounter-sets/"):
            has_encounter_set = True

        digest_hash.update(f"{rel}\0{_sha256_hex(raw)}\n".encode("utf-8"))
        stored = raw
        codec = CODEC_STORE
        if rel.lower().endswith(".svg") and raw:
            deflated = _deflate_raw(raw)
            if 0 < len(deflated) < len(raw):
                stored = deflated
                codec = CODEC_DEFLATE_RAW
        entry_crc = zlib.crc32(raw) & 0xFFFFFFFF
        entries.append([rel, offset, len(stored), len(raw), codec, entry_crc])
        chunks.append(stored)
        offset += len(stored)

    if kind == "story":
        if not has_encounter_set:
            raise ValueError("Story asset pack must contain at least one encounter-sets/* file")
        if story_kind != "variant" and not has_cover:
            raise ValueError(f"Story asset pack (storyKind={story_kind or 'unspecified'}) must contain at least one covers/* file")

    meta["digest"] = f"sha256:{digest_hash.hexdigest()}"
    index_obj = {"manifest": meta, "entries": entries}
    index_raw = json.dumps(index_obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(index_raw) > MAX_INDEX_RAW_BYTES:
        raise ValueError("ARKPACK1 raw index exceeds 32 MiB limit")
    index_stored = _deflate_raw(index_raw)
    if not (1 <= len(index_stored) <= MAX_INDEX_STORED_BYTES):
        raise ValueError("ARKPACK1 compressed index exceeds valid size bounds")
    index_crc = zlib.crc32(index_stored) & 0xFFFFFFFF

    header = struct.pack(
        PACK_HEADER_FMT,
        PACK_MAGIC,
        0,
        len(index_stored),
        len(index_raw),
        index_crc,
        offset,
    )

    dest = Path(out_file)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        staged = Path(tmp) / dest.name
        with staged.open("wb") as fh:
            fh.write(header)
            fh.write(index_stored)
            for chunk in chunks:
                fh.write(chunk)
        os.replace(staged, dest)

    return {
        "path": str(dest),
        "id": meta["id"],
        "version": meta["version"],
        "kind": meta["kind"],
        **({"storyKind": story_kind} if story_kind is not None else {}),
        **({"series": meta["series"]} if "series" in meta else {}),
        "mount": meta["mount"],
        **({"cover": cover} if cover is not None else {}),
        "digest": meta["digest"],
        "files": len(entries),
        "sizeBytes": dest.stat().st_size,
        "format": "pack",
    }


def verify_arkpack1(pack_file: str | Path) -> Dict[str, Any]:
    """Verify an ARKPACK1 (.pack) file header, index CRC32, entry bounds, CRCs, and SHA-256 digest."""
    p = Path(pack_file)
    if p.is_symlink() or not p.is_file():
        raise ValueError(f"Asset pack is missing or not a regular file: {p}")
    file_size = p.stat().st_size
    if file_size < PACK_HEADER_BYTES:
        raise ValueError(f"Asset pack truncated (< 32 bytes): {p}")

    with p.open("rb") as fh:
        header = fh.read(PACK_HEADER_BYTES)
        magic, flags, idx_stored, idx_raw, idx_crc, payload_bytes = struct.unpack(PACK_HEADER_FMT, header)
        if magic != PACK_MAGIC:
            raise ValueError(f"Invalid ARKPACK1 magic in {p}")
        if flags != 0:
            raise ValueError(f"Unsupported ARKPACK1 flags ({flags}) in {p}")
        if not (1 <= idx_stored <= MAX_INDEX_STORED_BYTES) or not (1 <= idx_raw <= MAX_INDEX_RAW_BYTES):
            raise ValueError(f"Invalid ARKPACK1 index dimensions in {p}")
        payload_start = PACK_HEADER_BYTES + idx_stored
        if payload_start + payload_bytes != file_size:
            raise ValueError(f"ARKPACK1 file size mismatch in {p}")

        comp_idx = fh.read(idx_stored)
        if (zlib.crc32(comp_idx) & 0xFFFFFFFF) != idx_crc:
            raise ValueError(f"ARKPACK1 index CRC32 mismatch in {p}")
        raw_idx = _inflate_raw(comp_idx, idx_raw)
        if len(raw_idx) != idx_raw:
            raise ValueError(f"ARKPACK1 raw index length mismatch in {p}")
        parsed = json.loads(raw_idx.decode("utf-8"))
        if not isinstance(parsed, dict):
            raise ValueError(f"Invalid ARKPACK1 index JSON in {p}")
        manifest = parsed.get("manifest")
        entries = parsed.get("entries")
        if not isinstance(manifest, dict) or manifest.get("schema") != 1:
            raise ValueError(f"Unsupported manifest schema in {p}")
        meta = _validate_manifest_meta(manifest)
        expected_digest = manifest.get("digest")
        if not isinstance(expected_digest, str) or not VALID_DIGEST.match(expected_digest):
            raise ValueError(f"Invalid digest in {p}")
        if not isinstance(entries, list) or len(entries) > MAX_MANIFEST_FILES:
            raise ValueError(f"Invalid entries array in {p}")

        digest_hash = hashlib.sha256()
        expected_offset = 0
        prev_rel: Optional[str] = None
        has_cover = False
        has_declared_cover = "cover" not in meta
        has_encounter_set = False

        for item in entries:
            if not isinstance(item, list) or len(item) != 6:
                raise ValueError(f"Malformed entry in {p}")
            rel, offset, stored_len, raw_len, codec, entry_crc = item
            if not isinstance(rel, str) or not is_valid_pack_asset_path(rel, meta["kind"]):
                raise ValueError(f"Invalid path for {meta['kind']} pack in {p}: {rel!r}")
            if prev_rel is not None and prev_rel >= rel:
                raise ValueError(f"Entries are not strictly sorted/unique in {p}: {rel}")
            if (
                not all(isinstance(v, int) and not isinstance(v, bool) for v in (offset, stored_len, raw_len, codec, entry_crc))
                or offset != expected_offset
                or stored_len < 0
                or raw_len < 0
                or raw_len > MAX_ENTRY_RAW_BYTES
                or not (0 <= entry_crc <= 0xFFFFFFFF)
            ):
                raise ValueError(f"Invalid entry bounds in {p}: {rel}")
            if codec == CODEC_STORE:
                if stored_len != raw_len:
                    raise ValueError(f"STORE entry size mismatch in {p}: {rel}")
            elif codec == CODEC_DEFLATE_RAW:
                if stored_len == 0 or stored_len >= raw_len:
                    raise ValueError(f"DEFLATE-RAW entry size mismatch in {p}: {rel}")
            else:
                raise ValueError(f"Unsupported codec {codec} in {p}: {rel}")

            fh.seek(payload_start + offset)
            stored_data = fh.read(stored_len)
            if len(stored_data) != stored_len:
                raise ValueError(f"Unexpected EOF reading {rel} in {p}")
            raw_data = stored_data if codec == CODEC_STORE else _inflate_raw(stored_data, raw_len)
            if len(raw_data) != raw_len:
                raise ValueError(f"Raw size mismatch for {rel} in {p}")
            if (zlib.crc32(raw_data) & 0xFFFFFFFF) != entry_crc:
                raise ValueError(f"Entry CRC32 mismatch for {rel} in {p}")
            digest_hash.update(f"{rel}\0{_sha256_hex(raw_data)}\n".encode("utf-8"))
            if rel == meta.get("cover") and raw_len <= MAX_COVER_RAW_BYTES:
                has_declared_cover = True
            if rel.startswith("covers/"):
                has_cover = True
            elif rel.startswith("encounter-sets/"):
                has_encounter_set = True
            expected_offset += stored_len
            prev_rel = rel

        if not has_declared_cover:
            raise ValueError(f"Asset manifest cover is missing from the archive or exceeds 8 MiB in {p}")
        if expected_offset != payload_bytes:
            raise ValueError(f"Payload length mismatch in {p}")
        if meta["kind"] == "story":
            if not has_encounter_set:
                raise ValueError(f"Story pack missing encounter-sets/* in {p}")
            if meta.get("storyKind") != "variant" and not has_cover:
                raise ValueError(f"Story pack missing covers/* in {p}")

        actual_digest = f"sha256:{digest_hash.hexdigest()}"
        if actual_digest != expected_digest:
            raise ValueError(f"Digest mismatch in {p}: expected {expected_digest}, got {actual_digest}")

        return {
            **meta,
            "digest": actual_digest,
            "files": len(entries),
            "sizeBytes": file_size,
            "format": "pack",
        }


def _decode_data_url(value: str) -> Optional[Tuple[str, bytes]]:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    if text.startswith("data:"):
        match = re.match(r"^data:([^;,]+)?(;base64)?,(.*)$", text, re.DOTALL)
        if not match:
            return None
        mime = (match.group(1) or "").lower()
        is_b64 = bool(match.group(2))
        payload = match.group(3)
        raw = base64.b64decode(payload) if is_b64 else unquote(payload).encode("utf-8")
        ext_map = {
            "image/png": ".png",
            "image/jpeg": ".jpg",
            "image/jpg": ".jpg",
            "image/webp": ".webp",
            "image/avif": ".avif",
            "image/svg+xml": ".svg",
        }
        return ext_map.get(mime, ".png"), raw
    try:
        raw = base64.b64decode(text, validate=True)
        return _sniff_image_ext(raw), raw
    except Exception:
        return None


def _sniff_image_ext(raw: bytes) -> str:
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if raw.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return ".webp"
    if len(raw) >= 12 and raw[4:8] == b"ftyp" and raw[8:12] in (b"avif", b"avis"):
        return ".avif"
    head = raw[:128].lstrip()
    if head.startswith(b"<svg") or head.startswith(b"<?xml"):
        return ".svg"
    return ".png"


def _to_png_bytes(raw: bytes, ext: str = ".png") -> bytes:
    if ext == ".png" and raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return raw
    if ext == ".svg" or raw[:128].lstrip().startswith((b"<svg", b"<?xml")):
        with tempfile.NamedTemporaryFile(suffix=".svg", delete=False) as tf:
            tf.write(raw)
            tmp_path = Path(tf.name)
        try:
            data_url = png_url(read_svg(tmp_path))
            decoded = _decode_data_url(data_url)
            if decoded:
                return decoded[1]
        finally:
            tmp_path.unlink(missing_ok=True)
    with Image.open(io.BytesIO(raw)) as img:
        buf = io.BytesIO()
        (img if img.mode in ("RGBA", "RGB", "LA", "L") else img.convert("RGBA")).save(buf, format="PNG")
        return buf.getvalue()


def _to_jpeg_bytes(img: Image.Image, quality: int = 92) -> bytes:
    rgb = img if img.mode == "RGB" else img.convert("RGB")
    buf = io.BytesIO()
    rgb.save(buf, format="JPEG", quality=quality)
    return buf.getvalue()


def _read_local_url_or_path(workspace, ref: str) -> Optional[Tuple[str, bytes]]:
    if not isinstance(ref, str) or not ref.strip():
        return None
    text = ref.strip()
    if text.startswith("data:"):
        return _decode_data_url(text)
    if text.startswith("file://"):
        parsed = urlparse(text)
        local_path = Path(unquote(parsed.path))
        if local_path.is_file() and not local_path.is_symlink():
            raw = local_path.read_bytes()
            return local_path.suffix.lower() or _sniff_image_ext(raw), raw
        return None
    steam_prefix = "/api/image-host/steam/"
    if text.startswith(steam_prefix):
        rel = unquote(text[len(steam_prefix):]).lstrip("/")
        if rel:
            text = rel
        else:
            return None
    elif text.startswith(("http://", "https://")):
        parsed = urlparse(text)
        host = (parsed.hostname or "").lower()
        if host in ("localhost", "127.0.0.1", "0.0.0.0") and parsed.path.startswith(steam_prefix):
            rel = unquote(parsed.path[len(steam_prefix):]).lstrip("/")
            if rel:
                text = rel
            else:
                return None
        else:
            return None
    try:
        if workspace._is_path_in_workspace(text):
            abs_path = Path(workspace._get_absolute_path(text))
            if abs_path.is_file() and not abs_path.is_symlink():
                raw = abs_path.read_bytes()
                return abs_path.suffix.lower() or _sniff_image_ext(raw), raw
    except Exception:
        return None
    return None


def _extract_short_code(code: str, slug: str) -> str:
    if not isinstance(code, str):
        return ""
    prefix = f":{slug}:"
    if code.startswith(prefix):
        return code[len(prefix):]
    if code.startswith(":"):
        second = code.find(":", 1)
        if second != -1 and second + 1 < len(code):
            return code[second + 1:]
    return code


def _find_explicit_portrait(workspace, slug: str, short_code: str) -> Optional[bytes]:
    candidates = [
        f"portraits/{slug}/{short_code}.jpg",
        f"portraits/{slug}/{short_code}.jpeg",
        f"portraits/{slug}/{short_code}.png",
        f"portraits/{slug}/{short_code}.webp",
        f"portraits/{short_code}.jpg",
        f"portraits/{short_code}.jpeg",
        f"portraits/{short_code}.png",
        f"portraits/{short_code}.webp",
    ]
    for rel in candidates:
        if not workspace._is_path_in_workspace(rel):
            continue
        p = Path(workspace._get_absolute_path(rel))
        if p.is_file() and not p.is_symlink():
            raw = p.read_bytes()
            if p.suffix.lower() in (".jpg", ".jpeg"):
                return raw
            with Image.open(io.BytesIO(raw)) as img:
                return _to_jpeg_bytes(img)
    return None


def _extract_cover(content_package: Dict[str, Any], workspace) -> Optional[Tuple[str, bytes]]:
    meta = content_package.get("meta") or {}
    banner_b64 = content_package.get("banner_base64") or ""
    if banner_b64:
        decoded = _decode_data_url(banner_b64)
        if decoded:
            ext, raw = decoded
            if ext not in IMAGE_EXTENSIONS or ext == ".svg":
                return ".png", _to_png_bytes(raw, ext)
            return (".jpg" if ext == ".jpeg" else ext), raw
    banner_url = meta.get("banner_url") or ""
    loaded = _read_local_url_or_path(workspace, banner_url)
    if loaded:
        ext, raw = loaded
        if ext not in IMAGE_EXTENSIONS or ext == ".svg":
            return ".png", _to_png_bytes(raw, ext)
        return (".jpg" if ext == ".jpeg" else ext), raw
    return None


PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
PORTRAIT_SIZE = (468, 741)  # 12:19 mini-card aspect ratio matching ArkhamDesktop Investigator.vue


def _preserve_or_convert_png(raw: bytes, ext: str) -> bytes:
    if ext == ".png" and raw.startswith(PNG_SIGNATURE):
        return raw
    return _to_png_bytes(raw, ext)


def _clean_card_title(name: Any) -> str:
    return re.sub(r"^<[^>]*>", "", str(name or "")).strip()


def _extract_pack_icon(
    content_package: Dict[str, Any],
    workspace,
    card_sources: Optional[List[Tuple[Dict[str, Any], Dict[str, Any]]]] = None,
) -> Optional[bytes]:
    meta = content_package.get("meta") or {}
    layout = meta.get("layout") or {}
    for ref in (meta.get("icon_url") or "", layout.get("footer_icon_path") or ""):
        if not ref:
            continue
        loaded = _read_local_url_or_path(workspace, ref)
        if loaded:
            return _preserve_or_convert_png(loaded[1], loaded[0])
    if card_sources:
        counts: Counter[str] = Counter()
        for card_data, _ in card_sources:
            ref = str(card_data.get("footer_icon_path") or "").strip()
            if ref:
                counts[ref] += 1
        icons = IconStore(workspace)
        for ref, _ in counts.most_common():
            loaded = _read_local_url_or_path(workspace, ref)
            if loaded:
                return _preserve_or_convert_png(loaded[1], loaded[0])
            try:
                icon_path = icons.resolve("footer", {"footer_icon_path": ref})
            except Exception:
                icon_path = None
            if icon_path and icon_path.is_file() and not icon_path.is_symlink():
                raw = icon_path.read_bytes()
                return _preserve_or_convert_png(raw, icon_path.suffix.lower())
    return None


def _extract_clean_investigator_portrait(
    workspace,
    card_data: Dict[str, Any],
    size: Tuple[int, int] = PORTRAIT_SIZE,
) -> Optional[Image.Image]:
    """Render only the author-positioned investigator illustration (no frame/text) at 12:19."""
    creator = getattr(workspace, "creator", None)
    if creator is None:
        return None
    try:
        from Card import Card
        from card_cdapter import CardAdapter

        adapted = CardAdapter(deepcopy(card_data), creator.font_manager).convert()
        adapted = creator._preprocessing_json(adapted)
        picture_ref = None
        if hasattr(workspace, "get_card_base64"):
            if card_data.get("use_external_image", 0) == 1:
                picture_ref = workspace.get_card_base64(card_data, "external_image")
            else:
                picture_ref = workspace.get_card_base64(card_data)
        if picture_ref is None:
            picture_ref = adapted.get("picture_path")
        dp = creator._open_picture(adapted, picture_ref)
        if dp is None:
            return None

        saved_mode = creator.image_mode
        if isinstance(adapted.get("image_mode"), int):
            creator.image_mode = adapted["image_mode"]
        try:
            char_canvas = Card(
                1049,
                739,
                creator.font_manager,
                creator.image_manager,
                "调查员卡",
            )
            creator._paste_background_image(char_canvas, picture_ref, adapted, dp)
        finally:
            creator.image_mode = saved_mode

        region_alpha = char_canvas.image.getchannel("A").crop((0, 0, 579, 739))
        is_full_opaque = region_alpha.getextrema()[0] >= 250
        bbox = region_alpha.getbbox()

        bg_canvas = Card(
            1049,
            739,
            creator.font_manager,
            creator.image_manager,
            "调查员卡",
        )
        try:
            backdrop = creator.image_manager.get_image(f"调查员卡-{adapted.get('class', '中立')}-底图")
            if backdrop is not None:
                # Extract only the seamless faction texture inside (10, 126, 548, 730),
                # excluding the baked-in title plaque (y=10..120) and right parchment (x>=554).
                pure_tex = backdrop.convert("RGBA").crop((10, 126, 548, 730)).resize((580, 739), Image.Resampling.LANCZOS)
                bg_canvas.image = Image.new("RGBA", (1049, 739), (24, 22, 20, 255))
                bg_canvas.image.paste(pure_tex, (0, 0))
            else:
                bg_canvas.image = Image.new("RGBA", (1049, 739), (24, 22, 20, 255))
        except Exception:
            bg_canvas.image = Image.new("RGBA", (1049, 739), (24, 22, 20, 255))
        bg_canvas.image.alpha_composite(char_canvas.image)

        ox0, oy0, ox1, _ = bbox or (0, 75, 579, 739)
        y0 = 75 if is_full_opaque else max(0, min(oy0 - 16, 108))
        h = max(1, 739 - y0)
        target_w = max(1, round(h * size[0] / size[1]))
        x0 = round((ox0 + ox1 - target_w) / 2)
        if ox1 - ox0 >= target_w:
            x0 = max(ox0, min(x0, ox1 - target_w))
        x0 = max(0, min(x0, 579 - target_w))

        cropped = bg_canvas.image.convert("RGB").crop((x0, y0, x0 + target_w, 739))
        return cropped.resize(size, Image.Resampling.LANCZOS)
    except Exception:
        return None


def _crop_portrait_fallback(face_img: Image.Image, size: Tuple[int, int] = PORTRAIT_SIZE) -> Image.Image:
    rgb = face_img.convert("RGB")
    w, h = rgb.size
    if w > h:
        crop_w = max(1, min(w, round(h * size[0] / size[1])))
        x0 = min(max(0, round(w * 56 / 1049)), max(0, w - crop_w))
        rgb = rgb.crop((x0, 0, x0 + crop_w, h))
    else:
        target_ratio = size[0] / size[1]
        if w / max(h, 1) > target_ratio:
            crop_w = max(1, round(h * target_ratio))
            x0 = (w - crop_w) // 2
            rgb = rgb.crop((x0, 0, x0 + crop_w, h))
        else:
            crop_h = max(1, round(w / target_ratio))
            y0 = (h - crop_h) // 2
            rgb = rgb.crop((0, y0, w, y0 + crop_h))
    return rgb.resize(size, Image.Resampling.LANCZOS)


def _normalize_cards_for_arkham_core(
    converted_cards: List[Dict[str, Any]],
    source_by_code: Dict[str, Dict[str, Any]],
    base_by_name: Dict[str, str],
) -> List[Dict[str, Any]]:
    """Strip external URLs and align parallel/restriction fields for ArkhamCore."""
    normalized: List[Dict[str, Any]] = []
    for row in converted_cards:
        item = dict(row)
        for url_key in ("image_url", "thumbnail_url", "back_image_url", "back_thumbnail_url"):
            item.pop(url_key, None)

        src = source_by_code.get(item.get("code", "")) or {}
        is_parallel = bool(item.pop("parallel", False)) or (src.get("subtype") == "平行")
        if item.get("type_code") == "investigator" and item.get("alternate_of") and is_parallel:
            item["alt_art_investigator"] = False
            kw = list(item.get("keywords") or [])
            if "平行" not in kw:
                kw.append("平行")
            item["keywords"] = kw

        if not item.get("restrictions") and item.get("type_code") != "investigator":
            raw_body = str(src.get("body") or "")
            m = re.search(r"(?:^|\n)([^。\n]+?)牌库专用[。.]", raw_body)
            if m:
                inv_name = _clean_card_title(m.group(1))
                inv_code = base_by_name.get(inv_name)
                if inv_code:
                    item["restrictions"] = f"investigator:{inv_code}"

        normalized.append(item)
    return normalized


def _prepare_encounter_sets(
    content_package: Dict[str, Any],
    card_sources: List[Tuple[Dict[str, Any], Dict[str, Any]]],
    workspace,
) -> Tuple[List[Dict[str, Any]], Dict[str, bytes], Dict[str, str]]:
    """Build normalized encounter_sets metadata, PNG icon map, and group-name -> code map."""
    icons = IconStore(workspace)
    existing_by_name: Dict[str, Dict[str, Any]] = {}
    for item in content_package.get("encounter_sets") or []:
        if isinstance(item, dict) and item.get("name"):
            existing_by_name[item["name"]] = dict(item)

    used_names: List[str] = []
    seen_names = set()
    for card_data, _ in card_sources:
        group = str(card_data.get("encounter_group") or "").strip()
        if group and group not in seen_names:
            seen_names.add(group)
            used_names.append(group)

    used_codes = set()
    normalized_sets: List[Dict[str, Any]] = []
    icon_files: Dict[str, bytes] = {}
    name_to_code: Dict[str, str] = {}

    for idx, group_name in enumerate(used_names, 1):
        entry = existing_by_name.get(group_name, {"name": group_name})
        icon_path = None
        try:
            icon_path = icons.resolve("encounter", {"encounter_group": group_name})
        except Exception:
            icon_path = None

        raw_code = str(entry.get("code") or "").strip()
        stem_hint = icon_path.stem if icon_path else f"set-{idx:03d}"
        # Prefer human-readable icon stem when existing code looks like a raw UUID.
        if re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", raw_code, re.I):
            base_slug = normalize_encounter_slug(stem_hint, f"set-{idx:03d}")
        else:
            base_slug = normalize_encounter_slug(raw_code or group_name, stem_hint)
        code = base_slug or f"set-{idx:03d}"
        suffix = 2
        while code in used_codes:
            code = f"{base_slug or 'set'}-{suffix}"
            suffix += 1
        used_codes.add(code)

        png_bytes: Optional[bytes] = None
        if icon_path and icon_path.is_file() and not icon_path.is_symlink():
            if icon_path.suffix.lower() == ".svg":
                decoded = _decode_data_url(png_url(read_svg(icon_path)))
                if decoded:
                    png_bytes = decoded[1]
            else:
                png_bytes = _to_png_bytes(icon_path.read_bytes(), icon_path.suffix.lower())
        if png_bytes is None and entry.get("base64"):
            decoded = _decode_data_url(entry["base64"])
            if decoded:
                png_bytes = _to_png_bytes(decoded[1], decoded[0])
        if png_bytes is None and entry.get("relative_path"):
            loaded = _read_local_url_or_path(workspace, entry["relative_path"])
            if loaded:
                png_bytes = _to_png_bytes(loaded[1], loaded[0])
        if png_bytes is None and entry.get("icon_url"):
            loaded = _read_local_url_or_path(workspace, entry["icon_url"])
            if loaded:
                png_bytes = _to_png_bytes(loaded[1], loaded[0])

        if png_bytes is not None:
            icon_files[f"encounter-sets/{code}.png"] = png_bytes
        name_to_code[group_name] = code
        normalized_sets.append({**entry, "code": code, "name": group_name})

    return normalized_sets, icon_files, name_to_code


def _sync_archive(src_pack: Path, sync_root: Path, mod_group: str) -> Path:
    group_clean = (mod_group or "").strip().strip("/\\")
    if group_clean:
        segments = [seg for seg in re.split(r"[/\\]+", group_clean) if seg]
        if len(segments) > 3 or any(seg in (".", "..") or seg.startswith(".") for seg in segments):
            raise ValueError(f"Invalid mod_group directory: {mod_group!r}")
        dest_dir = sync_root.joinpath(*segments)
    else:
        dest_dir = sync_root
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_file = dest_dir / src_pack.name
    raw = src_pack.read_bytes()
    with tempfile.TemporaryDirectory(dir=dest_dir) as tmp:
        staged = Path(tmp) / src_pack.name
        staged.write_bytes(raw)
        os.replace(staged, dest_file)
    return dest_file


def export_mod_content_pack(
    manager,
    *,
    kind: str = "auto",
    story_kind: str = "campaign",
    version: Optional[str] = None,
    output_dir: Optional[str] = None,
    sync_mod_assets_dir: Optional[str] = None,
    mod_group: str = "",
    quality: int = 90,
) -> Dict[str, Any]:
    """Export the content package as verified ARKPACK1 (.pack) archive(s) plus Core manifest/cards.json."""
    with export_lock:
        manager.logs = []
        try:
            workspace = manager.workspace_manager
            meta = manager.content_package.get("meta") or {}
            slug = path_component(manager._get_pack_code(True))
            if not VALID_PACK_ID.match(slug):
                raise ValueError(f"内容包 slug 不合法（仅允许字母、数字、_- 及点号）：{slug}")

            req_kind = (kind or meta.get("mod_pack_kind") or "auto").strip().lower()
            if req_kind not in ("auto", "story", "investigator"):
                raise ValueError(f"不支持的资源包类型：{req_kind}（可选 auto / story / investigator）")
            req_story_kind = (story_kind or meta.get("mod_story_kind") or "campaign").strip().lower()
            if req_story_kind not in VALID_STORY_SUBKINDS:
                raise ValueError(f"不支持的故事子类型：{req_story_kind}")
            pack_version = str(version or meta.get("mod_version") or "0.1.0").strip()
            if not pack_version or len(pack_version) > 64:
                raise ValueError(f"版本号不合法：{pack_version!r}")

            cards_meta = manager.content_package.get("cards") or []
            if not cards_meta:
                raise ValueError("内容包中没有卡牌，无法导出 MOD 包")

            manager._add_log(f"开始导出 MOD 内容包：slug={slug}, kind={req_kind}, version={pack_version}")

            # 1. Resolve card data and build codes
            from copy import deepcopy
            working_cards_meta = deepcopy(cards_meta)
            script_id_to_build_code = manager._prepare_build_codes(working_cards_meta, slug)

            card_sources: List[Tuple[Dict[str, Any], Dict[str, Any]]] = []
            code_by_filename: Dict[str, str] = {}
            for card_meta in working_cards_meta:
                filename = card_meta.get("filename", "")
                if not filename:
                    continue
                card_data = manager._read_card_json(filename)
                if not card_data:
                    raise ValueError(f"无法读取卡牌：{filename}")
                layout_bc = (card_meta.get("layout") or {}).get("build_code")
                if layout_bc:
                    card_data["build_code"] = layout_bc
                if not card_data.get("build_code"):
                    n = manager._extract_card_number_int(card_data) or (len(card_sources) + 1)
                    card_data["build_code"] = manager._format_build_code(slug, n)
                    if card_data.get("type") == "调查员小卡":
                        card_data["build_code"] += "m"
                card_sources.append((card_data, card_meta))
                code_by_filename[filename] = str(card_data["build_code"])

            # 2. Prepare encounter sets & icons
            normalized_sets, encounter_icon_files, _ = _prepare_encounter_sets(
                manager.content_package, card_sources, workspace
            )

            # 2.5. Pre-scan card relationships (parallel, optional signatures, signatures, customizations)
            parallel_investigator_map: Dict[str, str] = {}
            base_by_name: Dict[str, str] = {}
            parallel_entries: List[Tuple[str, str]] = []
            optional_signature_codes = set()
            signature_to_investigator: Dict[str, str] = {}
            signature_alt_map: Dict[str, List[str]] = {}
            customization_text_map: Dict[str, str] = {}
            customization_target_by_short: Dict[str, str] = {}
            non_custom_by_clean_name: Dict[str, Dict[str, Any]] = {}
            source_by_filename: Dict[str, Dict[str, Any]] = {
                cm.get("filename", ""): cd for cd, cm in card_sources if cm.get("filename")
            }

            for card_data, _ in card_sources:
                ctype = card_data.get("type")
                bc = str(card_data.get("build_code") or "").strip()
                clean_name = _clean_card_title(card_data.get("name", ""))
                if ctype != "定制卡" and clean_name and clean_name not in non_custom_by_clean_name:
                    non_custom_by_clean_name[clean_name] = card_data
                if ctype in ("调查员", "调查员卡") and bc:
                    if card_data.get("subtype") == "平行":
                        parallel_entries.append((bc, clean_name))
                    else:
                        base_by_name.setdefault(clean_name, bc)
                variant = str(card_data.get("signature_variant") or "").strip()
                if variant in ("进阶", "替换") and bc:
                    optional_signature_codes.add(bc)

            for pcode, pname in parallel_entries:
                base = base_by_name.get(pname)
                if base and base != pcode:
                    parallel_investigator_map[pcode] = base

            for card_data, _ in card_sources:
                if card_data.get("type") in ("调查员", "调查员卡"):
                    try:
                        investigator_id = manager._extract_gmnotes_id(card_data)
                        gm_notes = manager._parse_gmnotes(card_data)
                        signatures = gm_notes.get("signatures", [])
                        if signatures:
                            inv_bc = script_id_to_build_code.get(investigator_id) or str(card_data.get("build_code") or investigator_id)
                            for sig_id in signatures[0].keys():
                                sig_bc = script_id_to_build_code.get(sig_id) or sig_id
                                manager._assign_signature_owner(
                                    signature_to_investigator, sig_bc, inv_bc, parallel_investigator_map
                                )
                    except Exception:
                        pass

            for card_data, _ in card_sources:
                base_path = str(card_data.get("signature_base") or "").strip()
                code = str(card_data.get("build_code") or "").strip()
                if not base_path or not code:
                    continue
                base_code = code_by_filename.get(base_path) or base_path
                signature_alt_map.setdefault(base_code, []).append(code)
                inv = signature_to_investigator.get(base_code)
                if inv and code not in signature_to_investigator:
                    signature_to_investigator[code] = inv

            for card_data, _ in card_sources:
                if card_data.get("type") != "定制卡":
                    continue
                tcfg = card_data.get("tts_config") or {}
                bind_path = ((tcfg.get("custom") or {}).get("bind") or {}).get("path")
                base_json: Optional[Dict[str, Any]] = None
                if isinstance(bind_path, str) and bind_path:
                    base_json = source_by_filename.get(bind_path)
                    if base_json is None and workspace._is_path_in_workspace(bind_path):
                        base_json = manager._read_card_json(bind_path)
                if not base_json:
                    stripped = re.sub(r"(?:-升级卡|升级卡)$", "", _clean_card_title(card_data.get("name", ""))).strip()
                    if stripped:
                        base_json = non_custom_by_clean_name.get(stripped)
                if not base_json:
                    manager._add_log(f"跳过定制卡绑定：找不到基础卡 {bind_path or card_data.get('name', '')}")
                    continue
                base_id = manager.tts_generator.extract_script_id_from_card_json(base_json)
                map_key = script_id_to_build_code.get(base_id) or str(base_json.get("build_code") or base_id)
                if not map_key:
                    continue
                this_short = path_component(_extract_short_code(str(card_data.get("build_code") or ""), slug))
                base_short = path_component(_extract_short_code(map_key, slug))
                if this_short and base_short:
                    customization_target_by_short[this_short] = base_short
                if map_key in customization_text_map:
                    manager._add_log(f"警告：存在多个定制卡同时绑定 {map_key}，仅采用首个")
                    continue
                customization_text_map[map_key] = card_data.get("body", "") or ""
                manager._add_log(f"映射 customization_text：{map_key} ← {card_data.get('name', '')}")

            # 3. Convert entity cards via Card2ArkhamDBConverter (skip attachment-only card types)
            attachment_only_types = {"定制卡", "调查员小卡", "遭遇小卡", "调查员背面", "调查员卡背"}
            converted_cards: List[Dict[str, Any]] = []
            source_by_code: Dict[str, Dict[str, Any]] = {}
            for card_data, card_meta in card_sources:
                card_type = card_data.get("type", "")
                if card_type in attachment_only_types:
                    manager._add_log(f"↷ 附件卡型 {card_type} [{card_data.get('name', '')}] 仅打包图像，不写入 cards.json")
                    continue
                converter = Card2ArkhamDBConverter(
                    card_data=card_data,
                    card_meta=card_meta,
                    pack_code=slug,
                    encounter_sets=normalized_sets,
                    workspace_manager=workspace,
                    signature_to_investigator=signature_to_investigator,
                    customization_text_map=customization_text_map,
                    use_build_code=True,
                    script_id_to_build_code=script_id_to_build_code,
                    image_base="",
                    parallel_investigator_map=parallel_investigator_map,
                    optional_signature_codes=optional_signature_codes,
                    signature_alt_map=signature_alt_map,
                    code_by_filename=code_by_filename,
                )
                rows = converter.convert()
                for row in rows:
                    converted_cards.append(row)
                    source_by_code[row["code"]] = card_data

            # 4. Determine pack split mode
            encounter_rows = [r for r in converted_cards if r.get("encounter_code") and not r.get("duplicate_of")]
            player_rows = [r for r in converted_cards if not r.get("encounter_code") and not r.get("duplicate_of")]
            if req_kind == "auto":
                if encounter_rows and player_rows:
                    plan_kinds = ["story", "investigator"]
                elif encounter_rows:
                    plan_kinds = ["story"]
                else:
                    plan_kinds = ["investigator"]
            else:
                plan_kinds = [req_kind]

            # 5. Render/reuse AVIF images via existing incremental pipeline (isolated from ContentPackage/)
            out_root = Path(output_dir).resolve() if output_dir else Path(workspace._get_absolute_path("mod_packs")) / slug
            out_root.mkdir(parents=True, exist_ok=True)
            img_cache_dir = Path(workspace._get_absolute_path("avif_cards")) / slug
            # Avoid mutating user's arkhamhorror_homebrew_root during MOD pack export
            saved_root = meta.get("arkhamhorror_homebrew_root")
            try:
                if saved_root:
                    meta["arkhamhorror_homebrew_root"] = ""
                img_res = export_images(manager, output_dir="avif_cards", quality=quality)
            finally:
                if saved_root:
                    meta["arkhamhorror_homebrew_root"] = saved_root
            img_dir = Path(img_res.get("output_dir") or img_cache_dir)

            # 6. Collect cover and pack icon
            cover = _extract_cover(manager.content_package, workspace)
            cover_path = f"covers/{slug}{cover[0]}" if cover is not None else None
            pack_icon = _extract_pack_icon(manager.content_package, workspace, card_sources)

            # 6.5. Pre-index investigator mini-cards (调查员小卡) by filename and clean name
            inv_mini_by_filename: Dict[str, Tuple[str, Dict[str, Any]]] = {}
            inv_mini_by_name: Dict[str, Tuple[str, Dict[str, Any]]] = {}
            for cd, cm in card_sources:
                if cd.get("type") != "调查员小卡":
                    continue
                mini_short = path_component(_extract_short_code(str(cd.get("build_code") or ""), slug))
                fn = cm.get("filename", "")
                if fn:
                    inv_mini_by_filename[fn] = (mini_short, cd)
                cname = _clean_card_title(cd.get("name", ""))
                if cname and cname not in inv_mini_by_name:
                    inv_mini_by_name[cname] = (mini_short, cd)
            matched_mini_shorts = set()

            # 7. Partition image files into story / investigator asset maps
            story_files: Dict[str, bytes] = {}
            inv_files: Dict[str, bytes] = {}

            for card_data, _ in card_sources:
                bc = str(card_data.get("build_code") or "")
                short_code = path_component(_extract_short_code(bc, slug))
                card_type = card_data.get("type", "")
                is_encounter = bool(str(card_data.get("encounter_group") or "").strip()) or card_type == "遭遇小卡"
                if len(plan_kinds) == 1:
                    target_kind = plan_kinds[0]
                else:
                    target_kind = "story" if is_encounter else "investigator"
                target_map = story_files if target_kind == "story" else inv_files

                front_avif = img_dir / f"{short_code}.avif"
                if not front_avif.is_file():
                    raise ValueError(f"缺少渲染卡图：{front_avif}")
                if card_type == "定制卡":
                    if target_kind == "investigator":
                        cust_short = customization_target_by_short.get(short_code, short_code)
                        target_map[f"customizations/{cust_short}.avif"] = front_avif.read_bytes()
                    else:
                        manager._add_log(f"↷ story 包不允许 customizations/ 目录，已跳过 {short_code}.avif")
                elif card_type == "遭遇小卡":
                    with Image.open(front_avif) as mini_img:
                        target_map[f"mini-cards/{short_code}.jpg"] = _to_jpeg_bytes(mini_img)
                elif card_type == "调查员小卡":
                    # Handled alongside matching investigator portraits below; fallback written afterward
                    pass
                else:
                    target_map[f"cards/{short_code}.avif"] = front_avif.read_bytes()

                back = card_data.get("back") or {}
                has_custom_back = (
                    str(card_data.get("version")) == "2.0"
                    and back
                    and back.get("type") not in DEFAULT_BACK_TYPES
                )
                back_avif = img_dir / f"{short_code}b.avif"
                if has_custom_back and back_avif.is_file() and card_type != "调查员小卡":
                    target_map[f"cards/{short_code}b.avif"] = back_avif.read_bytes()

                # Portraits for non-hidden, non-reprint investigator cards
                if card_data.get("type") in ("调查员", "调查员卡") and not card_data.get("duplicate_of") and not card_data.get("hidden"):
                    explicit = _find_explicit_portrait(workspace, slug, short_code)
                    bind_mini_path = ((((card_data.get("tts_config") or {}).get("mini") or {}).get("bind") or {}).get("path") or "").strip()
                    matched_mini = (
                        inv_mini_by_filename.get(bind_mini_path)
                        if bind_mini_path
                        else None
                    ) or inv_mini_by_name.get(_clean_card_title(card_data.get("name", "")))

                    front_portrait_img: Optional[Image.Image] = None
                    if explicit is not None:
                        target_map[f"portraits/{short_code}.jpg"] = explicit
                    elif matched_mini is not None:
                        mini_short, _ = matched_mini
                        mini_front = img_dir / f"{mini_short}.avif"
                        if mini_front.is_file():
                            matched_mini_shorts.add(mini_short)
                            with Image.open(mini_front) as mimg:
                                front_portrait_img = _crop_portrait_fallback(mimg)
                                target_map[f"portraits/{short_code}.jpg"] = _to_jpeg_bytes(front_portrait_img)
                    if f"portraits/{short_code}.jpg" not in target_map:
                        front_portrait_img = _extract_clean_investigator_portrait(workspace, card_data)
                        if front_portrait_img is None:
                            with Image.open(front_avif) as face_img:
                                front_portrait_img = _crop_portrait_fallback(face_img)
                        target_map[f"portraits/{short_code}.jpg"] = _to_jpeg_bytes(front_portrait_img)
                        manager._add_log(f"自动裁切调查员头像：portraits/{short_code}.jpg ({PORTRAIT_SIZE[0]}x{PORTRAIT_SIZE[1]})")

                    if has_custom_back and back_avif.is_file():
                        explicit_b = _find_explicit_portrait(workspace, slug, f"{short_code}b")
                        if explicit_b is not None:
                            target_map[f"portraits/{short_code}b.jpg"] = explicit_b
                        elif matched_mini is not None and (img_dir / f"{matched_mini[0]}b.avif").is_file():
                            with Image.open(img_dir / f"{matched_mini[0]}b.avif") as mimg_b:
                                target_map[f"portraits/{short_code}b.jpg"] = _to_jpeg_bytes(_crop_portrait_fallback(mimg_b))
                        else:
                            if front_portrait_img is None:
                                with Image.open(io.BytesIO(target_map[f"portraits/{short_code}.jpg"])) as p_img:
                                    front_portrait_img = p_img.convert("RGB")
                            gray_back = ImageOps.grayscale(front_portrait_img).convert("RGB")
                            target_map[f"portraits/{short_code}b.jpg"] = _to_jpeg_bytes(gray_back)

            # Pack any standalone 调查员小卡 that did not match an investigator in this package
            for card_data, _ in card_sources:
                if card_data.get("type") != "调查员小卡":
                    continue
                short_code = path_component(_extract_short_code(str(card_data.get("build_code") or ""), slug))
                if short_code in matched_mini_shorts:
                    continue
                mini_avif = img_dir / f"{short_code}.avif"
                if mini_avif.is_file():
                    target_map = story_files if len(plan_kinds) == 1 and plan_kinds[0] == "story" else inv_files
                    with Image.open(mini_avif) as mimg:
                        target_map[f"mini-cards/{short_code}.jpg"] = _to_jpeg_bytes(mimg)

            if "story" in plan_kinds:
                if cover_path is not None:
                    story_files[cover_path] = cover[1]
                elif req_story_kind != "variant":
                    raise ValueError("故事包导出要求至少包含一张封面图（请先在内容包中上传封面）")
                if pack_icon is not None:
                    story_files[f"icons/{slug}.png"] = pack_icon
                story_files.update(encounter_icon_files)

                missing_ec = sorted({
                    str(r["encounter_code"])
                    for r in encounter_rows
                    if f"encounter-sets/{normalize_encounter_slug(r['encounter_code'])}.png" not in story_files
                })
                if missing_ec:
                    raise ValueError(f"以下遭遇组缺少图标文件，无法导出故事包：{', '.join(missing_ec)}")

            if "investigator" in plan_kinds:
                if cover_path is not None:
                    inv_files[cover_path] = cover[1]
                if pack_icon is not None:
                    inv_files[f"icons/{slug}.png"] = pack_icon

                missing_portraits = sorted({
                    str(r["code"])
                    for r in converted_cards
                    if r.get("type_code") == "investigator"
                    and not r.get("duplicate_of")
                    and not r.get("hidden")
                    and not r.get("encounter_code")
                    and f"portraits/{_extract_short_code(str(r['code']), slug)}.jpg" not in inv_files
                })
                if missing_portraits:
                    raise ValueError(f"以下调查员缺少头像 portraits/*.jpg：{', '.join(missing_portraits)}")

            # 8. Write and verify ARKPACK1 (.pack) archive(s)
            mount = f"homebrew/{slug}"
            is_split = len(plan_kinds) == 2
            written_packs: List[Dict[str, Any]] = []
            for pkind in plan_kinds:
                pack_id = f"{slug}-{pkind}" if is_split else slug
                file_map = story_files if pkind == "story" else inv_files
                meta_obj: Dict[str, Any] = {
                    "schema": 1,
                    "id": pack_id,
                    "version": pack_version,
                    "kind": pkind,
                    "mount": mount,
                }
                if cover_path is not None:
                    meta_obj["cover"] = cover_path
                if pkind == "story":
                    meta_obj["storyKind"] = req_story_kind
                if is_split:
                    meta_obj["series"] = slug
                out_file = out_root / f"{pack_id}.pack"
                summary = pack_arkpack1(out_file, meta_obj, file_map)
                verify_arkpack1(out_file)
                written_packs.append(summary)
                manager._add_log(f"已生成并校验：{out_file.name}（{pkind}, {summary['files']} 文件, {summary['sizeBytes']} B）")

            # 9. Write Core logic descriptor directory (core/<slug>/{manifest.json,cards.json})
            core_dir = out_root / "core" / slug
            core_dir.mkdir(parents=True, exist_ok=True)
            primary = written_packs[0]
            core_manifest: Dict[str, Any] = {
                "schema": 1,
                "id": slug,
                "version": pack_version,
                "kind": primary["kind"] if not is_split else "story",
                **({"storyKind": req_story_kind} if "story" in plan_kinds else {}),
                "runtime": "native",
                "assetMount": mount,
                "assetDigest": primary["digest"],
                **({"cover": cover_path} if cover_path is not None else {}),
            }
            if is_split:
                core_manifest["assetPacks"] = [
                    {
                        "id": p["id"],
                        "kind": p["kind"],
                        **({"storyKind": p["storyKind"]} if "storyKind" in p else {}),
                        "mount": p["mount"],
                        **({"cover": p["cover"]} if "cover" in p else {}),
                        "digest": p["digest"],
                        "files": p["files"],
                    }
                    for p in written_packs
                ]
            write_json(core_dir / "manifest.json", core_manifest)
            core_cards = _normalize_cards_for_arkham_core(converted_cards, source_by_code, base_by_name)
            write_json(core_dir / "cards.json", core_cards)

            # 10. Optional direct install sync into ArkhamDesktop mod-assets/[group/]
            synced_paths: List[str] = []
            sync_dir_raw = str(sync_mod_assets_dir or "").strip()
            if sync_dir_raw:
                sync_root = Path(sync_dir_raw).expanduser().resolve()
                if not sync_root.exists() or not sync_root.is_dir():
                    raise ValueError(f"同步目标目录不存在或不是目录：{sync_root}")
                for p in written_packs:
                    synced = _sync_archive(Path(p["path"]), sync_root, mod_group)
                    synced_paths.append(str(synced))
                    manager._add_log(f"已同步至本地资源目录：{synced}")

            return {
                "success": True,
                "slug": slug,
                "version": pack_version,
                "output_dir": str(out_root),
                "core_dir": str(core_dir),
                "packs": written_packs,
                "synced_paths": synced_paths,
                "logs": manager.logs.copy(),
            }
        except Exception as exc:
            manager._add_log(f"导出 MOD 包失败：{exc}")
            return {
                "success": False,
                "error": str(exc),
                "logs": manager.logs.copy(),
            }


def _main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Export or verify ARKPACK1 (.pack) MOD asset archives.")
    parser.add_argument("workspace", help="arkham-homebrew workspace root")
    parser.add_argument("package", help="relative path to ContentPackage/*.pack project JSON")
    parser.add_argument("--kind", choices=("auto", "story", "investigator"), default="auto")
    parser.add_argument("--story-kind", choices=("campaign", "standalone", "challenge", "variant"), default="campaign")
    parser.add_argument("--version", default=None)
    parser.add_argument("--out", default=None)
    parser.add_argument("--sync-dir", default=None)
    parser.add_argument("--group", default="")
    args = parser.parse_args(argv)

    from bin.content_package_manager import ContentPackageManager
    from bin.workspace_manager import WorkspaceManager

    ws = WorkspaceManager(args.workspace)
    pkg_data = json.loads(Path(ws._get_absolute_path(args.package)).read_text("utf-8"))
    mgr = ContentPackageManager(pkg_data, ws, args.package)
    res = export_mod_content_pack(
        mgr,
        kind=args.kind,
        story_kind=args.story_kind,
        version=args.version,
        output_dir=args.out,
        sync_mod_assets_dir=args.sync_dir,
        mod_group=args.group,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res.get("success") else 1


if __name__ == "__main__":
    sys.exit(_main())
