"""Onion skin frame resolution for traditional 2D animation reference."""

from __future__ import annotations

from dataclasses import dataclass

from animation.exposure_sheet import ExposureSheet
from core.constants import (
    DEFAULT_ONION_NEXT_COLOR,
    DEFAULT_ONION_NEXT_FRAMES,
    DEFAULT_ONION_OPACITY,
    DEFAULT_ONION_PREV_COLOR,
    DEFAULT_ONION_PREV_FRAMES,
)
from core.schemas import DrawingData


@dataclass
class OnionSkinSettings:
    enabled: bool = True
    prev_frames: int = DEFAULT_ONION_PREV_FRAMES
    next_frames: int = DEFAULT_ONION_NEXT_FRAMES
    base_opacity: float = DEFAULT_ONION_OPACITY
    prev_color: str = DEFAULT_ONION_PREV_COLOR
    next_color: str = DEFAULT_ONION_NEXT_COLOR


@dataclass(frozen=True)
class OnionGhost:
    drawing: DrawingData
    offset: int  # negative for previous, positive for next
    opacity: float
    tint_color: str


def resolve_onion_ghosts(
    sheet: ExposureSheet,
    current_frame: int,
    settings: OnionSkinSettings,
) -> list[OnionGhost]:
    """Return distinct previous and next drawings around current_frame with falloff opacity."""
    if not settings.enabled or sheet.frame_count <= 1:
        return []

    current_drawing_id = sheet.get_exposure(current_frame).drawing_id
    ghosts: list[OnionGhost] = []

    # Previous distinct drawings
    seen_prev: set[str] = {current_drawing_id}
    found_prev = 0
    idx = current_frame - 1
    while idx >= 0 and found_prev < settings.prev_frames:
        drawing_id = sheet.get_exposure(idx).drawing_id
        if drawing_id not in seen_prev:
            seen_prev.add(drawing_id)
            found_prev += 1
            falloff = settings.base_opacity * (1.0 - 0.3 * (found_prev - 1))
            ghosts.append(
                OnionGhost(
                    drawing=sheet.project.get_drawing(drawing_id),
                    offset=-found_prev,
                    opacity=max(0.08, falloff),
                    tint_color=settings.prev_color,
                )
            )
        idx -= 1

    # Next distinct drawings
    seen_next: set[str] = {current_drawing_id}
    found_next = 0
    idx = current_frame + 1
    while idx < sheet.frame_count and found_next < settings.next_frames:
        drawing_id = sheet.get_exposure(idx).drawing_id
        if drawing_id not in seen_next:
            seen_next.add(drawing_id)
            found_next += 1
            falloff = settings.base_opacity * (1.0 - 0.3 * (found_next - 1))
            ghosts.append(
                OnionGhost(
                    drawing=sheet.project.get_drawing(drawing_id),
                    offset=found_next,
                    opacity=max(0.08, falloff),
                    tint_color=settings.next_color,
                )
            )
        idx += 1

    return ghosts
