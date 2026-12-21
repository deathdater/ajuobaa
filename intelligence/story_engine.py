"""Story Engine: transforms natural-language stories into validated scenes, characters, and shots."""

from __future__ import annotations

import re

from core.exceptions import ValidationError
from core.schemas import (
    CameraMovement,
    CharacterSummary,
    NarrativeBeat,
    ScenePlan,
    ShotPlan,
    ShotType,
    StoryAnalysis,
    StoryObject,
)
from inference.inference_config import InferenceConfig
from inference.model_adapters import LanguageModelAdapter
from intelligence.json_utils import generate_validated_json

EXAMPLE_BOY_AND_BALL_STORY = (
    "A young boy enters a room. He notices a red ball on the floor. "
    "He walks towards it, bends down, picks it up, stands straight, and smiles."
)

STORY_ANALYSIS_SYSTEM_PROMPT = """You are an expert traditional 2D animation director and story analyst.
Convert the user's story into a structured animation production plan.
Return ONLY a single valid JSON object with this exact structure (no markdown, no extra commentary):
{
  "raw_story": "<original story text>",
  "title": "<short title>",
  "summary": "<1-2 sentence summary>",
  "beginning": "<beginning beat>",
  "middle": "<middle beat>",
  "ending": "<ending beat>",
  "characters": [
    {
      "name": "<name>",
      "age_category": "<child|teen|adult|elder|unspecified>",
      "description": "<brief character description>",
      "appearance": "<visual traits>",
      "clothing": "<clothing>",
      "personality": "<personality>",
      "emotional_arc": "<emotional progression>"
    }
  ],
  "locations": ["<location>"],
  "objects": [
    {
      "name": "<object name>",
      "description": "<description>",
      "color": "<color>",
      "initial_location": "<where it starts>"
    }
  ],
  "narrative_beats": [
    {
      "beat_number": 1,
      "stage": "beginning",
      "action": "<action>",
      "emotion": "<emotion>",
      "characters": ["<name>"],
      "objects": ["<object>"]
    }
  ],
  "scenes": [
    {
      "scene_number": 1,
      "title": "<scene title>",
      "location": "<location>",
      "time_of_day": "day",
      "characters_present": ["<name>"],
      "action_summary": "<summary>",
      "emotional_intent": "<intent>",
      "required_objects": ["<object>"],
      "background_description": "<background>",
      "lighting": "natural",
      "camera_composition": "<composition>",
      "continuity_constraints": ["<constraint>"],
      "shots": [
        {
          "shot_number": 1,
          "shot_type": "wide",
          "camera_position": "eye-level",
          "camera_movement": "static",
          "character_placement": "<where character is>",
          "action_description": "<specific visual action>",
          "emotional_tone": "<emotion>",
          "duration_seconds": 2.0,
          "starting_pose": "<starting pose>",
          "ending_pose": "<ending pose>",
          "visual_elements": ["<element>"],
          "background_requirements": "<background>",
          "transition_type": "cut"
        }
      ]
    }
  ]
}
Allowed shot_type values: wide, medium, close_up, extreme_close_up, over_the_shoulder, tracking, static.
Allowed camera_movement values: static, pan, zoom, tracking, tilt.
"""


class StoryEngine:
    """Analyses natural language stories using a local LanguageModelAdapter."""

    def __init__(
        self,
        adapter: LanguageModelAdapter,
        config: InferenceConfig | None = None,
    ) -> None:
        self._adapter = adapter
        self._config = config or InferenceConfig(temperature=0.2, max_tokens=1800)

    def analyze_story(self, raw_story: str) -> StoryAnalysis:
        cleaned = raw_story.strip()
        if not cleaned:
            raise ValidationError("Story text cannot be empty.")

        user_prompt = (
            "Analyze the following story for traditional 2D animation production. "
            "Break it into clear scenes and shots with starting and ending poses:\n\n"
            f"{cleaned}"
        )
        analysis = generate_validated_json(
            adapter=self._adapter,
            system_prompt=STORY_ANALYSIS_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            schema_cls=StoryAnalysis,
            config=self._config,
        )
        analysis.raw_story = cleaned
        # Ensure scene and shot numbering are normalized
        for s_idx, scene in enumerate(analysis.scenes, start=1):
            scene.scene_number = s_idx
            for sh_idx, shot in enumerate(scene.shots, start=1):
                shot.shot_number = sh_idx
                shot.scene_id = scene.id
        return analysis


