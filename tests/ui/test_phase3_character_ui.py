"""PySide6 UI test for Phase 3 Character Designer acceptance workflow."""

from __future__ import annotations

from pathlib import Path

from core.schemas import WorkflowState
from ui.main_window import MainWindow


def test_character_designer_ui_acceptance_workflow(qtbot, tmp_path: Path) -> None:
    win = MainWindow()
    qtbot.addWidget(win)

    proj_dir = tmp_path / "CharUIProj"
    win.new_project(proj_dir, name="Boy Character Test", width=640, height=360)

    # Prepare approved story & storyboard
    win.story_director._load_example()
    win.story_director._run_local_parse()
    win.story_director._on_approve()
    win.storyboard_workspace._on_approve()
    assert win.workflow is not None
    assert win.workflow.current_state == WorkflowState.CHARACTER_DESIGN

    # Import character from story, generate reference sheets, validate, and approve
    added = win.character_designer.import_from_story()
    assert added == 1
    assert win.character_designer.char_list.count() == 1

    sheet_count = win.character_designer.generate_sheets_for_selected()
    assert sheet_count == 15  # 4 turnaround + 5 expressions + 6 poses

    win.character_designer.validate_selected_sheet()
    assert "PASS" in win.character_designer.consistency_label.text()

    win.character_designer.approve_selected_character()
    assert win.workflow.current_state == WorkflowState.BACKGROUND_DESIGN

    # Save and reopen
    win.save_project()
    reopened = MainWindow(initial_project_dir=proj_dir)
    qtbot.addWidget(reopened)
    assert reopened.project is not None
    assert len(reopened.project.characters) == 1
    profile = next(iter(reopened.project.characters.values()))
    assert profile.approved
    assert len(profile.reference_sheets) == 15
