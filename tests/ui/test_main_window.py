"""PySide6 UI tests verifying Phase 1 acceptance workflow in MainWindow."""

from __future__ import annotations

from pathlib import Path

from core.schemas import StrokeData, StrokePoint, ToolType
from ui.main_window import MainWindow


def test_main_window_phase1_acceptance_workflow(qtbot, tmp_path: Path) -> None:
    window = MainWindow()
    qtbot.addWidget(window)

    proj_dir = tmp_path / "UIAnimationTest"
    window.new_project(proj_dir, name="UI Test Film", fps=12, width=640, height=360)
    assert window.project is not None
    assert window.exposure_sheet is not None
    assert window.exposure_sheet.frame_count == 1

    # Draw a stroke on Frame 1
    s1 = StrokeData(
        tool=ToolType.PENCIL,
        color="#1A1A1A",
        size=6.0,
        points=[StrokePoint(x=40, y=40), StrokePoint(x=120, y=120)],
    )
    window.canvas.stroke_committed.emit(s1)
    d0 = window.exposure_sheet.get_drawing_at(0)
    assert len(d0.layers[0].strokes) == 1
    assert window.project.is_dirty

    # Undo and Redo
    window.undo()
    assert len(d0.layers[0].strokes) == 0
    window.redo()
    assert len(d0.layers[0].strokes) == 1

    # Add a new layer and toggle visibility
    window.add_layer()
    assert len(d0.layers) == 3
    top_layer_id = d0.layers[0].id
    window.set_layer_visibility(top_layer_id, False)
    assert not d0.layers[0].visible

    # Add Frame 2, duplicate to Frame 3, hold Frame 4
    window.add_blank_frame()
    assert window.exposure_sheet.frame_count == 2
    assert window.playback.current_frame == 1

    s2 = StrokeData(
        tool=ToolType.BRUSH,
        color="#DC2626",
        size=10.0,
        points=[StrokePoint(x=80, y=80), StrokePoint(x=180, y=150)],
    )
    window.canvas.stroke_committed.emit(s2)

    window.duplicate_current_frame()
    window.hold_current_frame()
    assert window.exposure_sheet.frame_count == 4

    # Onion skin toggle & playback start/stop
    window.set_onion_enabled(False)
    assert not window.onion_settings.enabled
    window.set_onion_enabled(True)
    assert window.onion_settings.enabled

    window.set_fps(24)
    assert window.playback.fps == 24
    window.start_playback()
    assert window.playback.is_playing
    window.stop_playback()
    assert not window.playback.is_playing

    # Save and reopen in a second MainWindow
    window.save_project()
    assert not window.project.is_dirty

    reopened_win = MainWindow(initial_project_dir=proj_dir)
    qtbot.addWidget(reopened_win)
    assert reopened_win.project is not None
    assert reopened_win.project.manifest.name == "UI Test Film"
    assert reopened_win.exposure_sheet is not None
    assert reopened_win.exposure_sheet.frame_count == 4
    assert reopened_win.playback.fps == 24
