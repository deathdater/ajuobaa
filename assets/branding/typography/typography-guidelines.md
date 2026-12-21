# Ajuobaa Typography Guidelines

## 1. Typeface Philosophy
Ajuobaa uses native Apple Silicon macOS typography (`SF Pro Display` / `SF Pro Text` via `.AppleSystemUIFont`, falling back cleanly to `Helvetica Neue`) to ensure crisp sub-pixel legibility, zero external font licensing overhead, and immediate visual harmony with macOS creative workflows.

## 2. Hierarchy & Scale

| Role | Token / Selector | Base Size (`1.0x`) | Weight | Tracking | Usage |
|---|---|---:|---|---|---|
| Brand Wordmark | SVG / Splash / About | `32–54 px` | `700` (Bold) | `-0.5 px` | Splash header, Welcome hero, About Ajuobaa |
| Workspace Title | `typoRole="workspaceTitle"` | `16 px` | `700` (Bold) | `-0.2 px` | Top title of Story Director, Character Studio, Help |
| Section Heading | `typoRole="sectionHeading"` | `12 px` | `600` (Semibold) | `+0.4 px` | Breadcrumb bar, Inspector & Layers headers |
| Body & Controls | Default widget text | `13 px` | `400` (Regular) | `0 px` | Buttons, lists, story prose, Help articles |
| Supporting Metadata | `typoRole="muted"` | `11 px` | `400–500` | `+0.2 px` | Frame durations, badges, shortcuts, dimensions |
| Monospace Diagnostics | ` Menlo, Monaco, monospace` | `12 px` | `400` | `0 px` | Diagnostic IDs, JSON logs, file paths |

## 3. Accessibility Scaling
All UI sizes multiply dynamically by `AppConfig.ui_scale` (`0.85x` to `1.35x`) inside `ui/design_system.py` so creators can adjust interface density without distorting canvas stroke coordinates.
