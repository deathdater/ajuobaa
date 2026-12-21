"""Undo/Redo command history for non-destructive animation editing."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from core.schemas import DrawingData, LayerData, StrokeData
from storage.project_manager import StudioProject


class EditCommand(Protocol):
    """Reversible editing action."""

    description: str

    def execute(self) -> None: ...

    def undo(self) -> None: ...


class CommandHistory:
    """Bounded undo/redo stack for editing operations."""

    def __init__(self, max_depth: int = 200) -> None:
        self._max_depth = max_depth
        self._undo_stack: list[EditCommand] = []
        self._redo_stack: list[EditCommand] = []

    @property
    def can_undo(self) -> bool:
        return bool(self._undo_stack)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo_stack)

    def push_and_execute(self, command: EditCommand) -> None:
        command.execute()
        self._undo_stack.append(command)
        if len(self._undo_stack) > self._max_depth:
            self._undo_stack.pop(0)
        self._redo_stack.clear()

    def push_executed(self, command: EditCommand) -> None:
        """Record a command that was already applied interactively (e.g., live stroke)."""
        self._undo_stack.append(command)
        if len(self._undo_stack) > self._max_depth:
            self._undo_stack.pop(0)
        self._redo_stack.clear()

    def undo(self) -> EditCommand | None:
        if not self._undo_stack:
            return None
        cmd = self._undo_stack.pop()
        cmd.undo()
        self._redo_stack.append(cmd)
        return cmd

    def redo(self) -> EditCommand | None:
        if not self._redo_stack:
            return None
        cmd = self._redo_stack.pop()
        cmd.execute()
        self._undo_stack.append(cmd)
        return cmd

    def clear(self) -> None:
        self._undo_stack.clear()
        self._redo_stack.clear()


@dataclass
class AddStrokeCommand:
    """Adds a stroke to a specific layer in a drawing."""

    project: StudioProject
    drawing_id: str
    layer_id: str
    stroke: StrokeData
    description: str = "Add Stroke"

    def _find_layer(self) -> LayerData:
        drawing: DrawingData = self.project.get_drawing(self.drawing_id)
        for layer in drawing.layers:
            if layer.id == self.layer_id:
                return layer
        raise KeyError(f"Layer {self.layer_id} not found in drawing {self.drawing_id}")

    def execute(self) -> None:
        layer = self._find_layer()
        if all(s.id != self.stroke.id for s in layer.strokes):
            layer.strokes.append(self.stroke)
        self.project.mark_drawing_dirty(self.drawing_id)

    def undo(self) -> None:
        layer = self._find_layer()
        layer.strokes = [s for s in layer.strokes if s.id != self.stroke.id]
        self.project.mark_drawing_dirty(self.drawing_id)


@dataclass
class ClearLayerCommand:
    """Clears all strokes on a layer while preserving them for undo."""

    project: StudioProject
    drawing_id: str
    layer_id: str
    _previous_strokes: list[StrokeData] | None = None
    description: str = "Clear Layer"

    def _find_layer(self) -> LayerData:
        drawing = self.project.get_drawing(self.drawing_id)
        for layer in drawing.layers:
            if layer.id == self.layer_id:
                return layer
        raise KeyError(f"Layer {self.layer_id} not found")

    def execute(self) -> None:
        layer = self._find_layer()
        if self._previous_strokes is None:
            self._previous_strokes = list(layer.strokes)
        layer.strokes.clear()
        self.project.mark_drawing_dirty(self.drawing_id)

    def undo(self) -> None:
        layer = self._find_layer()
        if self._previous_strokes is not None:
            layer.strokes = list(self._previous_strokes)
        self.project.mark_drawing_dirty(self.drawing_id)
