"""Unit tests for schemas, stroke smoothing, layer engine, undo/redo, and playback."""

from __future__ import annotations

import pytest

from animation.history import AddStrokeCommand, ClearLayerCommand, CommandHistory
from animation.layer_engine import LayerEngine
from animation.playback import PlaybackState
from animation.stroke_engine import catmull_rom_interpolate
from core.exceptions import DrawingError
from core.schemas import DrawingData, LayerData, StrokeData, StrokePoint, ToolType
from storage.project_manager import ProjectManager


def test_catmull_rom_preserves_endpoints_and_smooths() -> None:
    raw = [
        StrokePoint(x=0.0, y=0.0, pressure=0.5),
        StrokePoint(x=10.0, y=20.0, pressure=0.8),
        StrokePoint(x=30.0, y=10.0, pressure=1.0),
        StrokePoint(x=50.0, y=40.0, pressure=0.6),
    ]
    smoothed = catmull_rom_interpolate(raw, subdivisions=4, smoothing=0.5)
    assert len(smoothed) == 1 + (len(raw) - 1) * 4
    assert smoothed[0].x == pytest.approx(0.0)
    assert smoothed[0].y == pytest.approx(0.0)
    assert smoothed[-1].x == pytest.approx(50.0)
    assert smoothed[-1].y == pytest.approx(40.0)
    # Original list untouched
    assert len(raw) == 4


def test_catmull_rom_short_strokes() -> None:
    one = [StrokePoint(x=5.0, y=5.0)]
    assert catmull_rom_interpolate(one) == one
    two = [StrokePoint(x=0.0, y=0.0), StrokePoint(x=10.0, y=10.0)]
    assert catmull_rom_interpolate(two) == two


def test_layer_engine_operations() -> None:
    drawing = DrawingData(layers=[LayerData(name="Base")])
    top = LayerEngine.add_layer(drawing, name="Ink")
    assert drawing.layers[0].id == top.id
    assert len(drawing.layers) == 2

    dup = LayerEngine.duplicate_layer(drawing, top.id)
    assert dup.id != top.id
    assert dup.name == "Ink Copy"
    assert len(drawing.layers) == 3

    LayerEngine.move_layer(drawing, dup.id, 2)
    assert drawing.layers[2].id == dup.id

    LayerEngine.delete_layer(drawing, dup.id)
    LayerEngine.delete_layer(drawing, top.id)
    assert len(drawing.layers) == 1

    with pytest.raises(DrawingError):
        LayerEngine.delete_layer(drawing, drawing.layers[0].id)


def test_command_history_undo_redo(tmp_path) -> None:
    project = ProjectManager.create_project(tmp_path / "hist_proj", "History Test")
    drawing = next(iter(project.drawings.values()))
    layer = drawing.layers[0]
    history = CommandHistory()

    stroke = StrokeData(
        tool=ToolType.PENCIL,
        points=[StrokePoint(x=10, y=10), StrokePoint(x=50, y=50)],
    )
    history.push_and_execute(
        AddStrokeCommand(project=project, drawing_id=drawing.id, layer_id=layer.id, stroke=stroke)
    )
    assert len(layer.strokes) == 1
    assert history.can_undo

    history.undo()
    assert len(layer.strokes) == 0
    assert history.can_redo

    history.redo()
    assert len(layer.strokes) == 1

    history.push_and_execute(
        ClearLayerCommand(project=project, drawing_id=drawing.id, layer_id=layer.id)
    )
    assert len(layer.strokes) == 0

    history.undo()
    assert len(layer.strokes) == 1


def test_playback_state_stepping() -> None:
    pb = PlaybackState(fps=12, loop=True)
    assert pb.frame_interval_ms == 83
    assert pb.step_next(3) == 1
    assert pb.step_next(3) == 2
    assert pb.step_next(3) == 0
    assert pb.step_prev(3) == 2

    pb.loop = False
    pb.current_frame = 2
    pb.is_playing = True
    assert pb.step_next(3) == 2
    assert not pb.is_playing
