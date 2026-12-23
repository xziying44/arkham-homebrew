"""工作区图标。卡牌保留原有引用，缩放和偏移按工作区相对路径共用。"""
import base64
import hashlib
import io
import json
import os
import re
import tempfile
import threading
from functools import lru_cache
from pathlib import Path
from xml.etree import ElementTree

from PIL import Image
from bin.printed_footer import identify

MAX_SVG = 2 * 1024 * 1024
DEFAULT = dict(scale=100, x=0, y=0)
# 竖版底座内的可用区域。渲染和增量导出共用同一份位置参数。
ENCOUNTER_SLOTS = {
    '敌人卡': {'center': (369, 570), 'default_size': (54, 54)},
    '诡计卡': {'center': (369, 531), 'default_size': (54, 54)},
    '地点卡': {'center': (369, 516), 'default_size': (54, 54)},
}

def chapter_two_enemy_slot(card):
    """The straight frame has its own socket and a one-line victory plaque."""
    if (card.get('type') == '敌人卡' and str(card.get('art_version')) == '2.0'
            and card.get('class') != '弱点' and card.get('encounter_group')
            and (card.get('victory') is None or isinstance(card.get('victory'), int))):
        return {'center': (369, 543), 'default_size': (54, 54)}
    return None

# Measured against the corresponding printed faces at 739 × 1049. Values
# are percentages of the existing slot, not of the visible SVG path.
# Each row is upright, act/agenda front, act/agenda back, neutral asset.
_FILM_SCALES = {
    'film_fatale': (90, 78, 77, 84),
    'cosmic_journey': (79, 65, 71, 80),
    'forgotten_island': (90, 78, 79, None),
    'abominable_contessa': (74, 65, 71, None),
}
_STORY_SCALES = {
    'migo_incursion': 142, 'fortune_and_folly': 132,
    'brotherhood_of_the_beast': 126, 'the_nights_usurper': 132,
    'machinations_through_time': 108, 'return_to_dim_carcosa': 148,
}
_REFERENCE_SCALES = {
    'film_fatale': 82, 'the_eternal_slumber': 130, 'the_nights_usurper': 118,
}
_lock = threading.RLock()


def _printed_encounter_layout(code, card):
    kind = card.get('type')
    scale = None
    x = y = 0
    film = _FILM_SCALES.get(code)
    if code == 'the_midwinter_gala':
        if kind == '故事卡':
            return dict(scale=88, x=-4, y=-2)
        if kind == '冒险参考卡':
            return dict(scale=86, x=0, y=1)
        if kind == '支援卡':
            if (card.get('class') in ('守护者', '守卫者', '探求者', '流浪者', '潜修者', '生存者')
                    and str(card.get('art_version', '1.0')) == '1.0'):
                return dict(scale=96, x=2, y=2)
            return dict(scale=84, x=-2, y=3)
        if kind == '诡计卡':
            return dict(scale=86, x=5, y=3)
        if kind == '敌人卡':
            return dict(scale=86, x=-1, y=3)
        if kind == '地点卡':
            return dict(scale=86, x=0, y=3)
        if kind in ('场景卡', '密谋卡'):
            if card.get('is_back'):
                return dict(scale=86, x=1, y=1)
            return dict(scale=84, x=-2, y=-2)
        if kind in ('场景卡背', '密谋卡背'):
            return dict(scale=86, x=1, y=1)
    if kind == '故事卡':
        scale = _STORY_SCALES.get(code)
        # The horizon glyph has a 7% top inset. The skull has a left inset.
        if code == 'return_to_dim_carcosa':
            y = -10
        elif code == 'machinations_through_time':
            x, y = -3, -3
    elif kind == '冒险参考卡':
        scale = _REFERENCE_SCALES.get(code)
    elif kind == '地点卡' and code == 'return_to_dim_carcosa':
        scale, y = 122, -9
    elif kind == '敌人卡' and code == 'fortunes_chosen':
        scale = 86
    elif kind == '支援卡':
        scale = film[3] if film else {
            'carnevale': 106, 'single_group': 88, 'epic_multiplayer': 100,
            'fortune_and_folly': 100,
        }.get(code)
        # Align the 60px icon at (672, 40) with the printed base at (671, 44).
        x, y = -2, 7
    elif film:
        if kind in ENCOUNTER_SLOTS:
            scale = film[0]
        elif kind in ('场景卡', '密谋卡'):
            scale = film[2 if card.get('is_back') else 1]
    return dict(scale=scale, x=x, y=y) if scale else None


def placement(data):
    if not isinstance(data, dict):
        raise ValueError('缺少图标位置')
    result = {}
    for key, low, high in [('scale', 10, 300), ('x', -100, 100), ('y', -100, 100)]:
        value = data.get(key)
        if type(value) is not int or not low <= value <= high:
            raise ValueError('图标缩放或偏移超出范围')
        result[key] = value
    return result


