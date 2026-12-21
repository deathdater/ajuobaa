# Getting Started with Ajuobaa

## Purpose
Get **Ajuobaa** installed, verified, and running on your Apple Silicon Mac, and complete your first hand-drawn 2D animation from blank canvas to exported MP4 video.

## System Requirements
- **Mac**: Apple Silicon (`M1` or newer, `arm64`), 16 GB unified memory recommended.
- **Python**: Python 3.11 (`arm64` or `universal2`).
- **FFmpeg**: Installed locally (`brew install ffmpeg`) for H.264 MP4 video encoding.
- **Internet**: Required **only** during initial package setup (and optional model installation). Zero network connectivity is needed during normal use.

## Step-by-Step Installation
1. Clone or open the project folder in Terminal.
2. Run the macOS setup script:
   ```bash
   chmod +x scripts/setup_macos.sh
   ./scripts/setup_macos.sh
   ```
3. Launch the desktop studio:
   ```bash
   .venv/bin/python -m app.main
   ```

## First-Run Setup & Guided Sample Project
On your first launch, the **Welcome to Offline Animation Studio** dialog checks your Mac's memory, disk space, FFmpeg path, and optional local AI model status:
- Choose **Manual Drawing Mode** to draw and export immediately without any AI models installed.
- Click **Open Guided Sample Project** to generate an editable *Boy and Red Ball* project with pre-built story, character profile, and 9 editable keyframes.
- Or click **Start Interactive First-Animation Tour** for a step-by-step banner walkthrough inside the real workspace.

## Creating Your First Animation from Scratch
1. Click **Home** in the left workspace rail, then click **+ New Project** (`Cmd+N`).
2. Name your project `My First Bounce`, keep **Frame Rate** at `12` FPS and **Canvas** at `1280 × 720`, and click **OK**.
3. In **Animate**, select **Pencil** (`P`) or **Brush** (`B`) and sketch a circle near the top-left on Frame 1.
4. Click **+ Frame** (`Cmd+J`) on the bottom timeline. Your Frame 1 circle appears as a warm red Onion Skin ghost.
5. Draw Frame 2 slightly lower and further right. Repeat for 6 frames.
6. Click **Play** (`Cmd+Return`) to watch your loop!
7. Press `Cmd+S` to save your editable project, and `Cmd+E` to export an `.mp4` video.

## Common Mistakes
- **Closing an untitled scratch session without saving**: Look at the top-right badge (`Saved` vs `Unsaved Changes`). Press `Cmd+S` or use **File -> Save As...** to save permanently.

## Related Topics
- [Animation Fundamentals](ANIMATION_FUNDAMENTALS.md)
- [Animation Editor Guide](ANIMATION_EDITOR_GUIDE.md)
- [Audio and Export](AUDIO_AND_EXPORT.md)
