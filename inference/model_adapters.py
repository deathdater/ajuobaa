"""Model adapter interfaces decoupling intelligence engines from specific model backends."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from inference.inference_config import InferenceConfig


@dataclass(frozen=True)
class GenerationResult:
    """Structured output returned by any LanguageModelAdapter."""

    text: str
    model_id: str
    duration_ms: float
    prompt_tokens: int = 0
    completion_tokens: int = 0


class LanguageModelAdapter(ABC):
    """Abstract interface for local text/JSON generation models."""

    @property
    @abstractmethod
    def model_id(self) -> str: ...

    @property
    @abstractmethod
    def is_loaded(self) -> bool: ...

    @abstractmethod
    def load(self, model_dir: Path) -> None: ...

    @abstractmethod
    def unload(self) -> None: ...

    @abstractmethod
    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        config: InferenceConfig | None = None,
    ) -> GenerationResult: ...


class MockLanguageModelAdapter(LanguageModelAdapter):
    """Deterministic local adapter for offline testing without downloading weights."""

    def __init__(
        self,
        responder: Callable[[str, str], str],
        model_id: str = "mock-local-llm",
    ) -> None:
        self._responder = responder
        self._model_id = model_id
        self._loaded = False

    @property
    def model_id(self) -> str:
        return self._model_id

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    def load(self, model_dir: Path) -> None:
        self._loaded = True

    def unload(self) -> None:
        self._loaded = False

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        config: InferenceConfig | None = None,
    ) -> GenerationResult:
        text = self._responder(system_prompt, user_prompt)
        return GenerationResult(
            text=text,
            model_id=self._model_id,
            duration_ms=1.0,
        )
