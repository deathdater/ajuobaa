# Design System — Offline Animation Studio

## 1. Philosophy
Offline Animation Studio follows native macOS creative software principles:
- **Deference to Content**: Neutral, layered surfaces keep visual focus on the drawing paper, ink strokes, and onion-skin references.
- **Clarity & Restraint**: One semantic accent colour highlights active selections and primary actions; status badges always pair semantic color with explicit text labels (never color alone).
- **Predictability**: Controls maintain stable spatial positions across workspaces, with full Dark, Light, and System appearance support.

## 2. Layered Surface Hierarchy

| Token | Studio Dark | Studio Light | Role |
|---|---|---|---|
| `bg_sidebar` | `#13151A` | `#EAECEF` | Left workspace rail, menu bar, toolbar |
| `bg_main` | `#17191E` | `#F4F5F8` | Primary workspace content container |
| `bg_timeline` | `#1A1D24` | `#EEF0F4` | Bottom virtualized exposure sheet & transport |
| `bg_inspector` | `#1B1E25` | `#F8F9FB` | Right contextual inspector |
| `bg_elevated` | `#222630` | `#FFFFFF` | Buttons, popovers, breadcrumb bar |
| `bg_canvas_surround` | `#101216` | `#DFE3EA` | Calm neutral desk surrounding the animation paper |

## 3. Semantic Status & Interactive Tokens
- **Accent Presets**: `blue` (`#2563EB`), `indigo` (`#4F46E5`), `teal` (`#0D9488`), `amber` (`#D97706`), `rose` (`#E11D48`).
- **Focus Indicator**: `focus_ring` border on keyboard-focused inputs and buttons.
- **Semantic Badges** (`property("badgeRole", ...)`): `success`, `warning`, `info`, `error`, `neutral`.

## 4. Typography Scale
- **Font Family**: `".AppleSystemUIFont", "Helvetica Neue", "Arial"` (eliminates Qt missing-font alias scans on macOS).
- **Scale Factor**: Configurable `0.85x` to `1.35x` (`AppConfig.ui_scale`):
  - Workspace Title: `16 px` bold (`typoRole="workspaceTitle"`)
  - Body / Controls: `13 px` regular
  - Section Heading: `12 px` semibold (`typoRole="sectionHeading"`)
  - Metadata / Badges / Shortcuts: `11 px` (`typoRole="muted"`)

## 5. Iconography (`ui/icons.py`)
- Procedural Retina 2x (`devicePixelRatio=2`) vector icons rendered via `QPainter` with uniform `1.6 px` rounded strokes.
- Every icon automatically adapts its stroke color to the active theme's `text_secondary` / `text_primary` token and is paired with a text label or accessible name + tooltip.
