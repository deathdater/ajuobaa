# Character Design Guide

## Purpose
Create persistent character identity profiles, proportion constraints, colour palettes, and editable hand-drawn reference sheets that remain consistent across scenes.

## Step-by-Step Instructions
1. Click **Characters** in the left workspace rail.
2. Click **Import from Story** to create profiles automatically from your Story Director characters, or click **+ New Character**.
3. In the right **Character Identity Profile** form, customize:
   - **Name** and **Age Category** (`child`, `teen`, `adult`)
   - **Head-to-Body** ratio (e.g., `4.5` heads tall for a child, `7.0` for an adult)
   - **Hair**, **Clothing**, and **Drawing Style**
   - Click **Apply Profile Changes**.
4. Click **Generate Reference Sheets**. Offline Animation Studio generates **15 editable multi-layer drawings**:
   - **Turnaround Views (4)**: `Front`, `Three Quarter`, `Side`, `Back` (complete with blue construction proportion guides!)
   - **Facial Expressions (5)**: `Neutral`, `Happy`, `Sad`, `Angry`, `Surprised`
   - **Action Poses (6)**: `Standing`, `Walking`, `Bending`, `Sitting`, `Running`, `Interaction`
5. Select any sheet from the **Reference Sheet** dropdown to inspect or hand-edit strokes directly on the Character Studio canvas.
6. Click **Check Consistency** to validate proportions and palette compliance.
7. Click **Approve Character** to lock in the design for keyframe generation.

## Expected Outcome
Character profiles save to `characters/<character_id>/profile.json` and reference drawings save to `characters/<character_id>/sheets/*.json`, ready for `AI -> Generate Keyframes from Character`.

## Common Mistakes
- Changing Head-to-Body Ratio after approving a character resets its status to `[Draft]` and increments its version (`v2`, `v3`) so you remember to re-approve before regenerating scene keyframes.
