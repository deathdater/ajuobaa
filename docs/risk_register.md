# Risk Register

| ID | Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|---|
| R1 | Python 3.15 default system interpreter lacks prebuilt ARM64 wheels for PySide6/MLX | High | High | Pin and use Python 3.11 (`/Library/Frameworks/Python.framework/Versions/3.11/bin/python3.11`) in a dedicated `.venv`. |
| R2 | PySide6 rendering lag with many strokes and onion skin layers | High | Medium | Cache rasterized QImages per drawing version; render active stroke incrementally; separate onion skin cache. |
| R3 | Project corruption if app crashes during save | High | Medium | Use SQLite transactions and atomic file writes (write temp + `os.replace`) for all drawing JSON and `project.json` files. |
| R4 | FFmpeg missing or incompatible codec flags on macOS | Medium | Low | Detect `ffmpeg` binary via `shutil.which` + `/opt/homebrew/bin/ffmpeg`; use widely compatible `libx264` + `yuv420p` with even dimensions; validate output file non-empty. |
| R5 | 16 GB unified memory pressure when AI models are added in Phase 2+ | High | Medium | Enforce single-model-at-a-time loading via `ResourceManager`, explicit unload, and `psutil` memory monitoring. |
| R6 | Headless `pytest-qt` crashes on macOS without display server | Medium | Medium | Configure `QT_QPA_PLATFORM=offscreen` in automated test runs where appropriate and test real widgets cleanly. |
