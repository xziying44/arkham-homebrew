"""Portable investigator back ordering and source-preserving ArkhamDB import."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


class InvestigatorBackSectionOrder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        env = patch.dict(os.environ, ARKHAM_CONFIG_DIR=tmp.name, ARKHAM_WORKSPACE='')
        env.start()
        cls.addClassCleanup(env.stop)
        from bin.workspace_manager import WorkspaceManager
        cls.manager_class = WorkspaceManager
        cls.workspace = WorkspaceManager(tmp.name)

    def test_missing_order_preserves_original_default(self):
        builder = self.workspace.creator.build_investigators_card_back_test
        sections = {'size': 31, 'option': ['选项甲', '选项乙'],
                    'requirement': '需求文字', 'other': '<b>额外选择</b>：多行甲\n多行乙'}
        legacy = builder(sections, end_requirement=False)
        expected = (
            '【牌库卡牌张数】：31。\n【牌库构筑选项】：选项甲，选项乙。\n'
            '【牌库构筑需求】(不计入卡牌张数)：需求文字\n<b>额外选择</b>：多行甲\n多行乙\n'
        )
        self.assertEqual(legacy, expected)
        self.assertEqual(builder({**sections, 'section_order': 'other'}, end_requirement=False), expected)

    def test_invalid_repeated_and_missing_section_keys(self):
        builder = self.workspace.creator.build_investigators_card_back_test
        output = builder({
            'size': 31, 'option': ['  ', ''], 'requirement': ' ', 'other': '<i>额外</i>\n第二行',
            'story': '传记', 'section_order': ['other', {}, 'story', 'other', 'not-real'],
        })
        self.assertEqual(output, '<i>额外</i>\n第二行\n【牌库卡牌张数】：31。\n')

    def test_reopen_renders_adjusted_order_and_keeps_story_last(self):
        data = {
            'type': '调查员背面', 'class': '守护者', 'name': '排序测试', 'subtitle': '测试', 'body': '',
            'art_version': '1.0', 'language': 'zh', 'hide_footer': True,
            'card_back': {
                'size': 31, 'option': '选项段', 'requirement': '需求段',
                'other': '<b>选择段</b>：保留富文本。\n选择第二行。',
                'story': '传记甲\n传记乙', 'section_order': ['story', 'size', 'other', 'option', 'requirement'],
            },
        }
        project = self.root / 'investigator.card'
        project.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        saved = json.loads(project.read_text(encoding='utf-8'))
        workspace = self.manager_class(str(self.root))
        rendered = workspace.generate_card_image(saved)
        self.assertIsNotNone(rendered)
        expected = ['牌库卡牌张数', '选择段', '选择第二行', '牌库构筑选项', '牌库构筑需求', '传记甲', '传记乙']
        text = ''.join(item['text'] for item in rendered.get_text_layer_metadata())
        self.assertEqual([text.index(part) for part in expected], sorted(text.index(part) for part in expected))
        self.assertEqual(saved, data)
        self.assertEqual(workspace.generate_card_image(saved).image.tobytes(), rendered.image.tobytes())
        old = workspace.generate_card_image({**data, 'card_back': {
            key: value for key, value in data['card_back'].items() if key != 'section_order'
        }})
        self.assertNotEqual(old.image.tobytes(), rendered.image.tobytes())

    def test_generic_import_preserves_bilingual_source_order(self):
        from localizer.card_import import make_card

        fixtures = (
            ('<b>牌库卡牌张数：</b>30。\n[[特性]]<b>选择：</b>选择一个特性。\n'
             '继续说明选择。\n<b>牌库构建选项：</b>守卫者卡牌。\n中立卡牌。\n'
             '<b>牌库构建需求</b>(不计入卡牌张数)：随机弱点。\n签名卡牌。',
             '选择', '中立卡牌。', '签名卡牌。', '继续说明选择。'),
            ('<b>Deck Size</b>: 30.\n<b>Secondary Class Choice</b>: Choose Guardian.\n'
             'The choice applies during setup.\n<b>Deckbuilding Options</b>: Guardian cards.\n'
             'Neutral cards.\n<b>Deckbuilding Requirements</b> (does not count toward deck size): random weakness.\n'
             'Signature cards.', 'Secondary Class Choice', 'Neutral cards.', 'Signature cards.',
             'The choice applies during setup.'),
        )
        for text, marker, more_options, more_requirements, more_other in fixtures:
            with self.subTest(marker=marker):
                language = 'zh' if marker == '选择' else 'en'
                name = '测试调查员' if language == 'zh' else 'Test Investigator'
                card = make_card({
                    'code': 'example', 'name': name, 'faction_code': 'guardian', 'type_code': 'investigator',
                    'back_text': text, 'back_flavor': '传记' if language == 'zh' else 'Biography',
                    'skill_willpower': 3, 'skill_intellect': 3, 'skill_combat': 3, 'skill_agility': 3,
                }, {}, language, 'investigator', 'guardian')
                back = card['back']['card_back']
                self.assertEqual(back['section_order'], ['size', 'other', 'option', 'requirement'])
                self.assertIn(marker, back['other'])
                self.assertIn('\n' + more_other, back['other'])
                self.assertIn('\n' + more_options, back['option'])
                self.assertIn('\n' + more_requirements, back['requirement'])
                self.assertNotIn(more_options, back['other'])

    def test_default_order_with_trailing_custom_heading_and_options_continuation(self):
        from bin.novella_cards import _split_deck
        sections = _split_deck({
            'other': '【Deck Size】: 35.\n【Deckbuilding Options】: Survivor cards.\n'
                     'Neutral cards.\n【Deckbuilding Requirements】: one weakness.\n'
                     '【Additional Setup】:\nChoose your opening hand.',
        }, english=True)
        self.assertNotIn('section_order', sections)
        self.assertEqual(sections['option'], 'Survivor cards.\nNeutral cards.')
        self.assertEqual(sections['other'], '【Additional Setup】:\nChoose your opening hand.')

    def test_disjoint_custom_blocks_keep_original_order(self):
        from bin.novella_cards import _split_deck
        source = (
            '【Deck Size】: 35.\n【First Choice】: one.\n【Deckbuilding Options】: cards.\n'
            '【Additional Setup】: two.\n【Deckbuilding Requirements】: weakness.'
        )
        self.assertEqual(_split_deck({'other': source}, english=True), {'story': '', 'other': source})


if __name__ == '__main__':
    unittest.main()
