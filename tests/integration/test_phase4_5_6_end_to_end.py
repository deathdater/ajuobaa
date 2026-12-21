"""Official End-to-End Integration Test (Phases 4, 5, 6): Boy and Red Ball Story -> MP4."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import BaseModel

from agent.orchestrator import SceneProductionOrchestrator
from agent.tool_registry import ToolRegistry
from core.exceptions import ApprovalError, WorkflowError
from core.schemas import ExportFormat, ExportSettings, StrokeData, StrokePoint, ToolType
from intelligence.character_engine import CharacterEngine
from intelligence.story_engine import (
    EXAMPLE_BOY_AND_BALL_STORY,
    build_offline_heuristic_story_analysis,
)
from rendering.export_manager import ExportManager
from storage.project_manager import ProjectManager
from ui.main_window import MainWindow


class _PingIn(BaseModel):
    value: int


class _PingOut(BaseModel):
    doubled: int


def test_tool_registry_validates_schemas_and_blocks_unknown_tools() -> None:
    reg = ToolRegistry()
    reg.register(
        name="double_value",
        description="Test tool",
        input_schema=_PingIn,
        output_schema=_PingOut,
        handler=lambda inp: _PingOut(doubled=inp.value * 2),
    )
    res = reg.invoke("double_value", {"value": 21})
    assert res.status == "ok"
    assert res.output["doubled"] == 42
    assert res.operation_id.startswith("op_")

    with pytest.raises(WorkflowError):
        reg.invoke("unregistered_shell_exec", {})


def test_official_boy_and_red_ball_end_to_end_offline(tmp_path: Path) -> None:
    """Section 23 Official Demonstration: Story -> Character -> Keyframes -> In-Betweens -> Validation -> MP4."""
    proj_dir = tmp_path / "BoyAndRedBallFilm"
    project = ProjectManager.create_project(
        project_dir=proj_dir,
        name="Boy and Red Ball Film",
        fps=12,
        width=640,
        height=360,
    )

    # 1-4. Analyze story -> boy & red ball -> scenes & shots
    analysis = build_offline_heuristic_story_analysis(EXAMPLE_BOY_AND_BALL_STORY)
    assert any("boy" in c.name.lower() for c in analysis.characters)
    assert any("ball" in o.name.lower() for o in analysis.objects)
    analysis.approved = True
    analysis.storyboard_approved = True
    project.story_analysis = analysis

    # 5. Create character profile & reference sheets
    profile = CharacterEngine.create_profile_from_summary(analysis.characters[0])
    sheets = CharacterEngine.generate_standard_sheets(profile, width=640, height=360)
    profile.reference_sheets = [ref for ref, _ in sheets]
    profile.approved = True
    project.characters[profile.id] = profile
    for _, sh_drw in sheets:
        project.character_sheet_drawings[sh_drw.id] = sh_drw

    # 6-10. Plan key poses & generate editable keyframes
    plan, tracked = SceneProductionOrchestrator.plan_story_keyframes(project, profile)
    assert len(plan) == 9  # standing, notice, walk x3, bend, pickup, stand holding, smile
    key_drawings = SceneProductionOrchestrator.generate_keyframes_into_project(
        project, profile, plan, tracked
    )
    assert len(key_drawings) == 9
    assert len(project.active_scene.exposures) == 9

    # Guard: cannot generate in-betweens without keyframe approval
    with pytest.raises(ApprovalError):
        SceneProductionOrchestrator.generate_inbetweens_into_project(
            project, profile, plan, key_drawings, tracked, keyframes_approved=False
        )

    # 11-12. Approve keyframes and generate smooth in-betweens
    all_drawings = SceneProductionOrchestrator.generate_inbetweens_into_project(
        project, profile, plan, key_drawings, tracked, keyframes_approved=True
    )
    assert len(all_drawings) > 20
    assert len(project.active_scene.exposures) > 25

    # Verify Red Ball stays stationary on floor in early frames and rises after pickup!
    first_drw = project.get_drawing(project.active_scene.exposures[0].drawing_id)
    last_drw = project.get_drawing(project.active_scene.exposures[-1].drawing_id)
    ball_y_start = first_drw.pose_metadata["tracked_objects"]["obj_red_ball"][1]
    ball_y_end = last_drw.pose_metadata["tracked_objects"]["obj_red_ball"][1]
    assert ball_y_end < ball_y_start - 40.0  # Lifted off the floor!

    # 13. Validate full sequence continuity
    report = SceneProductionOrchestrator.validate_project_sequence(project, profile)
    assert report.passed, f"Continuity issues: {report.issues}"

    # 14. Simulate a corrupted in-between frame and verify selective single-frame regeneration
    bad_idx = next(
        i for i, exp in enumerate(project.active_scene.exposures) if exp.label.startswith("Inb")
    )
    bad_drw = project.get_drawing(project.active_scene.exposures[bad_idx].drawing_id)
    bad_drw.pose_metadata["joints"]["head"] = [9999.0, 9999.0]  # Teleport defect
    bad_report = SceneProductionOrchestrator.validate_project_sequence(project, profile)
    assert not bad_report.passed
    assert bad_idx in bad_report.failed_frame_indices

    # Regenerate ONLY frame bad_idx without touching approved keyframes
    key0_id_before = project.active_scene.exposures[0].drawing_id
    repaired = SceneProductionOrchestrator.selectively_regenerate_frame(
        project=project,
        profile=profile,
        frame_index=bad_idx,
        prev_pose=plan[1].pose,
        next_pose=plan[2].pose,
        tracked_objects=tracked,
    )
    assert project.active_scene.exposures[0].drawing_id == key0_id_before
    assert project.active_scene.exposures[bad_idx].drawing_id == repaired.id

    # Verify user can still manually edit any generated frame (editable strokes!)
    repaired.layers[0].strokes.append(
        StrokeData(
            tool=ToolType.PENCIL,
            color=profile.palette.ink_color,
            size=3.0,
            points=[StrokePoint(x=200, y=120), StrokePoint(x=215, y=125)],
        )
    )
    project.mark_drawing_dirty(repaired.id)

    # 15-18. Save, reopen, and export validated H.264 MP4 without mutating project
    ProjectManager.save_project(project)
    reopened = ProjectManager.open_project(proj_dir)
    assert len(reopened.active_scene.exposures) == len(project.active_scene.exposures)

    mp4_path = proj_dir / "exports" / "boy_and_red_ball.mp4"
    ExportManager.export_mp4(
        reopened,
        ExportSettings(
            format=ExportFormat.MP4,
            output_path=str(mp4_path),
            fps=12,
            width=640,
            height=360,
            crf=20,
        ),
    )
    assert mp4_path.exists() and mp4_path.stat().st_size > 1000
    assert not reopened.is_dirty


def test_main_window_autonomous_production_flow(qtbot, tmp_path: Path) -> None:
    win = MainWindow()
    qtbot.addWidget(win)
    win.new_project(tmp_path / "UIAutoProd", name="UI Boy Film", width=640, height=360)

    win.story_director._load_example()
    win.story_director._run_local_parse()
    win.story_director._on_approve()
    win.storyboard_workspace._on_approve()
    win.character_designer.import_from_story()
    win.character_designer.approve_selected_character()

    k_count = win.generate_scene_keyframes()
    assert k_count == 9
    total_exp = win.approve_and_generate_inbetweens()
    assert total_exp > 25
    assert win.validate_sequence_continuity()
