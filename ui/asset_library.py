"""Asset Library workspace browsing characters, reference sheets, reusable backgrounds, and scene drawings."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from storage.project_manager import StudioProject


class AssetLibraryWorkspace(QWidget):
    """Central browser for reusable characters, reference sheets, and drawings in the open project."""

    jump_to_frame_requested = Signal(int)
    jump_to_character_requested = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._project: StudioProject | None = None
        self.setAccessibleName("Asset Library")

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        header = QHBoxLayout()
        title = QLabel("Asset Library")
        title.setProperty("typoRole", "workspaceTitle")
        header.addWidget(title)
        header.addStretch(1)

        self.refresh_btn = QPushButton("Refresh Assets")
        self.refresh_btn.clicked.connect(self.refresh)
        header.addWidget(self.refresh_btn)
        root.addLayout(header)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        char_group = QGroupBox("Characters & Reference Sheets")
        cg_layout = QVBoxLayout(char_group)
        self.char_assets_list = QListWidget()
        self.char_assets_list.setAccessibleName("Character Assets List")
        cg_layout.addWidget(self.char_assets_list, stretch=1)
        self.open_char_btn = QPushButton("Open in Character Studio")
        self.open_char_btn.clicked.connect(self._open_selected_char)
        cg_layout.addWidget(self.open_char_btn)
        splitter.addWidget(char_group)

        drw_group = QGroupBox("Scene Drawings & Reusable Layers")
        dg_layout = QVBoxLayout(drw_group)
        self.drawing_assets_list = QListWidget()
        self.drawing_assets_list.setAccessibleName("Scene Drawings List")
        dg_layout.addWidget(self.drawing_assets_list, stretch=1)
        self.open_frame_btn = QPushButton("Open Frame in Animation Studio")
        self.open_frame_btn.clicked.connect(self._open_selected_drawing)
        dg_layout.addWidget(self.open_frame_btn)
        splitter.addWidget(drw_group)

        root.addWidget(splitter, stretch=1)

    def set_project(self, project: StudioProject | None) -> None:
        self._project = project
        if self.isVisible():
            self.refresh()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh()

    def refresh(self) -> None:
        self.char_assets_list.clear()
        self.drawing_assets_list.clear()
        if self._project is None:
            return

        for prof in self._project.characters.values():
            state = "Approved" if prof.approved else "Draft"
            it = QListWidgetItem(
                f"{prof.name} [{state}] — {len(prof.reference_sheets)} reference sheet(s)"
            )
            it.setData(Qt.ItemDataRole.UserRole, prof.id)
            self.char_assets_list.addItem(it)

        scene = self._project.active_scene
        seen: dict[str, int] = {}
        for exp in scene.exposures:
            if exp.drawing_id not in seen:
                seen[exp.drawing_id] = exp.frame_index
                drw = self._project.drawings.get(exp.drawing_id)
                if drw is not None:
                    strokes = sum(len(l.strokes) for l in drw.layers)
                    it = QListWidgetItem(
                        f"Frame {exp.frame_index + 1}: {drw.name} ({len(drw.layers)} layers, {strokes} strokes)"
                    )
                    it.setData(Qt.ItemDataRole.UserRole, exp.frame_index)
                    self.drawing_assets_list.addItem(it)

    def _open_selected_char(self) -> None:
        it = self.char_assets_list.currentItem()
        if it is not None:
            cid = it.data(Qt.ItemDataRole.UserRole)
            if cid:
                self.jump_to_character_requested.emit(str(cid))

    def _open_selected_drawing(self) -> None:
        it = self.drawing_assets_list.currentItem()
        if it is not None:
            f_idx = it.data(Qt.ItemDataRole.UserRole)
            if isinstance(f_idx, int):
                self.jump_to_frame_requested.emit(f_idx)
