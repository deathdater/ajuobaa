# Ajuobaa — Product Overview

**Ajuobaa** (*"Bring Stories to Life."*) is an offline-first, AI-assisted traditional 2D animation studio engineered natively for macOS on Apple Silicon.

## Core Production Pipeline
`Written Story → Narrative Analysis → Scenes & Shots → Storyboard → Character Studio → Editable Keyframes → Smooth In-Betweens → Hand-Drawn Frame Editing → Playback → MP4 / GIF / PNG Export`

## Key Capabilities (Implemented in `v0.2.0`)
1. **Traditional Hand-Drawn 2D Animation Studio**: Custom `QPainter` drawing desk with Pencil, pressure/speed-modulated Brush, non-destructive layer Eraser, Catmull-Rom spline smoothing (raw points preserved), multi-layer visibility/locking/opacity, Undo/Redo, and Distraction-Free Canvas mode (`Cmd+\`).
2. **Virtualized Exposure-Sheet Timeline & Onion Skin**: Decoupled drawings and timeline exposures (`KEY` vs `HOLD` on 2s/3s), `O(visible)` virtualized scrubbing, and deduplicated warm-red / cool-blue Onion Skin ghosts.
3. **Local Story & Storyboard Intelligence**: Optional on-device Apple Silicon MLX inference (`Qwen3-0.6B-MLX-4bit`) with strict Pydantic schema validation and bounded JSON repair retries, plus a zero-model Quick Local Parser and human approval gates.
4. **Character Studio & Consistency Engine**: Persistent character identity profiles with 15 generated editable reference drawings (turnarounds, expressions, action poses) and proportion/palette validation.
5. **14-Joint Pose, Motion & Continuity Engines**: Pose-to-pose editable keyframe generation, cubic slow-in/slow-out and arc in-between interpolation, reusable room backgrounds, tracked interactive props, and selective single-frame repair.
6. **16 GB Unified Memory Engineering**: 7-state `ModelLifecycleState` with `IN_USE` lock and idle auto-unload, byte-bounded `SharedImageBufferManager`, preview resolution proxies, and O(1) streaming FFmpeg H.264 MP4 export.
7. **Reliability, Learning & Accessibility**: Non-destructive SQLite `PRAGMA integrity_check`, incremental autosave, recovery checkpoints, 19-code error taxonomy, searchable in-app Help Centre, guided tutorials, and Light/Dark/System themes.
