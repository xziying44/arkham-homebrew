import random
import re
import traceback
from typing import Union, Optional

from PIL import Image, ImageDraw, ImageFont, ImageChops

from bin.core_print import body_floor, trait_y, mixed_title
from bin.card_icons import ENCOUNTER_SLOTS, adjust_box
from bin.printed_footer import geometry as footer_geometry
from ResourceManager import FontManager, ImageManager
from rich_text_render.RichTextRenderer import RichTextRenderer, DrawOptions, TextAlignment
from rich_text_render.VirtualTextBox import TextObject, ImageObject, RenderItem


def generate_random_braille(size, seed=None, dot_color=(0, 0, 0, 255)):
    """
    生成随机盲文图片 - 真正贴边版本

    参数:
    size: 图片大小 (生成正方形图片)
    seed: 随机种子，相同种子生成相同图片
    dot_color: 点的颜色，RGBA格式元组，默认黑色 (0, 0, 0, 255)

    返回:
    PIL Image对象，透明背景
    """
    if seed is not None:
        random.seed(seed)

    # 将图片均匀分成7行，计算每一行的高度
    row_height = size // 7

    # 创建一个透明背景的图片
    img = Image.new('RGBA', (row_height * 5, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # 计算点的大小
    dot_size = int(row_height * 0.6)
    small_dot_size = int(dot_size * 0.5)  # 中间分隔行点的大小

    # 绘制上三行的盲文点
    for row in range(3):
        for col in range(5):
            # 随机决定是否绘制点（50%的概率）
            if random.random() > 0.6:
                x = col * row_height
                y = row * row_height
                # 绘制一个实心圆点
                draw.ellipse((x, y, x + dot_size, y + dot_size), fill=dot_color)

    # 绘制中间一行分割点，大小要小一半，位置要居中
    mid_row = 3

    for col in range(5):
        # 计算x轴中心对齐的位置
        normal_dot_center_x = col * row_height + dot_size // 2  # 正常点的中心x坐标
        small_dot_x = normal_dot_center_x - small_dot_size // 2  # 小点的起始x坐标

        # y轴也要居中
        small_dot_y = mid_row * row_height + (row_height - small_dot_size) // 2

        draw.ellipse((small_dot_x, small_dot_y,
                      small_dot_x + small_dot_size, small_dot_y + small_dot_size),
                     fill=dot_color)

    # 绘制下三行的盲文点
    for row in range(4, 7):  # 第4、5、6行（索引4、5、6）
        for col in range(5):
            # 随机决定是否绘制点
            if random.random() > 0.6:
                x = col * row_height
                y = row * row_height
                draw.ellipse((x, y, x + dot_size, y + dot_size), fill=dot_color)

    return img


class Card:
    core_print = False

    def __init__(
            self,
            width,
            height,
            font_manager=None,
            image_manager=None,
            card_type='default',
            card_class='default',
            is_back=False,
            is_mirror=False,
            image: Image.Image = None,
            core_print=False, print_layout=None, art_version=None, title_fonts=None
    ):
        """
        初始化卡牌对象

        :param width: 卡牌宽度（像素）
        :param height: 卡牌高度（像素）
        :param font_manager: 字体管理器实例，如果未提供则新建默认实例
        :param image_manager: 图像管理器实例，如果未提供则新建默认实例
        :param card_type: 卡牌类型 技能卡、支援卡、事件卡
        :param lang:语言 zh 中文 en 英文
        """
        if image:
            self.image = image
            self.width, self.height = image.size
            self.card_type = "纯图片"
            return
        self.width = width
        self.height = height
        self.image = Image.new('RGBA', (width, height), (0, 0, 0, 0))
        self.draw = ImageDraw.Draw(self.image)
        self.font_manager = font_manager if font_manager else FontManager()
        self.image_manager = image_manager if image_manager else ImageManager()
        self.default_font = ImageFont.load_default()
        self.core_print = core_print
        self.title_fonts = title_fonts if isinstance(title_fonts, dict) else {}
        self.reward_card = False
        self.victory_panel = False
        self.submit_index = 0  # 投入图标索引
        self.slots_index = 0  # 槽位索引
        self.enemy_icon_offset_y = 0  # 敌人卡伤害/恐惧图标的纵向偏移
        self.enemy_icon_horizontal = False  # 伤害/恐惧图标是否水平排在徽标两侧
        self.enemy_slot = None
        self.art_version = art_version or '2.0'  # 卡图版本：1.0/2.0
        self.card_type = card_type
        self.card_class = card_class
        self.text_mark = []  # 文字标记
        self.icon_mark = []  # 图标标记
        self.subclass_num = 0  # 子类数量
        self.is_back = is_back  # 是否背面
        self.is_mirror = is_mirror  # 是否背面
        self.rich_renderer = RichTextRenderer(font_manager, image_manager, self.image, lang=font_manager.lang)
        if core_print and font_manager.lang == 'zh':
            self.rich_renderer.print_layout = print_layout
            if not is_back:
                self.rich_renderer.print_min_y = body_floor(
                    card_type, card_class == '弱点', card_class=card_class)
            if is_back:
                self.rich_renderer.line_spacing_multiplier = 1.09
            elif card_type == '调查员卡':
                self.rich_renderer.line_spacing_multiplier = 1.15
                self.rich_renderer.compact_punctuation = True
        self.last_render_list: list[RenderItem] = []

    def copy_circle_to_image(self, reference_image: Image, source_params, target_params):
        """
        从参考图复制圆形区域到底图

        Args:
            reference_image (PIL.Image): 参考图
            source_params (tuple): 源圆形参数 (x, y, 半径)
            target_params (tuple): 目标圆形参数 (x, y, 半径)

        Returns:
            PIL.Image: 处理后的图像
        """
        # 复制参考图并拉伸到和card图片大小一致
        reference_copy = reference_image.copy()
        reference_copy = reference_copy.resize((self.width, self.height), Image.Resampling.LANCZOS)

        # 解析参数
        src_x, src_y, src_radius = source_params
        tgt_x, tgt_y, tgt_radius = target_params

        result_image = self.image

        # 计算源圆形的边界框
        src_left = src_x - src_radius
        src_top = src_y - src_radius
        src_right = src_x + src_radius
        src_bottom = src_y + src_radius

        # 从调整大小后的参考图中裁剪出包含圆形的矩形区域
        cropped_reference = reference_copy.crop((src_left, src_top, src_right, src_bottom))

        # 如果目标半径与源半径不同，需要调整大小
        if tgt_radius != src_radius:
            new_size = tgt_radius * 2  # 直径
            cropped_reference = cropped_reference.resize((new_size, new_size), Image.Resampling.LANCZOS)

        # 创建圆形蒙版
        mask_size = tgt_radius * 2  # 直径
        mask = Image.new('L', (mask_size, mask_size), 0)
        mask_draw = ImageDraw.Draw(mask)
        mask_draw.ellipse([0, 0, mask_size, mask_size], fill=255)

        # 计算目标位置
        tgt_left = tgt_x - tgt_radius
        tgt_top = tgt_y - tgt_radius

        # 将圆形区域粘贴到底图上
        result_image.paste(cropped_reference, (tgt_left, tgt_top), mask)

        return result_image

    def _extend_image_right(self, source_img, extension=800):
        # 确保源图像是RGBA模式（如果原本不是，先转换）
        if source_img.mode != 'RGBA':
            source_img = source_img.convert('RGBA')

        # 截取右边5%的像素
        right_crop = 15
        img = source_img.crop((source_img.width - right_crop, 0, source_img.width, source_img.height))

        # 计算新尺寸（宽度翻倍）
        new_size = (img.width + extension, img.height)
        img = img.resize(new_size, resample=Image.BILINEAR)

        # 拼接source_img和img，使用RGBA模式保留透明度
        result_img = Image.new('RGBA', (source_img.width + extension, source_img.height))
        result_img.paste(source_img, (0, 0))
        result_img.paste(img, (source_img.width - 15, 0))

        return result_img

    def paste_image(self, img, region, resize_mode='stretch', transparent_list=None, extension=0):
        """
        在指定区域粘贴图片

        :param img: 图片
        :param region: 目标区域坐标和尺寸 (x, y, width, height)
        :param resize_mode: 调整模式，可选 'stretch'(拉伸)/'contain'(适应)/'cover'(覆盖)
        :param transparent_list: 透明区域圆，为(x, y, r)
        """
        if transparent_list is None:
            transparent_list = []
        if transparent_list and not isinstance(transparent_list[0], tuple):
            transparent_list = [transparent_list]
        try:
            target_w, target_h = img.width, img.height
            if len(region) == 4:
                target_w, target_h = region[2], region[3]

            if resize_mode == 'stretch':
                img = img.resize((target_w, target_h))
            else:
                ratio = (min if resize_mode == 'contain' else max)(target_w / img.width, target_h / img.height)
                img = img.resize((int(img.width * ratio), int(img.height * ratio)), Image.LANCZOS)
                if resize_mode == 'cover':
                    left = (img.width - target_w) // 2
                    top = (img.height - target_h) // 2
                    img = img.crop((left, top, left + target_w, top + target_h))

            for transparent in transparent_list:
                draw = ImageDraw.Draw(img)
                # 定义圆形参数
                x, y, r = transparent  # 圆心坐标半径

                # 绘制透明圆形（RGBA中A=0表示完全透明）
                draw.ellipse(
                    [(x - r, y - r), (x + r, y + r)],  # 边界框坐标
                    fill=(0, 0, 0, 0)  # 透明黑色
                )

            if extension > 0:
                img = self._extend_image_right(img, extension)
            if img.mode == 'RGBA' and self.image.mode == 'RGBA':
                self.image.alpha_composite(img, dest=(region[0], region[1]))
            elif img.mode == 'RGBA':
                self.image.paste(img, (region[0], region[1]), img)
            else:
                self.image.paste(img, (region[0], region[1]))

        except Exception as e:
            # 打印异常栈
            traceback.print_exc()
            print(f"贴图失败: {str(e)}")

    def paste_image_with_transform(self, img, region, transform_params):
        """
        在指定区域粘贴图片，支持缩放、裁剪、旋转、镜像翻转和相对region中心点的偏移

        :param img: 要粘贴的图片
        :param region: 目标区域坐标和尺寸 (x, y, width, height)
        :param transform_params: 变换参数字典，包含:
            - mode: 模式 ('custom' 等)
            - offset: 偏移量 {'x': float, 'y': float}
            - scale: 缩放比例 (float)
            - crop: 裁剪参数 {'top': int, 'right': int, 'bottom': int, 'left': int}
            - rotation: 旋转角度 (float，度数)
            - flip_horizontal: 水平镜像翻转 (bool)
            - flip_vertical: 垂直镜像翻转 (bool)
        """
        try:
            # 解析区域参数
            if len(region) == 4:
                region_x, region_y, region_width, region_height = region
            else:
                region_x, region_y = region
                region_width, region_height = img.width, img.height

            # 计算region中心点
            region_center_x = region_x + region_width / 2
            region_center_y = region_y + region_height / 2

            # 复制图片以避免修改原图
            processed_img = img.copy()

            # 1. 应用缩放
            scale = transform_params.get('scale', 1.0)
            if scale != 1.0:
                new_width = max(1, int(processed_img.width * scale))
                new_height = max(1, int(processed_img.height * scale))
                processed_img = processed_img.resize((new_width, new_height), Image.LANCZOS)

            # 2. 应用裁剪
            crop_params = transform_params.get('crop', {})
            if any(crop_params.values()):
                left = crop_params.get('left', 0) * scale
                top = crop_params.get('top', 0) * scale
                right = processed_img.width - crop_params.get('right', 0) * scale
                bottom = processed_img.height - crop_params.get('bottom', 0) * scale
                # 原图边缘的 1 像素裁剪在缩小后仍须保留至少 1 像素。
                left = max(0, min(round(left), processed_img.width - 1))
                top = max(0, min(round(top), processed_img.height - 1))
                right = max(left + 1, min(round(right), processed_img.width))
                bottom = max(top + 1, min(round(bottom), processed_img.height))
                processed_img = processed_img.crop((left, top, right, bottom))

            # 3. 应用镜像翻转
            flip_horizontal = transform_params.get('flip_horizontal', False)
            flip_vertical = transform_params.get('flip_vertical', False)
            if flip_horizontal and flip_vertical:
                processed_img = processed_img.transpose(Image.Transpose.ROTATE_180)
            elif flip_horizontal:
                processed_img = processed_img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            elif flip_vertical:
                processed_img = processed_img.transpose(Image.Transpose.FLIP_TOP_BOTTOM)

            # 4. 应用旋转
            rotation = -transform_params.get('rotation', 0)
            if rotation != 0:
                # 确保图片是RGBA模式以支持透明背景
                if processed_img.mode != 'RGBA':
                    processed_img = processed_img.convert('RGBA')

                # 旋转图片，扩展画布以容纳旋转后的图片
                processed_img = processed_img.rotate(rotation, expand=True, fillcolor=(0, 0, 0, 0))

            # 记录当前图片的尺寸
            current_width, current_height = processed_img.width, processed_img.height

            # 5. 计算偏移后的粘贴位置（相对于region中心点）
            offset = transform_params.get('offset', {'x': 0, 'y': 0})
            offset_x = offset.get('x', 0)
            offset_y = offset.get('y', 0)

            # 计算最终的粘贴位置（图片中心对齐到偏移后的region中心）
            paste_x = int(region_center_x + offset_x - current_width / 2)
            paste_y = int(region_center_y + offset_y - current_height / 2)

            # 6. 粘贴图片
            if processed_img.mode == 'RGBA' and self.image.mode == 'RGBA':
                self.image.alpha_composite(processed_img, dest=(paste_x, paste_y))
            elif processed_img.mode == 'RGBA':
                self.image.paste(processed_img, (paste_x, paste_y), processed_img)
            else:
                self.image.paste(processed_img, (paste_x, paste_y))

        except Exception as e:
            print(f"图片变换粘贴失败: {str(e)}")

    def draw_centered_text(
            self, position,
            text,
            font_name,
            font_size,
            font_color,
            has_border=False,
            border_width=1,
            border_color=(0, 0, 0),
            underline=False,
            vertical=False,
            max_length: int | None = None,
            debug_line: bool = False,
            opacity: int = 100,
            effects: list[dict] | None = None,
            is_card_title: bool = True,
    ):
        """
        在指定位置居中绘制文字，可选外边框

        :param position: 中心坐标 (x, y)
        :param text: 要绘制的文本
        :param font_name: 字体名称
        :param font_size: 字体大小
        :param font_color: 文字颜色
        :param has_border: 是否添加外边框
        :param border_width: 边框粗细
        :param border_color: 边框颜色
        :param underline: 是否添加下划线
        :param vertical:垂直文本
        :param opacity: 文字透明度（0-100）
        :param effects: EnhancedDraw 特效配置列表
        """
        if self.font_manager.silence and not underline:
            return
        name_spacing = None
        if self.core_print and self.font_manager.lang == 'zh':
            x, y = position
            if font_name == '标题字体':
                # Player frames already choose an em size in title_geometry.
                if self.card_type != '支援卡' or self.card_class == '弱点':
                    font_size += {'调查员卡': 3, '事件卡': 0}.get(self.card_type, 2)
                if self.card_type == '调查员卡':
                    x += 6 if not self.is_back else 0
                elif self.card_type == '敌人卡':
                    y -= 4
            elif font_name == '特性字体':
                y = trait_y(self.card_type, y, self.card_class == '弱点',
                            getattr(self.rich_renderer, 'print_first_y', None), card_class=self.card_class)
            elif (self.card_class == '弱点' and font_name in ('副标题字体', '卡牌类型字体')
                  and text in ('弱点', '基础弱点') and y > 500):
                font_size = 24
                y -= 2
            elif font_name == '卡牌类型字体' and y < 200:
                y -= 4
            if self.card_type == '调查员卡' and font_name == '标题字体' and '·' in text:
                # Same point size on both sides. The reverse has a wider title strip.
                plain = text.removeprefix('🏅').removeprefix('<独特>')
                if len(plain) >= 10:
                    font_size -= 1
                    name_spacing = (.94, .70) if self.is_back else (.92, .34)
                    x -= 2
                    y -= 1 if self.is_back else 2
                elif len(plain) >= 8:
                    name_spacing = (1, .5)
            position = (x, y)
        if (self.font_manager.lang == 'zh' and not vertical and
                (self.core_print or (self.art_version == '2.0' and self.card_type in ('支援卡', '事件卡')))
                and font_name == '副标题字体'):
            text, font_size = mixed_title(text, font_size)
        if (self.font_manager.lang == 'zh' and font_name == '标题字体' and not vertical
                and self.card_type == '敌人卡' and '·' in text and max_length == 438):
            name_spacing = (.94, .41)
        if self.font_manager.lang not in ['zh', 'zh-CHT', 'ja'] and font_name == '副标题字体':
            font_size = font_size - 3
            position = (position[0], position[1] - 1)
        if font_color == (0, 0, 0):
            font_color = (35, 31, 32)
        lang_font = self.font_manager.get_lang_font(font_name)
        self.last_render_list.extend(self.rich_renderer.draw_line(
            text=text,
            position=(position[0], position[1] + lang_font.vertical_offset),
            alignment=TextAlignment.CENTER,
            options=DrawOptions(
                font_name=lang_font.name,
                font_size=int(font_size * lang_font.size_percent),
                font_color=font_color,
                has_border=has_border,
                border_color=border_color,
                border_width=border_width,
                has_underline=underline,
                opacity=opacity,
                effects=effects
            ),
            vertical=vertical,
            name_spacing=name_spacing,
            title_fonts=self._title_fonts_for(font_name) if is_card_title else None,
            max_length=(max_length if max_length is not None else self.width),
            debug_draw_range=debug_line
        ))
        pass

    def _title_fonts_for(self, font_name):
        if font_name != '标题字体':
            return None
        fonts = {}
        if self.font_manager.lang in ('zh', 'zh-CHT'):
            fonts.update(latin='Arkhamic', digit='Arkhamic')
        for key in ('zh', 'latin', 'digit'):
            value = self.title_fonts.get(key)
            if isinstance(value, str) and value.strip():
                name = value.strip()
                if name.lower().endswith(('.ttf', '.otf', '.ttc')):
                    name = name.rsplit('.', 1)[0]
                if self.font_manager.get_font_path(name):
                    fonts[key] = name
        return fonts or None

    def draw_left_text(self, position, text, font_name, font_size, font_color,
                       has_border=False, border_width=1, border_color=(0, 0, 0),
                       max_length: int | None = None, debug_line: bool = False,
                       opacity: int = 100, effects: list[dict] | None = None):
        """
        在指定位置左对齐绘制文字，可选外边框
        :param position: 左上角坐标 (x, y)
        :param text: 要绘制的文本
        :param font_name: 字体名称
        :param font_size: 字体大小
        :param font_color: 文字颜色
        :param has_border: 是否添加外边框
        :param border_width: 边框粗细
        :param border_color: 边框颜色
        :param opacity: 文字透明度（0-100）
        :param effects: EnhancedDraw 特效配置列表
        """
        if self.font_manager.silence:
            return
        if font_color == (0, 0, 0):
            font_color = (35, 31, 32)
        lang_font = self.font_manager.get_lang_font(font_name)
        self.last_render_list.extend(self.rich_renderer.draw_line(
            text=text,
            position=(position[0], position[1] + lang_font.vertical_offset),
            alignment=TextAlignment.LEFT,
            options=DrawOptions(
                font_name=lang_font.name,
                font_size=int(font_size * lang_font.size_percent),
                font_color=font_color,
                has_border=has_border,
                border_color=border_color,
                border_width=border_width,
                opacity=opacity,
                effects=effects
            ),
            max_length=(max_length if max_length is not None else self.width),
            title_fonts=self._title_fonts_for(font_name),
            debug_draw_range=debug_line
        ))
        pass

    def _get_draw_scenario_card_token(self, name):
        """获取画冒险参考卡的图标"""
        if name == 'skull':
            return self.image_manager.get_image('冒险参考卡-骷髅')
        elif name == 'cultist':
            return self.image_manager.get_image('冒险参考卡-异教徒')
        elif name == 'tablet':
            return self.image_manager.get_image('冒险参考卡-石碑')
        elif name == 'elder_thing':
            return self.image_manager.get_image('冒险参考卡-古神')
        return None

    def create_left_text_mark(
            self,
            width,
            text,
            font_name,
            font_size,
            font_color=(0, 0, 0)
    ):
        """制作靠左文本透明图层"""
        line_height_img = Image.new('RGBA', (width, self.image.height), (0, 0, 0, 0))
        temp_rich_renderer = RichTextRenderer(
            font_manager=self.font_manager,
            image_manager=self.image_manager,
            image=line_height_img,
            lang=self.font_manager.lang
        )
        temp_rich_renderer.draw_complex_text(
            text=text,
            polygon_vertices=[(0, 0), (width, 0), (width, self.image.height), (0, self.image.height)],
            padding=0,
            options=DrawOptions(
                font_name=font_name,
                font_size=font_size,
                font_color=font_color
            ),
            ignore_silence=True
        )
        # 获取图片的主体范围
        bbox = line_height_img.getbbox()
        if not bbox:
            bbox = (0, 0, 1, 1)
        # 裁剪 图片
        line_height_img = line_height_img.crop((0, 0, width, bbox[3]))
        return line_height_img

    def _draw_double_vertical_line(self, x, y, height, line_color=(35, 31, 32)):
        """
        绘制双竖线分隔符（用于多图标组合）

        :param x: 双竖线左边缘的x坐标
        :param y: 双竖线顶部的y坐标
        :param height: 双竖线高度
        :param line_color: 竖线颜色，默认棕色
        """
        from PIL import ImageDraw
        draw = ImageDraw.Draw(self.image)
        line_width = 2
        gap = 4  # 两条竖线之间的间距
        # 绘制左边的竖线
        draw.line([(x, y), (x, y + height)], fill=line_color, width=line_width)
        # 绘制右边的竖线
        draw.line([(x + gap + line_width, y), (x + gap + line_width, y + height)], fill=line_color, width=line_width)

    def _create_group_text_mark(self, width, text, font_name, font_size, font_color=(0, 0, 0)):
        """
        创建多图标组合的文本图层（与单图标版本相同，仅宽度可能不同）
        """
        return self.create_left_text_mark(width, text, font_name, font_size, font_color)

    def draw_scenario_card(self, scenario_card, resource_name='', *, top_inset=0):
        """
        画冒险参考卡

        支持混合格式：
        - 旧格式字段: { skull: '文本', cultist: '文本', tablet: '文本', elder_thing: '文本' }
        - 新格式 groups: { groups: [{ tokens: ['cultist', 'tablet'], text: '共享文本' }] }
        - 可以同时存在，例如 skull 用旧格式，cultist+tablet 用 groups

        排序优先级: skull > cultist > tablet > elder_thing
        冲突处理: groups 中的 token 优先，忽略外部同名字段
        """
        TOKEN_PRIORITY = ['skull', 'cultist', 'tablet', 'elder_thing']

        groups = scenario_card.get('groups', [])

        # 收集 groups 中所有被使用的 tokens，用于冲突处理
        tokens_in_groups = set()
        for group in groups:
            tokens_in_groups.update(group.get('tokens', []))

        # 为每个 group 计算优先级（取组内最高优先级 token 的索引）
        group_priorities = []
        for i, group in enumerate(groups):
            tokens = group.get('tokens', [])
            if tokens:
                # 找到组内优先级最高的 token
                min_priority = min(TOKEN_PRIORITY.index(t) for t in tokens if t in TOKEN_PRIORITY)
                group_priorities.append((min_priority, i, group))

        # 构建渲染项列表，按优先级排序
        render_items = []  # [(priority, type, data), ...]

        # 处理 groups
        for priority, group_idx, group in group_priorities:
            tokens = group.get('tokens', [])
            text = group.get('text', '')
            if tokens and text:
                render_items.append((priority, 'group', {'tokens': tokens, 'text': text}))

        # 处理旧格式字段（仅当 token 不在 groups 中时）
        for token in TOKEN_PRIORITY:
            if token not in tokens_in_groups:
                text = scenario_card.get(token, '')
                if text:
                    priority = TOKEN_PRIORITY.index(token)
                    render_items.append((priority, 'single', {'token': token, 'text': text}))

        # 按优先级排序
        render_items.sort(key=lambda x: x[0])

        # 渲染
        self._render_scenario_items(render_items, resource_name, top_inset)

    def _render_scenario_items(self, render_items, resource_name='', top_inset=0):
        """
        渲染冒险参考卡的所有项（支持单 token 和多 token 组合）

        render_items: [(priority, type, data), ...]
            type='single': data={'token': str, 'text': str}
            type='group': data={'tokens': list, 'text': str}
        """
        # 常量定义
        TOKEN_SIZE = 84
        TOKEN_GAP = 6
        DOUBLE_LINE_WIDTH = 12
        SINGLE_TOKEN_TEXT_WIDTH = 450
        MULTI_TOKEN_TEXT_WIDTH = 430

        # 预处理：为每个项生成图像并计算高度
        item_objects = []
        for priority, item_type, data in render_items:
            if item_type == 'single':
                # 单 token
                text_img = self.create_left_text_mark(
                    width=SINGLE_TOKEN_TEXT_WIDTH,
                    text=data['text'],
                    font_name=self.font_manager.get_lang_font("正文字体").name,
                    font_size=32,
                    font_color=(0, 0, 0)
                )
                item_height = max(text_img.height, TOKEN_SIZE)
                item_objects.append({
                    'type': 'single',
                    'token': data['token'],
                    'text_img': text_img,
                    'height': item_height,
                })
            else:
                # 多 token 组合
                tokens = data['tokens']
                text_img = self.create_left_text_mark(
                    width=MULTI_TOKEN_TEXT_WIDTH,
                    text=data['text'],
                    font_name=self.font_manager.get_lang_font("正文字体").name,
                    font_size=32,
                    font_color=(0, 0, 0)
                )
                tokens_height = len(tokens) * TOKEN_SIZE + (len(tokens) - 1) * TOKEN_GAP
                item_height = max(text_img.height, tokens_height)
                item_objects.append({
                    'type': 'group',
                    'tokens': tokens,
                    'text_img': text_img,
                    'tokens_height': tokens_height,
                    'height': item_height,
                })

        # 计算布局
        remaining_height = 630
        if resource_name:
            remaining_height = 500
            self.draw_centered_text(
                (self.width // 2, 807),
                text=resource_name,
                font_name=self.font_manager.get_lang_font("标题字体").name,
                font_size=36,
                font_color=(0, 0, 0)
            )

        total_content_height = sum(obj['height'] for obj in item_objects)
        remaining_height -= total_content_height + top_inset
        if remaining_height < 0:
            remaining_height = 0

        gap = remaining_height // len(item_objects) if item_objects else 0

        # 开始绘制
        start_x = 88
        start_y = 300 + top_inset
        current_y = 0

        for item_obj in item_objects:
            item_height = item_obj['height']
            text_img = item_obj['text_img']
            current_x = 0

            if item_obj['type'] == 'single':
                # 单 token 绘制
                token = item_obj['token']
                token_img = self._get_draw_scenario_card_token(token)
                if token_img:
                    token_gap = (item_height - TOKEN_SIZE) // 2
                    self.paste_image(
                        token_img,
                        (start_x + current_x, start_y + current_y + token_gap, token_img.width, token_img.height),
                        resize_mode='contain',
                        extension=0
                    )
                current_x += 94

                # 粘贴文本
                text_gap = (item_height - text_img.height) // 2
                self.paste_image(
                    text_img,
                    (start_x + current_x, start_y + current_y + text_gap, text_img.width, text_img.height),
                    resize_mode='contain',
                    extension=0
                )
            else:
                # 多 token 组合绘制
                tokens = item_obj['tokens']
                tokens_height = item_obj['tokens_height']

                # 绘制多个 token（垂直排列）
                token_start_y = (item_height - tokens_height) // 2
                for i, token in enumerate(tokens):
                    token_img = self._get_draw_scenario_card_token(token)
                    if token_img:
                        token_y = start_y + current_y + token_start_y + i * (TOKEN_SIZE + TOKEN_GAP)
                        self.paste_image(
                            token_img,
                            (start_x + current_x, token_y, token_img.width, token_img.height),
                            resize_mode='contain',
                            extension=0
                        )

                current_x += 94

                # 绘制双竖线
                line_y = start_y + current_y + token_start_y
                self._draw_double_vertical_line(start_x + current_x, line_y, tokens_height)
                current_x += DOUBLE_LINE_WIDTH

                # 粘贴文本
                text_gap = (item_height - text_img.height) // 2
                self.paste_image(
                    text_img,
                    (start_x + current_x + 5, start_y + current_y + text_gap, text_img.width, text_img.height),
                    resize_mode='contain',
                    extension=0
                )

            current_y += item_height + gap

    def _apply_boundary_offset(self, vertices, boundary, epsilon=1e-6):
        """
        应用边界偏移到多边形顶点坐标

        该方法实现经Codex验证的边界偏移算法,支持矩形、梯形、六边形等不规则多边形。
        算法核心思想:
        1. 识别顶点所属边界(上/下/左/右)通过比较坐标与极值
        2. 角点自动累加多个方向的偏移(例如左上角应用top+left)
        3. 使用epsilon容差处理浮点精度问题

        使用示例:
            vertices = [(100, 200), (500, 200), (500, 600), (100, 600)]  # 矩形
            boundary_offset = {'top': 5, 'left': -3}  # 上边扩展5px,左边收缩3px
            # 结果: 左上角(100-(-3), 200-5)=(103, 195), 右上角(500, 195), 右下角(500, 600), 左下角(103, 600)

        :param vertices: 多边形顶点坐标列表 [(x1, y1), (x2, y2), ...]
        :param boundary: 边界偏移配置字典 {'top': int, 'bottom': int, 'left': int, 'right': int}
                        单位为像素,正数表示向外扩展,负数表示向内收缩
        :param epsilon: 浮点比较容差,默认1e-6
        :return: 调整后的顶点坐标列表
        """
        # 提取偏移值(处理None和缺失键)
        top_off = boundary.get('top', 0) or 0
        bottom_off = boundary.get('bottom', 0) or 0
        left_off = boundary.get('left', 0) or 0
        right_off = boundary.get('right', 0) or 0

        # 计算坐标极值,用于识别顶点所属边界
        xs = [x for x, _ in vertices]
        ys = [y for _, y in vertices]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)

        # 定义浮点比较辅助函数(处理浮点精度问题)
        def is_close(a, b):
            return abs(a - b) <= epsilon

        # 遍历每个顶点,应用边界偏移
        adjusted_vertices = []
        for x, y in vertices:
            nx, ny = x, y  # 初始化调整后的坐标

            # 判断顶点是否在边界上并应用偏移
            # 左边界: x接近min_x
            if is_close(x, min_x):
                nx -= left_off  # 负数收缩,正数扩展
            # 右边界: x接近max_x
            if is_close(x, max_x):
                nx += right_off
            # 上边界: y接近min_y
            if is_close(y, min_y):
                ny -= top_off
            # 下边界: y接近max_y
            if is_close(y, max_y):
                ny += bottom_off

            # 角点会自动累加偏移(例如左上角同时满足min_x和min_y条件)
            adjusted_vertices.append((nx, ny))

        return adjusted_vertices

    def draw_text(self, text, vertices, default_font_name='simfang',
                  default_size=12, color=(0, 0, 0), padding=10,
                  draw_virtual_box=False, boundary_offset=None,
                  opacity: int = 100, effects: list[dict] | None = None):
        """
        在多边形区域内绘制格式化文本

        :param text: 包含HTML标签的文本
        :param vertices: 多边形顶点坐标列表
        :param default_font_name: 默认字体名称
        :param default_size: 初始字体大小
        :param color: 文字颜色
        :param padding: 内边距
        :param draw_virtual_box: 是否绘制调试框线
        :param boundary_offset: 可选的边界偏移配置,格式: {'top': int, 'bottom': int, 'left': int, 'right': int}
                               正数表示向外扩展边界,负数表示向内收缩边界,单位为像素
                               不传或传None时保持原vertices不变,完全向后兼容
        :param opacity: 文字透明度（0-100）
        :param effects: EnhancedDraw 特效配置列表
        """
        if self.art_version == '2.0' and self.font_manager.lang == 'zh' and isinstance(text, str):
            # A codex letter follows the book directly, with only the glyph bearings.
            text = re.sub(r'(<抄本>|<codex>|📖|\[codex\])[ \t　]+(?=[A-Z](?![A-Za-z]))', r'\1', text)
        auto_top = None
        if self.core_print and self.font_manager.lang == 'zh' and default_font_name == '正文字体':
            # The card has separate allowances for the rules, the photo and the footer.
            if self.card_type == '调查员卡':
                if self.is_back:
                    vertices = [(x - 17 if x >= 1000 else x, y - 3) for x, y in vertices]
                else:
                    vertices = [(x + 8 if x < 800 else x, y - 3) for x, y in vertices]
                    if not (boundary_offset or {}).get('top'):
                        auto_top = self.rich_renderer.print_min_y - padding
            elif self.card_type == '事件卡':
                vertices = [(x, y - 9) for x, y in vertices]
            elif self.card_type == '敌人卡':
                vertices = [(x, y - 12) for x, y in vertices]
            elif self.card_type == '诡计卡':
                vertices = [(x + (13 if x < 370 else -13), y - 3) for x, y in vertices]
        # 应用边界偏移(如果提供)
        if boundary_offset:
            vertices = self._apply_boundary_offset(vertices, boundary_offset)

        # if self.font_manager.silence:
        #     return
        # 兼容旧格式
        if (self.card_type in ['密谋卡', '场景卡'] and self.is_back) or self.card_type == '故事卡':
            text = re.sub(r'<relish>(.*?)</relish>', r'<flavor align="left" quote="true" flex="false">\1</flavor>',
                          text)
        elif self.card_type in ['密谋卡', '场景卡'] and not self.is_back:
            text = re.sub(r'<relish>(.*?)</relish>', r'<flavor align="left" padding="0"  flex="false">\1</flavor>',
                          text)
        if color == (0, 0, 0):
            color = (35, 31, 32)
        lang_font = self.font_manager.get_lang_font(default_font_name)
        # Chinese Chapter Two inline icons sit ~4 px lower at 32 px. This
        # applies to rules only, independently of imported scan geometry.
        chapter_two_body = (self.font_manager.lang == 'zh' and self.art_version == '2.0'
                            and default_font_name == '正文字体'
                            and self.card_type in ('支援卡', '事件卡', '技能卡', '调查员卡',
                                                   '敌人卡', '诡计卡', '地点卡'))
        self.last_render_list.extend(self.rich_renderer.draw_complex_text(
            text,
            polygon_vertices=vertices,
            padding=padding,
            auto_top=auto_top,
            options=DrawOptions(
                font_name=lang_font.name,
                font_size=int(default_size * lang_font.size_percent),
                inline_icon_offset_em=.125 if chapter_two_body else 0,
                font_color=color,
                opacity=opacity,
                effects=effects
            ),
            draw_debug_frame=draw_virtual_box
        ))

    def get_upgrade_card_box_position(self):
        box_position = []
        if self.card_type == '升级卡':
            for render_item in self.last_render_list:
                obj = render_item.obj
                x, y = render_item.x, render_item.y
                if isinstance(obj, TextObject) and obj.text in ['□', '☐']:
                    box_position.append([x + 10, y + 8])
        return box_position

    def add_submit_icon(self, name):
        """
        添加投入图标

        :param name: 名称
        """
        if name not in ['意志', '战力', '敏捷', '智力', '狂野']:
            return
        ui_name = f'投入-{self.card_class}-{name}'
        if self.card_type in ['大画-事件卡', '大画-支援卡', '大画-技能卡']:
            ui_name = f'投入-大画卡-{self.card_class}-{name}'
        img = self.image_manager.get_image(ui_name)
        origin = 160 if self.core_print else 167
        self.paste_image(img, (0, origin + self.submit_index * 80), 'contain')
        self.submit_index += 1

    def set_card_level(self, level=None):
        """
        设置卡牌等级

        :param level: 等级
        """
        if self.reward_card:
            # Native coin centre (72, 68). Pips are independent of the cost glyph.
            self.paste_image(self.image_manager.get_image('asset-card-reward'), (19, 15))
            if isinstance(level, int) and 1 <= level <= 5:
                strip = self.image_manager.get_image('asset-card-reward-pips')
                offsets = [(24, 77), (42, 94), (64, 101), (86, 94), (104, 77)]
                for index, offset in enumerate(offsets[:level]):
                    self.paste_image(strip.crop((17 * index, 0, 17 * (index + 1), 15)), offset)
            return
        if self.card_type in ['大画-技能卡']:
            ui_name = f'大画-等级框-{self.card_class}'
            if self.card_class == '弱点':
                ui_name += '-无等级'
            else:
                if level is not None and 0 < level < 6:
                    ui_name += f'-等级{level}'
                else:
                    ui_name += '-无等级'
            self.paste_image(self.image_manager.get_image(ui_name), (-4, 12), 'contain')
            return
        if self.card_type in ['大画-事件卡', '大画-支援卡']:
            ui_name = f'大画-费用框-{self.card_class}'
            if self.card_class == '弱点':
                ui_name += '-无等级'
            else:
                if level is not None and 0 < level < 6:
                    ui_name += f'-等级{level}'
                else:
                    ui_name += '-无等级'
            self.paste_image(self.image_manager.get_image(ui_name), (0, 0), 'contain')
            return
        if level == -2 and self.card_type in ['事件卡', '支援卡', '技能卡']:
            # 定制标
            position_none = (15, 55)
            if self.card_type == '事件卡':
                position = (16, 13)
                type_name = '事件支援'
                position_none = (12, 12)
            elif self.card_type == '支援卡':
                position = (16, 13)
                type_name = '事件支援'
                position_none = (12, 12)
            else:
                position = (12, 55)
                type_name = '技能'
            img = self.image_manager.get_image(f'定制标-{type_name}-{self.card_class}')
            if not img:
                position = position_none
                img = self.image_manager.get_image(f'{self.card_type}-无等级')
            self.paste_image(img, position, 'contain')
        else:
            # 其他
            position_level = (25, 77)
            position_none = (15, 55)
            if self.card_type == '事件卡':
                position_level = (25, 73)
                position_none = (12, 12)
                if self.card_class == '多职阶':
                    position_level = (25, 74)
            elif self.card_type == '支援卡':
                position_level = (25, 77)
                position_none = (12, 12)
            img = self.image_manager.get_image(f'{self.card_type}-无等级')
            if level is not None and 0 < level < 6:
                img = self.image_manager.get_image(f'{self.card_type}-等级{level}')
                self.paste_image(img, position_level, 'contain')
            elif level != 0:
                self.paste_image(img, position_none, 'contain')

    def _draw_dreaming_cost(self, level):
        """梦境费用框自带等级槽，按卡牌等级从左到右点亮。"""
        large = self.card_type in ('大画-事件卡', '大画-支援卡')
        # 以原卡框的费用槽为中心。半透明高光仅合成一次，避免缩略图出现白边。
        cx, cy = (76, 72) if large else (71, 68)

        def place(name, x, y, width, height):
            layer = self.image_manager.get_image(name).resize((width, height), Image.Resampling.LANCZOS)
            self.image.alpha_composite(layer, dest=(x, y))

        if self.card_class == '弱点' and not large:
            # 弱点卡保留原生银色双环。
            top = 23 if self.card_type == '事件卡' else 19
            place('dreaming-cost', 31, top, 80, 80)
            return
        if level == -2 and not large:
            # 定制牌需要露出原框下方的定制标记。
            place('dreaming-cost', 32, 21, 78, 78)
            return
        place('dreaming-cost', cx - 57, cy - 57, 114, 114)
        if isinstance(level, int) and 0 <= level <= 5 and self.card_class != '弱点':
            for i, (dx, dy) in enumerate(((-39, 17), (-22, 33), (0, 38), (22, 33), (39, 17))):
                pip = 'dreaming-pip-lit' if i < level else 'dreaming-pip'
                place(pip, cx + dx - 7, cy + dy - 7, 14, 14)
        if not large:
            # 托架中间透明，保留已有的中英文卡牌类型文字。
            place('dreaming-mount', 0, 99, 143, 57)

    def set_card_cost(self, cost=-1, level=None):
        """设置卡牌费用。Dreaming 的数值写在正文，左上角只显示标记与等级。"""
        if cost == -5:
            self._draw_dreaming_cost(level)
            return
        if self.card_type in ['大画-事件卡', '大画-支援卡']:
            default_position = [(75, 53), (75, 55)]
            if 0 <= cost < 100:
                self.draw_centered_text(
                    position=default_position[0],
                    text=str(cost),
                    font_name='Arkhamic',
                    font_size=62,
                    font_color=(3, 0, 0),
                    effects=[
                        {"type": "glow", "size": 8, "spread": 22, "opacity": 100, "color": (3, 0, 0)},
                        {"type": "stroke", "size": 3, "opacity": 100, "color": (165, 157, 153)}
                    ]
                )
            elif cost == -2:
                """X费用"""
                self.draw_centered_text(
                    position=default_position[0],
                    text='X',
                    font_name='Arkhamic',
                    font_size=62,
                    font_color=(3, 0, 0),
                    effects=[
                        {"type": "glow", "size": 8, "spread": 22, "opacity": 100, "color": (3, 0, 0)},
                        {"type": "stroke", "size": 3, "opacity": 100, "color": (165, 157, 153)}
                    ]
                )
            else:
                # 无费用
                self.draw_centered_text(
                    position=default_position[1],
                    text='—',
                    font_name='Arkhamic',
                    font_size=68,
                    font_color=(3, 0, 0),
                    effects=[
                        {"type": "glow", "size": 8, "spread": 22, "opacity": 100, "color": (3, 0, 0)},
                        {"type": "stroke", "size": 3, "opacity": 100, "color": (165, 157, 153)}
                    ]
                )
            pass
            return
        if self.reward_card and cost == 3:
            # The printed 3 has a distinct outline and baseline.
            if not self.font_manager.silence:
                self.paste_image(self.image_manager.get_image('asset-card-reward-cost-3'), (45, 27))
            return
        default_position = [(72, 58), (72, 58)] if self.reward_card else [(71, 53), (71, 55)]
        if 0 <= cost < 100:
            self.draw_centered_text(
                position=default_position[0],
                text=str(cost),
                font_name='Arkhamic',
                font_size=62,
                font_color=(255, 255, 255),
                has_border=True,
                border_width=2,
                border_color=(0, 0, 0)
            )
        elif cost == -2:
            """X费用"""
            self.draw_centered_text(
                position=default_position[0],
                text='X',
                font_name='Arkhamic',
                font_size=62,
                font_color=(255, 255, 255),
                has_border=True,
                border_width=2,
                border_color=(0, 0, 0)
            )
        else:
            # 无费用
            self.draw_centered_text(
                position=default_position[1],
                text='—',
                font_name='Arkhamic',
                font_size=68,
                font_color=(255, 255, 255),
                has_border=True,
                border_width=2,
                border_color=(0, 0, 0)
            )
        pass

    def add_slots(self, slots):
        """
        添加槽位

        :param slots: 槽位列表
        """
        modern = self.card_type == '支援卡' and self.art_version == '2.0'
        x, y = (612, 895) if modern else (603, 900)
        if slots == '头部':
            # The local head symbol is a bare silhouette. Use the same empty
            # medallion as the editor, or a light glyph on the full-art frame.
            symbol = self.image_manager.get_image('slot-head')
            if self.card_type == '大画-支援卡':
                light = Image.new('RGBA', symbol.size, '#e1dcd8')
                light.putalpha(symbol.getchannel('A'))
                self.paste_image(light, (646 - self.slots_index * 50, 42, 44, 40), 'contain')
            else:
                x -= self.slots_index * 105
                self.paste_image(self.image_manager.get_image('槽位-空'), (x, y), 'contain')
                self.paste_image(symbol, (x + 15, y + 19, 80, 72), 'contain')
            self.slots_index += 1
            return
        if slots not in ['双手', '双法术', '塔罗', '手部', '法术', '盟友', '身体', '饰品']:
            return
        if self.card_type == '大画-支援卡':
            img = self.image_manager.get_image(f'大画-槽位-{slots}')
            self.paste_image(img, (646 - self.slots_index * 50, 42), 'contain')
            self.slots_index += 1
            return
        img = self.image_manager.get_image(f'槽位-{slots}')
        self.paste_image(img, (x - self.slots_index * 105, y), 'contain')
        self.slots_index += 1

    def set_health_and_horror(self, health, horror):
        """
        设置生命值和恐怖值
        :param health:  生命值
        :param horror:  恐怖值
        :return:
        """
        if self.card_type == '大画-支援卡':
            # 画生命值
            if 0 < health < 100:
                position, text, font_name, font_size = (605, 615), str(health), 'Arkhamic', 60
            elif health == -2:
                position, text, font_name, font_size = (605, 615 + 7), '*', 'star', 58
            else:
                position, text, font_name, font_size = (605, 615), 'x', 'arkham-icons', 58
            self.draw_centered_text(
                position=position,
                text=text,
                font_name=font_name,
                font_size=font_size,
                font_color=(79, 13, 17),
                effects=[
                    {"type": "glow", "size": 8, "spread": 22, "opacity": 100, "color": (3, 0, 0)},
                    {"type": "stroke", "size": 3, "opacity": 100, "color": (165, 157, 153)}
                ]
            )
            # 画恐惧值
            if 0 < horror < 100:
                position, text, font_name, font_size = (688, 647), str(horror), 'Arkhamic', 60
            elif horror == -2:
                position, text, font_name, font_size = (688, 647 + 7), '*', 'star', 58
            else:
                position, text, font_name, font_size = (688, 647), 'x', 'arkham-icons', 58
            self.draw_centered_text(
                position=position,
                text=text,
                font_name=font_name,
                font_size=font_size,
                font_color=(25, 38, 79),
                effects=[
                    {"type": "glow", "size": 8, "spread": 22, "opacity": 100, "color": (3, 0, 0)},
                    {"type": "stroke", "size": 3, "opacity": 100, "color": (165, 157, 153)}
                ]
            )
            return
        if health == -999 and horror == -999:
            if self.card_type == '支援卡':
                # 画底图
                img = self.image_manager.get_image('UI-生命恐惧')
                self.paste_image(img, (293, 925), 'contain')
            return
        if self.card_type == '调查员卡':
            if 0 < health < 100:
                self.draw_centered_text(
                    position=(760, 635),
                    text=str(health),
                    font_name='Bolton',
                    font_size=58,
                    font_color=(255, 255, 255),
                    has_border=True,
                    border_width=3,
                    border_color=(182, 31, 35)
                )
            else:
                self.draw_centered_text(
                    position=(760, 635 - 7),
                    text='x',
                    font_name='arkham-icons',
                    font_size=58,
                    font_color=(255, 255, 255),
                    has_border=True,
                    border_width=3,
                    border_color=(182, 31, 35)
                )
            if 0 < horror < 100:
                self.draw_centered_text(
                    position=(870, 635),
                    text=str(horror),
                    font_name='Bolton',
                    font_size=58,
                    font_color=(255, 255, 255),
                    has_border=True,
                    border_width=3,
                    border_color=(1, 63, 114)
                )
            else:
                self.draw_centered_text(
                    position=(870, 635 - 7),
                    text='x',
                    font_name='arkham-icons',
                    font_size=58,
                    font_color=(255, 255, 255),
                    has_border=True,
                    border_width=3,
                    border_color=(1, 63, 114)
                )

            return
        elif self.card_type == '地点卡':
            curve = [(42, 623), (10, 653), (90, 610)]
            if 0 < health < 4:
                for i in range(health):
                    img = self.image_manager.get_image('UI-伤害')
                    self.paste_image(img, curve[i], 'contain')
                pass
            if 0 < horror < 4:
                for i in range(horror):
                    img = self.image_manager.get_image('UI-恐惧')
                    # 计算curve[i]左右镜像坐标
                    temp_curve = (self.image.width - curve[i][0] - img.width, curve[i][1])
                    self.paste_image(img, temp_curve, 'contain')
                pass
            return
        elif self.card_type == '敌人卡':
            curve = [15, 6, 0, 4, 12]
            icon_offset = self.enemy_icon_offset_y
            if self.enemy_icon_horizontal:
                # 官网 2.0 版式：伤害在徽标左侧、恐惧在右侧。
                # 坐标直接对齐官方参考图（739×1049），从徽标向外排列。
                damage_pos = [(270, 523), (224, 519), (178, 515), (132, 511), (90, 499)]
                horror_pos = [(430, 527), (476, 523), (522, 519), (568, 515), (610, 500)]
                if 0 < health < 6:
                    for i in range(health):
                        img = self.image_manager.get_image('UI-伤害')
                        x, y = damage_pos[i]
                        self.paste_image(img, (x, y + icon_offset), 'contain')
                if 0 < horror < 6:
                    for i in range(horror):
                        img = self.image_manager.get_image('UI-恐惧')
                        x, y = horror_pos[i]
                        self.paste_image(img, (x, y + icon_offset), 'contain')
                return
            if 0 < health < 6:
                for i in range(health):
                    img = self.image_manager.get_image('UI-伤害')
                    self.paste_image(img, (260 - i * 45, 583 - i * 23 - curve[i] + icon_offset), 'contain')
                pass
            if 0 < horror < 6:
                for i in range(horror):
                    img = self.image_manager.get_image('UI-恐惧')
                    self.paste_image(img, (440 + i * 45, 583 - i * 23 - curve[i] + 4 + icon_offset), 'contain')
                pass
            return
        # 画底图
        img = self.image_manager.get_image('UI-生命恐惧')
        self.paste_image(img, (293, 925), 'contain')
        # 画生命值
        if 0 < health < 100:
            self.draw_centered_text(
                position=(323, 963),
                text=str(health),
                font_name='Bolton',
                font_size=58,
                font_color=(255, 255, 255),
                has_border=True,
                border_width=3,
                border_color=(182, 31, 35)
            )
        elif health == -2:
            self.draw_centered_text(
                position=(323, 970),
                text='*',
                font_name='star',
                font_size=64,
                font_color=(255, 255, 255),
                has_border=True,
                border_width=3,
                border_color=(182, 31, 35)
            )
        else:
            self.draw_centered_text(
                position=(323, 962),
                text='x',
                font_name='arkham-icons',
                font_size=58,
                font_color=(255, 255, 255),
                has_border=True,
                border_width=3,
                border_color=(182, 31, 35)
            )
        # 画恐惧值
        if 0 < horror < 100:
            self.draw_centered_text(
                position=(430, 963),
                text=str(horror),
                font_name='Bolton',
                font_size=58,
                font_color=(255, 255, 255),
                has_border=True,
                border_width=3,
                border_color=(1, 63, 114)
            )
        elif horror == -2:
            self.draw_centered_text(
                position=(434, 970),
                text='*',
                font_name='star',
                font_size=64,
                font_color=(255, 255, 255),
                has_border=True,
                border_width=3,
                border_color=(1, 63, 114)
            )
        else:
            self.draw_centered_text(
                position=(433, 962),
                text='x',
                font_name='arkham-icons',
                font_size=58,
                font_color=(255, 255, 255),
                has_border=True,
                border_width=3,
                border_color=(1, 63, 114)
            )
        pass

    @staticmethod
    def _get_text_dimensions(text, font):
        """
        获取文本尺寸

        :param text: 要测量的文本
        :param font: 字体对象
        :return: (宽度, 高度)元组
        """
        bbox = font.getbbox(text)
        return bbox[2] - bbox[0], bbox[3] - bbox[1]

    def set_number_value(self, position, text, font_size=1, color='#f8f1e4', stroke_color='#060001'):
        """画数值"""
        if not text:
            return
        font = self.font_manager.get_font('Bolton', font_size)
        # 取出text中的数字
        number = ''
        r = re.findall(r'\d+', text)
        if r and '赛博' in text:
            # 渲染赛博数字
            number = r[0]
            cyber_text = generate_random_braille(45, seed=number, dot_color=(255, 255, 255, 255))
            # 粘贴到图片上
            x = position[0] - cyber_text.width // 2
            y = position[1] - cyber_text.height // 2 + 5
            self.image.paste(cyber_text, (x, y), cyber_text)
            return
        if r:
            number = r[0]
        if 'X' in text or 'x' in text:
            number = 'X'
        if '?' in text or '？' in text:
            number = '?'
        if '*' in text:
            number = '*'
            font_size = 42
            font = self.font_manager.get_font('simfang', font_size)
        if '-' in text or '一' in text or '无' in text:
            number = 'x'
            font = self.font_manager.get_font('arkham-icons', font_size)
        # 计算数字
        number_width, text_height = self._get_text_dimensions(number, font)
        investigator_width = 0
        investigator_font = None
        # 画调查员标
        if '<调查员>' in text or '<调查员人数>' in text or '<per>' in text:
            try:
                if int(number) > 0:
                    investigator_font = self.font_manager.get_font('arkham-icons', 27)
                    investigator_width, _ = self._get_text_dimensions('v', investigator_font)
            except:
                pass
        # 画中间
        x = position[0] - number_width // 2 - investigator_width // 2
        y = position[1] - text_height // 2
        if number == 'X':
            y -= 4
        if number == 'x' and self.card_type in ['场景卡', '密谋卡']:
            y -= 4
        self.draw.text((x, y), number, font=font, fill=color, stroke_width=2, stroke_fill=stroke_color)
        # 画调查员
        if investigator_font is not None:
            rate = 5
            if self.card_type in ['敌人卡']:
                rate = 10
            x = position[0] + number_width // 2 - investigator_width // 2 + 2
            self.draw.text((x, y + font_size // rate), 'v', font=investigator_font, fill=color, stroke_width=2,
                           stroke_fill=stroke_color)

    def set_basic_weakness_icon(self):
        """添加基础弱点图标"""
        im = None
        ps = (0, 0)
        if self.card_type in ['技能卡', '支援卡', '事件卡']:
            im = self.image_manager.get_image('遭遇组-基础弱点-1')
            if self.card_type == '技能卡':
                ps = (631, 15)
            elif self.card_type == '事件卡':
                # 2.0 新版把基础弱点图标放右上角，与其它玩家卡职阶图标对齐；1.0 保持居中
                ps = (324, 495) if self.art_version == '1.0' else (631, 15)
            else:
                ps = (637, 3)
            pass
        elif self.card_type == '敌人卡' and self.core_print:
            im = self.image_manager.get_image('遭遇组-基础弱点-2')
            ps = (308, 526)
        elif self.card_type == '诡计卡':
            im = self.image_manager.get_image('遭遇组-基础弱点-2')
            ps = (311, 490)
            pass
        if im is not None:
            self.paste_image(im, ps, 'contain')
        pass

    def set_subclass_icon(self, subclass):
        """设置多职阶时子职业图标"""
        # 检查subclass是个数组并且长度不为0
        if not isinstance(subclass, list) or len(subclass) == 0:
            return
        self.subclass_num = len(subclass)
        start_ps = (0, 0)
        if self.card_type == '支援卡':
            start_ps = (634, 4)
        elif self.card_type == '事件卡':
            if len(subclass) == 3:
                start_ps = (418, 498)
            else:
                start_ps = (368, 498)
        # 从右到左依次添加图标，倒序遍历数组
        for i in range(len(subclass)):
            item = subclass[len(subclass) - i - 1]
            im = self.image_manager.get_image(f'多职阶-{item}')
            self.paste_image(im, (start_ps[0] - i * 89, start_ps[1]), 'contain')

    def set_location_icon(self, index, icon):
        """
        设置地点图标
        :param index 0为地点 1-6为连接符号
        """
        link_position = [
            (129, 932),
            (211, 917),
            (293, 910),
            (375, 910),
            (457, 917),
            (539, 932)
        ]
        im = self.image_manager.get_image(f'地点标识-{icon}')
        if index == 0:
            self.paste_image(self.image_manager.get_image(f'地点标识-标识底'), (15, 8), 'contain')
            self.paste_image(im, (21, 14, 70, 70), 'contain')
        elif 0 < index < 7:
            if self.art_version == '2.0':
                self.paste_image(im, (130 + 82 * (index - 1), 934, 69, 69), 'contain')
            else:
                self.paste_image(im, link_position[index - 1], 'contain')

    def set_encounter_icon(self, icon_name: Union[str, Image.Image], size=None, layout=None, *, encounter_group=None):
        """
        画遭遇组

        :param icon_name: 图标名称或PIL图像对象
        :param size: 图标大小，格式为(width, height)或单个数值(正方形)，None表示使用默认大小
        """
        if icon_name is None:
            return

        if isinstance(icon_name, Image.Image):
            im = icon_name
            if im.mode != 'RGBA':
                im = im.convert('RGBA')
        else:
            im = self.image_manager.get_image(f'{icon_name}')

        # 定义每种卡牌类型的中心点坐标和默认大小
        icon_configs = {
            **ENCOUNTER_SLOTS,
            '故事卡': {'center': (642, 98), 'default_size': (60, 60)},
            '行动卡': {'center': (374, 179), 'default_size': (56, 56)},
            '冒险参考卡': {'center': (372, 152), 'default_size': (60, 60)},
            '密谋卡_正面': {'center': (742, 85), 'default_size': (60, 60)},
            '密谋卡_正面_镜像': {'center': (282 + 26, 83), 'default_size': (60, 60)},
            '场景卡_正面': {'center': (282, 83), 'default_size': (60, 60)},
            '场景卡_正面_镜像': {'center': (742 + 26, 85), 'default_size': (60, 60)},
            '密谋卡_背面': {'center': (98, 140), 'default_size': (68, 68)},
            '场景卡_背面': {'center': (98, 140), 'default_size': (68, 68)},
            '密谋卡-大画': {'center': (106, 448), 'default_size': (72, 72)},
            '场景卡-大画': {'center': (106, 503), 'default_size': (82, 82)},
            '支援卡_中立': {'center': (672, 40), 'default_size': (60, 60)}
        }

        # 确定当前卡牌类型的配置键
        config_key = None
        if self.card_type == '地点卡':
            config_key = '地点卡'
        elif self.card_type == '敌人卡':
            config_key = '敌人卡'
            if getattr(self, 'enemy_slot', None):
                icon_configs[config_key] = self.enemy_slot
        elif self.card_type == '诡计卡':
            config_key = '诡计卡'
            # 特殊处理弱点诡计卡的UI
            if self.card_class == '弱点':
                encounter_group_ui = self.image_manager.get_image('弱点-诡计卡-遭遇组')
                self._paste_by_center(encounter_group_ui, (371, 530), (122, 73))
        elif self.card_type in ('故事卡', '行动卡'):
            config_key = self.card_type
        elif self.card_type == '冒险参考卡':
            config_key = '冒险参考卡'
        elif self.card_type == '密谋卡':
            if not self.is_back and self.is_mirror:
                config_key = '密谋卡_正面_镜像'
            else:
                config_key = '密谋卡_背面' if self.is_back else '密谋卡_正面'
        elif self.card_type == '场景卡':
            if not self.is_back and self.is_mirror:
                config_key = '场景卡_正面_镜像'
            else:
                config_key = '场景卡_背面' if self.is_back else '场景卡_正面'
        elif self.card_type == '密谋卡-大画':
            config_key = '密谋卡-大画'
        elif self.card_type == '场景卡-大画':
            config_key = '场景卡-大画'
        elif self.card_type == '支援卡' and (
            self.card_class == '中立' or (
                self.card_class == '弱点' and self.art_version == '1.0'
                and encounter_group in ('tasks', 'official-encounter-tasks')
            )
        ):
            config_key = '支援卡_中立'
            # 特殊处理支援卡的UI
            encounter_group_ui = self.image_manager.get_image('支援卡-遭遇组')
            self._paste_by_center(encounter_group_ui, (671, 44), (88, 88))
        elif (self.card_type == '支援卡' and self.art_version == '1.0'
              and self.card_class in ('守护者', '守卫者', '探求者', '流浪者', '潜修者', '生存者')):
            from bin.s1_gala import STORY_ASSET_ENCOUNTER_SLOT
            config_key = '支援卡_职阶遭遇'
            icon_configs[config_key] = STORY_ASSET_ENCOUNTER_SLOT

        # 如果找到了配置，则粘贴图标
        if config_key and config_key in icon_configs:
            config = icon_configs[config_key]
            center = config['center']
            actual_size = size if size is not None else config['default_size']

            # 确保size格式正确
            if isinstance(actual_size, (int, float)):
                actual_size = (actual_size, actual_size)

            w, h = actual_size
            box = (center[0] - w // 2, center[1] - h // 2, w, h)
            self.paste_image(im, adjust_box(box, layout), 'contain')

    def _paste_by_center(self, image, center_point, size):
        """
        根据中心点坐标粘贴图片

        :param image: 要粘贴的图片
        :param center_point: 中心点坐标 (center_x, center_y)
        :param size: 图片大小 (width, height)
        """
        center_x, center_y = center_point
        width, height = size

        # 计算左上角坐标
        x = center_x - width // 2
        y = center_y - height // 2

        # 粘贴图片
        self.paste_image(image, (x, y, width, height), 'contain')

    @staticmethod
    def invert_rgba_image(img):
        """
        对RGBA图像进行取反色，保持透明度不变

        Args:
            img: PIL.Image对象，支持RGBA模式

        Returns:
            取反色后的PIL.Image对象
        """
        if img is None:
            return None
        # 确保图像是RGBA模式
        if img.mode != 'RGBA':
            img = img.convert('RGBA')

        # 分离RGBA通道
        r, g, b, a = img.split()

        # 对RGB通道取反（255-原值）
        r = r.point(lambda x: 255 - x)
        g = g.point(lambda x: 255 - x)
        b = b.point(lambda x: 255 - x)
        # Alpha通道保持不变

        # 重新合并通道
        return Image.merge('RGBA', (r, g, b, a))

    def paste_with_multiply_blend(self, overlay_img, position):
        """
        使用“正片叠底”混合模式粘贴一个覆盖层图像。
        这对于实现高质量的半透明黑色蒙版效果非常有用。
        :param overlay_img: 要粘贴的覆盖层图像 (RGBA)
        :param position: 粘贴位置的左上角坐标 (x, y)
        """
        # 1. 确保覆盖层是 RGBA 模式，以分离其 alpha 通道
        if overlay_img.mode != 'RGBA':
            overlay_img = overlay_img.convert('RGBA')
        # 2. 从主图像上裁剪出将要被覆盖的区域
        x, y = position
        w, h = overlay_img.size
        # base_crop = self.image.crop((x, y, x + w, y + h)) # 如果主图是RGBA会更复杂

        # 为了处理主图可能没有Alpha通道的情况，我们先创建一个副本
        base_crop_rgb = self.image.convert('RGB').crop((x, y, x + w, y + h))
        # 3. 将覆盖层的颜色部分（RGB）与裁剪出的背景区域进行“正片叠底”
        #    注意：multiply 操作只作用于 RGB 通道
        overlay_rgb = overlay_img.convert('RGB')
        blended_crop = ImageChops.multiply(base_crop_rgb, overlay_rgb)
        # 4. 使用覆盖层的 Alpha 通道作为蒙版，将混合后的区域粘贴回主图像
        #    这里使用 paste 的 mask 参数，它会根据 alpha 值的不同，
        #    决定在每个像素上显示多少“混合后”的图像，以及保留多少“原始”的图像。
        #    但由于我们已经处理了背景，所以可以直接粘贴，使用alpha通道作为mask
        self.image.paste(blended_crop, position, mask=overlay_img.split()[3])

    def set_footer_information(self,
                               illustrator: str,
                               footer_copyright: str,
                               encounter_group_number: str,
                               card_number: str,
                               footer_icon: Image.Image = None,
                               footer_icon_font: str = None,
                               footer_effects: Optional[list[dict]] = None,
                               footer_opacity: Optional[int] = None,
                               footer_font_color: Optional[tuple[int, int, int]] = None,
                               footer_icon_layout: Optional[dict] = None,
                               footer_pack: Optional[str] = None):
        """
        写页脚信息
        :param illustrator: 插画信息
        :param footer_copyright: 版权信息
        :param encounter_group_number: 遭遇组序号
        :param footer_icon: 图标
        :param card_number: 卡牌序号
        :param footer_icon_font:
        :param footer_effects: 页脚特效配置
        :param footer_opacity: 页脚文字透明度
        :param footer_font_color: 页脚文字颜色
        :return:
        """
        effects = footer_effects
        opacity = footer_opacity if footer_opacity is not None else 100
        font_color = footer_font_color if footer_font_color is not None else (255, 255, 255)
        if effects is None and self.card_type in ['大画-事件卡', '大画-支援卡', '大画-技能卡']:
            effects = [
                {"type": "glow", "size": 8, "spread": 22, "opacity": 36, "color": (3, 0, 0)},
                {"type": "stroke", "size": 2, "opacity": 63, "color": (165, 157, 153)}
            ]
            if footer_opacity is None:
                opacity = 75
            if footer_font_color is None:
                font_color = (3, 0, 0)
        elif effects is not None:
            if footer_opacity is None:
                opacity = 75
            if footer_font_color is None:
                font_color = (3, 0, 0)
        if self.card_type == "纯图片":
            return
        if self.card_type in ['密谋卡', '场景卡', '调查员卡'] and self.is_back:
            return
        if self.card_type == '升级卡':
            return
        left_text = ''
        center_text = ''
        encounter_text = ''
        right_text = ''
        if footer_icon:
            if footer_icon.mode != 'RGBA':
                footer_icon = footer_icon.convert('RGBA')
        footer_icon_copy = footer_icon
        if illustrator and illustrator != '':
            left_text = f'{self.font_manager.get_font_text("插画")} ' + illustrator
        if footer_copyright and footer_copyright != '':
            center_text = footer_copyright
        if encounter_group_number and encounter_group_number != '':
            encounter_text = encounter_group_number
        if card_number and card_number != '':
            right_text = card_number
        if self.card_type in ['故事卡', '冒险参考卡']:
            left_text = center_text
            center_text = ''
        # 添加底部信息蒙版
        if left_text != '' or center_text != '' or encounter_text != '' or right_text != '':
            if self.card_type in ['敌人卡']:
                self.paste_with_multiply_blend(
                    self.image_manager.get_image('底部信息蒙版_敌人'),
                    (0, 1000)
                )
                pass
            pass
        # 通用位置点
        card_width, card_height = self.image.size
        pos_left = (40, card_height - 28)
        pos_center = (card_width // 2, card_height - 28)
        pos_icon = (card_width - 110, card_height - 34)
        pos_right = (card_width - 80, card_height - 28)
        pos_right_encounter_group_number = (card_width - 180, card_height - 28)
        # 特殊卡牌位置点
        if self.card_type in ['密谋卡', '场景卡']:
            card_width = 1049 - 400
            if self.is_mirror:
                offset_x = 400 + 26 if self.card_type == '场景卡' else 0
            else:
                offset_x = 400 if self.card_type == '密谋卡' else 0
            pos_left = (offset_x + 40, card_height - 28)
            pos_center = (offset_x + card_width // 2, card_height - 28)
            pos_icon = (offset_x + card_width - 110, card_height - 34)
            pos_right = (offset_x + card_width - 80, card_height - 28)
            pos_right_encounter_group_number = (offset_x + card_width - 180, card_height - 28)
            pass
        if self.card_type == '调查员卡':
            card_width = 1049 - 580
            offset_x = 580
            end_x = 28
            pos_left = (offset_x, card_height - 28)
            if encounter_text:
                pos_center = (offset_x + card_width // 2, card_height - 28)
            else:
                pos_center = (offset_x + card_width // 2 + 45, card_height - 28)
            pos_icon = (offset_x + card_width - 110 + end_x, card_height - 34)
            pos_right = (offset_x + card_width - 80 + end_x, card_height - 28)
            pos_right_encounter_group_number = (offset_x + card_width - 160 + end_x, card_height - 28)
            pass
        if self.card_type == '故事卡':
            card_width = 570
            offset_x = 80
            offset_y = -44
            pos_left = (offset_x + 40, offset_y + card_height - 28)
            pos_center = (offset_x + card_width // 2, offset_y + card_height - 28)
            pos_icon = (offset_x + card_width - 110, offset_y + card_height - 34)
            pos_right = (offset_x + card_width - 80, offset_y + card_height - 28)
            pos_right_encounter_group_number = (offset_x + card_width - 180, offset_y + card_height - 28)
            font_color = (0, 0, 0)
            if footer_icon_copy:
                footer_icon_copy = self.invert_rgba_image(footer_icon_copy)
            pass
        if self.core_print:
            # Move the number and emblem as one unit so custom offsets still apply.
            dx = -9 if self.card_type == '调查员卡' else 5
            pos_icon = (pos_icon[0] + dx, pos_icon[1] - 3)
            pos_right = (pos_right[0] + dx, pos_right[1] - 3)
            pos_left = (pos_left[0], pos_left[1] - 3)
            pos_center = (pos_center[0], pos_center[1] - 3)
        if self.victory_panel:
            pos_right_encounter_group_number = (card_width - 162, card_height - 32)
            pos_icon = (card_width - 104, card_height - 37)
            pos_right = (card_width - 73, card_height - 31)
        # 开始绘制
        if left_text:
            if self.font_manager.lang in ['zh', 'zh-CHT']:
                pattern = r'([\u4e00-\u9fa5]+)'
                left_text = re.sub(pattern, r'<font name="思源黑体" addsize="-2" offset="-2">\1</font>',
                                   left_text)
            self.draw_left_text(
                position=(pos_left[0], pos_left[1]),
                text=left_text,
                font_name='收藏信息字体',
                font_size=20,
                font_color=font_color,
                opacity=opacity,
                effects=effects
            )
        if center_text:
            if self.font_manager.lang in ['zh', 'zh-CHT']:
                pattern = r'([\u4e00-\u9fa5]+)'
                center_text = re.sub(pattern, r'<font name="思源黑体" addsize="-2" offset="-3">\1</font>',
                                     center_text)
            self.draw_centered_text(
                position=(pos_center[0], pos_center[1] + 8),
                text=center_text,
                font_name='收藏信息字体',
                font_size=20,
                font_color=font_color,
                opacity=opacity,
                effects=effects
            )
        if encounter_text:
            self.draw_centered_text(
                position=(pos_right_encounter_group_number[0], pos_right_encounter_group_number[1] + 9),
                text=encounter_text,
                font_name='收藏信息字体',
                font_size=20,
                font_color=font_color,
                opacity=opacity,
                effects=effects
            )
        if footer_icon_copy:
            dx, dy, side, tx, ty = footer_geometry(footer_pack, self.card_type, self.core_print, card_number)
            if self.victory_panel and not footer_pack:
                side = 27
            pos_right = (pos_right[0] + tx, pos_right[1] + ty)
            box = (pos_icon[0] + 12 + dx - side // 2, pos_icon[1] + 15 + dy - side // 2, side, side)
            self.paste_image(
                footer_icon_copy,
                adjust_box(box, footer_icon_layout),
                'stretch'
            )
        elif footer_icon_font:
            self.draw_centered_text(
                position=(pos_icon[0], pos_icon[1] + 10),
                text=footer_icon_font,
                font_name='收藏信息字体',
                font_size=30,
                font_color=font_color,
                opacity=opacity,
                effects=effects
            )
        if right_text:
            self.draw_left_text(
                position=(pos_right[0], pos_right[1]),
                text=right_text,
                font_name='收藏信息字体',
                font_size=20,
                font_color=font_color,
                opacity=opacity,
                effects=effects
            )

    def draw_victory_points(self, position, victory_value, font_name="加粗字体", font_size=28, font_color=(0, 0, 0)):
        """
        统一的画胜利点方法
        
        Args:
            position: 位置坐标 (x, y)
            victory_value: 胜利点值，可以是整数或字符串
            font_name: 字体名称，默认"加粗字体"
            font_size: 字体大小，默认28
            font_color: 字体颜色，默认黑色
        """
        effects = None
        if self.card_type in ['大画-事件卡', '大画-支援卡', '大画-技能卡']:
            font_color = (255, 255, 255)
            effects = [
                {"type": "shadow", "size": 8, "spread": 20, "opacity": 100, "color": (3, 0, 0)},
                {"type": "stroke", "size": 2, "opacity": 100, "color": (3, 0, 0)}
            ]
        if victory_value is None:
            return
        if self.font_manager.lang not in ['zh', 'zh-CHT', 'ja']:
            position = (position[0] - 10, position[1])
        if self.font_manager.lang in ['pl'] and self.card_type in ['地点卡']:
            font_size = font_size - 6
        if self.font_manager.lang in ['pl'] and self.card_type in ['支援卡']:
            font_size = font_size - 8

        # 根据victory值的类型决定显示方式
        if isinstance(victory_value, int):
            # 如果是整数，格式化为"胜利X。"
            text = self.font_manager.get_font_text('胜利点')
            text = text.replace('<X>', str(victory_value))
        elif isinstance(victory_value, str):
            # 如果是字符串，直接使用原文
            text = victory_value
            text = text.replace('<br>', '\n')
        else:
            # 其他类型，转换为字符串处理
            text = str(victory_value)

        if '\n' in text:
            # 多行 分割换行
            lines = text.split('\n')
            x, y = position
            for line in reversed(lines):
                self.draw_centered_text(
                    position=(x, y),
                    text=line,
                    font_name=font_name,
                    font_size=font_size,
                    font_color=font_color,
                    effects=effects
                )
                y -= font_size

        else:
            self.draw_centered_text(
                position=position,
                text=text,
                font_name=font_name,
                font_size=font_size,
                font_color=font_color,
                effects=effects
            )

    def get_text_layer_metadata(self):
        """获取文字层元数据"""
        text_layer_metadata = []
        if not hasattr(self, "last_render_list"):
            return
        for item in self.last_render_list:
            if isinstance(item.obj, TextObject):
                text_layer_metadata.append({
                    "text": item.obj.text,
                    "x": item.x,
                    "y": item.y,
                    "offset_x": item.obj.offset_x,
                    "offset_y": item.obj.offset_y,
                    "font": item.obj.font_name,
                    "font_size": item.obj.font_size,
                    "height": item.obj.height,
                    "width": item.obj.width,
                    "color": item.obj.color,
                    "border_width": item.obj.border_width,
                    "border_color": item.obj.border_color,
                    "opacity": item.obj.opacity,
                    "effects": item.obj.effects,
                })
            elif isinstance(item.obj, ImageObject):
                text_layer_metadata.append({
                    "type": "image",
                    "image": item.obj.image,
                    "x": item.x,
                    "y": item.y,
                    "offset_x": item.obj.offset_x,
                    "offset_y": item.obj.offset_y,
                    "width": item.obj.width,
                    "height": item.obj.height,
                })
        return text_layer_metadata
