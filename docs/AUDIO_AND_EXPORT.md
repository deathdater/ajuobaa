# Audio and Export Guide

## Purpose
Export your animation to H.264 MP4 video, animated GIF, or PNG frame sequences while keeping your native project completely editable.

## Opening the Exporter
Press `Cmd+E` (or choose **File -> Export...**). Exports run on a background worker thread with real-time frame progress and instant cancellation so the UI never freezes.

## Supported Export Formats

### 1. MP4 Video (FFmpeg H.264)
- Encodes universally playable `.mp4` video (`libx264`, `yuv420p`, `+faststart`, automatic even-dimension padding).
- **MP4 Quality (CRF)**: Range `10–32`, default `18` (visually near-lossless). Lower CRF = higher quality and larger file; higher CRF (`22–26`) = compact preview file.
- Streams rendered PNG frames sequentially into a temporary directory so export memory stays low even on long scenes.

### 2. Animated GIF
- Produces a looping 256-colour median-cut quantized `.gif` timed to your chosen FPS.
- Consecutive identical held frames automatically merge durations for compact file sizes.

### 3. PNG Frame Sequence
- Writes `frame_00001.png`, `frame_00002.png`, ... at full canvas resolution into your chosen output folder.
- Recommended when compositing or syncing external dialogue/music tracks in DaVinci Resolve, Final Cut Pro, or Premiere.

## Audio Workflow Notes
Current `v0.2.0` exports produce silent visual tracks; external audio/music synchronization is cleanest by exporting a **PNG Frame Sequence** or **CRF 18 MP4** at your exact project FPS (`12` or `24` FPS) into a non-linear video/audio editor.

## Troubleshooting Export Errors
- **`FFmpeg was not found`**: Install FFmpeg locally via Homebrew (`brew install ffmpeg`) or set `ffmpeg_path` in `~/.offline_animation_studio/config.json`.
