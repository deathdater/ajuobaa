# Product & UX Audit — Offline Animation Studio

## 1. Executive Summary
Offline Animation Studio (`v0.1.0`) delivers a working offline 2D animation editor, MLX story engine, storyboard planner, character designer, pose/in-between generator, and FFmpeg MP4 exporter. However, its user experience currently resembles an engineer-oriented multi-tab prototype rather than a refined, native-feeling macOS creative application.

## 2. Workspace & Navigation Findings

| Area | Current State | Identified Problem | Planned Improvement |
|---|---|---|---|
| Launch Experience | Opens an unnamed temporary scratch project immediately | Users cannot see recent projects, recovery status, project resolution/FPS, or guided onboarding | Add **Home / Project Browser** workspace with recent projects, metadata, thumbnails, recovery badges, Finder reveal, duplicate/delete, and sample project |
| Workspace Navigation | 4 top tabs (`Animation Editor`, `Story Director`, `Storyboard`, `Character Designer`) + modal dialogs | Asset Library, Export Centre, Model Manager, Help Centre, and System Health are buried in menus or missing | Introduce a clean **macOS-style left Workspace Rail** + breadcrumb header (`Project ▸ Scene ▸ Shot ▸ Frame`) and **Distraction-Free Canvas Mode** (`Tab` / `Cmd+\`) |
| Appearance & Theming | Single hardcoded dark QSS + inline `#hex` styles in 7 widget files | No Light or System appearance, inconsistent badge/border colours, hardcoded font sizes | Build a semantic **Design System** (`ui/design_system.py`) supporting **Dark, Light, and System** appearances, accent colours, UI scaling, and Reduced Motion |
| Iconography | Text-only buttons (`+ Add`, `Dup`, `Del`, `Key/Hold`) | High visual clutter, unclear affordances for new animators | Procedural crisp vector `QIcon` renderer (`ui/icons.py`) with consistent stroke weight paired with accessible labels and rich tooltips |
| Timeline | Instantiates a `QPushButton` per frame (`FrameCellButton`) | Slows down on scenes >100 frames; lacks drag-scrubbing, context menus, duration display, and beginner tooltips | Replace strip with **Virtualized QPainter Timeline** supporting click/drag scrubbing, key/hold glyphs, scene duration, and context menu |
| Layer Panel | Supports visibility, opacity, add/dup/del/move/clear | Missing **Layer Lock** toggle in UI despite `LayerData.locked` existing in schema | Add Layer Lock toggle button/indicator in `LayerPanel` |
| Contextual Inspector | Static 250 px column showing all settings simultaneously | Cognitive overload when inspecting frame timing vs drawing tools | Reorganize Inspector into clean collapsible/mode-aware sections (Tool & Stroke, Colour, Onion Skin, Frame & Exposure) with contextual `?` help buttons |
| Onboarding & Help | External markdown files only; no in-app help | First-time users have no guided setup check, interactive tutorial, or searchable help | Build **First-Run Onboarding Dialog**, **Searchable In-App Help Centre**, **Searchable Keyboard Shortcut Reference**, and **Guided Interactive Tutorials** |
| Error Presentation | Raw `QMessageBox.critical(self, ..., str(exc))` | Exposes low-level messages without explaining impact, likely cause, or recovery options | Build structured **User-Friendly Error Dialog** backed by `ERROR_CATALOG` |
| Accessibility | Default Qt widget names; status badges rely primarily on green/amber background colour | Insufficient VoiceOver metadata (`accessibleName`/`accessibleDescription`), missing explicit text icons on badges | Add explicit accessible names/descriptions, keyboard focus rings, status text prefixes, UI scale factor, and Reduced Motion support |
