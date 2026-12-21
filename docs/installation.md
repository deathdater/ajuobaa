# Installation Guide (macOS Apple Silicon)

## Prerequisites
- macOS on Apple Silicon (M1 or newer, ARM64), 16 GB unified memory recommended
- Python 3.11 (universal2 or arm64)
- FFmpeg (`brew install ffmpeg`)

## Automated Setup

```bash
chmod +x scripts/setup_macos.sh
./scripts/setup_macos.sh
```

## Optional Local AI Model Installation

Model weights are stored outside the application bundle in `~/.offline_animation_studio/models/` and are never downloaded automatically.

```bash
.venv/bin/pip install mlx mlx-lm
.venv/bin/python scripts/install_models.py --model qwen3-0.6b-mlx-4bit --test
```

## Launching Offline Animation Studio

```bash
.venv/bin/python -m app.main
```
