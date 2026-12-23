"""Run from the project root with python -m unittest discover -s tests."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch


class ContentPackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        config = tempfile.TemporaryDirectory()
        cls.addClassCleanup(config.cleanup)
        env = patch.dict(os.environ, ARKHAM_CONFIG_DIR=config.name, ARKHAM_WORKSPACE='')
        env.start()
        cls.addClassCleanup(env.stop)
        import server
        cls.server = server

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.workspace = self.server.WorkspaceManager(tmp.name)
        current = patch.object(self.server, 'current_workspace', self.workspace)
        current.start()
        self.addCleanup(current.stop)
        self.folder = self.root / 'ContentPackage'
        self.folder.mkdir()
        self.path = self.folder / '原包.pack'
        self.pack = {
            'meta': {'name': '改过显示名', 'slug': 'qa', 'description': '卡牌/a.card'},
            'cards': [{'filename': '卡牌/a.card', 'layout': {'quantity': 2, 'card_number': '11'},
                       'front_url': 'file:///front.png', 'back_url': 'file:///back.png'}],
        }
        self.path.write_text(json.dumps(self.pack), encoding='utf-8')
        (self.root / '卡牌').mkdir()
        self.card = self.root / '卡牌/a.card'
        self.card.write_text(json.dumps({'name': '回归测试', 'type': '事件卡', 'class': '守护者',
                                         'version': '2.0', 'back': {'type': '玩家卡背'}}), encoding='utf-8')

    def create(self, name, content):
        with self.server.app.test_client() as client:
            return client.post('/api/create-file', json={
                'name': name, 'parent_path': 'ContentPackage', 'content': content,
            }).get_json()['code']

    def test_duplicate_preserves_exact_bytes_and_edit_still_works(self):
        original = self.path.read_bytes()
        self.assertEqual(self.create(self.path.name, '{}'), 3021)
        self.assertEqual(self.path.read_bytes(), original)
        self.assertTrue(self.workspace.save_file_content('ContentPackage/原包.pack', '{"cards":[]}'))
        self.assertEqual(json.loads(self.path.read_bytes()), {'cards': []})

    def test_concurrent_create_has_one_winner(self):
        values = [json.dumps({'meta': {'name': str(i)}}) for i in range(8)]
        with ThreadPoolExecutor(max_workers=8) as pool:
            codes = list(pool.map(lambda v: self.create('新包.PACK', v), values))
        self.assertCountEqual(codes, [0] + [3021] * 7)
        self.assertEqual((self.folder / '新包.PACK').read_bytes(), values[codes.index(0)].encode())

    def test_card_and_folder_rename_preserve_layout_and_other_strings(self):
        other = self.folder / '另一包.pack'
        other.write_bytes(self.path.read_bytes())
        self.assertTrue(self.workspace.rename_item('卡牌/a.card', 'b.card'))
        self.assertTrue(self.workspace.rename_item('卡牌', '新目录'))
        self.pack['cards'][0]['filename'] = '新目录/b.card'
        for path in (self.path, other):
            self.assertEqual(json.loads(path.read_bytes()), self.pack)

    def test_failed_pack_update_restores_files(self):
        other = self.folder / '另一包.pack'
        original = self.path.read_bytes()
        other.write_bytes(original)
        replace = os.replace
        calls = 0

        def fail_second(src, dst):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise PermissionError('测试写入失败')
            replace(src, dst)

        with patch('bin.workspace_manager.os.replace', fail_second):
            self.assertFalse(self.workspace.rename_item('卡牌/a.card', 'b.card'))
        self.assertTrue(self.card.exists())
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(other.read_bytes(), original)

    def manager(self):
        from bin.content_package_manager import ContentPackageManager
        return ContentPackageManager(self.pack, self.workspace, 'ContentPackage/原包.pack')

    def test_missing_source_cannot_replace_exports(self):
        self.pack['cards'].append({'filename': 'missing.card', 'layout': {'quantity': 2}})
        output = self.folder / 'previous.json'
        pdf = self.folder / 'previous.pdf'
        for path in (output, pdf):
            path.write_bytes(b'old')
        results = [self.manager().export_to_arkhamdb(str(output)),
                   self.manager().export_to_pnp({}, pdf.name)]
        for result in results:
            self.assertFalse(result['success'])
            self.assertIn('missing.card', result['error'])
        for path in (output, pdf):
            self.assertEqual(path.read_bytes(), b'old')

    def test_conversion_error_preserves_previous_json(self):
        output = self.folder / 'previous.json'
        output.write_bytes(b'old')
        with patch('bin.content_package_manager.Card2ArkhamDBConverter.convert',
                   side_effect=ValueError('转换失败')):
            result = self.manager().export_to_arkhamdb(str(output))
        self.assertFalse(result['success'])
        self.assertIn('转换失败', result['error'])
        self.assertEqual(output.read_bytes(), b'old')

    def test_tts_rejects_incomplete_entry_and_counts_copies(self):
        result = self.manager().export_to_tts()
        self.assertTrue(result['success'], result)
        self.assertEqual(result['copies'], 2)
        for side in ('front_url', 'back_url'):
            with self.subTest(side=side):
                self.pack['cards'] = [self.pack['cards'][0], {'filename': 'b.card',
                    'front_url': 'front', 'back_url': 'back', side: ' '}]
                result = self.manager().export_to_tts()
                self.assertFalse(result['success'])
                self.assertIn('b.card', result['error'])

    def test_checker_uses_package_number(self):
        self.card.write_text(json.dumps({'type': '调查员', 'name': '测试',
                                         'back': {'card_back': {'size': 30}}}), encoding='utf-8')
        out = self.folder / 'export.json'
        out.write_text(json.dumps({'data': {'cards': [{'code': ':qa:011',
            'deck_requirements': 'size:30, random:subtype:basicweakness'}]}}), encoding='utf-8')
        result = subprocess.run([sys.executable, 'bin/check_export_consistency.py',
                                 self.root, self.path.relative_to(self.root), out],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_event_faces_match_in_both_seasons(self):
        data = json.loads(self.card.read_bytes())
        for season in ('1.0', '2.0'):
            data['art_version'] = data['back']['art_version'] = season
            faces = self.workspace.generate_double_sided_card_image(data)
            for side in ('front', 'back'):
                self.assertEqual(faces[side].image.size, (739, 1049), (season, side))
