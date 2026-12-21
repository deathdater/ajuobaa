"""PySide6 UI tests for Phase 2 Story Director and Storyboard workspaces."""

from __future__ import annotations

from pathlib import Path

from core.schemas import WorkflowState
from ui.main_window import MainWindow


def test_story_director_and_storyboard_ui_workflow(qtbot, tmp_path: Path) -> None:
    win = MainWindow()
    qtbot.addWidget(win)

    proj_dir = tmp_path / "BoyBallUI"
    win.new_project(proj_dir, name="Boy and Red Ball UI")

    # 1. Load example story in Story Director and run offline local parse
    win.story_director._load_example()
    assert "red ball" in win.story_director.story_input.toPlainText().lower()

    win.story_director._run_local_parse()
    assert win.project is not None
    assert win.project.story_analysis is not None
    assert win.workflow is not None
    assert win.workflow.current_state == WorkflowState.STORY_APPROVAL
    # Storyboard approve button remains locked until story is approved
    assert not win.storyboard_workspace.approve_btn.isEnabled()

    # 2. Edit title and approve story
    win.story_director.title_edit.setText("The Boy and His Red Ball")
    win.story_director._on_approve()
    assert win.workflow.current_state == WorkflowState.STORYBOARD_APPROVAL
    assert win.storyboard_workspace.approve_btn.isEnabled()

    # 3. Add a shot in Storyboard workspace and approve storyboard
    initial_count = win.storyboard_workspace.shot_list.count()
    win.storyboard_workspace._add_shot()
    assert win.storyboard_workspace.shot_list.count() == initial_count + 1

    win.storyboard_workspace._on_approve()
    assert win.workflow.current_state == WorkflowState.CHARACTER_DESIGN

    # 4. Save and reopen project; verify story + storyboard state survived
    win.save_project()
    reopened = MainWindow(initial_project_dir=proj_dir)
    qtbot.addWidget(reopened)
    assert reopened.project is not None
    assert reopened.project.story_analysis is not None
    assert reopened.project.story_analysis.title == "The Boy and His Red Ball"
    assert reopened.project.story_analysis.approved
    assert reopened.project.story_analysis.storyboard_approved
    assert reopened.workflow is not None
    assert reopened.workflow.current_state == WorkflowState.CHARACTER_DESIGN
