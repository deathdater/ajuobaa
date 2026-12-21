"""Stable error taxonomy, metadata descriptors, and exception classifier."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from uuid import uuid4


class ErrorCode(str, Enum):
    APP_STARTUP_FAILED = "APP_STARTUP_FAILED"
    PROJECT_LOAD_FAILED = "PROJECT_LOAD_FAILED"
    PROJECT_SAVE_FAILED = "PROJECT_SAVE_FAILED"
    DATABASE_INTEGRITY_FAILED = "DATABASE_INTEGRITY_FAILED"
    ASSET_NOT_FOUND = "ASSET_NOT_FOUND"
    FRAME_GENERATION_FAILED = "FRAME_GENERATION_FAILED"
    MODEL_NOT_INSTALLED = "MODEL_NOT_INSTALLED"
    MODEL_LOAD_FAILED = "MODEL_LOAD_FAILED"
    MODEL_INFERENCE_FAILED = "MODEL_INFERENCE_FAILED"
    MEMORY_LIMIT_WARNING = "MEMORY_LIMIT_WARNING"
    CANVAS_RENDER_FAILED = "CANVAS_RENDER_FAILED"
    TIMELINE_UPDATE_FAILED = "TIMELINE_UPDATE_FAILED"
    PLAYBACK_FAILED = "PLAYBACK_FAILED"
    EXPORT_FAILED = "EXPORT_FAILED"
    AUDIO_SYNC_FAILED = "AUDIO_SYNC_FAILED"
    CHECKPOINT_RESTORE_FAILED = "CHECKPOINT_RESTORE_FAILED"
    OFFLINE_VALIDATION_FAILED = "OFFLINE_VALIDATION_FAILED"
    VALIDATION_FAILED = "VALIDATION_FAILED"
    WORKFLOW_GATE_BLOCKED = "WORKFLOW_GATE_BLOCKED"


@dataclass(frozen=True)
class ErrorDescriptor:
    code: ErrorCode
    severity: str  # "WARNING", "ERROR", "CRITICAL"
    component: str
    title: str
    what_happened: str
    likely_cause: str
    recommended_action: str
    recovery_options: tuple[str, ...]
    doc_topic: str


ERROR_CATALOG: dict[ErrorCode, ErrorDescriptor] = {
    ErrorCode.APP_STARTUP_FAILED: ErrorDescriptor(
        code=ErrorCode.APP_STARTUP_FAILED,
        severity="CRITICAL",
        component="app",
        title="Application Startup Issue",
        what_happened="Ajuobaa encountered a configuration or startup failure.",
        likely_cause="Corrupted local preferences file or missing Qt runtime component.",
        recommended_action="Run scripts/verify_environment.py or reset ~/.ajuobaa/config.json.",
        recovery_options=("Reset Preferences", "Run Environment Check"),
        doc_topic="troubleshooting",
    ),
    ErrorCode.PROJECT_LOAD_FAILED: ErrorDescriptor(
        code=ErrorCode.PROJECT_LOAD_FAILED,
        severity="ERROR",
        component="storage.project_manager",
        title="Unable to Open Project",
        what_happened="The selected folder could not be loaded as a valid animation project.",
        likely_cause="project.json or project.db is missing, moved, or uses an incompatible format.",
        recommended_action="Verify the folder contains project.json and project.db, or restore a recovery checkpoint.",
        recovery_options=("Restore Checkpoint", "Choose Another Folder"),
        doc_topic="backup_and_recovery",
    ),
    ErrorCode.PROJECT_SAVE_FAILED: ErrorDescriptor(
        code=ErrorCode.PROJECT_SAVE_FAILED,
        severity="ERROR",
        component="storage.project_manager",
        title="Unable to Save Project",
        what_happened="Changes could not be written to the project directory. Your in-memory drawings are still intact.",
        likely_cause="Insufficient disk space, read-only volume permissions, or disconnected external drive.",
        recommended_action="Check available disk space or use File -> Save As... to save to another writable folder.",
        recovery_options=("Save As New Folder", "Retry Save"),
        doc_topic="troubleshooting",
    ),
    ErrorCode.DATABASE_INTEGRITY_FAILED: ErrorDescriptor(
        code=ErrorCode.DATABASE_INTEGRITY_FAILED,
        severity="ERROR",
        component="storage.database",
        title="Project Database Integrity Issue",
        what_happened="The project's SQLite metadata database reported an integrity or transaction failure.",
        likely_cause="An abrupt power loss or disconnected external volume interrupted a previous write.",
        recommended_action="Restore the latest recovery checkpoint before continuing edits.",
        recovery_options=("Restore Latest Checkpoint", "Export Diagnostics"),
        doc_topic="backup_and_recovery",
    ),
    ErrorCode.ASSET_NOT_FOUND: ErrorDescriptor(
        code=ErrorCode.ASSET_NOT_FOUND,
        severity="ERROR",
        component="storage.integrity",
        title="Referenced Drawing or Asset Missing",
        what_happened="One or more timeline frames reference a drawing JSON file that is missing on disk.",
        likely_cause="A file inside scenes/<scene>/drawings/ was manually moved or deleted outside the app.",
        recommended_action="Restore the file from Trash/Time Machine or restore a project checkpoint.",
        recovery_options=("Restore Latest Checkpoint", "Inspect Project Health"),
        doc_topic="backup_and_recovery",
    ),
    ErrorCode.FRAME_GENERATION_FAILED: ErrorDescriptor(
        code=ErrorCode.FRAME_GENERATION_FAILED,
        severity="ERROR",
        component="intelligence.drawing_engine",
        title="Frame Generation Failed",
        what_happened="Keyframes or in-between drawings could not be generated. Existing approved frames remain untouched.",
        likely_cause="Missing character profile constraints or invalid pose parameters.",
        recommended_action="Verify an approved character exists in Character Studio and retry generation.",
        recovery_options=("Open Character Studio", "Retry Generation"),
        doc_topic="story_and_ai",
    ),
    ErrorCode.MODEL_NOT_INSTALLED: ErrorDescriptor(
        code=ErrorCode.MODEL_NOT_INSTALLED,
        severity="WARNING",
        component="inference.model_manager",
        title="Local AI Model Not Installed",
        what_happened="The requested AI feature requires local model weights that are not installed on this Mac.",
        likely_cause="Ajuobaa never downloads models automatically.",
        recommended_action="Open Model Manager to install Qwen3 0.6B MLX 4-bit, or use Quick Local Parse without a model.",
        recovery_options=("Open Model Manager", "Use Manual / Quick Parse Mode"),
        doc_topic="model_management",
    ),
    ErrorCode.MODEL_LOAD_FAILED: ErrorDescriptor(
        code=ErrorCode.MODEL_LOAD_FAILED,
        severity="ERROR",
        component="inference.mlx_backend",
        title="Unable to Load Local AI Model",
        what_happened="The local MLX model could not be loaded into unified memory.",
        likely_cause="Incomplete model files, unavailable Metal GPU device, or high system memory pressure.",
        recommended_action="Close memory-heavy apps, run Health Test in Model Manager, or reinstall the model.",
        recovery_options=("Open Model Manager", "Unload Caches"),
        doc_topic="model_management",
    ),
    ErrorCode.MODEL_INFERENCE_FAILED: ErrorDescriptor(
        code=ErrorCode.MODEL_INFERENCE_FAILED,
        severity="ERROR",
        component="intelligence.story_engine",
        title="Local AI Inference Failed",
        what_happened="The local model did not return a valid structured response after automatic repair retries.",
        likely_cause="Story input was unusually long or ambiguous for the compact 0.6B quantized model.",
        recommended_action="Shorten the story into clear action sentences, retry, or use Quick Local Parse.",
        recovery_options=("Retry Analysis", "Use Quick Local Parse"),
        doc_topic="story_and_ai",
    ),
    ErrorCode.MEMORY_LIMIT_WARNING: ErrorDescriptor(
        code=ErrorCode.MEMORY_LIMIT_WARNING,
        severity="WARNING",
        component="inference.resource_manager",
        title="High Unified Memory Pressure",
        what_happened="Available macOS unified memory is running low. Creative assets and unsaved drawings are safe.",
        likely_cause="Large drawing caches or external macOS applications consuming unified RAM.",
        recommended_action="Unload idle AI models and switch preview resolution to Medium (75%) or Low (50%).",
        recovery_options=("Trim Caches & Unload Idle Model", "Lower Preview Resolution"),
        doc_topic="performance_tuning",
    ),
    ErrorCode.CANVAS_RENDER_FAILED: ErrorDescriptor(
        code=ErrorCode.CANVAS_RENDER_FAILED,
        severity="ERROR",
        component="ui.drawing_canvas",
        title="Canvas Rendering Error",
        what_happened="A layer or stroke could not be composited on the canvas.",
        likely_cause="Invalid colour value or corrupted stroke geometry.",
        recommended_action="Use Edit -> Undo to revert the last stroke or clear the image cache.",
        recovery_options=("Undo Last Edit", "Clear Render Cache"),
        doc_topic="drawing_and_editing",
    ),
    ErrorCode.TIMELINE_UPDATE_FAILED: ErrorDescriptor(
        code=ErrorCode.TIMELINE_UPDATE_FAILED,
        severity="WARNING",
        component="animation.exposure_sheet",
        title="Timeline Action Not Applied",
        what_happened="The requested frame or layer operation could not be completed.",
        likely_cause="Attempting to delete the only remaining frame or layer, or editing a locked layer.",
        recommended_action="Unlock the layer or ensure at least one frame/layer remains in the scene.",
        recovery_options=("Continue Editing",),
        doc_topic="timeline_and_onion_skin",
    ),
    ErrorCode.PLAYBACK_FAILED: ErrorDescriptor(
        code=ErrorCode.PLAYBACK_FAILED,
        severity="WARNING",
        component="animation.playback",
        title="Playback Interrupted",
        what_happened="Scene preview playback stopped unexpectedly.",
        likely_cause="Scene contains fewer than two frames or an invalid exposure reference.",
        recommended_action="Add at least two frames to play an animation sequence.",
        recovery_options=("Add Frame",),
        doc_topic="timeline_and_onion_skin",
    ),
    ErrorCode.EXPORT_FAILED: ErrorDescriptor(
        code=ErrorCode.EXPORT_FAILED,
        severity="ERROR",
        component="rendering.export_manager",
        title="Animation Export Failed",
        what_happened="The video or image export did not complete. Your editable project was not altered.",
        likely_cause="FFmpeg is not installed, the destination path is not writable, or disk space is full.",
        recommended_action="Verify FFmpeg is installed (`brew install ffmpeg`) and choose a writable export folder.",
        recovery_options=("Choose Different Output Folder", "Export PNG Sequence"),
        doc_topic="audio_and_export",
    ),
    ErrorCode.AUDIO_SYNC_FAILED: ErrorDescriptor(
        code=ErrorCode.AUDIO_SYNC_FAILED,
        severity="WARNING",
        component="rendering.export_manager",
        title="Audio Synchronization Warning",
        what_happened="Audio track could not be synchronized with the exported video.",
        likely_cause="Unsupported audio codec or sample rate.",
        recommended_action="Convert audio to 44.1 kHz or 48 kHz WAV/AAC and retry.",
        recovery_options=("Export Silent Video",),
        doc_topic="audio_and_export",
    ),
    ErrorCode.CHECKPOINT_RESTORE_FAILED: ErrorDescriptor(
        code=ErrorCode.CHECKPOINT_RESTORE_FAILED,
        severity="ERROR",
        component="storage.checkpoint_manager",
        title="Checkpoint Restore Failed",
        what_happened="The selected recovery checkpoint could not be restored.",
        likely_cause="Checkpoint metadata or snapshot files are incomplete.",
        recommended_action="Select an earlier checkpoint from the project's checkpoints/ directory.",
        recovery_options=("View Diagnostics",),
        doc_topic="backup_and_recovery",
    ),
    ErrorCode.OFFLINE_VALIDATION_FAILED: ErrorDescriptor(
        code=ErrorCode.OFFLINE_VALIDATION_FAILED,
        severity="ERROR",
        component="core.offline",
        title="Offline Boundary Blocked Operation",
        what_happened="An operation attempted external network access while running in offline mode.",
        likely_cause="Attempted model download while offline.",
        recommended_action="Connect temporarily only if explicitly installing a model, or continue offline without it.",
        recovery_options=("Continue Offline",),
        doc_topic="offline_operation",
    ),
    ErrorCode.VALIDATION_FAILED: ErrorDescriptor(
        code=ErrorCode.VALIDATION_FAILED,
        severity="WARNING",
        component="core.validation",
        title="Input Validation Failed",
        what_happened="The provided data or AI response did not pass schema validation.",
        likely_cause="Empty required field, out-of-range value, or malformed structured output.",
        recommended_action="Review your input values and try again.",
        recovery_options=("Review Input",),
        doc_topic="troubleshooting",
    ),
    ErrorCode.WORKFLOW_GATE_BLOCKED: ErrorDescriptor(
        code=ErrorCode.WORKFLOW_GATE_BLOCKED,
        severity="WARNING",
        component="agent.state_machine",
        title="Approval Required Before Proceeding",
        what_happened="This production stage requires your approval on the preceding stage first.",
        likely_cause="Human-controlled autonomy prevents irreversible creative steps without explicit approval.",
        recommended_action="Review and approve the preceding stage (Story, Storyboard, Character, or Keyframes).",
        recovery_options=("Go to Previous Stage",),
        doc_topic="story_and_ai",
    ),
}


def new_diagnostic_id() -> str:
    return f"diag_{uuid4().hex[:10]}"


def get_error_descriptor(code: ErrorCode | str) -> ErrorDescriptor:
    try:
        ec = ErrorCode(code) if not isinstance(code, ErrorCode) else code
        return ERROR_CATALOG[ec]
    except (ValueError, KeyError):
        return ERROR_CATALOG[ErrorCode.VALIDATION_FAILED]
