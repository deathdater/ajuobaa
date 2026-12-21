# Local AI Models — Ajuobaa

Model weights are stored **outside** the application bundle in:

```text
~/.ajuobaa/models/<model_id>/
```

*(Backward compatibility: models previously installed under `~/.offline_animation_studio/models/<model_id>/` are detected automatically without re-downloading.)*

Models are **never** downloaded silently. Use either:
- The **Model Manager** inside Ajuobaa (`AI -> Model Manager...`), or
- The explicit CLI installer:

```bash
.venv/bin/python scripts/install_models.py --model qwen3-0.6b-mlx-4bit
```

Once installed, all inference runs 100% offline using Apple Silicon MLX.
