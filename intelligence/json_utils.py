"""Strict JSON extraction, Pydantic validation, and bounded repair retry loop for local LLMs."""

from __future__ import annotations

import json
import re
from typing import TypeVar

from pydantic import BaseModel, ValidationError as PydanticValidationError

from core.exceptions import ValidationError
from core.logging import get_logger
from inference.inference_config import InferenceConfig
from inference.model_adapters import LanguageModelAdapter

logger = get_logger("intelligence.json_utils")

T = TypeVar("T", bound=BaseModel)

_THINK_BLOCK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_CODE_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL | re.IGNORECASE)


def extract_json_object(raw_text: str) -> str:
    """Strip reasoning tags / markdown fences and extract the outermost JSON object."""
    cleaned = _THINK_BLOCK_RE.sub("", raw_text).strip()
    fence_match = _CODE_FENCE_RE.search(cleaned)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    start = cleaned.find("{")
    if start == -1:
        raise ValueError("No JSON object opening brace '{' found in model output.")

    depth = 0
    in_string = False
    escape = False
    for idx in range(start, len(cleaned)):
        ch = cleaned[idx]
        if escape:
            escape = False
            continue
        if ch == "\\" and in_string:
            escape = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if not in_string:
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return cleaned[start : idx + 1]

    raise ValueError("Unbalanced JSON braces in model output.")


def generate_validated_json(
    adapter: LanguageModelAdapter,
    system_prompt: str,
    user_prompt: str,
    schema_cls: type[T],
    config: InferenceConfig | None = None,
) -> T:
    """Run local LLM generation and enforce strict Pydantic validation with bounded repair retries."""
    cfg = config or InferenceConfig()
    attempts = 1 + cfg.max_json_retries
    current_user_prompt = user_prompt
    last_error = ""

    for attempt in range(1, attempts + 1):
        res = adapter.generate(
            system_prompt=system_prompt,
            user_prompt=current_user_prompt,
            config=cfg,
        )
        try:
            json_str = extract_json_object(res.text)
            parsed = json.loads(json_str)
            return schema_cls.model_validate(parsed)
        except (ValueError, json.JSONDecodeError, PydanticValidationError) as exc:
            last_error = str(exc)
            logger.warning(
                "JSON validation failed on attempt %d/%d (%s): %s",
                attempt,
                attempts,
                schema_cls.__name__,
                last_error[:300],
            )
            if attempt < attempts:
                current_user_prompt = (
                    "Your previous output was invalid JSON or did not match the required schema.\n"
                    f"Validation error:\n{last_error[:800]}\n\n"
                    "Return ONLY a single valid JSON object matching the schema. "
                    "Do not include explanations or markdown fences.\n\n"
                    f"Original request:\n{user_prompt}"
                )

    raise ValidationError(
        f"Model failed to produce valid {schema_cls.__name__} after {attempts} attempts: {last_error}"
    )
