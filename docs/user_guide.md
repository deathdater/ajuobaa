# User Guide — Studio Workspaces

## Purpose
Understand how Offline Animation Studio organizes creative workflows into calm, focused workspaces accessible from the left sidebar rail.

## Hierarchy of an Animation Project
Every project follows a clear hierarchy displayed in the top breadcrumb bar:
`Project ▸ Scene ▸ Frame Exposure (Drawing)`

## The Eight Workspaces

1. **Home (Project Browser)**
   - Browse recent projects with live thumbnails, canvas resolution, FPS, scene count, and non-destructive SQLite/asset health badges.
   - Create a new project (`Cmd+N`), open an existing folder (`Cmd+O`), launch the editable **Guided Sample Project**, reveal in macOS Finder, rename, duplicate, or delete with confirmation.

2. **Story (Story Director)**
   - Write or paste a natural-language story.
   - Analyze it via **Analyze with Local AI (MLX)** (using local quantized Qwen3 0.6B) or **Quick Local Parse (No Model)**.
   - Edit extracted Title and Summary, then click **Approve Story & Unlock Storyboard**.

3. **Storyboard (Shot Planner)**
   - Break scenes into camera shots (`wide`, `medium`, `close_up`, `tracking`, etc.) with durations, emotional tones, and starting/ending poses.
   - Reorder, add, or delete shots and click **Approve Storyboard**.

4. **Characters (Character Studio)**
   - Create or import persistent character identity profiles with enforced **Head-to-Body Ratio** and colour palettes.
   - Generate 15 editable hand-drawn reference sheets (4 turnarounds, 5 expressions, 6 action poses), run **Check Consistency**, and click **Approve Character**.

5. **Animate (Animation Studio)**
   - The core drawing desk: **Layers** on the left, high-contrast **Drawing Canvas** in the centre, **Contextual Inspector** (`Draw` and `Frame` tabs) on the right, and **Virtualized Exposure-Sheet Timeline** at the bottom.
   - Press `Cmd+\` anytime to toggle **Distraction-Free Canvas Mode**.

6. **Assets (Asset Library)**
   - Inspect all characters, reference sheet counts, and unique scene drawings in one place and jump directly to any frame or character.

7. **Help (Learning & Help Centre)**
   - Instant full-text search across all guides (`Cmd+?`), keyboard shortcuts (`Cmd+/`), and interactive guided tours.

8. **Health (System Health & Diagnostics)**
   - Monitor live Process RSS memory, `QImage` render cache hit rates, SQLite & asset integrity, local AI model lifecycle state, and deterministic error analysis.

## Personalizing Appearance & Preferences
Press `Cmd+,` (**File -> Settings & Personalization...**) to switch between **Dark Studio**, **Light Paper**, and **Match macOS System**, choose an accent colour, scale UI text (`0.85x–1.35x`), configure preview resolution proxies, and tune autosave and idle-model unload timers.
