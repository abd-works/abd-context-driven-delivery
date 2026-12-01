#!/bin/bash
# Cloud environment setup: build the venv and install CDD into .claude/ and .mcp.json.
# Set the environment's Setup script to: bash <repo>/scripts/cloud-setup.sh
set -e
cd "$(dirname "$0")/.."
python3 -m venv .venv
# The names-exist check (ruff) is an extra the specs use; the code measures tools (lizard and radon) are required dependencies.
.venv/bin/pip install -q -e ".[checks]"
# Context Setup's scout_app captures pages in Chromium.
.venv/bin/python -m playwright install chromium
.venv/bin/python scripts/install.py --ide Claude
