# Improvement Roadmap — Offline Animation Studio Enhancement

Every planned modification maps directly to an audited UX, architectural, performance, or reliability finding.

## Stage 1 — Audit & Baselines (Complete)
- Audit architecture, UX, performance, and reliability; record measured Apple Silicon M1 baselines.

## Stage 2 — Design System & Vector Iconography
- Create `ui/design_system.py` with semantic tokens for **Dark**, **Light**, and **System** appearances, accent colours, UI scaling, typography scale, and Reduced Motion support.
- Create `ui/icons.py` rendering crisp, stroke-consistent vector icons dynamically adapted to active foreground tokens.
- Document in `DESIGN_SYSTEM.md` and `UX_DECISIONS.md`.

## Stage 3 — Error Taxonomy, Rotating Structured Logs & Error Analysis
- Create `core/errors.py` with 17+ stable error codes (`PROJECT_LOAD_FAILED`, `MODEL_NOT_INSTALLED`, `EXPORT_FAILED`, etc.), likely causes, and recovery actions; document in `ERROR_CATALOG.md`.
- Upgrade `core/logging.py` with `RotatingFileHandler`, event types, correlation/operation IDs, and privacy-safe formatting.
- Create `core/error_analyzer.py` for deterministic failure grouping, root-cause confidence classification, and `SYSTEM_IMPROVEMENT_REPORT.md` generation.
- Create `ui/error_dialog.py` presenting user-friendly error explanations with expandable technical details.

## Stage 4 — Memory-Efficient Architecture & Model Lifecycle
- Upgrade `inference/resource_manager.py` with explicit 7-state `ModelLifecycleState` (`NOT_INSTALLED` .. `ERROR`), `in_use` guard, idle auto-unload, and measured memory deltas.
- Create bounded `QImage` + thumbnail buffer cache (`ui/image_cache.py`) eliminating redundant per-paint PIL->QImage copies, plus configurable preview resolution proxies (`1.0`, `0.75`, `0.5`) and memory-pressure cache trimming.
- Stream export frames in `rendering/export_manager.py` for O(1) export RAM.

## Stage 5 — Project Integrity & Incremental Autosave
- Create `storage/integrity.py` (`ProjectIntegrityValidator`) checking SQLite `PRAGMA integrity_check`, schema version, and asset references.
- Add configurable incremental autosave timer and clear save-state indicators (`Saved`, `Unsaved changes`, `Recovery available`, `Save failed`).

## Stage 6 — Core macOS Creative UX Transformation
- Add **macOS Workspace Sidebar Rail** + breadcrumb bar (`Project ▸ Scene ▸ Frame`) + **Distraction-Free Mode** (`Ctrl+\`).
- Build **Home / Project Browser** (`ui/project_browser.py`) with recent projects, thumbnails, metadata, recovery badges, Finder reveal, duplicate, and guided sample project creation.
- Replace widget-per-frame timeline strip with **Virtualized QPainter Timeline** (`ui/timeline.py`) supporting scrubbing, context menus, and scene duration.
- Add Layer Lock toggle in `LayerPanel` and contextual mode switching in `InspectorPanel`.
- Build **Settings & Personalization Dialog** (`ui/settings_dialog.py`) and **First-Run Onboarding Wizard** (`ui/onboarding_dialog.py`).

## Stage 7 — In-App Help Centre, Shortcuts & Interactive Tutorials
- Build searchable **Help Centre** (`ui/help_center.py`), searchable **Keyboard Shortcut Reference** (`core/shortcuts.py`, `ui/shortcuts_dialog.py`), contextual `?` links, and non-blocking **Guided Interactive Tutorials** (`ui/tutorial_bar.py`).

## Stage 8 — Diagnostics & System Health Workspace + Accessibility
- Build **System Health & Diagnostics Workspace** (`ui/diagnostics_workspace.py`) displaying database/asset health, RAM & cache meters, model lifecycle status, and analyzed error patterns.
- Apply VoiceOver-compatible `accessibleName` / `accessibleDescription`, keyboard navigation focus rings, and non-colour-only status labels across workspaces.

## Stage 9 — Complete 22-Document Documentation Suite
- Author all 22 required `docs/*.md` guides synchronized with actual implementation.

## Stage 10 — Full Regression, Memory, Performance & Release Validation
- Execute UI, memory-cycle stability, performance benchmark, reliability, offline socket-blocked, and documentation link/shortcut tests; publish `RELEASE_READINESS.md`.
