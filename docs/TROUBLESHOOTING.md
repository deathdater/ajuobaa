# Troubleshooting Guide

## Startup & Environment Issues
- **Application does not launch**: Run `.venv/bin/python scripts/verify_environment.py` in Terminal to verify Python 3.11, PySide6, Pillow, NumPy, Pydantic, SQLAlchemy, and FFmpeg.
- **`UnicodeDecodeError` in `site.py` on external exFAT drives**: macOS writes `._*` AppleDouble files on exFAT volumes. Run `find .venv -name '._*' -delete` (automated in `scripts/setup_macos.sh`).

## Drawing & Layer Issues
- **Strokes do not appear on canvas**:
  1. Ensure a project is open and you are drawing inside the white canvas boundary.
  2. Check the **Layers** panel — ensure the selected layer's checkbox is checked (visible) and **Opacity** is above `0%`.
  3. Check the **Lock** button — if the layer shows `[Locked]`, click **Locked** to unlock it.

## Playback & Performance Issues
- **Play button stops immediately**: Ensure your scene has at least **2 frames** on the timeline (`+ Frame` or `Duplicate`).
- **Canvas feels sluggish on very dense scenes**: Open `Cmd+,` -> **Animation** and set **Canvas Preview Resolution** to `Medium Proxy (75%)` or `Fast Low-Memory Proxy (50%)`. Final exports still render at 100% full quality.

## Local AI Model Issues
- **`MODEL_NOT_INSTALLED`**: Open **AI -> Model Manager...** to download `Qwen3 0.6B (MLX 4-bit)`, or click **Quick Local Parse (No Model)** in Story Director.
- **`MODEL_INFERENCE_FAILED`**: Shorten long stories into concise, visual action sentences and retry.
- **Cannot unload model**: An inference worker is currently active (`IN_USE`). Wait for generation to finish, then unload.

## Export Issues
- **`EXPORT_FAILED` (FFmpeg not found)**: Install FFmpeg locally (`brew install ffmpeg`) or export a **PNG Frame Sequence** / **Animated GIF**.
- **Export failed mid-render**: Check free disk space. Your editable project drawings and layers are never altered by export failures.

## Crash & Project Recovery
- Open the **Health** workspace (`System Health & Diagnostics`) to run non-destructive SQLite `PRAGMA integrity_check` and asset verification, or use **File -> Restore Latest Checkpoint**.
