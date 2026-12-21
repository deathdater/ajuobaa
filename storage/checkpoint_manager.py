"""Project checkpointing and crash-recovery lock management."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from pydantic import BaseModel, Field

from core.constants import PROJECT_DB_FILENAME, PROJECT_MANIFEST_FILENAME
from core.exceptions import StorageError
from core.logging import get_logger
from core.schemas import new_id, utc_now_iso
from storage.project_manager import ProjectManager, StudioProject, atomic_write_text

logger = get_logger("storage.checkpoint_manager")

LOCK_FILENAME = ".active_operation.lock"


class CheckpointMetadata(BaseModel):
    id: str = Field(default_factory=lambda: new_id("chk"))
    project_id: str
    label: str
    workflow_state: str
    frame_count: int
    created_at: str = Field(default_factory=utc_now_iso)


class CheckpointManager:
    """Creates restorable project snapshots and tracks interrupted operations."""

    @staticmethod
    def _checkpoints_dir(project_dir: Path) -> Path:
        return project_dir / "checkpoints"

    @classmethod
    def save_checkpoint(
        cls,
        project: StudioProject,
        label: str = "Manual Checkpoint",
    ) -> CheckpointMetadata:
        ProjectManager.save_project(project, operation_type="checkpoint_save")
        meta = CheckpointMetadata(
            project_id=project.manifest.id,
            label=label,
            workflow_state=project.workflow_state.value,
            frame_count=len(project.active_scene.exposures),
        )
        chk_dir = cls._checkpoints_dir(project.root_dir) / meta.id
        chk_dir.mkdir(parents=True, exist_ok=True)

        for fname in (PROJECT_MANIFEST_FILENAME, PROJECT_DB_FILENAME, "story.json"):
            src = project.root_dir / fname
            if src.exists():
                shutil.copy2(src, chk_dir / fname)

        for sub in ("scenes", "characters"):
            src_sub = project.root_dir / sub
            if src_sub.exists():
                shutil.copytree(src_sub, chk_dir / sub, dirs_exist_ok=True)

        atomic_write_text(chk_dir / "checkpoint.json", meta.model_dump_json(indent=2))
        logger.info(
            "Saved checkpoint %s ('%s')",
            meta.id,
            label,
            extra={"project_id": project.manifest.id, "status": "ok"},
        )
        return meta

    @classmethod
    def list_checkpoints(cls, project_dir: Path) -> list[CheckpointMetadata]:
        cdir = cls._checkpoints_dir(project_dir)
        if not cdir.exists():
            return []
        items: list[CheckpointMetadata] = []
        for meta_path in cdir.glob("*/checkpoint.json"):
            try:
                items.append(
                    CheckpointMetadata.model_validate_json(
                        meta_path.read_text(encoding="utf-8")
                    )
                )
            except Exception:
                continue
        items.sort(key=lambda m: m.created_at, reverse=True)
        return items

    @classmethod
    def restore_checkpoint(cls, project_dir: Path, checkpoint_id: str) -> StudioProject:
        chk_dir = cls._checkpoints_dir(project_dir) / checkpoint_id
        if not chk_dir.exists() or not (chk_dir / "checkpoint.json").exists():
            raise StorageError(f"Checkpoint '{checkpoint_id}' not found in {project_dir}")

        for fname in (PROJECT_MANIFEST_FILENAME, PROJECT_DB_FILENAME, "story.json"):
            src = chk_dir / fname
            dst = project_dir / fname
            if src.exists():
                shutil.copy2(src, dst)

        for sub in ("scenes", "characters"):
            src_sub = chk_dir / sub
            dst_sub = project_dir / sub
            if src_sub.exists():
                if dst_sub.exists():
                    shutil.rmtree(dst_sub)
                shutil.copytree(src_sub, dst_sub)

        cls.clear_operation_lock(project_dir)
        restored = ProjectManager.open_project(project_dir)
        logger.info(
            "Restored checkpoint %s for project '%s'",
            checkpoint_id,
            restored.manifest.name,
            extra={"project_id": restored.manifest.id, "status": "ok"},
        )
        return restored

    @classmethod
    def mark_operation_started(cls, project_dir: Path, operation_name: str) -> Path:
        lock_path = project_dir / LOCK_FILENAME
        payload = {"operation": operation_name, "started_at": utc_now_iso()}
        atomic_write_text(lock_path, json.dumps(payload, indent=2))
        return lock_path

    @classmethod
    def clear_operation_lock(cls, project_dir: Path) -> None:
        lock_path = project_dir / LOCK_FILENAME
        if lock_path.exists():
            lock_path.unlink(missing_ok=True)

    @classmethod
    def detect_incomplete_operation(cls, project_dir: Path) -> dict | None:
        lock_path = project_dir / LOCK_FILENAME
        if not lock_path.exists():
            return None
        try:
            return json.loads(lock_path.read_text(encoding="utf-8"))
        except Exception:
            return {"operation": "unknown", "started_at": "unknown"}
