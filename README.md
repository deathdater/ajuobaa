# Ajuobaa

<p align="left">
  <img src="assets/branding/logo/ajuobaa-primary.svg" alt="Ajuobaa — Bring Stories to Life" width="420"/>
</p>

**Bring Stories to Life.**
*Your imagination. Your drawings. Your animation.*

**Ajuobaa** is an offline-first, AI-assisted traditional 2D animation studio built for macOS on Apple Silicon. It helps creators transform written stories into structured scenes, storyboards, consistent character sheets, editable pose-to-pose keyframes, smooth in-betweens, and hand-drawn frame-by-frame 2D animations — 100% locally on your Mac.

---

## 1. Product Purpose

Ajuobaa is a complete desktop 2D animation production environment — not a cloud wrapper or isolated image generator. Every drawing is stored as editable vector strokes, layers, pose guides, and timeline exposures (`project.json` + SQLite `project.db` + JSON stroke assets), keeping the human creator in full artistic control at every approval checkpoint.

## 2. Core Capabilities

### Implemented (`v0.2.0`)
- **Hand-Drawn 2D Animation Studio**: Custom `QPainter` canvas with Pencil (`P`), Brush (`B`), and Eraser (`E`), brush presets, Catmull-Rom spline smoothing (preserving original `(x, y, pressure)` points), multi-layer stack with visibility/opacity/locking, Undo/Redo, Zoom/Pan/Fit, Grid, and **Distraction-Free Canvas Mode** (`Cmd+\`).
- **Virtualized Exposure-Sheet Timeline & Onion Skin**: Separate underlying drawings from timeline exposures (`KEY` vs `HOLD` for animating on 1s, 2s, or holds), drag-scrubbing across hundreds of frames (`O(visible)` cost), and warm-red / cool-blue Onion Skin ghosts (`O`).
- **Story Director & Storyboard Planner**: Convert plain-English stories into characters, props, scenes, and camera shots via local Apple Silicon MLX (`Qwen3-0.6B-MLX-4bit`) with strict Pydantic validation and JSON repair retries — or via **Quick Local Parse** with zero AI models installed.
- **Character Studio**: Persistent identity profiles, enforced head-to-body proportions, colour palettes, 15 editable turnaround/expression/pose reference drawings per character, and automated consistency checks.
- **Keyframe, In-Between & Continuity Engines**: 14-joint geometric `PoseEngine`, cubic slow-in/slow-out `MotionEngine` with movement arcs, reusable backgrounds, tracked interactive props, continuity validation, and selective single-frame regeneration.
- **Streaming Video & Sequence Export**: Background non-blocking export to **H.264 MP4** (via local FFmpeg), **Animated GIF**, and **PNG Frame Sequences** without flattening your editable project.
- **macOS Experience & Reliability**: **Ajuobaa Midnight** (Dark), **Ajuobaa Paper** (Light), and **System** appearances, First-Run Welcome & Guided Sample Project, Searchable In-App **Help Centre** (`Cmd+?`), Guided Interactive Tutorials, 7-state Model Lifecycle Manager (`IN_USE` guard + idle auto-unload), byte-bounded `QImage` cache, SQLite integrity validator, incremental autosave, recovery checkpoints, and 19-code diagnostics.

### Planned for Future Releases
- Multi-track timeline audio waveform playback and direct FFmpeg audio muxing.
- Lasso vector selection, flood fill, and free-transform manipulator handles.
- Optional verified `mlx-vlm` visual-language frame critique integration (`SmolVLM-500M`).
- Signed & notarized universal macOS `.dmg` installer distribution.

---

## 3. System Requirements

- **OS**: macOS on Apple Silicon (`M1` or newer, `arm64`)
- **Memory**: 16 GB unified memory recommended
- **Runtime**: Python `3.11.x` (`arm64` / `universal2`)
- **Video Encoding**: Local `ffmpeg` binary (`brew install ffmpeg`)
- **Network**: None required during normal operation (used only during initial package installation or explicit user-initiated model download)

---

## 4. Installation

```bash
chmod +x scripts/setup_macos.sh
./scripts/setup_macos.sh
```

Or manually:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
python scripts/verify_environment.py
```

---

## 5. Optional Local AI Model Installation

Ajuobaa works out of the box in **Manual Drawing Mode** and **Quick Local Parse Mode** without any AI model weights installed. To enable local neural story analysis with MLX on Apple Silicon:

```bash
.venv/bin/pip install -e ".[ai]"
.venv/bin/python scripts/install_models.py --model qwen3-0.6b-mlx-4bit --test
```

Models are stored outside the app bundle in `~/.ajuobaa/models/` (existing installations in `~/.offline_animation_studio/models/` are detected automatically). Models are **never** downloaded silently.

---

## 6. Offline Operation

Once dependencies (and any optional model weights) are installed, Ajuobaa runs 100% air-gapped with zero cloud API keys, zero telemetry, and zero external network calls. This is continuously enforced by [`tests/offline/test_offline_guarantees.py`](tests/offline/test_offline_guarantees.py), which blocks `socket.socket` across the entire story-to-MP4 production workflow.

---

## 7. Running Ajuobaa

```bash
.venv/bin/python -m app.main
```

Open an existing project directly on launch:

```bash
.venv/bin/python -m app.main --project "/path/to/MyAnimationProject"
```

Build a native macOS `Ajuobaa.app` bundle (with `Ajuobaa.icns`):

```bash
chmod +x scripts/package_macos.sh
./scripts/package_macos.sh
```

---

## 8. Running Automated Tests

```bash
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -v
```

---

## 9. Documentation

- [Documentation Index](docs/README.md)
- [Getting Started](docs/GETTING_STARTED.md)
- [User Guide](docs/USER_GUIDE.md)
- [Animation Fundamentals](docs/ANIMATION_FUNDAMENTALS.md)
- [Brand Guidelines](docs/BRAND_GUIDELINES.md) • [Brand Identity](docs/BRAND_IDENTITY.md) • [Logo Usage](docs/LOGO_USAGE.md) • [Colour System](docs/COLOUR_SYSTEM.md) • [Typography](docs/TYPOGRAPHY.md)
- [Product Overview](docs/PRODUCT_OVERVIEW.md)
- [AI Model Guide](docs/AI_MODEL_GUIDE.md) • [Offline Operation](docs/OFFLINE_OPERATION.md)
- [Performance Guide](docs/PERFORMANCE_GUIDE.md) • [Diagnostics Guide](docs/DIAGNOSTICS_GUIDE.md) • [Backup & Recovery](docs/BACKUP_AND_RECOVERY.md)
- [Keyboard Shortcuts](docs/KEYBOARD_SHORTCUTS.md) • [Accessibility](docs/ACCESSIBILITY.md) • [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Architecture](docs/ARCHITECTURE.md) • [Project Format](docs/PROJECT_FORMAT.md) • [Error Catalog](ERROR_CATALOG.md) • [Release Notes](RELEASE_NOTES.md)

---

## 10. Contributing

1. Keep `core/`, `storage/`, `animation/`, `rendering/`, `inference/`, `intelligence/`, and `agent/` free of UI (`PySide6`) imports.
2. Preserve offline-first guarantees — never introduce cloud API fallbacks, telemetry, or silent downloads.
3. Run `QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -v` and ensure all unit, integration, UI, offline, recovery, branding, and documentation tests pass before submitting changes.

---

## 11. Licence & Attribution

- **Ajuobaa Application Source Code & Original Brand Assets**: Copyright (c) 2026 `@deathdater`, released under the [MIT License](LICENSE).
- **Third-Party Libraries & Optional Models**: PySide6 (Qt for Python / LGPLv3), Pillow, NumPy, Pydantic, SQLAlchemy, Alembic, MLX / MLX-LM, FFmpeg, and optional local model weights (such as `Qwen3-0.6B-MLX-4bit` under Apache-2.0) are governed by their respective upstream licences and attributions listed in `models/manifest.json` and the in-app **About Ajuobaa** screen.
