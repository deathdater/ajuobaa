"""Unit tests for 7-state ModelLifecycleManager, ErrorAnalysisEngine, Rotating Logger, and ProjectIntegrityValidator."""

from __future__ import annotations

import logging
import time
from pathlib import Path

import pytest

from core.error_analyzer import ErrorAnalysisEngine
from core.errors import ErrorCode
from core.exceptions import InferenceError
from core.logging import configure_logging, get_logger
from inference.model_adapters import MockLanguageModelAdapter
from inference.resource_manager import ModelLifecycleState, ResourceManager
from storage.checkpoint_manager import CheckpointManager
from storage.integrity import ProjectIntegrityValidator
from storage.project_manager import ProjectManager


def test_model_lifecycle_states_in_use_guard_and_idle_unload(tmp_path: Path) -> None:
    rm = ResourceManager()
    assert rm.lifecycle_state == ModelLifecycleState.NOT_INSTALLED

    adapter = MockLanguageModelAdapter(lambda _s, _u: '{"ok": true}', model_id="mock-qwen")
    rm.load_adapter(adapter, tmp_path)
    assert rm.lifecycle_state == ModelLifecycleState.READY
    assert adapter.is_loaded

    # While IN_USE, explicit unload must be blocked and idle unload must skip
    with rm.acquire_in_use() as active:
        assert rm.lifecycle_state == ModelLifecycleState.IN_USE
        assert active.model_id == "mock-qwen"
        with pytest.raises(InferenceError):
            rm.unload_active()
        assert not rm.unload_if_idle(0.001)

    assert rm.lifecycle_state == ModelLifecycleState.READY

    # Once idle period elapses, unload_if_idle releases model cleanly
    time.sleep(0.02)
    assert rm.unload_if_idle(0.01)
    assert not adapter.is_loaded
    assert rm.lifecycle_state == ModelLifecycleState.INSTALLED


def test_error_analysis_engine_groups_recurring_errors_and_confidence() -> None:
    events = [
        {
            "level": "WARNING",
            "error_code": ErrorCode.MODEL_NOT_INSTALLED.value,
            "component": "inference.model_manager",
            "message": "Qwen3 0.6B not installed locally",
        },
        {
            "level": "WARNING",
            "error_code": ErrorCode.MODEL_NOT_INSTALLED.value,
            "component": "inference.model_manager",
            "message": "Qwen3 0.6B not installed locally",
        },
        {
            "level": "WARNING",
            "error_code": ErrorCode.MODEL_NOT_INSTALLED.value,
            "component": "inference.model_manager",
            "message": "Qwen3 0.6B not installed locally",
        },
        {
            "level": "ERROR",
            "error_code": ErrorCode.EXPORT_FAILED.value,
            "component": "rendering.export_manager",
            "exception_type": "ExportError",
            "message": "FFmpeg exited with non-zero status",
            "duration_ms": 620.0,
        },
    ]

    records = ErrorAnalysisEngine.analyze_events(events)
    assert len(records) == 2
    assert records[0].error_code == ErrorCode.MODEL_NOT_INSTALLED.value
    assert records[0].frequency == 3
    assert records[0].is_recurring
    assert records[0].root_cause_confidence == "confirmed"

    assert records[1].error_code == ErrorCode.EXPORT_FAILED.value
    assert not records[1].is_recurring
    assert records[1].root_cause_confidence == "probable"

    md = ErrorAnalysisEngine.generate_improvement_markdown(events, memory_rss_mb=185.0, cache_entries=6)
    assert "MODEL_NOT_INSTALLED" in md
    assert "620.0 ms" in md


def test_project_integrity_validator_detects_missing_assets_and_locks(tmp_path: Path) -> None:
    proj_dir = tmp_path / "IntegrityProj"
    project = ProjectManager.create_project(proj_dir, "Integrity Check")

    healthy = ProjectIntegrityValidator.validate_project_dir(proj_dir)
    assert healthy.passed
    assert healthy.manifest_ok
    assert healthy.database_ok
    assert not healthy.recovery_lock_detected

    # Mark an active operation lock -> passes with warning
    CheckpointManager.mark_operation_started(proj_dir, "render_test")
    locked_rep = ProjectIntegrityValidator.validate_project_dir(proj_dir)
    assert locked_rep.passed
    assert locked_rep.recovery_lock_detected
    CheckpointManager.clear_operation_lock(proj_dir)

    # Simulate an externally deleted drawing JSON file -> fails non-destructively
    d0_id = project.active_scene.exposures[0].drawing_id
    d0_path = project.drawing_file_path("scene_001", d0_id)
    d0_path.unlink()

    broken = ProjectIntegrityValidator.validate_project_dir(proj_dir)
    assert not broken.passed
    assert len(broken.missing_drawings) == 1


def test_rotating_structured_logger_writes_diagnostics_jsonl(tmp_path: Path) -> None:
    log_dir = tmp_path / "logs"
    studio_logger = logging.getLogger("studio")
    old_handlers = list(studio_logger.handlers)
    studio_logger.handlers.clear()
    try:
        configure_logging(log_dir=log_dir, max_bytes=64 * 1024, backup_count=2)
        lg = get_logger("test_diag")
        lg.error(
            "Simulated export error",
            extra={
                "event_type": "EXPORT_FAILURE",
                "operation_id": "op_test123",
                "error_code": ErrorCode.EXPORT_FAILED.value,
                "recovery_action": "Check FFmpeg path",
            },
        )
        for h in studio_logger.handlers:
            h.flush()
        events = ErrorAnalysisEngine.load_jsonl_events(log_dir / "diagnostics.jsonl")
        assert len(events) >= 1
        assert events[-1]["error_code"] == "EXPORT_FAILED"
        assert events[-1]["operation_id"] == "op_test123"
    finally:
        for h in studio_logger.handlers:
            h.close()
        studio_logger.handlers = old_handlers
