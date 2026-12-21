"""Project lifecycle, atomic file persistence, and SQLite synchronization."""

from __future__ import annotations

import json
import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from sqlalchemy import delete, select

from core.constants import (
    DEFAULT_CANVAS_HEIGHT,
    DEFAULT_CANVAS_WIDTH,
    DEFAULT_FPS,
    PROJECT_DB_FILENAME,
    PROJECT_MANIFEST_FILENAME,
    PROJECT_SUBDIRS,
    SCENE_SUBDIRS,
)
from core.exceptions import ProjectError, StorageError
from core.logging import get_logger
from core.schemas import (
    ApprovalRecord,
    ApprovalStatus,
    CharacterProfile,
    DrawingData,
    ExposureEntry,
    LayerData,
    LayerType,
    ProjectManifest,
    SceneData,
    StoryAnalysis,
    WorkflowState,
    WorkflowTransition,
    utc_now_iso,
)
from storage.database import ProjectDatabase
from storage.models import (
    ApprovalDbRecord,
    CharacterDbRecord,
    DrawingRecord,
    ExposureRecord,
    OperationLogRecord,
    ProjectRecord,
    SceneRecord,
    WorkflowTransitionRecord,
)

logger = get_logger("storage.project_manager")


def atomic_write_text(path: Path, content: str) -> None:
    """Atomically write UTF-8 text via a temporary sibling file and os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.tmp.{os.getpid()}")
    try:
        tmp_path.write_text(content, encoding="utf-8")
        os.replace(tmp_path, path)
    except Exception as exc:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
        raise StorageError(f"Failed atomic write to {path}: {exc}") from exc


@dataclass
class StudioProject:
    """In-memory representation of an open Ajuobaa project."""

    root_dir: Path
    manifest: ProjectManifest
    scenes: dict[str, SceneData] = field(default_factory=dict)
    drawings: dict[str, DrawingData] = field(default_factory=dict)
    dirty_drawing_ids: set[str] = field(default_factory=set)
    is_dirty: bool = False
    story_analysis: StoryAnalysis | None = None
    workflow_state: WorkflowState = WorkflowState.PROJECT_CREATED
    workflow_transitions: list[WorkflowTransition] = field(default_factory=list)
    approvals: list[ApprovalRecord] = field(default_factory=list)
    characters: dict[str, CharacterProfile] = field(default_factory=dict)
    character_sheet_drawings: dict[str, DrawingData] = field(default_factory=dict)

    @property
    def active_scene(self) -> SceneData:
        scene = self.scenes.get(self.manifest.active_scene_id)
        if scene is None:
            raise ProjectError(
                f"Active scene '{self.manifest.active_scene_id}' not found in project."
            )
        return scene

    def get_drawing(self, drawing_id: str) -> DrawingData:
        drawing = self.drawings.get(drawing_id)
        if drawing is None:
            raise ProjectError(f"Drawing '{drawing_id}' not found in project.")
        return drawing

    def mark_drawing_dirty(self, drawing_id: str) -> None:
        if drawing_id in self.drawings:
            drawing = self.drawings[drawing_id]
            drawing.version += 1
            drawing.updated_at = utc_now_iso()
            self.dirty_drawing_ids.add(drawing_id)
            self.is_dirty = True

    def mark_dirty(self) -> None:
        self.is_dirty = True

    def drawing_file_path(self, scene_id: str, drawing_id: str) -> Path:
        return self.root_dir / "scenes" / scene_id / "drawings" / f"{drawing_id}.json"


class ProjectManager:
    """Creates, opens, saves, and validates Ajuobaa projects."""

    @staticmethod
    def _ensure_directory_structure(root_dir: Path, scene_ids: list[str]) -> None:
        root_dir.mkdir(parents=True, exist_ok=True)
        for subdir in PROJECT_SUBDIRS:
            (root_dir / subdir).mkdir(parents=True, exist_ok=True)
        for scene_id in scene_ids:
            scene_dir = root_dir / "scenes" / scene_id
            scene_dir.mkdir(parents=True, exist_ok=True)
            for sub in SCENE_SUBDIRS:
                (scene_dir / sub).mkdir(parents=True, exist_ok=True)

    @classmethod
    def create_project(
        cls,
        project_dir: Path,
        name: str,
        fps: int = DEFAULT_FPS,
        width: int = DEFAULT_CANVAS_WIDTH,
        height: int = DEFAULT_CANVAS_HEIGHT,
    ) -> StudioProject:
        """Create a new project directory with an initial scene and first drawing."""
        project_dir = Path(project_dir).resolve()
        manifest_path = project_dir / PROJECT_MANIFEST_FILENAME
        if manifest_path.exists():
            raise ProjectError(f"A project already exists at {project_dir}")

        scene_id = "scene_001"
        cls._ensure_directory_structure(project_dir, [scene_id])

        manifest = ProjectManifest(
            name=name.strip() or "Untitled Animation",
            fps=fps,
            width=width,
            height=height,
            active_scene_id=scene_id,
        )

        initial_drawing = DrawingData(
            scene_id=scene_id,
            name="Frame 1",
            width=width,
            height=height,
            layers=[
                LayerData(name="Ink", layer_type=LayerType.OUTLINE),
                LayerData(name="Sketch", layer_type=LayerType.SKETCH, opacity=0.6),
            ],
        )

        scene = SceneData(
            id=scene_id,
            name="Scene 1",
            scene_number=1,
            fps=fps,
            width=width,
            height=height,
            exposures=[
                ExposureEntry(
                    frame_index=0,
                    drawing_id=initial_drawing.id,
                    is_keyframe=True,
                    label="K1",
                )
            ],
        )

        project = StudioProject(
            root_dir=project_dir,
            manifest=manifest,
            scenes={scene_id: scene},
            drawings={initial_drawing.id: initial_drawing},
            dirty_drawing_ids={initial_drawing.id},
            is_dirty=True,
        )

        cls.save_project(project, operation_type="project_create")
        logger.info(
            "Created project '%s' at %s",
            manifest.name,
            project_dir,
            extra={"project_id": manifest.id, "status": "ok"},
        )
        return project

    @classmethod
    def save_project(
        cls,
        project: StudioProject,
        operation_type: str = "project_save",
    ) -> None:
        """Persist manifest, modified drawings, and SQLite metadata atomically."""
        project.manifest.updated_at = utc_now_iso()
        cls._ensure_directory_structure(project.root_dir, list(project.scenes.keys()))

        # 1. Persist modified (or missing) drawing JSON files atomically
        for drawing_id, drawing in project.drawings.items():
            drawing_path = project.drawing_file_path(drawing.scene_id, drawing_id)
            if drawing_id in project.dirty_drawing_ids or not drawing_path.exists():
                atomic_write_text(drawing_path, drawing.model_dump_json(indent=2))

        # 2. Persist project.json (and optional story.json + characters) atomically
        manifest_path = project.root_dir / PROJECT_MANIFEST_FILENAME
        atomic_write_text(manifest_path, project.manifest.model_dump_json(indent=2))
        if project.story_analysis is not None:
            story_path = project.root_dir / "story.json"
            atomic_write_text(story_path, project.story_analysis.model_dump_json(indent=2))

        for char_id, profile in project.characters.items():
            char_dir = project.root_dir / "characters" / char_id
            atomic_write_text(char_dir / "profile.json", profile.model_dump_json(indent=2))
            for ref in profile.reference_sheets:
                sheet_drw = project.character_sheet_drawings.get(ref.drawing_id)
                if sheet_drw is not None:
                    atomic_write_text(
                        char_dir / "sheets" / f"{sheet_drw.id}.json",
                        sheet_drw.model_dump_json(indent=2),
                    )

        # 3. Synchronize SQLite database in a single transaction
        db = ProjectDatabase(project.root_dir / PROJECT_DB_FILENAME)
        try:
            db.initialize()
            with db.session() as sess:
                sess.merge(
                    ProjectRecord(
                        id=project.manifest.id,
                        name=project.manifest.name,
                        format_version=project.manifest.format_version,
                        fps=project.manifest.fps,
                        width=project.manifest.width,
                        height=project.manifest.height,
                        active_scene_id=project.manifest.active_scene_id,
                        created_at=project.manifest.created_at,
                        updated_at=project.manifest.updated_at,
                    )
                )

                for scene in project.scenes.values():
                    sess.merge(
                        SceneRecord(
                            id=scene.id,
                            project_id=project.manifest.id,
                            name=scene.name,
                            scene_number=scene.scene_number,
                            fps=scene.fps,
                            width=scene.width,
                            height=scene.height,
                        )
                    )

                for drawing in project.drawings.values():
                    rel_path = (
                        Path("scenes")
                        / drawing.scene_id
                        / "drawings"
                        / f"{drawing.id}.json"
                    ).as_posix()
                    sess.merge(
                        DrawingRecord(
                            id=drawing.id,
                            scene_id=drawing.scene_id,
                            name=drawing.name,
                            relative_path=rel_path,
                            version=drawing.version,
                            created_at=drawing.created_at,
                            updated_at=drawing.updated_at,
                        )
                    )

                # Replace exposures per scene to stay strictly in sync with timeline order
                for scene in project.scenes.values():
                    sess.execute(
                        delete(ExposureRecord).where(
                            ExposureRecord.scene_id == scene.id
                        )
                    )
                    for idx, exp in enumerate(scene.exposures):
                        exp.frame_index = idx
                        sess.add(
                            ExposureRecord(
                                scene_id=scene.id,
                                frame_index=idx,
                                drawing_id=exp.drawing_id,
                                is_keyframe=exp.is_keyframe,
                                label=exp.label,
                            )
                        )

                for tr in project.workflow_transitions:
                    sess.merge(
                        WorkflowTransitionRecord(
                            id=tr.id,
                            project_id=project.manifest.id,
                            previous_state=tr.previous_state.value if tr.previous_state else None,
                            current_state=tr.current_state.value,
                            operation_id=tr.operation_id,
                            input_summary=tr.input_summary,
                            output_ref=tr.output_ref,
                            validation_ok=tr.validation_ok,
                            approval_status=tr.approval_status.value,
                            error_message=tr.error_message,
                            timestamp=tr.timestamp,
                        )
                    )

                for ap in project.approvals:
                    sess.merge(
                        ApprovalDbRecord(
                            id=ap.id,
                            project_id=project.manifest.id,
                            stage=ap.stage,
                            target_id=ap.target_id,
                            status=ap.status.value,
                            notes=ap.notes,
                            timestamp=ap.timestamp,
                        )
                    )

                for char_id, profile in project.characters.items():
                    rel_char_path = (Path("characters") / char_id / "profile.json").as_posix()
                    sess.merge(
                        CharacterDbRecord(
                            id=profile.id,
                            project_id=project.manifest.id,
                            name=profile.name,
                            relative_path=rel_char_path,
                            approved=profile.approved,
                            version=profile.version,
                            updated_at=profile.updated_at,
                        )
                    )

                sess.add(
                    OperationLogRecord(
                        project_id=project.manifest.id,
                        operation_type=operation_type,
                        status="ok",
                        details_json=json.dumps(
                            {
                                "scenes": len(project.scenes),
                                "drawings": len(project.drawings),
                            }
                        ),
                        created_at=utc_now_iso(),
                    )
                )
        finally:
            db.close()

        project.dirty_drawing_ids.clear()
        project.is_dirty = False
        logger.info(
            "Saved project '%s'",
            project.manifest.name,
            extra={"project_id": project.manifest.id, "status": "ok"},
        )

    @classmethod
    def open_project(cls, project_dir: Path) -> StudioProject:
        """Load an existing project from disk and validate its SQLite + drawing files."""
        project_dir = Path(project_dir).resolve()
        manifest_path = project_dir / PROJECT_MANIFEST_FILENAME
        db_path = project_dir / PROJECT_DB_FILENAME

        if not manifest_path.exists():
            raise ProjectError(f"Missing {PROJECT_MANIFEST_FILENAME} in {project_dir}")
        if not db_path.exists():
            raise ProjectError(f"Missing {PROJECT_DB_FILENAME} in {project_dir}")

        try:
            manifest = ProjectManifest.model_validate_json(
                manifest_path.read_text(encoding="utf-8")
            )
        except Exception as exc:
            raise ProjectError(f"Invalid project manifest: {exc}") from exc

        scenes: dict[str, SceneData] = {}
        drawings: dict[str, DrawingData] = {}
        transitions: list[WorkflowTransition] = []
        approvals: list[ApprovalRecord] = []
        characters: dict[str, CharacterProfile] = {}
        character_sheet_drawings: dict[str, DrawingData] = {}

        db = ProjectDatabase(db_path)
        try:
            db.initialize()
            with db.session() as sess:
                scene_rows = (
                    sess.execute(
                        select(SceneRecord)
                        .where(SceneRecord.project_id == manifest.id)
                        .order_by(SceneRecord.scene_number)
                    )
                    .scalars()
                    .all()
                )
                if not scene_rows:
                    raise ProjectError("Project database contains no scenes.")

                for s_row in scene_rows:
                    exp_rows = (
                        sess.execute(
                            select(ExposureRecord)
                            .where(ExposureRecord.scene_id == s_row.id)
                            .order_by(ExposureRecord.frame_index)
                        )
                        .scalars()
                        .all()
                    )
                    exposures = [
                        ExposureEntry(
                            frame_index=e.frame_index,
                            drawing_id=e.drawing_id,
                            is_keyframe=e.is_keyframe,
                            label=e.label,
                        )
                        for e in exp_rows
                    ]
                    scenes[s_row.id] = SceneData(
                        id=s_row.id,
                        name=s_row.name,
                        scene_number=s_row.scene_number,
                        fps=s_row.fps,
                        width=s_row.width,
                        height=s_row.height,
                        exposures=exposures,
                    )

                    drawing_rows = (
                        sess.execute(
                            select(DrawingRecord).where(
                                DrawingRecord.scene_id == s_row.id
                            )
                        )
                        .scalars()
                        .all()
                    )
                    for d_row in drawing_rows:
                        d_path = project_dir / d_row.relative_path
                        if not d_path.exists():
                            raise ProjectError(
                                f"Missing drawing file: {d_row.relative_path}"
                            )
                        drawing = DrawingData.model_validate_json(
                            d_path.read_text(encoding="utf-8")
                        )
                        drawings[drawing.id] = drawing

                tr_rows = (
                    sess.execute(
                        select(WorkflowTransitionRecord)
                        .where(WorkflowTransitionRecord.project_id == manifest.id)
                        .order_by(WorkflowTransitionRecord.timestamp)
                    )
                    .scalars()
                    .all()
                )
                for tr in tr_rows:
                    transitions.append(
                        WorkflowTransition(
                            id=tr.id,
                            project_id=tr.project_id,
                            previous_state=WorkflowState(tr.previous_state)
                            if tr.previous_state
                            else None,
                            current_state=WorkflowState(tr.current_state),
                            operation_id=tr.operation_id,
                            input_summary=tr.input_summary,
                            output_ref=tr.output_ref,
                            validation_ok=tr.validation_ok,
                            approval_status=ApprovalStatus(tr.approval_status),
                            error_message=tr.error_message,
                            timestamp=tr.timestamp,
                        )
                    )

                ap_rows = (
                    sess.execute(
                        select(ApprovalDbRecord)
                        .where(ApprovalDbRecord.project_id == manifest.id)
                        .order_by(ApprovalDbRecord.timestamp)
                    )
                    .scalars()
                    .all()
                )
                for ap in ap_rows:
                    approvals.append(
                        ApprovalRecord(
                            id=ap.id,
                            project_id=ap.project_id,
                            stage=ap.stage,
                            target_id=ap.target_id,
                            status=ApprovalStatus(ap.status),
                            notes=ap.notes,
                            timestamp=ap.timestamp,
                        )
                    )

                char_rows = (
                    sess.execute(
                        select(CharacterDbRecord).where(
                            CharacterDbRecord.project_id == manifest.id
                        )
                    )
                    .scalars()
                    .all()
                )
                for ch in char_rows:
                    ch_path = project_dir / ch.relative_path
                    if ch_path.exists():
                        profile = CharacterProfile.model_validate_json(
                            ch_path.read_text(encoding="utf-8")
                        )
                        characters[profile.id] = profile
                        sheets_dir = ch_path.parent / "sheets"
                        for ref in profile.reference_sheets:
                            sh_path = sheets_dir / f"{ref.drawing_id}.json"
                            if sh_path.exists():
                                character_sheet_drawings[ref.drawing_id] = (
                                    DrawingData.model_validate_json(
                                        sh_path.read_text(encoding="utf-8")
                                    )
                                )
        finally:
            db.close()

        story_analysis: StoryAnalysis | None = None
        story_path = project_dir / "story.json"
        if story_path.exists():
            story_analysis = StoryAnalysis.model_validate_json(
                story_path.read_text(encoding="utf-8")
            )

        current_state = (
            transitions[-1].current_state
            if transitions
            else WorkflowState.PROJECT_CREATED
        )

        project = StudioProject(
            root_dir=project_dir,
            manifest=manifest,
            scenes=scenes,
            drawings=drawings,
            dirty_drawing_ids=set(),
            is_dirty=False,
            story_analysis=story_analysis,
            workflow_state=current_state,
            workflow_transitions=transitions,
            approvals=approvals,
            characters=characters,
            character_sheet_drawings=character_sheet_drawings,
        )
        logger.info(
            "Opened project '%s' (%d scenes, %d drawings)",
            manifest.name,
            len(scenes),
            len(drawings),
            extra={"project_id": manifest.id, "status": "ok"},
        )
        return project

    @classmethod
    def save_project_as(
        cls,
        project: StudioProject,
        new_dir: Path,
        new_name: str | None = None,
    ) -> StudioProject:
        """Clone project assets into a new directory and save cleanly."""
        new_dir = Path(new_dir).resolve()
        if new_dir == project.root_dir:
            cls.save_project(project)
            return project

        if (new_dir / PROJECT_MANIFEST_FILENAME).exists():
            raise ProjectError(f"A project already exists at {new_dir}")

        if project.root_dir.exists():
            shutil.copytree(project.root_dir, new_dir, dirs_exist_ok=True)

        cloned_manifest = project.manifest.model_copy(deep=True)
        if new_name:
            cloned_manifest.name = new_name.strip() or cloned_manifest.name

        cloned = StudioProject(
            root_dir=new_dir,
            manifest=cloned_manifest,
            scenes={k: v.model_copy(deep=True) for k, v in project.scenes.items()},
            drawings={k: v.model_copy(deep=True) for k, v in project.drawings.items()},
            dirty_drawing_ids=set(project.drawings.keys()),
            is_dirty=True,
        )
        cls.save_project(cloned, operation_type="project_save_as")
        return cloned
