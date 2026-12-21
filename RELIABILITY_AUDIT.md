# Reliability Audit — Offline Animation Studio

## 1. Current Strengths
- Atomic file writes (`tmp` + `os.replace`) for `project.json`, `story.json`, character profiles, and drawing JSON files.
- SQLite `WAL` mode and `PRAGMA foreign_keys=ON` enabled on connection.
- Checkpointing (`CheckpointManager`) with `.active_operation.lock` crash marker.
- Strict Pydantic validation with bounded JSON repair retries for LLM output.
- Network-isolated `ToolRegistry` blocking unregistered agent tools.

## 2. Identified Reliability Gaps

1. **Pre-Load Project Integrity Validation**
   - Opening a project currently fails mid-query if an exposure references a missing drawing file or if the SQLite database is corrupted, without returning a structured diagnostic list of recoverable issues.
   - *Fix*: Implement `ProjectIntegrityValidator.validate_project_dir(path)` checking `PRAGMA integrity_check`, manifest version compatibility, scene presence, drawing JSON validity, and exposure->drawing referential integrity before mutating workspace state.

2. **Silent Exception Swallowing**
   - `ui/main_window.py` (`_update_memory_status`) and `inference/mlx_backend.py` (`unload`) use broad `except Exception: pass`.
   - *Fix*: Replace with specific exception catches and `DEBUG`-level structured log records.

3. **Unbounded Log File Growth**
   - `core/logging.py` uses `logging.FileHandler("studio.jsonl")` with no rotation or size cap.
   - *Fix*: Use `RotatingFileHandler` (default 5 MB × 5 backups) plus expired temporary export directory cleanup.

4. **Model Unload Race During Active Inference**
   - If a user clicks "Unload Active Model" while a background `StoryAnalysisWorker` is running `adapter.generate()`, references could be cleared mid-call.
   - *Fix*: Track `IN_USE` state in `ModelLifecycleManager` with a thread lock and refuse/defer unload while an inference operation is active.

5. **Destructive Action Confirmations**
   - Deleting frames/layers or resetting work needs consistent confirmation for high-impact destructive operations (deleting characters, removing projects from disk, removing installed models, replacing approved keyframes).
   - *Fix*: Enforce explicit confirmation prompts on destructive actions while keeping routine single-frame/stroke edits undoable.

6. **Recurring Failure Detection**
   - Errors are logged individually, without grouping recurring error codes or surfacing evidence-backed corrective recommendations.
   - *Fix*: Build deterministic `ErrorAnalysisEngine` (`core/error_analyzer.py`) feeding the System Health workspace and `SYSTEM_IMPROVEMENT_REPORT.md`.
