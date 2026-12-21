"""Non-destructive project integrity validation for SQLite metadata and drawing assets."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from pydantic import BaseModel, Field

from core.constants import (
    PROJECT_DB_FILENAME,
    PROJECT_FORMAT_VERSION,
    PROJECT_MANIFEST_FILENAME,
)
from core.schemas import DrawingData, ProjectManifest
from storage.checkpoint_manager import CheckpointManager


class ProjectIntegrityReport(BaseModel):
    """Structured health report produced before opening or diagnosing a project."""

    project_dir: str
    passed: bool
    manifest_ok: bool = False
    database_ok: bool = False
    recovery_lock_detected: bool = False
    available_checkpoints: int = 0
    missing_drawings: list[str] = Field(default_factory=list)
    corrupted_drawings: list[str] = Field(default_factory=list)
    invalid_exposures: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)


class ProjectIntegrityValidator:
    """Inspects a project directory non-destructively without modifying any files."""

    @staticmethod
    def validate_project_dir(project_dir: Path) -> ProjectIntegrityReport:
        pdir = Path(project_dir).resolve()
        errors: list[str] = []
        warnings: list[str] = []
        missing_drawings: list[str] = []
        corrupted_drawings: list[str] = []
        invalid_exposures: list[str] = []
        manifest_ok = False
        database_ok = False

        manifest_path = pdir / PROJECT_MANIFEST_FILENAME
        db_path = pdir / PROJECT_DB_FILENAME

        if not pdir.exists():
            errors.append(f"Project directory does not exist: {pdir}")
            return ProjectIntegrityReport(project_dir=str(pdir), passed=False, errors=errors)

        # 1. Manifest check
        manifest: ProjectManifest | None = None
        if not manifest_path.exists():
            errors.append(f"Missing {PROJECT_MANIFEST_FILENAME}.")
        else:
            try:
                manifest = ProjectManifest.model_validate_json(
                    manifest_path.read_text(encoding="utf-8")
                )
                manifest_ok = True
                major_cur = PROJECT_FORMAT_VERSION.split(".")[0]
                major_proj = manifest.format_version.split(".")[0]
                if major_proj != major_cur:
                    errors.append(
                        f"Unsupported project format version {manifest.format_version} "
                        f"(expected {major_cur}.x)."
                    )
            except Exception as exc:
                errors.append(f"Invalid {PROJECT_MANIFEST_FILENAME}: {exc}")

        # 2. Recovery lock & checkpoints check
        lock_info = CheckpointManager.detect_incomplete_operation(pdir)
        has_lock = lock_info is not None
        if has_lock:
            warnings.append(
                f"Interrupted operation detected ({lock_info.get('operation', 'unknown')}). "
                "A recovery checkpoint can be restored if needed."
            )
        checkpoints = CheckpointManager.list_checkpoints(pdir)

        # 3. SQLite PRAGMA integrity_check + asset reference checks
        if not db_path.exists():
            errors.append(f"Missing {PROJECT_DB_FILENAME}.")
        else:
            try:
                conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
                try:
                    cur = conn.cursor()
                    res = cur.execute("PRAGMA integrity_check").fetchone()
                    if res and res[0] == "ok":
                        database_ok = True
                    else:
                        errors.append(f"SQLite integrity_check failed: {res}")

                    # Verify scenes, drawings, and exposures
                    tables = {
                        row[0]
                        for row in cur.execute(
                            "SELECT name FROM sqlite_master WHERE type='table'"
                        ).fetchall()
                    }
                    if not {"projects", "scenes", "drawings", "exposures"}.issubset(tables):
                        errors.append("Database is missing required core metadata tables.")
                    else:
                        drawing_ids: set[str] = set()
                        for d_id, rel_path in cur.execute(
                            "SELECT id, relative_path FROM drawings"
                        ).fetchall():
                            drawing_ids.add(d_id)
                            d_file = pdir / rel_path
                            if not d_file.exists():
                                missing_drawings.append(rel_path)
                            else:
                                try:
                                    DrawingData.model_validate_json(
                                        d_file.read_text(encoding="utf-8")
                                    )
                                except Exception:
                                    corrupted_drawings.append(rel_path)

                        for scene_id, f_idx, d_id in cur.execute(
                            "SELECT scene_id, frame_index, drawing_id FROM exposures"
                        ).fetchall():
                            if d_id not in drawing_ids:
                                invalid_exposures.append(
                                    f"{scene_id}:frame_{f_idx}->{d_id}"
                                )
                finally:
                    conn.close()
            except sqlite3.Error as exc:
                errors.append(f"SQLite read error: {exc}")

        if missing_drawings:
            errors.append(f"{len(missing_drawings)} referenced drawing file(s) missing.")
        if corrupted_drawings:
            errors.append(f"{len(corrupted_drawings)} drawing file(s) failed JSON validation.")
        if invalid_exposures:
            errors.append(f"{len(invalid_exposures)} timeline exposure(s) point to unknown drawings.")

        passed = manifest_ok and database_ok and not errors
        return ProjectIntegrityReport(
            project_dir=str(pdir),
            passed=passed,
            manifest_ok=manifest_ok,
            database_ok=database_ok,
            recovery_lock_detected=has_lock,
            available_checkpoints=len(checkpoints),
            missing_drawings=missing_drawings,
            corrupted_drawings=corrupted_drawings,
            invalid_exposures=invalid_exposures,
            warnings=warnings,
            errors=errors,
        )
