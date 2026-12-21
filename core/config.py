"""Local application configuration and personalization architecture."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from pydantic import BaseModel, Field

from core.constants import (
    DEFAULT_CANVAS_HEIGHT,
    DEFAULT_CANVAS_WIDTH,
    DEFAULT_FPS,
    DEFAULT_ONION_NEXT_COLOR,
    DEFAULT_ONION_NEXT_FRAMES,
    DEFAULT_ONION_OPACITY,
    DEFAULT_ONION_PREV_COLOR,
    DEFAULT_ONION_PREV_FRAMES,
)


class AppConfig(BaseModel):
    """Persistent user preferences organized across Appearance, Workspace, Animation, AI, Performance, and Privacy."""

    # Appearance
    appearance_mode: str = "dark"  # "dark", "light", "system"
    accent_color: str = "blue"  # "blue", "indigo", "teal", "amber", "rose"
    ui_scale: float = Field(default=1.0, ge=0.85, le=1.35)
    reduced_motion: bool = False

    # Workspace
    show_sidebar: bool = True
    show_layer_panel: bool = True
    show_inspector: bool = True
    default_zoom: float = Field(default=0.65, ge=0.1, le=4.0)
    onboarding_completed: bool = False

    # Animation
    default_fps: int = DEFAULT_FPS
    default_width: int = DEFAULT_CANVAS_WIDTH
    default_height: int = DEFAULT_CANVAS_HEIGHT
    default_exposure: int = Field(default=1, ge=1, le=6)
    preview_scale: float = Field(default=1.0, ge=0.25, le=1.0)
    export_crf: int = Field(default=18, ge=10, le=32)

    # Onion Skin
    onion_prev_frames: int = DEFAULT_ONION_PREV_FRAMES
    onion_next_frames: int = DEFAULT_ONION_NEXT_FRAMES
    onion_opacity: float = DEFAULT_ONION_OPACITY
    onion_prev_color: str = DEFAULT_ONION_PREV_COLOR
    onion_next_color: str = DEFAULT_ONION_NEXT_COLOR

    # AI & Models
    preferred_llm_id: str = "qwen3-0.6b-mlx-4bit"
    model_idle_unload_seconds: int = Field(default=300, ge=30, le=7200)
    auto_approve_inbetweens: bool = False
    memory_warning_mb: int = Field(default=1200, ge=512, le=8192)

    # Performance
    image_cache_limit_mb: int = Field(default=256, ge=32, le=2048)
    autosave_enabled: bool = True
    autosave_interval_seconds: int = Field(default=120, ge=10, le=3600)

    # Privacy & Offline
    strict_offline_mode: bool = True
    log_retention_files: int = Field(default=5, ge=1, le=20)
    default_projects_dir: str = str(Path.home() / "Movies" / "Ajuobaa")
    ffmpeg_path: str | None = None
    recent_projects: list[str] = Field(default_factory=list)

    def record_recent_project(self, project_dir: Path) -> None:
        resolved = str(Path(project_dir).resolve())
        self.recent_projects = [resolved] + [
            p for p in self.recent_projects if p != resolved
        ][:14]

    def remove_recent_project(self, project_dir: str | Path) -> None:
        target = str(Path(project_dir).resolve())
        self.recent_projects = [p for p in self.recent_projects if p != target]

    def resolve_ffmpeg(self) -> str | None:
        if self.ffmpeg_path and Path(self.ffmpeg_path).exists():
            return self.ffmpeg_path
        found = shutil.which("ffmpeg")
        if found:
            return found
        for candidate in ("/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg"):
            if Path(candidate).exists():
                return candidate
        return None

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(self.model_dump_json(indent=2), encoding="utf-8")
        tmp.replace(path)

    @classmethod
    def load(cls, path: Path) -> AppConfig:
        if not path.exists():
            return cls()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return cls.model_validate(data)
        except Exception:
            return cls()
