#!/bin/sh
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd -P)
local_deps="$root/output/卡图自动避框验收/.deps"
python_cmd="${PYTHON:-python3}"
if [ -z "${PYTHON:-}" ] && [ -x "$root/.venv/bin/python" ]; then
  python_cmd="$root/.venv/bin/python"
fi
if ! "$python_cmd" -c 'import cv2, numpy, PIL' 2>/dev/null && [ -d "$local_deps" ]; then
  export PYTHONPATH="$local_deps${PYTHONPATH:+:$PYTHONPATH}"
fi
exec "$python_cmd" "$root/bin/auto_crop_illustration.py" "$@"