def build_offline_heuristic_story_analysis(raw_story: str) -> StoryAnalysis:
    """Deterministic non-AI parser for structuring a story when no local LLM is installed.

    Clearly distinct from AI inference so users can still draft and edit storyboards offline.
    """
    cleaned = raw_story.strip()
    if not cleaned:
        raise ValidationError("Story text cannot be empty.")

    sentences = [
        s.strip() for s in re.split(r"(?<=[.!?])\s+", cleaned) if s.strip()
    ]
    if not sentences:
        sentences = [cleaned]

    lower = cleaned.lower()
    characters: list[CharacterSummary] = []
    if "boy" in lower:
        characters.append(
            CharacterSummary(
                name="Young Boy",
                age_category="child",
                description="A curious young boy.",
                emotional_arc="curious -> delighted",
            )
        )
    elif "girl" in lower:
        characters.append(
            CharacterSummary(
                name="Young Girl",
                age_category="child",
                description="A curious young girl.",
                emotional_arc="curious -> happy",
            )
        )
    else:
        characters.append(
            CharacterSummary(
                name="Protagonist",
                age_category="unspecified",
                description="Main character from the story.",
            )
        )

    objects: list[StoryObject] = []
    if "ball" in lower:
        color = "red" if "red" in lower else "colorful"
        objects.append(
            StoryObject(
                name=f"{color.capitalize()} Ball",
                description=f"A {color} ball resting on the floor.",
                color=color,
                initial_location="floor",
            )
        )

    locations = ["Room"] if "room" in lower else ["Main Location"]
    char_names = [c.name for c in characters]
    obj_names = [o.name for o in objects]

    beats: list[NarrativeBeat] = []
    shots: list[ShotPlan] = []
    shot_types = [ShotType.WIDE, ShotType.MEDIUM, ShotType.TRACKING, ShotType.CLOSE_UP]

    for idx, sent in enumerate(sentences, start=1):
        stage = (
            "beginning"
            if idx == 1
            else ("ending" if idx == len(sentences) else "middle")
        )
        emotion = "happy" if "smile" in sent.lower() else ("curious" if "notice" in sent.lower() else "neutral")
        beats.append(
            NarrativeBeat(
                beat_number=idx,
                stage=stage,
                action=sent,
                emotion=emotion,
                characters=char_names,
                objects=obj_names,
            )
        )
        st = shot_types[min(idx - 1, len(shot_types) - 1)]
        shots.append(
            ShotPlan(
                scene_id="scene_001",
                shot_number=idx,
                shot_type=st,
                camera_movement=CameraMovement.TRACKING if st == ShotType.TRACKING else CameraMovement.STATIC,
                character_placement="center frame",
                action_description=sent,
                emotional_tone=emotion,
                duration_seconds=2.0,
                starting_pose="neutral stance" if idx == 1 else "previous ending pose",
                ending_pose="smiling pose" if "smile" in sent.lower() else "action complete pose",
                visual_elements=char_names + obj_names,
                background_requirements=locations[0],
            )
        )

    scene = ScenePlan(
        id="scene_001",
        scene_number=1,
        title=f"Scene 1 — {locations[0]}",
        location=locations[0],
        characters_present=char_names,
        action_summary=cleaned,
        emotional_intent="warm and expressive",
        required_objects=obj_names,
        background_description=f"Simple traditional 2D hand-drawn {locations[0].lower()}.",
        continuity_constraints=[
            f"Keep {o.name} at {o.initial_location} until interacted with." for o in objects
        ],
        shots=shots,
    )

    return StoryAnalysis(
        raw_story=cleaned,
        title="The Red Ball" if "ball" in lower else "Untitled Story",
        summary=cleaned,
        beginning=sentences[0],
        middle=" ".join(sentences[1:-1]) if len(sentences) > 2 else sentences[0],
        ending=sentences[-1],
        characters=characters,
        locations=locations,
        objects=objects,
        narrative_beats=beats,
        scenes=[scene],
    )
