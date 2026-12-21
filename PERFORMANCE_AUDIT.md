# Performance Audit — Offline Animation Studio

## 1. Hardware & Measurement Context
- **Machine**: Apple Silicon M1 (`arm64`), 16 GB unified memory, macOS 27.2.1
- **Python**: 3.11.0 ARM64, PySide6 6.8.3, Pillow 11.3.0, NumPy 2.2.6, MLX 0.33.0

## 2. Measured Pre-Enhancement Baseline
Measured headlessly via instrumented script on 1280×720 project:
- **Pre-Qt Python RSS**: `86.3 MB`
- **Cold Window Startup**: `1645.7 ms` (warm startup: `603.3 ms`)
- **Startup RSS**: `155.4 MB`
- **Average Stroke Commit + Repaint (25 points, Brush)**: `2.64 ms`
- **Average Frame Switch across 24 Frames**: `9.80 ms`
- **RSS with 24 Duplicated 1280×720 Frames**: `231.7 MB`

## 3. Identified Bottlenecks

| ID | Location | Bottleneck | Measured / Projected Impact | Planned Optimization |
|---|---|---|---|---|
| P1 | `ui/drawing_canvas.py:163-182` | `pil_to_qimage()` allocates & copies 3.68 MB RGBA buffer for active drawing + each onion ghost on *every* `paintEvent` (including `mouseMoveEvent` cursor preview) | ~11–18 MB transient allocation per mouse move at 60 Hz | Cache `QImage` directly by `(drawing_id, version, scale, bg, tint)` and use dirty-rect `update()` for cursor movement |
| P2 | `ui/timeline.py:173-194` | `TimelineWidget.refresh_exposures` deletes and recreates `N` `FrameCellButton` widgets on every stroke commit and frame selection | Scales O(N) widgets; noticeable lag beyond ~120 frames | Replace with `VirtualizedTimelineStrip` painting only visible cells via `QPainter` (O(visible) cost) |
| P3 | `rendering/export_manager.py:55-82` | `_render_frames` holds all RGB `PIL.Image` frames in memory simultaneously before saving | 300 frames @ 720p = ~830 MB transient RAM spike | Stream frames sequentially to disk in `export_png_sequence` / `export_mp4` |
| P4 | `ui/theme.py` | Qt logs `Populating font family aliases took 56 ms` due to generic fallback lookup | +56 ms startup latency | Specify concrete macOS system font stack (`".AppleSystemUIFont", "Helvetica Neue"`) |
| P5 | `animation/frame_compositor.py` | Always composites at `scale=1.0` even during rapid playback or memory pressure | Full 720p/1080p rasterization cost during low-memory preview | Support configurable preview resolution scale (`1.0` Full, `0.75` Medium, `0.5` Low proxy) |
