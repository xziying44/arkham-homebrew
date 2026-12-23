"""Unit and cross-repo interop tests for ARKPACK1 (.pack) MOD content pack export."""
import base64
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from bin.mod_pack_exporter import is_arkpack1_file, pack_arkpack1, verify_arkpack1


_PROJECTS_DIR = Path(__file__).resolve().parents[2]
_CORE_TOOL = _PROJECTS_DIR / "ArkhamCore" / "tools" / "mod-assets.mjs"
_DESKTOP_LOADER = _PROJECTS_DIR / "ArkhamDesktop" / "local-asset-packs.mjs"


def _png_bytes(color=(120, 40, 200, 255), size=(64, 64)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGBA", size, color).save(buf, format="PNG")
    return buf.getvalue()


def _png_data_url(color=(120, 40, 200, 255), size=(64, 64)) -> str:
    return "data:image/png;base64," + base64.b64encode(_png_bytes(color, size)).decode("ascii")


class ModPackExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        config = tempfile.TemporaryDirectory()
        cls.addClassCleanup(config.cleanup)
        env = patch.dict(os.environ, ARKHAM_CONFIG_DIR=config.name, ARKHAM_WORKSPACE="")
        env.start()
        cls.addClassCleanup(env.stop)
        import server
        cls.server = server

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addClassCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.workspace = self.server.WorkspaceManager(tmp.name)
        current = patch.object(self.server, "current_workspace", self.workspace)
        current.start()
        self.addCleanup(current.stop)
        (self.root / "ContentPackage").mkdir()
        (self.root / "cards").mkdir()
        (self.root / "encounter_groups").mkdir()
        icon_file = self.root / "encounter_groups" / "dark-mist.png"
        icon_file.write_bytes(_png_bytes((20, 120, 200, 255), (48, 48)))

    def _write_card(self, rel: str, data: dict):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def _write_pack_json(self, name: str, data: dict) -> str:
        rel = f"ContentPackage/{name}"
        (self.root / rel).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return rel

    def test_pack_rejects_forbidden_prefixes_and_corrupted_crc(self):
        out = self.root / "bad.pack"
        with self.assertRaises(ValueError):
            pack_arkpack1(
                out,
                {"schema": 1, "id": "bad", "version": "1.0.0", "kind": "investigator", "mount": "homebrew/bad"},
                {"boxes/01.png": _png_bytes()},
            )
        good = self.root / "good.pack"
        pack_arkpack1(
            good,
            {"schema": 1, "id": "good", "version": "1.0.0", "kind": "investigator", "mount": "homebrew/good"},
            {"cards/001.png": _png_bytes(), "icons/badge.svg": (b"<svg xmlns='http://www.w3.org/2000/svg'>" + b"<rect/>" * 20 + b"</svg>")},
        )
        self.assertTrue(is_arkpack1_file(good))
        verified = verify_arkpack1(good)
        self.assertEqual(verified["files"], 2)
        tampered = bytearray(good.read_bytes())
        tampered[20] ^= 0xFF
        bad_crc = self.root / "bad-crc.pack"
        bad_crc.write_bytes(tampered)
        with self.assertRaises(ValueError):
            verify_arkpack1(bad_crc)

    def test_export_investigator_story_and_mixed_with_node_interop(self):
        # Write 1 investigator card + 1 encounter card
        self._write_card("cards/inv.card", {
            "name": "测试调查员",
            "type": "调查员",
            "class": "守护者",
            "version": "2.0",
            "card_number": "1",
            "back": {"type": "玩家卡背"},
        })
        self._write_card("cards/enc.card", {
            "name": "黑雾诡计",
            "type": "诡计卡",
            "class": "弱点",
            "version": "2.0",
            "card_number": "2",
            "encounter_group": "黑雾",
            "encounter_group_number": "1",
            "back": {"type": "遭遇卡背"},
        })
        icon_rel = "encounter_groups/dark-mist.png"
        pack_rel = self._write_pack_json("mixed.pack", {
            "meta": {
                "code": "uuid-mixed",
                "slug": "qa-mixed",
                "name": "QA Mixed",
                "description": "test",
                "author": "qa",
                "language": "zh",
                "types": ["investigators", "campaign"],
                "status": "final",
                "layout": {"footer_icon_path": icon_rel},
            },
            "banner_base64": _png_data_url((200, 100, 20, 255), (120, 80)),
            "encounter_sets": [
                {"code": "dark_mist", "name": "黑雾", "relative_path": icon_rel},
            ],
            "cards": [
                {"filename": "cards/inv.card", "layout": {"card_number": "1", "build_code": ":qa-mixed:001"}},
                {"filename": "cards/enc.card", "layout": {"card_number": "2", "build_code": ":qa-mixed:002"}},
            ],
        })

        # 1. Missing cover rejected for non-variant story pack
        no_cover_rel = self._write_pack_json("nocover.pack", {
            "meta": {"code": "u2", "slug": "qa-nocover", "name": "NoCover", "language": "zh", "types": ["campaign"]},
            "banner_base64": "",
            "encounter_sets": [{"code": "dark_mist", "name": "黑雾", "relative_path": icon_rel}],
            "cards": [{"filename": "cards/enc.card", "layout": {"card_number": "1", "build_code": ":qa-nocover:001"}}],
        })
        res_fail = self.workspace.export_content_package_to_mod_pack(no_cover_rel, kind="story", story_kind="campaign")
        self.assertFalse(res_fail["success"])
        self.assertIn("封面", res_fail["error"])

        # 2. Variant story pack succeeds without cover
        res_var = self.workspace.export_content_package_to_mod_pack(no_cover_rel, kind="story", story_kind="variant")
        self.assertTrue(res_var["success"], res_var)
        self.assertEqual(res_var["packs"][0]["storyKind"], "variant")

        # 3. Mixed pack via Flask API splits into story + investigator and syncs to grouped dir
        sync_dir = self.root / "desktop-mod-assets"
        sync_dir.mkdir()
        with self.server.app.test_client() as client:
            resp = client.post("/api/content-package/export-mod-pack", json={
                "package_path": pack_rel,
                "kind": "auto",
                "story_kind": "campaign",
                "version": "1.2.3",
                "sync_mod_assets_dir": str(sync_dir),
                "mod_group": "homebrew packs",
            })
        self.assertEqual(resp.status_code, 200, resp.get_data(as_text=True))
        payload = resp.get_json()["data"]
        self.assertEqual(len(payload["packs"]), 2)
        self.assertEqual({p["kind"] for p in payload["packs"]}, {"story", "investigator"})
        self.assertEqual(len(payload["synced_paths"]), 2)
        for sp in payload["synced_paths"]:
            self.assertTrue(Path(sp).is_file())
            self.assertTrue(is_arkpack1_file(sp))

        # Workspace scanner must skip binary ARKPACK1 archives
        self.assertEqual(self.workspace.find_packages_for_card("cards/inv.card")[0]["slug"], "qa-mixed")

        # 4. Cross-repo Node.js interop check against ArkhamCore & ArkhamDesktop
        if _CORE_TOOL.is_file() and _DESKTOP_LOADER.is_file():
            js = f"""
import assert from 'node:assert/strict';
import {{ verifyAssetPack }} from {json.dumps(_CORE_TOOL.as_uri())};
import {{ createLocalAssetPacks }} from {json.dumps(_DESKTOP_LOADER.as_uri())};
const synced = {json.dumps(payload['synced_paths'])};
for (const p of synced) {{
  const v = verifyAssetPack(p);
  assert.equal(v.format, 'pack');
  assert.ok(v.files >= 2);
}}
const loader = createLocalAssetPacks([{json.dumps(str(sync_dir))}]);
assert.equal(loader.packs.length, 2);
assert.ok(loader.packs.every(p => p.format === 'pack' && p.group === 'homebrew packs'));
assert.ok(loader.resolve('/img/arkham/homebrew/qa-mixed/cards/001.avif'));
assert.ok(loader.resolve('/img/arkham/homebrew/qa-mixed/portraits/001.jpg'));
assert.ok(loader.resolve('/img/arkham/homebrew/qa-mixed/covers/qa-mixed.png'));
assert.ok(loader.resolve('/img/arkham/homebrew/qa-mixed/encounter-sets/dark-mist.png'));
assert.equal(loader.resolve('/img/arkham/homebrew/qa-mixed/icons/000.png'), undefined);
assert.ok(loader.resolve('/img/arkham/homebrew/qa-mixed/icons/qa-mixed.png'));
console.log('NODE_INTEROP_OK');
"""
            proc = subprocess.run(["node", "--input-type=module", "-e", js], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("NODE_INTEROP_OK", proc.stdout)

    def test_export_customization_mini_key_and_large_art_cards(self):
        self._write_card("cards/lighter.card", {
            "name": "狠活打火机",
            "type": "大画-支援卡",
            "class": "流浪者",
            "version": "2.0",
            "card_number": "1",
            "cost": 1,
            "tts_config": {"version": "v2", "script_id": "LIGHTER1"},
            "back": {"type": "玩家卡背"},
        })
        self._write_card("cards/lighter-custom.card", {
            "name": "狠活打火机-升级卡",
            "type": "定制卡",
            "class": "流浪者",
            "version": "2.0",
            "card_number": "2",
            "body": "□ 1点经验。<fullname>增燃。效果增强。",
            "tts_config": {"version": "v2", "custom": {"bind": {"path": "cards/lighter.card"}}},
            "back": {"type": "定制卡背"},
        })
        self._write_card("cards/unbound-custom.card", {
            "name": "独立定制表",
            "type": "定制卡",
            "class": "中立",
            "version": "2.0",
            "card_number": "3",
            "body": "□ 1点经验。示例。",
            "back": {"type": "定制卡背"},
        })
        self._write_card("cards/mini.card", {
            "name": "迷你调查员",
            "type": "调查员小卡",
            "class": "守护者",
            "version": "2.0",
            "card_number": "4",
            "back": {"type": "玩家卡背"},
        })
        self._write_card("cards/key.card", {
            "name": "黑曜石密钥",
            "type": "密钥卡",
            "class": "中立",
            "version": "2.0",
            "card_number": "5",
            "body": "永久。绑定(狠活打火机)。",
            "footer_icon_path": "qa_icon.png",
            "back": {"type": "玩家卡背"},
        })
        self._write_card("cards/inv-base.card", {
            "name": "<独特>测试员",
            "type": "调查员",
            "class": "守护者",
            "version": "2.0",
            "card_number": "6",
            "attribute": [3, 3, 3, 3],
            "health": 7,
            "sanity": 7,
            "footer_icon_path": "qa_icon.png",
            "back": {"type": "调查员背面", "card_back": {"size": 30}},
        })
        self._write_card("cards/inv-parallel.card", {
            "name": "<独特>测试员",
            "type": "调查员",
            "class": "守护者",
            "subtype": "平行",
            "version": "2.0",
            "card_number": "7",
            "attribute": [4, 2, 4, 2],
            "health": 7,
            "sanity": 7,
            "footer_icon_path": "qa_icon.png",
            "back": {"type": "调查员背面", "card_back": {"size": 30}},
        })
        icon_file = self.root / "qa_icon.png"
        Image.new("RGBA", (32, 32), (10, 20, 30, 255)).save(icon_file, format="PNG")
        banner_file = self.root / ".banner" / "banner.jpg"
        banner_file.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (64, 36), (40, 60, 80)).save(banner_file, format="JPEG")
        pack_rel = self._write_pack_json("special.pack", {
            "meta": {
                "code": "uuid-special",
                "slug": "qa-special",
                "name": "QA Special",
                "language": "zh",
                "banner_url": "http://localhost:5000/api/image-host/steam/.banner/banner.jpg",
                "types": ["player_cards", "investigators"],
            },
            "cards": [
                {"filename": "cards/lighter.card", "layout": {"card_number": "1", "build_code": ":qa-special:001"}},
                {"filename": "cards/lighter-custom.card", "layout": {"card_number": "2", "build_code": ":qa-special:002"}},
                {"filename": "cards/unbound-custom.card", "layout": {"card_number": "3", "build_code": ":qa-special:003"}},
                {"filename": "cards/mini.card", "layout": {"card_number": "4", "build_code": ":qa-special:004m"}},
                {"filename": "cards/key.card", "layout": {"card_number": "5", "build_code": ":qa-special:005"}},
                {"filename": "cards/inv-base.card", "layout": {"card_number": "6", "build_code": ":qa-special:006"}},
                {"filename": "cards/inv-parallel.card", "layout": {"card_number": "7", "build_code": ":qa-special:007"}},
            ],
        })
        res = self.workspace.export_content_package_to_mod_pack(pack_rel, kind="investigator", version="1.0.0")
        self.assertTrue(res["success"], res)
        cards_json = json.loads((Path(res["core_dir"]) / "cards.json").read_text("utf-8"))
        by_code = {c["code"]: c for c in cards_json}
        self.assertIn(":qa-special:001", by_code)
        self.assertIn("狠活打火机增燃", by_code[":qa-special:001"].get("customization_text", ""))
        self.assertNotIn("<fullname>", by_code[":qa-special:001"].get("customization_text", ""))
        self.assertEqual(by_code[":qa-special:005"]["type_code"], "key")
        self.assertTrue(by_code[":qa-special:005"].get("permanent"))
        self.assertEqual(by_code[":qa-special:005"].get("bonded_to"), "狠活打火机")
        self.assertEqual(by_code[":qa-special:007"].get("alternate_of"), ":qa-special:006")
        self.assertIs(by_code[":qa-special:007"].get("alt_art_investigator"), False)
        self.assertIn("平行", by_code[":qa-special:007"].get("keywords") or [])
        for row in cards_json:
            for url_key in ("image_url", "thumbnail_url", "back_image_url", "back_thumbnail_url"):
                self.assertNotIn(url_key, row)
        self.assertNotIn(":qa-special:002", by_code)
        self.assertNotIn(":qa-special:003", by_code)
        self.assertNotIn(":qa-special:004m", by_code)

        # Verify ArkhamCore + ArkhamDesktop accept the archive and expose canonical paths
        if _CORE_TOOL.is_file() and _DESKTOP_LOADER.is_file():
            js = f"""
import assert from 'node:assert/strict';
import {{ verifyAssetPack }} from {json.dumps(_CORE_TOOL.as_uri())};
import {{ createLocalAssetPacks }} from {json.dumps(_DESKTOP_LOADER.as_uri())};
const packPath = {json.dumps(res['packs'][0]['path'])};
assert.equal(verifyAssetPack(packPath).kind, 'investigator');
const loader = createLocalAssetPacks([{json.dumps(res['output_dir'])}]);
assert.ok(loader.resolve('/img/arkham/homebrew/qa-special/cards/001.avif'));
assert.ok(loader.resolve('/img/arkham/homebrew/qa-special/customizations/001.avif'));
assert.equal(loader.resolve('/img/arkham/homebrew/qa-special/customizations/002.avif'), undefined);
assert.ok(loader.resolve('/img/arkham/homebrew/qa-special/customizations/003.avif'));
assert.ok(loader.resolve('/img/arkham/homebrew/qa-special/mini-cards/004m.jpg'));
assert.ok(loader.resolve('/img/arkham/homebrew/qa-special/cards/005.avif'));
assert.ok(loader.resolve('/img/arkham/homebrew/qa-special/icons/qa-special.png'));
assert.equal(loader.resolve('/img/arkham/homebrew/qa-special/icons/000.png'), undefined);
assert.ok(loader.resolve('/img/arkham/homebrew/qa-special/covers/qa-special.jpg'));
assert.ok(loader.resolve('/img/arkham/homebrew/qa-special/portraits/006.jpg'));
assert.ok(loader.resolve('/img/arkham/homebrew/qa-special/portraits/006b.jpg'));
console.log('SPECIAL_INTEROP_OK');
"""
            proc = subprocess.run(["node", "--input-type=module", "-e", js], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertIn("SPECIAL_INTEROP_OK", proc.stdout)
