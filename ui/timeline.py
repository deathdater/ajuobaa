"""Virtualized QPainter exposure-sheet timeline with drag scrubbing, duration, and context menus."""

from __future__ import annotations

from PySide6.QtCore import QPoint, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPen
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from core.constants import MAX_FPS, MIN_FPS
from core.schemas import ExposureEntry
from ui.design_system import DARK_TOKENS, DesignTokens


class VirtualizedTimelineStrip(QWidget):
    """Paints only visible exposure cells within the scroll viewport (O(visible) cost)."""

    CELL_WIDTH = 52
    CELL_GAP = 4
    CELL_HEIGHT = 64

    frame_clicked = Signal(int)
    context_action_requested = Signal(str, int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._exposures: list[ExposureEntry] = []
        self._current_frame: int = 0
        self._hover_frame: int = -1
        self._is_scrubbing: bool = False
        self._tokens: DesignTokens = DARK_TOKENS
        self.setMouseTracking(True)
        self.setMinimumHeight(self.CELL_HEIGHT + 12)
        self.setAccessibleName("Timeline Exposure Strip")
        self.setAccessibleDescription(
            "Click or drag across frame cells to scrub the animation playhead. Right-click for frame actions."
        )

    def set_tokens(self, tokens: DesignTokens) -> None:
        self._tokens = tokens
        self.update()

    def set_data(self, exposures: list[ExposureEntry], current_frame: int) -> None:
        self._exposures = exposures
        self._current_frame = current_frame
        stride = self.CELL_WIDTH + self.CELL_GAP
        total_w = max(240, len(exposures) * stride + 16)
        if self.minimumWidth() != total_w:
            self.setMinimumWidth(total_w)
        self.update()

    def _index_at_x(self, x: float) -> int:
        if not self._exposures:
            return 0
        stride = self.CELL_WIDTH + self.CELL_GAP
        idx = int(max(0.0, x - 6.0) // stride)
        return max(0, min(len(self._exposures) - 1, idx))

    def cell_x(self, index: int) -> int:
        return 6 + index * (self.CELL_WIDTH + self.CELL_GAP)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        t = self._tokens
        painter.fillRect(event.rect(), QColor(t.bg_timeline))

        if not self._exposures:
            return

        stride = self.CELL_WIDTH + self.CELL_GAP
        clip = event.rect()
        first_idx = max(0, int((clip.left() - 6) // stride) - 1)
        last_idx = min(len(self._exposures) - 1, int((clip.right() - 6) // stride) + 1)

        for idx in range(first_idx, last_idx + 1):
            exp = self._exposures[idx]
            x = float(self.cell_x(idx))
            rect = QRectF(x, 6.0, float(self.CELL_WIDTH), float(self.CELL_HEIGHT))

            selected = idx == self._current_frame
            hovered = idx == self._hover_frame

            if selected:
                bg = QColor(t.accent)
                fg = QColor(t.text_on_accent)
                border = QColor(t.focus_ring)
                border_w = 2.0
            else:
                bg = QColor(t.bg_elevated if exp.is_keyframe else t.bg_input)
                if hovered:
                    bg = bg.lighter(112) if t.is_dark else bg.darker(104)
                fg = QColor(t.text_primary if exp.is_keyframe else t.text_secondary)
                border = QColor(t.border_strong if exp.is_keyframe else t.border_subtle)
                border_w = 1.0

            painter.setBrush(bg)
            painter.setPen(QPen(border, border_w))
            painter.drawRoundedRect(rect, 6.0, 6.0)

            # Frame number header
            painter.setPen(fg)
            painter.drawText(
                QRectF(x, 10.0, float(self.CELL_WIDTH), 16.0),
                Qt.AlignmentFlag.AlignCenter,
                str(idx + 1),
            )

            # Keyframe diamond/badge vs Hold bar
            badge_text = "KEY" if exp.is_keyframe else "HOLD"
            painter.setPen(
                QColor(t.text_on_accent)
                if selected
                else QColor(t.info if exp.is_keyframe else t.text_muted)
            )
            painter.drawText(
                QRectF(x, 28.0, float(self.CELL_WIDTH), 16.0),
                Qt.AlignmentFlag.AlignCenter,
                badge_text,
            )

            # Short drawing ref
            short_id = exp.drawing_id[-4:]
            painter.setPen(QColor(t.text_on_accent if selected else t.text_muted))
            painter.drawText(
                QRectF(x, 46.0, float(self.CELL_WIDTH), 16.0),
                Qt.AlignmentFlag.AlignCenter,
                short_id,
            )

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if not self._exposures:
            return
        idx = self._index_at_x(event.position().x())
        if event.button() == Qt.MouseButton.LeftButton:
            self._is_scrubbing = True
            self.frame_clicked.emit(idx)
        elif event.button() == Qt.MouseButton.RightButton:
            self.frame_clicked.emit(idx)
            self._show_context_menu(event.globalPosition().toPoint(), idx)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if not self._exposures:
            return
        idx = self._index_at_x(event.position().x())
        if idx != self._hover_frame:
            self._hover_frame = idx
            self.update()
        if self._is_scrubbing:
            self.frame_clicked.emit(idx)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._is_scrubbing = False

    def leaveEvent(self, _event) -> None:
        self._hover_frame = -1
        self.update()

    def _show_context_menu(self, global_pos: QPoint, frame_idx: int) -> None:
        menu = QMenu(self)
        act_add = menu.addAction("Insert Blank Frame After")
        act_dup = menu.addAction("Duplicate Drawing to Next Frame")
        act_hold = menu.addAction("Extend Exposure (Hold +1 Frame)")
        act_key = menu.addAction("Toggle Keyframe / Hold Marker")
        menu.addSeparator()
        act_del = menu.addAction("Delete Frame Exposure")
        act_del.setEnabled(len(self._exposures) > 1)

        chosen = menu.exec(global_pos)
        if chosen == act_add:
            self.context_action_requested.emit("add", frame_idx)
        elif chosen == act_dup:
            self.context_action_requested.emit("duplicate", frame_idx)
        elif chosen == act_hold:
            self.context_action_requested.emit("hold", frame_idx)
        elif chosen == act_key:
            self.context_action_requested.emit("toggle_key", frame_idx)
        elif chosen == act_del:
            self.context_action_requested.emit("delete", frame_idx)


class TimelineWidget(QWidget):
    """Bottom virtualized exposure-sheet timeline and playback transport bar."""

    frame_selected = Signal(int)
    add_frame_requested = Signal()
    duplicate_frame_requested = Signal()
    hold_frame_requested = Signal()
    delete_frame_requested = Signal()
    toggle_keyframe_requested = Signal()
    play_toggled = Signal()
    prev_frame_requested = Signal()
    next_frame_requested = Signal()
    fps_changed = Signal(int)
    onion_toggled = Signal(bool)
    help_requested = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("TimelineSurface")
        self.setFixedHeight(132)
        self.setAccessibleName("Timeline and Exposure Sheet")

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 6, 10, 6)
        root.setSpacing(6)

        controls = QHBoxLayout()
        controls.setSpacing(6)

        self.prev_btn = QPushButton("Prev")
        self.prev_btn.setToolTip("Step to previous frame (,)")
        self.prev_btn.setAccessibleName("Previous Frame")

        self.play_btn = QPushButton("Play")
        self.play_btn.setCheckable(True)
        self.play_btn.setToolTip("Play or stop animation preview (Space)")
        self.play_btn.setAccessibleName("Play or Stop Animation")

        self.next_btn = QPushButton("Next")
        self.next_btn.setToolTip("Step to next frame (.)")
        self.next_btn.setAccessibleName("Next Frame")

        self.prev_btn.clicked.connect(self.prev_frame_requested.emit)
        self.play_btn.clicked.connect(self.play_toggled.emit)
        self.next_btn.clicked.connect(self.next_frame_requested.emit)

        controls.addWidget(self.prev_btn)
        controls.addWidget(self.play_btn)
        controls.addWidget(self.next_btn)

        controls.addSpacing(8)
        fps_lbl = QLabel("FPS:")
        fps_lbl.setToolTip("Frames Per Second — 12 FPS is traditional hand-drawn timing; 24 FPS is film rate.")
        controls.addWidget(fps_lbl)

        self.fps_spin = QSpinBox()
        self.fps_spin.setRange(MIN_FPS, MAX_FPS)
        self.fps_spin.setValue(12)
        self.fps_spin.setToolTip("Playback and export frame rate (frames per second)")
        self.fps_spin.setAccessibleName("Frames Per Second")
        self.fps_spin.valueChanged.connect(self.fps_changed.emit)
        controls.addWidget(self.fps_spin)

        self.frame_counter_label = QLabel("Frame 1 / 1  (0.08s)")
        self.frame_counter_label.setProperty("typoRole", "sectionHeading")
        controls.addWidget(self.frame_counter_label)

        controls.addStretch(1)

        self.onion_btn = QPushButton("Onion Skin")
        self.onion_btn.setCheckable(True)
        self.onion_btn.setChecked(True)
        self.onion_btn.setToolTip(
            "Onion Skin (O): Shows translucent red ghosts of previous drawings and blue ghosts of upcoming drawings."
        )
        self.onion_btn.toggled.connect(self.onion_toggled.emit)
        controls.addWidget(self.onion_btn)

        self.add_btn = QPushButton("+ Frame")
        self.add_btn.setToolTip("Insert a new blank drawing on the next timeline frame")

        self.dup_btn = QPushButton("Duplicate")
        self.dup_btn.setToolTip("Copy the current drawing into a new independent drawing on the next frame")

        self.hold_btn = QPushButton("Hold +1")
        self.hold_btn.setToolTip(
            "Extend exposure: hold the same drawing for one extra frame (e.g., animating on 2s)"
        )

        self.key_btn = QPushButton("Key/Hold")
        self.key_btn.setToolTip("Toggle whether this exposure is marked as a Keyframe (KEY) or Hold (HOLD)")

        self.del_btn = QPushButton("Delete")
        self.del_btn.setToolTip("Remove the selected frame exposure from the timeline")

        self.help_btn = QPushButton("?")
        self.help_btn.setFixedWidth(28)
        self.help_btn.setToolTip("Open Timeline & Onion Skin guide in Help Centre")
        self.help_btn.setAccessibleName("Timeline Help")
        self.help_btn.clicked.connect(lambda: self.help_requested.emit("timeline_and_onion_skin"))

        self.add_btn.clicked.connect(self.add_frame_requested.emit)
        self.dup_btn.clicked.connect(self.duplicate_frame_requested.emit)
        self.hold_btn.clicked.connect(self.hold_frame_requested.emit)
        self.key_btn.clicked.connect(self.toggle_keyframe_requested.emit)
        self.del_btn.clicked.connect(self.delete_frame_requested.emit)

        for b in (self.add_btn, self.dup_btn, self.hold_btn, self.key_btn, self.del_btn, self.help_btn):
            controls.addWidget(b)
        root.addLayout(controls)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)

        self.strip = VirtualizedTimelineStrip()
        self.strip.frame_clicked.connect(self.frame_selected.emit)
        self.strip.context_action_requested.connect(self._on_context_action)
        self.scroll.setWidget(self.strip)
        root.addWidget(self.scroll)

    def apply_tokens(self, tokens: DesignTokens) -> None:
        self.strip.set_tokens(tokens)

    def _on_context_action(self, action: str, frame_idx: int) -> None:
        self.frame_selected.emit(frame_idx)
        if action == "add":
            self.add_frame_requested.emit()
        elif action == "duplicate":
            self.duplicate_frame_requested.emit()
        elif action == "hold":
            self.hold_frame_requested.emit()
        elif action == "toggle_key":
            self.toggle_keyframe_requested.emit()
        elif action == "delete":
            self.delete_frame_requested.emit()

    def set_playing(self, playing: bool) -> None:
        self.play_btn.blockSignals(True)
        self.play_btn.setChecked(playing)
        self.play_btn.setText("Stop" if playing else "Play")
        self.play_btn.blockSignals(False)

    def set_fps(self, fps: int) -> None:
        self.fps_spin.blockSignals(True)
        self.fps_spin.setValue(fps)
        self.fps_spin.blockSignals(False)

    def set_onion_checked(self, enabled: bool) -> None:
        self.onion_btn.blockSignals(True)
        self.onion_btn.setChecked(enabled)
        self.onion_btn.blockSignals(False)

    def refresh_exposures(
        self,
        exposures: list[ExposureEntry],
        current_frame: int,
    ) -> None:
        self.strip.set_data(exposures, current_frame)
        total = len(exposures)
        fps = max(1, self.fps_spin.value())
        dur_sec = total / fps
        self.frame_counter_label.setText(
            f"Frame {current_frame + 1} / {total}   ({dur_sec:.2f}s)"
        )
        self.del_btn.setEnabled(total > 1)
        self.scroll.ensureVisible(
            self.strip.cell_x(current_frame) + VirtualizedTimelineStrip.CELL_WIDTH // 2,
            20,
            60,
            10,
        )
