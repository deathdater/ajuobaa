"""Main desktop studio window integrating macOS workspaces, design system, memory lifecycle, and diagnostics."""

from __future__ import annotations

import tempfile
from pathlib import Path

import psutil
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QIcon, QKeySequence, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QSplitter,
    QStatusBar,
    QTabWidget,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from agent.orchestrator import KeyframePlanEntry, SceneProductionOrchestrator
from agent.state_machine import WorkflowStateMachine
from animation.exposure_sheet import ExposureSheet
from animation.history import AddStrokeCommand, ClearLayerCommand, CommandHistory
from animation.layer_engine import LayerEngine
from animation.onion_skin import OnionSkinSettings, resolve_onion_ghosts
from animation.playback import PlaybackState
from core.config import AppConfig
from core.constants import (
    APP_NAME,
    DEFAULT_CANVAS_HEIGHT,
    DEFAULT_CANVAS_WIDTH,
    DEFAULT_FPS,
    brand_assets_dir,
)
from core.diagnostics import export_diagnostic_report
from core.errors import ErrorCode
from core.exceptions import StudioError
from core.logging import get_logger
from core.paths import ajuobaa_data_dir
from core.schemas import (
    ApprovalStatus,
    CharacterProfile,
    StoryAnalysis,
    StrokeData,
    ToolType,
    WorkflowState,
)
from core.shortcuts import get_shortcut
from inference.model_manager import ModelManager
from intelligence.character_engine import CharacterEngine
from intelligence.story_engine import (
    EXAMPLE_BOY_AND_BALL_STORY,
    build_offline_heuristic_story_analysis,
)
from storage.checkpoint_manager import CheckpointManager
from storage.integrity import ProjectIntegrityValidator
from storage.project_manager import ProjectManager, StudioProject
from ui.about_dialog import AboutDialog
from ui.asset_library import AssetLibraryWorkspace
from ui.character_designer import CharacterDesignerWorkspace
from ui.design_system import DesignTokens, build_stylesheet, resolve_tokens
from ui.diagnostics_workspace import DiagnosticsWorkspace
from ui.drawing_canvas import DrawingCanvas
from ui.error_dialog import UserFriendlyErrorDialog
from ui.export_dialog import ExportDialog
from ui.help_center import HelpCenterWorkspace
from ui.icons import studio_icon
from ui.image_cache import SharedImageBufferManager
from ui.inspector_panel import InspectorPanel
from ui.layer_panel import LayerPanel
from ui.model_manager_dialog import ModelManagerDialog
from ui.onboarding_dialog import OnboardingDialog
from ui.project_browser import ProjectBrowserWorkspace
from ui.settings_dialog import SettingsDialog
from ui.shortcuts_dialog import ShortcutsDialog
from ui.story_director import StoryDirectorWorkspace
from ui.storyboard_workspace import StoryboardWorkspace
from ui.timeline import TimelineWidget
from ui.tutorial_bar import TutorialBanner

logger = get_logger("ui.main_window")


def default_app_data_dir() -> Path:
    return ajuobaa_data_dir()


class NewProjectDialog(QDialog):
    """Dialog to specify name, directory, FPS, and canvas dimensions for a new project."""

    def __init__(self, config: AppConfig, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("New Animation Project")
        self.setMinimumWidth(440)
        self.setAccessibleName("New Animation Project")

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.name_edit = QLineEdit("My Animation")
        form.addRow("Project Name:", self.name_edit)

        dir_row = QHBoxLayout()
        self.dir_edit = QLineEdit(config.default_projects_dir)
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self._browse)
        dir_row.addWidget(self.dir_edit)
        dir_row.addWidget(browse_btn)
        form.addRow("Parent Folder:", dir_row)

        self.fps_spin = QSpinBox()
        self.fps_spin.setRange(1, 60)
        self.fps_spin.setValue(config.default_fps)
        form.addRow("Frame Rate (FPS):", self.fps_spin)

        self.width_spin = QSpinBox()
        self.width_spin.setRange(320, 3840)
        self.width_spin.setSingleStep(16)
        self.width_spin.setValue(config.default_width)
        form.addRow("Canvas Width:", self.width_spin)

        self.height_spin = QSpinBox()
        self.height_spin.setRange(240, 2160)
        self.height_spin.setSingleStep(16)
        self.height_spin.setValue(config.default_height)
        form.addRow("Canvas Height:", self.height_spin)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _browse(self) -> None:
        folder = QFileDialog.getExistingDirectory(
            self, "Select Parent Folder", self.dir_edit.text()
        )
        if folder:
            self.dir_edit.setText(folder)

    def result_values(self) -> tuple[Path, str, int, int, int]:
        name = self.name_edit.text().strip() or "My Animation"
        safe_folder = (
            "".join(ch if ch.isalnum() or ch in ("-", "_", " ") else "_" for ch in name).strip()
            or "My_Animation"
        )
        project_dir = Path(self.dir_edit.text().strip()) / safe_folder
        return (
            project_dir,
            name,
            self.fps_spin.value(),
            self.width_spin.value(),
            self.height_spin.value(),
        )


# Workspace tab index mapping (keeps indices 0..3 backwards-compatible with earlier suites)
TAB_ANIMATE = 0
TAB_STORY = 1
TAB_STORYBOARD = 2
TAB_CHARACTER = 3
TAB_HOME = 4
TAB_ASSETS = 5
TAB_HELP = 6
TAB_HEALTH = 7

WORKSPACE_KEY_TO_TAB: dict[str, int] = {
    "animate": TAB_ANIMATE,
    "story": TAB_STORY,
    "storyboard": TAB_STORYBOARD,
    "character": TAB_CHARACTER,
    "home": TAB_HOME,
    "assets": TAB_ASSETS,
    "help": TAB_HELP,
    "health": TAB_HEALTH,
}


