"""Semantic macOS design system: Dark, Light, and System tokens, typography, and QSS builder."""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication


class AppearanceMode(str, Enum):
    DARK = "dark"
    LIGHT = "light"
    SYSTEM = "system"


ACCENT_PRESETS: dict[str, tuple[str, str]] = {
    "blue": ("#2563EB", "#3B82F6"),
    "amber": ("#D97706", "#F59E0B"),
    "indigo": ("#4F46E5", "#6366F1"),
    "teal": ("#0D9488", "#14B8A6"),
    "rose": ("#E11D48", "#F43F5E"),
}


@dataclass(frozen=True)
class DesignTokens:
    name: str
    is_dark: bool
    brand_primary: str
    brand_secondary: str

    # Layered surfaces
    bg_main: str
    bg_sidebar: str
    bg_inspector: str
    bg_canvas_surround: str
    bg_timeline: str
    bg_elevated: str
    bg_input: str

    # Typography colours
    text_primary: str
    text_secondary: str
    text_muted: str
    text_on_accent: str

    # Borders & separators
    border_subtle: str
    border_strong: str
    separator: str

    # Interactive & semantic states
    accent: str
    accent_hover: str
    selection_bg: str
    focus_ring: str

    success: str
    success_bg: str
    warning: str
    warning_bg: str
    error: str
    error_bg: str
    info: str
    info_bg: str

    disabled_bg: str
    disabled_text: str


DARK_TOKENS = DesignTokens(
    name="Ajuobaa Midnight",
    is_dark=True,
    brand_primary="#2563EB",
    brand_secondary="#F59E0B",
    bg_main="#141720",
    bg_sidebar="#10131B",
    bg_inspector="#181C26",
    bg_canvas_surround="#0D1017",
    bg_timeline="#161A23",
    bg_elevated="#1F2432",
    bg_input="#12151E",
    text_primary="#EFF2F8",
    text_secondary="#B4BDD0",
    text_muted="#7D879C",
    text_on_accent="#FFFFFF",
    border_subtle="#262C3C",
    border_strong="#374055",
    separator="#222736",
    accent="#2563EB",
    accent_hover="#3B82F6",
    selection_bg="#1F366D",
    focus_ring="#F59E0B",
    success="#4ADE80",
    success_bg="#143824",
    warning="#FBBF24",
    warning_bg="#3E2C12",
    error="#F87171",
    error_bg="#42181B",
    info="#60A5FA",
    info_bg="#172B4D",
    disabled_bg="#171B24",
    disabled_text="#5B6374",
)

LIGHT_TOKENS = DesignTokens(
    name="Ajuobaa Paper",
    is_dark=False,
    brand_primary="#1D4ED8",
    brand_secondary="#D97706",
    bg_main="#F5F6FA",
    bg_sidebar="#EBEEF5",
    bg_inspector="#F9FAFC",
    bg_canvas_surround="#DFE4EE",
    bg_timeline="#EEF1F7",
    bg_elevated="#FFFFFF",
    bg_input="#FFFFFF",
    text_primary="#141824",
    text_secondary="#434C5E",
    text_muted="#6C768B",
    text_on_accent="#FFFFFF",
    border_subtle="#D4DAE6",
    border_strong="#B6C0D2",
    separator="#DCE1EC",
    accent="#2563EB",
    accent_hover="#1D4ED8",
    selection_bg="#DBEAFE",
    focus_ring="#D97706",
    success="#15803D",
    success_bg="#DCFCE7",
    warning="#B45309",
    warning_bg="#FEF3C7",
    error="#B91C1C",
    error_bg="#FEE2E2",
    info="#1D4ED8",
    info_bg="#DBEAFE",
    disabled_bg="#E8EBF2",
    disabled_text="#9AA3B5",
)


def detect_system_dark_mode() -> bool:
    """Detect macOS Dark vs Light appearance using Qt 6 styleHints with palette fallback."""
    app = QGuiApplication.instance()
    if app is None:
        return True
    try:
        hints = QGuiApplication.styleHints()
        scheme = hints.colorScheme()
        if scheme == Qt.ColorScheme.Light:
            return False
        if scheme == Qt.ColorScheme.Dark:
            return True
    except AttributeError:
        pass
    win_color: QColor = app.palette().window().color()
    return win_color.lightness() < 128


