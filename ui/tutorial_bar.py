"""Non-blocking interactive guided tutorial banner driving real application workspaces."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget


@dataclass(frozen=True)
class TutorialStep:
    workspace_key: str  # "home", "story", "storyboard", "character", "animate", "help"
    title: str
    instruction: str


TUTORIALS: dict[str, tuple[str, tuple[TutorialStep, ...]]] = {
    "first_animation": (
        "Your First Hand-Drawn Animation",
        (
            TutorialStep("animate", "Step 1/5 — Draw Pose 1", "Pick Pencil (P) or Brush (B) and sketch a simple ball or stick figure on Frame 1."),
            TutorialStep("animate", "Step 2/5 — Add Frame 2", "Click '+ Frame' on the bottom timeline. Your Frame 1 drawing appears as a warm red Onion Skin ghost!"),
            TutorialStep("animate", "Step 3/5 — Draw Motion", "Draw Frame 2 slightly shifted to the right, then add 2–3 more frames along an arc."),
            TutorialStep("animate", "Step 4/5 — Play Preview", "Click 'Play' on the timeline (or press Cmd+Return) to see your drawings come to life at 12 FPS."),
            TutorialStep("animate", "Step 5/5 — Save & Export", "Press Cmd+S to save your editable project, or Cmd+E to export an MP4 video!"),
        ),
    ),
    "creating_a_storyboard": (
        "Story to Approved Storyboard",
        (
            TutorialStep("story", "Step 1/3 — Enter & Parse Story", "Click 'Load Example Story', then click 'Quick Local Parse (No Model)' or 'Analyze with Local AI'."),
            TutorialStep("story", "Step 2/3 — Approve Narrative", "Review the extracted Title, Characters, and Shots, then click 'Approve Story & Unlock Storyboard'."),
            TutorialStep("storyboard", "Step 3/3 — Refine & Approve Shots", "Select any shot to tweak its Shot Type or Duration, then click 'Approve Storyboard'."),
        ),
    ),
    "creating_a_character": (
        "Designing a Consistent Character",
        (
            TutorialStep("character", "Step 1/3 — Import or Create", "Click 'Import from Story' or '+ New Character' to create a persistent identity profile."),
            TutorialStep("character", "Step 2/3 — Generate Reference Sheets", "Click 'Generate Reference Sheets' to build 15 editable turnaround, expression, and pose drawings."),
            TutorialStep("character", "Step 3/3 — Validate & Approve", "Click 'Check Consistency', then click 'Approve Character' to lock in proportions."),
        ),
    ),
    "generating_keyframes": (
        "Generating Keyframes & In-Betweens",
        (
            TutorialStep("character", "Step 1/3 — Prepare Approved Character", "Ensure at least one character exists in Character Studio."),
            TutorialStep("animate", "Step 2/3 — Generate Keyframes", "Open menu 'AI -> Generate Keyframes from Character' to build editable pose-to-pose keyframes."),
            TutorialStep("animate", "Step 3/3 — Interpolate In-Betweens", "Inspect or draw on any keyframe, then choose 'AI -> Approve Keyframes & Generate In-Betweens' and press Play!"),
        ),
    ),
    "using_onion_skin": (
        "Mastering Onion Skin Reference",
        (
            TutorialStep("animate", "Step 1/2 — Toggle Onion Skin", "Press 'O' or click 'Onion Skin' on the timeline to display red (previous) and blue (next) ghosts."),
            TutorialStep("animate", "Step 2/2 — Adjust Ghost Range", "Open the 'Frame' tab in the right Inspector to set Previous/Next count (0–5) and Ghost Opacity."),
        ),
    ),
    "exporting_a_video": (
        "Exporting MP4, GIF & PNG Sequences",
        (
            TutorialStep("animate", "Step 1/2 — Open Export Dialog", "Press Cmd+E (or File -> Export...) to open the background exporter."),
            TutorialStep("animate", "Step 2/2 — Render Without Flattening", "Choose MP4 (FFmpeg), GIF, or PNG Sequence and click Export. Your editable strokes remain intact!"),
        ),
    ),
}


class TutorialBanner(QWidget):
    """Subtle top banner guiding the user step-by-step through real studio features."""

    navigate_workspace = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("BreadcrumbHeader")
        self.setAccessibleName("Interactive Tutorial Guide")
        self._active_key: str | None = None
        self._step_idx: int = 0

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 6, 12, 6)
        layout.setSpacing(8)

        self.badge = QLabel("TUTORIAL")
        self.badge.setProperty("badgeRole", "info")
        layout.addWidget(self.badge)

        self.text_label = QLabel("")
        self.text_label.setWordWrap(True)
        layout.addWidget(self.text_label, stretch=1)

        self.prev_btn = QPushButton("Back")
        self.next_btn = QPushButton("Next Step")
        self.next_btn.setProperty("buttonRole", "primary")
        self.restart_btn = QPushButton("Restart")
        self.dismiss_btn = QPushButton("Dismiss")

        self.prev_btn.clicked.connect(self._prev_step)
        self.next_btn.clicked.connect(self._next_step)
        self.restart_btn.clicked.connect(self._restart)
        self.dismiss_btn.clicked.connect(self.dismiss)

        for b in (self.prev_btn, self.next_btn, self.restart_btn, self.dismiss_btn):
            layout.addWidget(b)

        self.setVisible(False)

    def start_tutorial(self, key: str) -> None:
        if key not in TUTORIALS:
            key = "first_animation"
        self._active_key = key
        self._step_idx = 0
        self.setVisible(True)
        self._apply_step()

    def _apply_step(self) -> None:
        if not self._active_key:
            return
        tour_name, steps = TUTORIALS[self._active_key]
        step = steps[self._step_idx]
        self.badge.setText(tour_name)
        self.text_label.setText(f"<b>{step.title}:</b> {step.instruction}")
        self.prev_btn.setEnabled(self._step_idx > 0)
        self.next_btn.setText(
            "Finish" if self._step_idx == len(steps) - 1 else "Next Step"
        )
        self.navigate_workspace.emit(step.workspace_key)

    def _prev_step(self) -> None:
        if self._step_idx > 0:
            self._step_idx -= 1
            self._apply_step()

    def _next_step(self) -> None:
        if not self._active_key:
            return
        _, steps = TUTORIALS[self._active_key]
        if self._step_idx < len(steps) - 1:
            self._step_idx += 1
            self._apply_step()
        else:
            self.dismiss()

    def _restart(self) -> None:
        self._step_idx = 0
        self._apply_step()

    def dismiss(self) -> None:
        self._active_key = None
        self.setVisible(False)
