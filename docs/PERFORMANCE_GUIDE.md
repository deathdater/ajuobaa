# Performance & Unified Memory Guide

## Target Hardware Profile
Engineered specifically for **Apple Silicon M1 with 16 GB unified memory** running macOS ARM64.

## Memory & Performance Architecture

1. **Shared Byte-Bounded `QImage` Cache (`ui/image_cache.py`)**
   - Composited `QImage` layers, onion-skin ghosts, and `160×90` thumbnails are cached by `(drawing_id, version, preview_scale, bg, tint)`.
   - Default byte ceiling: `256 MB` (adjustable `32–1024 MB` in `Cmd+,` -> **AI & Performance**).
   - Eliminates redundant per-paint PIL-to-Qt buffer copies and uses dirty-region invalidation for brush cursor movement.

2. **Virtualized Timeline Rendering (`ui/timeline.py`)**
   - `VirtualizedTimelineStrip` paints only visible exposure cells inside the scroll viewport (`O(visible)` cost), keeping frame switching and scrubbing fast even on multi-hundred-frame animations.

3. **Preview Resolution Proxies**
   - Switch **Canvas Preview Resolution** in `Cmd+,` -> **Animation** between:
     - `Full Quality (100%)`
     - `Medium Proxy (75%)` (~44% fewer pixels rasterized)
     - `Fast Low-Memory Proxy (50%)` (~75% fewer pixels rasterized)
   - Vector strokes remain 100% lossless; final PNG/GIF/MP4 exports always render at full target resolution.

4. **7-State Model Lifecycle & Automatic Idle Unload**
   - Only one neural model is loaded at a time.
   - Idle models automatically unload and release Apple Silicon Metal caches after `300 seconds` (configurable in `Cmd+,`).
   - Automatic memory-pressure monitoring trims non-essential `QImage` caches whenever macOS free memory drops below the warning threshold (`1200 MB` default), without ever discarding unsaved drawings.

5. **Streaming Frame Exports**
   - `ExportManager` renders and writes frames sequentially one-by-one (`O(1)` frame memory) rather than buffering entire movies in RAM.
