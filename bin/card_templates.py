"""工作区卡牌模板。独立于 .card 文件和卡包扫描，保留双面卡及插画数据。"""
import hashlib
import json
import os
import re
import tempfile
import threading
import uuid
from pathlib import Path

_lock = threading.RLock()
_id = re.compile(r'[0-9a-f]{32}')


class TemplateError(ValueError):
    pass


def template_card(card, *, back=False):
    if not isinstance(card, dict) or not isinstance(card.get('type'), str) or not card['type'].strip():
        raise TemplateError('请先选择卡牌类型')
    result = dict(card)
    for field in ('id', 'code', 'filename', 'created_at', 'updated_at', 'content_hash', 'build_code',
                  'image_url', 'thumbnail_url', 'back_image_url', 'back_thumbnail_url'):
        result.pop(field, None)
    if isinstance(result.get('tts_config'), dict):
        result['tts_config'] = {k: v for k, v in result['tts_config'].items() if k != 'script_id'}
    # 老版本把脚本 ID 放在 GMNotes 和编辑配置中。只重置本卡的 ID，保留引用。
    legacy = result.get('tts_script')
    if isinstance(legacy, dict):
        legacy = result['tts_script'] = dict(legacy)
        config = legacy.get('config')
        if isinstance(config, dict) and isinstance(config.get('scriptConfig'), dict):
            script = dict(config['scriptConfig'])
            script.pop('id', None)
            legacy['config'] = dict(config, scriptConfig=script)
        notes = legacy.get('GMNotes')
        if isinstance(notes, str) and notes.strip():
            try:
                fields = json.loads(notes)
            except ValueError:
                fields = None
            if isinstance(fields, dict) and 'id' in fields:
                fields.pop('id')
                legacy['GMNotes'] = json.dumps(fields, ensure_ascii=False)
    if result.get('back') and not (isinstance(result['back'], dict) and set(result['back']) <= {'language', 'art_version'}):
        if back:
            raise TemplateError('模板最多只能有正反两面')
        result['back'] = template_card(result['back'], back=True)
    elif not back and result.get('version') == '2.0':
        if result['type'] in ('玩家卡背', '遭遇卡背', '敌库卡背', '定制卡背', '调查员背面'):
            result['version'] = '1.0'
            result.pop('back', None)
        else:
            raise TemplateError('请先选择背面卡牌类型')
    return result


class TemplateStore:
    def __init__(self, workspace):
        self.folder = Path(workspace) / '.card-templates'
        if self.folder.is_symlink():
            raise TemplateError('模板目录不能是符号链接')

    def _path(self, key):
        if not _id.fullmatch(key):
            raise TemplateError('模板编号无效')
        path = self.folder / (key + '.json')
        if path.is_symlink():
            raise TemplateError('模板不能是符号链接')
        return path

    def read(self, key):
        path = self._path(key)
        try:
            raw = path.read_bytes()
            data = json.loads(raw)
            name = data['name']
            card = template_card(data['card'])
            if not isinstance(name, str) or not name.strip():
                raise ValueError()
        except FileNotFoundError:
            raise TemplateError('模板已不存在，请刷新模板库')
        except (ValueError, KeyError, TypeError, AttributeError):
            raise TemplateError(f'模板 {path.name} 格式错误')
        return dict(id=key, name=name, type=card['type'], version=card.get('art_version', '1.0'),
                    revision=hashlib.sha256(raw).hexdigest(), card=card)

    def catalog(self):
        items, errors = [], []
        for path in self.folder.glob('*.json'):
            if not _id.fullmatch(path.stem):
                continue
            try:
                item = self.read(path.stem)
                item.pop('card')
                items.append(item)
            except TemplateError as exc:
                errors.append(str(exc))
        return dict(items=sorted(items, key=lambda item: item['name'].casefold()), errors=errors)

    def _check_revision(self, key, revision):
        if self.read(key)['revision'] != revision:
            raise TemplateError('模板已被修改，请刷新后重试，或另存为新模板')

    def save(self, data, key=None):
        name = data.get('name')
        if not isinstance(name, str) or not 1 <= len(name.strip()) <= 80:
            raise TemplateError('模板名称长度应为 1 到 80 个字符')
        name = name.strip()
        card = template_card(data.get('card'))
        with _lock:
            if key:
                self._check_revision(key, data.get('revision'))
            if any(item['id'] != key and item['name'].casefold() == name.casefold()
                   for item in self.catalog()['items']):
                raise TemplateError('同名模板已存在，请使用其他名称')
            key = key or uuid.uuid4().hex
            target = self._path(key)
            self.folder.mkdir(exist_ok=True)
            tmp = None
            try:
                with tempfile.NamedTemporaryFile(dir=self.folder, mode='w', encoding='utf-8',
                                                 delete=False) as stream:
                    tmp = Path(stream.name)
                    json.dump(dict(name=name, card=card), stream, ensure_ascii=False, indent=2)
                os.replace(tmp, target)
            finally:
                if tmp and tmp.exists():
                    tmp.unlink()
            result = self.read(key)
            result.pop('card')
            return result

    def delete(self, key, revision):
        with _lock:
            self._check_revision(key, revision)
            self._path(key).unlink()
