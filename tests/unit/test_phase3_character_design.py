"""Unit and integration tests for Phase 3: Character Design, Reference Sheets, and Consistency Engine."""

from __future__ import annotations

from pathlib import Path

from core.schemas import CharacterSummary, StrokeData, StrokePoint, ToolType
from intelligence.character_engine import (
    EXPRESSION_VARIANTS,
    POSE_VARIANTS,
    TURNAROUND_VIEWS,
    CharacterConsistencyEngine,
    CharacterEngine,
)
from storage.project_manager import ProjectManager


def test_character_profile_and_reference_sheets_generation() -> None:
    summary = CharacterSummary(
        name="Young Boy",
        age_category="child",
        description="Curious young boy.",
        appearance="short messy hair",
        clothing="blue t-shirt and shorts",
    )
    profile = CharacterEngine.create_profile_from_summary(summary)
    assert profile.name == "Young Boy"
    assert profile.proportions.head_to_body_ratio == 4.5

    sheets = CharacterEngine.generate_standard_sheets(profile, width=640, height=360)
    expected_count = len(TURNAROUND_VIEWS) + len(EXPRESSION_VARIANTS) + len(POSE_VARIANTS)
    assert len(sheets) == expected_count

    for ref, drawing in sheets:
        assert ref.character_id == profile.id
        assert profile.id in drawing.character_refs
        report = CharacterConsistencyEngine.validate_drawing(profile, drawing)
        assert report.passed, f"Sheet {ref.sheet_type}/{ref.variant} failed: {report.violations}"
        assert report.score == 1.0


def test_consistency_engine_detects_proportion_and_palette_violations() -> None:
    profile = CharacterEngine.create_profile_from_summary(
        CharacterSummary(name="Young Boy", age_category="child")
    )
    drawing = CharacterEngine.generate_turnaround_drawing(profile, view="front")

    # Introduce off-palette stroke and distorted proportion ratio
    drawing.pose_metadata["head_to_body_ratio"] = 8.5
    drawing.layers[0].strokes.append(
        StrokeData(
            tool=ToolType.PENCIL,
            color="#00FF00",
            points=[StrokePoint(x=10, y=10), StrokePoint(x=40, y=40)],
        )
    )
    report = CharacterConsistencyEngine.validate_drawing(profile, drawing)
    assert not report.passed
    assert report.requires_new_drawing
    assert len(report.violations) >= 2


def test_character_persistence_and_reuse_across_reopen(tmp_path: Path) -> None:
    proj_dir = tmp_path / "CharReuseProj"
    project = ProjectManager.create_project(proj_dir, "Character Reuse Test")

    profile = CharacterEngine.create_profile_from_summary(
        CharacterSummary(name="Young Boy", age_category="child")
    )
    sheets = CharacterEngine.generate_standard_sheets(profile, width=640, height=360)
    profile.reference_sheets = [ref for ref, _ in sheets]
    profile.approved = True

    project.characters[profile.id] = profile
    for _, drw in sheets:
        project.character_sheet_drawings[drw.id] = drw

    ProjectManager.save_project(project)

    reopened = ProjectManager.open_project(proj_dir)
    assert profile.id in reopened.characters
    loaded = reopened.characters[profile.id]
    assert loaded.approved
    assert loaded.proportions.head_to_body_ratio == 4.5
    assert len(loaded.reference_sheets) == len(sheets)

    # All reference sheet drawings persisted and still pass consistency validation
    for ref in loaded.reference_sheets:
        drw = reopened.character_sheet_drawings[ref.drawing_id]
        assert CharacterConsistencyEngine.validate_drawing(loaded, drw).passed
