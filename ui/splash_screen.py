"""Ajuobaa Splash Screen with brand icon, wordmark, and Reduce Motion compliance."""

from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QFont, QGuiApplication, QPainter, QPixmap
from PySide6.QtWidgets import QSplashScreen, QWidget

from core.constants import (
    APP_NAME,
    APP_SUBTITLE,
    APP_TAGLINE_PRIMARY,
    APP_VERSION,
    brand_assets_dir,
)


def build_splash_pixmap() -> QPixmap:
    """Render a crisp 540x300 Retina splash card featuring the Ajuobaa icon and brand identity."""
    dpr = 2
    w, h = 540, 300
    pix = QPixmap(w * dpr, h * dpr)
    pix.setDevicePixelRatio(dpr)
    pix.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

    # Deep midnight indigo studio card
    painter.setBrush(QColor("#0F1528"))
    painter.setPen(QColor("#283666"))
    painter.drawRoundedRect(2, 2, w - 4, h - 4, 18, 18)

    # Draw Ajuobaa icon on left
    icon_path = brand_assets_dir() / "icons" / "app-icon-1024.png"
    if icon_path.exists():
        icon_pix = QPixmap(str(icon_path))
        if not icon_pix.isNull():
            painter.drawPixmap(38, 66, 168, 168, icon_pix)

    # Wordmark & Positioning
    title_font = QFont(".AppleSystemUIFont", 34, QFont.Weight.Bold)
    painter.setFont(title_font)
    painter.setPen(QColor("#F8FAFC"))
    painter.drawText(232, 114, APP_NAME)

    tag_font = QFont(".AppleSystemUIFont", 14, QFont.Weight.DemiBold)
    painter.setFont(tag_font)
    painter.setPen(QColor("#FBBF24"))
    painter.drawText(234, 144, APP_TAGLINE_PRIMARY)

    sub_font = QFont(".AppleSystemUIFont", 12, QFont.Weight.Normal)
    painter.setFont(sub_font)
    painter.setPen(QColor("#B4BDD0"))
    painter.drawText(234, 174, APP_SUBTITLE)

    ver_font = QFont(".AppleSystemUIFont", 11, QFont.Weight.Medium)
    painter.setFont(ver_font)
    painter.setPen(QColor("#60A5FA"))
    painter.drawText(234, 216, f"Version {APP_VERSION}  •  100% Local Apple Silicon Studio")

    painter.end()
    return pix


class AjuobaaSplashScreen(QSplashScreen):
    """Non-blocking startup splash card that closes cleanly once the main window is ready."""

    def __init__(self) -> None:
        super().__init__(build_splash_pixmap(), Qt.WindowType.WindowStaysOnTopHint)
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAccessibleName("Ajuobaa Splash Screen")

    @staticmethod
    def should_show(reduced_motion: bool = False) -> bool:
        if reduced_motion:
            return False
        platform_name = QGuiApplication.platformName().lower()
        return platform_name not in ("offscreen", "minimal")

    def show_briefly(self, main_window: QWidget, duration_ms: int = 650) -> None:
        self.show()
        QGuiApplication.processEvents()
        QTimer.singleShot(duration_ms, lambda: self.finish(main_window))
