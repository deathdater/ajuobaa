"""Raster frame compositor for editable drawings, layers, and strokes."""

from __future__ import annotations

from collections import OrderedDict

from PIL import Image, ImageChops, ImageColor, ImageDraw

from animation.stroke_engine import catmull_rom_interpolate
from core.schemas import DrawingData, LayerData, StrokeData, ToolType


def _parse_rgba(hex_color: str, opacity: float) -> tuple[int, int, int, int]:
    rgb = ImageColor.getrgb(hex_color)
    alpha = max(0, min(255, int(round(opacity * 255))))
    return (rgb[0], rgb[1], rgb[2], alpha)


def _draw_stroke_on_layer(
    layer_img: Image.Image,
    stroke: StrokeData,
    scale: float,
    tint_color: str | None = None,
) -> None:
    if not stroke.visible or not stroke.points:
        return

    pts = catmull_rom_interpolate(
        stroke.points, subdivisions=4, smoothing=stroke.smoothing
    )

    if stroke.tool == ToolType.ERASER:
        # Erase by subtracting alpha on a temporary mask
        mask = Image.new("L", layer_img.size, 0)
        mdraw = ImageDraw.Draw(mask)
        width = max(1, int(round(stroke.size * scale)))
        if len(pts) == 1:
            x, y = pts[0].x * scale, pts[0].y * scale
            r = width / 2.0
            mdraw.ellipse((x - r, y - r, x + r, y + r), fill=255)
        else:
            coords = [(p.x * scale, p.y * scale) for p in pts]
            mdraw.line(coords, fill=255, width=width, joint="curve")
            r = width / 2.0
            for x, y in (coords[0], coords[-1]):
                mdraw.ellipse((x - r, y - r, x + r, y + r), fill=255)
        alpha = layer_img.getchannel("A")
        new_alpha = ImageChops.subtract(alpha, mask)
        layer_img.putalpha(new_alpha)
        return

    color_hex = tint_color if tint_color else stroke.color
    rgba = _parse_rgba(color_hex, stroke.opacity)

    # Render stroke on an overlay so semi-transparent overlapping segments don't double-darken
    stroke_overlay = Image.new("RGBA", layer_img.size, (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(stroke_overlay)

    if len(pts) == 1:
        p = pts[0]
        w = max(1.0, stroke.size * scale * (p.pressure if stroke.tool == ToolType.BRUSH else 1.0))
        r = w / 2.0
        x, y = p.x * scale, p.y * scale
        sdraw.ellipse((x - r, y - r, x + r, y + r), fill=rgba)
    elif stroke.tool == ToolType.BRUSH:
        for i in range(len(pts) - 1):
            p1, p2 = pts[i], pts[i + 1]
            pressure = 0.5 * (p1.pressure + p2.pressure)
            w = max(1, int(round(stroke.size * scale * (0.4 + 0.8 * pressure))))
            x1, y1 = p1.x * scale, p1.y * scale
            x2, y2 = p2.x * scale, p2.y * scale
            sdraw.line([(x1, y1), (x2, y2)], fill=rgba, width=w)
            r = w / 2.0
            sdraw.ellipse((x2 - r, y2 - r, x2 + r, y2 + r), fill=rgba)
    else:
        w = max(1, int(round(stroke.size * scale)))
        coords = [(p.x * scale, p.y * scale) for p in pts]
        sdraw.line(coords, fill=rgba, width=w, joint="curve")
        r = w / 2.0
        for x, y in (coords[0], coords[-1]):
            sdraw.ellipse((x - r, y - r, x + r, y + r), fill=rgba)

    composited = Image.alpha_composite(layer_img, stroke_overlay)
    layer_img.paste(composited)


def render_layer(
    layer: LayerData,
    width: int,
    height: int,
    scale: float = 1.0,
    tint_color: str | None = None,
) -> Image.Image:
    """Render a single layer to an RGBA PIL Image."""
    out_w = max(1, int(round(width * scale)))
    out_h = max(1, int(round(height * scale)))
    layer_img = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
    for stroke in layer.strokes:
        _draw_stroke_on_layer(layer_img, stroke, scale=scale, tint_color=tint_color)

    if layer.opacity < 1.0:
        alpha = layer_img.getchannel("A")
        alpha = alpha.point(lambda a: int(round(a * layer.opacity)))
        layer_img.putalpha(alpha)

    return layer_img


def composite_drawing(
    drawing: DrawingData,
    scale: float = 1.0,
    include_background: bool = True,
    tint_color: str | None = None,
) -> Image.Image:
    """Composite all visible layers of a DrawingData into an RGBA PIL Image."""
    out_w = max(1, int(round(drawing.width * scale)))
    out_h = max(1, int(round(drawing.height * scale)))

    if include_background:
        bg_rgba = _parse_rgba(drawing.background_color, 1.0)
        canvas = Image.new("RGBA", (out_w, out_h), bg_rgba)
    else:
        canvas = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))

    # Layers are stored top-most first (index 0 = top), so composite in reverse order
    for layer in reversed(drawing.layers):
        if not layer.visible or layer.opacity <= 0.0:
            continue
        layer_img = render_layer(
            layer,
            width=drawing.width,
            height=drawing.height,
            scale=scale,
            tint_color=tint_color,
        )
        canvas = Image.alpha_composite(canvas, layer_img)

    return canvas


class FrameCompositorCache:
    """Bounded LRU cache of composited drawing images keyed by (drawing_id, version, scale, bg, tint)."""

    def __init__(self, max_entries: int = 64) -> None:
        self._max_entries = max_entries
        self._cache: OrderedDict[tuple, Image.Image] = OrderedDict()

    def get_composited(
        self,
        drawing: DrawingData,
        scale: float = 1.0,
        include_background: bool = True,
        tint_color: str | None = None,
    ) -> Image.Image:
        key = (drawing.id, drawing.version, round(scale, 3), include_background, tint_color)
        cached = self._cache.get(key)
        if cached is not None:
            self._cache.move_to_end(key)
            return cached

        img = composite_drawing(
            drawing,
            scale=scale,
            include_background=include_background,
            tint_color=tint_color,
        )
        self._cache[key] = img
        if len(self._cache) > self._max_entries:
            self._cache.popitem(last=False)
        return img

    def clear(self) -> None:
        self._cache.clear()
