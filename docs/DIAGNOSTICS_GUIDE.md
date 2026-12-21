# Diagnostics & System Health Guide

## Purpose
Monitor runtime health, inspect structured logs, analyze recurring error patterns, and export privacy-safe diagnostic snapshots.

## System Health Workspace
Click **Health** in the left workspace rail to inspect three transparent subsystems:
1. **Unified Memory & Cache Telemetry**: Live Studio Process RSS, available macOS unified RAM, `QImage` cache byte consumption, cache hit rate, and one-click **Trim Render Caches**.
2. **Project Database & Asset Integrity**: Non-destructive SQLite `PRAGMA integrity_check`, WAL/foreign-key status, recovery checkpoint count, and verified drawing/exposure references.
3. **Local AI Model Lifecycle**: Current 7-state lifecycle (`NOT_INSTALLED`, `INSTALLED`, `LOADING`, `READY`, `IN_USE`, `UNLOADING`, `ERROR`), active model ID, measured RSS load delta, and one-click **Unload Active AI Model**.

## Rotating Structured Logs
Logs are stored locally in `~/.offline_animation_studio/logs/`:
- `studio.jsonl`: Application lifecycle and operation records (`5 MB × 5` rotating files by default).
- `diagnostics.jsonl`: Warning, Error, and Critical records with `operation_id`, `error_code`, `component`, `duration_ms`, and `recovery_action`.
- Stale temporary export folders (`oas_export_*` older than 24 hours) are cleaned up automatically on startup.

## Deterministic Error Analysis Engine
`ErrorAnalysisEngine` (`core/error_analyzer.py`) groups diagnostic events by `ErrorCode`, flags recurring patterns (`>= 3` occurrences), classifies root-cause confidence (`confirmed`, `probable`, `unverified_hypothesis`) strictly from evidence, and generates improvement proposals without ever self-modifying source code.

## Exporting a Privacy-Safe Report
Click **Export Privacy-Safe Diagnostics...** (or **Help -> Export Local Diagnostics Report...**) to save a local JSON snapshot containing OS, Python, FFmpeg, RAM, and project item counts — excluding all story prose and artwork.
