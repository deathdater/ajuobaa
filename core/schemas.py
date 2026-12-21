"""Pydantic data contracts for projects, scenes, drawings, layers, strokes, and exports."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from core.constants import (
    DEFAULT_BACKGROUND_COLOR,
    DEFAULT_BRUSH_COLOR,
    DEFAULT_BRUSH_OPACITY,
    DEFAULT_BRUSH_SIZE,
    DEFAULT_CANVAS_HEIGHT,
    DEFAULT_CANVAS_WIDTH,
    DEFAULT_FPS,
    PROJECT_FORMAT_VERSION,
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:12]}"


class ToolType(str, Enum):
    PENCIL = "pencil"
    BRUSH = "brush"
    ERASER = "eraser"


class LayerType(str, Enum):
    SKETCH = "sketch"
    CONSTRUCTION = "construction"
    OUTLINE = "outline"
    FACE = "face"
    HAIR = "hair"
    CLOTHING = "clothing"
    OBJECTS = "objects"
    BACKGROUND = "background"
    COLOR = "color"
    SHADOWS = "shadows"
    EFFECTS = "effects"


class ExportFormat(str, Enum):
    PNG_SEQUENCE = "png_sequence"
    GIF = "gif"
    MP4 = "mp4"


class StrokePoint(BaseModel):
    """Single sampled input point along a hand-drawn stroke."""

    x: float
    y: float
    pressure: float = Field(default=1.0, ge=0.05, le=1.0)


class StrokeData(BaseModel):
    """Editable vector-style stroke preserving original input points."""

    id: str = Field(default_factory=lambda: new_id("stk"))
    tool: ToolType = ToolType.PENCIL
    points: list[StrokePoint] = Field(default_factory=list)
    color: str = DEFAULT_BRUSH_COLOR
    size: float = Field(default=DEFAULT_BRUSH_SIZE, gt=0.0, le=200.0)
    opacity: float = Field(default=DEFAULT_BRUSH_OPACITY, ge=0.0, le=1.0)
    smoothing: float = Field(default=0.5, ge=0.0, le=1.0)
    visible: bool = True


class LayerData(BaseModel):
    """Single editable layer inside a drawing."""

    id: str = Field(default_factory=lambda: new_id("lyr"))
    name: str = "Layer 1"
    layer_type: LayerType = LayerType.OUTLINE
    visible: bool = True
    opacity: float = Field(default=1.0, ge=0.0, le=1.0)
    locked: bool = False
    strokes: list[StrokeData] = Field(default_factory=list)


class DrawingData(BaseModel):
    """Complete editable drawing stored on disk as JSON."""

    id: str = Field(default_factory=lambda: new_id("drw"))
    scene_id: str = "scene_001"
    name: str = "Drawing"
    width: int = Field(default=DEFAULT_CANVAS_WIDTH, gt=0)
    height: int = Field(default=DEFAULT_CANVAS_HEIGHT, gt=0)
    background_color: str = DEFAULT_BACKGROUND_COLOR
    version: int = Field(default=1, ge=1)
    layers: list[LayerData] = Field(default_factory=list)
    pose_metadata: dict[str, Any] = Field(default_factory=dict)
    character_refs: list[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)

    def ensure_default_layer(self) -> LayerData:
        if not self.layers:
            layer = LayerData(name="Ink", layer_type=LayerType.OUTLINE)
            self.layers.append(layer)
        return self.layers[0]


class ExposureEntry(BaseModel):
    """Maps a timeline frame slot to a drawing ID (supporting 1s, 2s, 3s, holds)."""

    frame_index: int = Field(ge=0)
    drawing_id: str
    is_keyframe: bool = True
    label: str = ""


class SceneData(BaseModel):
    """Scene metadata and ordered timeline exposures."""

    id: str = "scene_001"
    name: str = "Scene 1"
    scene_number: int = Field(default=1, ge=1)
    fps: int = Field(default=DEFAULT_FPS, ge=1, le=60)
    width: int = Field(default=DEFAULT_CANVAS_WIDTH, gt=0)
    height: int = Field(default=DEFAULT_CANVAS_HEIGHT, gt=0)
    exposures: list[ExposureEntry] = Field(default_factory=list)


class ProjectManifest(BaseModel):
    """Top-level manifest persisted to project.json."""

    id: str = Field(default_factory=lambda: new_id("prj"))
    name: str
    format_version: str = PROJECT_FORMAT_VERSION
    fps: int = Field(default=DEFAULT_FPS, ge=1, le=60)
    width: int = Field(default=DEFAULT_CANVAS_WIDTH, gt=0)
    height: int = Field(default=DEFAULT_CANVAS_HEIGHT, gt=0)
    active_scene_id: str = "scene_001"
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)


class ExportSettings(BaseModel):
    """Validated export configuration for PNG sequence, GIF, or MP4."""

    format: ExportFormat
    output_path: str
    fps: int = Field(default=DEFAULT_FPS, ge=1, le=60)
    width: int = Field(default=DEFAULT_CANVAS_WIDTH, gt=0)
    height: int = Field(default=DEFAULT_CANVAS_HEIGHT, gt=0)
    crf: int = Field(default=18, ge=0, le=51)
    start_frame: int = Field(default=0, ge=0)
    end_frame: int | None = None


# --- Phase 2: Workflow, Story, Scene, Storyboard, and Model Schemas ---


class WorkflowState(str, Enum):
    PROJECT_CREATED = "PROJECT_CREATED"
    STORY_INPUT = "STORY_INPUT"
    STORY_ANALYSIS = "STORY_ANALYSIS"
    STORY_APPROVAL = "STORY_APPROVAL"
    SCENE_BREAKDOWN = "SCENE_BREAKDOWN"
    STORYBOARD_GENERATION = "STORYBOARD_GENERATION"
    STORYBOARD_APPROVAL = "STORYBOARD_APPROVAL"
    CHARACTER_DESIGN = "CHARACTER_DESIGN"
    CHARACTER_APPROVAL = "CHARACTER_APPROVAL"
    BACKGROUND_DESIGN = "BACKGROUND_DESIGN"
    BACKGROUND_APPROVAL = "BACKGROUND_APPROVAL"
    ANIMATION_PLANNING = "ANIMATION_PLANNING"
    KEYFRAME_GENERATION = "KEYFRAME_GENERATION"
    KEYFRAME_APPROVAL = "KEYFRAME_APPROVAL"
    IN_BETWEEN_GENERATION = "IN_BETWEEN_GENERATION"
    FRAME_VALIDATION = "FRAME_VALIDATION"
    SCENE_PREVIEW = "SCENE_PREVIEW"
    SCENE_APPROVAL = "SCENE_APPROVAL"
    FINAL_RENDER = "FINAL_RENDER"
    PROJECT_COMPLETE = "PROJECT_COMPLETE"


class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class ShotType(str, Enum):
    WIDE = "wide"
    MEDIUM = "medium"
    CLOSE_UP = "close_up"
    EXTREME_CLOSE_UP = "extreme_close_up"
    OVER_THE_SHOULDER = "over_the_shoulder"
    TRACKING = "tracking"
    STATIC = "static"


class CameraMovement(str, Enum):
    STATIC = "static"
    PAN = "pan"
    ZOOM = "zoom"
    TRACKING = "tracking"
    TILT = "tilt"


class CharacterSummary(BaseModel):
    id: str = Field(default_factory=lambda: new_id("chr"))
    name: str
    age_category: str = "unspecified"
    description: str = ""
    appearance: str = ""
    clothing: str = ""
    personality: str = ""
    emotional_arc: str = ""


class StoryObject(BaseModel):
    id: str = Field(default_factory=lambda: new_id("obj"))
    name: str
    description: str = ""
    color: str = ""
    initial_location: str = ""


class NarrativeBeat(BaseModel):
    beat_number: int = Field(ge=1)
    stage: str = "middle"  # beginning, middle, ending
    action: str
    emotion: str = "neutral"
    characters: list[str] = Field(default_factory=list)
    objects: list[str] = Field(default_factory=list)


class ShotPlan(BaseModel):
    id: str = Field(default_factory=lambda: new_id("sht"))
    scene_id: str = "scene_001"
    shot_number: int = Field(default=1, ge=1)
    shot_type: ShotType = ShotType.MEDIUM
    camera_position: str = "eye-level"
    camera_movement: CameraMovement = CameraMovement.STATIC
    character_placement: str = ""
    action_description: str
    emotional_tone: str = "neutral"
    duration_seconds: float = Field(default=2.0, gt=0.1, le=60.0)
    starting_pose: str = ""
    ending_pose: str = ""
    visual_elements: list[str] = Field(default_factory=list)
    background_requirements: str = ""
    transition_type: str = "cut"


class ScenePlan(BaseModel):
    id: str = Field(default_factory=lambda: new_id("scn"))
    scene_number: int = Field(default=1, ge=1)
    title: str = "Scene 1"
    location: str = ""
    time_of_day: str = "day"
    characters_present: list[str] = Field(default_factory=list)
    action_summary: str = ""
    emotional_intent: str = ""
    required_objects: list[str] = Field(default_factory=list)
    background_description: str = ""
    lighting: str = "natural"
    camera_composition: str = ""
    continuity_constraints: list[str] = Field(default_factory=list)
    shots: list[ShotPlan] = Field(default_factory=list)


class StoryAnalysis(BaseModel):
    id: str = Field(default_factory=lambda: new_id("sty"))
    raw_story: str
    title: str
    summary: str
    beginning: str = ""
    middle: str = ""
    ending: str = ""
    characters: list[CharacterSummary] = Field(default_factory=list)
    locations: list[str] = Field(default_factory=list)
    objects: list[StoryObject] = Field(default_factory=list)
    narrative_beats: list[NarrativeBeat] = Field(default_factory=list)
    scenes: list[ScenePlan] = Field(default_factory=list)
    approved: bool = False
    storyboard_approved: bool = False
    version: int = Field(default=1, ge=1)
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)


class ApprovalRecord(BaseModel):
    id: str = Field(default_factory=lambda: new_id("apr"))
    project_id: str
    stage: str  # e.g., "story", "storyboard", "character"
    target_id: str
    status: ApprovalStatus = ApprovalStatus.PENDING
    notes: str = ""
    timestamp: str = Field(default_factory=utc_now_iso)


class WorkflowTransition(BaseModel):
    id: str = Field(default_factory=lambda: new_id("trn"))
    project_id: str
    previous_state: WorkflowState | None = None
    current_state: WorkflowState
    operation_id: str = Field(default_factory=lambda: new_id("op"))
    input_summary: str = ""
    output_ref: str = ""
    validation_ok: bool = True
    approval_status: ApprovalStatus = ApprovalStatus.PENDING
    error_message: str = ""
    timestamp: str = Field(default_factory=utc_now_iso)


class ModelCatalogEntry(BaseModel):
    id: str
    repo_id: str
    name: str
    model_type: str  # "llm" or "vlm"
    quantization: str
    estimated_ram_mb: int
    estimated_disk_mb: int
    context_length: int = 4096
    license: str = "Apache-2.0"
    attribution: str = ""
    status: str = "recommended"
    optional: bool = False
    notes: str = ""


# --- Phase 3: Character Design & Identity Management Schemas ---


class CharacterProportions(BaseModel):
    """Proportion constraints preserved across drawings and scenes."""

    head_to_body_ratio: float = Field(default=5.0, ge=2.0, le=9.0)
    shoulder_width_ratio: float = Field(default=1.4, ge=0.6, le=3.0)
    arm_length_ratio: float = Field(default=1.8, ge=0.8, le=3.5)
    leg_length_ratio: float = Field(default=2.2, ge=1.0, le=4.5)
    eye_height_ratio: float = Field(default=0.5, ge=0.25, le=0.75)


class CharacterPalette(BaseModel):
    """Persistent colour palette for a character."""

    ink_color: str = "#1A1A1A"
    skin_color: str = "#F4C2A1"
    hair_color: str = "#3B2820"
    primary_clothing_color: str = "#2563EB"
    secondary_clothing_color: str = "#475569"
    accent_color: str = "#DC2626"

    def all_colors(self) -> set[str]:
        return {
            self.ink_color.upper(),
            self.skin_color.upper(),
            self.hair_color.upper(),
            self.primary_clothing_color.upper(),
            self.secondary_clothing_color.upper(),
            self.accent_color.upper(),
        }


class CharacterReferenceSheet(BaseModel):
    """Reference linking a character sheet view/expression/pose to an editable DrawingData."""

    id: str = Field(default_factory=lambda: new_id("ref"))
    character_id: str
    sheet_type: str  # "turnaround", "expression", "pose"
    variant: str  # e.g., "front", "happy", "walking"
    drawing_id: str
    created_at: str = Field(default_factory=utc_now_iso)


class CharacterProfile(BaseModel):
    """Persistent character identity profile reusable across scenes and projects."""

    id: str = Field(default_factory=lambda: new_id("chr"))
    name: str
    age_category: str = "child"
    proportions: CharacterProportions = Field(default_factory=CharacterProportions)
    head_shape: str = "round"
    facial_structure: str = "soft, expressive"
    hair: str = "short messy hair"
    eyes: str = "large expressive eyes"
    clothing: str = "t-shirt and shorts"
    accessories: list[str] = Field(default_factory=list)
    palette: CharacterPalette = Field(default_factory=CharacterPalette)
    distinguishing_features: list[str] = Field(default_factory=list)
    personality: str = "curious and energetic"
    emotional_characteristics: str = "expressive eyebrows and warm smile"
    movement_characteristics: str = "light, bouncy steps"
    drawing_style: str = "traditional hand-drawn 2D ink"
    reference_sheets: list[CharacterReferenceSheet] = Field(default_factory=list)
    approved: bool = False
    version: int = Field(default=1, ge=1)
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)


class ConsistencyReport(BaseModel):
    """Result of validating a drawing against a CharacterProfile's identity constraints."""

    character_id: str
    drawing_id: str
    passed: bool
    score: float = Field(ge=0.0, le=1.0)
    violations: list[str] = Field(default_factory=list)
    requires_new_drawing: bool = False
