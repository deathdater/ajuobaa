"""Story Director workspace for natural-language story input, local AI analysis, and approval."""

from __future__ import annotations

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from core.schemas import StoryAnalysis
from inference.model_manager import ModelManager
from intelligence.story_engine import (
    EXAMPLE_BOY_AND_BALL_STORY,
    StoryEngine,
    build_offline_heuristic_story_analysis,
)


class StoryAnalysisWorker(QThread):
    """Runs local LLM story analysis off the UI thread."""

    finished_analysis = Signal(object)  # StoryAnalysis
    failed = Signal(str)

    def __init__(self, model_manager: ModelManager, raw_story: str, model_id: str) -> None:
        super().__init__()
        self._manager = model_manager
        self._raw_story = raw_story
        self._model_id = model_id

    def run(self) -> None:
        try:
            self._manager.load_llm(self._model_id)
            with self._manager.resource_manager.acquire_in_use() as adapter:
                engine = StoryEngine(adapter)
                analysis = engine.analyze_story(self._raw_story)
            self.finished_analysis.emit(analysis)
        except Exception as exc:
            self.failed.emit(str(exc))


class StoryDirectorWorkspace(QWidget):
    """Dedicated Story Director workspace with editable narrative structure and approval gate."""

    analysis_updated = Signal(object)  # StoryAnalysis
    story_approved = Signal(object)  # StoryAnalysis
    story_rejected = Signal(str)
    open_model_manager_requested = Signal()

    def __init__(
        self,
        model_manager: ModelManager,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._model_manager = model_manager
        self._analysis: StoryAnalysis | None = None
        self._worker: StoryAnalysisWorker | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(10)

        # Header bar
        header_row = QHBoxLayout()
        title = QLabel("Story Director")
        title.setProperty("typoRole", "workspaceTitle")
        header_row.addWidget(title)

        self.approval_badge = QLabel("Draft")
        self.approval_badge.setProperty("badgeRole", "neutral")
        header_row.addWidget(self.approval_badge)
        header_row.addStretch(1)

        self.example_btn = QPushButton("Load Example Story")
        self.example_btn.clicked.connect(self._load_example)
        header_row.addWidget(self.example_btn)

        self.model_mgr_btn = QPushButton("Model Manager...")
        self.model_mgr_btn.clicked.connect(self.open_model_manager_requested.emit)
        header_row.addWidget(self.model_mgr_btn)
        root.addLayout(header_row)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left pane: Story Input
        left = QWidget()
        l_layout = QVBoxLayout(left)
        l_layout.setContentsMargins(0, 0, 6, 0)

        input_group = QGroupBox("Written Story")
        ig_layout = QVBoxLayout(input_group)
        self.story_input = QPlainTextEdit()
        self.story_input.setPlaceholderText(
            "Enter your story in natural language...\n\n"
            f"Example: {EXAMPLE_BOY_AND_BALL_STORY}"
        )
        ig_layout.addWidget(self.story_input)

        action_row = QHBoxLayout()
        self.analyze_ai_btn = QPushButton("Analyze with Local AI (MLX)")
        self.analyze_local_btn = QPushButton("Quick Local Parse (No Model)")
        self.analyze_ai_btn.clicked.connect(self._run_ai_analysis)
        self.analyze_local_btn.clicked.connect(self._run_local_parse)
        action_row.addWidget(self.analyze_ai_btn)
        action_row.addWidget(self.analyze_local_btn)
        ig_layout.addLayout(action_row)

        self.status_label = QLabel("Enter a story and analyze it to generate scenes and shots.")
        self.status_label.setStyleSheet("color: #9AA3B5; font-size: 12px;")
        ig_layout.addWidget(self.status_label)

        l_layout.addWidget(input_group)
        splitter.addWidget(left)

        # Right pane: Structured Narrative Output & Approval
        right = QWidget()
        r_layout = QVBoxLayout(right)
        r_layout.setContentsMargins(6, 0, 0, 0)

        struct_group = QGroupBox("Structured Narrative & Breakdown (Editable)")
        sg_layout = QVBoxLayout(struct_group)

        t_row = QHBoxLayout()
        t_row.addWidget(QLabel("Title:"))
        self.title_edit = QLineEdit()
        self.title_edit.editingFinished.connect(self._apply_title_edit)
        t_row.addWidget(self.title_edit)
        sg_layout.addLayout(t_row)

        sg_layout.addWidget(QLabel("Summary:"))
        self.summary_edit = QPlainTextEdit()
        self.summary_edit.setMaximumHeight(80)
        sg_layout.addWidget(self.summary_edit)

        sg_layout.addWidget(QLabel("Extracted Characters, Objects, Scenes & Shots:"))
        self.breakdown_view = QPlainTextEdit()
        self.breakdown_view.setReadOnly(True)
        sg_layout.addWidget(self.breakdown_view, stretch=1)

        approval_row = QHBoxLayout()
        self.apply_edits_btn = QPushButton("Save Narrative Edits")
        self.reject_btn = QPushButton("Request Revision")
        self.approve_btn = QPushButton("Approve Story & Unlock Storyboard")
        self.approve_btn.setProperty("buttonRole", "primary")

        self.apply_edits_btn.clicked.connect(self._apply_edits)
        self.reject_btn.clicked.connect(self._on_reject)
        self.approve_btn.clicked.connect(self._on_approve)

        approval_row.addWidget(self.apply_edits_btn)
        approval_row.addStretch(1)
        approval_row.addWidget(self.reject_btn)
        approval_row.addWidget(self.approve_btn)
        sg_layout.addLayout(approval_row)

        r_layout.addWidget(struct_group)
        splitter.addWidget(right)
        splitter.setSizes([460, 640])

        root.addWidget(splitter, stretch=1)
        self._refresh_view()

    def set_story_analysis(self, analysis: StoryAnalysis | None) -> None:
        self._analysis = analysis
        if analysis is not None:
            self.story_input.setPlainText(analysis.raw_story)
        else:
            self.story_input.clear()
        self._refresh_view()

    def _load_example(self) -> None:
        self.story_input.setPlainText(EXAMPLE_BOY_AND_BALL_STORY)

    def _run_ai_analysis(self) -> None:
        raw = self.story_input.toPlainText().strip()
        if not raw:
            QMessageBox.warning(self, "Story Director", "Please enter a story first.")
            return
        model_id = "qwen3-0.6b-mlx-4bit"
        if not self._model_manager.is_installed(model_id):
            reply = QMessageBox.question(
                self,
                "Local Model Not Installed",
                "The recommended local model (Qwen3 0.6B MLX 4-bit) is not installed yet.\n\n"
                "Open Model Manager to download it, or click No to use Quick Local Parse without a model.",
            )
            if reply == QMessageBox.StandardButton.Yes:
                self.open_model_manager_requested.emit()
            return

        self.analyze_ai_btn.setEnabled(False)
        self.analyze_local_btn.setEnabled(False)
        self.status_label.setText("Running local MLX story analysis...")
        self._worker = StoryAnalysisWorker(self._model_manager, raw, model_id)
        self._worker.finished_analysis.connect(self._on_analysis_ready)
        self._worker.failed.connect(self._on_analysis_failed)
        self._worker.start()

    def _run_local_parse(self) -> None:
        raw = self.story_input.toPlainText().strip()
        if not raw:
            QMessageBox.warning(self, "Story Director", "Please enter a story first.")
            return
        analysis = build_offline_heuristic_story_analysis(raw)
        self._on_analysis_ready(analysis)
        self.status_label.setText(
            "Structured using deterministic local parser (no AI model loaded). Review and edit before approving."
        )

    def _on_analysis_ready(self, analysis: StoryAnalysis) -> None:
        self.analyze_ai_btn.setEnabled(True)
        self.analyze_local_btn.setEnabled(True)
        self._analysis = analysis
        self.status_label.setText("Story analysis complete. Review and approve to proceed.")
        self._refresh_view()
        self.analysis_updated.emit(analysis)

    def _on_analysis_failed(self, err: str) -> None:
        self.analyze_ai_btn.setEnabled(True)
        self.analyze_local_btn.setEnabled(True)
        self.status_label.setText(f"Analysis failed: {err}")
        QMessageBox.critical(self, "Story Analysis Failed", err)

    def _apply_title_edit(self) -> None:
        if self._analysis is not None:
            self._analysis.title = self.title_edit.text().strip() or self._analysis.title

    def _apply_edits(self) -> None:
        if self._analysis is None:
            return
        self._analysis.title = self.title_edit.text().strip() or self._analysis.title
        self._analysis.summary = self.summary_edit.toPlainText().strip()
        self._analysis.approved = False
        self._refresh_view()
        self.analysis_updated.emit(self._analysis)
        self.status_label.setText("Saved narrative edits (re-approval required).")

    def _on_approve(self) -> None:
        if self._analysis is None:
            return
        self._analysis.title = self.title_edit.text().strip() or self._analysis.title
        self._analysis.summary = self.summary_edit.toPlainText().strip()
        self._analysis.approved = True
        self._refresh_view()
        self.story_approved.emit(self._analysis)

    def _on_reject(self) -> None:
        if self._analysis is None:
            return
        self._analysis.approved = False
        self._refresh_view()
        self.story_rejected.emit("User requested story revision.")

    def _refresh_view(self) -> None:
        has_data = self._analysis is not None
        self.apply_edits_btn.setEnabled(has_data)
        self.reject_btn.setEnabled(has_data)
        self.approve_btn.setEnabled(has_data)

        if not has_data:
            self.title_edit.clear()
            self.summary_edit.clear()
            self.breakdown_view.clear()
            self.approval_badge.setText("No Story")
            return

        a = self._analysis
        assert a is not None
        self.title_edit.setText(a.title)
        self.summary_edit.setPlainText(a.summary)

        if a.approved:
            self.approval_badge.setText("[Approved] Story Approved")
            self.approval_badge.setProperty("badgeRole", "success")
        else:
            self.approval_badge.setText("[Pending] Awaiting Approval")
            self.approval_badge.setProperty("badgeRole", "warning")
        st = self.approval_badge.style()
        if st is not None:
            st.unpolish(self.approval_badge)
            st.polish(self.approval_badge)

        lines: list[str] = []
        lines.append("=== CHARACTERS ===")
        for c in a.characters:
            lines.append(f"• {c.name} ({c.age_category}): {c.description}")
        lines.append("\n=== OBJECTS ===")
        for o in a.objects:
            lines.append(f"• {o.name} [{o.color}] @ {o.initial_location}: {o.description}")
        lines.append("\n=== SCENES & SHOTS ===")
        for s in a.scenes:
            lines.append(f"\nScene {s.scene_number}: {s.title} ({s.location}, {s.time_of_day})")
            lines.append(f"  Summary: {s.action_summary}")
            for sh in s.shots:
                lines.append(
                    f"  Shot {sh.shot_number} [{sh.shot_type.value}, {sh.camera_movement.value}, {sh.duration_seconds:.1f}s]: "
                    f"{sh.action_description}"
                )
                if sh.starting_pose or sh.ending_pose:
                    lines.append(f"    Poses: {sh.starting_pose} -> {sh.ending_pose}")

        self.breakdown_view.setPlainText("\n".join(lines))
