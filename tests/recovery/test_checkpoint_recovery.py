"""Recovery tests for project checkpointing, interrupted operation locks, and restoration."""

from __future__ import annotations

from pathlib import Path

from animation.exposure_sheet import ExposureSheet
from core.schemas import StrokeData, StrokePoint, ToolType
from storage.checkpoint_manager import CheckpointManager
from storage.project_manager import ProjectManager


def test_checkpoint_save_crash_lock_and_restore(tmp_path: Path) -> None:
    proj_dir = tmp_path / "RecoveryProj"
    project = ProjectManager.create_project(proj_dir, "Recovery Test", width=640, height=360)
    sheet = ExposureSheet(project)

    # Draw on frame 1 and save checkpoint
    d0 = sheet.get_drawing_at(0)
    d0.layers[0].strokes.append(
        StrokeData(
            tool=ToolType.PENCIL,
            points=[StrokePoint(x=10, y=10), StrokePoint(x=100, y=100)],
        )
    )
    project.mark_drawing_dirty(d0.id)

    chk = CheckpointManager.save_checkpoint(project, label="Before Risky Edit")
    listed = CheckpointManager.list_checkpoints(proj_dir)
    assert len(listed) == 1
    assert listed[0].id == chk.id
    assert listed[0].frame_count == 1

    # Simulate an interrupted/crashed operation that leaves a lock and modifies frames
    CheckpointManager.mark_operation_started(proj_dir, "inbetween_generation")
    detected = CheckpointManager.detect_incomplete_operation(proj_dir)
    assert detected is not None
    assert detected["operation"] == "inbetween_generation"

    sheet.add_blank_frame(0)
    sheet.add_blank_frame(1)
    ProjectManager.save_project(project)
    assert len(ProjectManager.open_project(proj_dir).active_scene.exposures) == 3

    # Restore checkpoint -> reverts cleanly to 1 frame and clears crash lock
    restored = CheckpointManager.restore_checkpoint(proj_dir, chk.id)
    assert len(restored.active_scene.exposures) == 1
    assert CheckpointManager.detect_incomplete_operation(proj_dir) is None
    restored_d0 = restored.get_drawing(restored.active_scene.exposures[0].drawing_id)
    assert len(restored_d0.layers[0].strokes) == 1
