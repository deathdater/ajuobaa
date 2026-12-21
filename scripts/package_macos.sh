#!/usr/bin/env bash
set -euo pipefail

# Build a native Apple Silicon macOS .app bundle for Ajuobaa.
# Model weights are intentionally kept outside the .app bundle (~/.ajuobaa/models/).

if ! .venv/bin/python -c "import PyInstaller" 2>/dev/null; then
  echo "PyInstaller is not installed in .venv. Install it with:"
  echo "  .venv/bin/pip install pyinstaller"
  exit 1
fi

ICNS_PATH="assets/branding/icons/macos/Ajuobaa.icns"
if [ ! -f "$ICNS_PATH" ]; then
  .venv/bin/python scripts/build_brand_assets.py
fi

.venv/bin/pyinstaller \
  --noconfirm \
  --windowed \
  --name "Ajuobaa" \
  --osx-bundle-identifier "io.github.deathdater.ajuobaa" \
  --icon "$ICNS_PATH" \
  --add-data "models/manifest.json:models" \
  --add-data "assets/branding:assets/branding" \
  app/main.py

echo "macOS application bundle built at: dist/Ajuobaa.app"
