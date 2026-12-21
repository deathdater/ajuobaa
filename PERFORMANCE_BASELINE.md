# Performance Baseline & Post-Enhancement Benchmarks — Apple Silicon M1 (16 GB)

## Test Environment
- **Hardware**: Apple Silicon M1 (`arm64`), 16 GB unified memory
- **OS**: macOS 27.2.1 (Darwin 27.2.0)
- **Storage Volume**: External USB exFAT volume (`/Volumes/Dater 5TB`)
- **Runtime**: Python 3.11.0 ARM64, PySide6 6.8.3, Pillow 11.3.0, NumPy 2.2.6, MLX 0.33.0, FFmpeg 8.1.1

## Measured Before vs. After Comparison

| Metric | Pre-Enhancement (`v0.1.0`) | Post-Enhancement (`v0.2.0`) | Outcome |
|---|---:|---:|---|
| `MainWindow` init + show (with 8 workspaces & scratch SQLite WAL project) | `990–1645 ms` | `1229.9 ms` | Responsive initialization across 8 full workspaces |
| Startup Resident Memory (RSS) | `155.4 MB` | `160.8–169.2 MB` | Well within `500–1000 MB` desktop UI budget |
| Average 25-point Brush Stroke Commit + Repaint (1280×720) | `2.64 ms` | `2.77 ms` | Sub-3ms interactive stroke latency |
| Average Frame Switch across 24 Distinct 720p Drawings | `9.80 ms` | `6.13 ms` | **37.4% faster** via shared `QImage` buffer cache |
| Average Frame Switch across 200-Frame Virtualized Timeline | O(N) widget churn | `2.34 ms` | **O(visible)** virtualized `QPainter` strip (`0` child buttons) |
| Active RSS with 200 Timeline Frames (24 Distinct 720p Drawings) | `231.7 MB` (at 24 frames) | `225.8 MB` (at 200 frames) | **Lower memory** even at 8.3× timeline length |
| Export Frame Buffer Memory | O(N) frames buffered | O(1) streaming | Sequential frame streaming to disk / FFmpeg |
