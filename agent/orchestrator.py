"""Autonomous scene production orchestrator: keyframe planning, in-betweens, validation, and selective repair."""

from __future__ import annotations

from dataclasses import dataclass

from animation.pose_engine import CharacterPose, PoseEngine
from core.exceptions import ApprovalError
from core.schemas import (
    ApprovalStatus,
    CharacterProfile,
    DrawingData,
    ExposureEntry,
    WorkflowState,
)
from intelligence.continuity_engine import ContinuityEngine, SequenceValidationReport
from intelligence.drawing_engine import (
    DrawingEngine,
    TrackedSceneObject,
    build_room_background_layer,
)
from intelligence.motion_engine import generate_inbetween_poses, interpolate_poses
from storage.project_manager import StudioProject


@dataclass
class KeyframePlanEntry:
    label: str
    pose: CharacterPose
    inbetweens_after: int = 2
    hold_frames: int = 0
    easing: str = "ease_in_out"
    arc_lift: float = 10.0


class SceneProductionOrchestrator:
    """Orchestrates keyframe generation, approval, in-betweening, and selective regeneration."""

    @staticmethod
    def build_default_tracked_objects(width: int, ground_y: float) -> list[TrackedSceneObject]:
        return [
            TrackedSceneObject(
                id="obj_red_ball",
                name="Red Ball",
                color="#DC2626",
                x=width * 0.68,
                y=ground_y - 26.0,
                radius=26.0,
            )
        ]

    @classmethod
    def plan_story_keyframes(
        cls,
        project: StudioProject,
        profile: CharacterProfile,
    ) -> tuple[list[KeyframePlanEntry], list[TrackedSceneObject]]:
        """Plan an expressive traditional 2D keyframe sequence for the active scene."""
        scene = project.active_scene
        w, h = scene.width, scene.height
        ground_y = h * 0.84
        body_h = h * 0.56
        tracked = cls.build_default_tracked_objects(w, ground_y)
        ball_id = tracked[0].id
        ball_x = tracked[0].x

        specs = [
            ("K1_Enter", "standing", w * 0.16, "right", "neutral", None, 2, 1, "ease_in_out", 4.0),
            ("K2_Notice", "anticipation_notice", w * 0.22, "right", "curious", None, 2, 1, "ease_out", 8.0),
            ("K3_WalkA", "walking_contact_a", w * 0.34, "right", "curious", None, 2, 0, "linear", 14.0),
            ("K4_WalkPass", "walking_passing", w * 0.44, "right", "curious", None, 2, 0, "linear", 14.0),
            ("K5_WalkB", "walking_contact_b", w * 0.54, "right", "focused", None, 2, 0, "ease_out", 12.0),
            ("K6_Bend", "bending_reach", ball_x - w * 0.08, "right", "focused", None, 2, 0, "ease_in_out", 10.0),
            ("K7_Pickup", "pickup_contact", ball_x - w * 0.07, "right", "focused", ball_id, 2, 1, "ease_in_out", 14.0),
            ("K8_StandUp", "standing_holding", ball_x - w * 0.06, "right", "happy", ball_id, 2, 0, "ease_out", 10.0),
            ("K9_Smile", "smiling_celebrate", ball_x - w * 0.05, "front", "happy", ball_id, 0, 4, "ease_out", 6.0),
        ]

        plan: list[KeyframePlanEntry] = []
        for label, pose_name, rx, facing, expr, hold_obj, inb, hold_f, easing, arc in specs:
            pose = PoseEngine.build_pose(
                profile=profile,
                pose_name=pose_name,
                root_x=rx,
                ground_y=ground_y,
                body_height=body_h,
                facing=facing,
                expression=expr,
                holding_object_id=hold_obj,
            )
            plan.append(
                KeyframePlanEntry(
                    label=label,
                    pose=pose,
                    inbetweens_after=inb,
                    hold_frames=hold_f,
                    easing=easing,
                    arc_lift=arc,
                )
            )
        return plan, tracked

    @classmethod
    def generate_keyframes_into_project(
        cls,
        project: StudioProject,
        profile: CharacterProfile,
        plan: list[KeyframePlanEntry],
        tracked_objects: list[TrackedSceneObject],
    ) -> list[DrawingData]:
        """Generate editable keyframes into the active scene and pause for keyframe approval."""
        scene = project.active_scene
        ground_y = scene.height * 0.84
        bg_layer = build_room_background_layer(scene.width, scene.height, ground_y)

        key_drawings: list[DrawingData] = []
        exposures: list[ExposureEntry] = []

        for idx, entry in enumerate(plan):
            drw = DrawingEngine.render_pose_to_drawing(
                profile=profile,
                pose=entry.pose,
                scene_id=scene.id,
                frame_name=entry.label,
                width=scene.width,
                height=scene.height,
                background_layer=bg_layer,
                tracked_objects=tracked_objects,
            )
            project.drawings[drw.id] = drw
            project.dirty_drawing_ids.add(drw.id)
            key_drawings.append(drw)
            exposures.append(
                ExposureEntry(
                    frame_index=idx,
                    drawing_id=drw.id,
                    is_keyframe=True,
                    label=entry.label,
                )
            )

        scene.exposures = exposures
        project.workflow_state = WorkflowState.KEYFRAME_APPROVAL
        project.mark_dirty()
        return key_drawings

    @classmethod
    def generate_inbetweens_into_project(
        cls,
        project: StudioProject,
        profile: CharacterProfile,
        plan: list[KeyframePlanEntry],
        key_drawings: list[DrawingData],
        tracked_objects: list[TrackedSceneObject],
        keyframes_approved: bool = True,
    ) -> list[DrawingData]:
        """Generate smooth editable in-betweens between approved keyframes without modifying keyframes."""
        if not keyframes_approved:
            raise ApprovalError("Keyframes must be approved before generating in-betweens.")

        scene = project.active_scene
        ground_y = scene.height * 0.84
        bg_layer = build_room_background_layer(scene.width, scene.height, ground_y)

        all_exposures: list[ExposureEntry] = []
        all_drawings: list[DrawingData] = []

        for idx, (entry, key_drw) in enumerate(zip(plan, key_drawings)):
            # Preserve the approved keyframe untouched
            all_exposures.append(
                ExposureEntry(
                    frame_index=len(all_exposures),
                    drawing_id=key_drw.id,
                    is_keyframe=True,
                    label=entry.label,
                )
            )
            all_drawings.append(key_drw)

            # Optional held exposures on the same approved drawing
            for h_i in range(entry.hold_frames):
                all_exposures.append(
                    ExposureEntry(
                        frame_index=len(all_exposures),
                        drawing_id=key_drw.id,
                        is_keyframe=False,
                        label=f"{entry.label}_hold{h_i + 1}",
                    )
                )

            # Generate intermediate editable drawings to the next keyframe
            if idx < len(plan) - 1 and entry.inbetweens_after > 0:
                next_entry = plan[idx + 1]
                mid_poses = generate_inbetween_poses(
                    pose_a=entry.pose,
                    pose_b=next_entry.pose,
                    inbetween_count=entry.inbetweens_after,
                    easing=entry.easing,
                    arc_lift=entry.arc_lift,
                )
                for m_idx, mid_pose in enumerate(mid_poses, start=1):
                    mid_drw = DrawingEngine.render_pose_to_drawing(
                        profile=profile,
                        pose=mid_pose,
                        scene_id=scene.id,
                        frame_name=f"{entry.label}_inb{m_idx}",
                        width=scene.width,
                        height=scene.height,
                        background_layer=bg_layer,
                        tracked_objects=tracked_objects,
                    )
                    project.drawings[mid_drw.id] = mid_drw
                    project.dirty_drawing_ids.add(mid_drw.id)
                    all_drawings.append(mid_drw)
                    all_exposures.append(
                        ExposureEntry(
                            frame_index=len(all_exposures),
                            drawing_id=mid_drw.id,
                            is_keyframe=False,
                            label=f"Inb {m_idx}",
                        )
                    )

        scene.exposures = all_exposures
        project.workflow_state = WorkflowState.SCENE_PREVIEW
        project.mark_dirty()
        return all_drawings

    @classmethod
    def validate_project_sequence(
        cls,
        project: StudioProject,
        profile: CharacterProfile,
    ) -> SequenceValidationReport:
        drawings = [
            project.get_drawing(exp.drawing_id)
            for exp in project.active_scene.exposures
        ]
        return ContinuityEngine.validate_sequence(profile, drawings)

    @classmethod
    def selectively_regenerate_frame(
        cls,
        project: StudioProject,
        profile: CharacterProfile,
        frame_index: int,
        prev_pose: CharacterPose,
        next_pose: CharacterPose,
        tracked_objects: list[TrackedSceneObject],
    ) -> DrawingData:
        """Regenerate ONLY the specified failed frame without overwriting neighboring approved frames."""
        scene = project.active_scene
        ground_y = scene.height * 0.84
        bg_layer = build_room_background_layer(scene.width, scene.height, ground_y)

        repaired_pose = interpolate_poses(prev_pose, next_pose, t=0.5, easing="ease_in_out", arc_lift=8.0)
        repaired_drw = DrawingEngine.render_pose_to_drawing(
            profile=profile,
            pose=repaired_pose,
            scene_id=scene.id,
            frame_name=f"Regenerated_F{frame_index + 1}",
            width=scene.width,
            height=scene.height,
            background_layer=bg_layer,
            tracked_objects=tracked_objects,
        )
        project.drawings[repaired_drw.id] = repaired_drw
        project.dirty_drawing_ids.add(repaired_drw.id)
        scene.exposures[frame_index].drawing_id = repaired_drw.id
        scene.exposures[frame_index].label = "Regenerated"
        project.mark_dirty()
        return repaired_drw
