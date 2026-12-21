"""Contextual right-side inspector with focused Draw vs Frame tabs, brush presets, and help links."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QColorDialog,
    QComboBox,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core.constants import DEFAULT_BRUSH_COLOR, DEFAULT_BRUSH_SIZE
from core.schemas import DrawingData, ToolType

ANIMATOR_SWATCHES = [
    ("#1A1A1A", "Ink Black"),
    ("#4B5563", "Graphite"),
    ("#2563EB", "Rough Blue"),
    ("#DC2626", "Ball Red"),
    ("#EA580C", "Warm Orange"),
    ("#16A34A", "Leaf Green"),
    ("#F59E0B", "Sun Yellow"),
    ("#F4C2A1", "Skin Tone"),
]

BRUSH_PRESETS = [
    ("Clean Ink Line (4 px)", ToolType.PENCIL, 4, 100, 55),
    ("Fine Detail Pen (2 px)", ToolType.PENCIL, 2, 100, 40),
    ("Rough Animator Blue (6 px)", ToolType.BRUSH, 6, 65, 50),
    ("Expressive Brush (12 px)", ToolType.BRUSH, 12, 95, 65),
    ("Soft Eraser (24 px)", ToolType.ERASER, 24, 100, 30),
]


class InspectorPanel(QWidget):
    """Contextual inspector separating drawing/brush properties from frame/onion-skin properties."""

    tool_changed = Signal(object)  # ToolType
    color_changed = Signal(str)
    brush_size_changed = Signal(float)
    brush_opacity_changed = Signal(float)
    brush_smoothing_changed = Signal(float)
    onion_settings_changed = Signal(int, int, float)
    help_requested = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("InspectorSurface")
        self.setFixedWidth(264)
        self.setAccessibleName("Contextual Inspector")
        self._current_color = DEFAULT_BRUSH_COLOR

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(8)

        header = QHBoxLayout()
        lbl = QLabel("INSPECTOR")
        lbl.setProperty("typoRole", "sectionHeading")
        header.addWidget(lbl)
        header.addStretch(1)
        help_btn = QPushButton("?")
        help_btn.setFixedWidth(28)
        help_btn.setToolTip("Open Drawing & Brush documentation")
        help_btn.setAccessibleName("Inspector Help")
        help_btn.clicked.connect(lambda: self.help_requested.emit("drawing_and_editing"))
        header.addWidget(help_btn)
        root.addLayout(header)

        self.context_tabs = QTabWidget()

        # --- Context Tab 1: Draw (Tools, Presets, Stroke, Colour) ---
        draw_tab = QWidget()
        d_layout = QVBoxLayout(draw_tab)
        d_layout.setContentsMargins(6, 8, 6, 6)
        d_layout.setSpacing(8)

        tool_group = QGroupBox("Tool")
        tool_layout = QHBoxLayout(tool_group)
        self.pencil_btn = QPushButton("Pencil")
        self.pencil_btn.setToolTip("Pencil (P): Crisp, uniform-width ink strokes")
        self.brush_btn = QPushButton("Brush")
        self.brush_btn.setToolTip("Brush (B): Speed/pressure-modulated expressive strokes")
        self.eraser_btn = QPushButton("Eraser")
        self.eraser_btn.setToolTip("Eraser (E): Non-destructively erases alpha on the active layer")
        for btn in (self.pencil_btn, self.brush_btn, self.eraser_btn):
            btn.setCheckable(True)
        self.pencil_btn.setChecked(True)

        self.pencil_btn.clicked.connect(lambda: self._select_tool(ToolType.PENCIL))
        self.brush_btn.clicked.connect(lambda: self._select_tool(ToolType.BRUSH))
        self.eraser_btn.clicked.connect(lambda: self._select_tool(ToolType.ERASER))
        tool_layout.addWidget(self.pencil_btn)
        tool_layout.addWidget(self.brush_btn)
        tool_layout.addWidget(self.eraser_btn)
        d_layout.addWidget(tool_group)

        preset_row = QHBoxLayout()
        preset_row.addWidget(QLabel("Preset:"))
        self.preset_combo = QComboBox()
        for label, *_ in BRUSH_PRESETS:
            self.preset_combo.addItem(label)
        self.preset_combo.currentIndexChanged.connect(self._apply_preset)
        preset_row.addWidget(self.preset_combo, stretch=1)
        d_layout.addLayout(preset_row)

        stroke_group = QGroupBox("Stroke")
        s_layout = QVBoxLayout(stroke_group)

        size_row = QHBoxLayout()
        size_row.addWidget(QLabel("Size"))
        self.size_label = QLabel(f"{int(DEFAULT_BRUSH_SIZE)} px")
        size_row.addStretch(1)
        size_row.addWidget(self.size_label)
        s_layout.addLayout(size_row)

        self.size_slider = QSlider(Qt.Orientation.Horizontal)
        self.size_slider.setRange(1, 80)
        self.size_slider.setValue(int(DEFAULT_BRUSH_SIZE))
        self.size_slider.setAccessibleName("Brush Size")
        self.size_slider.valueChanged.connect(self._on_size_changed)
        s_layout.addWidget(self.size_slider)

        op_row = QHBoxLayout()
        op_row.addWidget(QLabel("Opacity"))
        self.opacity_label = QLabel("100%")
        op_row.addStretch(1)
        op_row.addWidget(self.opacity_label)
        s_layout.addLayout(op_row)

        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(5, 100)
        self.opacity_slider.setValue(100)
        self.opacity_slider.setAccessibleName("Brush Opacity")
        self.opacity_slider.valueChanged.connect(self._on_opacity_changed)
        s_layout.addWidget(self.opacity_slider)

        sm_row = QHBoxLayout()
        sm_row.addWidget(QLabel("Smoothing"))
        self.smoothing_label = QLabel("50%")
        sm_row.addStretch(1)
        sm_row.addWidget(self.smoothing_label)
        s_layout.addLayout(sm_row)

        self.smoothing_slider = QSlider(Qt.Orientation.Horizontal)
        self.smoothing_slider.setRange(0, 100)
        self.smoothing_slider.setValue(50)
        self.smoothing_slider.setToolTip("Catmull-Rom spline smoothing applied while preserving raw points")
        self.smoothing_slider.setAccessibleName("Stroke Smoothing")
        self.smoothing_slider.valueChanged.connect(self._on_smoothing_changed)
        s_layout.addWidget(self.smoothing_slider)
        d_layout.addWidget(stroke_group)

        color_group = QGroupBox("Ink & Palette")
        c_layout = QVBoxLayout(color_group)
        self.color_preview_btn = QPushButton("Choose Colour...")
        self.color_preview_btn.setAccessibleName("Choose Ink Colour")
        self.color_preview_btn.clicked.connect(self._pick_custom_color)
        self._update_color_button()
        c_layout.addWidget(self.color_preview_btn)

        swatch_grid = QGridLayout()
        swatch_grid.setSpacing(5)
        for idx, (hex_col, tooltip) in enumerate(ANIMATOR_SWATCHES):
            sw = QPushButton()
            sw.setFixedSize(26, 26)
            sw.setToolTip(f"{tooltip} ({hex_col})")
            sw.setAccessibleName(f"Colour Swatch {tooltip}")
            sw.setStyleSheet(
                f"background-color: {hex_col}; border: 1px solid #525B70; border-radius: 4px;"
            )
            sw.clicked.connect(lambda _c=False, h=hex_col: self._set_color(h))
            swatch_grid.addWidget(sw, idx // 4, idx % 4)
        c_layout.addLayout(swatch_grid)
        d_layout.addWidget(color_group)
        d_layout.addStretch(1)

        # --- Context Tab 2: Frame & Onion Skin ---
        frame_tab = QWidget()
        f_layout = QVBoxLayout(frame_tab)
        f_layout.setContentsMargins(6, 8, 6, 6)
        f_layout.setSpacing(10)

        onion_group = QGroupBox("Onion Skin Reference")
        o_layout = QVBoxLayout(onion_group)

        prev_row = QHBoxLayout()
        prev_row.addWidget(QLabel("Previous Drawings"))
        self.prev_spin = QSpinBox()
        self.prev_spin.setRange(0, 5)
        self.prev_spin.setValue(2)
        self.prev_spin.setToolTip("Number of distinct earlier drawings shown in warm red")
        self.prev_spin.valueChanged.connect(self._emit_onion_settings)
        prev_row.addWidget(self.prev_spin)
        o_layout.addLayout(prev_row)

        next_row = QHBoxLayout()
        next_row.addWidget(QLabel("Next Drawings"))
        self.next_spin = QSpinBox()
        self.next_spin.setRange(0, 5)
        self.next_spin.setValue(2)
        self.next_spin.setToolTip("Number of distinct upcoming drawings shown in cool blue")
        self.next_spin.valueChanged.connect(self._emit_onion_settings)
        next_row.addWidget(self.next_spin)
        o_layout.addLayout(next_row)

        oop_row = QHBoxLayout()
        oop_row.addWidget(QLabel("Ghost Opacity"))
        self.onion_opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.onion_opacity_slider.setRange(10, 80)
        self.onion_opacity_slider.setValue(35)
        self.onion_opacity_slider.valueChanged.connect(self._emit_onion_settings)
        oop_row.addWidget(self.onion_opacity_slider)
        o_layout.addLayout(oop_row)
        f_layout.addWidget(onion_group)

        info_group = QGroupBox("Selected Drawing & Exposure")
        i_layout = QVBoxLayout(info_group)
        self.info_label = QLabel("No active drawing")
        self.info_label.setWordWrap(True)
        self.info_label.setProperty("typoRole", "muted")
        i_layout.addWidget(self.info_label)
        f_layout.addWidget(info_group)
        f_layout.addStretch(1)

        self.context_tabs.addTab(draw_tab, "Draw")
        self.context_tabs.addTab(frame_tab, "Frame")
        root.addWidget(self.context_tabs, stretch=1)

    def show_context(self, mode: str) -> None:
        """Switch inspector focus automatically ('draw' vs 'frame')."""
        self.context_tabs.setCurrentIndex(1 if mode == "frame" else 0)

    def _apply_preset(self, idx: int) -> None:
        if 0 <= idx < len(BRUSH_PRESETS):
            _label, tool, size, opacity, smoothing = BRUSH_PRESETS[idx]
            self._select_tool(tool)
            self.size_slider.setValue(size)
            self.opacity_slider.setValue(opacity)
            self.smoothing_slider.setValue(smoothing)
            if "Blue" in _label:
                self._set_color("#2563EB")

    def set_tool(self, tool: ToolType) -> None:
        self.pencil_btn.setChecked(tool == ToolType.PENCIL)
        self.brush_btn.setChecked(tool == ToolType.BRUSH)
        self.eraser_btn.setChecked(tool == ToolType.ERASER)

    def _select_tool(self, tool: ToolType) -> None:
        self.set_tool(tool)
        self.tool_changed.emit(tool)

    def _on_size_changed(self, value: int) -> None:
        self.size_label.setText(f"{value} px")
        self.brush_size_changed.emit(float(value))

    def _on_opacity_changed(self, value: int) -> None:
        self.opacity_label.setText(f"{value}%")
        self.brush_opacity_changed.emit(value / 100.0)

    def _on_smoothing_changed(self, value: int) -> None:
        self.smoothing_label.setText(f"{value}%")
        self.brush_smoothing_changed.emit(value / 100.0)

    def _set_color(self, hex_color: str) -> None:
        self._current_color = hex_color
        self._update_color_button()
        self.color_changed.emit(hex_color)

    def _pick_custom_color(self) -> None:
        col = QColorDialog.getColor(QColor(self._current_color), self, "Select Ink Colour")
        if col.isValid():
            self._set_color(col.name())

    def _update_color_button(self) -> None:
        self.color_preview_btn.setStyleSheet(
            f"background-color: {self._current_color}; color: #FFFFFF; "
            "border: 1px solid #4A5264; border-radius: 5px; font-weight: 600;"
        )

    def _emit_onion_settings(self) -> None:
        self.onion_settings_changed.emit(
            self.prev_spin.value(),
            self.next_spin.value(),
            self.onion_opacity_slider.value() / 100.0,
        )

    def update_drawing_info(self, drawing: DrawingData | None, frame_index: int) -> None:
        if drawing is None:
            self.info_label.setText("No active drawing")
            return
        total_strokes = sum(len(l.strokes) for l in drawing.layers)
        pose_name = drawing.pose_metadata.get("pose", "custom hand-drawn")
        self.info_label.setText(
            f"Timeline Frame: {frame_index + 1}\n"
            f"Drawing: {drawing.name} ({drawing.id})\n"
            f"Dimensions: {drawing.width} × {drawing.height}\n"
            f"Layers: {len(drawing.layers)}  |  Strokes: {total_strokes}\n"
            f"Pose Guide: {pose_name}\n"
            f"Revision: v{drawing.version}"
        )