def resolve_tokens(
    mode: AppearanceMode | str = AppearanceMode.DARK,
    accent_key: str = "blue",
) -> DesignTokens:
    """Return concrete semantic tokens for the selected appearance mode and accent preset."""
    parsed = AppearanceMode(mode) if not isinstance(mode, AppearanceMode) else mode
    if parsed == AppearanceMode.SYSTEM:
        base = DARK_TOKENS if detect_system_dark_mode() else LIGHT_TOKENS
    elif parsed == AppearanceMode.LIGHT:
        base = LIGHT_TOKENS
    else:
        base = DARK_TOKENS

    acc, acc_hover = ACCENT_PRESETS.get(accent_key, ACCENT_PRESETS["blue"])
    return replace(base, accent=acc, accent_hover=acc_hover, focus_ring=acc_hover)


def build_stylesheet(tokens: DesignTokens, ui_scale: float = 1.0) -> str:
    """Compile semantic design tokens and typography scale into an application QSS stylesheet."""
    scale = max(0.85, min(1.35, ui_scale))
    base_px = int(round(13 * scale))
    small_px = int(round(11 * scale))
    title_px = int(round(16 * scale))
    section_px = int(round(12 * scale))

    t = tokens
    return f"""
QMainWindow, QDialog, QWidget {{
    background-color: {t.bg_main};
    color: {t.text_primary};
    font-family: ".AppleSystemUIFont", "Helvetica Neue", "Arial";
    font-size: {base_px}px;
}}

QWidget#WorkspaceSidebar {{
    background-color: {t.bg_sidebar};
    border-right: 1px solid {t.border_subtle};
}}

QWidget#InspectorSurface {{
    background-color: {t.bg_inspector};
    border-left: 1px solid {t.border_subtle};
}}

QWidget#TimelineSurface {{
    background-color: {t.bg_timeline};
    border-top: 1px solid {t.border_subtle};
}}

QWidget#BreadcrumbHeader {{
    background-color: {t.bg_elevated};
    border-bottom: 1px solid {t.border_subtle};
}}

QLabel[typoRole="workspaceTitle"] {{
    font-size: {title_px}px;
    font-weight: 700;
    color: {t.text_primary};
}}

QLabel[typoRole="sectionHeading"] {{
    font-size: {section_px}px;
    font-weight: 600;
    color: {t.text_secondary};
}}

QLabel[typoRole="muted"] {{
    font-size: {small_px}px;
    color: {t.text_muted};
}}

QLabel[badgeRole="success"] {{
    background-color: {t.success_bg};
    color: {t.success};
    border: 1px solid {t.success};
    padding: 2px 10px;
    border-radius: 10px;
    font-size: {small_px}px;
    font-weight: 600;
}}

QLabel[badgeRole="warning"] {{
    background-color: {t.warning_bg};
    color: {t.warning};
    border: 1px solid {t.warning};
    padding: 2px 10px;
    border-radius: 10px;
    font-size: {small_px}px;
    font-weight: 600;
}}

QLabel[badgeRole="info"] {{
    background-color: {t.info_bg};
    color: {t.info};
    border: 1px solid {t.info};
    padding: 2px 10px;
    border-radius: 10px;
    font-size: {small_px}px;
    font-weight: 600;
}}

QLabel[badgeRole="error"] {{
    background-color: {t.error_bg};
    color: {t.error};
    border: 1px solid {t.error};
    padding: 2px 10px;
    border-radius: 10px;
    font-size: {small_px}px;
    font-weight: 600;
}}

QLabel[badgeRole="neutral"] {{
    background-color: {t.bg_elevated};
    color: {t.text_secondary};
    border: 1px solid {t.border_subtle};
    padding: 2px 10px;
    border-radius: 10px;
    font-size: {small_px}px;
}}

QMenuBar {{
    background-color: {t.bg_sidebar};
    color: {t.text_primary};
    border-bottom: 1px solid {t.border_subtle};
}}

QMenuBar::item:selected {{
    background-color: {t.bg_elevated};
}}

QMenu {{
    background-color: {t.bg_elevated};
    border: 1px solid {t.border_strong};
    padding: 4px;
}}

QMenu::item {{
    padding: 6px 24px 6px 12px;
    border-radius: 5px;
}}

QMenu::item:selected {{
    background-color: {t.accent};
    color: {t.text_on_accent};
}}

QToolBar {{
    background-color: {t.bg_sidebar};
    border-bottom: 1px solid {t.border_subtle};
    spacing: 5px;
    padding: 4px 8px;
}}

QToolButton {{
    background-color: transparent;
    color: {t.text_primary};
    border: 1px solid transparent;
    border-radius: 6px;
    padding: 5px 9px;
}}

QToolButton:hover {{
    background-color: {t.bg_elevated};
    border-color: {t.border_subtle};
}}

QToolButton:checked, QToolButton:pressed {{
    background-color: {t.accent};
    color: {t.text_on_accent};
    border-color: {t.accent_hover};
}}

QToolButton:focus {{
    border: 1px solid {t.focus_ring};
}}

QPushButton {{
    background-color: {t.bg_elevated};
    color: {t.text_primary};
    border: 1px solid {t.border_strong};
    border-radius: 6px;
    padding: 5px 12px;
}}

QPushButton:hover {{
    border-color: {t.accent_hover};
}}

QPushButton:focus {{
    border: 2px solid {t.focus_ring};
}}

QPushButton:pressed, QPushButton:checked {{
    background-color: {t.accent};
    color: {t.text_on_accent};
    border-color: {t.accent_hover};
}}

QPushButton[buttonRole="primary"] {{
    background-color: {t.accent};
    color: {t.text_on_accent};
    border: 1px solid {t.accent_hover};
    font-weight: 600;
}}

QPushButton[buttonRole="primary"]:hover {{
    background-color: {t.accent_hover};
}}

QPushButton[buttonRole="navRail"] {{
    text-align: left;
    padding: 7px 10px;
    border-radius: 6px;
    border: 1px solid transparent;
    background-color: transparent;
    color: {t.text_secondary};
}}

QPushButton[buttonRole="navRail"]:hover {{
    background-color: {t.bg_elevated};
    color: {t.text_primary};
}}

QPushButton[buttonRole="navRail"]:checked {{
    background-color: {t.selection_bg};
    color: {t.text_primary};
    border: 1px solid {t.accent};
    font-weight: 600;
}}

QPushButton:disabled {{
    background-color: {t.disabled_bg};
    color: {t.disabled_text};
    border-color: {t.border_subtle};
}}

QGroupBox {{
    border: 1px solid {t.border_subtle};
    border-radius: 7px;
    margin-top: 10px;
    padding: 10px 8px 8px 8px;
    font-weight: 600;
    color: {t.text_secondary};
}}

QGroupBox::title {{
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 4px;
}}

QListWidget, QTreeWidget, QPlainTextEdit, QTextBrowser {{
    background-color: {t.bg_input};
    color: {t.text_primary};
    border: 1px solid {t.border_subtle};
    border-radius: 6px;
    outline: none;
}}

QListWidget::item {{
    padding: 6px 8px;
    border-radius: 5px;
    margin: 1px 2px;
}}

QListWidget::item:selected {{
    background-color: {t.selection_bg};
    color: {t.text_primary};
}}

QSlider::groove:horizontal {{
    height: 4px;
    background: {t.border_strong};
    border-radius: 2px;
}}

QSlider::handle:horizontal {{
    background: {t.accent};
    width: 14px;
    height: 14px;
    margin: -5px 0;
    border-radius: 7px;
}}

QSpinBox, QDoubleSpinBox, QComboBox, QLineEdit {{
    background-color: {t.bg_input};
    border: 1px solid {t.border_strong};
    border-radius: 5px;
    padding: 4px 8px;
    color: {t.text_primary};
}}

QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus, QLineEdit:focus, QPlainTextEdit:focus {{
    border: 1px solid {t.focus_ring};
}}

QTabWidget::pane {{
    border: 1px solid {t.border_subtle};
    background-color: {t.bg_main};
}}

QTabBar::tab {{
    background-color: {t.bg_sidebar};
    color: {t.text_secondary};
    padding: 6px 14px;
    border: 1px solid {t.border_subtle};
    border-bottom: none;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    margin-right: 2px;
}}

QTabBar::tab:selected {{
    background-color: {t.bg_main};
    color: {t.text_primary};
    font-weight: 600;
}}

QStatusBar {{
    background-color: {t.bg_sidebar};
    border-top: 1px solid {t.border_subtle};
    color: {t.text_secondary};
}}

QProgressBar {{
    background-color: {t.bg_input};
    border: 1px solid {t.border_subtle};
    border-radius: 4px;
    text-align: center;
    height: 16px;
}}

QProgressBar::chunk {{
    background-color: {t.accent};
    border-radius: 3px;
}}
"""
