"""Storyboard workspace for inspecting, editing, reordering, and approving shots."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from core.exceptions import ValidationError
from core.schemas import CameraMovement, ShotPlan, ShotType, StoryAnalysis
from intelligence.storyboard_engine import StoryboardEngine


class StoryboardWorkspace(QWidget):
    """Editable shot sequence and storyboard approval workspace."""

    storyboard_changed = Signal(object)  # StoryAnalysis
    storyboard_approved = Signal(object)  # StoryAnalysis

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._analysis: StoryAnalysis | None = None
        self._suppress = False

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(10)

        header = QHBoxLayout()
        title = QLabel("Storyboard & Shot Planner")
        title.setProperty("typoRole", "workspaceTitle")
        header.addWidget(title)

        self.status_badge = QLabel("Locked until Story is Approved")
        self.status_badge.setProperty("badgeRole", "neutral")
        header.addWidget(self.status_badge)
        header.addStretch(1)

        self.approve_btn = QPushButton("Approve Storyboard")
        self.approve_btn.setProperty("buttonRole", "primary")
        self.approve_btn.clicked.connect(self._on_approve)
        header.addWidget(self.approve_btn)
        root.addLayout(header)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left: Shot list + reorder/add/delete
        left = QWidget()
        l_layout = QVBoxLayout(left)
        l_layout.setContentsMargins(0, 0, 6, 0)

        self.shot_list = QListWidget()
        self.shot_list.currentRowChanged.connect(self._on_shot_selected)
        l_layout.addWidget(self.shot_list, stretch=1)

        btn_row = QHBoxLayout()
        self.add_btn = QPushButton("+ Shot")
        self.up_btn = QPushButton("Move Up")
        self.down_btn = QPushButton("Move Down")
        self.del_btn = QPushButton("Delete")

        self.add_btn.clicked.connect(self._add_shot)
        self.up_btn.clicked.connect(lambda: self._move_shot(-1))
        self.down_btn.clicked.connect(lambda: self._move_shot(1))
        self.del_btn.clicked.connect(self._delete_shot)

        for b in (self.add_btn, self.up_btn, self.down_btn, self.del_btn):
            btn_row.addWidget(b)
        l_layout.addLayout(btn_row)
        splitter.addWidget(left)

        # Right: Shot Editor
        right = QGroupBox("Shot Details")
        form = QFormLayout(right)

        self.shot_type_combo = QComboBox()
        for st in ShotType:
            self.shot_type_combo.addItem(st.value, st)
        form.addRow("Shot Type:", self.shot_type_combo)

        self.cam_move_combo = QComboBox()
        for cm in CameraMovement:
            self.cam_move_combo.addItem(cm.value, cm)
        form.addRow("Camera Movement:", self.cam_move_combo)

        self.duration_spin = QDoubleSpinBox()
        self.duration_spin.setRange(0.2, 60.0)
        self.duration_spin.setSingleStep(0.5)
        self.duration_spin.setSuffix(" s")
        form.addRow("Duration:", self.duration_spin)

        self.emotion_edit = QLineEdit()
        form.addRow("Emotional Tone:", self.emotion_edit)

        self.start_pose_edit = QLineEdit()
        form.addRow("Starting Pose:", self.start_pose_edit)

        self.end_pose_edit = QLineEdit()
        form.addRow("Ending Pose:", self.end_pose_edit)

        self.action_edit = QPlainTextEdit()
        self.action_edit.setMaximumHeight(110)
        form.addRow("Action Description:", self.action_edit)

        self.save_shot_btn = QPushButton("Apply Shot Changes")
        self.save_shot_btn.clicked.connect(self._apply_shot_changes)
        form.addRow("", self.save_shot_btn)

        splitter.addWidget(right)
        splitter.setSizes([420, 580])
        root.addWidget(splitter, stretch=1)

        self._refresh()

    def set_story_analysis(self, analysis: StoryAnalysis | None) -> None:
        self._analysis = analysis
        self._refresh()

    def _active_scene(self):
        if self._analysis is None or not self._analysis.scenes:
            return None
        return self._analysis.scenes[0]

    def _selected_shot(self) -> ShotPlan | None:
        scene = self._active_scene()
        row = self.shot_list.currentRow()
        if scene is None or row < 0 or row >= len(scene.shots):
            return None
        return scene.shots[row]

    def _refresh(self) -> None:
        self._suppress = True
        prev_row = max(0, self.shot_list.currentRow())
        self.shot_list.clear()

        unlocked = self._analysis is not None and self._analysis.approved
        scene = self._active_scene()
        can_edit = unlocked and scene is not None

        for w in (self.add_btn, self.up_btn, self.down_btn, self.del_btn, self.save_shot_btn, self.approve_btn):
            w.setEnabled(can_edit)

        if self._analysis is None:
            self.status_badge.setText("No Story Analysis")
            self._suppress = False
            return

        if not self._analysis.approved:
            self.status_badge.setText("[Locked] Approve Story in Story Director first")
            self.status_badge.setProperty("badgeRole", "warning")
        elif self._analysis.storyboard_approved:
            self.status_badge.setText("[Approved] Storyboard Approved")
            self.status_badge.setProperty("badgeRole", "success")
        else:
            self.status_badge.setText("[Review] Ready for Review")
            self.status_badge.setProperty("badgeRole", "info")
        st = self.status_badge.style()
        if st is not None:
            st.unpolish(self.status_badge)
            st.polish(self.status_badge)

        if scene is not None:
            for sh in scene.shots:
                item = QListWidgetItem(
                    f"Shot {sh.shot_number}  [{sh.shot_type.value} | {sh.duration_seconds:.1f}s]  "
                    f"{sh.action_description[:60]}"
                )
                self.shot_list.addItem(item)
            if scene.shots:
                self.shot_list.setCurrentRow(min(prev_row, len(scene.shots) - 1))

        self._suppress = False
        self._populate_editor(self._selected_shot())

    def _on_shot_selected(self, _row: int) -> None:
        if self._suppress:
            return
        self._populate_editor(self._selected_shot())

    def _populate_editor(self, shot: ShotPlan | None) -> None:
        if shot is None:
            self.emotion_edit.clear()
            self.start_pose_edit.clear()
            self.end_pose_edit.clear()
            self.action_edit.clear()
            return
        idx_st = self.shot_type_combo.findData(shot.shot_type)
        if idx_st >= 0:
            self.shot_type_combo.setCurrentIndex(idx_st)
        idx_cm = self.cam_move_combo.findData(shot.camera_movement)
        if idx_cm >= 0:
            self.cam_move_combo.setCurrentIndex(idx_cm)
        self.duration_spin.setValue(shot.duration_seconds)
        self.emotion_edit.setText(shot.emotional_tone)
        self.start_pose_edit.setText(shot.starting_pose)
        self.end_pose_edit.setText(shot.ending_pose)
        self.action_edit.setPlainText(shot.action_description)

    def _apply_shot_changes(self) -> None:
        shot = self._selected_shot()
        if shot is None or self._analysis is None:
            return
        shot.shot_type = self.shot_type_combo.currentData()
        shot.camera_movement = self.cam_move_combo.currentData()
        shot.duration_seconds = self.duration_spin.value()
        shot.emotional_tone = self.emotion_edit.text().strip()
        shot.starting_pose = self.start_pose_edit.text().strip()
        shot.ending_pose = self.end_pose_edit.text().strip()
        shot.action_description = self.action_edit.toPlainText().strip() or shot.action_description
        self._analysis.storyboard_approved = False
        self._refresh()
        self.storyboard_changed.emit(self._analysis)

    def _add_shot(self) -> None:
        scene = self._active_scene()
        if scene is None or self._analysis is None:
            return
        StoryboardEngine.add_shot(
            self._analysis,
            scene.id,
            after_index=self.shot_list.currentRow(),
        )
        self._analysis.storyboard_approved = False
        self._refresh()
        self.storyboard_changed.emit(self._analysis)

    def _move_shot(self, delta: int) -> None:
        scene = self._active_scene()
        shot = self._selected_shot()
        if scene is None or shot is None or self._analysis is None:
            return
        new_idx = self.shot_list.currentRow() + delta
        StoryboardEngine.reorder_shot(self._analysis, scene.id, shot.id, new_idx)
        self._analysis.storyboard_approved = False
        self._refresh()
        self.shot_list.setCurrentRow(max(0, min(len(scene.shots) - 1, new_idx)))
        self.storyboard_changed.emit(self._analysis)

    def _delete_shot(self) -> None:
        scene = self._active_scene()
        shot = self._selected_shot()
        if scene is None or shot is None or self._analysis is None:
            return
        try:
            StoryboardEngine.delete_shot(self._analysis, scene.id, shot.id)
        except ValidationError as exc:
            QMessageBox.warning(self, "Storyboard", str(exc))
            return
        self._analysis.storyboard_approved = False
        self._refresh()
        self.storyboard_changed.emit(self._analysis)

    def _on_approve(self) -> None:
        if self._analysis is None:
            return
        self._analysis.storyboard_approved = True
        self._refresh()
        self.storyboard_approved.emit(self._analysis)
