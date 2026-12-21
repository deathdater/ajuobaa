"""System Health, Memory Monitoring & Error Diagnostics Workspace."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from core.diagnostics import export_diagnostic_report
from core.error_analyzer import ErrorAnalysisEngine
from inference.model_manager import ModelManager
from inference.resource_manager import ResourceManager
from storage.integrity import ProjectIntegrityValidator
from storage.project_manager import StudioProject, atomic_write_text
from ui.image_cache import SharedImageBufferManager


class DiagnosticsWorkspace(QWidget):
    """Transparent System Health dashboard, cache/model controls, and deterministic error analyzer."""

    trim_caches_requested = Signal()
    unload_model_requested = Signal()
    open_help_requested = Signal(str)
    export_diagnostics_requested = Signal()

    def __init__(
        self,
        model_manager: ModelManager,
        image_cache: SharedImageBufferManager,
        log_dir: Path,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setAccessibleName("System Health and Diagnostics")
        self._model_manager = model_manager
        self._image_cache = image_cache
        self._log_dir = log_dir
        self._project: StudioProject | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        header = QHBoxLayout()
        title = QLabel("System Health & Diagnostics")
        title.setProperty("typoRole", "workspaceTitle")
        header.addWidget(title)
        header.addStretch(1)

        self.refresh_btn = QPushButton("Refresh Health Check")
        self.refresh_btn.clicked.connect(self.refresh)
        self.trim_btn = QPushButton("Trim Render Caches")
        self.trim_btn.clicked.connect(self._on_trim)
        self.unload_btn = QPushButton("Unload Active AI Model")
        self.unload_btn.clicked.connect(self._on_unload)
        self.export_btn = QPushButton("Export Privacy-Safe Diagnostics...")
        self.export_btn.setProperty("buttonRole", "primary")
        self.export_btn.clicked.connect(self.export_diagnostics_requested.emit)

        for b in (self.refresh_btn, self.trim_btn, self.unload_btn, self.export_btn):
            header.addWidget(b)
        root.addLayout(header)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left: Transparent Component Health Cards
        left = QWidget()
        l_layout = QVBoxLayout(left)
        l_layout.setContentsMargins(0, 0, 6, 0)

        mem_group = QGroupBox("Unified Memory & Cache Telemetry")
        mg = QVBoxLayout(mem_group)
        self.mem_summary_label = QLabel("")
        self.mem_summary_label.setWordWrap(True)
        mg.addWidget(self.mem_summary_label)
        l_layout.addWidget(mem_group)

        proj_group = QGroupBox("Project Database & Asset Integrity")
        pg = QVBoxLayout(proj_group)
        self.proj_health_badge = QLabel("Checking...")
        self.proj_health_badge.setProperty("badgeRole", "neutral")
        pg.addWidget(self.proj_health_badge, alignment=Qt.AlignmentFlag.AlignLeft)
        self.proj_summary_label = QLabel("")
        self.proj_summary_label.setWordWrap(True)
        pg.addWidget(self.proj_summary_label)
        l_layout.addWidget(proj_group)

        model_group = QGroupBox("Local AI Model Lifecycle")
        mdg = QVBoxLayout(model_group)
        self.model_summary_label = QLabel("")
        self.model_summary_label.setWordWrap(True)
        mdg.addWidget(self.model_summary_label)
        l_layout.addWidget(model_group)
        l_layout.addStretch(1)
        splitter.addWidget(left)

        # Right: Deterministic Error Pattern Analysis & Improvement Report
        right = QGroupBox("Analyzed Diagnostic Patterns & Improvement Proposals")
        r_layout = QVBoxLayout(right)
        self.analysis_view = QPlainTextEdit()
        self.analysis_view.setReadOnly(True)
        self.analysis_view.setAccessibleName("Analyzed Diagnostic Report")
        r_layout.addWidget(self.analysis_view, stretch=1)

        rep_row = QHBoxLayout()
        self.help_btn = QPushButton("Open Troubleshooting Guide")
        self.help_btn.clicked.connect(lambda: self.open_help_requested.emit("troubleshooting"))
        rep_row.addWidget(self.help_btn)
        rep_row.addStretch(1)
        r_layout.addLayout(rep_row)

        splitter.addWidget(right)
        splitter.setSizes([420, 560])
        root.addWidget(splitter, stretch=1)

    def set_project(self, project: StudioProject | None) -> None:
        self._project = project
        if self.isVisible():
            self.refresh()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh()

    def _repolish(self, w: QWidget) -> None:
        st = w.style()
        if st is not None:
            st.unpolish(w)
            st.polish(w)

    def _on_trim(self) -> None:
        self.trim_caches_requested.emit()
        self.refresh()

    def _on_unload(self) -> None:
        self.unload_model_requested.emit()
        self.refresh()

    def refresh(self) -> None:
        rm = self._model_manager.resource_manager
        snap = rm.memory_snapshot()
        cstats = self._image_cache.stats()
        total_req = cstats.hits + cstats.misses
        hit_pct = (cstats.hits / total_req * 100.0) if total_req else 0.0

        pressure_note = (
            "Low headroom — consider trimming caches or unloading models."
            if snap.under_pressure
            else "Healthy headroom for editing and local inference."
        )
        self.mem_summary_label.setText(
            f"<b>Studio Process RSS:</b> {snap.process_rss_mb:.1f} MB<br>"
            f"<b>macOS Unified Memory Available:</b> {snap.system_available_mb:.0f} MB / {snap.system_total_mb:.0f} MB<br>"
            f"<b>QImage Render Cache:</b> {cstats.total_bytes_mb:.1f} MB / {cstats.limit_mb:.0f} MB "
            f"({cstats.entries} frames, {cstats.thumbnails} thumbs, {hit_pct:.0f}% hit rate)<br>"
            f"<i>Status: {pressure_note}</i>"
        )

        if self._project is None:
            self.proj_health_badge.setText("No Project Open")
            self.proj_health_badge.setProperty("badgeRole", "neutral")
            self.proj_summary_label.setText("Open or create a project to validate SQLite and asset integrity.")
        else:
            rep = ProjectIntegrityValidator.validate_project_dir(self._project.root_dir)
            if rep.passed:
                self.proj_health_badge.setText("SQLite & Asset Integrity Verified")
                self.proj_health_badge.setProperty("badgeRole", "success")
                self.proj_summary_label.setText(
                    f"<b>Project:</b> {self._project.manifest.name}<br>"
                    f"<b>Database WAL / Foreign Keys:</b> OK  |  <b>Checkpoints:</b> {rep.available_checkpoints}<br>"
                    f"<b>Drawings Verified:</b> {len(self._project.drawings)}  |  "
                    f"<b>Exposures:</b> {len(self._project.active_scene.exposures)}"
                )
            else:
                self.proj_health_badge.setText("Integrity Attention Needed")
                self.proj_health_badge.setProperty("badgeRole", "error")
                self.proj_summary_label.setText("<br>".join(rep.errors))
        self._repolish(self.proj_health_badge)

        statuses = self._model_manager.list_statuses()
        installed_names = [s.entry.name for s in statuses if s.installed]
        self.model_summary_label.setText(
            f"<b>Lifecycle State:</b> {rm.lifecycle_state.value}<br>"
            f"<b>Active Loaded Model:</b> {rm.active_model_id or 'None (0 MB resident)'}<br>"
            f"<b>Measured Load RSS Delta:</b> +{rm.measured_load_delta_mb:.1f} MB<br>"
            f"<b>Installed Local Models:</b> {', '.join(installed_names) if installed_names else 'None installed'}"
        )

        events = ErrorAnalysisEngine.load_jsonl_events(self._log_dir / "diagnostics.jsonl")
        report_md = ErrorAnalysisEngine.generate_improvement_markdown(
            events=events,
            memory_rss_mb=snap.process_rss_mb,
            cache_entries=cstats.entries,
        )
        self.analysis_view.setPlainText(report_md)
        _ = (export_diagnostic_report, atomic_write_text)
