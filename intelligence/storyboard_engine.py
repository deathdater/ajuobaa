"""Storyboard editing engine for managing scenes and shot sequences."""

from __future__ import annotations

from core.exceptions import ValidationError
from core.schemas import CameraMovement, ScenePlan, ShotPlan, ShotType, StoryAnalysis


class StoryboardEngine:
    """Stateless editing operations on a StoryAnalysis's scenes and shots."""

    @staticmethod
    def get_scene(analysis: StoryAnalysis, scene_id: str) -> ScenePlan:
        for scene in analysis.scenes:
            if scene.id == scene_id:
                return scene
        raise ValidationError(f"Scene '{scene_id}' not found in story analysis.")

    @staticmethod
    def renumber_shots(scene: ScenePlan) -> None:
        for idx, shot in enumerate(scene.shots, start=1):
            shot.shot_number = idx
            shot.scene_id = scene.id

    @classmethod
    def add_shot(
        cls,
        analysis: StoryAnalysis,
        scene_id: str,
        action_description: str = "New shot action",
        shot_type: ShotType = ShotType.MEDIUM,
        camera_movement: CameraMovement = CameraMovement.STATIC,
        duration_seconds: float = 2.0,
        after_index: int | None = None,
    ) -> ShotPlan:
        scene = cls.get_scene(analysis, scene_id)
        shot = ShotPlan(
            scene_id=scene.id,
            shot_number=len(scene.shots) + 1,
            shot_type=shot_type,
            camera_movement=camera_movement,
            action_description=action_description,
            duration_seconds=duration_seconds,
        )
        if after_index is None or after_index < 0 or after_index >= len(scene.shots):
            scene.shots.append(shot)
        else:
            scene.shots.insert(after_index + 1, shot)
        cls.renumber_shots(scene)
        return shot

    @classmethod
    def delete_shot(cls, analysis: StoryAnalysis, scene_id: str, shot_id: str) -> ShotPlan:
        scene = cls.get_scene(analysis, scene_id)
        if len(scene.shots) <= 1:
            raise ValidationError("A scene must retain at least one shot.")
        for idx, shot in enumerate(scene.shots):
            if shot.id == shot_id:
                removed = scene.shots.pop(idx)
                cls.renumber_shots(scene)
                return removed
        raise ValidationError(f"Shot '{shot_id}' not found in scene '{scene_id}'.")

    @classmethod
    def reorder_shot(
        cls,
        analysis: StoryAnalysis,
        scene_id: str,
        shot_id: str,
        new_index: int,
    ) -> None:
        scene = cls.get_scene(analysis, scene_id)
        old_idx = next((i for i, s in enumerate(scene.shots) if s.id == shot_id), None)
        if old_idx is None:
            raise ValidationError(f"Shot '{shot_id}' not found in scene '{scene_id}'.")
        clamped = max(0, min(len(scene.shots) - 1, new_index))
        shot = scene.shots.pop(old_idx)
        scene.shots.insert(clamped, shot)
        cls.renumber_shots(scene)
