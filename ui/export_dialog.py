"""Non-blocking export dialog for PNG sequence, GIF, and MP4 (FFmpeg)."""

from __future__ import annotations

import threading
from pathlib import Path

from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from core.exceptions import OperationCancelledError
from core.schemas import ExportFormat, ExportSettings
from rendering.export_manager import ExportManager
from storage.project_manager import StudioProject


class ExportWorker(QThread):
    """Background worker thread running ExportManager without blocking the UI."""

    progress = Signal(int, int, str)
    finished_ok = Signal(str)
    failed = Signal(str)
    cancelled = Signal()

    def __init__(
        self,
        project: StudioProject,
        settings: ExportSettings,
        ffmpeg_path: str | None = None,
    ) -> None:
        super().__init__()
        self._project = project
        self._settings = settings
        self._ffmpeg_path = ffmpeg_path
        self._cancel_event = threading.Event()

    def cancel(self) -> None:
        self._cancel_event.set()

    def run(self) -> None:
        try:
            result = ExportManager.export(
                project=self._project,
                settings=self._settings,
                ffmpeg_path=self._ffmpeg_path,
                progress_cb=lambda cur, tot, msg: self.progress.emit(cur, tot, msg),
                cancel_event=self._cancel_event,
            )
            if isinstance(result, list):
                self.finished_ok.emit(f"Exported {len(result)} PNG frames to {self._settings.output_path}")
            else:
                self.finished_ok.emit(f"Exported successfully to {result}")
        except OperationCancelledError:
            self.cancelled.emit()
        except Exception as exc:
            self.failed.emit(str(exc))


class ExportDialog(QDialog):
    """Modal dialog for configuring and running local exports."""

    def __init__(
        self,
        project: StudioProject,
        ffmpeg_path: str | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Export Animation")
        self.setMinimumWidth(460)
        self._project = project
        self._ffmpeg_path = ffmpeg_path
        self._worker: ExportWorker | None = None

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.format_combo = QComboBox()
        self.format_combo.addItem("MP4 Video (FFmpeg H.264)", ExportFormat.MP4)
        self.format_combo.addItem("Animated GIF", ExportFormat.GIF)
        self.format_combo.addItem("PNG Frame Sequence", ExportFormat.PNG_SEQUENCE)
        self.format_combo.currentIndexChanged.connect(self._update_default_path)
        form.addRow("Format:", self.format_combo)

        path_row = QHBoxLayout()
        self.path_edit = QLineEdit()
        self.browse_btn = QPushButton("Browse...")
        self.browse_btn.clicked.connect(self._browse_output)
        path_row.addWidget(self.path_edit)
        path_row.addWidget(self.browse_btn)
        form.addRow("Output:", path_row)

        self.fps_spin = QSpinBox()
        self.fps_spin.setRange(1, 60)
        self.fps_spin.setValue(project.active_scene.fps)
        form.addRow("Frame Rate (FPS):", self.fps_spin)

        self.crf_spin = QSpinBox()
        self.crf_spin.setRange(10, 32)
        self.crf_spin.setValue(18)
        self.crf_spin.setToolTip("Lower CRF = higher quality MP4 (18 is visually near-lossless)")
        form.addRow("MP4 Quality (CRF):", self.crf_spin)

        layout.addLayout(form)

        self.status_label = QLabel("Ready to export.")
        self.status_label.setStyleSheet("color: #9AA3B5;")
        layout.addWidget(self.status_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        self.cancel_btn = QPushButton("Cancel")
        self.export_btn = QPushButton("Export")
        self.cancel_btn.clicked.connect(self._on_cancel_clicked)
        self.export_btn.clicked.connect(self._start_export)
        btn_row.addWidget(self.cancel_btn)
        btn_row.addWidget(self.export_btn)
        layout.addLayout(btn_row)

        self._update_default_path()

    def _current_format(self) -> ExportFormat:
        return self.format_combo.currentData()

    def _update_default_path(self) -> None:
        fmt = self._current_format()
        exports_dir = self._project.root_dir / "exports"
        safe_name = "".join(
            ch if ch.isalnum() or ch in ("-", "_") else "_"
            for ch in self._project.manifest.name
        ).strip("_") or "animation"
        if fmt == ExportFormat.MP4:
            self.path_edit.setText(str(exports_dir / f"{safe_name}.mp4"))
            self.crf_spin.setEnabled(True)
        elif fmt == ExportFormat.GIF:
            self.path_edit.setText(str(exports_dir / f"{safe_name}.gif"))
            self.crf_spin.setEnabled(False)
        else:
            self.path_edit.setText(str(exports_dir / f"{safe_name}_frames"))
            self.crf_spin.setEnabled(False)

    def _browse_output(self) -> None:
        fmt = self._current_format()
        start_dir = str(self._project.root_dir / "exports")
        if fmt == ExportFormat.PNG_SEQUENCE:
            selected = QFileDialog.getExistingDirectory(
                self, "Select Output Folder for PNG Sequence", start_dir
            )
        elif fmt == ExportFormat.GIF:
            selected, _ = QFileDialog.getSaveFileName(
                self, "Export Animated GIF", self.path_edit.text(), "GIF (*.gif)"
            )
        else:
            selected, _ = QFileDialog.getSaveFileName(
                self, "Export MP4 Video", self.path_edit.text(), "MP4 Video (*.mp4)"
            )
        if selected:
            self.path_edit.setText(selected)

    def _start_export(self) -> None:
        out = self.path_edit.text().strip()
        if not out:
            QMessageBox.warning(self, "Export", "Please choose an output path.")
            return

        scene = self._project.active_scene
        settings = ExportSettings(
            format=self._current_format(),
            output_path=out,
            fps=self.fps_spin.value(),
            width=scene.width,
            height=scene.height,
            crf=self.crf_spin.value(),
        )

        self.export_btn.setEnabled(False)
        self.format_combo.setEnabled(False)
        self.browse_btn.setEnabled(False)
        self.progress_bar.setValue(0)
        self.status_label.setText("Starting export...")

        self._worker = ExportWorker(
            project=self._project,
            settings=settings,
            ffmpeg_path=self._ffmpeg_path,
        )
        self._worker.progress.connect(self._on_progress)
        self._worker.finished_ok.connect(self._on_finished)
        self._worker.failed.connect(self._on_failed)
        self._worker.cancelled.connect(self._on_cancelled)
        self._worker.start()

    def _on_progress(self, cur: int, tot: int, msg: str) -> None:
        pct = int(round((cur / max(1, tot)) * 100))
        self.progress_bar.setValue(pct)
        self.status_label.setText(msg)

    def _on_finished(self, summary: str) -> None:
        self.progress_bar.setValue(100)
        self.status_label.setText(summary)
        self._reset_controls()
        QMessageBox.information(self, "Export Complete", summary)
        self.accept()

    def _on_failed(self, err: str) -> None:
        self.status_label.setText(f"Export failed: {err}")
        self._reset_controls()
        QMessageBox.critical(self, "Export Failed", err)

    def _on_cancelled(self) -> None:
        self.status_label.setText("Export cancelled.")
        self._reset_controls()

    def _on_cancel_clicked(self) -> None:
        if self._worker is not None and self._worker.isRunning():
            self._worker.cancel()
            self.status_label.setText("Cancelling...")
        else:
            self.reject()

    def _reset_controls(self) -> None:
        self.export_btn.setEnabled(True)
        self.format_combo.setEnabled(True)
        self.browse_btn.setEnabled(True)
