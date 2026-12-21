# Implementation Roadmap

## Phase 0 — Repository and Environment Audit (Complete)
- Audit Apple Silicon macOS environment, Python 3.11, FFmpeg, disk space.
- Establish layered project structure, `pyproject.toml`, environment verification script, architecture docs, and risk register.

## Phase 1 — Functional Animation Editor Without AI (Current Milestone)
- Core Pydantic schemas, structured logging, configuration, exceptions.
- SQLite + SQLAlchemy project database and disk-backed atomic drawing storage (`ProjectManager`).
- Animation engine: `DrawingModel`, `StrokeEngine` (Catmull-Rom smoothing), `LayerEngine`, `ExposureSheet` (decoupled drawings & exposures), `OnionSkin`, `FrameCompositor`, `PlaybackController`, Undo/Redo command stack.
- PySide6 dark-mode Studio UI: `MainWindow`, `DrawingCanvas` (Pencil, Brush, Eraser, Zoom, Pan, Fit, Grid, Onion Skin), `TimelineWidget` (frame add/duplicate/delete/exposure), `LayerPanel`, `FrameInspector`, FPS controls, Save/Open/New project.
- Export pipeline: PNG sequence, animated GIF (Pillow), MP4 (FFmpeg subprocess with progress & validation).
- Automated unit, integration, and `pytest-qt` UI tests covering the full Phase 1 acceptance workflow.

## Phase 2 — Local Story Intelligence
- MLX-LM integration (`lmstudio-community/Qwen3-0.6B-MLX-4bit` adapter).
- Model Manager UI and local model lifecycle (load/unload, memory tracking).
- Story Director workspace: story analysis, character extraction, scene breakdown, shot planning, Pydantic validation with repair retry, approval gate.

## Phase 3 — Character Design & Identity Management
- Character Designer workspace, persistent identity profiles, reference sheets, proportion constraints.

## Phase 4 — Keyframe Generation
- Geometric pose engine, character-aware editable stroke generation, keyframe approval workflow.

## Phase 5 — In-Between Generation
- Pose interpolation, stroke deformation, timing/exposure management, continuity validation, selective regeneration.

## Phase 6 — Autonomous Scene Production
- Persistent agentic workflow state machine, tool registry, background/object reuse, checkpoint recovery.

## Phase 7 — Optional Visual Intelligence
- Verified MLX-VLM compact vision model evaluation and optional integration.

## Phase 8 — Production Hardening & Packaging
- macOS `.app` packaging, offline verification suite, diagnostics export, performance benchmarks.
