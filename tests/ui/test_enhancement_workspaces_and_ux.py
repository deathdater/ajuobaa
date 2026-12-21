"""Comprehensive UI tests for macOS workspaces, design system, virtualized timeline, tutorials, help, and accessibility."""

from __future__ import annotations

from pathlib import Path

from core.config import AppConfig
from core.errors import ErrorCode
from core.exceptions import ProjectError
from core.schemas import StrokeData, StrokePoint, ToolType
from ui.design_system import resolve_tokens
from ui.error_dialog import UserFriendlyErrorDialog
from ui.main_window import (
    TAB_ANIMATE,
    TAB_ASSETS,
    TAB_CHARACTER,
    TAB_HEALTH,
    TAB_HELP,
    TAB_HOME,
    TAB_STORY,
    TAB_STORYBOARD,
    MainWindow,
)
from ui.onboarding_dialog import OnboardingDialog, run_first_run_checks
from ui.settings_dialog import SettingsDialog
from ui.shortcuts_dialog import ShortcutsDialog


def test_design_system_workspaces_distraction_free_and_layer_lock(qtbot, tmp_path: Path) -> None:
    cfg = AppConfig(
        appearance_mode="dark",
        accent_color="teal",
        ui_scale=1.05,
        default_projects_dir=str(tmp_path / "Projects"),
    )
    win = MainWindow(config=cfg, config_path=tmp_path / "config.json")
    qtbot.addWidget(win)
    win.show()

    # Verify Dark -> Light -> System theme switching works cleanly
    assert win.tokens.is_dark
    win.config.appearance_mode = "light"
    win.apply_design_system()
    assert not win.tokens.is_dark
    assert resolve_tokens("system").name in ("Ajuobaa Midnight", "Ajuobaa Paper")

    # Verify workspace navigation across all 8 workspaces
    for tab in (
        TAB_HOME,
        TAB_STORY,
        TAB_STORYBOARD,
        TAB_CHARACTER,
        TAB_ASSETS,
        TAB_HELP,
        TAB_HEALTH,
        TAB_ANIMATE,
    ):
        win.workspace_tabs.setCurrentIndex(tab)
        assert win.workspace_tabs.currentIndex() == tab

    # Verify Distraction-Free Canvas mode hides and restores surrounding panels
    win.set_distraction_free(True)
    assert not win.sidebar_rail.isVisible()
    assert not win.layer_panel.isVisible()
    assert not win.inspector.isVisible()

    win.set_distraction_free(False)
    assert win.sidebar_rail.isVisible()
    assert win.layer_panel.isVisible()
    assert win.inspector.isVisible()

    # Verify Layer Lock blocks strokes until unlocked
    assert win.exposure_sheet is not None
    d0 = win.exposure_sheet.get_drawing_at(0)
    layer0 = d0.layers[0]
    win.set_layer_locked(layer0.id, True)
    assert layer0.locked

    stroke = StrokeData(
        tool=ToolType.PENCIL,
        points=[StrokePoint(x=20, y=20), StrokePoint(x=80, y=80)],
    )
    win.canvas.stroke_committed.emit(stroke)
    assert len(layer0.strokes) == 0  # Blocked by lock!

    win.set_layer_locked(layer0.id, False)
    win.canvas.stroke_committed.emit(stroke)
    assert len(layer0.strokes) == 1

    # Verify Accessibility metadata on core controls
    assert win.canvas.accessibleName() == "Animation Drawing Canvas"
    assert win.timeline.strip.accessibleName() == "Timeline Exposure Strip"
    assert win.layer_panel.accessibleName() == "Layers Panel"
    assert win.inspector.accessibleName() == "Contextual Inspector"
    assert win.help_center.accessibleName() == "Help and Learning Centre"
    assert win.diagnostics_workspace.accessibleName() == "System Health and Diagnostics"


def test_virtualized_timeline_scales_without_widget_explosion(qtbot, tmp_path: Path) -> None:
    win = MainWindow(config_path=tmp_path / "config.json")
    qtbot.addWidget(win)
    win.new_project(tmp_path / "LongTimelineProj", "Long Scene", width=640, height=360)

    # Extend to 150 frames using held exposures and verify zero per-frame QPushButtons are created
    for _ in range(149):
        win.hold_current_frame()
    assert win.exposure_sheet is not None
    assert win.exposure_sheet.frame_count == 150
    assert len(win.timeline.strip.children()) == 0  # Pure QPainter virtualized strip!
    win.select_frame(120)
    assert win.playback.current_frame == 120


def test_help_search_tutorials_sample_project_and_dialogs(qtbot, tmp_path: Path) -> None:
    cfg = AppConfig(default_projects_dir=str(tmp_path / "SampleRoot"))
    win = MainWindow(config=cfg, config_path=tmp_path / "config.json")
    qtbot.addWidget(win)
    win.show()

    # 1. Searchable Help Centre resolves natural-language question immediately
    win.open_help_topic("getting_started")
    win.help_center.search_input.setText("How do I add an in-between?")
    assert win.help_center.topic_list.count() >= 1
    html = win.help_center.article_browser.toHtml().lower()
    assert "in-between" in html

    # 2. Interactive tutorial banner drives workspace navigation
    win.tutorial_banner.start_tutorial("creating_a_storyboard")
    assert win.tutorial_banner.isVisible()
    assert win.workspace_tabs.currentIndex() == TAB_STORY
    win.tutorial_banner._next_step()
    win.tutorial_banner._next_step()
    assert win.workspace_tabs.currentIndex() == TAB_STORYBOARD
    win.tutorial_banner.dismiss()
    assert not win.tutorial_banner.isVisible()

    # 3. Guided Sample Project creates an editable 9-keyframe Boy & Red Ball project
    sample_proj = win.create_guided_sample_project(target_parent=tmp_path / "SampleRoot")
    assert sample_proj.story_analysis is not None
    assert len(sample_proj.characters) == 1
    assert len(sample_proj.active_scene.exposures) == 9
    assert (sample_proj.root_dir / "project.db").exists()

    # 4. Onboarding checks, Shortcuts dialog, Settings dialog, and User-Friendly Error Dialog
    checks = run_first_run_checks(cfg, win.model_manager)
    assert len(checks) == 6

    onboard = OnboardingDialog(cfg, win.model_manager)
    qtbot.addWidget(onboard)

    shortcuts_dlg = ShortcutsDialog()
    qtbot.addWidget(shortcuts_dlg)
    shortcuts_dlg.search_edit.setText("Onion")
    assert shortcuts_dlg.list_widget.count() == 1

    settings_dlg = SettingsDialog(cfg)
    qtbot.addWidget(settings_dlg)
    settings_dlg.preview_combo.setCurrentIndex(1)  # 75% proxy
    settings_dlg._apply_and_close()
    assert cfg.preview_scale == 0.75

    err_dlg = UserFriendlyErrorDialog(
        ProjectError("Missing project.json"),
        affected_context="Opening test folder",
        fallback_code=ErrorCode.PROJECT_LOAD_FAILED,
    )
    qtbot.addWidget(err_dlg)
    assert err_dlg.descriptor.code == ErrorCode.PROJECT_LOAD_FAILED
    assert "diag_" in err_dlg.diagnostic_id
