"""Layer management panel with visibility, lock toggle, opacity, and accessible controls."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from core.schemas import DrawingData


class LayerPanel(QWidget):
    """Displays and controls layers for the currently selected drawing."""

    layer_selected = Signal(str)
    layer_add_requested = Signal()
    layer_duplicate_requested = Signal(str)
    layer_delete_requested = Signal(str)
    layer_clear_requested = Signal(str)
    layer_visibility_toggled = Signal(str, bool)
    layer_lock_toggled = Signal(str, bool)
    layer_opacity_changed = Signal(str, float)
    layer_move_requested = Signal(str, int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAccessibleName("Layers Panel")
        self._drawing: DrawingData | None = None
        self._active_layer_id: str | None = None
        self._suppress_signals = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        header_row = QHBoxLayout()
        header = QLabel("LAYERS")
        header.setProperty("typoRole", "sectionHeading")
        header_row.addWidget(header)
        header_row.addStretch(1)

        self.lock_btn = QPushButton("Lock")
        self.lock_btn.setCheckable(True)
        self.lock_btn.setToolTip("Lock or unlock the selected layer against accidental edits")
        self.lock_btn.setAccessibleName("Toggle Layer Lock")
        self.lock_btn.toggled.connect(self._on_lock_toggled)
        header_row.addWidget(self.lock_btn)
        layout.addLayout(header_row)

        self.list_widget = QListWidget()
        self.list_widget.setAccessibleName("Drawing Layers List")
        self.list_widget.currentRowChanged.connect(self._on_row_changed)
        self.list_widget.itemChanged.connect(self._on_item_changed)
        layout.addWidget(self.list_widget, stretch=1)

        opacity_row = QHBoxLayout()
        opacity_row.addWidget(QLabel("Opacity"))
        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(0, 100)
        self.opacity_slider.setValue(100)
        self.opacity_slider.setToolTip("Adjust visual transparency of the selected layer")
        self.opacity_slider.setAccessibleName("Layer Opacity")
        self.opacity_slider.valueChanged.connect(self._on_opacity_changed)
        opacity_row.addWidget(self.opacity_slider)
        self.opacity_label = QLabel("100%")
        self.opacity_label.setFixedWidth(38)
        opacity_row.addWidget(self.opacity_label)
        layout.addLayout(opacity_row)

        btn_row1 = QHBoxLayout()
        self.add_btn = QPushButton("+ Add")
        self.add_btn.setToolTip("Create a new transparent layer above the stack")
        self.dup_btn = QPushButton("Dup")
        self.dup_btn.setToolTip("Duplicate the selected layer and its strokes")
        self.del_btn = QPushButton("Del")
        self.del_btn.setToolTip("Delete the selected layer (at least one layer is always kept)")
        self.add_btn.clicked.connect(self.layer_add_requested.emit)
        self.dup_btn.clicked.connect(self._emit_duplicate)
        self.del_btn.clicked.connect(self._emit_delete)
        btn_row1.addWidget(self.add_btn)
        btn_row1.addWidget(self.dup_btn)
        btn_row1.addWidget(self.del_btn)
        layout.addLayout(btn_row1)

        btn_row2 = QHBoxLayout()
        self.up_btn = QPushButton("Up")
        self.up_btn.setToolTip("Move selected layer higher in the compositing order")
        self.down_btn = QPushButton("Down")
        self.down_btn.setToolTip("Move selected layer lower in the compositing order")
        self.clear_btn = QPushButton("Clear")
        self.clear_btn.setToolTip("Erase all strokes on the selected layer (Undoable)")
        self.up_btn.clicked.connect(lambda: self._emit_move(-1))
        self.down_btn.clicked.connect(lambda: self._emit_move(1))
        self.clear_btn.clicked.connect(self._emit_clear)
        btn_row2.addWidget(self.up_btn)
        btn_row2.addWidget(self.down_btn)
        btn_row2.addWidget(self.clear_btn)
        layout.addLayout(btn_row2)

    def set_drawing(
        self,
        drawing: DrawingData | None,
        active_layer_id: str | None = None,
    ) -> None:
        self._suppress_signals = True
        self._drawing = drawing
        self.list_widget.clear()

        if drawing is None or not drawing.layers:
            self._active_layer_id = None
            self.lock_btn.setChecked(False)
            self._suppress_signals = False
            return

        selected_row = 0
        for idx, layer in enumerate(drawing.layers):
            lock_tag = " [Locked]" if layer.locked else ""
            item = QListWidgetItem(f"{layer.name} ({len(layer.strokes)}){lock_tag}")
            item.setData(Qt.ItemDataRole.UserRole, layer.id)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(
                Qt.CheckState.Checked if layer.visible else Qt.CheckState.Unchecked
            )
            self.list_widget.addItem(item)
            if layer.id == active_layer_id:
                selected_row = idx

        self.list_widget.setCurrentRow(selected_row)
        active = drawing.layers[selected_row]
        self._active_layer_id = active.id
        pct = int(round(active.opacity * 100))
        self.opacity_slider.setValue(pct)
        self.opacity_label.setText(f"{pct}%")
        self.lock_btn.setChecked(active.locked)
        self.lock_btn.setText("Locked" if active.locked else "Lock")
        self.del_btn.setEnabled(len(drawing.layers) > 1)
        self._suppress_signals = False

    def _on_row_changed(self, row: int) -> None:
        if self._suppress_signals or self._drawing is None or row < 0:
            return
        if row >= len(self._drawing.layers):
            return
        layer = self._drawing.layers[row]
        self._active_layer_id = layer.id
        self._suppress_signals = True
        pct = int(round(layer.opacity * 100))
        self.opacity_slider.setValue(pct)
        self.opacity_label.setText(f"{pct}%")
        self.lock_btn.setChecked(layer.locked)
        self.lock_btn.setText("Locked" if layer.locked else "Lock")
        self._suppress_signals = False
        self.layer_selected.emit(layer.id)

    def _on_item_changed(self, item: QListWidgetItem) -> None:
        if self._suppress_signals:
            return
        layer_id = item.data(Qt.ItemDataRole.UserRole)
        visible = item.checkState() == Qt.CheckState.Checked
        if layer_id:
            self.layer_visibility_toggled.emit(layer_id, visible)

    def _on_lock_toggled(self, locked: bool) -> None:
        self.lock_btn.setText("Locked" if locked else "Lock")
        if self._suppress_signals or not self._active_layer_id:
            return
        self.layer_lock_toggled.emit(self._active_layer_id, locked)

    def _on_opacity_changed(self, value: int) -> None:
        self.opacity_label.setText(f"{value}%")
        if self._suppress_signals or not self._active_layer_id:
            return
        self.layer_opacity_changed.emit(self._active_layer_id, value / 100.0)

    def _emit_duplicate(self) -> None:
        if self._active_layer_id:
            self.layer_duplicate_requested.emit(self._active_layer_id)

    def _emit_delete(self) -> None:
        if self._active_layer_id:
            self.layer_delete_requested.emit(self._active_layer_id)

    def _emit_clear(self) -> None:
        if self._active_layer_id:
            self.layer_clear_requested.emit(self._active_layer_id)

    def _emit_move(self, delta: int) -> None:
        if self._active_layer_id:
            self.layer_move_requested.emit(self._active_layer_id, delta)
