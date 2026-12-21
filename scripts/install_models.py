#!/usr/bin/env python3
"""Explicit CLI installer for local Ajuobaa AI models."""

from __future__ import annotations

import argparse

from inference.model_manager import ModelManager


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Install or inspect local AI models for Ajuobaa."
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List available models in the catalogue and their local status.",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="Model ID to download and install (e.g. qwen3-0.6b-mlx-4bit).",
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Run a local offline health test after installing.",
    )
    args = parser.parse_args()

    mgr = ModelManager()
    if args.list or not args.model:
        print(f"Primary models directory: {mgr.models_dir}\n")
        for st in mgr.list_statuses():
            state = "INSTALLED" if st.installed else "NOT INSTALLED"
            print(
                f"  - {st.entry.id:24s} [{state:13s}] "
                f"{st.entry.name} (~{st.entry.estimated_disk_mb} MB disk, ~{st.entry.estimated_ram_mb} MB RAM)"
            )
        return 0

    path = mgr.install_model(args.model)
    print(f"Installed '{args.model}' to {path}")

    if args.test:
        ok, msg = mgr.health_test(args.model)
        print(f"Health test: {'PASS' if ok else 'FAIL'} — {msg}")
        mgr.unload_current()
        return 0 if ok else 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
