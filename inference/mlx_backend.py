"""Local-only Apple Silicon MLX-LM language model backend."""

from __future__ import annotations

import gc
import importlib.util
import platform
import time
from pathlib import Path
from typing import Any

from core.exceptions import InferenceError, ModelNotInstalledError
from core.logging import get_logger
from inference.inference_config import InferenceConfig
from inference.model_adapters import GenerationResult, LanguageModelAdapter

logger = get_logger("inference.mlx_backend")


def is_mlx_available() -> bool:
    """Check whether MLX and MLX-LM are installed on Apple Silicon without initializing Metal GPU."""
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        return False
    return (
        importlib.util.find_spec("mlx") is not None
        and importlib.util.find_spec("mlx_lm") is not None
    )


class MLXLanguageModelAdapter(LanguageModelAdapter):
    """Loads and runs quantized MLX language models strictly from local disk."""

    def __init__(self, model_id: str) -> None:
        self._model_id = model_id
        self._model: Any = None
        self._tokenizer: Any = None
        self._model_dir: Path | None = None

    @property
    def model_id(self) -> str:
        return self._model_id

    @property
    def is_loaded(self) -> bool:
        return self._model is not None and self._tokenizer is not None

    def load(self, model_dir: Path) -> None:
        model_dir = Path(model_dir).resolve()
        if not model_dir.exists() or not any(model_dir.iterdir()):
            raise ModelNotInstalledError(
                f"Model '{self._model_id}' is not installed locally at {model_dir}."
            )

        try:
            import mlx_lm
        except ImportError as exc:
            raise InferenceError(
                "mlx-lm is not installed. Install with `pip install -e '.[ai]'`."
            ) from exc

        t0 = time.perf_counter()
        try:
            # Passing a local directory path enforces strictly offline loading (no HF hub calls)
            self._model, self._tokenizer = mlx_lm.load(str(model_dir))
            self._model_dir = model_dir
        except Exception as exc:
            self._model = None
            self._tokenizer = None
            raise InferenceError(
                f"Failed to load MLX model '{self._model_id}' from {model_dir}: {exc}"
            ) from exc

        dt_ms = (time.perf_counter() - t0) * 1000.0
        logger.info(
            "Loaded MLX model '%s' in %.1f ms",
            self._model_id,
            dt_ms,
            extra={"duration_ms": round(dt_ms, 1), "status": "ok"},
        )

    def unload(self) -> None:
        if not self.is_loaded:
            return
        self._model = None
        self._tokenizer = None
        self._model_dir = None
        gc.collect()
        try:
            import mlx.core as mx

            if hasattr(mx, "clear_cache"):
                mx.clear_cache()
            elif hasattr(mx, "metal") and hasattr(mx.metal, "clear_cache"):
                mx.metal.clear_cache()
        except ImportError as exc:
            logger.debug("MLX cache clear skipped during unload: %s", exc)
        except RuntimeError as exc:
            logger.debug("MLX Metal device unavailable during cache clear: %s", exc)
        logger.info("Unloaded MLX model '%s' and cleared Metal cache", self._model_id)

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        config: InferenceConfig | None = None,
    ) -> GenerationResult:
        if not self.is_loaded:
            raise InferenceError(
                f"Model '{self._model_id}' must be loaded before calling generate()."
            )
        cfg = config or InferenceConfig()

        try:
            import mlx_lm
            from mlx_lm.sample_utils import make_sampler
        except ImportError as exc:
            raise InferenceError(f"mlx-lm import failed: {exc}") from exc

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        if hasattr(self._tokenizer, "apply_chat_template"):
            try:
                prompt = self._tokenizer.apply_chat_template(
                    messages,
                    tokenize=False,
                    add_generation_prompt=True,
                    enable_thinking=False,
                )
            except TypeError:
                prompt = self._tokenizer.apply_chat_template(
                    messages,
                    tokenize=False,
                    add_generation_prompt=True,
                )
        else:
            prompt = f"System: {system_prompt}\nUser: {user_prompt}\nAssistant:"

        sampler = make_sampler(temp=cfg.temperature, top_p=cfg.top_p)

        t0 = time.perf_counter()
        try:
            output_text = mlx_lm.generate(
                self._model,
                self._tokenizer,
                prompt=prompt,
                max_tokens=cfg.max_tokens,
                sampler=sampler,
                verbose=False,
            )
        except Exception as exc:
            raise InferenceError(f"MLX generation failed: {exc}") from exc

        dt_ms = (time.perf_counter() - t0) * 1000.0
        logger.info(
            "MLX generation complete (%s, %.1f ms, %d chars)",
            self._model_id,
            dt_ms,
            len(output_text),
            extra={"duration_ms": round(dt_ms, 1), "status": "ok"},
        )
        return GenerationResult(
            text=output_text,
            model_id=self._model_id,
            duration_ms=dt_ms,
        )
