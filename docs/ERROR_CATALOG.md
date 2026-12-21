# Error Catalog Reference

See the root [ERROR_CATALOG.md](../ERROR_CATALOG.md) and `core/errors.py` for the authoritative mapping of all 19 stable error codes, severities, affected components, likely causes, recovery actions, and Help Centre topic IDs:

- `APP_STARTUP_FAILED` (`CRITICAL`, `app`)
- `PROJECT_LOAD_FAILED` (`ERROR`, `storage.project_manager`)
- `PROJECT_SAVE_FAILED` (`ERROR`, `storage.project_manager`)
- `DATABASE_INTEGRITY_FAILED` (`ERROR`, `storage.database`)
- `ASSET_NOT_FOUND` (`ERROR`, `storage.integrity`)
- `FRAME_GENERATION_FAILED` (`ERROR`, `intelligence.drawing_engine`)
- `MODEL_NOT_INSTALLED` (`WARNING`, `inference.model_manager`)
- `MODEL_LOAD_FAILED` (`ERROR`, `inference.mlx_backend`)
- `MODEL_INFERENCE_FAILED` (`ERROR`, `intelligence.story_engine`)
- `MEMORY_LIMIT_WARNING` (`WARNING`, `inference.resource_manager`)
- `CANVAS_RENDER_FAILED` (`ERROR`, `ui.drawing_canvas`)
- `TIMELINE_UPDATE_FAILED` (`WARNING`, `animation.exposure_sheet`)
- `PLAYBACK_FAILED` (`WARNING`, `animation.playback`)
- `EXPORT_FAILED` (`ERROR`, `rendering.export_manager`)
- `AUDIO_SYNC_FAILED` (`WARNING`, `rendering.export_manager`)
- `CHECKPOINT_RESTORE_FAILED` (`ERROR`, `storage.checkpoint_manager`)
- `OFFLINE_VALIDATION_FAILED` (`ERROR`, `core.offline`)
- `VALIDATION_FAILED` (`WARNING`, `core.validation`)
- `WORKFLOW_GATE_BLOCKED` (`WARNING`, `agent.state_machine`)
