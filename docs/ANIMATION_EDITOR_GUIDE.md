# Animation Editor Guide

## Purpose
Draw, refine, layer, and organize hand-drawn 2D frames on the central animation canvas.

## Canvas Navigation
- **Draw**: Left-click and drag on the white animation paper.
- **Pan**: Hold `Space` and left-drag (or middle-mouse drag).
- **Zoom**: Scroll wheel / two-finger trackpad scroll.
- **Fit Canvas**: Press `Cmd+0` (or click **Fit Canvas** in the top toolbar).
- **Grid**: Press `G` to toggle a 64 px composition grid.
- **Distraction-Free Mode**: Press `Cmd+\` to hide sidebars and maximize drawing space.

## Drawing Tools & Brush Presets
Open the **Draw** tab in the right **Inspector**:
- **Pencil (`P`)**: Crisp, uniform-width ink lines ideal for clean outlines and facial details.
- **Brush (`B`)**: Modulates stroke width dynamically with pointer speed/pressure for organic roughs, hair, and clothing.
- **Eraser (`E`)**: Non-destructively subtracts alpha on the active layer without harming layers underneath.
- **Preset Selector**: Quickly switch between *Clean Ink Line (4 px)*, *Fine Detail Pen (2 px)*, *Rough Animator Blue (6 px)*, *Expressive Brush (12 px)*, and *Soft Eraser (24 px)*.
- **Smoothing**: Adjusts Catmull-Rom spline smoothing (`0–100%`) while always preserving your raw sampled `(x, y, pressure)` points in JSON.

## Working with Layers
In the left **Layers** panel:
- **Visibility**: Check or uncheck the box next to any layer name to show/hide it (e.g., hide rough `Sketch` or `Construction` guides before exporting).
- **Lock**: Select a layer and click **Lock** (`[Locked]`) to prevent accidental strokes on finished backgrounds or ink.
- **Opacity**: Drag the **Opacity** slider (`0–100%`) to dim construction layers.
- **Stack Order**: Top-most list items composite in front of lower items. Use **Up** and **Down** to reorder, **Dup** to duplicate, or **Clear** (`Cmd+Z` undoable) to wipe a layer.
