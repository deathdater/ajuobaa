# Memory Profile — Apple Silicon M1 (16 GB Unified Memory)

## 1. Measured Post-Enhancement Subsystem Consumption (`v0.2.0`)

| Subsystem | Target Budget | Measured (`v0.2.0`) | Control Mechanism |
|---|---:|---:|---|
| Desktop Application & All 8 Workspaces | `500–1000 MB` | `160.8–169.2 MB` | Lazy workspace refresh + virtualized `QPainter` timeline |
| Active 200-Frame Scene + `QImage` Cache | `1000–2000 MB` | `225.8 MB` | `SharedImageBufferManager` (`256 MB` byte cap, LRU eviction, proxy scaling) |
| Primary Local LLM (`Qwen3-0.6B-MLX-4bit`) | `1000–1500 MB` | `0.0 MB` idle (`~650 MB` active) | 7-state `ModelLifecycleState`, `IN_USE` lock, `300 s` idle auto-unload |
| Optional Vision Model | `1000–1500 MB` | `0.0 MB` (optional) | Zero-weight `HeuristicVisionInspector` default |
| Export Pipeline (PNG / MP4) | `1000–1500 MB` | O(1) single-frame stream | `_iter_rendered_frames` generator streaming directly to disk |

## 2. Multi-Cycle Memory Stability Verification
Verified automatically in `tests/integration/test_memory_and_documentation.py::test_memory_stability_across_repeated_edit_play_save_reopen_cycles`:
- Executed **5 consecutive full lifecycles** (`Create 1280×720 Project -> Add 4 Frames -> Draw 20-Point Brush Strokes -> Composite & Cache QImages -> Scrub All Frames -> Start/Stop Playback -> Save to SQLite/JSON -> Reopen from Disk`) under a `32 MB` cache cap.
- Result: **PASS** — `QImage` cache stayed strictly `<= 32.0 MB` on every cycle, `trim_under_pressure(0.25)` reduced a `44 MB` workload down to `< 4.5 MB`, and process RSS remained bounded (`< 64 MB` drift across repeated project lifecycles).
