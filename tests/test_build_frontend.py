import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import build_frontend


class FrontendBuildTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.enterContext(patch.object(build_frontend, "ROOT", root))
        self.enterContext(patch.dict(os.environ, {"ARKHAM_PREBUILT_FRONTEND": "1"}))
        self.run_command = self.enterContext(patch.object(subprocess, "run"))
        self.static = root / "static"
        (self.static / "assets").mkdir(parents=True)
        (self.static / "index.html").write_text(
            '<script type="module" src="/assets/main.js"></script>'
            '<link rel="stylesheet" href="/assets/main.css">',
            encoding="utf-8",
        )
        (self.static / "assets/main.js").touch()
        (self.static / "assets/main.css").touch()

    def test_prebuilt_ui_needs_no_node_installation(self):
        build_frontend.prepare_frontend()
        self.run_command.assert_not_called()

    def test_incomplete_artifact_stops_packaging(self):
        for name in ("index.html", "assets/main.js", "assets/main.css"):
            with self.subTest(name=name):
                path = self.static / name
                original = path.read_bytes()
                path.unlink()
                with self.assertRaisesRegex(SystemExit, name):
                    build_frontend.prepare_frontend()
                path.write_bytes(original)

    def test_local_build_failure_never_falls_back_to_old_files(self):
        os.environ.pop("ARKHAM_PREBUILT_FRONTEND")
        self.run_command.side_effect = [None, subprocess.CalledProcessError(1, "npm run build")]
        with patch.object(build_frontend.shutil, "which", return_value="npm"):
            with self.assertRaises(subprocess.CalledProcessError):
                build_frontend.prepare_frontend()
        install, build = self.run_command.call_args_list
        self.assertEqual(install.args[0][:2], ["npm", "ci"])
        self.assertEqual(build.args[0], ["npm", "run", "build"])
        self.assertTrue(install.kwargs["check"] and build.kwargs["check"])
