"""Editable stroke geometry and Catmull-Rom spline smoothing."""

from __future__ import annotations

from typing import Sequence

from core.schemas import StrokePoint


def catmull_rom_interpolate(
    points: Sequence[StrokePoint],
    subdivisions: int = 4,
    smoothing: float = 0.5,
) -> list[StrokePoint]:
    """Return smoothed polyline points using centripetal Catmull-Rom interpolation.

    Original StrokePoint data is never mutated; callers retain raw points for editing.
    """
    n = len(points)
    if n <= 2 or smoothing <= 0.0 or subdivisions <= 1:
        return list(points)

    tension = max(0.0, min(1.0, smoothing))
    result: list[StrokePoint] = []

    for i in range(n - 1):
        p0 = points[max(0, i - 1)]
        p1 = points[i]
        p2 = points[i + 1]
        p3 = points[min(n - 1, i + 2)]

        if i == 0:
            result.append(p1)

        for step in range(1, subdivisions + 1):
            t = step / subdivisions
            t2 = t * t
            t3 = t2 * t

            # Standard Catmull-Rom basis blended with linear interpolation by tension
            cr_x = 0.5 * (
                (2.0 * p1.x)
                + (-p0.x + p2.x) * t
                + (2.0 * p0.x - 5.0 * p1.x + 4.0 * p2.x - p3.x) * t2
                + (-p0.x + 3.0 * p1.x - 3.0 * p2.x + p3.x) * t3
            )
            cr_y = 0.5 * (
                (2.0 * p1.y)
                + (-p0.y + p2.y) * t
                + (2.0 * p0.y - 5.0 * p1.y + 4.0 * p2.y - p3.y) * t2
                + (-p0.y + 3.0 * p1.y - 3.0 * p2.y + p3.y) * t3
            )

            lin_x = p1.x + (p2.x - p1.x) * t
            lin_y = p1.y + (p2.y - p1.y) * t

            x = lin_x * (1.0 - tension) + cr_x * tension
            y = lin_y * (1.0 - tension) + cr_y * tension
            pressure = p1.pressure + (p2.pressure - p1.pressure) * t
            result.append(StrokePoint(x=x, y=y, pressure=max(0.05, min(1.0, pressure))))

    return result
