"""Season-specific location frames and six connection markers."""
import os
import tempfile
import unittest
from unittest.mock import patch


class LocationSeasons(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        env = patch.dict(os.environ, ARKHAM_CONFIG_DIR=tmp.name, ARKHAM_WORKSPACE='')
        env.start()
        cls.addClassCleanup(env.stop)
        from bin.workspace_manager import WorkspaceManager
        cls.workspace = WorkspaceManager(tmp.name)

    def render(self, side, **kwargs):
        data = dict(type='地点卡', name='地点', version='2.0', location_type=side,
                    body='', flavor='', language='zh')
        return self.workspace.generate_card_image(dict(data, **kwargs)).image

    def test_editable_photo_proof(self):
        plan = dict(kind='地点卡', style='early', body='甲|乙', flavor='')
        def face(body, season='2.0', **kwargs):
            return self.render('已揭示', art_version=season, body=body, **kwargs).tobytes()
        self.assertNotEqual(face('甲乙'), face('甲乙', photo_layout=plan))
        self.assertEqual(face('改字'), face('改字', photo_layout=plan))
        self.assertEqual(face('甲乙','1.0'), face('甲乙','1.0', photo_layout=plan))

    def test_victory_panel(self):
        def strip(version='2.0', value=1, links=1, panel=True):
            im = self.render('已揭示', art_version=version, victory=value,
                             location_link=['蓝三角'] * links, victory_panel=panel)
            return im.crop((0, 920, 739, 1010)).tobytes()
        self.assertNotEqual(strip(), strip(panel=False))
        self.assertNotEqual(strip(), strip(value=2))
        self.assertNotEqual(strip(), strip(links=2))
        self.assertNotEqual(strip(links=6), strip(links=6, panel=False))
        self.assertNotEqual(strip(links=6), strip(links=5))
        auto = self.render('已揭示', art_version='2.0', victory=1, location_link=['蓝三角'])
        self.assertEqual(strip(), auto.crop((0, 920, 739, 1010)).tobytes())
        from Card import Card
        with patch.object(Card, 'paste_image') as paste:
            strip(links=6)
            self.assertEqual([call.args[1] for call in paste.call_args_list[-6:]],
                             [(32 + 82*i, 934, 69, 69) for i in range(6)])
        self.assertEqual(strip('1.0'), strip('1.0', panel=False))

    def test_victory_caption_and_rim(self):
        from PIL import ImageChops
        im = self.render('已揭示', art_version='2.0', victory=1).convert('RGB')
        frame = self.workspace.image_manager.get_image('location-card-victory-links-2.0').convert('RGB')
        # The inner rules are at 950 and 985. Compare ink, not font metrics.
        base = frame.crop((580, 99, 710, 133))
        ink = ImageChops.difference(im.crop((580, 951, 710, 985)), base).getbbox()
        self.assertIsNotNone(ink)
        self.assertAlmostEqual(ink[2] - ink[0], 95, delta=2)
        self.assertAlmostEqual(ink[3] - ink[1], 31, delta=2)
        self.assertLessEqual(abs(ink[1] + ink[3] - 34), 2)
        # Follow the dark outer rim from the last socket to the top of the plaque.
        last = 0
        for x in range(530, 586):
            y = next(i for i in range(64, 97) if frame.getpixel((x, i))[0] < 95)
            if last:
                self.assertLessEqual(abs(y - last), 2)
            last = y

    def test_season_and_legacy_frames(self):
        for side, key in [('未揭示', 'unrevealed'), ('已揭示', 'revealed')]:
            with self.subTest(side=side):
                original = self.workspace.image_manager.get_image('location-card-' + key)
                strip = self.workspace.image_manager.get_image(f'location-card-{key}-links-2.0')
                area = (0, 852, 739, 1016)
                old = original.crop(area).tobytes()
                new = strip.crop((0, 0, 739, 164)).tobytes()
                self.assertNotEqual(old, new)
                for season in ['2.0', '1.0', None]:
                    args = {'art_version': season} if season else {}
                    im = self.render(side, **args)
                    self.assertEqual(im.size, (739, 1049))
                    self.assertTrue(im.crop(area).tobytes() == (new if season == '2.0' else old))

    def test_six_connections(self):
        from Card import Card
        for version, points in [('1.0', [(129, 932), (211, 917), (293, 910), (375, 910),
                                         (457, 917), (539, 932)]),
                                ('2.0', [(130 + 82*i, 934) for i in range(6)])]:
            with patch.object(Card, 'paste_image') as paste:
                self.render('未揭示', art_version=version, location_link=['蓝三角']*6)
                self.assertEqual([call.args[1][:2] for call in paste.call_args_list[-6:]], points)

    def test_special_frame_colours(self):
        for side, variant, options in [
            ('已揭示', 'revealed-half-virtual', dict(virtual='半')),
            ('已揭示', 'revealed-virtual', dict(virtual=True)),
            ('未揭示', 'unrevealed-virtual', dict(virtual=True)),
            ('已揭示', 'revealed-enemy', dict(enemy_health='3')),
            ('已揭示', 'revealed', dict(subtitle='副标题')),
        ]:
            with self.subTest(variant=variant):
                im = self.render(side, art_version='2.0', **options)
                strip = self.workspace.image_manager.get_image(f'location-card-{variant}-links-2.0')
                self.assertTrue(im.crop((0, 920, 739, 1016)).tobytes() ==
                                strip.crop((0, 68, 739, 164)).tobytes())
