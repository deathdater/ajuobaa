"""Local diagnostic report generation (privacy-safe: excludes creative assets by default)."""

from __future__ import annotations

import json
import platform
import shutil
import sys
from pathlib import Path
from typing import Any

from core.constants import APP_NAME, APP_VERSION
from core.schemas import utc_now_iso
from inference.model_manager import ModelManager
from inference.resource_manager import ResourceManager
from storage.project_manager import StudioProject, atomic_write_text


def collect_diagnostics(
    project: StudioProject | None = None,
    model_manager: ModelManager | None = None,
) -> dict[str, Any]:
    """Gather local runtime, memory, model, and project summary diagnostics without exporting artwork."""
    mem = ResourceManager.memory_snapshot()
    ffmpeg = shutil.which("ffmpeg") or (
        "/opt/homebrew/bin/ffmpeg" if Path("/opt/homebrew/bin/ffmpeg").exists() else None
    )

    models_info = []
    if model_manager is not None:
        for st in model_manager.list_statuses():
            models_info.append(
                {
                    "id": st.entry.id,
                    "installed": st.installed,
                    "loaded": st.loaded,
                    "disk_size_mb": st.disk_size_mb,
                    "mlx_compatible": st.mlx_compatible,
                }
            )

    project_summary: dict[str, Any] | None = None
    if project is not None:
        project_summary = {
            "project_id": project.manifest.id,
            "format_version": project.manifest.format_version,
            "fps": project.manifest.fps,
            "canvas": f"{project.manifest.width}x{project.manifest.height}",
            "scene_count": len(project.scenes),
            "drawing_count": len(project.drawings),
            "exposure_count": len(project.active_scene.exposures),
            "character_count": len(project.characters),
            "workflow_state": project.workflow_state.value,
            "dirty": project.is_dirty,
        }

    return {
        "app": APP_NAME,
        "version": APP_VERSION,
        "generated_at": utc_now_iso(),
        "system": {
            "os": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "python": sys.version.split()[0],
            "ffmpeg": ffmpeg or "not_found",
        },
        "memory": {
            "process_rss_mb": mem.process_rss_mb,
            "system_available_mb": mem.system_available_mb,
            "system_total_mb": mem.system_total_mb,
        },
        "models": models_info,
        "project_summary": project_summary,
    }


def export_diagnostic_report(
    output_path: Path,
    project: StudioProject | None = None,
    model_manager: ModelManager | None = None,
) -> Path:
    data = collect_diagnostics(project=project, model_manager=model_manager)
    atomic_write_text(output_path, json.dumps(data, indent=2))
    return output_path
