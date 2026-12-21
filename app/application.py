"""Qt application bootstrap, brand icon & splash initialization, data migration, and onboarding."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from core.config import AppConfig
from core.constants import APP_BUNDLE_ID, APP_NAME, APP_VERSION, brand_assets_dir
from core.logging import configure_logging
from core.paths import ajuobaa_data_dir, ensure_app_data_migrated
from ui.design_system import build_stylesheet, resolve_tokens
from ui.main_window import MainWindow
from ui.splash_screen import AjuobaaSplashScreen


def default_config_dir() -> Path:
    return ajuobaa_data_dir()


def run_application(argv: list[str] | None = None, project_dir: Path | None = None) -> int:
    """Launch the Ajuobaa desktop application on macOS."""
    ensure_app_data_migrated()
    cfg_dir = default_config_dir()
    config_path = cfg_dir / "config.json"
    config = AppConfig.load(config_path)
    configure_logging(
        log_dir=cfg_dir / "logs",
        backup_count=config.log_retention_files,
    )

    app = QApplication(argv if argv is not None else sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setDesktopFileName(APP_BUNDLE_ID)

    icon_png = brand_assets_dir() / "icons" / "app-icon-1024.png"
    if icon_png.exists():
        app.setWindowIcon(QIcon(str(icon_png)))

    tokens = resolve_tokens(config.appearance_mode, config.accent_color)
    app.setStyleSheet(build_stylesheet(tokens, ui_scale=config.ui_scale))

    splash: AjuobaaSplashScreen | None = None
    if AjuobaaSplashScreen.should_show(reduced_motion=config.reduced_motion):
        splash = AjuobaaSplashScreen()
        splash.show()
        app.processEvents()

    window = MainWindow(
        config=config,
        initial_project_dir=project_dir,
        config_path=config_path,
    )
    window.show()

    if splash is not None:
        QTimer.singleShot(450, lambda: splash.finish(window))

    if not config.onboarding_completed and project_dir is None:
        QTimer.singleShot(250, window.show_onboarding_dialog)

    return app.exec()
