"""Home / Project Browser workspace with recent projects, thumbnails, recovery status, and sample project."""

from __future__ import annotations

import shutil
from pathlib import Path

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from core.config import AppConfig
from core.constants import (
    APP_NAME,
    APP_TAGLINE_PRIMARY,
    APP_TAGLINE_SECONDARY,
    PROJECT_MANIFEST_FILENAME,
    brand_assets_dir,
)
from core.schemas import DrawingData, ProjectManifest
from storage.integrity import ProjectIntegrityValidator
from storage.project_manager import ProjectManager, atomic_write_text
from ui.image_cache import SharedImageBufferManager


class ProjectBrowserWorkspace(QWidget):
    """Premium Home / Project Browser launch workspace."""

    new_project_requested = Signal()
    open_project_dialog_requested = Signal()
    open_recent_requested = Signal(str)
    create_sample_project_requested = Signal()
    open_onboarding_requested = Signal()
    open_help_requested = Signal(str)

    def __init__(
        self,
        config: AppConfig,
        image_cache: SharedImageBufferManager | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._config = config
        self._cache = image_cache or SharedImageBufferManager(max_megabytes=64.0)
        self.setAccessibleName("Home and Project Browser")

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(12)

        # Header with restrained Ajuobaa brand mark
        header = QHBoxLayout()
        header.setSpacing(12)

        brand_icon_lbl = QLabel()
        brand_icon_lbl.setFixedSize(42, 42)
        icon_file = brand_assets_dir() / "icons" / "app-icon-1024.png"
        if icon_file.exists():
            pix = QPixmap(str(icon_file))
            if not pix.isNull():
                brand_icon_lbl.setPixmap(
                    pix.scaled(
                        42,
                        42,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
        header.addWidget(brand_icon_lbl)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title = QLabel(APP_NAME)
        title.setProperty("typoRole", "workspaceTitle")
        subtitle = QLabel(f"{APP_TAGLINE_PRIMARY}  •  {APP_TAGLINE_SECONDARY}")
        subtitle.setProperty("typoRole", "muted")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch(1)

        self.new_btn = QPushButton("+ New Project")
        self.new_btn.setProperty("buttonRole", "primary")
        self.new_btn.setAccessibleName("Create New Project")
        self.new_btn.clicked.connect(self.new_project_requested.emit)

        self.open_btn = QPushButton("Open Project...")
        self.open_btn.setAccessibleName("Open Existing Project")
        self.open_btn.clicked.connect(self.open_project_dialog_requested.emit)

        self.sample_btn = QPushButton("Try Guided Sample Project")
        self.sample_btn.setToolTip(
            "Create an editable Boy & Red Ball starter project with story, character, and keyframes ready to explore"
        )
        self.sample_btn.clicked.connect(self.create_sample_project_requested.emit)

        self.setup_btn = QPushButton("Setup & Walkthrough")
        self.setup_btn.clicked.connect(self.open_onboarding_requested.emit)

        for b in (self.new_btn, self.open_btn, self.sample_btn, self.setup_btn):
            header.addWidget(b)
        root.addLayout(header)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left: Recent Projects List
        recent_group = QGroupBox("Recent Projects")
        rg_layout = QVBoxLayout(recent_group)
        self.recent_list = QListWidget()
        self.recent_list.setAccessibleName("Recent Projects List")
        self.recent_list.currentRowChanged.connect(self._on_recent_selected)
        self.recent_list.itemDoubleClicked.connect(lambda _it: self._open_selected())
        rg_layout.addWidget(self.recent_list, stretch=1)

        self.empty_hint = QLabel(
            "No recent saved projects yet.\n"
            "Click '+ New Project' to start drawing from scratch, or 'Try Guided Sample Project' "
            "to explore a complete editable hand-drawn scene."
        )
        self.empty_hint.setWordWrap(True)
        self.empty_hint.setProperty("typoRole", "muted")
        rg_layout.addWidget(self.empty_hint)
        splitter.addWidget(recent_group)

        # Right: Selected Project Inspector & Actions
        detail_group = QGroupBox("Project Details & Actions")
        dg_layout = QVBoxLayout(detail_group)

        self.thumb_label = QLabel("Preview Thumbnail")
        self.thumb_label.setFixedSize(288, 162)
        self.thumb_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumb_label.setStyleSheet("border: 1px solid #383F4E; border-radius: 6px;")
        dg_layout.addWidget(self.thumb_label, alignment=Qt.AlignmentFlag.AlignHCenter)

        self.health_badge = QLabel("Select a project")
        self.health_badge.setProperty("badgeRole", "neutral")
        dg_layout.addWidget(self.health_badge, alignment=Qt.AlignmentFlag.AlignLeft)

        self.meta_label = QLabel("Select a recent project to view its resolution, FPS, scenes, and health.")
        self.meta_label.setWordWrap(True)
        dg_layout.addWidget(self.meta_label)

        dg_layout.addStretch(1)

        act_row1 = QHBoxLayout()
        self.open_sel_btn = QPushButton("Open Selected")
        self.open_sel_btn.setProperty("buttonRole", "primary")
        self.reveal_btn = QPushButton("Reveal in Finder")
        self.open_sel_btn.clicked.connect(self._open_selected)
        self.reveal_btn.clicked.connect(self._reveal_selected)
        act_row1.addWidget(self.open_sel_btn)
        act_row1.addWidget(self.reveal_btn)
        dg_layout.addLayout(act_row1)

        act_row2 = QHBoxLayout()
        self.rename_btn = QPushButton("Rename")
        self.dup_btn = QPushButton("Duplicate")
        self.delete_btn = QPushButton("Delete...")
        self.rename_btn.clicked.connect(self._rename_selected)
        self.dup_btn.clicked.connect(self._duplicate_selected)
        self.delete_btn.clicked.connect(self._delete_selected)
        act_row2.addWidget(self.rename_btn)
        act_row2.addWidget(self.dup_btn)
        act_row2.addWidget(self.delete_btn)
        dg_layout.addLayout(act_row2)

        splitter.addWidget(detail_group)
        splitter.setSizes([580, 380])
        root.addWidget(splitter, stretch=1)

        self.refresh_recent()

    def refresh_recent(self) -> None:
        self.recent_list.clear()
        valid_paths: list[str] = []
        for raw_path in self._config.recent_projects:
            p = Path(raw_path)
            manifest_path = p / PROJECT_MANIFEST_FILENAME
            if manifest_path.exists():
                try:
                    m = ProjectManifest.model_validate_json(
                        manifest_path.read_text(encoding="utf-8")
                    )
                    label = f"{m.name}   —   {m.width}×{m.height} @ {m.fps} FPS\n{p}"
                except Exception:
                    label = f"{p.name}   [Manifest warning]\n{p}"
                item = QListWidgetItem(label)
                item.setData(Qt.ItemDataRole.UserRole, str(p))
                self.recent_list.addItem(item)
                valid_paths.append(str(p))

        has_items = bool(valid_paths)
        self.empty_hint.setVisible(not has_items)
        if has_items:
            self.recent_list.setCurrentRow(0)
        else:
            self._on_recent_selected(-1)

    def _selected_path(self) -> Path | None:
        item = self.recent_list.currentItem()
        if item is None:
            return None
        raw = item.data(Qt.ItemDataRole.UserRole)
        return Path(raw) if raw else None

    def _repolish(self, widget: QWidget) -> None:
        st = widget.style()
        if st is not None:
            st.unpolish(widget)
            st.polish(widget)

    def _on_recent_selected(self, _row: int) -> None:
        p = self._selected_path()
        enabled = p is not None and p.exists()
        for b in (
            self.open_sel_btn,
            self.reveal_btn,
            self.rename_btn,
            self.dup_btn,
            self.delete_btn,
        ):
            b.setEnabled(enabled)

        if not enabled or p is None:
            self.thumb_label.setPixmap(QPixmap())
            self.thumb_label.setText("No Project Selected")
            self.health_badge.setText("No Selection")
            self.health_badge.setProperty("badgeRole", "neutral")
            self._repolish(self.health_badge)
            self.meta_label.setText("Select or create a project to begin.")
            return

        report = ProjectIntegrityValidator.validate_project_dir(p)
        if report.passed and not report.recovery_lock_detected:
            self.health_badge.setText(
                f"Healthy  •  {report.available_checkpoints} Checkpoint(s)"
            )
            self.health_badge.setProperty("badgeRole", "success")
        elif report.recovery_lock_detected:
            self.health_badge.setText("Recovery Available (Interrupted Session)")
            self.health_badge.setProperty("badgeRole", "warning")
        else:
            self.health_badge.setText("Integrity Issue Detected")
            self.health_badge.setProperty("badgeRole", "error")
        self._repolish(self.health_badge)

        manifest_path = p / PROJECT_MANIFEST_FILENAME
        try:
            m = ProjectManifest.model_validate_json(
                manifest_path.read_text(encoding="utf-8")
            )
            scenes_dir = p / "scenes"
            scene_dirs = [d for d in scenes_dir.iterdir() if d.is_dir()] if scenes_dir.exists() else []
            self.meta_label.setText(
                f"<b>{m.name}</b><br>"
                f"Resolution: {m.width} × {m.height}  |  Frame Rate: {m.fps} FPS<br>"
                f"Scenes: {len(scene_dirs)}  |  Updated: {m.updated_at[:19].replace('T', ' ')}<br>"
                f"Location: <code>{p}</code>"
            )
            # Load first drawing thumbnail lazily if present
            first_json = next((p / "scenes").glob("*/drawings/*.json"), None)
            if first_json is not None:
                drw = DrawingData.model_validate_json(
                    first_json.read_text(encoding="utf-8")
                )
                qimg = self._cache.get_thumbnail(drw, width=280)
                self.thumb_label.setPixmap(QPixmap.fromImage(qimg))
            else:
                self.thumb_label.setPixmap(QPixmap())
                self.thumb_label.setText("Empty Scene")
        except Exception as exc:
            self.meta_label.setText(f"Could not read manifest: {exc}")

    def _open_selected(self) -> None:
        p = self._selected_path()
        if p is not None:
            self.open_recent_requested.emit(str(p))

    def _reveal_selected(self) -> None:
        p = self._selected_path()
        if p is not None and p.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))

    def _rename_selected(self) -> None:
        p = self._selected_path()
        if p is None:
            return
        manifest_path = p / PROJECT_MANIFEST_FILENAME
        if not manifest_path.exists():
            return
        m = ProjectManifest.model_validate_json(manifest_path.read_text(encoding="utf-8"))
        new_name, ok = QInputDialog.getText(
            self, "Rename Project", "New project title:", text=m.name
        )
        if ok and new_name.strip():
            proj = ProjectManager.open_project(p)
            proj.manifest.name = new_name.strip()
            ProjectManager.save_project(proj, operation_type="project_rename")
            self.refresh_recent()

    def _duplicate_selected(self) -> None:
        p = self._selected_path()
        if p is None:
            return
        target = p.parent / f"{p.name}_Copy"
        suffix = 2
        while target.exists():
            target = p.parent / f"{p.name}_Copy{suffix}"
            suffix += 1
        proj = ProjectManager.open_project(p)
        cloned = ProjectManager.save_project_as(
            proj, target, new_name=f"{proj.manifest.name} Copy"
        )
        self._config.record_recent_project(cloned.root_dir)
        self.refresh_recent()

    def _delete_selected(self) -> None:
        p = self._selected_path()
        if p is None:
            return
        reply = QMessageBox.question(
            self,
            "Confirm Project Deletion",
            f"Permanently delete project folder '{p.name}' and all its drawings from disk?\n\n"
            f"Location: {p}\n\nThis action cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            shutil.rmtree(p, ignore_errors=True)
            self._config.remove_recent_project(p)
            self.refresh_recent()
            _ = atomic_write_text  # keep import clean
