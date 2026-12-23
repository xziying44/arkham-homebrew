"""Card title fallback, layout and per-face overrides."""
import unittest
from tempfile import TemporaryDirectory

from Card import Card
from ResourceManager import FontManager, ImageManager
from bin.workspace_manager import WorkspaceManager


class CardTitleFonts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.font_manager = FontManager()
        cls.image_manager = ImageManager()

    def draw(self, text, title_fonts=None, *, role='标题字体', width=600, left=False):
        card = Card(739, 150, self.font_manager, self.image_manager, title_fonts=title_fonts)
        draw = card.draw_left_text if left else card.draw_centered_text
        draw((20 if left else 369, 70), text, role, 48, (0, 0, 0), max_length=width)
        return card

    def font_runs(self, card):
        return {item.obj.text: item.obj.font_name for item in card.last_render_list}

    def test_old_title_and_explicit_tags(self):
        title = '🏅毛瑟M1918式<font name="Bolton">Q7</font>·É009'
        runs = self.font_runs(self.draw(title))
        self.assertEqual(runs['w'], 'arkham-icons')
        self.assertEqual(runs['毛'], '汉仪小隶书简')
        self.assertEqual(runs['·'], '汉仪小隶书简')
        for text in ('M', '1918', 'É', '009'):
            self.assertEqual(runs[text], 'Arkhamic')
        self.assertEqual(runs['Q'], 'Bolton')
        self.assertEqual(runs['7'], 'Bolton')

    def test_overrides_are_independent_and_preserve_other_fonts(self):
        options = {'zh': '方正舒体', 'latin': 'ArnoPro-Bold.ttf', 'digit': 'Bolton'}
        title = '毛瑟M1918式·'
        default = self.draw(title)
        custom = self.draw(title, options)
        runs = self.font_runs(custom)
        self.assertEqual(runs['毛'], '方正舒体')
        self.assertEqual(runs['M'], 'ArnoPro-Bold')
        self.assertEqual(runs['1918'], 'Bolton')
        self.assertEqual(runs['·'], '汉仪小隶书简')
        self.assertEqual(default.image.tobytes(), self.draw(title).image.tobytes())
        self.assertNotEqual(default.image.tobytes(), custom.image.tobytes())
        for role in ('副标题字体', '正文字体'):
            self.assertEqual(self.draw(title, role=role).image.tobytes(),
                             self.draw(title, options, role=role).image.tobytes())

    def test_missing_glyphs_fallback_and_width_is_remeasured(self):
        title = '毛M1918' * 8
        fonts = {'zh': 'Arkhamic', 'latin': 'missing-font'}
        for left in (False, True):
            card = self.draw(title, fonts, width=220, left=left)
            runs = self.font_runs(card)
            self.assertEqual(runs['毛'], '汉仪小隶书简')
            self.assertEqual(runs['M'], 'Arkhamic')
            self.assertLess(min(item.obj.font_size for item in card.last_render_list), 32)
            bounds = card.image.getbbox()
            self.assertLessEqual(bounds[2] - bounds[0], 222)
            if left:
                self.assertAlmostEqual(bounds[0], 20, delta=3)
            else:
                self.assertAlmostEqual((bounds[0] + bounds[2]) / 2, 369, delta=3)

    def test_vertical_mixed_title_stacks_visible_ink_without_overlap(self):
        fonts = {'zh': 'NotoSerifCJKjp-Bold', 'latin': 'ArnoPro-Regular', 'digit': 'Bolton'}
        card = Card(739, 1049, self.font_manager, self.image_manager, title_fonts=fonts)
        card.draw_centered_text((98, 422), '🏅a甲1<font name="ArnoPro-Bold">Q</font>乙',
                                '标题字体', 48, (0, 0, 0), vertical=True, max_length=250)
        self.assertEqual(self.font_runs(card), {
            'w': 'arkham-icons', 'a': 'ArnoPro-Regular', '甲': 'NotoSerifCJKjp-Bold',
            '1': 'Bolton', 'Q': 'ArnoPro-Bold', '乙': 'NotoSerifCJKjp-Bold',
        })
        ink_spans = []
        for item in card.last_render_list:
            _, top, _, bottom = item.obj.font.getbbox(item.obj.text)
            ink_spans.append((item.y + top, item.y + bottom))
        self.assertTrue(all(last[1] <= next_[0] for last, next_ in zip(ink_spans, ink_spans[1:])))
        self.assertGreaterEqual(ink_spans[0][0], 422 - 125)
        self.assertLessEqual(ink_spans[-1][1], 422 + 125)

    def test_decomposed_latin_accents_render_with_the_letter(self):
        fonts = {'latin': 'ArnoPro-Regular'}
        composed = self.draw('中文 Café7', fonts)
        decomposed = self.draw('中文 Cafe\u03017', fonts)
        self.assertEqual(self.font_runs(decomposed)['Café'], 'ArnoPro-Regular')
        self.assertEqual(decomposed.image.tobytes(), composed.image.tobytes())

    def test_create_card_uses_the_same_title_configuration_in_both_seasons(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        workspace = WorkspaceManager(directory.name)
        for season in ('1.0', '2.0'):
            data = {'class': '中立', 'name': '毛瑟M1918式反坦克步枪', 'type': '支援卡',
                    'language': 'zh', 'art_version': season, 'cost': 4,
                    'body': '使用（1子弹）。', 'subtitle': '副标题M1', 'hide_footer': True}
            default = workspace.generate_card_image(data.copy())
            custom = workspace.generate_card_image(dict(data, title_fonts={'digit': 'Bolton'}))
            self.assertEqual(self.font_runs(default)['1918'], 'Arkhamic')
            self.assertEqual(self.font_runs(custom)['1918'], 'Bolton')
            self.assertEqual(default.image.crop((19, 15, 126, 122)).tobytes(),
                             custom.image.crop((19, 15, 126, 122)).tobytes())
            self.assertEqual(default.image.crop((0, 200, 739, 1049)).tobytes(),
                             custom.image.crop((0, 200, 739, 1049)).tobytes())
