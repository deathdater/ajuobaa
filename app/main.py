"""CLI entry point: `python -m app.main` or `ajuobaa`."""

from __future__ import annotations

import argparse
from pathlib import Path

from app.application import run_application
from core.constants import APP_NAME, APP_SUBTITLE


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ajuobaa",
        description=f"{APP_NAME} — {APP_SUBTITLE}",
    )
    parser.add_argument(
        "--project",
        type=Path,
        default=None,
        help="Optional path to an existing project directory to open on launch.",
    )
    args, qt_args = parser.parse_known_args(argv)
    return run_application(argv=["ajuobaa", *qt_args], project_dir=args.project)


if __name__ == "__main__":
    raise SystemExit(main())
