"""First-run system readiness verification and guided onboarding wizard."""

from __future__ import annotations

import platform
import shutil
import sys
from pathlib import Path

import psutil
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from core.config import AppConfig
from core.constants import (
    APP_DESCRIPTION,
    APP_NAME,
    APP_TAGLINE_PRIMARY,
    brand_assets_dir,
)
from inference.model_manager import ModelManager


def run_first_run_checks(config: AppConfig, model_manager: ModelManager) -> list[tuple[str, bool, str]]:
    """Run friendly, plain-English environment checks without technical jargon."""
    checks: list[tuple[str, bool, str]] = []

    is_mac_arm = platform.system() == "Darwin" and platform.machine() == "arm64"
    checks.append(
        (
            "Apple Silicon Mac",
            is_mac_arm,
            f"Detected {platform.system()} ({platform.machine()}) — native ARM64 acceleration ready."
            if is_mac_arm
            else f"Detected {platform.system()} ({platform.machine()}).",
        )
    )

    py_ok = (3, 11) <= sys.version_info < (3, 13)
    checks.append(
        (
            "Python Runtime",
            py_ok,
            f"Python {sys.version.split()[0]} active.",
        )
    )

    vm = psutil.virtual_memory()
    total_gb = vm.total / (1024**3)
    avail_gb = vm.available / (1024**3)
    checks.append(
        (
            "Unified Memory",
            total_gb >= 8.0,
            f"{total_gb:.0f} GB total ({avail_gb:.1f} GB currently free for drawing and local AI).",
        )
    )

    proj_root = Path(config.default_projects_dir)
    try:
        proj_root.mkdir(parents=True, exist_ok=True)
        usage = shutil.disk_usage(proj_root)
        free_gb = usage.free / (1024**3)
        writable = True
    except OSError:
        free_gb = 0.0
        writable = False
    checks.append(
        (
            "Project Storage & Disk Space",
            writable and free_gb >= 1.0,
            f"Writable project folder with {free_gb:.1f} GB free space ({proj_root})."
            if writable
            else f"Cannot write to {proj_root}. Choose a writable folder in Settings.",
        )
    )

    ffmpeg = config.resolve_ffmpeg()
    checks.append(
        (
            "FFmpeg Video Encoder",
            ffmpeg is not None,
            f"Ready for MP4 video export ({ffmpeg})."
            if ffmpeg
            else "Not found — PNG and GIF export still work; install FFmpeg (`brew install ffmpeg`) for MP4.",
        )
    )

    llm_installed = model_manager.is_installed(config.preferred_llm_id)
    checks.append(
        (
            "Optional Local AI Story Model",
            True,  # Always non-blocking because Manual mode works without any model!
            "Qwen3 0.6B MLX 4-bit installed and ready for offline AI story analysis."
            if llm_installed
            else "Not installed yet — Manual Drawing & Quick Local Parse work immediately; install anytime in Model Manager.",
        )
    )
    return checks


class OnboardingDialog(QDialog):
    """Premium Ajuobaa first-launch welcome experience and readiness check."""

    start_sample_project = Signal()
    create_project_requested = Signal()
    open_project_requested = Signal()
    open_model_manager = Signal()
    start_tutorial = Signal(str)

    def __init__(
        self,
        config: AppConfig,
        model_manager: ModelManager,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Welcome to {APP_NAME}")
        self.setMinimumWidth(610)
        self.setAccessibleName(f"Welcome to {APP_NAME}")
        self._config = config

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        hero_row = QHBoxLayout()
        hero_row.setSpacing(14)
        logo_lbl = QLabel()
        logo_lbl.setFixedSize(64, 64)
        icon_file = brand_assets_dir() / "icons" / "app-icon-1024.png"
        if icon_file.exists():
            pix = QPixmap(str(icon_file))
            if not pix.isNull():
                logo_lbl.setPixmap(
                    pix.scaled(
                        64,
                        64,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
        hero_row.addWidget(logo_lbl)

        hero_text = QVBoxLayout()
        title = QLabel(f"Welcome to {APP_NAME}")
        title.setProperty("typoRole", "workspaceTitle")
        tagline = QLabel(f"<b>{APP_TAGLINE_PRIMARY}</b>")
        intro = QLabel(APP_DESCRIPTION)
        intro.setWordWrap(True)
        hero_text.addWidget(title)
        hero_text.addWidget(tagline)
        hero_text.addWidget(intro)
        hero_row.addLayout(hero_text, stretch=1)
        layout.addLayout(hero_row)

        # System Readiness Summary
        checks_group = QGroupBox("Mac Readiness Check")
        cg_layout = QVBoxLayout(checks_group)
        for name, ok, detail in run_first_run_checks(config, model_manager):
            prefix = "[Ready]" if ok else "[Attention]"
            row_lbl = QLabel(f"<b>{prefix} {name}:</b> {detail}")
            row_lbl.setWordWrap(True)
            cg_layout.addWidget(row_lbl)
        layout.addWidget(checks_group)

        # Setup Mode Choice
        mode_group = QGroupBox("Choose How You Would Like to Work")
        mg_layout = QVBoxLayout(mode_group)
        self.manual_radio = QRadioButton(
            "Manual Drawing Mode — Start drawing, layering, onion-skinning, and exporting right away (zero AI models required)."
        )
        self.ai_radio = QRadioButton(
            "AI-Assisted Production Mode — Transform written stories into storyboards, characters, editable keyframes, and in-betweens."
        )
        self.manual_radio.setChecked(True)
        mg_layout.addWidget(self.manual_radio)
        mg_layout.addWidget(self.ai_radio)
        layout.addWidget(mode_group)

        # Action Buttons: Create Project, Open Project, Explore Sample Animation, Getting Started
        btn_row = QHBoxLayout()
        self.new_proj_btn = QPushButton("Create Project")
        self.new_proj_btn.clicked.connect(self._on_create)

        self.open_proj_btn = QPushButton("Open Project...")
        self.open_proj_btn.clicked.connect(self._on_open)

        self.sample_btn = QPushButton("Explore Sample Animation")
        self.sample_btn.setProperty("buttonRole", "primary")
        self.sample_btn.clicked.connect(self._on_sample)

        self.tutorial_btn = QPushButton("Getting Started Tour")
        self.tutorial_btn.clicked.connect(self._on_tutorial)

        self.models_btn = QPushButton("Model Manager...")
        self.models_btn.clicked.connect(self._on_models)

        btn_row.addWidget(self.new_proj_btn)
        btn_row.addWidget(self.open_proj_btn)
        btn_row.addWidget(self.sample_btn)
        btn_row.addWidget(self.tutorial_btn)
        btn_row.addWidget(self.models_btn)
        btn_row.addStretch(1)

        self.skip_btn = QPushButton("Enter Ajuobaa")
        self.skip_btn.clicked.connect(self._finish)
        btn_row.addWidget(self.skip_btn)
        layout.addLayout(btn_row)

    def _mark_done(self) -> None:
        self._config.onboarding_completed = True

    def _on_create(self) -> None:
        self._mark_done()
        self.create_project_requested.emit()
        self.accept()

    def _on_open(self) -> None:
        self._mark_done()
        self.open_project_requested.emit()
        self.accept()

    def _on_sample(self) -> None:
        self._mark_done()
        self.start_sample_project.emit()
        self.accept()

    def _on_tutorial(self) -> None:
        self._mark_done()
        self.start_tutorial.emit("first_animation")
        self.accept()

    def _on_models(self) -> None:
        self._mark_done()
        self.open_model_manager.emit()
        self.accept()

    def _finish(self) -> None:
        self._mark_done()
        self.accept()
