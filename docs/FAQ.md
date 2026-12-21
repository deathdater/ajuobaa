# Frequently Asked Questions (FAQ)

### Do I need an internet connection to use Offline Animation Studio?
No. Once dependencies (and any optional local AI models) are installed, 100% of project creation, story parsing, character sheets, keyframe/in-between generation, hand-drawn editing, playback, and MP4 export run offline.

### Do I have to install an AI model to draw and animate?
No. Manual Drawing Mode, Quick Local Story Parse, Character Studio's 15 reference sheets, the 14-joint PoseEngine, MotionEngine in-betweens, Onion Skin, and MP4 export all function with **zero** AI model weights installed.

### Are my drawings flattened into raster PNGs when saved?
Never. Every drawing is stored as an editable JSON document (`scenes/<scene_id>/drawings/<drawing_id>.json`) preserving layers, stroke order, tool settings, and raw `(x, y, pressure)` coordinates.

### What is the difference between "Duplicate" and "Hold +1"?
- **Duplicate (`Cmd+D`)** creates a new independent drawing copy on the next frame so you can alter the pose.
- **Hold +1 (`Cmd+H`)** exposes the *same* drawing for an extra frame ("animating on 2s") without duplicating data or memory.

### How much RAM does the studio use on a 16 GB M1 Mac?
The desktop editor uses ~150–260 MB RSS during ordinary 720p work, bounded by a configurable `256 MB` `QImage` cache. Loading the optional `Qwen3 0.6B (MLX 4-bit)` model adds ~650 MB only while active and automatically unloads after idle timeout.

### Does exporting an MP4 modify or flatten my project?
No. Exports stream rendered frames from a read-only pass without modifying your layers, exposures, or undo history.
