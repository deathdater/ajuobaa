"""Memory-stability multi-cycle test and 22-document documentation synchronization suite."""

from __future__ import annotations

import gc
import re
from pathlib import Path

import psutil

from core.errors import ERROR_CATALOG
from core.help_articles import HELP_ARTICLES
from core.schemas import StrokeData, StrokePoint, ToolType
from core.shortcuts import SHORTCUT_REGISTRY
from ui.image_cache import SharedImageBufferManager
from ui.main_window import MainWindow

REPO_ROOT = Path(__file__).resolve().parent.parent.parent

REQUIRED_22_DOCS = (
    "README.md",
    "GETTING_STARTED.md",
    "USER_GUIDE.md",
    "ANIMATION_FUNDAMENTALS.md",
    "STORY_DIRECTOR_GUIDE.md",
    "CHARACTER_DESIGN_GUIDE.md",
    "ANIMATION_EDITOR_GUIDE.md",
    "TIMELINE_AND_ONION_SKIN.md",
    "AUDIO_AND_EXPORT.md",
    "AI_MODEL_GUIDE.md",
    "OFFLINE_OPERATION.md",
    "TROUBLESHOOTING.md",
    "FAQ.md",
    "KEYBOARD_SHORTCUTS.md",
    "ACCESSIBILITY.md",
    "PERFORMANCE_GUIDE.md",
    "DIAGNOSTICS_GUIDE.md",
    "BACKUP_AND_RECOVERY.md",
    "ARCHITECTURE.md",
    "PROJECT_FORMAT.md",
    "ERROR_CATALOG.md",
    "RELEASE_NOTES.md",
)


def test_memory_stability_across_repeated_edit_play_save_reopen_cycles(
    qtbot, tmp_path: Path
) -> None:
    """Section 16 Memory Test: repeated open -> draw -> switch -> play -> stop -> save -> reopen cycles."""
    win = MainWindow(config_path=tmp_path / "config.json")
    qtbot.addWidget(win)
    win.shared_image_cache.set_limit_mb(32.0)

    proc = psutil.Process()
    rss_after_warmup = 0.0

    for cycle in range(6):
        pdir = tmp_path / f"CycleProj_{cycle}"
        win.new_project(pdir, f"Cycle {cycle}", fps=12, width=1280, height=720, record_recent=False)
        for f in range(4):
            if f > 0:
                win.add_blank_frame()
            pts = [StrokePoint(x=40 + i * 12, y=60 + f * 30, pressure=0.85) for i in range(20)]
            win.canvas.stroke_committed.emit(
                StrokeData(tool=ToolType.BRUSH, size=6.0, points=pts)
            )
            # Trigger QImage compositing & cache storage
            assert win.exposure_sheet is not None
            drw = win.exposure_sheet.get_drawing_at(f)
            _ = win.shared_image_cache.get_qimage(drw, scale=1.0)

        for idx in range(4):
            win.select_frame(idx)
        win.start_playback()
        win.stop_playback()
        win.save_project()
        win.open_project(pdir, record_recent=False)

        cstats = win.shared_image_cache.stats()
        assert cstats.total_bytes_mb <= 32.0

        gc.collect()
        if cycle == 1:
            rss_after_warmup = proc.memory_info().rss / (1024 * 1024)

    rss_final = proc.memory_info().rss / (1024 * 1024)
    # After 32 MB cache warm-up (cycle 1), steady-state RSS drift across 4 more full lifecycles must stay < 48 MB
    assert (rss_final - rss_after_warmup) < 48.0


def test_image_cache_byte_eviction_and_pressure_trim() -> None:
    from core.schemas import DrawingData, LayerData

    cache = SharedImageBufferManager(max_megabytes=16.0)
    for i in range(12):
        d = DrawingData(
            id=f"drw_cache_{i}",
            width=1280,
            height=720,
            layers=[LayerData(name="Ink")],
        )
        _ = cache.get_qimage(d, scale=1.0)
    # 12 frames * 3.68 MB = 44 MB raw, must be evicted down <= 16 MB
    assert cache.stats().total_bytes_mb <= 16.0

    cache.trim_under_pressure(retain_ratio=0.25)
    assert cache.stats().total_bytes_mb <= 4.5


def test_all_22_docs_help_links_and_shortcuts_are_synchronized() -> None:
    docs_dir = REPO_ROOT / "docs"
    for fname in REQUIRED_22_DOCS:
        fpath = docs_dir / fname
        assert fpath.exists(), f"Missing required documentation file: docs/{fname}"
        assert fpath.stat().st_size > 200, f"Documentation file too short: docs/{fname}"

    # Verify all markdown links in docs/README.md resolve on disk
    readme_text = (docs_dir / "README.md").read_text(encoding="utf-8")
    for link in re.findall(r"\]\(([^)]+\.md)\)", readme_text):
        target = (docs_dir / link).resolve()
        assert target.exists(), f"Broken link in docs/README.md: {link}"

    # Verify every ErrorCatalog doc_topic resolves to a real HelpArticle
    valid_topics = {art.topic_id for art in HELP_ARTICLES}
    for desc in ERROR_CATALOG.values():
        assert desc.doc_topic in valid_topics, (
            f"Error {desc.code.value} references unknown Help topic '{desc.doc_topic}'"
        )

    # Verify every registered keyboard shortcut is documented in docs/KEYBOARD_SHORTCUTS.md
    shortcuts_doc = (docs_dir / "KEYBOARD_SHORTCUTS.md").read_text(encoding="utf-8")
    for spec in SHORTCUT_REGISTRY:
        assert spec.macos_display in shortcuts_doc, (
            f"Shortcut '{spec.action}' ({spec.macos_display}) missing from docs/KEYBOARD_SHORTCUTS.md"
        )
