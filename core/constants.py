"""Application-wide brand identity constants and defaults for Ajuobaa."""

from __future__ import annotations

from pathlib import Path

APP_NAME = "Ajuobaa"
APP_DISPLAY_TITLE = "Ajuobaa"
APP_SUBTITLE = "AI-Assisted Traditional 2D Animation Studio"
APP_TAGLINE_PRIMARY = "Bring Stories to Life."
APP_TAGLINE_SECONDARY = "Your imagination. Your drawings. Your animation."
APP_DESCRIPTION = (
    "Ajuobaa is a local-first creative animation studio that helps transform "
    "stories into editable traditional 2D animation."
)

APP_VERSION = "0.2.0"
APP_BUILD_NUMBER = "2026.12.21"
APP_BUNDLE_ID = "io.github.deathdater.ajuobaa"
APP_COPYRIGHT = "Copyright (c) 2026 @deathdater"
APP_LICENSE = "MIT License"
APP_REPOSITORY_URL = "https://github.com/deathdater/ajuobaa"

LEGACY_APP_NAME = "Offline Animation Studio"
PROJECT_FORMAT_VERSION = "1.0.0"

DEFAULT_FPS = 12
MIN_FPS = 1
MAX_FPS = 60

DEFAULT_CANVAS_WIDTH = 1280
DEFAULT_CANVAS_HEIGHT = 720
DEFAULT_BACKGROUND_COLOR = "#FFFFFF"

DEFAULT_BRUSH_SIZE = 4.0
MIN_BRUSH_SIZE = 1.0
MAX_BRUSH_SIZE = 120.0
DEFAULT_BRUSH_COLOR = "#1A1A1A"
DEFAULT_BRUSH_OPACITY = 1.0

DEFAULT_ONION_PREV_FRAMES = 2
DEFAULT_ONION_NEXT_FRAMES = 2
DEFAULT_ONION_OPACITY = 0.35
DEFAULT_ONION_PREV_COLOR = "#E05252"
DEFAULT_ONION_NEXT_COLOR = "#3B82F6"

PROJECT_MANIFEST_FILENAME = "project.json"
PROJECT_DB_FILENAME = "project.db"

PROJECT_SUBDIRS = (
    "scenes",
    "characters",
    "assets",
    "audio",
    "exports",
    "checkpoints",
    "history",
    "backups",
)

SCENE_SUBDIRS = (
    "backgrounds",
    "characters",
    "drawings",
    "frames",
    "previews",
)


def repo_root_dir() -> Path:
    return Path(__file__).resolve().parent.parent


def brand_assets_dir() -> Path:
    return repo_root_dir() / "assets" / "branding"