def adjust_box(box, layout):
    """偏移单位为原始图标槽宽高的百分之一，缩放绕槽中心进行。"""
    if not layout:
        return box
    x, y, w, h = box
    width, height = round(w * layout['scale'] / 100), round(h * layout['scale'] / 100)
    return (x + w // 2 - width // 2 + round(w * layout['x'] / 100),
            y + h // 2 - height // 2 + round(h * layout['y'] / 100), width, height)


@lru_cache(maxsize=16)
def svg_png(source):
    if not source or len(source) > MAX_SVG:
        raise ValueError('SVG 为空或超过 2 MB')
    try:
        text = source.decode('utf-8-sig')
        if re.search(r'<!ENTITY|<!DOCTYPE[^>]*\[|<\?xml-stylesheet|\x00', text, re.I):
            raise ValueError('SVG 不支持外部样式或自定义实体')
        root = ElementTree.fromstring(text)
    except (ElementTree.ParseError, UnicodeError, LookupError) as exc:
        raise ValueError('请导入有效的 UTF-8 SVG 文件') from exc
    if root.tag not in ('svg', '{http://www.w3.org/2000/svg}svg'):
        raise ValueError('请选择 SVG 图标文件')
    for i, node in enumerate(root.iter()):
        tag = node.tag.split('}')[-1].lower()
        if i > 10000 or tag in ('image', 'feimage', 'script', 'foreignobject', 'iframe', 'filter'):
            raise ValueError('请使用纯矢量图标，移除脚本、滤镜和嵌入图片')
        for key, value in node.attrib.items():
            key = key.split('}')[-1].lower()
            if key.startswith('on') or (key in ('href', 'src') and not value.startswith('#')):
                raise ValueError('SVG 图标不支持脚本和外部资源')
    try:
        from resvg_py import svg_to_bytes
    except ImportError as exc:
        raise ValueError('请安装 resvg-py 以支持 SVG 图标') from exc
    try:
        png = svg_to_bytes(svg_string=text, width=512, height=512, skip_system_fonts=True)
        with Image.open(io.BytesIO(png)) as source_image:
            im = source_image.convert('RGBA')
        if not im.getbbox():
            raise ValueError()
    except Exception as exc:
        raise ValueError('无法绘制 SVG，请检查画布和可见路径') from exc
    # 原生页脚采用拉伸模式，先补透明边以保留矢量图标的长宽比与画布留白。
    square = Image.new('RGBA', (512, 512))
    square.paste(im, ((512 - im.width) // 2, (512 - im.height) // 2))
    buffer = io.BytesIO()
    square.save(buffer, 'PNG')
    return buffer.getvalue()


def png_url(png):
    return 'data:image/png;base64,' + base64.b64encode(png).decode('ascii')


def read_svg(path):
    with path.open('rb') as f:
        return svg_png(f.read(MAX_SVG + 1))


class IconStore:
    def __init__(self, workspace):
        self.root = Path(workspace.workspace_path).resolve()
        config = getattr(workspace, 'config', None)
        self.config = config if isinstance(config, dict) else {}
        self.index = self.root / '.icon-layouts.json'

    def inside(self, relative):
        path = self.root / relative.replace('\\', '/')
        if self.root not in path.resolve().parents or path.is_symlink():
            raise ValueError('图标路径必须位于当前工作区内')
        return path.resolve()

    def key(self, path):
        return path.relative_to(self.root).as_posix()

    def directory(self, kind):
        if kind == 'footer':
            return self.root
        if kind != 'encounter':
            raise ValueError('图标类别无效')
        name = self.config.get('encounter_groups_dir')
        if not name:
            raise ValueError('请先在工作区设置中指定遭遇组目录')
        return self.root if name == '.' else self.inside(name)

    def choices(self, kind):
        folder = self.directory(kind)
        items = {}
        if folder.is_dir():
            # 同名时保留已使用的 PNG，避免旧卡在导入同名素材后改变。
            for path in sorted(folder.iterdir(), key=lambda p: (p.suffix.lower() != '.png', p.name)):
                if (path.suffix.lower() in ('.png', '.svg') and not path.name.startswith('.')
                        and not path.is_symlink() and path.is_file()):
                    items.setdefault(path.stem if kind == 'encounter' else path.name, path)
        return items

    def layouts(self):
        if self.index.is_symlink():
            raise ValueError('无效的图标设置路径')
        if not self.index.exists():
            return {}
        data = json.loads(self.index.read_text(encoding='utf-8'))
        if not isinstance(data, dict):
            raise ValueError('图标位置配置损坏')
        return data

    def resolve(self, kind, card):
        if card.get('type') == '遭遇小卡':
            return None
        if kind == 'encounter':
            name = card.get('encounter_group')
            if name and self.config.get('encounter_groups_dir'):
                return self.choices(kind).get(name)
        elif not card.get('footer_icon_font') and card.get('type') != '调查员小卡':
            name = card.get('footer_icon_path') or self.config.get('footer_icon_dir')
            if name:
                path = self.inside(name)
                if path.is_file():
                    return path

    def _layout(self, kind, path, card):
        saved = self.layouts().get(self.key(path))
        prefix = 'official-encounter-'
        if (saved is None and kind == 'encounter' and path.suffix.lower() == '.svg'
                and path.stem.startswith(prefix)):
            return _printed_encounter_layout(path.stem.removeprefix(prefix), card)
        return saved

    def load(self, kind, card):
        image, layout, _ = self.load_with_symbol(kind, card)
        return image, layout

    def load_with_symbol(self, kind, card):
        path = self.resolve(kind, card)
        if not path:
            return None, None, None
        layout = self._layout(kind, path, card)
        source, symbol = path, None
        if path.suffix.lower() == '.svg':
            with path.open('rb') as stream:
                raw = stream.read(MAX_SVG + 1)
            source = io.BytesIO(svg_png(raw))
            if kind == 'footer' and (layout is None or layout == DEFAULT):
                symbol = identify(raw)
        with Image.open(source) as im:
            return im.copy(), placement(layout) if layout else None, symbol

    def dependencies(self, card):
        result = []
        for kind in ('encounter', 'footer'):
            path = self.resolve(kind, card)
            if path:
                key = self.key(path)
                result.append((kind, key, hashlib.sha256(path.read_bytes()).hexdigest(), self._layout(kind, path, card)))
                if kind == 'encounter' and card.get('type') in ENCOUNTER_SLOTS:
                    slot = chapter_two_enemy_slot(card) or ENCOUNTER_SLOTS[card['type']]
                    result.append(('encounter_slot', slot))
        return result

    def export_png(self, relative):
        """只在用户导出独立图标时生成副本，供仅支持位图的图床和本地游戏使用。"""
        path = self.inside(relative)
        if path.suffix.lower() != '.svg' or not path.is_file():
            raise ValueError('请选择工作区内的 SVG 图标')
        png = read_svg(path)
        key = hashlib.sha256(png).hexdigest()
        target = self.inside(f'.encounters/{key}.png')
        with _lock:
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists() or target.read_bytes() != png:
                with tempfile.TemporaryDirectory(dir=target.parent) as temp:
                    staged = Path(temp) / target.name
                    staged.write_bytes(png)
                    os.replace(staged, target)
        return self.key(target)

    def edit(self, data, save=False):
        kind = data.get('kind')
        folder = self.directory(kind)
        items = self.choices(kind)
        source = data.get('svg')
        if source is not None:
            name = data.get('filename')
            if (not isinstance(name, str) or not isinstance(source, str) or name.startswith('.')
                    or not re.fullmatch(r'[^/\\:*?"<>|\x00-\x1f]{1,150}\.svg', name, re.I)):
                raise ValueError('SVG 文件名无效')
            path = self.inside(str(folder / name))
            value = path.stem if kind == 'encounter' else name
            raw = source.encode('utf-8')
            png = svg_png(raw)
            if (value in items and items[value] != path) or (path.exists() and path.read_bytes() != raw):
                raise ValueError('已有同名图标，请更换文件名后导入')
        else:
            value = data.get('value')
            path = items.get(value) if isinstance(value, str) else None
            if not path:
                raise ValueError('请选择工作区内的图标')
            if path.suffix.lower() == '.svg':
                png = read_svg(path)
            else:
                with Image.open(path) as im:
                    im.thumbnail((512, 512))
                    buffer = io.BytesIO()
                    im.convert('RGBA').save(buffer, 'PNG')
                    png = buffer.getvalue()
        key = self.key(path)
        with _lock:
            layouts = self.layouts()
            layout = placement(data.get('layout') if save else layouts.get(key, DEFAULT))
            if save:
                if source is not None:
                    folder.mkdir(parents=True, exist_ok=True)
                    if not path.exists():
                        with path.open('xb') as f:
                            f.write(raw)
                    elif path.read_bytes() != raw:
                        raise ValueError('同名图标已更新，请重新导入')
                layouts[key] = layout
                with tempfile.TemporaryDirectory(dir=self.root) as temp:
                    pending = Path(temp) / self.index.name
                    pending.write_text(json.dumps(layouts, indent=2, ensure_ascii=False), encoding='utf-8')
                    os.replace(pending, self.index)
        return dict(value=value, layout=layout, preview=png_url(png), filename=path.name)
