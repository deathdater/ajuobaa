"""Tests verifying Ajuobaa brand assets, macOS ICNS/iconset, About/Splash screens, and legacy data migration."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image

from core.constants import (
    APP_BUNDLE_ID,
    APP_COPYRIGHT,
    APP_NAME,
    brand_assets_dir,
    repo_root_dir,
)
from core.paths import ensure_app_data_migrated
from inference.model_manager import ModelManager
from storage.project_manager import ProjectManager
from ui.about_dialog import AboutDialog
from ui.main_window import MainWindow
from ui.splash_screen import AjuobaaSplashScreen, build_splash_pixmap


def test_ajuobaa_identity_svg_logos_and_macos_icons() -> None:
    assert APP_NAME == "Ajuobaa"
    assert APP_BUNDLE_ID == "io.github.deathdater.ajuobaa"

    branding = brand_assets_dir()
    svg_files = (
        branding / "logo" / "ajuobaa-primary.svg",
        branding / "logo" / "ajuobaa-dark.svg",
        branding / "logo" / "ajuobaa-light.svg",
        branding / "logo" / "ajuobaa-symbol.svg",
        branding / "logo" / "ajuobaa-monochrome.svg",
        branding / "icons" / "app-icon-source.svg",
    )
    for svg in svg_files:
        assert svg.exists(), f"Missing SVG asset: {svg}"
        tree = ET.parse(svg)
        assert tree.getroot().tag.endswith("svg")

    # Verify palette tokens and typography guidelines
    tokens_path = branding / "palette" / "brand-tokens.json"
    assert tokens_path.exists()
    tokens_json = json.loads(tokens_path.read_text(encoding="utf-8"))
    assert tokens_json["brand"] == "Ajuobaa"
    assert (branding / "typography" / "typography-guidelines.md").exists()

    # Verify 1024 master PNG has transparent squircle corners
    icon_1024 = branding / "icons" / "app-icon-1024.png"
    assert icon_1024.exists()
    with Image.open(icon_1024) as img:
        assert img.size == (1024, 1024)
        assert img.mode == "RGBA"
        # Top-left outer pixel (0, 0) must be transparent; center (512, 512) must be opaque
        assert img.getpixel((0, 0))[3] == 0
        assert img.getpixel((512, 512))[3] == 255

    # Verify all 10 macOS Retina iconset slices + compiled Ajuobaa.icns magic header
    iconset_dir = branding / "icons" / "macos" / "Ajuobaa.iconset"
    expected_slices = {
        "icon_16x16.png": 16,
        "icon_16x16@2x.png": 32,
        "icon_32x32.png": 32,
        "icon_32x32@2x.png": 64,
        "icon_128x128.png": 128,
        "icon_128x128@2x.png": 256,
        "icon_256x256.png": 256,
        "icon_256x256@2x.png": 512,
        "icon_512x512.png": 512,
        "icon_512x512@2x.png": 1024,
    }
    for fname, px in expected_slices.items():
        p = iconset_dir / fname
        assert p.exists(), f"Missing iconset slice: {fname}"
        with Image.open(p) as sl:
            assert sl.size == (px, px)

    icns_path = branding / "icons" / "macos" / "Ajuobaa.icns"
    assert icns_path.exists()
    assert icns_path.read_bytes()[:4] == b"icns"


def test_legacy_user_data_projects_and_models_migration(tmp_path: Path, monkeypatch) -> None:
    fake_home = tmp_path / "FakeHome"
    legacy_dir = fake_home / ".offline_animation_studio"
    legacy_models = legacy_dir / "models" / "qwen3-0.6b-mlx-4bit"
    legacy_models.mkdir(parents=True)
    (legacy_models / "config.json").write_text('{"model_type": "qwen3"}', encoding="utf-8")
    (legacy_models / "model.safetensors").write_bytes(b"fake_weights")

    # Create a real legacy project under ~/Movies/OfflineAnimationStudio/LegacyShort
    legacy_proj_dir = fake_home / "Movies" / "OfflineAnimationStudio" / "LegacyShort"
    ProjectManager.create_project(legacy_proj_dir, "Legacy Short")

    (legacy_dir / "config.json").write_text(
        json.dumps({"appearance_mode": "light", "recent_projects": []}),
        encoding="utf-8",
    )

    report = ensure_app_data_migrated(home=fake_home)
    assert report.migrated_config
    assert str(legacy_proj_dir.resolve()) in report.discovered_legacy_projects

    # Verify original legacy directory was preserved untouched as backup
    assert (legacy_dir / "config.json").exists()
    assert (legacy_models / "model.safetensors").exists()

    # Verify migrated config in ~/.ajuobaa/config.json includes discovered legacy project
    migrated_cfg = json.loads((fake_home / ".ajuobaa" / "config.json").read_text(encoding="utf-8"))
    assert migrated_cfg["appearance_mode"] == "light"
    assert str(legacy_proj_dir.resolve()) in migrated_cfg["recent_projects"]

    # Verify legacy project opens cleanly in ProjectManager
    reopened = ProjectManager.open_project(legacy_proj_dir)
    assert reopened.manifest.name == "Legacy Short"

    # Verify ModelManager automatically discovers model weights from legacy ~/.offline_animation_studio/models/
    monkeypatch.setattr("core.paths.Path.home", lambda: fake_home)
    mgr = ModelManager()
    assert mgr.is_installed("qwen3-0.6b-mlx-4bit")
    assert mgr.model_path("qwen3-0.6b-mlx-4bit") == legacy_models.resolve()


def test_about_dialog_splash_and_brand_docs(qtbot, tmp_path: Path) -> None:
    win = MainWindow(config_path=tmp_path / "config.json")
    qtbot.addWidget(win)
    assert win.windowTitle().endswith("— Ajuobaa")
    assert not win.windowIcon().isNull()

    about = AboutDialog(model_manager=win.model_manager)
    qtbot.addWidget(about)
    assert about.windowTitle() == "About Ajuobaa"
    assert "@deathdater" in APP_COPYRIGHT

    splash_pix = build_splash_pixmap()
    assert not splash_pix.isNull()
    # Offscreen test runner must auto-skip blocking splash screen
    assert not AjuobaaSplashScreen.should_show(reduced_motion=False)
    assert not AjuobaaSplashScreen.should_show(reduced_motion=True)

    root = repo_root_dir()
    for doc_rel in (
        "README.md",
        "RELEASE_NOTES.md",
        "docs/BRAND_GUIDELINES.md",
        "docs/BRAND_IDENTITY.md",
        "docs/LOGO_USAGE.md",
        "docs/COLOUR_SYSTEM.md",
        "docs/TYPOGRAPHY.md",
        "docs/PRODUCT_OVERVIEW.md",
    ):
        p = root / doc_rel
        assert p.exists(), f"Missing brand document: {doc_rel}"
        assert "Ajuobaa" in p.read_text(encoding="utf-8")
