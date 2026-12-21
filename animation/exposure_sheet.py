"""Exposure sheet and timeline frame management decoupled from underlying drawings."""

from __future__ import annotations

from core.exceptions import DrawingError
from core.schemas import DrawingData, ExposureEntry, LayerData, LayerType, new_id
from storage.project_manager import StudioProject


class ExposureSheet:
    """Manages timeline exposures and drawing lifecycle for a project's active scene."""

    def __init__(self, project: StudioProject) -> None:
        self.project = project

    @property
    def exposures(self) -> list[ExposureEntry]:
        return self.project.active_scene.exposures

    @property
    def frame_count(self) -> int:
        return len(self.exposures)

    def _reindex(self) -> None:
        for idx, exp in enumerate(self.exposures):
            exp.frame_index = idx

    def get_exposure(self, frame_index: int) -> ExposureEntry:
        if frame_index < 0 or frame_index >= len(self.exposures):
            raise DrawingError(
                f"Frame index {frame_index} out of range (0..{len(self.exposures) - 1})."
            )
        return self.exposures[frame_index]

    def get_drawing_at(self, frame_index: int) -> DrawingData:
        exp = self.get_exposure(frame_index)
        return self.project.get_drawing(exp.drawing_id)

    def add_blank_frame(self, after_index: int | None = None) -> tuple[int, DrawingData]:
        """Create a new blank editable drawing and insert its exposure into the timeline."""
        scene = self.project.active_scene
        insert_idx = (
            len(scene.exposures)
            if after_index is None
            else max(0, min(len(scene.exposures), after_index + 1))
        )

        drawing = DrawingData(
            scene_id=scene.id,
            name=f"Drawing {len(self.project.drawings) + 1}",
            width=scene.width,
            height=scene.height,
            layers=[
                LayerData(name="Ink", layer_type=LayerType.OUTLINE),
                LayerData(name="Sketch", layer_type=LayerType.SKETCH, opacity=0.6),
            ],
        )
        self.project.drawings[drawing.id] = drawing
        self.project.dirty_drawing_ids.add(drawing.id)

        entry = ExposureEntry(
            frame_index=insert_idx,
            drawing_id=drawing.id,
            is_keyframe=True,
        )
        scene.exposures.insert(insert_idx, entry)
        self._reindex()
        self.project.mark_dirty()
        return insert_idx, drawing

    def duplicate_frame(self, frame_index: int) -> tuple[int, DrawingData]:
        """Deep-copy the drawing at frame_index into a new editable drawing on the next frame."""
        source = self.get_drawing_at(frame_index)
        cloned = source.model_copy(deep=True)
        cloned.id = new_id("drw")
        cloned.name = f"{source.name} Copy"
        cloned.version = 1
        for layer in cloned.layers:
            layer.id = new_id("lyr")
            for stroke in layer.strokes:
                stroke.id = new_id("stk")

        self.project.drawings[cloned.id] = cloned
        self.project.dirty_drawing_ids.add(cloned.id)

        insert_idx = frame_index + 1
        entry = ExposureEntry(
            frame_index=insert_idx,
            drawing_id=cloned.id,
            is_keyframe=True,
        )
        self.exposures.insert(insert_idx, entry)
        self._reindex()
        self.project.mark_dirty()
        return insert_idx, cloned

    def hold_frame(self, frame_index: int) -> int:
        """Extend exposure of the existing drawing by one frame (animating on 2s/3s)."""
        exp = self.get_exposure(frame_index)
        insert_idx = frame_index + 1
        held = ExposureEntry(
            frame_index=insert_idx,
            drawing_id=exp.drawing_id,
            is_keyframe=False,
            label="Hold",
        )
        self.exposures.insert(insert_idx, held)
        self._reindex()
        self.project.mark_dirty()
        return insert_idx

    def delete_frame(self, frame_index: int) -> ExposureEntry:
        """Remove a timeline exposure (always keeping at least one frame in the scene)."""
        if len(self.exposures) <= 1:
            raise DrawingError("Cannot delete the only remaining frame in the scene.")
        removed = self.exposures.pop(frame_index)
        self._reindex()
        self.project.mark_dirty()
        return removed

    def toggle_keyframe(self, frame_index: int) -> bool:
        exp = self.get_exposure(frame_index)
        exp.is_keyframe = not exp.is_keyframe
        self.project.mark_dirty()
        return exp.is_keyframe
