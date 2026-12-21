"""Application support paths and non-destructive migration from legacy Offline Animation Studio."""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from pathlib import Path

from core.constants import PROJECT_MANIFEST_FILENAME
from core.logging import get_logger

logger = get_logger("core.paths")


def ajuobaa_data_dir(home: Path | None = None) -> Path:
    base = home or Path.home()
    return base / ".ajuobaa"


def legacy_data_dir(home: Path | None = None) -> Path:
    base = home or Path.home()
    return base / ".offline_animation_studio"


def default_projects_root(home: Path | None = None) -> Path:
    base = home or Path.home()
    return base / "Movies" / "Ajuobaa"


def legacy_projects_root(home: Path | None = None) -> Path:
    base = home or Path.home()
    return base / "Movies" / "OfflineAnimationStudio"


@dataclass(frozen=True)
class MigrationReport:
    migrated_config: bool
    discovered_legacy_projects: tuple[str, ...]
    preserved_legacy_models_dir: str | None
    target_data_dir: str


def ensure_app_data_migrated(home: Path | None = None) -> MigrationReport:
    """Safely migrate user preferences & discover legacy projects/models without deleting old data."""
    new_dir = ajuobaa_data_dir(home)
    old_dir = legacy_data_dir(home)
    new_dir.mkdir(parents=True, exist_ok=True)
    (new_dir / "models").mkdir(parents=True, exist_ok=True)
    (new_dir / "logs").mkdir(parents=True, exist_ok=True)

    new_cfg_path = new_dir / "config.json"
    old_cfg_path = old_dir / "config.json"
    migrated_cfg = False
    discovered_projects: list[str] = []

    # Discover any projects inside ~/Movies/OfflineAnimationStudio/ so they never disappear
    old_movies = legacy_projects_root(home)
    if old_movies.exists() and old_movies.is_dir():
        for child in sorted(old_movies.iterdir()):
            if child.is_dir() and (child / PROJECT_MANIFEST_FILENAME).exists():
                discovered_projects.append(str(child.resolve()))

    if not new_cfg_path.exists() and old_cfg_path.exists():
        try:
            raw = json.loads(old_cfg_path.read_text(encoding="utf-8"))
            recent = list(raw.get("recent_projects", []))
            for lp in discovered_projects:
                if lp not in recent:
                    recent.append(lp)
            raw["recent_projects"] = recent[:15]
            # Keep default_projects_dir pointing to ~/Movies/Ajuobaa for new projects while preserving recents
            if "OfflineAnimationStudio" in str(raw.get("default_projects_dir", "")):
                raw["default_projects_dir"] = str(default_projects_root(home))
            tmp = new_cfg_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(raw, indent=2), encoding="utf-8")
            tmp.replace(new_cfg_path)
            migrated_cfg = True
            # Keep backup copy untouched in old_dir and record migration marker
            (new_dir / "migration_from_legacy.json").write_text(
                json.dumps(
                    {
                        "legacy_dir_preserved": str(old_dir),
                        "migrated_config": True,
                        "discovered_legacy_projects": discovered_projects,
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
            logger.info("Migrated legacy configuration from %s to %s", old_cfg_path, new_cfg_path)
        except (OSError, ValueError) as exc:
            logger.warning("Legacy config migration skipped: %s", exc)
            if old_cfg_path.exists() and not new_cfg_path.exists():
                try:
                    shutil.copy2(old_cfg_path, new_cfg_path)
                    migrated_cfg = True
                except OSError:
                    pass

    old_models = old_dir / "models"
    legacy_models_str = str(old_models.resolve()) if old_models.exists() else None

    return MigrationReport(
        migrated_config=migrated_cfg,
        discovered_legacy_projects=tuple(discovered_projects),
        preserved_legacy_models_dir=legacy_models_str,
        target_data_dir=str(new_dir.resolve()),
    )
