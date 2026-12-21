"""Crisp retina-ready procedural vector icon system with uniform stroke weight."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap


def studio_icon(name: str, color_hex: str = "#B2BAC9", size: int = 16) -> QIcon:
    """Render a Retina 2x crisp geometric vector icon without external SVG assets or emoji."""
    dpr = 2
    px_size = size * dpr
    pixmap = QPixmap(px_size, px_size)
    pixmap.fill(Qt.GlobalColor.transparent)
    pixmap.setDevicePixelRatio(dpr)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    pen = QPen(
        QColor(color_hex),
        1.6,
        Qt.PenStyle.SolidLine,
        Qt.PenCapStyle.RoundCap,
        Qt.PenJoinStyle.RoundJoin,
    )
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    s = float(size)
    m = 2.5

    if name == "home":
        path = QPainterPath()
        path.moveTo(m, s * 0.52)
        path.lineTo(s * 0.5, m)
        path.lineTo(s - m, s * 0.52)
        painter.drawPath(path)
        painter.drawRect(QRectF(s * 0.25, s * 0.48, s * 0.5, s - m - s * 0.48))
    elif name == "story":
        painter.drawRoundedRect(QRectF(m + 1, m, s - 2 * m - 2, s - 2 * m), 2, 2)
        for y in (0.36, 0.52, 0.68):
            painter.drawLine(QPointF(s * 0.32, s * y), QPointF(s * 0.68, s * y))
    elif name == "storyboard":
        w = (s - 2 * m - 2) / 2
        painter.drawRect(QRectF(m, m + 1, w, w * 0.8))
        painter.drawRect(QRectF(m + w + 2, m + 1, w, w * 0.8))
        painter.drawRect(QRectF(m, m + w + 2, w, w * 0.8))
        painter.drawRect(QRectF(m + w + 2, m + w + 2, w, w * 0.8))
    elif name == "character":
        painter.drawEllipse(QPointF(s * 0.5, s * 0.34), s * 0.18, s * 0.18)
        path = QPainterPath()
        path.moveTo(s * 0.22, s - m)
        path.quadTo(s * 0.5, s * 0.56, s * 0.78, s - m)
        painter.drawPath(path)
    elif name == "canvas":
        painter.drawRoundedRect(QRectF(m, m + 1, s - 2 * m, s - 2 * m - 2), 2, 2)
        painter.drawLine(QPointF(s * 0.3, s * 0.68), QPointF(s * 0.68, s * 0.32))
    elif name == "assets":
        painter.drawRoundedRect(QRectF(m, m + 2, s - 2 * m, s - 2 * m - 2), 2, 2)
        painter.drawLine(QPointF(m, s * 0.42), QPointF(s - m, s * 0.42))
    elif name == "export":
        painter.drawLine(QPointF(s * 0.5, s * 0.68), QPointF(s * 0.5, m))
        painter.drawLine(QPointF(s * 0.32, s * 0.38), QPointF(s * 0.5, m))
        painter.drawLine(QPointF(s * 0.68, s * 0.38), QPointF(s * 0.5, m))
        painter.drawLine(QPointF(m, s - m), QPointF(s - m, s - m))
    elif name == "models":
        painter.drawRoundedRect(QRectF(s * 0.26, s * 0.26, s * 0.48, s * 0.48), 2, 2)
        for pos in (0.38, 0.62):
            painter.drawLine(QPointF(s * pos, m), QPointF(s * pos, s * 0.26))
            painter.drawLine(QPointF(s * pos, s * 0.74), QPointF(s * pos, s - m))
            painter.drawLine(QPointF(m, s * pos), QPointF(s * 0.26, s * pos))
            painter.drawLine(QPointF(s * 0.74, s * pos), QPointF(s - m, s * pos))
    elif name == "help":
        painter.drawEllipse(QRectF(m, m, s - 2 * m, s - 2 * m))
        painter.drawArc(QRectF(s * 0.36, s * 0.3, s * 0.28, s * 0.24), 0, 220 * 16)
        painter.drawPoint(QPointF(s * 0.5, s * 0.72))
    elif name == "diagnostics":
        path = QPainterPath()
        path.moveTo(m, s * 0.54)
        path.lineTo(s * 0.34, s * 0.54)
        path.lineTo(s * 0.44, s * 0.26)
        path.lineTo(s * 0.58, s * 0.78)
        path.lineTo(s * 0.68, s * 0.54)
        path.lineTo(s - m, s * 0.54)
        painter.drawPath(path)
    elif name == "settings":
        painter.drawEllipse(QPointF(s * 0.5, s * 0.5), s * 0.2, s * 0.2)
        painter.drawEllipse(QPointF(s * 0.5, s * 0.5), s * 0.36, s * 0.36)
    elif name == "play":
        path = QPainterPath()
        path.moveTo(s * 0.32, m + 1)
        path.lineTo(s * 0.76, s * 0.5)
        path.lineTo(s * 0.32, s - m - 1)
        path.closeSubpath()
        painter.drawPath(path)
    elif name == "stop":
        painter.drawRect(QRectF(s * 0.28, s * 0.28, s * 0.44, s * 0.44))
    elif name == "plus":
        painter.drawLine(QPointF(s * 0.5, m + 1), QPointF(s * 0.5, s - m - 1))
        painter.drawLine(QPointF(m + 1, s * 0.5), QPointF(s - m - 1, s * 0.5))
    elif name == "lock":
        painter.drawRoundedRect(QRectF(s * 0.26, s * 0.48, s * 0.48, s * 0.36), 1.5, 1.5)
        painter.drawArc(QRectF(s * 0.34, s * 0.22, s * 0.32, s * 0.36), 0, 180 * 16)
    elif name == "onion":
        painter.drawEllipse(QPointF(s * 0.44, s * 0.5), s * 0.24, s * 0.24)
        painter.drawEllipse(QPointF(s * 0.58, s * 0.5), s * 0.24, s * 0.24)
    else:
        painter.drawEllipse(QRectF(m + 1, m + 1, s - 2 * m - 2, s - 2 * m - 2))

    painter.end()
    return QIcon(pixmap)
