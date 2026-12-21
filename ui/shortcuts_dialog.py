"""Searchable keyboard-shortcut reference dialog."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.shortcuts import SHORTCUT_REGISTRY


class ShortcutsDialog(QDialog):
    """Searchable macOS keyboard shortcut reference."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Keyboard Shortcuts Reference")
        self.setMinimumSize(560, 440)
        self.setAccessibleName("Keyboard Shortcuts Reference")

        layout = QVBoxLayout(self)
        title = QLabel("Keyboard Shortcuts")
        title.setProperty("typoRole", "workspaceTitle")
        layout.addWidget(title)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Filter shortcuts by action, category, or key...")
        self.search_edit.setAccessibleName("Filter Keyboard Shortcuts")
        self.search_edit.textChanged.connect(self._refresh)
        layout.addWidget(self.search_edit)

        self.list_widget = QListWidget()
        self.list_widget.setAccessibleName("Shortcuts List")
        layout.addWidget(self.list_widget, stretch=1)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        close_btn = QPushButton("Close")
        close_btn.setProperty("buttonRole", "primary")
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

        self._refresh("")

    def _refresh(self, query: str) -> None:
        q = query.strip().lower()
        self.list_widget.clear()
        for spec in SHORTCUT_REGISTRY:
            hay = f"{spec.category} {spec.action} {spec.macos_display} {spec.description}".lower()
            if q and q not in hay:
                continue
            text = (
                f"[{spec.category}]  {spec.action}   —   {spec.macos_display}\n"
                f"    {spec.description}"
            )
            self.list_widget.addItem(QListWidgetItem(text))
