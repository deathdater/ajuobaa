# Architecture Audit — Offline Animation Studio

## 1. Layer Separation Assessment
The 7-layer separation (`core/`, `storage/`, `animation/`, `rendering/`, `inference/`, `intelligence/`, `agent/`, `ui/`, `app/`) is clean and free of circular imports:
- `core/`, `storage/`, `animation/`, `rendering/`, `inference/`, `intelligence/`, and `agent/` contain **zero** `PySide6` imports.
- All 23 existing unit, integration, UI, recovery, and socket-blocked offline tests pass.

## 2. Identified Architectural & Technical Debt Issues

1. **Decentralized Model State (`inference/resource_manager.py` & `model_manager.py`)**
   - *Problem*: Model state is currently tracked implicitly via `adapter.is_loaded` boolean. There is no explicit lifecycle state machine (`NOT_INSTALLED`, `INSTALLED`, `LOADING`, `READY`, `IN_USE`, `UNLOADING`, `ERROR`), no active-inference guard preventing unload mid-generation, and no idle timeout auto-unloading.
   - *Correction*: Upgrade `ResourceManager` into a thread-safe **ModelLifecycleManager** with explicit states, `in_use()` context manager guard, idle-unload tracking, and measured pre/post RSS memory deltas.

2. **Duplicate PIL-to-QImage Conversions (`ui/drawing_canvas.py`)**
   - *Problem*: `DrawingCanvas` holds a private `FrameCompositorCache` of `PIL.Image` objects and calls `pil_to_qimage()` on every `paintEvent` (including cursor hover moves!), allocating multiple 3.68 MB `QImage` buffers per repaint.
   - *Correction*: Create a centralized `ImageBufferManager` (`animation/image_buffer_manager.py` / `ui/qimage_cache.py`) caching immutable `QImage` and thumbnail buffers directly by `(drawing_id, version, preview_scale, bg, tint)` with bounded byte budgets and memory-pressure eviction.

3. **Full-Sequence Buffering in Export (`rendering/export_manager.py`)**
   - *Problem*: `ExportManager._render_frames()` materializes a `list[Image.Image]` of every frame in the animation before writing PNG files.
   - *Correction*: Stream rendered frames sequentially via an iterator so PNG and MP4 exports maintain O(1) frame-buffer memory regardless of sequence length.

4. **Missing Structured Error Taxonomy & Rotating Logs (`core/exceptions.py`, `core/logging.py`)**
   - *Problem*: `StudioError` subclasses carry plain strings without stable `error_code`, `component`, `recovery_action`, or `operation_id`. `FileHandler` writes to `studio.jsonl` without size rotation. Two `except Exception: pass` blocks exist (`ui/main_window.py:820`, `inference/mlx_backend.py:92`).
   - *Correction*: Introduce `core/errors.py` with typed `ErrorDescriptor` taxonomy, upgrade `core/logging.py` to `RotatingFileHandler` with configurable size/retention and correlation IDs, eliminate silent `except Exception: pass`, and add deterministic `core/error_analyzer.py`.

5. **Full-Project Save Only & Missing Pre-Open Integrity Validation (`storage/project_manager.py`)**
   - *Problem*: Saving always rewrites `project.json` and merges all records; there is no configurable background incremental autosave timer or pre-open `ProjectIntegrityValidator` reporting missing drawings, orphaned exposures, or SQLite `PRAGMA integrity_check` results before mutating state.
   - *Correction*: Add `storage/integrity.py` (`ProjectIntegrityValidator`) and incremental autosave support in `ProjectManager` + `MainWindow`.
