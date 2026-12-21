# Architectural Decisions

## ADR-001: Python 3.11 Dedicated Virtual Environment
- **Context**: macOS host has Homebrew Python 3.15.3 as default `python3` and Python 3.11.0 (universal2, running native ARM64) installed under `/Library/Frameworks/Python.framework/Versions/3.11/`.
- **Decision**: Use Python 3.11 in `.venv` for full compatibility with PySide6, SQLAlchemy, Pydantic, and future MLX-LM packages.
- **Consequences**: All scripts and docs explicitly reference Python 3.11 / `.venv`.

## ADR-002: Hybrid Vector-Stroke + Cached Raster Rendering
- **Context**: Traditional 2D animation requires responsive drawing and onion skinning while preserving editable strokes.
- **Decision**: Store drawings as structured JSON containing layers and strokes with raw `(x, y, pressure)` points. Smooth strokes with Catmull-Rom splines on render and composite via Pillow/QPainter with version-keyed raster caching.
- **Consequences**: Full editability, small disk footprint, fast undo/redo, and clean export to PNG/GIF/MP4.

## ADR-003: Decoupled Drawings and Timeline Exposures
- **Context**: In traditional animation, a single drawing is often held for 2 or 3 frames (animating on 2s/3s).
- **Decision**: Separate `DrawingData` (stored by `drawing_id`) from `ExposureEntry` (timeline slots pointing to `drawing_id` with duration/frame index).
- **Consequences**: Supports holds, substitutions, and exposure extensions without duplicating drawing data.

## ADR-004: SQLite + Atomic File-Based Drawing Storage
- **Context**: Storing megabytes of stroke JSON inside SQLite blobs slows down queries and complicates version inspection.
- **Decision**: Store project metadata, scenes, timeline exposures, and history records in SQLite (`project.db`) via SQLAlchemy, and store individual drawing files as atomic JSON files under `scenes/<scene_id>/drawings/<drawing_id>.json`.
- **Consequences**: Fast queries, human-inspectable assets, crash-safe atomic writes.

## ADR-005: AppleDouble (`._*`) Cleanup on External exFAT Volumes
- **Context**: Running `.venv` on an external macOS exFAT volume (`/Volumes/Dater 5TB`) causes macOS to create `._*.pth` and `._*.dist-info` AppleDouble sidecar files, which crash Python's `site.py` and `importlib.metadata` with `UnicodeDecodeError`.
- **Decision**: Document and automate `find .venv -name '._*' -delete` in `scripts/setup_macos.sh` after creating or updating `.venv`.
- **Consequences**: Clean, reliable Python 3.11 `.venv` execution directly on the external workspace volume.
