"""Workspace translation parsing, prompt and retry safety."""
import json
from tempfile import TemporaryDirectory
import sqlite3
import unittest
from unittest.mock import patch

from bin import workspace_ai


CFG = {'provider': 'cloud', 'baseUrl': 'https://example.test/v1',
       'model': 'test-model', 'instructions': ''}


def reply(content, tokens=7):
    if not isinstance(content, str):
        content = json.dumps(content, ensure_ascii=False)
    return {'choices': [{'message': {'content': content}}],
            'usage': {'total_tokens': tokens}}


def fields(*texts):
    return [(text, 'title', {}) for text in texts]


class WorkspaceAITests(unittest.TestCase):
    def complete(self, content, texts, calls=None):
        """Run complete() against a fake service and capture request bodies."""
        bodies = []

        def fake(cfg, body):
            bodies.append(body)
            if calls:
                return calls(len(bodies), body)
            return content

        with patch.object(workspace_ai, 'call', side_effect=fake):
            values, tokens = workspace_ai.complete(CFG, 'en', 'zh', fields(*texts))
        self.tokens = tokens
        return values, bodies

    def test_plain_array_reply(self):
        values, bodies = self.complete(reply(['你好', '世界']), ['Hello', 'World'])
        self.assertEqual(values, ['你好', '世界'])
        self.assertEqual(self.tokens, 7)
        system = bodies[0]['messages'][0]['content']
        self.assertIn('不得合并、拆分、增删或调换', system)
        self.assertIn('本次输入共 2 项，必须返回 2 项。', system)
        self.assertEqual(bodies[0]['messages'][1]['content'], '["Hello","World"]')
        self.assertNotIn('thinking', bodies[0])

    def test_deepseek_disables_thinking_by_default(self):
        with patch.object(workspace_ai, 'call', return_value=reply(['你好'])) as call:
            values, _ = workspace_ai.complete(
                {**CFG, 'baseUrl': 'https://api.deepseek.com/v1'}, 'en', 'zh', fields('Hello'))
        self.assertEqual(values, ['你好'])
        self.assertEqual(call.call_args.args[1]['thinking'], {'type': 'disabled'})

    def test_reasoning_truncation_gets_a_larger_budget(self):
        def fake(cfg, body):
            if body['max_tokens'] < 8192:
                return {'choices': [{'message': {'content': '',
                                                 'reasoning_content': '正在思考' * 50},
                                     'finish_reason': 'length'}],
                        'usage': {'total_tokens': 50}}
            return reply(['你好'])

        with patch.object(workspace_ai, 'call', side_effect=fake) as call:
            values, tokens = workspace_ai.complete(CFG, 'en', 'zh', fields('Hello'))
        self.assertEqual(values, ['你好'])
        self.assertEqual(tokens, 57)
        self.assertGreaterEqual(call.call_args_list[-1].args[1]['max_tokens'], 8192)

    def test_code_fence_and_prose_are_ignored(self):
        content = '好的，以下是译文：\n```json\n["你好", "世界"]\n```\n请查收。'
        values, _ = self.complete(reply(content), ['Hello', 'World'])
        self.assertEqual(values, ['你好', '世界'])

    def test_numeric_object_map_is_aligned_by_index(self):
        content = '{"1": "世界", "0": "你好"}'
        values, _ = self.complete(reply(content), ['Hello', 'World'])
        self.assertEqual(values, ['你好', '世界'])

    def test_short_batch_is_split_and_retried(self):
        def fake(number, body):
            texts = json.loads(body['messages'][1]['content'])
            self.assertIn(f'本次输入共 {len(texts)} 项', body['messages'][0]['content'])
            if len(texts) > 2:
                return reply(['无法对齐'])

            return reply([f'译文:{text}' for text in texts])

        values, bodies = self.complete(None, ['A', 'B', 'C', 'D'], fake)
        self.assertEqual(values, ['译文:A', '译文:B', '译文:C', '译文:D'])
        counts = [len(json.loads(body['messages'][1]['content'])) for body in bodies]
        self.assertEqual(counts, [4, 2, 2])
        self.assertEqual(self.tokens, 21)

    def test_single_item_retries_once_with_reminder(self):
        def fake(number, body):
            if number == 1:
                return reply('这不是 JSON')
            self.assertIn('上一次回复不是可用的单条 JSON 字符串数组', body['messages'][0]['content'])
            return reply(['你好'])

        values, bodies = self.complete(None, ['Hello'], fake)
        self.assertEqual(values, ['你好'])
        self.assertEqual(len(bodies), 2)

    def test_persistent_mismatch_fails_without_writing(self):
        with patch.object(workspace_ai, 'call', return_value=reply([])) as call:
            with self.assertRaises(ValueError) as raised:
                workspace_ai.complete(CFG, 'en', 'zh', fields('Hello', 'World'))
        message = str(raised.exception)
        self.assertIn('模型没有返回等长的 JSON 译文数组。', message)
        self.assertIn('已自动拆分重试仍未成功。未写入。', message)
        self.assertGreater(call.call_count, 1)

    def test_changed_markup_stops_and_reports_specific_reason(self):
        with patch.object(workspace_ai, 'call',
                          return_value=reply(['造成 3 点伤害。'])) as call:
            with self.assertRaises(ValueError) as raised:
                workspace_ai.complete(CFG, 'en', 'zh', fields('[action] Deal 2 damage.'))
        self.assertIn('图标、数值、标签或换行发生变化', str(raised.exception))
        self.assertEqual(call.call_count, 2)

    def test_failed_translation_does_not_populate_cache(self):
        with TemporaryDirectory() as root, TemporaryDirectory() as workspace:
            client = workspace_ai.WorkspaceAI(root, workspace)
            client.directory.mkdir(parents=True)
            with patch.object(client, 'active', return_value=CFG):
                with patch.object(workspace_ai, 'complete', side_effect=ValueError('失败')):
                    with self.assertRaises(ValueError):
                        client.translate({'source': 'en', 'target': 'zh',
                                          'fields': [{'text': 'Hello', 'role': 'title'}]})
            db = sqlite3.connect(client.directory / 'cache.sqlite3')
            try:
                self.assertEqual(db.execute('SELECT COUNT(*) FROM translations').fetchone()[0], 0)
            finally:
                db.close()


if __name__ == '__main__':
    unittest.main()
