"""Global, user-supplied additions to the read-only card glossary."""
import json
import os
import re
import tempfile
import threading
from pathlib import Path


MAX_BYTES = 2 * 1024 * 1024
_write_lock = threading.Lock()
_entry_id = re.compile(r'(trait|class|type|keyword):[a-z0-9][a-z0-9_-]{0,95}')
_language = re.compile(r'[a-zA-Z]{2,8}(?:[-_][a-zA-Z0-9]{1,8}){0,3}')


class GlossaryError(ValueError):
    pass


def _validate(entries):
    if not isinstance(entries, list) or not 1 <= len(entries) <= 10000:
        raise GlossaryError('请提供包含 1 至 10000 个词条的 JSON 数组')
    result = {}
    for i, entry in enumerate(entries, 1):
        if not isinstance(entry, dict) or set(entry) != {'id', 'category', 'texts'}:
            raise GlossaryError(f'第 {i} 个词条需要 id、category 和 texts 三个字段')
        code = entry['id']
        match = _entry_id.fullmatch(code) if isinstance(code, str) else None
        if not match or match[1] != entry['category']:
            raise GlossaryError(f'第 {i} 个词条的 ID 或分类有误')
        if code in result:
            raise GlossaryError(f'重复的词条 ID {code}')
        texts = entry['texts']
        if not isinstance(texts, dict) or not 1 <= len(texts) <= 64:
            raise GlossaryError(f'{code} 需要提供 1 至 64 种语言的译文')
        clean = {}
        for lang, text in texts.items():
            if not _language.fullmatch(lang):
                raise GlossaryError(f'{code} 的语言代码有误')
            if (not isinstance(text, str) or not 1 <= len(text.strip()) <= 120
                    or not text.strip().isprintable()):
                raise GlossaryError(f'{code} 的 {lang} 译文应为 1 至 120 个可显示字符')
            clean[lang] = text.strip()
        result[code] = dict(id=code, category=entry['category'], texts=clean)
    return result


def read_overrides(directory):
    path = Path(directory) / 'glossary_overrides.json'
    if not path.exists():
        return []
    return list(_validate(json.loads(path.read_text(encoding='utf-8'))).values())


def import_entries(directory, entries):
    """Validate the entire import before merging only the supplied languages."""
    incoming = _validate(entries)
    root = Path(directory)
    with _write_lock:
        saved = {entry['id']: entry for entry in read_overrides(root)}
        for key, entry in incoming.items():
            if key in saved:
                saved[key]['texts'].update(entry['texts'])
            else:
                saved[key] = entry
        data = list(saved.values())
        blob = json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        if len(blob) > MAX_BYTES or len(data) > 10000:
            raise GlossaryError('自定义词汇库最多支持 2 MiB 和 10000 个词条')
        root.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=root, delete=False) as tmp:
            temp_path = Path(tmp.name)
        try:
            temp_path.write_bytes(blob)
            os.replace(temp_path, root / 'glossary_overrides.json')
        finally:
            temp_path.unlink(missing_ok=True)
        return data
