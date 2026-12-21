# Backup, Integrity & Crash Recovery Guide

## Purpose
Keep your hand-drawn animation projects safe across long sessions, external drives, and unexpected power interruptions.

## Layers of Data Protection

1. **Atomic File Writes**
   - Every save writes `project.json`, `story.json`, character profiles, and modified `<drawing_id>.json` files to a sibling `.tmp` file first and swaps them into place atomically via `os.replace()`.
   - Only modified drawings (`dirty_drawing_ids`) are rewritten on save.

2. **Transactional SQLite Metadata (`WAL` Mode)**
   - `project.db` runs with `PRAGMA journal_mode=WAL` and `PRAGMA foreign_keys=ON` inside atomic SQLAlchemy session transactions.

3. **Incremental Background Autosave**
   - Enabled by default every `120 seconds` (`Cmd+,` -> **AI & Performance**) for saved on-disk projects whenever playback is paused and unsaved edits exist.

4. **Recovery Checkpoints**
   - Choose **File -> Save Recovery Checkpoint** at any milestone to store a complete restorable snapshot under `checkpoints/chk_xxxxxxxxxxxx/`.
   - Choose **File -> Restore Latest Checkpoint** (with confirmation) to roll back cleanly.

5. **Non-Destructive Pre-Open Integrity Validation**
   - Before opening any project folder, `ProjectIntegrityValidator` checks `project.json`, runs read-only SQLite `PRAGMA integrity_check`, verifies every referenced drawing file exists and parses cleanly, and checks for `.active_operation.lock` crash markers — never silently deleting or overwriting damaged files.
