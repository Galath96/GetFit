#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if command -v uv >/dev/null 2>&1; then
    uv sync --frozen --no-dev
else
    python3.12 -m venv .venv
    .venv/bin/python -m pip install --require-hashes -r requirements.txt
fi
.venv/bin/python -m scripts.init_db
.venv/bin/python -m scripts.start
