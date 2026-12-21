"""Custom QPainter drawing canvas with shared QImage buffer cache, dirty-region cursor updates, and proxy scaling."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRect, QRectF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QWheelEvent,
)
from PySide6.QtWidgets import QWidget

from animation.onion_skin import OnionGhost
from core.constants import DEFAULT_BRUSH_COLOR, DEFAULT_BRUSH_OPACITY, DEFAULT_BRUSH_SIZE
from core.schemas import DrawingData, StrokeData, StrokePoint, ToolType
from ui.image_cache import SharedImageBufferManager, pil_to_qimage

__all__ = ["DrawingCanvas", "pil_to_qimage"]


class DrawingCanvas(QWidget):
    """Interactive hand-drawn 2D animation canvas optimized for Apple Silicon unified memory."""

    stroke_committed = Signal(object)  # Emits StrokeData
    zoom_changed = Signal(float)

    def __init__(
        self,
        image_cache: SharedImageBufferManager | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMinimumSize(480, 320)
        self.setAccessibleName("Animation Drawing Canvas")
        self.setAccessibleDescription(
            "Central traditional 2D drawing paper. Drag to draw strokes, hold Space and drag to pan, scroll wheel to zoom."
        )

        self._drawing: DrawingData | None = None
        self._active_layer_id: str | None = None
        self._onion_ghosts: list[OnionGhost] = []
        self._image_cache = image_cache or SharedImageBufferManager(max_megabytes=256.0)
        self._preview_scale: float = 1.0
        self._surround_color = QColor("#101216")

        # Tool state
        self.tool: ToolType = ToolType.PENCIL
        self.brush_color: str = DEFAULT_BRUSH_COLOR
        self.brush_size: float = DEFAULT_BRUSH_SIZE
        self.brush_opacity: float = DEFAULT_BRUSH_OPACITY
        self.brush_smoothing: float = 0.5

        # Viewport state
        self._zoom: float = 0.65
        self._pan_offset = QPointF(0.0, 0.0)
        self.show_grid: bool = False
        self.show_safe_area: bool = True

        # Interactive stroke / pan tracking
        self._is_drawing: bool = False
        self._is_panning: bool = False
        self._space_held: bool = False
        self._last_pan_pos = QPointF()
        self._active_points: list[StrokePoint] = []
        self._cursor_widget_pos: QPointF | None = None

    @property
    def zoom(self) -> float:
        return self._zoom

    @property
    def image_cache(self) -> SharedImageBufferManager:
        return self._image_cache

    def set_preview_scale(self, scale: float) -> None:
        self._preview_scale = max(0.25, min(1.0, scale))
        self.update()

    def set_surround_color(self, hex_color: str) -> None:
        self._surround_color = QColor(hex_color)
        self.update()

    def set_drawing(
        self,
        drawing: DrawingData | None,
        active_layer_id: str | None = None,
        onion_ghosts: list[OnionGhost] | None = None,
    ) -> None:
        self._drawing = drawing
        self._active_layer_id = active_layer_id
        self._onion_ghosts = onion_ghosts or []
        self.update()

    def set_onion_ghosts(self, ghosts: list[OnionGhost]) -> None:
        self._onion_ghosts = ghosts
        self.update()

    def set_active_layer_id(self, layer_id: str | None) -> None:
        self._active_layer_id = layer_id

    def invalidate_cache(self) -> None:
        self._image_cache.clear()
        self.update()

    def fit_to_view(self) -> None:
        if self._drawing is None:
            return
        margin = 40.0
        avail_w = max(100.0, self.width() - margin * 2)
        avail_h = max(100.0, self.height() - margin * 2)
        scale_x = avail_w / self._drawing.width
        scale_y = avail_h / self._drawing.height
        self._zoom = max(0.1, min(4.0, min(scale_x, scale_y)))
        self._pan_offset = QPointF(0.0, 0.0)
        self.zoom_changed.emit(self._zoom)
        self.update()

    def set_zoom(self, zoom: float) -> None:
        self._zoom = max(0.1, min(6.0, zoom))
        self.zoom_changed.emit(self._zoom)
        self.update()

    def _canvas_rect(self) -> QRectF:
        if self._drawing is None:
            return QRectF()
        w = self._drawing.width * self._zoom
        h = self._drawing.height * self._zoom
        cx = self.width() / 2.0 + self._pan_offset.x()
        cy = self.height() / 2.0 + self._pan_offset.y()
        return QRectF(cx - w / 2.0, cy - h / 2.0, w, h)

    def _cursor_dirty_rect(self, center: QPointF | None) -> QRect:
        if center is None:
            return QRect()
        pad = int(max(12.0, (self.brush_size * self._zoom) * 0.75 + 8.0))
        return QRect(int(center.x()) - pad, int(center.y()) - pad, pad * 2, pad * 2)

    def widget_to_canvas(self, pos: QPointF) -> QPointF:
        rect = self._canvas_rect()
        if rect.width() <= 0 or rect.height() <= 0 or self._drawing is None:
            return QPointF(0.0, 0.0)
        x = (pos.x() - rect.left()) / self._zoom
        y = (pos.y() - rect.top()) / self._zoom
        return QPointF(x, y)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        painter.fillRect(self.rect(), self._surround_color)

        if self._drawing is None:
            painter.setPen(QColor("#7E8799"))
            painter.drawText(
                self.rect(),
                Qt.AlignmentFlag.AlignCenter,
                "Create or open a project in Home to begin animating.",
            )
            return

        rect = self._canvas_rect()

        # Subtle paper shadow
        painter.fillRect(rect.translated(0, 4), QColor(0, 0, 0, 55))

        # High-contrast animation paper background
        painter.fillRect(rect, QColor(self._drawing.background_color))

        # 1. Cached Onion Skin ghosts (zero redundant PIL->QImage allocation)
        for ghost in self._onion_ghosts:
            qimg = self._image_cache.get_qimage(
                ghost.drawing,
                scale=self._preview_scale,
                include_background=False,
                tint_color=ghost.tint_color,
            )
            painter.save()
            painter.setOpacity(ghost.opacity)
            painter.drawImage(rect, qimg)
            painter.restore()

        # 2. Cached active drawing committed layers
        main_qimg = self._image_cache.get_qimage(
            self._drawing,
            scale=self._preview_scale,
            include_background=False,
        )
        painter.drawImage(rect, main_qimg)

        # 3. Live in-progress stroke preview
        if self._is_drawing and self._active_points:
            painter.save()
            painter.setClipRect(rect)
            if self.tool == ToolType.ERASER:
                pen_color = QColor(self._drawing.background_color)
            else:
                pen_color = QColor(self.brush_color)
                pen_color.setAlphaF(self.brush_opacity)
            pen = QPen(
                pen_color,
                max(1.0, self.brush_size * self._zoom),
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap,
                Qt.PenJoinStyle.RoundJoin,
            )
            painter.setPen(pen)
            if len(self._active_points) == 1:
                p = self._active_points[0]
                painter.drawPoint(
                    QPointF(rect.left() + p.x * self._zoom, rect.top() + p.y * self._zoom)
                )
            else:
                path = QPainterPath()
                first = self._active_points[0]
                path.moveTo(
                    rect.left() + first.x * self._zoom,
                    rect.top() + first.y * self._zoom,
                )
                for p in self._active_points[1:]:
                    path.lineTo(
                        rect.left() + p.x * self._zoom,
                        rect.top() + p.y * self._zoom,
                    )
                painter.drawPath(path)
            painter.restore()

        # 4. Optional grid overlay
        if self.show_grid:
            painter.save()
            painter.setPen(QPen(QColor(120, 130, 150, 50), 1.0))
            step = 64.0
            x = step
            while x < self._drawing.width:
                wx = rect.left() + x * self._zoom
                painter.drawLine(QPointF(wx, rect.top()), QPointF(wx, rect.bottom()))
                x += step
            y = step
            while y < self._drawing.height:
                wy = rect.top() + y * self._zoom
                painter.drawLine(QPointF(rect.left(), wy), QPointF(rect.right(), wy))
                y += step
            painter.restore()

        # 5. Subtle broadcast title/action safe-area guide
        if self.show_safe_area:
            painter.save()
            painter.setPen(QPen(QColor(59, 130, 246, 48), 1.0, Qt.PenStyle.DashLine))
            inset_x = rect.width() * 0.05
            inset_y = rect.height() * 0.05
            painter.drawRect(rect.adjusted(inset_x, inset_y, -inset_x, -inset_y))
            painter.restore()

        painter.setPen(QPen(QColor("#383F4E"), 1.0))
        painter.drawRect(rect)

        # Brush cursor preview
        if self._cursor_widget_pos is not None and rect.contains(self._cursor_widget_pos):
            radius = max(2.0, (self.brush_size * self._zoom) / 2.0)
            cursor_pen = QPen(
                QColor("#EF4444") if self.tool == ToolType.ERASER else QColor("#3B82F6"),
                1.0,
            )
            painter.setPen(cursor_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(self._cursor_widget_pos, radius, radius)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if self._drawing is None:
            return
        pos = event.position()
        if (
            event.button() == Qt.MouseButton.MiddleButton
            or (event.button() == Qt.MouseButton.LeftButton and self._space_held)
        ):
            self._is_panning = True
            self._last_pan_pos = pos
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            return

        if event.button() == Qt.MouseButton.LeftButton:
            cpos = self.widget_to_canvas(pos)
            self._is_drawing = True
            self._active_points = [StrokePoint(x=cpos.x(), y=cpos.y(), pressure=1.0)]
            self.update()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        old_cursor = self._cursor_widget_pos
        pos = event.position()
        self._cursor_widget_pos = pos

        if self._is_panning:
            delta = pos - self._last_pan_pos
            self._pan_offset += delta
            self._last_pan_pos = pos
            self.update()
            return

        if self._is_drawing:
            cpos = self.widget_to_canvas(pos)
            if self._active_points:
                last = self._active_points[-1]
                dx = cpos.x() - last.x
                dy = cpos.y() - last.y
                dist = (dx * dx + dy * dy) ** 0.5
                if dist < 1.2:
                    return
                pressure = max(0.35, min(1.0, 1.0 - (dist / 80.0)))
            else:
                pressure = 1.0
            self._active_points.append(
                StrokePoint(x=cpos.x(), y=cpos.y(), pressure=pressure)
            )
            self.update()
            return

        # Dirty-region update for hover cursor only
        dirty = self._cursor_dirty_rect(old_cursor).united(self._cursor_dirty_rect(pos))
        if dirty.isValid():
            self.update(dirty)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._is_panning and event.button() in (
            Qt.MouseButton.MiddleButton,
            Qt.MouseButton.LeftButton,
        ):
            self._is_panning = False
            self.unsetCursor()
            return

        if self._is_drawing and event.button() == Qt.MouseButton.LeftButton:
            self._is_drawing = False
            if self._active_points:
                stroke = StrokeData(
                    tool=self.tool,
                    points=list(self._active_points),
                    color=self.brush_color,
                    size=self.brush_size,
                    opacity=self.brush_opacity,
                    smoothing=self.brush_smoothing,
                )
                self._active_points.clear()
                self.stroke_committed.emit(stroke)
            self.update()

    def wheelEvent(self, event: QWheelEvent) -> None:
        delta = event.angleDelta().y()
        if delta == 0:
            return
        factor = 1.12 if delta > 0 else 1.0 / 1.12
        self.set_zoom(self._zoom * factor)

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Space and not event.isAutoRepeat():
            self._space_held = True
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Space and not event.isAutoRepeat():
            self._space_held = False
        super().keyReleaseEvent(event)
