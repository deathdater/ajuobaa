"""Shared byte-bounded QImage and thumbnail cache eliminating redundant PIL->QImage copies."""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass

from PIL import Image
from PySide6.QtGui import QImage

from animation.frame_compositor import composite_drawing
from core.schemas import DrawingData


def pil_to_qimage(img: Image.Image) -> QImage:
    """Convert an RGBA PIL Image into an owned, immutable QImage buffer."""
    rgba = img.convert("RGBA")
    data = rgba.tobytes("raw", "RGBA")
    qimg = QImage(
        data,
        rgba.width,
        rgba.height,
        rgba.width * 4,
        QImage.Format.Format_RGBA8888,
    )
    return qimg.copy()


@dataclass(frozen=True)
class ImageCacheStats:
    entries: int
    thumbnails: int
    total_bytes_mb: float
    limit_mb: float
    hits: int
    misses: int


class SharedImageBufferManager:
    """Byte-bounded LRU cache for composited QImage frames and 160x90 thumbnails."""

    def __init__(self, max_megabytes: float = 256.0) -> None:
        self._limit_bytes = max(16, int(max_megabytes)) * 1024 * 1024
        self._cache: OrderedDict[tuple, QImage] = OrderedDict()
        self._thumb_cache: OrderedDict[tuple, QImage] = OrderedDict()
        self._current_bytes: int = 0
        self._hits: int = 0
        self._misses: int = 0

    def set_limit_mb(self, max_megabytes: float) -> None:
        self._limit_bytes = max(16, int(max_megabytes)) * 1024 * 1024
        self._evict_to_budget(self._limit_bytes)

    def get_qimage(
        self,
        drawing: DrawingData,
        scale: float = 1.0,
        include_background: bool = False,
        tint_color: str | None = None,
    ) -> QImage:
        key = (
            drawing.id,
            drawing.version,
            round(scale, 2),
            include_background,
            tint_color,
        )
        cached = self._cache.get(key)
        if cached is not None:
            self._hits += 1
            self._cache.move_to_end(key)
            return cached

        self._misses += 1
        pil_img = composite_drawing(
            drawing,
            scale=scale,
            include_background=include_background,
            tint_color=tint_color,
        )
        qimg = pil_to_qimage(pil_img)
        byte_cost = qimg.sizeInBytes()
        self._evict_to_budget(max(0, self._limit_bytes - byte_cost))
        self._cache[key] = qimg
        self._current_bytes += byte_cost
        return qimg

    def get_thumbnail(self, drawing: DrawingData, width: int = 160) -> QImage:
        key = (drawing.id, drawing.version, width)
        cached = self._thumb_cache.get(key)
        if cached is not None:
            self._thumb_cache.move_to_end(key)
            return cached

        scale = max(0.05, min(0.5, width / max(1, drawing.width)))
        pil_img = composite_drawing(drawing, scale=scale, include_background=True)
        qimg = pil_to_qimage(pil_img)
        self._thumb_cache[key] = qimg
        while len(self._thumb_cache) > 128:
            self._thumb_cache.popitem(last=False)
        return qimg

    def _evict_to_budget(self, target_bytes: int) -> None:
        while self._cache and self._current_bytes > target_bytes:
            _, evicted = self._cache.popitem(last=False)
            self._current_bytes = max(0, self._current_bytes - evicted.sizeInBytes())

    def trim_under_pressure(self, retain_ratio: float = 0.25) -> None:
        """Evict non-essential cached QImages when unified memory pressure rises."""
        target = int(self._current_bytes * max(0.0, min(1.0, retain_ratio)))
        self._evict_to_budget(target)
        self._thumb_cache.clear()

    def clear(self) -> None:
        self._cache.clear()
        self._thumb_cache.clear()
        self._current_bytes = 0

    def stats(self) -> ImageCacheStats:
        return ImageCacheStats(
            entries=len(self._cache),
            thumbnails=len(self._thumb_cache),
            total_bytes_mb=round(self._current_bytes / (1024 * 1024), 2),
            limit_mb=round(self._limit_bytes / (1024 * 1024), 1),
            hits=self._hits,
            misses=self._misses,
        )
