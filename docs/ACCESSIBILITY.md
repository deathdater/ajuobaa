# Accessibility & Inclusive UX Guide

## Purpose
Ensure Offline Animation Studio is comfortable, legible, keyboard-navigable, and screen-reader friendly on macOS.

## Built-In Accessibility Features

1. **VoiceOver & Screen Reader Metadata**
   - Workspaces, lists, sliders, timeline strips, drawing canvas, and error dialogs expose explicit `accessibleName` and `accessibleDescription` properties through Qt's macOS Cocoa accessibility bridge.

2. **Non-Colour-Only Status Indicators**
   - Status badges never rely solely on green/amber/red background tints. Every status pairs semantic colour + border with explicit text prefixes such as `[Approved]`, `[Pending]`, `[Locked]`, `KEY`, `HOLD`, `Saved`, or `Unsaved Changes`.

3. **Dark, Light & System High-Contrast Appearances**
   - Switch between **Dark Studio**, **Light Paper**, and **Match macOS System** in `Cmd+,` -> **Appearance**.
   - High-contrast focus rings (`focus_ring`) highlight active keyboard focus on inputs, buttons, and tool controls.

4. **Scalable Interface Typography**
   - Scale all workspace titles, body controls, and metadata from `0.85x` to `1.35x` in `Cmd+,` -> **Appearance -> Interface Text Scale**.

5. **Reduced Motion**
   - Enable **Reduce interface motion and transitions** in `Cmd+,` -> **Appearance** for instant, non-animated workspace switches.

6. **Complete Keyboard Control**
   - Navigate frames (`,` / `.`), insert/duplicate/hold frames (`Cmd+J`, `Cmd+D`, `Cmd+H`), switch tools (`P`, `B`, `E`), toggle Onion Skin (`O`), fit canvas (`Cmd+0`), toggle Distraction-Free mode (`Cmd+\`), and search Help (`Cmd+?`) entirely from the keyboard.
