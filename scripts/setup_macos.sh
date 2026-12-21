#!/usr/bin/env bash
set -euo pipefail

# Setup script for Ajuobaa on macOS Apple Silicon (Python 3.11)
PYTHON_BIN="${PYTHON_BIN:-/Library/Frameworks/Python.framework/Versions/3.11/bin/python3.11}"

if [ ! -x "$PYTHON_BIN" ]; then
  echo "Error: Python 3.11 not found at $PYTHON_BIN"
  exit 1
fi

if [ ! -d ".venv" ]; then
  "$PYTHON_BIN" -m venv .venv
fi

# Clean macOS AppleDouble files that can break site.py / importlib.metadata on exFAT volumes
find .venv -name '._*' -delete 2>/dev/null || true

.venv/bin/pip install -e ".[dev]"
find .venv -name '._*' -delete 2>/dev/null || true

.venv/bin/python scripts/verify_environment.py
