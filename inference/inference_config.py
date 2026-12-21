"""Local inference configuration parameters."""

from __future__ import annotations

from pydantic import BaseModel, Field


class InferenceConfig(BaseModel):
    """Bounded local inference settings optimized for Apple Silicon M1 16 GB."""

    temperature: float = Field(default=0.2, ge=0.0, le=1.5)
    top_p: float = Field(default=0.9, ge=0.0, le=1.0)
    max_tokens: int = Field(default=1536, ge=64, le=4096)
    context_length: int = Field(default=4096, ge=512, le=8192)
    max_json_retries: int = Field(default=2, ge=0, le=5)
    local_only: bool = True
