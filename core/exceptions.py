"""Domain-specific exception hierarchy carrying stable ErrorCode metadata."""

from __future__ import annotations

from core.errors import ErrorCode


class StudioError(Exception):
    """Base exception for all Ajuobaa studio errors."""

    default_code: ErrorCode = ErrorCode.VALIDATION_FAILED
    default_component: str = "core"

    def __init__(
        self,
        message: str,
        *,
        error_code: ErrorCode | None = None,
        component: str | None = None,
        operation_id: str | None = None,
        recovery_action: str | None = None,
    ) -> None:
        super().__init__(message)
        self.error_code: ErrorCode = error_code or self.default_code
        self.component: str = component or self.default_component
        self.operation_id: str | None = operation_id
        self.recovery_action: str | None = recovery_action


class ValidationError(StudioError):
    """Raised when input or schema validation fails."""

    default_code = ErrorCode.VALIDATION_FAILED
    default_component = "core.validation"


class ProjectError(StudioError):
    """Raised on project lifecycle errors (create, open, save, corrupt structure)."""

    default_code = ErrorCode.PROJECT_LOAD_FAILED
    default_component = "storage.project_manager"


class StorageError(StudioError):
    """Raised on database or filesystem persistence failures."""

    default_code = ErrorCode.DATABASE_INTEGRITY_FAILED
    default_component = "storage.database"


class DrawingError(StudioError):
    """Raised on invalid drawing, layer, stroke, or exposure operations."""

    default_code = ErrorCode.TIMELINE_UPDATE_FAILED
    default_component = "animation"


class ExportError(StudioError):
    """Raised when PNG, GIF, or MP4 export fails."""

    default_code = ErrorCode.EXPORT_FAILED
    default_component = "rendering.export_manager"


class OperationCancelledError(StudioError):
    """Raised when a user cancels an in-progress operation."""

    default_code = ErrorCode.EXPORT_FAILED
    default_component = "core.cancellation"


class InferenceError(StudioError):
    """Raised when local model loading or inference fails."""

    default_code = ErrorCode.MODEL_INFERENCE_FAILED
    default_component = "inference"


class ModelNotInstalledError(InferenceError):
    """Raised when an operation requires a local model that is not installed."""

    default_code = ErrorCode.MODEL_NOT_INSTALLED
    default_component = "inference.model_manager"


class WorkflowError(StudioError):
    """Raised on invalid workflow state transitions or execution failures."""

    default_code = ErrorCode.WORKFLOW_GATE_BLOCKED
    default_component = "agent.state_machine"


class ApprovalError(WorkflowError):
    """Raised when an action attempts to bypass a mandatory user approval gate."""

    default_code = ErrorCode.WORKFLOW_GATE_BLOCKED
    default_component = "agent.state_machine"
