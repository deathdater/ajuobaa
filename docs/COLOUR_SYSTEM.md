# Ajuobaa — Colour System

Machine-readable tokens are stored in [`assets/branding/palette/brand-tokens.json`](../assets/branding/palette/brand-tokens.json) and compiled into live Qt stylesheets by [`ui/design_system.py`](../ui/design_system.py).

## 1. Core Brand Palette
| Name | Hex | Role |
|---|---|---|
| Midnight Indigo | `#0B1540` | Icon & splash deep studio base |
| Royal Cobalt | `#1E3A8A` | Brand primary depth |
| Cel Cobalt | `#2563EB` | Interactive primary action & playhead selection |
| Creative Spark Amber | `#F59E0B` | Brand secondary highlight & keyboard focus ring |
| Spark Gold | `#FDE047` | Logo brushstroke peak highlight |
| Warm Flame | `#EA580C` | Logo brushstroke base warmth |

## 2. Semantic Interface Tokens

| Token | Ajuobaa Midnight (Dark) | Ajuobaa Paper (Light) | Purpose |
|---|---|---|---|
| `bg_sidebar` | `#10131B` | `#EBEEF5` | Left workspace rail, menu bar, toolbar |
| `bg_main` | `#141720` | `#F5F6FA` | Active workspace surface |
| `bg_timeline` | `#161A23` | `#EEF1F7` | Bottom virtualized exposure sheet |
| `bg_inspector` | `#181C26` | `#F9FAFC` | Right contextual inspector |
| `bg_canvas_surround` | `#0D1017` | `#DFE4EE` | Neutral desk framing the white drawing paper |
| `bg_elevated` | `#1F2432` | `#FFFFFF` | Buttons, breadcrumb bar, cards |
| `text_primary` | `#EFF2F8` | `#141824` | Primary readable text |
| `text_secondary` | `#B4BDD0` | `#434C5E` | Secondary labels & icons |
| `text_muted` | `#7D879C` | `#6C768B` | Supporting metadata & frame IDs |
| `focus_ring` | `#F59E0B` | `#D97706` | High-visibility accessible keyboard focus indicator |
| `success` / `warning` / `error` | `#4ADE80` / `#FBBF24` / `#F87171` | `#15803D` / `#B45309` / `#B91C1C` | Semantic status badges (always paired with text labels) |
