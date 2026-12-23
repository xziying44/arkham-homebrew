import os
import tempfile
import unittest
from unittest.mock import patch

from PIL import ImageChops


class AgendaNight(unittest.TestCase):
    def test_shared_frame(self):
        with tempfile.TemporaryDirectory() as root, patch.dict(
                os.environ, ARKHAM_CONFIG_DIR=root, ARKHAM_WORKSPACE=''):
            from bin.workspace_manager import WorkspaceManager
            wm = WorkspaceManager(root)
            def render(kind='密谋卡', season='2.0', **settings):
                data = dict(type=kind, name='测试', language='zh', version='2.0',
                            body='', flavor='', serial_number='1a', art_version=season)
                data['back'] = dict(data, serial_number='1b')
                result = wm.generate_double_sided_card_image(dict(data, **settings))
                return tuple(result[k].image.convert('RGB') for k in ('front', 'back'))

            day = render()
            night = render(agenda_night=True)
            for a, b in zip(day, night):
                self.assertIsNotNone(ImageChops.difference(a, b).getbbox())
            self.assertEqual(day[0].crop((0, 0, 360, 739)), night[0].crop((0, 0, 360, 739)))
            self.assertEqual(day, render(agenda_night=False))
            self.assertEqual(render(season='1.0'), render(season='1.0', agenda_night=True))
            self.assertEqual(render('场景卡'), render('场景卡', agenda_night=True))

    def test_night_location_layers(self):
        from PIL import Image
        from bin.core_print import location_frame
        data = dict(type='地点卡', art_version='2.0', location_night=True)
        frame = Image.new('RGBA', (3, 197), (198, 163, 95, 176))
        paper = location_frame(frame, data)
        strip = location_frame(frame, data, strip=True)
        self.assertEqual(paper.getpixel((0, 0)), strip.getpixel((0, 0)))
        self.assertNotEqual(paper.getpixel((0, 190)), strip.getpixel((0, 190)))
        self.assertEqual(paper.getchannel('A'), frame.getchannel('A'))
        self.assertIs(frame, location_frame(frame, dict(data, art_version='1.0')))
        self.assertIs(frame, location_frame(frame, dict(data, location_night=False)))
