"""Settings & Personalization dialog organized across Appearance, Animation, AI, Performance, and Privacy."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core.config import AppConfig
from ui.design_system import ACCENT_PRESETS


class SettingsDialog(QDialog):
    """Comprehensive macOS preferences dialog applying changes live."""

    settings_applied = Signal(object)  # AppConfig

    def __init__(self, config: AppConfig, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Settings & Personalization")
        self.setMinimumSize(520, 420)
        self.setAccessibleName("Settings and Personalization")
        self._config = config

        layout = QVBoxLayout(self)
        tabs = QTabWidget()

        # 1. Appearance Tab
        app_tab = QWidget()
        app_form = QFormLayout(app_tab)

        self.appearance_combo = QComboBox()
        self.appearance_combo.addItem("Dark Studio", "dark")
        self.appearance_combo.addItem("Light Paper", "light")
        self.appearance_combo.addItem("Match macOS System", "system")
        idx_ap = self.appearance_combo.findData(config.appearance_mode)
        if idx_ap >= 0:
            self.appearance_combo.setCurrentIndex(idx_ap)
        app_form.addRow("Appearance:", self.appearance_combo)

        self.accent_combo = QComboBox()
        for key in ACCENT_PRESETS:
            self.accent_combo.addItem(key.title(), key)
        idx_ac = self.accent_combo.findData(config.accent_color)
        if idx_ac >= 0:
            self.accent_combo.setCurrentIndex(idx_ac)
        app_form.addRow("Accent Colour:", self.accent_combo)

        self.scale_spin = QDoubleSpinBox()
        self.scale_spin.setRange(0.85, 1.35)
        self.scale_spin.setSingleStep(0.05)
        self.scale_spin.setValue(config.ui_scale)
        app_form.addRow("Interface Text Scale:", self.scale_spin)

        self.reduce_motion_chk = QCheckBox("Reduce interface motion and transitions")
        self.reduce_motion_chk.setChecked(config.reduced_motion)
        app_form.addRow("", self.reduce_motion_chk)
        tabs.addTab(app_tab, "Appearance")

        # 2. Animation & Workspace Tab
        anim_tab = QWidget()
        anim_form = QFormLayout(anim_tab)

        self.fps_spin = QSpinBox()
        self.fps_spin.setRange(1, 60)
        self.fps_spin.setValue(config.default_fps)
        anim_form.addRow("Default FPS:", self.fps_spin)

        self.width_spin = QSpinBox()
        self.width_spin.setRange(320, 3840)
        self.width_spin.setSingleStep(16)
        self.width_spin.setValue(config.default_width)
        anim_form.addRow("Default Canvas Width:", self.width_spin)

        self.height_spin = QSpinBox()
        self.height_spin.setRange(240, 2160)
        self.height_spin.setSingleStep(16)
        self.height_spin.setValue(config.default_height)
        anim_form.addRow("Default Canvas Height:", self.height_spin)

        self.preview_combo = QComboBox()
        self.preview_combo.addItem("Full Quality (100%)", 1.0)
        self.preview_combo.addItem("Medium Proxy (75%)", 0.75)
        self.preview_combo.addItem("Fast Low-Memory Proxy (50%)", 0.5)
        idx_pr = self.preview_combo.findData(config.preview_scale)
        if idx_pr >= 0:
            self.preview_combo.setCurrentIndex(idx_pr)
        anim_form.addRow("Canvas Preview Resolution:", self.preview_combo)

        self.crf_spin = QSpinBox()
        self.crf_spin.setRange(10, 32)
        self.crf_spin.setValue(config.export_crf)
        anim_form.addRow("Default MP4 Quality (CRF):", self.crf_spin)
        tabs.addTab(anim_tab, "Animation")

        # 3. AI & Performance Tab
        perf_tab = QWidget()
        perf_form = QFormLayout(perf_tab)

        self.idle_unload_spin = QSpinBox()
        self.idle_unload_spin.setRange(30, 7200)
        self.idle_unload_spin.setSingleStep(30)
        self.idle_unload_spin.setSuffix(" sec")
        self.idle_unload_spin.setValue(config.model_idle_unload_seconds)
        perf_form.addRow("Unload Idle AI Model After:", self.idle_unload_spin)

        self.cache_spin = QSpinBox()
        self.cache_spin.setRange(32, 1024)
        self.cache_spin.setSingleStep(32)
        self.cache_spin.setSuffix(" MB")
        self.cache_spin.setValue(config.image_cache_limit_mb)
        perf_form.addRow("QImage Render Cache Limit:", self.cache_spin)

        self.mem_warn_spin = QSpinBox()
        self.mem_warn_spin.setRange(512, 8192)
        self.mem_warn_spin.setSingleStep(128)
        self.mem_warn_spin.setSuffix(" MB")
        self.mem_warn_spin.setValue(config.memory_warning_mb)
        perf_form.addRow("Memory Headroom Warning:", self.mem_warn_spin)

        self.autosave_chk = QCheckBox("Enable incremental background autosave")
        self.autosave_chk.setChecked(config.autosave_enabled)
        perf_form.addRow("", self.autosave_chk)

        self.autosave_spin = QSpinBox()
        self.autosave_spin.setRange(10, 3600)
        self.autosave_spin.setSuffix(" sec")
        self.autosave_spin.setValue(config.autosave_interval_seconds)
        perf_form.addRow("Autosave Interval:", self.autosave_spin)
        tabs.addTab(perf_tab, "AI & Performance")

        # 4. Privacy & Offline Tab
        priv_tab = QWidget()
        priv_form = QFormLayout(priv_tab)

        self.offline_chk = QCheckBox("Enforce strict offline operation (never connect automatically)")
        self.offline_chk.setChecked(config.strict_offline_mode)
        priv_form.addRow("", self.offline_chk)

        self.log_ret_spin = QSpinBox()
        self.log_ret_spin.setRange(1, 20)
        self.log_ret_spin.setSuffix(" files")
        self.log_ret_spin.setValue(config.log_retention_files)
        priv_form.addRow("Rotating Log Retention:", self.log_ret_spin)
        tabs.addTab(priv_tab, "Privacy & Offline")

        layout.addWidget(tabs)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._apply_and_close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _apply_and_close(self) -> None:
        c = self._config
        c.appearance_mode = str(self.appearance_combo.currentData())
        c.accent_color = str(self.accent_combo.currentData())
        c.ui_scale = self.scale_spin.value()
        c.reduced_motion = self.reduce_motion_chk.isChecked()
        c.default_fps = self.fps_spin.value()
        c.default_width = self.width_spin.value()
        c.default_height = self.height_spin.value()
        c.preview_scale = float(self.preview_combo.currentData())
        c.export_crf = self.crf_spin.value()
        c.model_idle_unload_seconds = self.idle_unload_spin.value()
        c.image_cache_limit_mb = self.cache_spin.value()
        c.memory_warning_mb = self.mem_warn_spin.value()
        c.autosave_enabled = self.autosave_chk.isChecked()
        c.autosave_interval_seconds = self.autosave_spin.value()
        c.strict_offline_mode = self.offline_chk.isChecked()
        c.log_retention_files = self.log_ret_spin.value()
        self.settings_applied.emit(c)
        self.accept()
