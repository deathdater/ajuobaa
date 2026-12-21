"""Local model catalogue, installation, verification, and lifecycle manager."""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from pathlib import Path

from core.exceptions import InferenceError, ModelNotInstalledError
from core.logging import get_logger
from core.paths import ajuobaa_data_dir, legacy_data_dir
from core.schemas import ModelCatalogEntry
from inference.inference_config import InferenceConfig
from inference.mlx_backend import MLXLanguageModelAdapter, is_mlx_available
from inference.model_adapters import LanguageModelAdapter
from inference.resource_manager import ResourceManager

logger = get_logger("inference.model_manager")


def default_models_dir() -> Path:
    return ajuobaa_data_dir() / "models"


def legacy_models_dir() -> Path:
    return legacy_data_dir() / "models"


def default_manifest_path() -> Path:
    return Path(__file__).resolve().parent.parent / "models" / "manifest.json"


@dataclass(frozen=True)
class ModelStatusInfo:
    entry: ModelCatalogEntry
    installed: bool
    loaded: bool
    local_path: Path
    disk_size_mb: float
    mlx_compatible: bool


class ModelManager:
    """Manages local model discovery, explicit installation, load/unload, and health checks."""

    def __init__(
        self,
        models_dir: Path | None = None,
        manifest_path: Path | None = None,
        resource_manager: ResourceManager | None = None,
    ) -> None:
        self._using_default_store = models_dir is None
        self.models_dir = (models_dir or default_models_dir()).resolve()
        self.manifest_path = (manifest_path or default_manifest_path()).resolve()
        self.resource_manager = resource_manager or ResourceManager()
        self._catalog: dict[str, ModelCatalogEntry] = {}
        self.reload_catalog()

    def reload_catalog(self) -> None:
        self._catalog.clear()
        if not self.manifest_path.exists():
            logger.warning("Model manifest not found at %s", self.manifest_path)
            return
        raw = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        for item in raw.get("models", []):
            entry = ModelCatalogEntry.model_validate(item)
            self._catalog[entry.id] = entry

    def list_catalog(self) -> list[ModelCatalogEntry]:
        return list(self._catalog.values())

    def get_entry(self, model_id: str) -> ModelCatalogEntry:
        entry = self._catalog.get(model_id)
        if entry is None:
            raise InferenceError(f"Unknown model ID: '{model_id}'")
        return entry

    @staticmethod
    def _dir_has_weights(path: Path) -> bool:
        if not path.exists() or not path.is_dir():
            return False
        has_config = (path / "config.json").exists()
        has_weights = any(path.glob("*.safetensors")) or any(path.glob("*.npz"))
        return has_config and has_weights

    def model_path(self, model_id: str) -> Path:
        primary = self.models_dir / model_id
        if self._dir_has_weights(primary):
            return primary
        if self._using_default_store:
            legacy = legacy_models_dir().resolve() / model_id
            if self._dir_has_weights(legacy):
                return legacy
        return primary

    def is_installed(self, model_id: str) -> bool:
        return self._dir_has_weights(self.model_path(model_id))

    def _dir_size_mb(self, path: Path) -> float:
        if not path.exists():
            return 0.0
        total = sum(p.stat().st_size for p in path.rglob("*") if p.is_file())
        return round(total / (1024 * 1024), 1)

    def get_status(self, model_id: str) -> ModelStatusInfo:
        entry = self.get_entry(model_id)
        path = self.model_path(model_id)
        installed = self.is_installed(model_id)
        loaded = self.resource_manager.active_model_id == model_id
        return ModelStatusInfo(
            entry=entry,
            installed=installed,
            loaded=loaded,
            local_path=path,
            disk_size_mb=self._dir_size_mb(path) if installed else 0.0,
            mlx_compatible=is_mlx_available(),
        )

    def list_statuses(self) -> list[ModelStatusInfo]:
        return [self.get_status(mid) for mid in self._catalog]

    def load_llm(self, model_id: str = "qwen3-0.6b-mlx-4bit") -> LanguageModelAdapter:
        """Load an installed local LLM via MLX and ResourceManager."""
        entry = self.get_entry(model_id)
        if entry.model_type != "llm":
            raise InferenceError(f"Model '{model_id}' is type '{entry.model_type}', not 'llm'.")
        if not self.is_installed(model_id):
            raise ModelNotInstalledError(
                f"Model '{entry.name}' ({model_id}) is not installed locally. "
                "Open Model Manager or run scripts/install_models.py to install it."
            )
        adapter = MLXLanguageModelAdapter(model_id=model_id)
        return self.resource_manager.load_adapter(
            adapter=adapter,
            model_dir=self.model_path(model_id),
            estimated_ram_mb=entry.estimated_ram_mb,
        )

    def unload_current(self) -> None:
        self.resource_manager.unload_active()

    def health_test(self, model_id: str = "qwen3-0.6b-mlx-4bit") -> tuple[bool, str]:
        """Run a tiny local JSON generation sanity check on an installed model."""
        try:
            self.load_llm(model_id)
            with self.resource_manager.acquire_in_use() as adapter:
                res = adapter.generate(
                    system_prompt='Return ONLY valid JSON: {"status": "ok"}.',
                    user_prompt="Health check.",
                    config=InferenceConfig(temperature=0.0, max_tokens=32),
                )
            return True, f"OK ({res.duration_ms:.0f} ms): {res.text.strip()[:80]}"
        except Exception as exc:
            return False, str(exc)

    def install_model(self, model_id: str) -> Path:
        """Explicitly download and install a model from Hugging Face into external models_dir.

        Never called automatically during normal studio workflows.
        """
        entry = self.get_entry(model_id)
        try:
            from huggingface_hub import snapshot_download
        except ImportError as exc:
            raise InferenceError(
                "huggingface_hub is required to download models. Install with `pip install -e '.[ai]'`."
            ) from exc

        target_dir = self.model_path(model_id)
        target_dir.mkdir(parents=True, exist_ok=True)
        logger.info("Installing model '%s' from %s to %s", model_id, entry.repo_id, target_dir)
        snapshot_download(
            repo_id=entry.repo_id,
            local_dir=str(target_dir),
            local_dir_use_symlinks=False,
        )
        if not self.is_installed(model_id):
            raise InferenceError(
                f"Download finished for '{model_id}', but config.json or weights are missing."
            )
        return target_dir

    def remove_model(self, model_id: str) -> None:
        """Unload if active and delete local model files."""
        if self.resource_manager.active_model_id == model_id:
            self.unload_current()
        path = self.model_path(model_id)
        if path.exists():
            shutil.rmtree(path)
            logger.info("Removed local model '%s' at %s", model_id, path)
