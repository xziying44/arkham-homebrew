"""Real workshop renders for the Season 1 frame selector."""
import os
import tempfile
import unittest
from unittest.mock import patch


class SeasonOneFrames(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.folder.cleanup)
        with patch.dict(os.environ, ARKHAM_CONFIG_DIR=cls.folder.name, ARKHAM_WORKSPACE=''):
            from bin.workspace_manager import WorkspaceManager
            cls.wm = WorkspaceManager(cls.folder.name)

    def render(self, kind, style='', season='1.0', **options):
        data = dict(type=kind, language='zh', version='2.0', art_version=season,
                    name='测试', body='测试效果。', flavor='', traits=['怪物'],
                    s1_variant=style, serial_number='1a', threshold='3',
                    enemy_health='5', attack='3', evade='2', enemy_damage=1, enemy_damage_horror=1)
        card = self.wm.generate_card_image(dict(data, **options))
        self.assertIsNotNone(card, (kind, style, season))
        return card.image.convert('RGB')

    def test_factions_and_seasons(self):
        for kind in ['敌人卡', '诡计卡', '密谋卡', '密谋卡-大画']:
            with self.subTest(kind=kind):
                renders = [self.render(kind, v) for v in ('', 'blue', 'red', 'green')]
                self.assertEqual(len({hash(im.tobytes()) for im in renders}), 4)
                self.assertEqual(self.render(kind, 'blue', '2.0'), self.render(kind, '', '2.0'))

    def test_wide_numbers_and_illustration(self):
        for kind, variant, field in [('敌人卡', 'wide_enemy', 'enemy_health'), ('密谋卡-大画', 'hotel', 'threshold')]:
            a = self.render(kind, variant)
            self.assertEqual(a.size, (1049, 739))
            self.assertNotEqual(a, self.render(kind, variant, **{field: '7'}))
            self.assertNotEqual(a, self.render(kind, variant, body='另一种效果。'))
            self.assertEqual(self.render(kind, variant, '2.0'), self.render(kind, '', '2.0'))

    def test_inverted_enemy_keeps_art_slot_and_editable_statistics(self):
        import base64
        import io
        from PIL import Image

        picture = Image.new('RGB', (739, 500), (36, 104, 123))
        payload = io.BytesIO()
        picture.save(payload, format='PNG')
        art = 'data:image/png;base64,' + base64.b64encode(payload.getvalue()).decode('ascii')
        card_type = '敌人卡'
        variant = 'inverted_enemy'
        fields = {'picture_base64': art, 'encounter_group': 'sample', 'card_number': '203a'}
        result = self.render(card_type, variant, **fields)
        self.assertEqual(result.size, (739, 1049))
        self.assertEqual(result.getpixel((370, 120)), (36, 104, 123))
        for field, value, region in (
            ('attack', 'X', (470, 860, 535, 945)),
            ('enemy_health', '-', (335, 850, 402, 950)),
            ('evade', 'X', (195, 860, 263, 945)),
            ('enemy_damage', 3, (145, 425, 310, 510)),
            ('enemy_damage_horror', 3, (437, 425, 599, 510)),
        ):
            with self.subTest(field=field):
                changed = self.render(card_type, variant, **dict(fields, **{field: value}))
                self.assertNotEqual(result.crop(region), changed.crop(region))
        with_victory = self.render(card_type, variant, victory=2, **fields)
        self.assertNotEqual(result.crop((290, 800, 452, 858)), with_victory.crop((290, 800, 452, 858)))
        self.assertEqual(self.render(card_type, variant, '2.0', **fields),
                         self.render(card_type, '', '2.0', **fields))

    def test_agenda_reverse(self):
        backs = [self.render('密谋卡', v, is_back=True) for v in ('', 'blue', 'green', 'red', 'blob')]
        self.assertEqual(len({hash(im.tobytes()) for im in backs}), 5)
        self.assertEqual(self.render('密谋卡'), self.render('密谋卡', 'blob'))

    def test_story_faction_frames_and_traits(self):
        variants = ('', 'guardian', 'seeker', 'rogue', 'mystic', 'survivor')
        renders = [self.render('故事卡', v) for v in variants]
        self.assertEqual(len({hash(im.tobytes()) for im in renders}), 6)
        self.assertEqual(self.render('故事卡', 'guardian', '2.0'), self.render('故事卡', '', '2.0'))
        no_trait = self.render('故事卡', 'guardian', traits=[])
        with_trait = self.render('故事卡', 'guardian', traits=['同盟'])
        self.assertNotEqual(no_trait.tobytes(), with_trait.tobytes())

    def test_faction_encounter_asset_header(self):
        for faction in ('守护者', '探求者', '流浪者', '潜修者', '生存者'):
            with self.subTest(faction=faction):
                base = self.render('支援卡', '', '1.0', **{'class': faction, 'encounter_group': '', 'traits': []})
                gala = self.render('支援卡', '', '1.0', **{'class': faction, 'encounter_group': 'the_midwinter_gala', 'traits': []})
                variant_only = self.render('支援卡', 'story_asset', '1.0', **{'class': faction, 'encounter_group': '', 'traits': []})
                self.assertNotEqual(base.crop((540, 0, 739, 120)).tobytes(), gala.crop((540, 0, 739, 120)).tobytes())
                self.assertEqual(gala.crop((540, 0, 739, 120)).tobytes(), variant_only.crop((540, 0, 739, 120)).tobytes())
                base_s2 = self.render('支援卡', '', '2.0', **{'class': faction, 'encounter_group': '', 'traits': []})
                gala_s2 = self.render('支援卡', '', '2.0', **{'class': faction, 'encounter_group': 'the_midwinter_gala', 'traits': []})
                self.assertEqual(base_s2.tobytes(), gala_s2.tobytes())

    def test_gala_encounter_icon_layout_and_template_store(self):
        from bin.card_icons import _printed_encounter_layout
        from bin.card_templates import TemplateStore

        self.assertEqual(_printed_encounter_layout('the_midwinter_gala', {'type': '诡计卡'}),
                         {'scale': 86, 'x': 5, 'y': 3})
        self.assertEqual(_printed_encounter_layout('the_midwinter_gala', {'type': '故事卡'}),
                         {'scale': 88, 'x': -4, 'y': -2})
        self.assertEqual(_printed_encounter_layout('the_midwinter_gala', {'type': '密谋卡', 'is_back': True}),
                         {'scale': 86, 'x': 1, 'y': 1})
        self.assertEqual(_printed_encounter_layout('the_midwinter_gala', {'type': '密谋卡', 'is_back': False}),
                         {'scale': 84, 'x': -2, 'y': -2})
        self.assertEqual(_printed_encounter_layout('the_midwinter_gala', {
            'type': '支援卡', 'class': '守护者', 'art_version': '1.0'}),
            {'scale': 96, 'x': 2, 'y': 2})

        store = TemplateStore(self.folder.name)
        saved = store.save({
            'name': '仲冬舞会测试故事卡',
            'card': {
                'type': '故事卡', 'version': '2.0', 'art_version': '1.0',
                's1_variant': 'guardian', 'traits': ['同盟'], 'language': 'zh',
                'back': {'type': '故事卡', 'art_version': '1.0', 'is_back': True,
                         's1_variant': 'guardian', 'traits': ['敌对'], 'language': 'zh'},
            },
        })
        loaded = store.read(saved['id'])
        self.assertEqual(loaded['card']['s1_variant'], 'guardian')
        self.assertEqual(loaded['card']['traits'], ['同盟'])
        self.assertEqual(loaded['card']['back']['traits'], ['敌对'])
