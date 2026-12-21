"""Optional visual inspection engine (local Pillow/NumPy baseline + optional MLX-VLM adapter)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

import numpy as np
from PIL import Image
from pydantic import BaseModel, Field

from animation.frame_compositor import composite_drawing
from core.exceptions import InferenceError, ModelNotInstalledError
from core.schemas import DrawingData


class VisionInspectionResult(BaseModel):
    drawing_id: str
    backend: str
    passed: bool
    score: float = Field(ge=0.0, le=1.0)
    ink_coverage: float = Field(ge=0.0, le=1.0)
    findings: list[str] = Field(default_factory=list)


class VisionModelAdapter(ABC):
    """Abstract interface for optional local vision-language inspection models."""

    @property
    @abstractmethod
    def model_id(self) -> str: ...

    @abstractmethod
    def is_available(self) -> bool: ...

    @abstractmethod
    def inspect_image(self, image: Image.Image, prompt: str) -> str: ...


class MLXVLMVisionAdapter(VisionModelAdapter):
    """Optional Phase 7 MLX-VLM adapter (e.g., SmolVLM-500M). Never required for core workflows."""

    def __init__(self, model_id: str = "smolvlm-500m-mlx", model_dir: Path | None = None) -> None:
        self._model_id = model_id
        self._model_dir = model_dir

    @property
    def model_id(self) -> str:
        return self._model_id

    def is_available(self) -> bool:
        if self._model_dir is None or not self._model_dir.exists():
            return False
        try:
            import mlx_vlm  # noqa: F401

            return True
        except Exception:
            return False

    def inspect_image(self, image: Image.Image, prompt: str) -> str:
        if not self.is_available():
            raise ModelNotInstalledError(
                f"Optional vision model '{self._model_id}' or mlx-vlm is not installed locally."
            )
        try:
            import mlx_vlm  # type: ignore[import-not-found]

            model, processor = mlx_vlm.load(str(self._model_dir))
            result = mlx_vlm.generate(model, processor, prompt, image=image, max_tokens=128)
            return str(result)
        except Exception as exc:
            raise InferenceError(f"MLX-VLM inspection failed: {exc}") from exc


class HeuristicVisionInspector:
    """Fast, 100% offline visual frame inspector using NumPy and Pillow (zero AI weights needed)."""

    @staticmethod
    def inspect_drawing(
        drawing: DrawingData,
        reference_drawing: DrawingData | None = None,
    ) -> VisionInspectionResult:
        img = composite_drawing(drawing, scale=0.5, include_background=False)
        arr = np.asarray(img, dtype=np.uint8)
        alpha = arr[:, :, 3]
        ink_mask = alpha > 20
        ink_coverage = float(ink_mask.mean())
        findings: list[str] = []

        if ink_coverage < 0.0005:
            findings.append("Frame appears visually blank (very low ink coverage).")
        elif ink_coverage > 0.85:
            findings.append("Frame is excessively covered (>85% opaque ink).")

        if reference_drawing is not None and ink_mask.any():
            ref_img = composite_drawing(reference_drawing, scale=0.5, include_background=False)
            ref_alpha = np.asarray(ref_img, dtype=np.uint8)[:, :, 3]
            ref_mask = ref_alpha > 20
            if ref_mask.any():
                # Compare center of visual mass between adjacent frames
                ys, xs = np.nonzero(ink_mask)
                rys, rxs = np.nonzero(ref_mask)
                cx, cy = float(xs.mean()), float(ys.mean())
                rcx, rcy = float(rxs.mean()), float(rys.mean())
                shift = float(((cx - rcx) ** 2 + (cy - rcy) ** 2) ** 0.5)
                max_shift = max(img.width, img.height) * 0.35
                if shift > max_shift:
                    findings.append(
                        f"Large visual center-of-mass shift ({shift:.1f} px at 0.5x preview scale)."
                    )

        score = max(0.0, round(1.0 - 0.35 * len(findings), 2))
        return VisionInspectionResult(
            drawing_id=drawing.id,
            backend="offline_numpy_vision",
            passed=len(findings) == 0,
            score=score,
            ink_coverage=round(ink_coverage, 5),
            findings=findings,
        )
