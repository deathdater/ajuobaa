"""Layer operations on editable DrawingData."""

from __future__ import annotations

from core.exceptions import DrawingError
from core.schemas import DrawingData, LayerData, LayerType, new_id


class LayerEngine:
    """Stateless operations for managing layers inside a DrawingData object."""

    @staticmethod
    def add_layer(
        drawing: DrawingData,
        name: str | None = None,
        layer_type: LayerType = LayerType.OUTLINE,
        insert_index: int | None = None,
    ) -> LayerData:
        label = name or f"Layer {len(drawing.layers) + 1}"
        layer = LayerData(name=label, layer_type=layer_type)
        if insert_index is None or insert_index < 0 or insert_index > len(drawing.layers):
            drawing.layers.insert(0, layer)  # Top-most layer by convention (index 0 = top)
        else:
            drawing.layers.insert(insert_index, layer)
        return layer

    @staticmethod
    def delete_layer(drawing: DrawingData, layer_id: str) -> LayerData:
        if len(drawing.layers) <= 1:
            raise DrawingError("Cannot delete the only remaining layer in a drawing.")
        for idx, layer in enumerate(drawing.layers):
            if layer.id == layer_id:
                return drawing.layers.pop(idx)
        raise DrawingError(f"Layer '{layer_id}' not found.")

    @staticmethod
    def get_layer(drawing: DrawingData, layer_id: str) -> LayerData:
        for layer in drawing.layers:
            if layer.id == layer_id:
                return layer
        raise DrawingError(f"Layer '{layer_id}' not found.")

    @staticmethod
    def duplicate_layer(drawing: DrawingData, layer_id: str) -> LayerData:
        for idx, layer in enumerate(drawing.layers):
            if layer.id == layer_id:
                cloned = layer.model_copy(deep=True)
                cloned.id = new_id("lyr")
                cloned.name = f"{layer.name} Copy"
                for stroke in cloned.strokes:
                    stroke.id = new_id("stk")
                drawing.layers.insert(idx, cloned)
                return cloned
        raise DrawingError(f"Layer '{layer_id}' not found.")

    @staticmethod
    def move_layer(drawing: DrawingData, layer_id: str, new_index: int) -> None:
        old_idx = next(
            (i for i, layer in enumerate(drawing.layers) if layer.id == layer_id), None
        )
        if old_idx is None:
            raise DrawingError(f"Layer '{layer_id}' not found.")
        clamped = max(0, min(len(drawing.layers) - 1, new_index))
        layer = drawing.layers.pop(old_idx)
        drawing.layers.insert(clamped, layer)
