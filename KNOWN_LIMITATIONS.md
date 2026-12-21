# Known Limitations

- **Optional Vision-Language Model Weights**: `MLXVLMVisionAdapter` provides a clean adapter interface for `SmolVLM-500M` via `mlx-vlm`, which is optional and not installed by default. All visual inspection workflows remain functional offline via `HeuristicVisionInspector`.
- **Audio Track Synchronization**: Audio timeline UI and FFmpeg audio muxing hooks are reserved for a future minor release; current MP4/GIF/PNG exports produce silent video.
- **Advanced Drawing Tools**: Pencil, Brush (pressure-modulated), and Eraser strokes with Catmull-Rom smoothing are implemented. Lasso selection, flood fill, and free-transform handles are planned for future iterations.
- **macOS Code Signing / Notarization**: `scripts/package_macos.sh` builds a local unsigned `.app` bundle via PyInstaller; distribution outside the local machine requires an Apple Developer signing identity.
