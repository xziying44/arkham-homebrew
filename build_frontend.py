"""Build the Vue UI for Flask, or validate the artifact supplied by CI."""

import os
from pathlib import Path
import re
import shutil
import subprocess


ROOT = Path(__file__).resolve().parent


def prepare_frontend():
    if os.environ.get("ARKHAM_PREBUILT_FRONTEND") != "1":
        npm = shutil.which("npm")
        if not npm:
            raise SystemExit("Building the frontend requires Node.js 24 and npm.")
        frontend = ROOT / "arkham-app"
        subprocess.run([npm, "ci", "--include=dev"], cwd=frontend, check=True)
        subprocess.run([npm, "run", "build"], cwd=frontend, check=True)

    static = ROOT / "static"
    index = static / "index.html"
    if not index.is_file():
        raise SystemExit("Missing frontend build: static/index.html")
    assets = re.findall(r'(?:src|href)="/(assets/[^"]+)"', index.read_text(encoding="utf-8"))
    if not any(path.endswith(".js") for path in assets):
        raise SystemExit("Missing frontend entry script in static/index.html")
    for path in assets:
        if not (static / path).is_file():
            raise SystemExit(f"Missing frontend asset: static/{path}")


if __name__ == "__main__":
    prepare_frontend()
