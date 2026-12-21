"""Network-isolation verification test proving zero external network calls during core workflows."""

from __future__ import annotations

import socket
from pathlib import Path

from agent.orchestrator import SceneProductionOrchestrator
from core.diagnostics import export_diagnostic_report
from core.schemas import ExportFormat, ExportSettings
from intelligence.character_engine import CharacterEngine
from intelligence.story_engine import (
    EXAMPLE_BOY_AND_BALL_STORY,
    build_offline_heuristic_story_analysis,
)
from intelligence.vision_engine import HeuristicVisionInspector, MLXVLMVisionAdapter
from rendering.export_manager import ExportManager
from storage.project_manager import ProjectManager


def test_complete_workflow_runs_with_sockets_blocked(monkeypatch, tmp_path: Path) -> None:
    """Block all socket creation and verify the full animation pipeline completes offline."""

    def _blocked_socket(*_args, **_kwargs):
        raise RuntimeError("Network access is strictly forbidden during offline workflow tests.")

    monkeypatch.setattr(socket, "socket", _blocked_socket)

    proj_dir = tmp_path / "OfflineVerifiedFilm"
    project = ProjectManager.create_project(
        project_dir=proj_dir,
        name="Offline Film",
        fps=12,
        width=640,
        height=360,
    )

    analysis = build_offline_heuristic_story_analysis(EXAMPLE_BOY_AND_BALL_STORY)
    analysis.approved = True
    analysis.storyboard_approved = True
    project.story_analysis = analysis

    profile = CharacterEngine.create_profile_from_summary(analysis.characters[0])
    profile.approved = True
    project.characters[profile.id] = profile

    plan, tracked = SceneProductionOrchestrator.plan_story_keyframes(project, profile)
    keys = SceneProductionOrchestrator.generate_keyframes_into_project(project, profile, plan, tracked)
    SceneProductionOrchestrator.generate_inbetweens_into_project(
        project, profile, plan, keys, tracked, keyframes_approved=True
    )

    # Heuristic vision inspector runs 100% offline; optional MLX-VLM gracefully reports unavailable
    d0 = project.get_drawing(project.active_scene.exposures[0].drawing_id)
    d1 = project.get_drawing(project.active_scene.exposures[1].drawing_id)
    vis = HeuristicVisionInspector.inspect_drawing(d1, reference_drawing=d0)
    assert vis.passed
    assert vis.ink_coverage > 0.0

    opt_vlm = MLXVLMVisionAdapter()
    assert not opt_vlm.is_available()

    # Export local diagnostics (no private strokes)
    diag_path = tmp_path / "diagnostics.json"
    export_diagnostic_report(diag_path, project=project)
    assert diag_path.exists()

    # Save, reopen, and export MP4 with sockets blocked
    ProjectManager.save_project(project)
    reopened = ProjectManager.open_project(proj_dir)
    mp4_path = tmp_path / "offline_verified.mp4"
    ExportManager.export_mp4(
        reopened,
        ExportSettings(
            format=ExportFormat.MP4,
            output_path=str(mp4_path),
            fps=12,
            width=640,
            height=360,
        ),
    )
    assert mp4_path.exists() and mp4_path.stat().st_size > 1000
