"""Model Manager dialog for local MLX model discovery, explicit installation, load/unload, and health tests."""

from __future__ import annotations

from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from inference.model_manager import ModelManager, ModelStatusInfo


class ModelTaskWorker(QThread):
    """Background worker for model install, load, or health test."""

    done = Signal(bool, str)

    def __init__(self, manager: ModelManager, action: str, model_id: str) -> None:
        super().__init__()
        self._manager = manager
        self._action = action
        self._model_id = model_id

    def run(self) -> None:
        try:
            if self._action == "install":
                path = self._manager.install_model(self._model_id)
                self.done.emit(True, f"Installed '{self._model_id}' to {path}")
            elif self._action == "load":
                self._manager.load_llm(self._model_id)
                self.done.emit(True, f"Loaded '{self._model_id}' into local Apple Silicon memory.")
            elif self._action == "health":
                ok, msg = self._manager.health_test(self._model_id)
                self.done.emit(ok, msg)
            else:
                self.done.emit(False, f"Unknown action: {self._action}")
        except Exception as exc:
            self.done.emit(False, str(exc))


class ModelManagerDialog(QDialog):
    """UI for managing local offline AI models."""

    def __init__(self, model_manager: ModelManager, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Local AI Model Manager")
        self.setMinimumSize(620, 420)
        self._manager = model_manager
        self._worker: ModelTaskWorker | None = None
        self._statuses: list[ModelStatusInfo] = []

        layout = QVBoxLayout(self)

        dir_label = QLabel(f"Local Model Store: {self._manager.models_dir}")
        dir_label.setStyleSheet("color: #9AA3B5; font-size: 12px;")
        layout.addWidget(dir_label)

        self.list_widget = QListWidget()
        self.list_widget.currentRowChanged.connect(self._on_selection_changed)
        layout.addWidget(self.list_widget, stretch=1)

        self.detail_label = QLabel("Select a model to inspect its details.")
        self.detail_label.setWordWrap(True)
        self.detail_label.setStyleSheet(
            "background-color: #1B1E24; border: 1px solid #2A2E39; border-radius: 5px; padding: 8px;"
        )
        layout.addWidget(self.detail_label)

        self.status_label = QLabel("Ready (Offline-first: models are never downloaded automatically).")
        self.status_label.setStyleSheet("color: #9AA3B5;")
        layout.addWidget(self.status_label)

        btn_row = QHBoxLayout()
        self.install_btn = QPushButton("Download & Install")
        self.load_btn = QPushButton("Load")
        self.unload_btn = QPushButton("Unload")
        self.health_btn = QPushButton("Health Test")
        self.remove_btn = QPushButton("Remove")
        self.close_btn = QPushButton("Close")

        self.install_btn.clicked.connect(lambda: self._run_worker("install"))
        self.load_btn.clicked.connect(lambda: self._run_worker("load"))
        self.unload_btn.clicked.connect(self._unload_current)
        self.health_btn.clicked.connect(lambda: self._run_worker("health"))
        self.remove_btn.clicked.connect(self._remove_selected)
        self.close_btn.clicked.connect(self.accept)

        for btn in (
            self.install_btn,
            self.load_btn,
            self.unload_btn,
            self.health_btn,
            self.remove_btn,
        ):
            btn_row.addWidget(btn)
        btn_row.addStretch(1)
        btn_row.addWidget(self.close_btn)
        layout.addLayout(btn_row)

        self.refresh()

    def refresh(self) -> None:
        self._statuses = self._manager.list_statuses()
        prev_row = max(0, self.list_widget.currentRow())
        self.list_widget.clear()
        for st in self._statuses:
            badges = []
            badges.append("LOADED" if st.loaded else ("INSTALLED" if st.installed else "NOT INSTALLED"))
            badges.append(st.entry.quantization)
            badges.append(f"~{st.entry.estimated_ram_mb} MB RAM")
            text = f"{st.entry.name}   [{' | '.join(badges)}]"
            self.list_widget.addItem(QListWidgetItem(text))
        if self._statuses:
            self.list_widget.setCurrentRow(min(prev_row, len(self._statuses) - 1))
        self._update_buttons()

    def _selected_status(self) -> ModelStatusInfo | None:
        row = self.list_widget.currentRow()
        if 0 <= row < len(self._statuses):
            return self._statuses[row]
        return None

    def _on_selection_changed(self, _row: int) -> None:
        st = self._selected_status()
        if st is None:
            self.detail_label.setText("No model selected.")
            self._update_buttons()
            return
        e = st.entry
        mlx_str = "Available (ARM64)" if st.mlx_compatible else "Not installed"
        self.detail_label.setText(
            f"<b>{e.name}</b> ({e.id})<br>"
            f"Repo: {e.repo_id} | Type: {e.model_type.upper()} | Licence: {e.license}<br>"
            f"Disk: {st.disk_size_mb:.1f} MB installed (est. {e.estimated_disk_mb} MB) | "
            f"Est. RAM: {e.estimated_ram_mb} MB | MLX: {mlx_str}<br>"
            f"<i>{e.notes}</i>"
        )
        self._update_buttons()

    def _update_buttons(self, busy: bool = False) -> None:
        st = self._selected_status()
        has_sel = st is not None
        self.install_btn.setEnabled(not busy and has_sel and not st.installed)
        self.load_btn.setEnabled(
            not busy and has_sel and st.installed and not st.loaded and st.entry.model_type == "llm"
        )
        self.unload_btn.setEnabled(
            not busy and self._manager.resource_manager.active_model_id is not None
        )
        self.health_btn.setEnabled(
            not busy and has_sel and st.installed and st.entry.model_type == "llm"
        )
        self.remove_btn.setEnabled(not busy and has_sel and st.installed)

    def _run_worker(self, action: str) -> None:
        st = self._selected_status()
        if st is None:
            return
        if action == "install":
            reply = QMessageBox.question(
                self,
                "Confirm Model Download",
                f"Download '{st.entry.name}' (~{st.entry.estimated_disk_mb} MB) from {st.entry.repo_id}?\n\n"
                "Once downloaded, inference runs 100% offline.",
            )
            if reply != QMessageBox.StandardButton.Yes:
                return

        self._update_buttons(busy=True)
        self.status_label.setText(f"Running '{action}' for {st.entry.id}...")
        self._worker = ModelTaskWorker(self._manager, action, st.entry.id)
        self._worker.done.connect(self._on_worker_done)
        self._worker.start()

    def _on_worker_done(self, ok: bool, message: str) -> None:
        self.status_label.setText(message)
        self.refresh()
        if not ok:
            QMessageBox.warning(self, "Model Manager", message)

    def _unload_current(self) -> None:
        self._manager.unload_current()
        self.status_label.setText("Unloaded active model and cleared Metal cache.")
        self.refresh()

    def _remove_selected(self) -> None:
        st = self._selected_status()
        if st is None:
            return
        reply = QMessageBox.question(
            self,
            "Remove Local Model",
            f"Delete local weights for '{st.entry.name}' at {st.local_path}?",
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._manager.remove_model(st.entry.id)
            self.status_label.setText(f"Removed '{st.entry.id}'.")
            self.refresh()
