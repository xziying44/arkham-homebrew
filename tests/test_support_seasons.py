"""Season-specific asset geometry, including unversioned projects."""
import os
import tempfile
import unittest
from unittest.mock import patch

from bin import core_print


class SupportSeasons(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        env = patch.dict(os.environ, ARKHAM_CONFIG_DIR=tmp.name, ARKHAM_WORKSPACE='')
        env.start()
        cls.addClassCleanup(env.stop)
        from bin.workspace_manager import WorkspaceManager
        cls.workspace = WorkspaceManager(tmp.name)

    def render(self, **fields):
        data = {'class': '中立', 'name': '校对', 'type': '支援卡', 'language': 'zh',
                'version': '2.0', 'body': '', 'flavor': '', 'hide_footer': True}
        return self.workspace.generate_card_image({**data, **fields}).image

    def test_codex_letter_and_soft_breaks(self):
        for season in ('1.0', '2.0'):
            def sample(space):
                return self.render(art_version=season, body='(<抄本>' + space + 'E)。').tobytes()
            self.assertEqual(sample(' ') == sample(''), season == '2.0')
        proof = dict(art_version='2.0', support_print_lines='甲|乙')
        self.assertNotEqual(self.render(**proof, body='甲乙').tobytes(),
                            self.render(art_version='2.0', body='甲乙').tobytes())
        self.assertEqual(self.render(**proof, body='编辑后').tobytes(),
                         self.render(art_version='2.0', body='编辑后').tobytes())

    def test_native_frames_are_not_changed_in_cache(self):
        for faction, sub in [('中立', '副标题'), ('守护者', ''), ('弱点', '副标题')]:
            with self.subTest(faction=faction):
                fields = {'class': faction, 'subtitle': sub}
                if faction == '弱点':
                    fields['weakness_type'] = '基础弱点'
                legacy = self.render(**fields, art_version='1.0')
                modern = self.render(**fields, art_version='2.0')
                area = (240, 860, 500, 1000)
                self.assertNotEqual(legacy.crop(area).tobytes(), modern.crop(area).tobytes())
                self.assertEqual(legacy.tobytes(), self.render(**fields).tobytes())
                core = self.render(**fields, art_version='2.0', print_profile='core_2026')
                self.assertEqual(modern.crop(area).tobytes(), core.crop(area).tobytes())

    def test_slots_and_text(self):
        from Card import Card
        for season, origin in [('1.0', (603, 900)), ('2.0', (612, 895))]:
            with patch.object(Card, 'paste_image') as paste:
                self.render(art_version=season, slots='盟友', slots2='手部')
                self.assertEqual([call.args[1] for call in paste.call_args_list[-2:]],
                                 [origin, (origin[0] - 105, origin[1])])
        self.assertIn((715, 956), core_print.support_text_box({}))
        self.assertIn((493, 925), core_print.support_text_box(
            {'slots': '盟友', 'slots2': '手部', 'health': 3}))

    def test_reward_toggle_and_versions(self):
        def coin(**kwargs):
            return self.render(cost=3, level=3, **kwargs).crop((19, 15, 126, 122)).tobytes()

        standard = coin(art_version='2.0')
        gold = coin(art_version='2.0', reward_card=True)
        self.assertNotEqual(standard, gold)
        self.assertEqual(coin(art_version='2.0', body='奖励。\n正文'), gold)
        self.assertEqual(coin(art_version='2.0', body='Reward.\nText'), gold)
        self.assertEqual(coin(art_version='2.0', body='奖励。', reward_card=False), standard)
        self.assertEqual(coin(art_version='2.0', body='获得奖励。'), standard)
        self.assertEqual(coin(art_version='1.0', reward_card=True), coin(art_version='1.0'))
        self.assertEqual(coin(reward_card=True), coin())
        self.assertEqual(coin(art_version='2.0'), standard)

    def test_gold_pips_are_independent_of_cost(self):
        def render(cost, level):
            return self.render(art_version='2.0', reward_card=True, cost=cost, level=level)

        pips = [(32, 84), (50, 101), (72, 108), (94, 101), (112, 84)]
        for level in range(6):
            image = render(3, level).convert('L')
            self.assertEqual([image.getpixel(p) > 210 for p in pips],
                             [i < level for i in range(5)])
        faces = [render(cost, 3) for cost in (-2, -1, 0, 1, 2, 3, 4, 5)]
        self.assertEqual(len({im.crop((52, 37, 92, 86)).tobytes() for im in faces}), len(faces))
