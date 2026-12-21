"""Single source of truth for discoverable macOS keyboard shortcuts."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ShortcutSpec:
    id: str
    category: str
    action: str
    sequence: str
    macos_display: str
    description: str


SHORTCUT_REGISTRY: tuple[ShortcutSpec, ...] = (
    ShortcutSpec("new_project", "Project", "New Project", "Ctrl+N", "Cmd+N", "Create a new animation project folder."),
    ShortcutSpec("open_project", "Project", "Open Project", "Ctrl+O", "Cmd+O", "Open an existing project folder."),
    ShortcutSpec("save_project", "Project", "Save Project", "Ctrl+S", "Cmd+S", "Save modified drawings and SQLite metadata."),
    ShortcutSpec("save_project_as", "Project", "Save Project As", "Ctrl+Shift+S", "Cmd+Shift+S", "Save a full independent copy of the project."),
    ShortcutSpec("export", "Project", "Export Animation", "Ctrl+E", "Cmd+E", "Export MP4 video, animated GIF, or PNG sequence."),
    ShortcutSpec("settings", "Project", "Settings & Personalization", "Ctrl+,", "Cmd+,", "Open Appearance, Animation, AI, and Performance preferences."),
    ShortcutSpec("undo", "Editing", "Undo", "Ctrl+Z", "Cmd+Z", "Revert the most recent stroke or layer clear operation."),
    ShortcutSpec("redo", "Editing", "Redo", "Ctrl+Shift+Z", "Cmd+Shift+Z", "Reapply an undone operation."),
    ShortcutSpec("tool_pencil", "Drawing Tools", "Pencil Tool", "P", "P", "Switch to crisp uniform-width Pencil strokes."),
    ShortcutSpec("tool_brush", "Drawing Tools", "Brush Tool", "B", "B", "Switch to pressure/speed-modulated expressive Brush."),
    ShortcutSpec("tool_eraser", "Drawing Tools", "Eraser Tool", "E", "E", "Switch to non-destructive layer alpha Eraser."),
    ShortcutSpec("play_toggle", "Timeline & Playback", "Play / Stop", "Ctrl+Return", "Cmd+Return", "Start or stop timeline animation playback (Space pans when held on canvas)."),
    ShortcutSpec("prev_frame", "Timeline & Playback", "Previous Frame", ",", ",", "Step one frame backward on the timeline."),
    ShortcutSpec("next_frame", "Timeline & Playback", "Next Frame", ".", ".", "Step one frame forward on the timeline."),
    ShortcutSpec("add_frame", "Timeline & Playback", "Insert Blank Frame", "Ctrl+J", "Cmd+J", "Insert a new blank editable drawing after the current frame."),
    ShortcutSpec("duplicate_frame", "Timeline & Playback", "Duplicate Frame", "Ctrl+D", "Cmd+D", "Duplicate the current drawing onto the next frame."),
    ShortcutSpec("hold_frame", "Timeline & Playback", "Extend Exposure (Hold +1)", "Ctrl+H", "Cmd+H", "Hold the current drawing for one extra timeline frame."),
    ShortcutSpec("delete_frame", "Timeline & Playback", "Delete Frame Exposure", "Ctrl+Backspace", "Cmd+Delete", "Remove the selected frame exposure from the timeline."),
    ShortcutSpec("toggle_onion", "View & Workspace", "Toggle Onion Skin", "O", "O", "Show or hide previous (red) and next (blue) ghost drawings."),
    ShortcutSpec("toggle_grid", "View & Workspace", "Toggle Grid", "G", "G", "Show or hide the 64 px alignment grid overlay."),
    ShortcutSpec("fit_canvas", "View & Workspace", "Fit Canvas to View", "Ctrl+0", "Cmd+0", "Center and fit the animation paper inside the viewport."),
    ShortcutSpec("distraction_free", "View & Workspace", "Distraction-Free Canvas", "Ctrl+\\", "Cmd+\\", "Collapse or restore sidebars and inspector to maximize drawing space."),
    ShortcutSpec("help_search", "Help", "Open Searchable Help Centre", "Ctrl+?", "Cmd+?", "Search guides, tutorials, and troubleshooting topics."),
    ShortcutSpec("shortcuts_ref", "Help", "Keyboard Shortcuts Reference", "Ctrl+/", "Cmd+/", "Open searchable keyboard shortcut reference."),
)


def get_shortcut(shortcut_id: str) -> ShortcutSpec:
    for spec in SHORTCUT_REGISTRY:
        if spec.id == shortcut_id:
            return spec
    raise KeyError(f"Unknown shortcut id: {shortcut_id}")
