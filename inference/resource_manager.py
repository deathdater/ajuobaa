"""Centralized 7-state Model Lifecycle & Memory Pressure Manager for 16 GB Apple Silicon."""

from __future__ import annotations

import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Iterator

import psutil

from core.errors import ErrorCode
from core.exceptions import InferenceError
from core.logging import get_logger
from inference.model_adapters import LanguageModelAdapter

logger = get_logger("inference.resource_manager")


class ModelLifecycleState(str, Enum):
    NOT_INSTALLED = "NOT_INSTALLED"
    INSTALLED = "INSTALLED"
    LOADING = "LOADING"
    READY = "READY"
    IN_USE = "IN_USE"
    UNLOADING = "UNLOADING"
    ERROR = "ERROR"


@dataclass(frozen=True)
class MemorySnapshot:
    process_rss_mb: float
    system_available_mb: float
    system_total_mb: float
    under_pressure: bool = False


class ResourceManager:
    """Ensures single-model residency, IN_USE lock safety, idle auto-unload, and measured RSS tracking."""

    def __init__(self, min_headroom_mb: float = 1500.0) -> None:
        self._min_headroom_mb = min_headroom_mb
        self._lock = threading.RLock()
        self._active_adapter: LanguageModelAdapter | None = None
        self._state: ModelLifecycleState = ModelLifecycleState.NOT_INSTALLED
        self._active_use_count: int = 0
        self._last_used_monotonic: float = 0.0
        self._measured_load_delta_mb: float = 0.0
        self._last_error: str = ""

    @staticmethod
    def memory_snapshot(pressure_threshold_mb: float = 1200.0) -> MemorySnapshot:
        vm = psutil.virtual_memory()
        rss = psutil.Process().memory_info().rss / (1024 * 1024)
        avail_mb = vm.available / (1024 * 1024)
        return MemorySnapshot(
            process_rss_mb=round(rss, 1),
            system_available_mb=round(avail_mb, 1),
            system_total_mb=round(vm.total / (1024 * 1024), 1),
            under_pressure=avail_mb < pressure_threshold_mb,
        )

    @property
    def lifecycle_state(self) -> ModelLifecycleState:
        with self._lock:
            return self._state

    @property
    def measured_load_delta_mb(self) -> float:
        with self._lock:
            return self._measured_load_delta_mb

    @property
    def active_adapter(self) -> LanguageModelAdapter | None:
        with self._lock:
            return self._active_adapter

    @property
    def active_model_id(self) -> str | None:
        with self._lock:
            if self._active_adapter is not None and self._active_adapter.is_loaded:
                return self._active_adapter.model_id
            return None

    @contextmanager
    def acquire_in_use(self) -> Iterator[LanguageModelAdapter]:
        """Mark the loaded model IN_USE for the duration of an inference call so it cannot be unloaded."""
        with self._lock:
            if self._active_adapter is None or not self._active_adapter.is_loaded:
                raise InferenceError(
                    "No loaded model available for inference.",
                    error_code=ErrorCode.MODEL_LOAD_FAILED,
                )
            self._active_use_count += 1
            self._state = ModelLifecycleState.IN_USE
            adapter = self._active_adapter

        try:
            yield adapter
        finally:
            with self._lock:
                self._active_use_count = max(0, self._active_use_count - 1)
                self._last_used_monotonic = time.monotonic()
                if self._active_use_count == 0 and self._active_adapter is not None:
                    self._state = (
                        ModelLifecycleState.READY
                        if self._active_adapter.is_loaded
                        else ModelLifecycleState.INSTALLED
                    )

    def load_adapter(
        self,
        adapter: LanguageModelAdapter,
        model_dir: Path,
        estimated_ram_mb: int = 1000,
    ) -> LanguageModelAdapter:
        """Load adapter on demand, unloading any previously idle model and measuring actual RSS delta."""
        with self._lock:
            if (
                self._active_adapter is not None
                and self._active_adapter.model_id == adapter.model_id
                and self._active_adapter.is_loaded
            ):
                self._last_used_monotonic = time.monotonic()
                return self._active_adapter

            self.unload_active()

            snap_before = self.memory_snapshot()
            if snap_before.system_available_mb < (estimated_ram_mb + self._min_headroom_mb * 0.25):
                logger.warning(
                    "Low available memory before loading %s: %.1f MB available (est %d MB)",
                    adapter.model_id,
                    snap_before.system_available_mb,
                    estimated_ram_mb,
                    extra={"error_code": ErrorCode.MEMORY_LIMIT_WARNING.value},
                )

            self._state = ModelLifecycleState.LOADING
            try:
                adapter.load(model_dir)
            except Exception as exc:
                self._state = ModelLifecycleState.ERROR
                self._last_error = str(exc)
                raise

            snap_after = self.memory_snapshot()
            self._active_adapter = adapter
            self._state = ModelLifecycleState.READY
            self._last_used_monotonic = time.monotonic()
            self._measured_load_delta_mb = round(
                max(0.0, snap_after.process_rss_mb - snap_before.process_rss_mb), 1
            )
            logger.info(
                "Model '%s' READY (RSS %.1f -> %.1f MB, delta +%.1f MB)",
                adapter.model_id,
                snap_before.process_rss_mb,
                snap_after.process_rss_mb,
                self._measured_load_delta_mb,
                extra={"model_id": adapter.model_id, "status": "ok"},
            )
            return adapter

    def unload_active(self) -> float:
        """Unload whichever model is currently loaded (refusing if IN_USE) and return measured RSS change."""
        with self._lock:
            if self._active_adapter is None:
                return 0.0
            if self._active_use_count > 0:
                raise InferenceError(
                    "Cannot unload model while an inference operation is actively running.",
                    error_code=ErrorCode.MODEL_INFERENCE_FAILED,
                )

            snap_before = self.memory_snapshot()
            model_id = self._active_adapter.model_id
            self._state = ModelLifecycleState.UNLOADING
            try:
                self._active_adapter.unload()
            except Exception as exc:
                self._state = ModelLifecycleState.ERROR
                raise InferenceError(
                    f"Error unloading model: {exc}",
                    error_code=ErrorCode.MODEL_LOAD_FAILED,
                ) from exc
            finally:
                self._active_adapter = None

            snap_after = self.memory_snapshot()
            freed_mb = round(snap_before.process_rss_mb - snap_after.process_rss_mb, 1)
            self._state = ModelLifecycleState.INSTALLED
            self._measured_load_delta_mb = 0.0
            logger.info(
                "Model '%s' unloaded (RSS %.1f -> %.1f MB, measured delta %.1f MB)",
                model_id,
                snap_before.process_rss_mb,
                snap_after.process_rss_mb,
                freed_mb,
                extra={"model_id": model_id, "status": "ok"},
            )
            return freed_mb

    def unload_if_idle(self, max_idle_seconds: float) -> bool:
        """Automatically unload an inactive model if idle longer than max_idle_seconds."""
        if max_idle_seconds <= 0:
            return False
        with self._lock:
            if (
                self._active_adapter is None
                or not self._active_adapter.is_loaded
                or self._active_use_count > 0
            ):
                return False
            idle_for = time.monotonic() - self._last_used_monotonic
            if idle_for < max_idle_seconds:
                return False
            self.unload_active()
            return True
