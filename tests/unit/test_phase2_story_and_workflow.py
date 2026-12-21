"""Unit and integration tests for Phase 2: Story Engine, JSON repair, ModelManager, and WorkflowStateMachine."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from agent.state_machine import WorkflowStateMachine
from core.exceptions import ApprovalError, ModelNotInstalledError, ValidationError, WorkflowError
from core.schemas import ApprovalStatus, WorkflowState
from inference.inference_config import InferenceConfig
from inference.model_adapters import MockLanguageModelAdapter
from inference.model_manager import ModelManager
from inference.resource_manager import ResourceManager
from intelligence.json_utils import extract_json_object
from intelligence.story_engine import (
    EXAMPLE_BOY_AND_BALL_STORY,
    StoryEngine,
    build_offline_heuristic_story_analysis,
)
from intelligence.storyboard_engine import StoryboardEngine
from storage.project_manager import ProjectManager


def _valid_boy_ball_json() -> str:
    payload = {
        "raw_story": EXAMPLE_BOY_AND_BALL_STORY,
        "title": "The Red Ball",
        "summary": "A young boy enters a room, discovers a red ball, picks it up, and smiles.",
        "beginning": "A young boy enters a room.",
        "middle": "He notices a red ball, walks towards it, bends down, and picks it up.",
        "ending": "He stands straight holding the ball and smiles.",
        "characters": [
            {
                "name": "Young Boy",
                "age_category": "child",
                "description": "Curious young boy with messy hair.",
                "appearance": "Small frame, expressive eyes",
                "clothing": "T-shirt and shorts",
                "personality": "curious and cheerful",
                "emotional_arc": "curious -> joyful",
            }
        ],
        "locations": ["Living Room"],
        "objects": [
            {
                "name": "Red Ball",
                "description": "A bright red rubber ball.",
                "color": "red",
                "initial_location": "center of the floor",
            }
        ],
        "narrative_beats": [
            {
                "beat_number": 1,
                "stage": "beginning",
                "action": "Boy enters the room",
                "emotion": "curious",
                "characters": ["Young Boy"],
                "objects": [],
            },
            {
                "beat_number": 2,
                "stage": "ending",
                "action": "Boy picks up red ball and smiles",
                "emotion": "happy",
                "characters": ["Young Boy"],
                "objects": ["Red Ball"],
            },
        ],
        "scenes": [
            {
                "scene_number": 1,
                "title": "Discovering the Red Ball",
                "location": "Living Room",
                "time_of_day": "day",
                "characters_present": ["Young Boy"],
                "action_summary": "Boy enters, spots the red ball, picks it up, and smiles.",
                "emotional_intent": "warm curiosity turning to joy",
                "required_objects": ["Red Ball"],
                "background_description": "Cozy room with wooden floor and doorway.",
                "lighting": "soft daylight",
                "camera_composition": "wide establishing into close-up",
                "continuity_constraints": ["Red ball remains on floor until picked up"],
                "shots": [
                    {
                        "shot_number": 1,
                        "shot_type": "wide",
                        "camera_position": "eye-level",
                        "camera_movement": "static",
                        "character_placement": "left doorway",
                        "action_description": "Young boy walks into the room and spots the red ball.",
                        "emotional_tone": "curious",
                        "duration_seconds": 2.5,
                        "starting_pose": "standing in doorway",
                        "ending_pose": "pausing mid-step looking down",
                        "visual_elements": ["Young Boy", "Red Ball"],
                        "background_requirements": "Room with doorway",
                        "transition_type": "cut",
                    },
                    {
                        "shot_number": 2,
                        "shot_type": "medium",
                        "camera_position": "low-angle",
                        "camera_movement": "tracking",
                        "character_placement": "center",
                        "action_description": "He walks to the ball, bends down, and picks it up.",
                        "emotional_tone": "focused",
                        "duration_seconds": 3.0,
                        "starting_pose": "walking forward",
                        "ending_pose": "standing straight holding ball",
                        "visual_elements": ["Young Boy", "Red Ball"],
                        "background_requirements": "Room floor",
                        "transition_type": "cut",
                    },
                    {
                        "shot_number": 3,
                        "shot_type": "close_up",
                        "camera_position": "eye-level",
                        "camera_movement": "static",
                        "character_placement": "center",
                        "action_description": "He holds the red ball up and smiles warmly.",
                        "emotional_tone": "happy",
                        "duration_seconds": 2.0,
                        "starting_pose": "holding ball neutral",
                        "ending_pose": "big smile",
                        "visual_elements": ["Young Boy", "Red Ball"],
                        "background_requirements": "Soft blurred room wall",
                        "transition_type": "fade",
                    },
                ],
            }
        ],
    }
    return json.dumps(payload)


def test_extract_json_strips_think_and_fences() -> None:
    raw = "<think>planning...</think>\n```json\n{\"a\": 1, \"b\": {\"c\": 2}}\n```\nextra text"
    extracted = extract_json_object(raw)
    assert json.loads(extracted) == {"a": 1, "b": {"c": 2}}


def test_story_engine_with_repair_retry() -> None:
    calls = {"count": 0}

    def responder(_sys: str, _usr: str) -> str:
        calls["count"] += 1
        if calls["count"] == 1:
            return "not valid json at all"
        return _valid_boy_ball_json()

    adapter = MockLanguageModelAdapter(responder)
    engine = StoryEngine(adapter, config=InferenceConfig(max_json_retries=2))
    analysis = engine.analyze_story(EXAMPLE_BOY_AND_BALL_STORY)

    assert calls["count"] == 2
    assert analysis.title == "The Red Ball"
    assert len(analysis.characters) == 1
    assert analysis.characters[0].name == "Young Boy"
    assert len(analysis.objects) == 1
    assert len(analysis.scenes) == 1
    assert len(analysis.scenes[0].shots) == 3


def test_story_engine_fails_cleanly_after_retries() -> None:
    adapter = MockLanguageModelAdapter(lambda _s, _u: "{broken json")
    engine = StoryEngine(adapter, config=InferenceConfig(max_json_retries=1))
    with pytest.raises(ValidationError):
        engine.analyze_story(EXAMPLE_BOY_AND_BALL_STORY)


def test_resource_manager_single_model_enforcement(tmp_path: Path) -> None:
    rm = ResourceManager()
    a1 = MockLanguageModelAdapter(lambda _s, _u: "{}", model_id="model-a")
    a2 = MockLanguageModelAdapter(lambda _s, _u: "{}", model_id="model-b")

    rm.load_adapter(a1, tmp_path)
    assert a1.is_loaded
    assert rm.active_model_id == "model-a"

    rm.load_adapter(a2, tmp_path)
    assert not a1.is_loaded
    assert a2.is_loaded
    assert rm.active_model_id == "model-b"

    rm.unload_active()
    assert not a2.is_loaded
    assert rm.active_model_id is None


def test_model_manager_catalog_and_missing_model_error(tmp_path: Path) -> None:
    mgr = ModelManager(models_dir=tmp_path / "models")
    catalog = mgr.list_catalog()
    ids = {e.id for e in catalog}
    assert "qwen3-0.6b-mlx-4bit" in ids
    assert not mgr.is_installed("qwen3-0.6b-mlx-4bit")

    with pytest.raises(ModelNotInstalledError):
        mgr.load_llm("qwen3-0.6b-mlx-4bit")


def test_storyboard_engine_and_workflow_approval_gates(tmp_path: Path) -> None:
    project = ProjectManager.create_project(tmp_path / "StoryProj", "Story Test")
    analysis = build_offline_heuristic_story_analysis(EXAMPLE_BOY_AND_BALL_STORY)
    scene_id = analysis.scenes[0].id
    initial_shots = len(analysis.scenes[0].shots)

    added = StoryboardEngine.add_shot(analysis, scene_id, action_description="Extra reaction shot")
    assert len(analysis.scenes[0].shots) == initial_shots + 1

    StoryboardEngine.reorder_shot(analysis, scene_id, added.id, 0)
    assert analysis.scenes[0].shots[0].id == added.id
    assert analysis.scenes[0].shots[0].shot_number == 1

    StoryboardEngine.delete_shot(analysis, scene_id, added.id)
    assert len(analysis.scenes[0].shots) == initial_shots

    wf = WorkflowStateMachine(project_id=project.manifest.id)
    wf.transition(WorkflowState.STORY_INPUT)
    wf.transition(WorkflowState.STORY_ANALYSIS)
    wf.transition(WorkflowState.STORY_APPROVAL)

    # Mandatory approval gate blocks advancing before story is approved
    with pytest.raises(ApprovalError):
        wf.transition(WorkflowState.SCENE_BREAKDOWN)

    # Invalid jump also blocked
    with pytest.raises(WorkflowError):
        wf.transition(WorkflowState.FINAL_RENDER)

    wf.record_approval("story", analysis.id, ApprovalStatus.APPROVED)
    wf.transition(WorkflowState.SCENE_BREAKDOWN)
    wf.transition(WorkflowState.STORYBOARD_GENERATION)
    wf.transition(WorkflowState.STORYBOARD_APPROVAL)

    # Persist story + workflow + approvals and reopen
    project.story_analysis = analysis
    project.workflow_state = wf.current_state
    project.workflow_transitions = wf.transitions
    project.approvals = wf.approvals
    ProjectManager.save_project(project)

    reopened = ProjectManager.open_project(tmp_path / "StoryProj")
    assert reopened.story_analysis is not None
    assert reopened.story_analysis.title == analysis.title
    assert reopened.workflow_state == WorkflowState.STORYBOARD_APPROVAL
    assert len(reopened.workflow_transitions) == 6
    assert len(reopened.approvals) == 1
    assert reopened.approvals[0].status == ApprovalStatus.APPROVED
