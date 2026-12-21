# System Architecture Reference

See also [architecture.md](architecture.md) for the foundational design overview.

## Seven-Layer Modular Boundaries

1. **Core (`core/`)**: Pydantic v2 schemas (`schemas.py`), configuration (`config.py`), stable error taxonomy (`errors.py`, `exceptions.py`), rotating JSONL logging (`logging.py`), deterministic error analyzer (`error_analyzer.py`), keyboard shortcut registry (`shortcuts.py`), in-app Help articles (`help_articles.py`), and privacy-safe diagnostics (`diagnostics.py`). Zero Qt dependencies.
2. **Storage (`storage/`)**: SQLAlchemy 2.0 ORM (`models.py`), WAL-enabled SQLite connection manager (`database.py`), atomic project persistence (`project_manager.py`), snapshot checkpoints (`checkpoint_manager.py`), and non-destructive integrity validator (`integrity.py`). Zero Qt dependencies.
3. **Animation (`animation/`)**: Catmull-Rom spline interpolator (`stroke_engine.py`), `LayerEngine`, decoupled `ExposureSheet`, `OnionSkin` ghost resolver, 14-joint geometric `PoseEngine`, Pillow RGBA `FrameCompositor`, `PlaybackState`, and Undo/Redo `CommandHistory`. Zero Qt dependencies.
4. **Rendering (`rendering/`)**: Streaming `ExportManager` (PNG sequence, GIF, MP4) and cancellable `ffmpeg_backend.py`. Zero Qt dependencies.
5. **Inference (`inference/`)**: `LanguageModelAdapter` ABC, local-only `MLXLanguageModelAdapter`, 7-state `ResourceManager` (`ModelLifecycleState`), and external `ModelManager`. Zero Qt dependencies.
6. **Intelligence & Agent (`intelligence/`, `agent/`)**: `StoryEngine` (with bounded JSON repair loop), `StoryboardEngine`, `CharacterEngine` & `CharacterConsistencyEngine`, `MotionEngine`, `DrawingEngine`, `ContinuityEngine`, `HeuristicVisionInspector` + optional `MLXVLMVisionAdapter`, 20-state `WorkflowStateMachine`, schema-validated `ToolRegistry`, and `SceneProductionOrchestrator`. Zero Qt dependencies.
7. **Presentation & App (`ui/`, `app/`)**: Semantic Dark/Light/System `design_system.py`, Retina vector `icons.py`, byte-bounded `SharedImageBufferManager`, `DrawingCanvas`, `VirtualizedTimelineStrip`, `ProjectBrowserWorkspace`, `StoryDirectorWorkspace`, `StoryboardWorkspace`, `CharacterDesignerWorkspace`, `AssetLibraryWorkspace`, `HelpCenterWorkspace`, `DiagnosticsWorkspace`, `SettingsDialog`, `OnboardingDialog`, `TutorialBanner`, `ShortcutsDialog`, and `UserFriendlyErrorDialog`.
