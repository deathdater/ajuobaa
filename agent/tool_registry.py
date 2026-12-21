"""Explicit Pydantic-validated Agent Tool Registry with operation logging and safety bounds."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Callable, Generic, TypeVar

from pydantic import BaseModel

from core.exceptions import ValidationError, WorkflowError
from core.logging import get_logger
from core.schemas import new_id

logger = get_logger("agent.tool_registry")

InT = TypeVar("InT", bound=BaseModel)
OutT = TypeVar("OutT", bound=BaseModel)


@dataclass
class RegisteredTool(Generic[InT, OutT]):
    name: str
    description: str
    input_schema: type[InT]
    output_schema: type[OutT]
    handler: Callable[[InT], OutT]


class ToolExecutionResult(BaseModel):
    operation_id: str
    tool_name: str
    status: str
    duration_ms: float
    output: dict[str, Any]


class ToolRegistry:
    """Restricts agent actions to explicitly registered, schema-validated tools."""

    def __init__(self) -> None:
        self._tools: dict[str, RegisteredTool[Any, Any]] = {}

    def register(
        self,
        name: str,
        description: str,
        input_schema: type[InT],
        output_schema: type[OutT],
        handler: Callable[[InT], OutT],
    ) -> None:
        self._tools[name] = RegisteredTool(
            name=name,
            description=description,
            input_schema=input_schema,
            output_schema=output_schema,
            handler=handler,
        )

    def list_tools(self) -> list[str]:
        return sorted(self._tools.keys())

    def invoke(self, name: str, payload: dict[str, Any] | BaseModel) -> ToolExecutionResult:
        tool = self._tools.get(name)
        if tool is None:
            raise WorkflowError(f"Tool '{name}' is not registered in ToolRegistry.")

        op_id = new_id("op")
        t0 = time.perf_counter()

        try:
            validated_in = (
                payload
                if isinstance(payload, tool.input_schema)
                else tool.input_schema.model_validate(payload)
            )
        except Exception as exc:
            raise ValidationError(f"Invalid input for tool '{name}': {exc}") from exc

        try:
            raw_out = tool.handler(validated_in)
            validated_out = (
                raw_out
                if isinstance(raw_out, tool.output_schema)
                else tool.output_schema.model_validate(raw_out)
            )
        except Exception as exc:
            dt_ms = (time.perf_counter() - t0) * 1000.0
            logger.error(
                "Tool '%s' failed (%s): %s",
                name,
                op_id,
                exc,
                extra={"operation_id": op_id, "duration_ms": round(dt_ms, 1), "status": "error"},
            )
            raise

        dt_ms = (time.perf_counter() - t0) * 1000.0
        logger.info(
            "Tool '%s' completed (%s) in %.1f ms",
            name,
            op_id,
            dt_ms,
            extra={"operation_id": op_id, "duration_ms": round(dt_ms, 1), "status": "ok"},
        )
        return ToolExecutionResult(
            operation_id=op_id,
            tool_name=name,
            status="ok",
            duration_ms=round(dt_ms, 2),
            output=validated_out.model_dump(),
        )
