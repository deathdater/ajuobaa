# Error Catalog — Offline Animation Studio

All operational warnings and errors map to stable codes in `core/errors.py`.

| Error Code | Severity | Component | Description & Recommended Action | Help Topic |
|---|---|---|---|---|
| `APP_STARTUP_FAILED` | CRITICAL | `app` | Startup or configuration failure. Verify environment or reset `config.json`. | `troubleshooting` |
| `PROJECT_LOAD_FAILED` | ERROR | `storage.project_manager` | Folder missing `project.json`/`project.db` or unsupported version. Restore checkpoint. | `backup_and_recovery` |
| `PROJECT_SAVE_FAILED` | ERROR | `storage.project_manager` | Write failure (disk full or permissions). In-memory work is safe; use **Save As**. | `troubleshooting` |
| `DATABASE_INTEGRITY_FAILED` | ERROR | `storage.database` | SQLite integrity/transaction failure. Restore latest recovery checkpoint. | `backup_and_recovery` |
| `ASSET_NOT_FOUND` | ERROR | `storage.integrity` | Exposure references a missing drawing JSON file. Restore file or checkpoint. | `backup_and_recovery` |
| `FRAME_GENERATION_FAILED` | ERROR | `intelligence.drawing_engine` | Keyframe/in-between generation failed. Existing approved drawings remain untouched. | `story_and_ai` |
| `MODEL_NOT_INSTALLED` | WARNING | `inference.model_manager` | Requested AI model weights are not installed locally. Install in Model Manager or use Quick Parse. | `model_management` |
| `MODEL_LOAD_FAILED` | ERROR | `inference.mlx_backend` | MLX model failed to load into unified memory. Free RAM or reinstall model. | `model_management` |
| `MODEL_INFERENCE_FAILED` | ERROR | `intelligence.story_engine` | Structured JSON validation failed after repair retries. Shorten prompt or use Quick Parse. | `story_and_ai` |
| `MEMORY_LIMIT_WARNING` | WARNING | `inference.resource_manager` | Unified memory headroom low. Trim caches, unload idle model, or lower preview scale. | `performance_tuning` |
| `CANVAS_RENDER_FAILED` | ERROR | `ui.drawing_canvas` | Layer/stroke compositing error. Undo last stroke or clear render cache. | `drawing_and_editing` |
| `TIMELINE_UPDATE_FAILED` | WARNING | `animation.exposure_sheet` | Attempted to delete the last remaining frame/layer or draw on a locked layer. | `timeline_and_onion_skin` |
| `PLAYBACK_FAILED` | WARNING | `animation.playback` | Playback stopped (fewer than 2 frames or invalid exposure). | `timeline_and_onion_skin` |
| `EXPORT_FAILED` | ERROR | `rendering.export_manager` | FFmpeg missing or output path unwritable. Editable project remains unaltered. | `audio_and_export` |
| `AUDIO_SYNC_FAILED` | WARNING | `rendering.export_manager` | Audio codec/rate mismatch during export. Convert to WAV/AAC or export silent video. | `audio_and_export` |
| `CHECKPOINT_RESTORE_FAILED` | ERROR | `storage.checkpoint_manager` | Checkpoint incomplete or missing. Choose an earlier checkpoint. | `backup_and_recovery` |
| `OFFLINE_VALIDATION_FAILED` | ERROR | `core.offline` | External socket attempt blocked in offline mode. | `offline_operation` |
| `VALIDATION_FAILED` | WARNING | `core.validation` | Schema or user input validation failed. | `troubleshooting` |
| `WORKFLOW_GATE_BLOCKED` | WARNING | `agent.state_machine` | Mandatory human approval required on previous stage before proceeding. | `story_and_ai` |
