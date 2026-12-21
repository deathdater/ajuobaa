# Animation Fundamentals

## Purpose
Learn traditional hand-drawn 2D animation terminology and principles as implemented in Offline Animation Studio.

## Key Concepts

### 1. Frame vs. Drawing Exposure
- A **Frame** is a single time slot on the timeline (at `12 FPS`, each frame lasts `1/12` of a second, or `~83 ms`).
- A **Drawing** is an editable multi-layer vector artwork stored on disk (`drw_xxxxxxxx.json`).
- An **Exposure** connects a timeline frame to a drawing:
  - **On 1s**: A new drawing on every frame (fast action).
  - **On 2s / Holds**: Exposing the same drawing for 2 or more frames using **Hold +1** (`Cmd+H`). Holding reuses the exact same drawing without duplicating memory!

### 2. Keyframes vs. In-Betweens
- **Keyframes (`KEY`)** are the primary storytelling poses defining an action (e.g., standing -> crouched anticipation -> reaching -> picking up a ball -> smiling).
- **In-Betweens** are the intermediate drawings placed between Keyframes to smooth out the transition.

### 3. Onion Skin
- Named after translucent animation tracing paper, **Onion Skin** (`O`) overlays ghosted silhouettes of earlier drawings (in warm red) and upcoming drawings (in cool blue) beneath your active paper so you can judge spacing and motion arcs accurately.

### 4. Traditional Animation Principles Supported
- **Slow In & Slow Out**: Movements accelerate smoothly out of a key pose and decelerate into the next pose (`MotionEngine` cubic easing).
- **Arcs**: Natural limb and head movements follow curved trajectories rather than robotic straight lines.
- **Anticipation**: A brief preparatory movement in the opposite direction (e.g., leaning slightly before walking or crouching before lifting).
- **Squash & Stretch**: Subtle volume-preserving compression on contact/crouch and extension during upward rise.
- **Solid Drawing & Proportions**: `CharacterConsistencyEngine` verifies head-to-body ratios and palette adherence across frames.

## Common Mistakes
- Clicking **Duplicate** (`Cmd+D`) when you want a character to pause motionless — use **Hold +1** (`Cmd+H`) for pauses, and **Duplicate** only when you intend to modify the next frame's strokes.
