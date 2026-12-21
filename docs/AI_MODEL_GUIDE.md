# Local AI Model Guide

## Purpose
Install, verify, load, and unload optional local Apple Silicon MLX models safely on a 16 GB Mac.

## Core Principles
1. **Optional by Design**: Manual drawing, layers, onion skinning, Quick Local Story Parse, Character Studio reference sheets, PoseEngine keyframes, MotionEngine in-betweens, and MP4 export all work **without** any neural model installed.
2. **Never Silently Downloaded**: Model weights are downloaded only when you explicitly confirm installation in **Model Manager** or run `scripts/install_models.py`.
3. **External Storage**: Weights live outside the application bundle in `~/.offline_animation_studio/models/<model_id>/`.

## Model Catalogue (`models/manifest.json`)

| Model ID | Name | Type | Quantization | Disk | Est. RAM | Status |
|---|---|---|---|---:|---:|---|
| `qwen3-0.6b-mlx-4bit` | Qwen3 0.6B (MLX 4-bit) | LLM | 4-bit | ~420 MB | ~650 MB | Recommended (`Apache-2.0`) |
| `smolvlm-500m-mlx` | SmolVLM 500M Instruct | VLM | bf16 | ~1000 MB | ~1200 MB | Optional Experimental (`Apache-2.0`) |

## Installing & Testing Models

### Option A — In-App Model Manager
1. Choose **AI -> Model Manager...** from the top menu bar.
2. Select **Qwen3 0.6B (MLX 4-bit)** and click **Download & Install**.
3. Once installed, click **Health Test** to run an offline Metal GPU generation check.

### Option B — Command Line
```bash
.venv/bin/python scripts/install_models.py --list
.venv/bin/python scripts/install_models.py --model qwen3-0.6b-mlx-4bit --test
```

## 7-State Model Lifecycle & Memory Safety
`ResourceManager` manages every model across seven explicit states:
`NOT_INSTALLED` -> `INSTALLED` -> `LOADING` -> `READY` <-> `IN_USE` -> `UNLOADING` (`ERROR` on load failure).
- **Single-Model Residency**: Loading a model automatically unloads any previously loaded model first.
- **`IN_USE` Protection**: A model cannot be unloaded while an inference task is actively generating.
- **Idle Auto-Unload**: Inactive models automatically unload and clear the Metal cache after `300 seconds` (configurable in `Cmd+,` -> **AI & Performance**).
