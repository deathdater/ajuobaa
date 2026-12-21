# Story Director Guide

## Purpose
Transform a plain-English story into a structured narrative breakdown with extracted characters, interactive props, locations, and scene/shot plans.

## When to Use
Start in **Story Director** whenever producing a narrative short film or multi-shot scene.

## Writing an Effective Animation Story
Write clear, visual sentences describing observable actions and emotions. For example:
> *"A young boy enters a room. He notices a red ball on the floor. He walks towards it, bends down, picks it up, stands straight, and smiles."*

## Step-by-Step Instructions
1. Click **Story** in the left workspace rail.
2. Type your story into **Written Story** (or click **Load Example Story**).
3. Choose one of two local analysis modes:
   - **Analyze with Local AI (MLX)**: Uses the locally installed `Qwen3 0.6B (MLX 4-bit)` model on Apple Silicon Metal with strict Pydantic schema validation and automatic JSON repair retries.
   - **Quick Local Parse (No Model)**: Uses a fast, deterministic local rule parser — works immediately even with zero AI models installed.
4. Review the right-hand **Structured Narrative & Breakdown** pane:
   - Edit **Title** or **Summary** directly and click **Save Narrative Edits** if needed.
   - Inspect extracted **Characters**, **Objects**, and **Scenes & Shots**.
5. Click **Approve Story & Unlock Storyboard** when satisfied (or **Request Revision** to return to draft status).

## Expected Outcome
The project's workflow advances to `STORYBOARD_APPROVAL`, persists `story.json` and an `ApprovalRecord` in SQLite, and unlocks the **Storyboard** workspace.

## Troubleshooting
- **"Local Model Not Installed" prompt**: Click **Yes** to open **Model Manager** and download `Qwen3 0.6B`, or click **No** and use **Quick Local Parse (No Model)**.
