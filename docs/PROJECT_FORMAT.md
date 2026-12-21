# Native Project Format Specification (`v1.0.0`)

Offline Animation Studio uses an open, human-inspectable directory format combining SQLite relational indexing with atomic JSON vector-stroke files.

## Directory Layout

```text
MyAnimationProject/
├── project.json                # ProjectManifest (id, name, format_version, fps, width, height)
├── project.db                  # SQLite WAL database (projects, scenes, drawings, exposures, characters, approvals, workflow_transitions, operation_logs)
├── story.json                  # Optional validated StoryAnalysis (scenes, shots, characters, props)
├── scenes/
│   └── scene_001/
│       ├── drawings/
│       │   └── drw_<id>.json   # Editable DrawingData (layers, vector strokes, pose_metadata, character_refs)
│       ├── backgrounds/
│       ├── characters/
│       ├── frames/
│       └── previews/
├── characters/
│   └── chr_<id>/
│       ├── profile.json        # CharacterProfile (proportions, palette, traits, approval status)
│       └── sheets/
│           └── drw_<id>.json   # 15 editable turnaround, expression, and pose reference drawings
├── assets/
├── audio/
├── exports/                    # Default destination for MP4, GIF, and PNG sequence exports
├── checkpoints/
│   └── chk_<id>/               # Immutable recovery snapshots created by CheckpointManager
├── history/
└── backups/
```

## Editable `DrawingData` JSON Contract
Each `drw_<id>.json` preserves:
- `id`, `scene_id`, `name`, `width`, `height`, `background_color`, `version`
- `layers`: ordered array (index `0` = top-most layer) with `id`, `name`, `layer_type`, `visible`, `opacity`, `locked`, and `strokes`
- `strokes`: `id`, `tool` (`pencil`, `brush`, `eraser`), `color`, `size`, `opacity`, `smoothing`, `visible`, and raw `points` (`x`, `y`, `pressure`)
- `pose_metadata`: 14-joint coordinates, `head_to_body_ratio`, expression, facing, and `tracked_objects` positions
- `character_refs`: list of linked `chr_<id>` character profiles
