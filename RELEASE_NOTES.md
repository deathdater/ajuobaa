# Release Notes — Ajuobaa `v0.2.0`

## 1. Official Product Identity: Ajuobaa
- Rebranded **Offline Animation Studio** into **Ajuobaa** (*"Bring Stories to Life. — Your imagination. Your drawings. Your animation."*).
- Updated application title, CLI entry point (`ajuobaa` / `python -m app.main`), bundle identifier (`io.github.deathdater.ajuobaa`), startup splash screen, first-launch **Welcome to Ajuobaa** experience, compact workspace sidebar badge, and **About Ajuobaa** dialog (`Copyright (c) 2026 @deathdater`, MIT License).

## 2. Visual Identity & macOS Application Icon
- Added complete SVG brand mark system under `assets/branding/logo/` (`ajuobaa-primary.svg`, `ajuobaa-dark.svg`, `ajuobaa-light.svg`, `ajuobaa-symbol.svg`, `ajuobaa-monochrome.svg`).
- Integrated native macOS squircle application icon assets (`assets/branding/icons/app-icon-1024.png`, 10-slice Retina `Ajuobaa.iconset/`, and compiled `Ajuobaa.icns`) into runtime `QApplication` window icons and `scripts/package_macos.sh`.
- Introduced **Ajuobaa Midnight** (Dark) and **Ajuobaa Paper** (Light) semantic colour tokens (`assets/branding/palette/brand-tokens.json`, `ui/design_system.py`).

## 3. Backward-Compatible User Data & Project Migration
- Implemented non-destructive migration (`core/paths.py`): existing preferences in `~/.offline_animation_studio/config.json` migrate cleanly to `~/.ajuobaa/config.json` while keeping the legacy folder intact as a backup.
- Previously downloaded local MLX models in `~/.offline_animation_studio/models/` and projects in `~/Movies/OfflineAnimationStudio/` remain seamlessly accessible with zero re-downloads or broken paths.
- Native project format (`v1.0.0`: `project.json` + `project.db` + editable drawing JSONs) remains 100% compatible.

## 4. Creative UX, Memory & Reliability Highlights
- Eight focused workspaces (`Home`, `Story`, `Storyboard`, `Characters`, `Animate`, `Assets`, `Help`, `Health`), **Distraction-Free Canvas Mode** (`Cmd+\`), and **Virtualized `QPainter` Exposure-Sheet Timeline**.
- 7-state `ModelLifecycleState` with `IN_USE` inference guard and automatic idle model unloading, byte-bounded `SharedImageBufferManager` (`256 MB` default), preview resolution proxies, and O(1) streaming frame exports.
- Non-destructive `ProjectIntegrityValidator` (`PRAGMA integrity_check`), incremental autosave, recovery checkpoints, 19-code error taxonomy, rotating JSONL logs, and searchable in-app **Help Centre**.

## 5. Known Limitations
- Multi-track timeline audio waveform muxing, lasso/flood-fill tools, optional `mlx-vlm` vision weights, and Apple Developer notarization remain planned for subsequent releases (see [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md)).

## 6. Verification Summary
- Automated test suite (`unit`, `integration`, `pytest-qt` UI, `offline` socket-blocked, `recovery`, `memory`, `documentation`, and `branding/migration`): **100% passing**.