class MainWindow(QMainWindow):
    """Primary Ajuobaa window with macOS design system, creative workspaces, and diagnostics."""

    def __init__(
        self,
        config: AppConfig | None = None,
        initial_project_dir: Path | None = None,
        config_path: Path | None = None,
    ) -> None:
        super().__init__()
        self.config = config or AppConfig()
        self.config_path = config_path or (default_app_data_dir() / "config.json")
        self.model_manager = ModelManager()
        self.shared_image_cache = SharedImageBufferManager(
            max_megabytes=float(self.config.image_cache_limit_mb)
        )
        self.tokens: DesignTokens = resolve_tokens(
            self.config.appearance_mode, self.config.accent_color
        )

        self.project: StudioProject | None = None
        self.exposure_sheet: ExposureSheet | None = None
        self.workflow: WorkflowStateMachine | None = None
        self._last_keyframe_plan: list[KeyframePlanEntry] = []
        self._last_key_drawings: list = []
        self._last_tracked_objects: list = []
        self.history = CommandHistory()
        self.playback = PlaybackState(fps=self.config.default_fps)
        self.onion_settings = OnionSkinSettings(
            enabled=True,
            prev_frames=self.config.onion_prev_frames,
            next_frames=self.config.onion_next_frames,
            base_opacity=self.config.onion_opacity,
            prev_color=self.config.onion_prev_color,
            next_color=self.config.onion_next_color,
        )
        self._active_layer_id: str | None = None
        self._is_scratch_project: bool = False
        self._distraction_free: bool = False
        self._temp_dir: tempfile.TemporaryDirectory[str] | None = None
        self._rail_buttons: dict[int, QPushButton] = {}

        self.setWindowTitle(APP_NAME)
        icon_png = brand_assets_dir() / "icons" / "app-icon-1024.png"
        if icon_png.exists():
            self.setWindowIcon(QIcon(str(icon_png)))
        self.resize(1420, 880)

        self._build_ui()
        self._build_menus_and_toolbar()
        self._connect_signals()
        self.apply_design_system()

        # Timers: Playback, Memory/Idle-Model Monitor, and Incremental Autosave
        self._playback_timer = QTimer(self)
        self._playback_timer.timeout.connect(self._on_playback_tick)

        self._status_timer = QTimer(self)
        self._status_timer.setInterval(4000)
        self._status_timer.timeout.connect(self._on_system_monitor_tick)
        self._status_timer.start()

        self._autosave_timer = QTimer(self)
        self._autosave_timer.timeout.connect(self._on_autosave_tick)
        self._configure_autosave_timer()

        if initial_project_dir is not None:
            self.open_project(initial_project_dir)
        else:
            self._create_scratch_project()

    def _build_ui(self) -> None:
        outer = QWidget()
        outer_layout = QVBoxLayout(outer)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        # 1. Breadcrumb & Save-State Context Header
        self.breadcrumb_bar = QWidget()
        self.breadcrumb_bar.setObjectName("BreadcrumbHeader")
        bc_layout = QHBoxLayout(self.breadcrumb_bar)
        bc_layout.setContentsMargins(12, 5, 12, 5)
        bc_layout.setSpacing(10)

        self.breadcrumb_label = QLabel("Project ▸ Scene 1 ▸ Frame 1")
        self.breadcrumb_label.setProperty("typoRole", "sectionHeading")
        self.breadcrumb_label.setAccessibleName("Active Project Hierarchy Breadcrumb")
        bc_layout.addWidget(self.breadcrumb_label)
        bc_layout.addStretch(1)

        self.save_state_badge = QLabel("Saved")
        self.save_state_badge.setProperty("badgeRole", "neutral")
        self.save_state_badge.setAccessibleName("Project Save Status")
        bc_layout.addWidget(self.save_state_badge)
        outer_layout.addWidget(self.breadcrumb_bar)

        # 2. Optional Guided Tutorial Banner
        self.tutorial_banner = TutorialBanner()
        self.tutorial_banner.navigate_workspace.connect(self.switch_workspace_by_key)
        outer_layout.addWidget(self.tutorial_banner)

        # 3. Main Body: Left macOS Workspace Sidebar Rail + Central Workspace Stack
        body = QWidget()
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)

        self.sidebar_rail = QWidget()
        self.sidebar_rail.setObjectName("WorkspaceSidebar")
        self.sidebar_rail.setFixedWidth(154)
        self.sidebar_rail.setAccessibleName("Workspaces Navigation Sidebar")
        rail_layout = QVBoxLayout(self.sidebar_rail)
        rail_layout.setContentsMargins(8, 10, 8, 10)
        rail_layout.setSpacing(4)

        rail_brand_row = QHBoxLayout()
        rail_brand_row.setContentsMargins(2, 0, 2, 6)
        rail_brand_row.setSpacing(7)
        rail_logo_lbl = QLabel()
        rail_logo_lbl.setFixedSize(22, 22)
        icon_png = brand_assets_dir() / "icons" / "app-icon-1024.png"
        if icon_png.exists():
            rpix = QPixmap(str(icon_png))
            if not rpix.isNull():
                rail_logo_lbl.setPixmap(
                    rpix.scaled(
                        22,
                        22,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
        rail_brand_name = QLabel(APP_NAME)
        rail_brand_name.setProperty("typoRole", "sectionHeading")
        rail_brand_row.addWidget(rail_logo_lbl)
        rail_brand_row.addWidget(rail_brand_name)
        rail_brand_row.addStretch(1)
        rail_layout.addLayout(rail_brand_row)

        rail_header = QLabel("WORKSPACES")
        rail_header.setProperty("typoRole", "muted")
        rail_layout.addWidget(rail_header)

        self._rail_group = QButtonGroup(self)
        self._rail_group.setExclusive(True)

        rail_specs = [
            (TAB_HOME, "Home", "home", "Home & Project Browser"),
            (TAB_STORY, "Story", "story", "Story Director & Narrative Analysis"),
            (TAB_STORYBOARD, "Storyboard", "storyboard", "Storyboard & Shot Planner"),
            (TAB_CHARACTER, "Characters", "character", "Character Studio & Reference Sheets"),
            (TAB_ANIMATE, "Animate", "canvas", "Animation Studio Canvas & Timeline"),
            (TAB_ASSETS, "Assets", "assets", "Project Asset Library"),
            (TAB_HELP, "Help", "help", "Searchable Learning & Help Centre"),
            (TAB_HEALTH, "Health", "diagnostics", "System Health, Memory & Diagnostics"),
        ]
        for tab_idx, label, icon_name, tip in rail_specs:
            btn = QPushButton(f"  {label}")
            btn.setCheckable(True)
            btn.setProperty("buttonRole", "navRail")
            btn.setProperty("iconName", icon_name)
            btn.setToolTip(tip)
            btn.setAccessibleName(f"{label} Workspace")
            btn.clicked.connect(lambda _c=False, idx=tab_idx: self.workspace_tabs.setCurrentIndex(idx))
            self._rail_group.addButton(btn, tab_idx)
            self._rail_buttons[tab_idx] = btn
            if tab_idx == TAB_HELP:
                rail_layout.addStretch(1)
            rail_layout.addWidget(btn)

        body_layout.addWidget(self.sidebar_rail)

        # Workspace Tabs (tab bar hidden because left Sidebar Rail drives navigation cleanly!)
        self.workspace_tabs = QTabWidget()
        self.workspace_tabs.tabBar().setVisible(False)
        self.workspace_tabs.currentChanged.connect(self._on_workspace_tab_changed)

        # Tab 0: Animation Studio
        editor_tab = QWidget()
        ed_layout = QVBoxLayout(editor_tab)
        ed_layout.setContentsMargins(0, 0, 0, 0)
        ed_layout.setSpacing(0)

        self.editor_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.layer_panel = LayerPanel()
        self.layer_panel.setFixedWidth(220)
        self.editor_splitter.addWidget(self.layer_panel)

        self.canvas = DrawingCanvas(image_cache=self.shared_image_cache)
        self.canvas.set_preview_scale(self.config.preview_scale)
        self.editor_splitter.addWidget(self.canvas)

        self.inspector = InspectorPanel()
        self.editor_splitter.addWidget(self.inspector)

        self.editor_splitter.setStretchFactor(0, 0)
        self.editor_splitter.setStretchFactor(1, 1)
        self.editor_splitter.setStretchFactor(2, 0)
        ed_layout.addWidget(self.editor_splitter, stretch=1)

        self.timeline = TimelineWidget()
        ed_layout.addWidget(self.timeline, stretch=0)

        # Tab 1: Story Director
        self.story_director = StoryDirectorWorkspace(model_manager=self.model_manager)

        # Tab 2: Storyboard
        self.storyboard_workspace = StoryboardWorkspace()

        # Tab 3: Character Studio
        self.character_designer = CharacterDesignerWorkspace()

        # Tab 4: Home / Project Browser
        self.project_browser = ProjectBrowserWorkspace(
            config=self.config, image_cache=self.shared_image_cache
        )

        # Tab 5: Asset Library
        self.asset_library = AssetLibraryWorkspace()

        # Tab 6: Searchable Help Centre
        self.help_center = HelpCenterWorkspace()

        # Tab 7: System Health & Diagnostics
        self.diagnostics_workspace = DiagnosticsWorkspace(
            model_manager=self.model_manager,
            image_cache=self.shared_image_cache,
            log_dir=default_app_data_dir() / "logs",
        )

        self.workspace_tabs.addTab(editor_tab, "Animation Studio")
        self.workspace_tabs.addTab(self.story_director, "Story Director")
        self.workspace_tabs.addTab(self.storyboard_workspace, "Storyboard")
        self.workspace_tabs.addTab(self.character_designer, "Character Studio")
        self.workspace_tabs.addTab(self.project_browser, "Home")
        self.workspace_tabs.addTab(self.asset_library, "Asset Library")
        self.workspace_tabs.addTab(self.help_center, "Help Centre")
        self.workspace_tabs.addTab(self.diagnostics_workspace, "System Health")

        body_layout.addWidget(self.workspace_tabs, stretch=1)
        outer_layout.addWidget(body, stretch=1)
        self.setCentralWidget(outer)

        if TAB_ANIMATE in self._rail_buttons:
            self._rail_buttons[TAB_ANIMATE].setChecked(True)

        # Status bar
        status_bar = QStatusBar()
        self.status_message_label = QLabel("Ready")
        self.workflow_status_label = QLabel("Stage: PROJECT_CREATED")
        self.zoom_status_label = QLabel("Zoom: 65%")
        self.memory_status_label = QLabel("RAM: -- MB")
        status_bar.addWidget(self.status_message_label, 1)
        status_bar.addPermanentWidget(self.workflow_status_label)
        status_bar.addPermanentWidget(self.zoom_status_label)
        status_bar.addPermanentWidget(self.memory_status_label)
        self.setStatusBar(status_bar)

    def _build_menus_and_toolbar(self) -> None:
        self.act_new = QAction("New Project", self)
        self.act_new.setShortcut(QKeySequence(get_shortcut("new_project").sequence))
        self.act_new.triggered.connect(self._on_new_project_dialog)

        self.act_open = QAction("Open Project...", self)
        self.act_open.setShortcut(QKeySequence(get_shortcut("open_project").sequence))
        self.act_open.triggered.connect(self._on_open_project_dialog)

        self.act_save = QAction("Save", self)
        self.act_save.setShortcut(QKeySequence(get_shortcut("save_project").sequence))
        self.act_save.triggered.connect(self.save_project)

        self.act_save_as = QAction("Save As...", self)
        self.act_save_as.setShortcut(QKeySequence(get_shortcut("save_project_as").sequence))
        self.act_save_as.triggered.connect(self._on_save_as_dialog)

        self.act_export = QAction("Export...", self)
        self.act_export.setShortcut(QKeySequence(get_shortcut("export").sequence))
        self.act_export.triggered.connect(self._on_export_dialog)

        self.act_settings = QAction("Settings & Personalization...", self)
        self.act_settings.setShortcut(QKeySequence(get_shortcut("settings").sequence))
        self.act_settings.triggered.connect(self._on_settings_dialog)

        self.act_undo = QAction("Undo", self)
        self.act_undo.setShortcut(QKeySequence(get_shortcut("undo").sequence))
        self.act_undo.triggered.connect(self.undo)

        self.act_redo = QAction("Redo", self)
        self.act_redo.setShortcut(QKeySequence(get_shortcut("redo").sequence))
        self.act_redo.triggered.connect(self.redo)

        self.act_play = QAction("Play / Stop", self)
        self.act_play.setCheckable(True)
        self.act_play.setShortcut(QKeySequence(get_shortcut("play_toggle").sequence))
        self.act_play.triggered.connect(self.toggle_playback)

        self.act_onion = QAction("Onion Skin", self)
        self.act_onion.setCheckable(True)
        self.act_onion.setChecked(True)
        self.act_onion.setShortcut(QKeySequence(get_shortcut("toggle_onion").sequence))
        self.act_onion.toggled.connect(self.set_onion_enabled)

        self.act_grid = QAction("Grid", self)
        self.act_grid.setCheckable(True)
        self.act_grid.setShortcut(QKeySequence(get_shortcut("toggle_grid").sequence))
        self.act_grid.toggled.connect(self._toggle_grid)

        self.act_fit = QAction("Fit Canvas", self)
        self.act_fit.setShortcut(QKeySequence(get_shortcut("fit_canvas").sequence))
        self.act_fit.triggered.connect(self.canvas.fit_to_view)

        self.act_distraction_free = QAction("Distraction-Free Canvas", self)
        self.act_distraction_free.setCheckable(True)
        self.act_distraction_free.setShortcut(
            QKeySequence(get_shortcut("distraction_free").sequence)
        )
        self.act_distraction_free.toggled.connect(self.set_distraction_free)

        self.act_pencil = QAction("Pencil", self)
        self.act_pencil.setShortcut(QKeySequence(get_shortcut("tool_pencil").sequence))
        self.act_pencil.triggered.connect(lambda: self._set_tool(ToolType.PENCIL))

        self.act_brush = QAction("Brush", self)
        self.act_brush.setShortcut(QKeySequence(get_shortcut("tool_brush").sequence))
        self.act_brush.triggered.connect(lambda: self._set_tool(ToolType.BRUSH))

        self.act_eraser = QAction("Eraser", self)
        self.act_eraser.setShortcut(QKeySequence(get_shortcut("tool_eraser").sequence))
        self.act_eraser.triggered.connect(lambda: self._set_tool(ToolType.ERASER))

        self.act_prev_frame = QAction("Previous Frame", self)
        self.act_prev_frame.setShortcut(QKeySequence(get_shortcut("prev_frame").sequence))
        self.act_prev_frame.triggered.connect(self.step_prev_frame)

        self.act_next_frame = QAction("Next Frame", self)
        self.act_next_frame.setShortcut(QKeySequence(get_shortcut("next_frame").sequence))
        self.act_next_frame.triggered.connect(self.step_next_frame)

        self.act_add_frame = QAction("Insert Blank Frame", self)
        self.act_add_frame.setShortcut(QKeySequence(get_shortcut("add_frame").sequence))
        self.act_add_frame.triggered.connect(self.add_blank_frame)

        self.act_dup_frame = QAction("Duplicate Frame", self)
        self.act_dup_frame.setShortcut(QKeySequence(get_shortcut("duplicate_frame").sequence))
        self.act_dup_frame.triggered.connect(self.duplicate_current_frame)

        self.act_hold_frame = QAction("Extend Exposure (Hold +1)", self)
        self.act_hold_frame.setShortcut(QKeySequence(get_shortcut("hold_frame").sequence))
        self.act_hold_frame.triggered.connect(self.hold_current_frame)

        self.act_del_frame = QAction("Delete Frame Exposure", self)
        self.act_del_frame.setShortcut(QKeySequence(get_shortcut("delete_frame").sequence))
        self.act_del_frame.triggered.connect(self.delete_current_frame)

        # Menu Bar
        menu_bar = self.menuBar()
        file_menu = menu_bar.addMenu("File")
        file_menu.addAction(self.act_new)
        file_menu.addAction(self.act_open)
        file_menu.addSeparator()
        file_menu.addAction(self.act_save)
        file_menu.addAction(self.act_save_as)
        file_menu.addSeparator()
        self.act_save_checkpoint = QAction("Save Recovery Checkpoint", self)
        self.act_save_checkpoint.triggered.connect(self.save_recovery_checkpoint)
        self.act_restore_checkpoint = QAction("Restore Latest Checkpoint", self)
        self.act_restore_checkpoint.triggered.connect(self.restore_latest_checkpoint)
        file_menu.addAction(self.act_save_checkpoint)
        file_menu.addAction(self.act_restore_checkpoint)
        file_menu.addSeparator()
        file_menu.addAction(self.act_export)
        file_menu.addSeparator()
        file_menu.addAction(self.act_settings)

        edit_menu = menu_bar.addMenu("Edit")
        edit_menu.addAction(self.act_undo)
        edit_menu.addAction(self.act_redo)

        view_menu = menu_bar.addMenu("View")
        view_menu.addAction(self.act_fit)
        view_menu.addAction(self.act_grid)
        view_menu.addAction(self.act_onion)
        view_menu.addSeparator()
        view_menu.addAction(self.act_distraction_free)

        anim_menu = menu_bar.addMenu("Animation")
        anim_menu.addAction(self.act_play)
        anim_menu.addAction(self.act_prev_frame)
        anim_menu.addAction(self.act_next_frame)
        anim_menu.addSeparator()
        anim_menu.addAction(self.act_add_frame)
        anim_menu.addAction(self.act_dup_frame)
        anim_menu.addAction(self.act_hold_frame)
        anim_menu.addAction(self.act_del_frame)

        ai_menu = menu_bar.addMenu("AI")
        self.act_model_manager = QAction("Model Manager...", self)
        self.act_model_manager.triggered.connect(self._on_model_manager_dialog)
        self.act_unload_model = QAction("Unload Active Model", self)
        self.act_unload_model.triggered.connect(self._on_unload_model)
        self.act_gen_keyframes = QAction("Generate Keyframes from Character", self)
        self.act_gen_keyframes.triggered.connect(self.generate_scene_keyframes)
        self.act_gen_inbetweens = QAction("Approve Keyframes && Generate In-Betweens", self)
        self.act_gen_inbetweens.triggered.connect(self.approve_and_generate_inbetweens)
        self.act_validate_seq = QAction("Validate Sequence Continuity", self)
        self.act_validate_seq.triggered.connect(self.validate_sequence_continuity)
        ai_menu.addAction(self.act_model_manager)
        ai_menu.addAction(self.act_unload_model)
        ai_menu.addSeparator()
        ai_menu.addAction(self.act_gen_keyframes)
        ai_menu.addAction(self.act_gen_inbetweens)
        ai_menu.addAction(self.act_validate_seq)

        help_menu = menu_bar.addMenu("Help")
        self.act_help_center = QAction("Searchable Help Centre", self)
        self.act_help_center.setShortcut(QKeySequence(get_shortcut("help_search").sequence))
        self.act_help_center.triggered.connect(lambda: self.open_help_topic("getting_started"))

        self.act_shortcuts = QAction("Keyboard Shortcuts Reference...", self)
        self.act_shortcuts.setShortcut(QKeySequence(get_shortcut("shortcuts_ref").sequence))
        self.act_shortcuts.triggered.connect(self._on_shortcuts_dialog)

        self.act_onboarding = QAction("Welcome & Setup Wizard...", self)
        self.act_onboarding.triggered.connect(self.show_onboarding_dialog)

        self.act_about = QAction(f"About {APP_NAME}...", self)
        self.act_about.setMenuRole(QAction.MenuRole.AboutRole)
        self.act_about.triggered.connect(self.show_about_dialog)

        self.act_diagnostics = QAction("Export Local Diagnostics Report...", self)
        self.act_diagnostics.triggered.connect(self._on_export_diagnostics)

        help_menu.addAction(self.act_about)
        help_menu.addSeparator()
        help_menu.addAction(self.act_help_center)
        help_menu.addAction(self.act_shortcuts)
        help_menu.addAction(self.act_onboarding)
        help_menu.addSeparator()
        help_menu.addAction(self.act_diagnostics)

        # Main Toolbar
        tb = QToolBar("Main Toolbar")
        tb.setMovable(False)
        tb.addAction(self.act_new)
        tb.addAction(self.act_open)
        tb.addAction(self.act_save)
        tb.addSeparator()
        tb.addAction(self.act_undo)
        tb.addAction(self.act_redo)
        tb.addSeparator()
        tb.addAction(self.act_pencil)
        tb.addAction(self.act_brush)
        tb.addAction(self.act_eraser)
        tb.addSeparator()
        tb.addAction(self.act_onion)
        tb.addAction(self.act_grid)
        tb.addAction(self.act_fit)
        tb.addAction(self.act_distraction_free)
        tb.addSeparator()
        tb.addAction(self.act_play)
        tb.addAction(self.act_export)
        tb.addAction(self.act_settings)
        self.addToolBar(tb)

    def _connect_signals(self) -> None:
        # Canvas
        self.canvas.stroke_committed.connect(self._on_stroke_committed)
        self.canvas.zoom_changed.connect(
            lambda z: self.zoom_status_label.setText(f"Zoom: {int(round(z * 100))}%")
        )

        # Inspector
        self.inspector.tool_changed.connect(self._set_tool)
        self.inspector.color_changed.connect(self._set_brush_color)
        self.inspector.brush_size_changed.connect(self._set_brush_size)
        self.inspector.brush_opacity_changed.connect(self._set_brush_opacity)
        self.inspector.brush_smoothing_changed.connect(self._set_brush_smoothing)
        self.inspector.onion_settings_changed.connect(self._update_onion_settings)
        self.inspector.help_requested.connect(self.open_help_topic)

        # Layers
        self.layer_panel.layer_selected.connect(self._on_layer_selected)
        self.layer_panel.layer_add_requested.connect(self.add_layer)
        self.layer_panel.layer_duplicate_requested.connect(self.duplicate_layer)
        self.layer_panel.layer_delete_requested.connect(self.delete_layer)
        self.layer_panel.layer_clear_requested.connect(self.clear_layer)
        self.layer_panel.layer_visibility_toggled.connect(self.set_layer_visibility)
        self.layer_panel.layer_lock_toggled.connect(self.set_layer_locked)
        self.layer_panel.layer_opacity_changed.connect(self.set_layer_opacity)
        self.layer_panel.layer_move_requested.connect(self.move_layer)

        # Timeline
        self.timeline.frame_selected.connect(self.select_frame)
        self.timeline.add_frame_requested.connect(self.add_blank_frame)
        self.timeline.duplicate_frame_requested.connect(self.duplicate_current_frame)
        self.timeline.hold_frame_requested.connect(self.hold_current_frame)
        self.timeline.delete_frame_requested.connect(self.delete_current_frame)
        self.timeline.toggle_keyframe_requested.connect(self.toggle_current_keyframe)
        self.timeline.play_toggled.connect(self.toggle_playback)
        self.timeline.prev_frame_requested.connect(self.step_prev_frame)
        self.timeline.next_frame_requested.connect(self.step_next_frame)
        self.timeline.fps_changed.connect(self.set_fps)
        self.timeline.onion_toggled.connect(self.set_onion_enabled)
        self.timeline.help_requested.connect(self.open_help_topic)

        # Story Director, Storyboard & Character Studio
        self.story_director.analysis_updated.connect(self._on_story_analysis_updated)
        self.story_director.story_approved.connect(self._on_story_approved)
        self.story_director.story_rejected.connect(self._on_story_rejected)
        self.story_director.open_model_manager_requested.connect(self._on_model_manager_dialog)
        self.storyboard_workspace.storyboard_changed.connect(self._on_storyboard_changed)
        self.storyboard_workspace.storyboard_approved.connect(self._on_storyboard_approved)
        self.character_designer.characters_changed.connect(self._on_characters_changed)
        self.character_designer.character_approved.connect(self._on_character_approved)

        # Home / Project Browser
        self.project_browser.new_project_requested.connect(self._on_new_project_dialog)
        self.project_browser.open_project_dialog_requested.connect(self._on_open_project_dialog)
        self.project_browser.open_recent_requested.connect(lambda p: self.open_project(Path(p)))
        self.project_browser.create_sample_project_requested.connect(
            self.create_guided_sample_project
        )
        self.project_browser.open_onboarding_requested.connect(self.show_onboarding_dialog)
        self.project_browser.open_help_requested.connect(self.open_help_topic)

        # Asset Library
        self.asset_library.jump_to_frame_requested.connect(self._jump_to_frame_in_editor)
        self.asset_library.jump_to_character_requested.connect(
            lambda _cid: self.workspace_tabs.setCurrentIndex(TAB_CHARACTER)
        )

        # Help Centre & Diagnostics
        self.help_center.tutorial_requested.connect(self.tutorial_banner.start_tutorial)
        self.help_center.shortcuts_requested.connect(self._on_shortcuts_dialog)
        self.diagnostics_workspace.trim_caches_requested.connect(
            lambda: self.shared_image_cache.trim_under_pressure(0.0)
        )
        self.diagnostics_workspace.unload_model_requested.connect(self._on_unload_model)
        self.diagnostics_workspace.open_help_requested.connect(self.open_help_topic)
        self.diagnostics_workspace.export_diagnostics_requested.connect(
            self._on_export_diagnostics
        )

    # --- Design System & Workspace Navigation ---

    def apply_design_system(self) -> None:
        """Apply active Dark / Light / System semantic tokens, typography scale, and vector icons."""
        self.tokens = resolve_tokens(self.config.appearance_mode, self.config.accent_color)
        qss = build_stylesheet(self.tokens, ui_scale=self.config.ui_scale)
        app = QApplication.instance()
        if isinstance(app, QApplication):
            app.setStyleSheet(qss)
        else:
            self.setStyleSheet(qss)

        self.canvas.set_surround_color(self.tokens.bg_canvas_surround)
        self.canvas.set_preview_scale(self.config.preview_scale)
        self.shared_image_cache.set_limit_mb(float(self.config.image_cache_limit_mb))
        self.timeline.apply_tokens(self.tokens)

        for btn in self._rail_buttons.values():
            icon_name = str(btn.property("iconName") or "canvas")
            btn.setIcon(studio_icon(icon_name, self.tokens.text_secondary, size=16))

    def switch_workspace_by_key(self, key: str) -> None:
        idx = WORKSPACE_KEY_TO_TAB.get(key, TAB_ANIMATE)
        self.workspace_tabs.setCurrentIndex(idx)

    def _on_workspace_tab_changed(self, idx: int) -> None:
        if idx in self._rail_buttons:
            self._rail_buttons[idx].setChecked(True)
        if idx == TAB_HOME:
            self.project_browser.refresh_recent()
        elif idx == TAB_ASSETS:
            self.asset_library.refresh()
        elif idx == TAB_HEALTH:
            self.diagnostics_workspace.refresh()

    def set_distraction_free(self, enabled: bool) -> None:
        self._distraction_free = enabled
        self.sidebar_rail.setVisible(not enabled)
        self.layer_panel.setVisible(not enabled)
        self.inspector.setVisible(not enabled)
        self.act_distraction_free.blockSignals(True)
        self.act_distraction_free.setChecked(enabled)
        self.act_distraction_free.blockSignals(False)
        if enabled:
            self.workspace_tabs.setCurrentIndex(TAB_ANIMATE)
            self.status_message_label.setText(
                "Distraction-Free Canvas active (press Cmd+\\ to restore panels)."
            )
        else:
            self.status_message_label.setText("Workspace panels restored.")

    def open_help_topic(self, topic_id: str) -> None:
        self.workspace_tabs.setCurrentIndex(TAB_HELP)
        self.help_center.open_topic(topic_id)

    def _show_error(
        self,
        exc: BaseException,
        context: str,
        fallback_code: ErrorCode = ErrorCode.VALIDATION_FAILED,
    ) -> None:
        dlg = UserFriendlyErrorDialog(
            exc=exc,
            affected_context=context,
            fallback_code=fallback_code,
            parent=self,
        )
        dlg.open_help_requested.connect(self.open_help_topic)
        dlg.exec()

    # --- Project Lifecycle & Guided Sample Project ---

    def _create_scratch_project(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory(prefix="oas_scratch_")
        project_dir = Path(self._temp_dir.name) / "Untitled_Animation"
        self.new_project(
            project_dir=project_dir,
            name="Untitled Animation",
            fps=self.config.default_fps,
            width=self.config.default_width,
            height=self.config.default_height,
            record_recent=False,
        )
        self._is_scratch_project = True

    def new_project(
        self,
        project_dir: Path,
        name: str,
        fps: int = DEFAULT_FPS,
        width: int = DEFAULT_CANVAS_WIDTH,
        height: int = DEFAULT_CANVAS_HEIGHT,
        record_recent: bool = True,
    ) -> StudioProject:
        self.stop_playback()
        project = ProjectManager.create_project(
            project_dir=project_dir,
            name=name,
            fps=fps,
            width=width,
            height=height,
        )
        self._is_scratch_project = False
        if record_recent:
            self.config.record_recent_project(project.root_dir)
            self._persist_config()
        self._load_project_into_workspace(project)
        self.workspace_tabs.setCurrentIndex(TAB_ANIMATE)
        self.status_message_label.setText(f"Created project '{name}'")
        return project

    def open_project(self, project_dir: Path, record_recent: bool = True) -> StudioProject:
        self.stop_playback()
        pdir = Path(project_dir).resolve()
        integrity = ProjectIntegrityValidator.validate_project_dir(pdir)
        if not integrity.passed:
            raise StudioError(
                "; ".join(integrity.errors),
                error_code=ErrorCode.PROJECT_LOAD_FAILED,
                component="storage.integrity",
            )
        project = ProjectManager.open_project(pdir)
        self._is_scratch_project = False
        if record_recent:
            self.config.record_recent_project(project.root_dir)
            self._persist_config()
        self._load_project_into_workspace(project)
        self.workspace_tabs.setCurrentIndex(TAB_ANIMATE)
        if integrity.recovery_lock_detected:
            self.status_message_label.setText(
                f"Opened '{project.manifest.name}' — recovery checkpoint available in File menu."
            )
        else:
            self.status_message_label.setText(f"Opened project '{project.manifest.name}'")
        return project

    def create_guided_sample_project(self, target_parent: Path | None = None) -> StudioProject:
        """Create a complete, editable Boy & Red Ball sample project ready to play and customize."""
        parent = target_parent or Path(self.config.default_projects_dir)
        parent.mkdir(parents=True, exist_ok=True)
        proj_dir = parent / "Boy_and_Red_Ball_Sample"
        suffix = 2
        while (proj_dir / "project.json").exists():
            proj_dir = parent / f"Boy_and_Red_Ball_Sample_{suffix}"
            suffix += 1

        proj = self.new_project(
            project_dir=proj_dir,
            name="Boy and Red Ball (Sample)",
            fps=12,
            width=1280,
            height=720,
        )
        analysis = build_offline_heuristic_story_analysis(EXAMPLE_BOY_AND_BALL_STORY)
        analysis.approved = True
        analysis.storyboard_approved = True
        proj.story_analysis = analysis

        profile = CharacterEngine.create_profile_from_summary(analysis.characters[0])
        profile.approved = True
        proj.characters[profile.id] = profile

        self._load_project_into_workspace(proj)
        self.generate_scene_keyframes()
        ProjectManager.save_project(proj, operation_type="sample_project_create")
        self._refresh_all_views()
        self.status_message_label.setText(
            "Sample project ready! Explore the 9 editable keyframes or press Play."
        )
        return proj

    def save_project(self) -> None:
        if self.project is None:
            return
        try:
            ProjectManager.save_project(self.project)
            if not self._is_scratch_project:
                self.config.record_recent_project(self.project.root_dir)
                self._persist_config()
            self._update_window_title()
            self.status_message_label.setText(f"Saved '{self.project.manifest.name}'")
        except StudioError as exc:
            self._show_error(exc, "Saving active project", ErrorCode.PROJECT_SAVE_FAILED)

    def _load_project_into_workspace(self, project: StudioProject) -> None:
        self.project = project
        self.exposure_sheet = ExposureSheet(project)
        self.workflow = WorkflowStateMachine(
            project_id=project.manifest.id,
            initial_state=project.workflow_state,
            transitions=project.workflow_transitions,
            approvals=project.approvals,
        )
        self.history.clear()
        self.playback.current_frame = 0
        self.playback.set_fps(project.active_scene.fps)
        self.timeline.set_fps(project.active_scene.fps)

        first_drawing = self.exposure_sheet.get_drawing_at(0)
        first_drawing.ensure_default_layer()
        self._active_layer_id = first_drawing.layers[0].id

        self.story_director.set_story_analysis(project.story_analysis)
        self.storyboard_workspace.set_story_analysis(project.story_analysis)
        self.character_designer.set_project(project)
        self.asset_library.set_project(project)
        self.diagnostics_workspace.set_project(project)
        self.workflow_status_label.setText(f"Stage: {self.workflow.current_state.value}")

        self.canvas.invalidate_cache()
        self._refresh_all_views()
        QTimer.singleShot(0, self.canvas.fit_to_view)

    def _on_new_project_dialog(self) -> None:
        dlg = NewProjectDialog(self.config, self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            project_dir, name, fps, width, height = dlg.result_values()
            try:
                self.new_project(project_dir, name, fps, width, height)
            except StudioError as exc:
                self._show_error(exc, f"Creating project at {project_dir}", ErrorCode.PROJECT_SAVE_FAILED)

    def _on_open_project_dialog(self) -> None:
        folder = QFileDialog.getExistingDirectory(
            self, "Open Project Folder", self.config.default_projects_dir
        )
        if folder:
            try:
                self.open_project(Path(folder))
            except StudioError as exc:
                self._show_error(exc, f"Opening project folder {folder}", ErrorCode.PROJECT_LOAD_FAILED)

    def _on_save_as_dialog(self) -> None:
        if self.project is None:
            return
        folder = QFileDialog.getExistingDirectory(
            self, "Select New Parent Folder", self.config.default_projects_dir
        )
        if folder:
            try:
                new_dir = Path(folder) / self.project.manifest.name.replace(" ", "_")
                self.project = ProjectManager.save_project_as(self.project, new_dir)
                self._is_scratch_project = False
                self.config.record_recent_project(new_dir)
                self._persist_config()
                self.exposure_sheet = ExposureSheet(self.project)
                self._update_window_title()
                self.status_message_label.setText(f"Saved project copy to {new_dir}")
            except StudioError as exc:
                self._show_error(exc, "Save As copy", ErrorCode.PROJECT_SAVE_FAILED)

    def _on_export_dialog(self) -> None:
        if self.project is None:
            return
        self.stop_playback()
        dlg = ExportDialog(
            project=self.project,
            ffmpeg_path=self.config.resolve_ffmpeg(),
            parent=self,
        )
        dlg.exec()

    def _on_settings_dialog(self) -> None:
        dlg = SettingsDialog(self.config, parent=self)
        dlg.settings_applied.connect(self._on_settings_applied)
        dlg.exec()

    def _on_settings_applied(self, _cfg: AppConfig) -> None:
        self._persist_config()
        self.apply_design_system()
        self._configure_autosave_timer()
        self.status_message_label.setText("Applied updated preferences.")

    def _on_shortcuts_dialog(self) -> None:
        dlg = ShortcutsDialog(parent=self)
        dlg.exec()

    def show_onboarding_dialog(self) -> None:
        dlg = OnboardingDialog(self.config, self.model_manager, parent=self)
        dlg.create_project_requested.connect(self._on_new_project_dialog)
        dlg.open_project_requested.connect(self._on_open_project_dialog)
        dlg.start_sample_project.connect(self.create_guided_sample_project)
        dlg.open_model_manager.connect(self._on_model_manager_dialog)
        dlg.start_tutorial.connect(self.tutorial_banner.start_tutorial)
        dlg.exec()
        self._persist_config()

    def show_about_dialog(self) -> None:
        dlg = AboutDialog(model_manager=self.model_manager, parent=self)
        dlg.open_docs_requested.connect(self.open_help_topic)
        dlg.exec()

    def _persist_config(self) -> None:
        try:
            self.config.save(self.config_path)
        except OSError as exc:
            logger.warning("Could not persist user preferences to %s: %s", self.config_path, exc)

    # --- Story, Storyboard, Character & Model Handlers ---

    def _on_model_manager_dialog(self) -> None:
        dlg = ModelManagerDialog(self.model_manager, parent=self)
        dlg.exec()

    def _on_unload_model(self) -> None:
        try:
            freed = self.model_manager.resource_manager.unload_active()
            self.status_message_label.setText(
                f"Unloaded local AI model (measured RSS delta {freed:+.1f} MB)."
            )
        except StudioError as exc:
            self._show_error(exc, "Unloading active AI model", ErrorCode.MODEL_INFERENCE_FAILED)

    def _on_characters_changed(self) -> None:
        self.asset_library.refresh()
        self._update_window_title()

    def _jump_to_frame_in_editor(self, frame_idx: int) -> None:
        self.workspace_tabs.setCurrentIndex(TAB_ANIMATE)
        self.select_frame(frame_idx)

    def _sync_workflow_to_project(self) -> None:
        if self.project is None or self.workflow is None:
            return
        self.project.workflow_state = self.workflow.current_state
        self.project.workflow_transitions = list(self.workflow.transitions)
        self.project.approvals = list(self.workflow.approvals)
        self.project.mark_dirty()
        self.workflow_status_label.setText(f"Stage: {self.workflow.current_state.value}")
        self._update_window_title()

    def _on_story_analysis_updated(self, analysis: StoryAnalysis) -> None:
        if self.project is None or self.workflow is None:
            return
        self.project.story_analysis = analysis
        if self.workflow.current_state == WorkflowState.PROJECT_CREATED:
            self.workflow.transition(WorkflowState.STORY_INPUT, input_summary=analysis.title)
        if self.workflow.current_state == WorkflowState.STORY_INPUT:
            self.workflow.transition(WorkflowState.STORY_ANALYSIS, input_summary=analysis.title)
        if self.workflow.current_state == WorkflowState.STORY_ANALYSIS:
            self.workflow.transition(
                WorkflowState.STORY_APPROVAL,
                output_ref=analysis.id,
                approval_status=ApprovalStatus.PENDING,
            )
        self.storyboard_workspace.set_story_analysis(analysis)
        self._sync_workflow_to_project()
        self.status_message_label.setText("Story analyzed and awaiting approval.")

    def _on_story_approved(self, analysis: StoryAnalysis) -> None:
        if self.project is None or self.workflow is None:
            return
        self.project.story_analysis = analysis
        self.workflow.record_approval(
            stage="story",
            target_id=analysis.id,
            status=ApprovalStatus.APPROVED,
            notes="Approved in Story Director",
        )
        if self.workflow.current_state == WorkflowState.STORY_APPROVAL:
            self.workflow.transition(
                WorkflowState.SCENE_BREAKDOWN,
                output_ref=analysis.id,
                approval_status=ApprovalStatus.APPROVED,
            )
        if self.workflow.current_state == WorkflowState.SCENE_BREAKDOWN:
            self.workflow.transition(
                WorkflowState.STORYBOARD_GENERATION,
                output_ref=analysis.id,
                approval_status=ApprovalStatus.APPROVED,
            )
        if self.workflow.current_state == WorkflowState.STORYBOARD_GENERATION:
            self.workflow.transition(
                WorkflowState.STORYBOARD_APPROVAL,
                output_ref=analysis.id,
                approval_status=ApprovalStatus.PENDING,
            )
        self.storyboard_workspace.set_story_analysis(analysis)
        self._sync_workflow_to_project()
        self.status_message_label.setText("Story approved! Storyboard workspace unlocked.")

    def _on_story_rejected(self, reason: str) -> None:
        if self.project is None or self.workflow is None or self.project.story_analysis is None:
            return
        self.workflow.record_approval(
            stage="story",
            target_id=self.project.story_analysis.id,
            status=ApprovalStatus.REJECTED,
            notes=reason,
        )
        if self.workflow.current_state == WorkflowState.STORY_APPROVAL:
            self.workflow.transition(
                WorkflowState.STORY_INPUT,
                approval_status=ApprovalStatus.REJECTED,
            )
        self.storyboard_workspace.set_story_analysis(self.project.story_analysis)
        self._sync_workflow_to_project()
        self.status_message_label.setText("Story returned for revision.")

    def _on_storyboard_changed(self, analysis: StoryAnalysis) -> None:
        if self.project is None:
            return
        self.project.story_analysis = analysis
        self.project.mark_dirty()
        self._update_window_title()

    def _on_storyboard_approved(self, analysis: StoryAnalysis) -> None:
        if self.project is None or self.workflow is None:
            return
        self.project.story_analysis = analysis
        self.workflow.record_approval(
            stage="storyboard",
            target_id=analysis.id,
            status=ApprovalStatus.APPROVED,
            notes="Approved in Storyboard workspace",
        )
        if self.workflow.current_state == WorkflowState.STORYBOARD_APPROVAL:
            self.workflow.transition(
                WorkflowState.CHARACTER_DESIGN,
                output_ref=analysis.id,
                approval_status=ApprovalStatus.APPROVED,
            )
        self._sync_workflow_to_project()
        self.status_message_label.setText("Storyboard approved! Ready for Character Studio.")

    def _on_character_approved(self, profile: CharacterProfile) -> None:
        if self.project is None or self.workflow is None:
            return
        self.workflow.record_approval(
            stage="character",
            target_id=profile.id,
            status=ApprovalStatus.APPROVED,
            notes=f"Approved character '{profile.name}'",
        )
        if self.workflow.current_state == WorkflowState.CHARACTER_DESIGN:
            self.workflow.transition(
                WorkflowState.CHARACTER_APPROVAL,
                output_ref=profile.id,
                approval_status=ApprovalStatus.APPROVED,
            )
        if self.workflow.current_state == WorkflowState.CHARACTER_APPROVAL:
            self.workflow.transition(
                WorkflowState.BACKGROUND_DESIGN,
                output_ref=profile.id,
                approval_status=ApprovalStatus.APPROVED,
            )
        self._sync_workflow_to_project()
        self.status_message_label.setText(f"Character '{profile.name}' approved!")

    def _active_character_profile(self) -> CharacterProfile | None:
        if self.project is None or not self.project.characters:
            return None
        for prof in self.project.characters.values():
            if prof.approved:
                return prof
        return next(iter(self.project.characters.values()))

    def generate_scene_keyframes(self) -> int:
        if self.project is None or self.exposure_sheet is None:
            return 0
        profile = self._active_character_profile()
        if profile is None:
            QMessageBox.information(
                self,
                "Generate Keyframes",
                "Create or import a character in Character Studio first.",
            )
            return 0
        self.stop_playback()
        plan, tracked = SceneProductionOrchestrator.plan_story_keyframes(self.project, profile)
        key_drawings = SceneProductionOrchestrator.generate_keyframes_into_project(
            self.project, profile, plan, tracked
        )
        self._last_keyframe_plan = plan
        self._last_key_drawings = key_drawings
        self._last_tracked_objects = tracked
        self.playback.current_frame = 0
        self._active_layer_id = key_drawings[0].layers[0].id
        self.canvas.invalidate_cache()
        self.workspace_tabs.setCurrentIndex(TAB_ANIMATE)
        self._refresh_all_views()
        self.workflow_status_label.setText(f"Stage: {self.project.workflow_state.value}")
        self.status_message_label.setText(
            f"Generated {len(key_drawings)} editable keyframes. Inspect/edit, then approve to generate in-betweens."
        )
        return len(key_drawings)

    def approve_and_generate_inbetweens(self) -> int:
        if self.project is None or not self._last_keyframe_plan or not self._last_key_drawings:
            QMessageBox.information(
                self,
                "Generate In-Betweens",
                "Generate keyframes first (AI -> Generate Keyframes from Character).",
            )
            return 0
        profile = self._active_character_profile()
        if profile is None:
            return 0
        self.stop_playback()
        if self.workflow is not None:
            self.workflow.record_approval(
                stage="keyframes",
                target_id=self.project.active_scene.id,
                status=ApprovalStatus.APPROVED,
                notes="Keyframes approved for in-between generation",
            )
        all_drawings = SceneProductionOrchestrator.generate_inbetweens_into_project(
            project=self.project,
            profile=profile,
            plan=self._last_keyframe_plan,
            key_drawings=self._last_key_drawings,
            tracked_objects=self._last_tracked_objects,
            keyframes_approved=True,
        )
        self.playback.current_frame = 0
        self.canvas.invalidate_cache()
        self._refresh_all_views()
        self.workflow_status_label.setText(f"Stage: {self.project.workflow_state.value}")
        self.status_message_label.setText(
            f"Generated full animated sequence ({len(self.project.active_scene.exposures)} exposures, "
            f"{len(all_drawings)} editable drawings). Press Play to preview!"
        )
        return len(self.project.active_scene.exposures)

    def validate_sequence_continuity(self) -> bool:
        if self.project is None:
            return False
        profile = self._active_character_profile()
        if profile is None:
            return False
        report = SceneProductionOrchestrator.validate_project_sequence(self.project, profile)
        if report.passed:
            self.status_message_label.setText(
                f"Continuity PASS across all {report.total_frames} frames!"
            )
        else:
            self.status_message_label.setText(
                f"Continuity found {len(report.issues)} issue(s) on frames {report.failed_frame_indices}."
            )
        return report.passed

    def save_recovery_checkpoint(self) -> None:
        if self.project is None:
            return
        meta = CheckpointManager.save_checkpoint(self.project, label="Manual Checkpoint")
        self._update_window_title()
        self.status_message_label.setText(f"Saved recovery checkpoint {meta.id}")

    def restore_latest_checkpoint(self) -> None:
        if self.project is None:
            return
        checkpoints = CheckpointManager.list_checkpoints(self.project.root_dir)
        if not checkpoints:
            QMessageBox.information(
                self, "Restore Checkpoint", "No checkpoints found for this project."
            )
            return
        reply = QMessageBox.question(
            self,
            "Confirm Checkpoint Restore",
            f"Restore checkpoint '{checkpoints[0].label}' ({checkpoints[0].created_at[:19]})?\n"
            "Any unsaved changes since that checkpoint will be replaced.",
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            restored = CheckpointManager.restore_checkpoint(
                self.project.root_dir, checkpoints[0].id
            )
            self._load_project_into_workspace(restored)
            self.status_message_label.setText(f"Restored checkpoint {checkpoints[0].id}")
        except StudioError as exc:
            self._show_error(exc, "Restoring checkpoint", ErrorCode.CHECKPOINT_RESTORE_FAILED)

    def _on_export_diagnostics(self) -> None:
        default_path = str(Path.home() / "ajuobaa_diagnostics.json")
        out, _ = QFileDialog.getSaveFileName(
            self, "Export Local Diagnostics Report", default_path, "JSON (*.json)"
        )
        if out:
            export_diagnostic_report(
                Path(out), project=self.project, model_manager=self.model_manager
            )
            self.status_message_label.setText(f"Exported privacy-safe diagnostics to {out}")

    # --- Drawing & Undo/Redo ---

    def _current_drawing(self):
        if self.exposure_sheet is None:
            return None
        return self.exposure_sheet.get_drawing_at(self.playback.current_frame)

    def _on_stroke_committed(self, stroke: StrokeData) -> None:
        if self.project is None or self.exposure_sheet is None:
            return
        drawing = self._current_drawing()
        if drawing is None:
            return
        drawing.ensure_default_layer()

        layer = next(
            (l for l in drawing.layers if l.id == self._active_layer_id),
            drawing.layers[0],
        )
        if layer.locked:
            self.status_message_label.setText(
                f"Layer '{layer.name}' is locked. Click 'Locked' in Layers panel to unlock."
            )
            return

        cmd = AddStrokeCommand(
            project=self.project,
            drawing_id=drawing.id,
            layer_id=layer.id,
            stroke=stroke,
        )
        self.history.push_and_execute(cmd)
        self._refresh_all_views()

    def undo(self) -> None:
        cmd = self.history.undo()
        if cmd is not None:
            self.status_message_label.setText(f"Undo: {cmd.description}")
            self._refresh_all_views()

    def redo(self) -> None:
        cmd = self.history.redo()
        if cmd is not None:
            self.status_message_label.setText(f"Redo: {cmd.description}")
            self._refresh_all_views()

    # --- Tool & View Controls ---

    def _set_tool(self, tool: ToolType) -> None:
        self.canvas.tool = tool
        self.inspector.set_tool(tool)
        self.inspector.show_context("draw")

    def _set_brush_color(self, hex_color: str) -> None:
        self.canvas.brush_color = hex_color

    def _set_brush_size(self, size: float) -> None:
        self.canvas.brush_size = size

    def _set_brush_opacity(self, opacity: float) -> None:
        self.canvas.brush_opacity = opacity

    def _set_brush_smoothing(self, smoothing: float) -> None:
        self.canvas.brush_smoothing = smoothing

    def _toggle_grid(self, checked: bool) -> None:
        self.canvas.show_grid = checked
        self.canvas.update()

    def set_onion_enabled(self, enabled: bool) -> None:
        self.onion_settings.enabled = enabled
        self.act_onion.blockSignals(True)
        self.act_onion.setChecked(enabled)
        self.act_onion.blockSignals(False)
        self.timeline.set_onion_checked(enabled)
        self._refresh_canvas_only()

    def _update_onion_settings(self, prev_n: int, next_n: int, opacity: float) -> None:
        self.onion_settings.prev_frames = prev_n
        self.onion_settings.next_frames = next_n
        self.onion_settings.base_opacity = opacity
        self._refresh_canvas_only()

    # --- Layer Operations ---

    def _on_layer_selected(self, layer_id: str) -> None:
        self._active_layer_id = layer_id
        self.canvas.set_active_layer_id(layer_id)

    def add_layer(self) -> None:
        drawing = self._current_drawing()
        if drawing is None or self.project is None:
            return
        layer = LayerEngine.add_layer(drawing)
        self._active_layer_id = layer.id
        self.project.mark_drawing_dirty(drawing.id)
        self._refresh_all_views()

    def duplicate_layer(self, layer_id: str) -> None:
        drawing = self._current_drawing()
        if drawing is None or self.project is None:
            return
        cloned = LayerEngine.duplicate_layer(drawing, layer_id)
        self._active_layer_id = cloned.id
        self.project.mark_drawing_dirty(drawing.id)
        self._refresh_all_views()

    def delete_layer(self, layer_id: str) -> None:
        drawing = self._current_drawing()
        if drawing is None or self.project is None:
            return
        try:
            LayerEngine.delete_layer(drawing, layer_id)
        except StudioError as exc:
            self.status_message_label.setText(str(exc))
            return
        self._active_layer_id = drawing.layers[0].id
        self.project.mark_drawing_dirty(drawing.id)
        self._refresh_all_views()

    def clear_layer(self, layer_id: str) -> None:
        drawing = self._current_drawing()
        if drawing is None or self.project is None:
            return
        cmd = ClearLayerCommand(
            project=self.project,
            drawing_id=drawing.id,
            layer_id=layer_id,
        )
        self.history.push_and_execute(cmd)
        self._refresh_all_views()

    def set_layer_visibility(self, layer_id: str, visible: bool) -> None:
        drawing = self._current_drawing()
        if drawing is None or self.project is None:
            return
        layer = LayerEngine.get_layer(drawing, layer_id)
        layer.visible = visible
        self.project.mark_drawing_dirty(drawing.id)
        self._refresh_canvas_only()
        self._update_window_title()

    def set_layer_locked(self, layer_id: str, locked: bool) -> None:
        drawing = self._current_drawing()
        if drawing is None or self.project is None:
            return
        layer = LayerEngine.get_layer(drawing, layer_id)
        layer.locked = locked
        self.project.mark_drawing_dirty(drawing.id)
        self.layer_panel.set_drawing(drawing, self._active_layer_id)
        self._update_window_title()

    def set_layer_opacity(self, layer_id: str, opacity: float) -> None:
        drawing = self._current_drawing()
        if drawing is None or self.project is None:
            return
        layer = LayerEngine.get_layer(drawing, layer_id)
        layer.opacity = opacity
        self.project.mark_drawing_dirty(drawing.id)
        self._refresh_canvas_only()
        self._update_window_title()

    def move_layer(self, layer_id: str, delta: int) -> None:
        drawing = self._current_drawing()
        if drawing is None or self.project is None:
            return
        idx = next((i for i, l in enumerate(drawing.layers) if l.id == layer_id), None)
        if idx is None:
            return
        LayerEngine.move_layer(drawing, layer_id, idx + delta)
        self.project.mark_drawing_dirty(drawing.id)
        self._refresh_all_views()

    # --- Timeline & Playback ---

    def select_frame(self, frame_index: int) -> None:
        if self.exposure_sheet is None:
            return
        clamped = max(0, min(self.exposure_sheet.frame_count - 1, frame_index))
        self.playback.current_frame = clamped
        drawing = self.exposure_sheet.get_drawing_at(clamped)
        drawing.ensure_default_layer()
        if not any(l.id == self._active_layer_id for l in drawing.layers):
            self._active_layer_id = drawing.layers[0].id
        self._refresh_all_views()

    def add_blank_frame(self) -> None:
        if self.exposure_sheet is None:
            return
        self.stop_playback()
        new_idx, drawing = self.exposure_sheet.add_blank_frame(
            after_index=self.playback.current_frame
        )
        self.playback.current_frame = new_idx
        self._active_layer_id = drawing.layers[0].id
        self._refresh_all_views()
        self.status_message_label.setText(f"Inserted blank Frame {new_idx + 1}.")

    def duplicate_current_frame(self) -> None:
        if self.exposure_sheet is None:
            return
        self.stop_playback()
        new_idx, drawing = self.exposure_sheet.duplicate_frame(
            self.playback.current_frame
        )
        self.playback.current_frame = new_idx
        self._active_layer_id = drawing.layers[0].id
        self._refresh_all_views()
        self.status_message_label.setText(f"Duplicated drawing onto Frame {new_idx + 1}.")

    def hold_current_frame(self) -> None:
        if self.exposure_sheet is None:
            return
        self.stop_playback()
        new_idx = self.exposure_sheet.hold_frame(self.playback.current_frame)
        self.playback.current_frame = new_idx
        self._refresh_all_views()
        self.status_message_label.setText(f"Extended drawing exposure to Frame {new_idx + 1}.")

    def delete_current_frame(self) -> None:
        if self.exposure_sheet is None:
            return
        self.stop_playback()
        try:
            self.exposure_sheet.delete_frame(self.playback.current_frame)
        except StudioError as exc:
            self.status_message_label.setText(str(exc))
            return
        self.playback.current_frame = min(
            self.playback.current_frame, self.exposure_sheet.frame_count - 1
        )
        self._refresh_all_views()

    def toggle_current_keyframe(self) -> None:
        if self.exposure_sheet is None:
            return
        self.exposure_sheet.toggle_keyframe(self.playback.current_frame)
        self._refresh_all_views()

    def step_prev_frame(self) -> None:
        if self.exposure_sheet is None:
            return
        self.stop_playback()
        self.playback.step_prev(self.exposure_sheet.frame_count)
        self.select_frame(self.playback.current_frame)

    def step_next_frame(self) -> None:
        if self.exposure_sheet is None:
            return
        self.stop_playback()
        self.playback.step_next(self.exposure_sheet.frame_count)
        self.select_frame(self.playback.current_frame)

    def set_fps(self, fps: int) -> None:
        self.playback.set_fps(fps)
        if self.project is not None:
            self.project.active_scene.fps = self.playback.fps
            self.project.manifest.fps = self.playback.fps
            self.project.mark_dirty()
            self._update_window_title()
        if self._playback_timer.isActive():
            self._playback_timer.setInterval(self.playback.frame_interval_ms)

    def toggle_playback(self) -> None:
        if self.playback.is_playing:
            self.stop_playback()
        else:
            self.start_playback()

    def start_playback(self) -> None:
        if self.exposure_sheet is None or self.exposure_sheet.frame_count <= 1:
            self.timeline.set_playing(False)
            self.act_play.setChecked(False)
            return
        self.playback.is_playing = True
        self.timeline.set_playing(True)
        self.act_play.setChecked(True)
        self._playback_timer.start(self.playback.frame_interval_ms)
        self._refresh_canvas_only()

    def stop_playback(self) -> None:
        self.playback.is_playing = False
        self._playback_timer.stop()
        self.timeline.set_playing(False)
        self.act_play.setChecked(False)
        self._refresh_canvas_only()

    def _on_playback_tick(self) -> None:
        if self.exposure_sheet is None:
            self.stop_playback()
            return
        self.playback.step_next(self.exposure_sheet.frame_count)
        self._refresh_all_views()

    # --- UI Sync, Autosave & Memory Pressure Telemetry ---

    def _configure_autosave_timer(self) -> None:
        if self.config.autosave_enabled:
            self._autosave_timer.start(max(10, self.config.autosave_interval_seconds) * 1000)
        else:
            self._autosave_timer.stop()

    def _on_autosave_tick(self) -> None:
        if (
            self.project is None
            or not self.project.is_dirty
            or self._is_scratch_project
            or self.playback.is_playing
        ):
            return
        try:
            ProjectManager.save_project(self.project, operation_type="autosave")
            self._update_window_title()
            self.status_message_label.setText(
                f"Autosaved '{self.project.manifest.name}'"
            )
        except StudioError as exc:
            logger.warning("Background autosave skipped due to error: %s", exc)
            self.save_state_badge.setText("Save Failed")
            self.save_state_badge.setProperty("badgeRole", "error")

    def _refresh_canvas_only(self) -> None:
        if self.exposure_sheet is None:
            return
        drawing = self._current_drawing()
        ghosts = (
            []
            if self.playback.is_playing
            else resolve_onion_ghosts(
                self.exposure_sheet,
                self.playback.current_frame,
                self.onion_settings,
            )
        )
        self.canvas.set_drawing(drawing, self._active_layer_id, ghosts)

    def _refresh_all_views(self) -> None:
        if self.project is None or self.exposure_sheet is None:
            return
        drawing = self._current_drawing()
        self._refresh_canvas_only()
        self.layer_panel.set_drawing(drawing, self._active_layer_id)
        self.timeline.refresh_exposures(
            self.exposure_sheet.exposures, self.playback.current_frame
        )
        self.inspector.update_drawing_info(drawing, self.playback.current_frame)
        self.act_undo.setEnabled(self.history.can_undo)
        self.act_redo.setEnabled(self.history.can_redo)
        self._update_window_title()

    def _update_window_title(self) -> None:
        if self.project is None:
            self.setWindowTitle(APP_NAME)
            return
        dirty = " *" if self.project.is_dirty else ""
        self.setWindowTitle(f"{self.project.manifest.name}{dirty} — {APP_NAME}")

        scene = self.project.active_scene
        frame_num = self.playback.current_frame + 1
        total_f = len(scene.exposures)
        drw_name = self._current_drawing().name if self._current_drawing() else "Drawing"
        self.breadcrumb_label.setText(
            f"{self.project.manifest.name}  ▸  {scene.name}  ▸  "
            f"Frame {frame_num}/{total_f} ({drw_name})"
        )

        if self.project.is_dirty:
            self.save_state_badge.setText("Unsaved Changes")
            self.save_state_badge.setProperty("badgeRole", "warning")
        else:
            self.save_state_badge.setText("Saved")
            self.save_state_badge.setProperty("badgeRole", "success")
        st = self.save_state_badge.style()
        if st is not None:
            st.unpolish(self.save_state_badge)
            st.polish(self.save_state_badge)

    def _on_system_monitor_tick(self) -> None:
        try:
            rm = self.model_manager.resource_manager
            snap = rm.memory_snapshot(float(self.config.memory_warning_mb))
            cstats = self.shared_image_cache.stats()
            self.memory_status_label.setText(
                f"RAM: {snap.process_rss_mb:.0f} MB (Cache {cstats.total_bytes_mb:.0f} MB)"
            )

            # Unload idle neural model after configured idle period
            if rm.unload_if_idle(float(self.config.model_idle_unload_seconds)):
                self.status_message_label.setText(
                    "Unloaded idle local AI model to preserve unified memory."
                )

            # Respond to unified memory pressure automatically
            if snap.under_pressure and cstats.entries > 2:
                self.shared_image_cache.trim_under_pressure(retain_ratio=0.25)
                rm.unload_if_idle(5.0)
        except psutil.Error as exc:
            logger.debug("Memory telemetry tick skipped: %s", exc)

    def closeEvent(self, event) -> None:
        self.stop_playback()
        self._status_timer.stop()
        self._autosave_timer.stop()
        self.model_manager.unload_current()
        self.shared_image_cache.clear()
        if self._temp_dir is not None:
            self._temp_dir.cleanup()
        super().closeEvent(event)
