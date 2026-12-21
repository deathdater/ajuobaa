# Timeline and Onion Skin Guide

## Purpose
Control animation timing, exposures, holds, playback speed, and translucent Onion Skin references using the virtualized bottom timeline.

## Virtualized Exposure-Sheet Strip
Offline Animation Studio renders timeline cells virtually with `QPainter`, keeping scrubbing instantaneous even on scenes with hundreds or thousands of frames:
- **Frame Number**: Top number (`1`, `2`, `3`...).
- **Exposure Type**: `KEY` indicates a keyframe drawing; `HOLD` indicates an extended exposure sharing a drawing across multiple frames.
- **Drawing Tag**: Bottom 4-character ID suffix showing which frames share the exact same underlying drawing.

## Frame & Exposure Operations
- **Scrub**: Left-click or drag horizontally across frame cells.
- **Step**: Press `,` (previous frame) or `.` (next frame).
- **+ Frame (`Cmd+J`)**: Insert a fresh blank editable drawing after the current frame.
- **Duplicate (`Cmd+D`)**: Deep-copy the current drawing into a new independent drawing on the next frame — ideal when making small pose adjustments.
- **Hold +1 (`Cmd+H`)**: Expose the current drawing for one extra frame without duplicating data — ideal for pauses and animating on 2s (`12` drawings held 2 frames each at `24 FPS`).
- **Key/Hold**: Toggle the `KEY` / `HOLD` badge on the selected exposure.
- **Delete (`Cmd+Delete`)**: Remove the selected frame exposure (at least 1 frame is always retained).
- **Right-Click Context Menu**: Right-click any cell in the strip to access all exposure operations directly in place.

## Onion Skin Controls
- Press `O` (or click **Onion Skin**) to toggle ghost overlays.
- Earlier distinct drawings appear tinted **warm red** (`#E05252`); upcoming distinct drawings appear **cool blue** (`#3B82F6`).
- Held exposures are automatically deduplicated so ghosts never stack double-dark on top of the active frame!
- Open the Inspector's **Frame** tab to set **Previous Drawings** (`0–5`), **Next Drawings** (`0–5`), and **Ghost Opacity** (`10–80%`).
