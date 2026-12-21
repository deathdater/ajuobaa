"""Character Designer workspace for persistent identity profiles, reference sheets, and approvals."""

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
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from core.schemas import (
    CharacterProfile,
    DrawingData,
    StrokeData,
    utc_now_iso,
)
from intelligence.character_engine import (
    CharacterConsistencyEngine,
    CharacterEngine,
)
from storage.project_manager import StudioProject
from ui.drawing_canvas import DrawingCanvas


class CharacterDesignerWorkspace(QWidget):
    """Manages character identity profiles, editable reference sheets, and consistency checks."""

    characters_changed = Signal()
    character_approved = Signal(object)  # CharacterProfile

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._project: StudioProject | None = None
        self._suppress = False

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(10)

        # Header
        header = QHBoxLayout()
        title = QLabel("Character Studio")
        title.setProperty("typoRole", "workspaceTitle")
        header.addWidget(title)

        self.status_badge = QLabel("No Character Selected")
        self.status_badge.setProperty("badgeRole", "neutral")
        header.addWidget(self.status_badge)
        header.addStretch(1)

        self.import_story_btn = QPushButton("Import from Story")
        self.new_char_btn = QPushButton("+ New Character")
        self.gen_sheets_btn = QPushButton("Generate Reference Sheets")
        self.validate_btn = QPushButton("Check Consistency")
        self.approve_btn = QPushButton("Approve Character")
        self.approve_btn.setProperty("buttonRole", "primary")

        self.import_story_btn.clicked.connect(self.import_from_story)
        self.new_char_btn.clicked.connect(self.create_new_character)
        self.gen_sheets_btn.clicked.connect(self.generate_sheets_for_selected)
        self.validate_btn.clicked.connect(self.validate_selected_sheet)
        self.approve_btn.clicked.connect(self.approve_selected_character)

        for b in (
            self.import_story_btn,
            self.new_char_btn,
            self.gen_sheets_btn,
            self.validate_btn,
            self.approve_btn,
        ):
            header.addWidget(b)
        root.addLayout(header)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left: Character list
        left = QWidget()
        left.setFixedWidth(220)
        l_layout = QVBoxLayout(left)
        l_layout.setContentsMargins(0, 0, 6, 0)
        l_layout.addWidget(QLabel("Characters"))
        self.char_list = QListWidget()
        self.char_list.currentRowChanged.connect(self._on_character_selected)
        l_layout.addWidget(self.char_list, stretch=1)
        splitter.addWidget(left)

        # Center: Reference sheet viewer / editable canvas
        center = QWidget()
        c_layout = QVBoxLayout(center)
        c_layout.setContentsMargins(4, 0, 4, 0)

        sheet_bar = QHBoxLayout()
        sheet_bar.addWidget(QLabel("Reference Sheet:"))
        self.sheet_combo = QComboBox()
        self.sheet_combo.currentIndexChanged.connect(self._on_sheet_selected)
        sheet_bar.addWidget(self.sheet_combo, stretch=1)
        c_layout.addLayout(sheet_bar)

        self.sheet_canvas = DrawingCanvas()
        self.sheet_canvas.stroke_committed.connect(self._on_sheet_stroke_committed)
        c_layout.addWidget(self.sheet_canvas, stretch=1)

        self.consistency_label = QLabel("Select or generate a reference sheet to inspect or edit.")
        self.consistency_label.setStyleSheet("color: #9AA3B5; font-size: 12px;")
        c_layout.addWidget(self.consistency_label)
        splitter.addWidget(center)

        # Right: Identity profile editor
        right = QGroupBox("Character Identity Profile")
        right.setFixedWidth(290)
        form = QFormLayout(right)

        self.name_edit = QLineEdit()
        form.addRow("Name:", self.name_edit)

        self.age_edit = QLineEdit()
        form.addRow("Age Category:", self.age_edit)

        self.ratio_spin = QDoubleSpinBox()
        self.ratio_spin.setRange(2.0, 9.0)
        self.ratio_spin.setSingleStep(0.5)
        self.ratio_spin.setValue(4.5)
        form.addRow("Head-to-Body:", self.ratio_spin)

        self.hair_edit = QLineEdit()
        form.addRow("Hair:", self.hair_edit)

        self.clothing_edit = QLineEdit()
        form.addRow("Clothing:", self.clothing_edit)

        self.style_edit = QLineEdit()
        form.addRow("Drawing Style:", self.style_edit)

        self.save_profile_btn = QPushButton("Apply Profile Changes")
        self.save_profile_btn.clicked.connect(self._apply_profile_changes)
        form.addRow("", self.save_profile_btn)

        splitter.addWidget(right)
        splitter.setStretchFactor(1, 1)
        root.addWidget(splitter, stretch=1)

        self._refresh_list()

    def set_project(self, project: StudioProject | None) -> None:
        self._project = project
        self._refresh_list()

    def _ordered_profiles(self) -> list[CharacterProfile]:
        if self._project is None:
            return []
        return list(self._project.characters.values())

    def _selected_profile(self) -> CharacterProfile | None:
        profiles = self._ordered_profiles()
        row = self.char_list.currentRow()
        if 0 <= row < len(profiles):
            return profiles[row]
        return None

    def _selected_sheet_drawing(self) -> DrawingData | None:
        if self._project is None:
            return None
        drawing_id = self.sheet_combo.currentData()
        if not drawing_id:
            return None
        return self._project.character_sheet_drawings.get(drawing_id)

    def _refresh_list(self) -> None:
        self._suppress = True
        prev_row = max(0, self.char_list.currentRow())
        self.char_list.clear()

        profiles = self._ordered_profiles()
        for p in profiles:
            tag = " [Approved]" if p.approved else ""
            self.char_list.addItem(QListWidgetItem(f"{p.name}{tag}"))

        if profiles:
            self.char_list.setCurrentRow(min(prev_row, len(profiles) - 1))

        self._suppress = False
        self._populate_selected_character()

    def _on_character_selected(self, _row: int) -> None:
        if self._suppress:
            return
        self._populate_selected_character()

    def _populate_selected_character(self) -> None:
        profile = self._selected_profile()
        has_char = profile is not None
        for b in (self.gen_sheets_btn, self.validate_btn, self.approve_btn, self.save_profile_btn):
            b.setEnabled(has_char)

        self.sheet_combo.blockSignals(True)
        self.sheet_combo.clear()

        if profile is None:
            self.name_edit.clear()
            self.age_edit.clear()
            self.hair_edit.clear()
            self.clothing_edit.clear()
            self.style_edit.clear()
            self.status_badge.setText("No Character Selected")
            self.sheet_canvas.set_drawing(None)
            self.sheet_combo.blockSignals(False)
            return

        self.name_edit.setText(profile.name)
        self.age_edit.setText(profile.age_category)
        self.ratio_spin.setValue(profile.proportions.head_to_body_ratio)
        self.hair_edit.setText(profile.hair)
        self.clothing_edit.setText(profile.clothing)
        self.style_edit.setText(profile.drawing_style)

        if profile.approved:
            self.status_badge.setText(f"[Approved] v{profile.version}")
            self.status_badge.setProperty("badgeRole", "success")
        else:
            self.status_badge.setText("[Draft] Profile")
            self.status_badge.setProperty("badgeRole", "warning")
        st = self.status_badge.style()
        if st is not None:
            st.unpolish(self.status_badge)
            st.polish(self.status_badge)

        for ref in profile.reference_sheets:
            label = f"{ref.sheet_type.title()}: {ref.variant.replace('_', ' ').title()}"
            self.sheet_combo.addItem(label, ref.drawing_id)
        self.sheet_combo.blockSignals(False)
        self._on_sheet_selected(0)

    def _on_sheet_selected(self, _idx: int) -> None:
        drawing = self._selected_sheet_drawing()
        self.sheet_canvas.set_drawing(drawing)
        if drawing is not None:
            self.sheet_canvas.fit_to_view()

    def _on_sheet_stroke_committed(self, stroke: StrokeData) -> None:
        drawing = self._selected_sheet_drawing()
        if drawing is None or self._project is None:
            return
        layer = drawing.ensure_default_layer()
        layer.strokes.append(stroke)
        drawing.version += 1
        drawing.updated_at = utc_now_iso()
        self._project.mark_dirty()
        self.sheet_canvas.set_drawing(drawing)
        self.characters_changed.emit()

    def import_from_story(self) -> int:
        if self._project is None or self._project.story_analysis is None:
            QMessageBox.information(
                self, "Import from Story", "Analyze a story in Story Director first."
            )
            return 0
        existing_names = {p.name.lower() for p in self._project.characters.values()}
        added = 0
        for summary in self._project.story_analysis.characters:
            if summary.name.lower() in existing_names:
                continue
            profile = CharacterEngine.create_profile_from_summary(summary)
            self._project.characters[profile.id] = profile
            added += 1
        if added:
            self._project.mark_dirty()
            self._refresh_list()
            self.characters_changed.emit()
        return added

    def create_new_character(self) -> CharacterProfile | None:
        if self._project is None:
            return None
        profile = CharacterProfile(name=f"Character {len(self._project.characters) + 1}")
        self._project.characters[profile.id] = profile
        self._project.mark_dirty()
        self._refresh_list()
        self.char_list.setCurrentRow(self.char_list.count() - 1)
        self.characters_changed.emit()
        return profile

    def generate_sheets_for_selected(self) -> int:
        profile = self._selected_profile()
        if profile is None or self._project is None:
            return 0
        scene = self._project.active_scene
        sheets = CharacterEngine.generate_standard_sheets(
            profile, width=scene.width, height=scene.height
        )
        profile.reference_sheets = [ref for ref, _ in sheets]
        for _, drawing in sheets:
            self._project.character_sheet_drawings[drawing.id] = drawing
        profile.updated_at = utc_now_iso()
        self._project.mark_dirty()
        self._populate_selected_character()
        self.consistency_label.setText(f"Generated {len(sheets)} editable reference sheets.")
        self.characters_changed.emit()
        return len(sheets)

    def validate_selected_sheet(self) -> None:
        profile = self._selected_profile()
        drawing = self._selected_sheet_drawing()
        if profile is None or drawing is None:
            return
        report = CharacterConsistencyEngine.validate_drawing(profile, drawing)
        if report.passed:
            self.consistency_label.setText(
                f"Consistency PASS (score {report.score:.2f}) — matches '{profile.name}' profile."
            )
        else:
            self.consistency_label.setText(
                f"Consistency FAIL (score {report.score:.2f}): {'; '.join(report.violations)}"
            )

    def _apply_profile_changes(self) -> None:
        profile = self._selected_profile()
        if profile is None or self._project is None:
            return
        profile.name = self.name_edit.text().strip() or profile.name
        profile.age_category = self.age_edit.text().strip() or profile.age_category
        profile.proportions.head_to_body_ratio = self.ratio_spin.value()
        profile.hair = self.hair_edit.text().strip()
        profile.clothing = self.clothing_edit.text().strip()
        profile.drawing_style = self.style_edit.text().strip()
        profile.approved = False
        profile.version += 1
        profile.updated_at = utc_now_iso()
        self._project.mark_dirty()
        self._refresh_list()
        self.characters_changed.emit()

    def approve_selected_character(self) -> None:
        profile = self._selected_profile()
        if profile is None or self._project is None:
            return
        profile.approved = True
        profile.updated_at = utc_now_iso()
        self._project.mark_dirty()
        self._refresh_list()
        self.character_approved.emit(profile)
