"""Independent acceptance fixtures for template-bounded illustration crops."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]


def illustration_fixture():
    """Paint a small off-center object and give the frame deceptive high contrast."""
    height, width = 360, 640
    y, x = np.mgrid[:height, :width]
    safe = ((x - 320) / 292) ** 2 + ((y - 177) / 151) ** 2 < 1
    badge = (x - 320) ** 2 + (y - 280) ** 2 <= 49**2
    thin_frame = (x >= 539) & (x <= 542)
    safe &= ~(badge | thin_frame)
    image = np.full((height, width, 3), (56, 66, 76), dtype=np.uint8)
    image[~safe] = (255, 223, 27)
    image[(~safe) & ((x + y) % 6 < 3)] = (26, 10, 12)
    # A red lantern with a metal handle, rectangular body and a bright core.
    image[139:151, 157:183] = (195, 116, 46)
    image[146:164, 155:163] = (195, 116, 46)
    image[146:164, 177:185] = (195, 116, 46)
    image[161:212, 145:195] = (155, 36, 29)
    image[172:201, 157:183] = (248, 182, 73)
    image[181:191, 165:175] = (255, 239, 169)
    return image, safe, (170, 186)


class SubjectAcceptance(unittest.TestCase):
    def select(self, image, safe, aspect=16 / 9):
        from bin.illustration_crop.subject import select

        return select(image, safe, ROOT, aspect=aspect)

    def assert_safe_box(self, result, safe, aspect, *, allow_adaptive=False):
        self.assertIn('focus', result)
        self.assertIn('method', result)
        self.assertIn('faces', result)
        x, y, width, height = map(int, result['box'])
        self.assertGreater(width, 0)
        self.assertGreater(height, 0)
        self.assertGreaterEqual(min(x, y), 0)
        self.assertLessEqual(x + width, safe.shape[1])
        self.assertLessEqual(y + height, safe.shape[0])
        self.assertTrue(safe[y:y + height, x:x + width].all())
        # Integer pixel rounding may contribute at most one pixel of width.
        if not allow_adaptive or "自适应比例" not in result["method"]:
            self.assertLessEqual(abs(width - height * aspect), max(1, aspect))
        return x, y, width, height

    def test_curved_window_badge_and_thin_edge_keep_lantern(self):
        image, safe, (object_x, object_y) = illustration_fixture()
        aspect = 16 / 9
        result = self.select(image, safe, aspect)
        x, y, width, height = self.assert_safe_box(
            result, safe, aspect, allow_adaptive=True
        )
        focus_x, focus_y = result["focus"]
        self.assertLess(abs(focus_x - object_x), 30)
        self.assertLess(abs(focus_y - object_y), 30)
        self.assertLessEqual(x + width * 0.15, object_x)
        self.assertGreaterEqual(x + width * 0.85, object_x)
        self.assertLessEqual(y + height * 0.15, object_y)
        self.assertGreaterEqual(y + height * 0.85, object_y)

    def test_shifted_and_scaled_window_excludes_its_frame(self):
        from PIL import Image

        image, safe, _ = illustration_fixture()
        shift_x, shift_y = 44, 27
        width, height = 480, 270
        shifted_image = np.full((360, 640, 3), 244, dtype=np.uint8)
        shifted_safe = np.zeros((360, 640), dtype=bool)
        insert = np.s_[shift_y:shift_y + height, shift_x:shift_x + width]
        shifted_image[insert] = np.asarray(
            Image.fromarray(image).resize((width, height), Image.Resampling.NEAREST)
        )
        shifted_safe[insert] = np.asarray(
            Image.fromarray(safe).resize((width, height), Image.Resampling.NEAREST)
        )
        self.assert_safe_box(self.select(shifted_image, shifted_safe), shifted_safe, 16 / 9,
                             allow_adaptive=True)

    def test_spacious_window_preserves_requested_ratio(self):
        image, _, _ = illustration_fixture()
        image[image[:, :, 1] == 223] = (56, 66, 76)
        image[image[:, :, 1] == 10] = (56, 66, 76)
        safe = np.ones(image.shape[:2], dtype=bool)
        self.assert_safe_box(self.select(image, safe, 4 / 3), safe, 4 / 3)

    def test_missing_art_is_rejected(self):
        image = np.full((160, 280, 3), 135, dtype=np.uint8)
        with self.assertRaises(ValueError):
            self.select(image, np.zeros(image.shape[:2], dtype=bool))

    def test_no_rectangular_safe_area_is_rejected(self):
        image = np.full((160, 280, 3), 135, dtype=np.uint8)
        safe = np.zeros(image.shape[:2], dtype=bool)
        safe[::4, ::4] = True
        with self.assertRaises(ValueError):
            self.select(image, safe)


def registration_fixture():
    image, safe, _ = illustration_fixture()
    frame = Image.fromarray(np.dstack((image, (~safe).astype(np.uint8) * 255)))
    draw = ImageDraw.Draw(frame)
    rng = np.random.default_rng(412)
    for left, top in ((12, 11), (12, 286), (502, 10), (502, 286)):
        for offset in range(0, 105, 5):
            ink = tuple(int(v) for v in rng.integers(4, 253, 3))
            width = int(rng.integers(1, 5))
            draw.line((left + offset, top, left + offset + 20, top + 54),
                      fill=(*ink, 255), width=width)
    frame = np.asarray(frame)
    safe = frame[:, :, 3] == 0
    scan = np.where(safe[:, :, None], image, frame[:, :, :3])
    shift_x, shift_y = 19, 11
    size = (602, 339)
    moved = np.full_like(image, 246)
    true_safe = np.zeros(safe.shape, dtype=bool)
    region = np.s_[shift_y:shift_y + size[1], shift_x:shift_x + size[0]]
    moved[region] = np.asarray(Image.fromarray(scan).resize(size, Image.Resampling.NEAREST))
    true_safe[region] = np.asarray(Image.fromarray(safe).resize(size, Image.Resampling.NEAREST))
    return {'name': 'curved printed template', 'frame': frame, 'mask': safe}, moved, true_safe


class AlignmentAcceptance(unittest.TestCase):
    def test_registered_mask_stays_inside_known_shifted_scaled_window(self):
        from bin.illustration_crop.align import register

        candidate, scan, true_safe = registration_fixture()
        result = register(candidate, scan)
        self.assertFalse((result.mask & ~true_safe).any())
        self.assertGreater(result.mask.sum(), 0.8 * true_safe.sum())

    def test_mismatched_template_is_rejected(self):
        from bin.illustration_crop.align import register

        candidate, scan, _ = registration_fixture()
        wrong = candidate['frame'].copy()
        wrong[:, :, :3] = np.random.default_rng(778).integers(
            0, 256, size=wrong.shape[:2] + (3,), dtype=np.uint8
        )
        with self.assertRaises(ValueError):
            register({**candidate, 'frame': wrong}, scan)


class CommandAcceptance(unittest.TestCase):
    def test_batch_exports_only_safe_crop_and_records_rejections(self):
        image, safe, _ = illustration_fixture()
        candidate, scan, _ = registration_fixture()
        wrong = candidate['frame'].copy()
        wrong[:, :, :3] = np.random.default_rng(778).integers(
            0, 256, size=wrong.shape[:2] + (3,), dtype=np.uint8
        )
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            Image.fromarray(image).save(folder / 'art.png')
            Image.fromarray(scan).save(folder / 'shifted.png')
            Image.fromarray(safe.astype(np.uint8) * 255).save(folder / 'safe.png')
            Image.fromarray(np.zeros(safe.shape, dtype=np.uint8)).save(folder / 'empty.png')
            Image.fromarray(wrong).save(folder / 'wrong.png')
            rows = [
                {'id': 'safe', 'source': 'art.png', 'mask': 'safe.png'},
                {'id': 'empty', 'source': 'art.png', 'mask': 'empty.png'},
                {'id': 'wrong', 'source': 'shifted.png', 'template': 'wrong.png'},
            ]
            manifest = folder / 'jobs.jsonl'
            manifest.write_text(''.join(json.dumps(row) + '\n' for row in rows), encoding='utf8')
            results = folder / 'out'
            completed = subprocess.run(
                [sys.executable, str(ROOT / 'bin/auto_crop_illustration.py'),
                 '--manifest', str(manifest), '--output', str(results)],
                cwd=folder, capture_output=True, text=True, timeout=45,
            )
            self.assertIn(completed.returncode, (0, 1), completed.stderr)
            records = [json.loads(line) for line in
                       (results / '坐标.jsonl').read_text(encoding='utf8').splitlines()]
            self.assertEqual([row['status'] for row in records], ['ready', 'review', 'review'])
            self.assertEqual(len(list((results / '净插画').glob('*.png'))), 1)
            self.assertTrue(all((results / row['overlay']).is_file() for row in records))
            x, y, width, height = records[0]['box']
            self.assertTrue(safe[y:y + height, x:x + width].all())
            with Image.open(results / records[0]['crop']) as output:
                np.testing.assert_array_equal(np.asarray(output), image[y:y + height, x:x + width])


if __name__ == '__main__':
    unittest.main()
