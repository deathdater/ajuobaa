#!/usr/bin/env python3
"""Verify macOS Apple Silicon environment and dependencies for Ajuobaa."""

from __future__ import annotations

import importlib
import importlib.util
import platform
import shutil
import sys
from pathlib import Path


REQUIRED_MODULES = [
    "PySide6",
    "PIL",
    "numpy",
    "pydantic",
    "sqlalchemy",
    "alembic",
    "psutil",
]

OPTIONAL_MODULES = [
    "pytest",
    "pytestqt",
    "cv2",
    "mlx",
    "mlx_lm",
]


def main() -> int:
    print("=== Ajuobaa Environment Verification ===")
    print(f"Python:   {sys.version.split()[0]} ({sys.executable})")
    print(f"Platform: {platform.system()} {platform.release()} ({platform.machine()})")

    ok = True
    if sys.version_info < (3, 11) or sys.version_info >= (3, 12):
        print("[WARN] Recommended Python version is 3.11.x")

    if platform.system() == "Darwin" and platform.machine() != "arm64":
        print("[WARN] Expected Apple Silicon arm64 architecture")

    print("\n--- Required Python Packages ---")
    for mod in REQUIRED_MODULES:
        try:
            m = importlib.import_module(mod)
            ver = getattr(m, "__version__", "installed")
            print(f"  [OK]   {mod}: {ver}")
        except Exception as exc:
            print(f"  [FAIL] {mod}: {exc}")
            ok = False

    print("\n--- Optional Python Packages ---")
    for mod in OPTIONAL_MODULES:
        spec = importlib.util.find_spec(mod)
        if spec is not None:
            print(f"  [OK]   {mod}: installed")
        else:
            print(f"  [MISS] {mod}: not installed")

    print("\n--- System Tools ---")
    ffmpeg_path = shutil.which("ffmpeg") or (
        "/opt/homebrew/bin/ffmpeg" if Path("/opt/homebrew/bin/ffmpeg").exists() else None
    )
    if ffmpeg_path:
        print(f"  [OK]   ffmpeg: {ffmpeg_path}")
    else:
        print("  [FAIL] ffmpeg: not found in PATH or /opt/homebrew/bin/ffmpeg")
        ok = False

    print("\nResult:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
