# System Improvement Report — Offline Animation Studio

> Generated deterministically from local structured diagnostics (`core/error_analyzer.py`). Offline Animation Studio never autonomously modifies its own source code or user assets.

## 1. Audited & Resolved Engineering Improvements (`v0.2.0`)

1. **Per-Paint `QImage` Allocation Hotspot (`ui/drawing_canvas.py`) — RESOLVED**
   - *Evidence*: Pre-enhancement audit measured 3.68 MB RGBA buffer copies per visible onion-skin ghost + active canvas on every cursor hover event.
   - *Correction*: Shared `ImageBufferManager` (`ui/image_cache.py`) caches immutable `QImage`s and thumbnails by `(drawing_id, version, preview_scale, bg, tint)` with byte limits and dirty-region cursor repainting.

2. **O(N) Timeline Widget Churn (`ui/timeline.py`) — RESOLVED**
   - *Evidence*: `TimelineWidget` previously destroyed and recreated `N` `QPushButton` instances per edit.
   - *Correction*: Replaced with `VirtualizedTimelineStrip` rendering only the visible viewport cells via `QPainter`.

3. **O(N) Export Memory Buffering (`rendering/export_manager.py`) — RESOLVED**
   - *Evidence*: `_render_frames` buffered all full-resolution RGB images in a Python list prior to saving PNGs/MP4.
   - *Correction*: Refactored `export_png_sequence` and `export_mp4` to stream frames incrementally to disk.

4. **Model Lifecycle & Memory Pressure Protection (`inference/resource_manager.py`) — RESOLVED**
   - *Evidence*: Lack of `IN_USE` lock and idle timeout risked model unload races or prolonged RAM residency on 16 GB M1 hardware.
   - *Correction*: Implemented 7-state `ModelLifecycleState` with `acquire_in_use()` context manager, idle auto-unload check, and measured RSS tracking.

## 2. Active Runtime Diagnostic Summary
- Run **System Health & Diagnostics -> Refresh Analysis** inside the application at any time to regenerate this report from `~/.offline_animation_studio/logs/diagnostics.jsonl`.
